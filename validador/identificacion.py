"""Datos observados en una factura, antes de elegir contexto o reglas.

Las tuplas conservan el orden de aparición. Una tupla vacía indica ausencia,
None en un campo indica que no hay correspondencia implementada. Una repetición
no se resuelve aquí, ni siquiera cuando los valores parecen equivalentes.
"""

from __future__ import annotations

from dataclasses import dataclass

from validador import paises


@dataclass(frozen=True, slots=True)
class Dato:
    origen: str
    original: str
    normalizado: str | None

    @classmethod
    def de(cls, origen, original, normalizar=str.strip):
        # Un resultado XPath de lxml puede mantener vivo el árbol entero.
        original = str(original)
        return cls(origen, original, normalizar(original) or None)


Datos = tuple[Dato, ...]


def primero(datos: Datos | None) -> str | None:
    """La detección clásica toma el primero aunque esté vacío."""
    return datos[0].normalizado if datos else None


@dataclass(frozen=True, slots=True)
class Cabecera:
    factura: int
    tipos: Datos
    clases: Datos


@dataclass(frozen=True, slots=True)
class Identificacion:
    familia: str
    raiz: str | None  # nombre expandido XML, None para una tira EDIFACT
    versiones: Datos
    tipos: Datos
    especificaciones: Datos | None
    procesos: Datos | None
    emisor: Datos
    receptor: Datos
    cabeceras: tuple[Cabecera, ...] = ()
    mensajes: Datos = ()
    versiones_mensaje: Datos = ()


def _pais(valor):
    return valor.strip().upper()


def _datos(raiz, ruta, espacios=None, normalizar=str.strip):
    from validador.formato import como_texto
    return tuple(Dato.de(n.tag, como_texto(n), normalizar)
                 for n in raiz.xpath(ruta, namespaces=espacios))


def _partes(raiz, mapa):
    return (_datos(raiz, mapa.vendedor_pais, mapa.espacios, _pais),
            _datos(raiz, mapa.comprador_pais, mapa.espacios, _pais))


def ubl(raiz):
    from validador import formato, sintaxis
    mapa = sintaxis.SINTAXIS_UBL
    return Identificacion(
        formato.UBL, raiz.tag,
        _datos(raiz, "./cbc:UBLVersionID", mapa.espacios),
        _datos(raiz, "./cbc:InvoiceTypeCode | ./cbc:CreditNoteTypeCode", mapa.espacios),
        _datos(raiz, mapa.perfil, mapa.espacios),
        _datos(raiz, "./cbc:ProfileID", mapa.espacios),
        *_partes(raiz, mapa),
    )


def _local(*nombres):
    return "./" + "/".join(f"*[local-name()='{n}']" for n in nombres)


def cii(raiz):
    from validador import formato, sintaxis
    # Conservar la tolerancia del detector a los nombres locales. Las reglas
    # siguen comprobando las rutas con sus espacios de nombres.
    contexto = "ExchangedDocumentContext"
    return Identificacion(
        formato.CII, raiz.tag, (),
        _datos(raiz, _local("ExchangedDocument", "TypeCode")),
        _datos(raiz, _local(contexto, "GuidelineSpecifiedDocumentContextParameter", "ID")),
        _datos(raiz, "./rsm:ExchangedDocumentContext/"
               "ram:BusinessProcessSpecifiedDocumentContextParameter/ram:ID", sintaxis.NS_CII),
        *_partes(raiz, sintaxis.SINTAXIS_CII),
    )


def facturae(raiz):
    from validador import formato
    # Las partes son comunes incluso si falta la primera cabecera. Partir
    # siempre del Facturae seleccionado, nunca de otros objetos de la firma.
    def paises_de(parte):
        ruta = (_local("Parties", parte)
                + "/*[local-name()='LegalEntity' or local-name()='Individual']"
                + "/*[local-name()='AddressInSpain' or local-name()='OverseasAddress']"
                + "/*[local-name()='CountryCode']")
        return _datos(raiz, ruta, normalizar=paises.alpha2)

    cabeceras = tuple(
        Cabecera(i, _datos(c, _local("InvoiceDocumentType")), _datos(c, _local("InvoiceClass")))
        for i, factura in enumerate(raiz.xpath(_local("Invoices", "Invoice")), 1)
        for c in factura.xpath(_local("InvoiceHeader"))
    )
    return Identificacion(
        formato.FACTURAE, raiz.tag, _datos(raiz, _local("FileHeader", "SchemaVersion")),
        tuple(t for c in cabeceras for t in c.tipos), None, None,
        paises_de("SellerParty"), paises_de("BuyerParty"), cabeceras,
    )


def edifact_xml(raiz):
    from validador import formato, sintaxis
    # La detección histórica acepta el primer DOC a cualquier profundidad.
    # El mapa de la factura solo admite los FTX directamente bajo la raíz.
    declaraciones = raiz.xpath("//S_FTX[D_4451='DOC']/C_C108/D_4440")
    perfil = None
    especificaciones = []
    for i, nodo in enumerate(declaraciones):
        dato = Dato.de(nodo.tag, formato.como_texto(nodo))
        if i == 0:
            perfil = dato.normalizado
        if nodo.getparent().getparent().getparent() is raiz:
            especificaciones.append(dato)
    hechos = Identificacion(
        formato.EDIFACT, raiz.tag,
        _datos(raiz, "//S_UNH/C_S009/D_0054"),
        _datos(raiz, "//S_BGM/C_C002/D_1001"),
        tuple(especificaciones), None,
        *_partes(raiz, sintaxis.SINTAXIS_EDIFACT),
        mensajes=_datos(raiz, "//S_UNH/C_S009/D_0065"),
        versiones_mensaje=_datos(raiz, "//S_UNH/C_S009/D_0052"),
    )
    return hechos, perfil


def edifact_plano(segmentos):
    """Solo el primer mensaje. El árbol omite componentes vacíos y sobrantes."""
    from validador import formato
    versiones, tipos, especificaciones = [], [], []
    emisor, receptor, mensajes, versiones_mensaje = [], [], [], []
    for i, s in enumerate(segmentos, 1):
        if s.etiqueta == "UNH" and len(s.elementos) >= 2:
            for j, destino in enumerate((mensajes, versiones_mensaje, versiones)):
                if j < len(s.elementos[1]):
                    destino.append(Dato.de(f"UNH[{i}]/S009/{j+1}", s.dato(2, j)))
        elif s.etiqueta == "BGM" and s.elementos:
            tipos.append(Dato.de(f"BGM[{i}]/1001", s.dato(1)))
        elif s.etiqueta == "FTX" and s.dato(1) == "DOC" and len(s.elementos) >= 4:
            # Un ':' escapado forma parte del dato. No juntar componentes
            # separados para fabricar un único identificador de perfil.
            for j, valor in enumerate(s.elementos[3], 1):
                especificaciones.append(Dato.de(f"FTX[{i}]/DOC/C108/{j}", valor))
        elif s.etiqueta == "NAD" and len(s.elementos) >= 9:
            parte = s.dato(1)
            if parte in ("SE", "SU", "BY"):
                destino = receptor if parte == "BY" else emisor
                destino.append(Dato.de(f"NAD[{i}]/{parte}/3207", s.dato(9), _pais))
    return Identificacion(
        formato.EDIFACT, None, tuple(versiones), tuple(tipos), tuple(especificaciones),
        None, tuple(emisor), tuple(receptor), mensajes=tuple(mensajes),
        versiones_mensaje=tuple(versiones_mensaje),
    )
