"""Selección técnica de controles. El domicilio no determina la obligación legal."""
from dataclasses import dataclass

from validador import identificacion, nif
from validador.formato import CII, EDIFACT, FACTURAE, UBL, como_texto
from validador.listas_de_codigos import ISO_3166
from validador.sintaxis import SINTAXIS


@dataclass(frozen=True, slots=True)
class Parte:
    pais: str | None = None
    duda: str = ""


@dataclass(frozen=True, slots=True)
class Contexto:
    familia: str | None = None
    emisor: Parte = Parte()
    receptor: Parte = Parte()
    solicitado: bool = False

    @property
    def espana(self):
        return self.solicitado or (self.emisor.pais == "ES" and not self.emisor.duda)

    @property
    def codigo_unico(self):
        return self.espana and self.familia in (UBL, CII, FACTURAE)

    @property
    def nif_receptor(self):
        return self.codigo_unico and self.receptor.pais == "ES" and not self.receptor.duda

    def limite(self):
        """Complemento de «Sin comprobar», sin reproducir datos fiscales."""
        if self.emisor.duda and not self.solicitado:
            controles = {
                EDIFACT: "tipos de IVA españoles y nota de firma externa",
                FACTURAE: "tipos de IVA españoles, código único y NIF del receptor",
            }.get(self.familia, "tipos de IVA españoles, código único, NIF del receptor "
                  "y nota de firma externa")
            return f"{controles} ({self.emisor.duda} del emisor)"
        if self.codigo_unico and self.receptor.duda:
            return f"NIF español del receptor ({self.receptor.duda} del receptor)"
        return ""


def hechos_de(raiz, deteccion):
    """Para las llamadas directas sin la lectura del orquestador."""
    if raiz is None or not deteccion:
        return None
    if deteccion.familia == FACTURAE:
        from validador.firma import factura_leida
        return identificacion.facturae(factura_leida(raiz))
    if deteccion.familia == EDIFACT:
        return identificacion.edifact_xml(raiz)[0]
    lector = {UBL: identificacion.ubl, CII: identificacion.cii}.get(deteccion.familia)
    return lector(raiz) if lector else None


def prefijo(documento):
    inicio = nif.normalizar(documento or "")[:2]
    return inicio if len(inicio) == 2 and inicio.isalpha() else None


def _parte(datos, fiscales):
    if not datos or not any(d.original.strip() for d in datos):
        return Parte(duda="falta el país")
    paises = {d.normalizado for d in datos}
    if not paises <= ISO_3166:
        return Parte(duda="país no reconocido")
    if len(paises) != 1:
        return Parte(duda="países contradictorios")
    pais = paises.pop()
    # Un prefijo puede revelar una discrepancia, nunca suplir el domicilio.
    for nodo in fiscales:
        pista = prefijo(como_texto(nodo))
        pista = {"EL": "GR", "XI": "GB"}.get(pista, pista)
        if pista in ISO_3166 and pista != pais:
            return Parte(pais, "país y prefijo fiscal discordantes")
    return Parte(pais)


def resolver(raiz, deteccion, hechos=None, *, solicitado=False) -> Contexto:
    if raiz is None or not deteccion or deteccion.familia not in SINTAXIS:
        return Contexto()
    hechos = hechos or hechos_de(raiz, deteccion)
    mapa = SINTAXIS[deteccion.familia]
    if deteccion.familia == FACTURAE:
        from validador.firma import factura_leida
        factura = factura_leida(raiz)

        def fiscales(parte):
            return factura.xpath(
                f"./*[local-name()='Parties']/*[local-name()='{parte}']"
                "/*[local-name()='TaxIdentification']/*[local-name()='TaxIdentificationNumber']")

        vendedor, comprador = fiscales("SellerParty"), fiscales("BuyerParty")
    else:
        vendedor = raiz.xpath(f"{mapa.vendedor_nif} | {mapa.vendedor_registro_fiscal}",
                              namespaces=mapa.espacios)
        comprador = raiz.xpath(mapa.comprador_nif, namespaces=mapa.espacios)
    return Contexto(deteccion.familia, _parte(hechos.emisor, vendedor),
                    _parte(hechos.receptor, comprador), solicitado)
