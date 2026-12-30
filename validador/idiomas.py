"""Presentación local del piloto. La elección de idioma no selecciona reglas."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from decimal import Decimal
from typing import TYPE_CHECKING, ClassVar

from validador import cifras

if TYPE_CHECKING:
    from validador.incidencias import Incidencia, Informe


@dataclass(frozen=True)
class SumaLineas:
    clave: ClassVar[str] = "BR-CO-10.suma"
    campo: ClassVar[str] = "BT-106"
    calculado: Decimal
    declarado: Decimal
    cantidad: int
    literal: str | None
    moneda: str | None


@dataclass(frozen=True)
class BaseGeneral:
    clave: ClassVar[str] = "BR-S-08.suma"
    campo: ClassVar[str] = "BT-116"
    calculado: Decimal
    declarado: Decimal
    tipo: Decimal | None
    # Clase e identificador de cada sumando en orden de lectura.
    conceptos: tuple[tuple[str, str], ...]
    literal: str | None
    moneda: str | None


@dataclass(frozen=True)
class FirmaExterna:
    clave: ClassVar[str] = "FIRMA-POR-FUERA.ausente"
    campo: ClassVar[str] = "firma"


Parametros = SumaLineas | BaseGeneral | FirmaExterna


@dataclass(frozen=True)
class Textos:
    idioma: str
    mensaje: str
    campo: str | None
    esperado: str | None
    encontrado: str | None


# El Guía también usa los dos literales que antes extraía del AST.
MENSAJES_ES = {
    "BR-CO-10": (
        "La suma de importes de línea que declara la factura no "
        "coincide con la suma real de sus líneas. Suele ser una "
        "línea añadida o modificada sin recalcular el total."
    ),
    "FIRMA-POR-FUERA": (
        "La factura no lleva la firma dentro. En esta sintaxis no es "
        "parte del formato, pero si la factura se emite por una "
        "plataforma privada, el RD 238/2026 exige que vaya firmada con "
        "firma electrónica avanzada del emisor o de quien firme por "
        "él (artículo 7, apartado 3). Puede viajar aparte, junto al envío; "
        "desde el fichero no se sabe si va, ni si la factura pasa por una "
        "plataforma privada."
    ),
}


def _castellano(p: Parametros) -> Textos:
    if isinstance(p, FirmaExterna):
        return Textos("es", MENSAJES_ES["FIRMA-POR-FUERA"], "Firma electrónica",
                      "firma electrónica avanzada, dentro o junto al envío", "(no viene dentro)")
    importe = cifras.calculada(p.calculado)
    declarado = cifras.tiene(p.declarado)
    if isinstance(p, SumaLineas):
        detalle = "la única línea" if p.cantidad == 1 else f"las {p.cantidad} líneas"
        return Textos("es", MENSAJES_ES["BR-CO-10"], "Suma de importes de línea",
                      f"{importe} (suma de {detalle})", declarado)
    grupo = f"S (régimen general) al {cifras.tipo(p.tipo)}"
    nombres = {"BT-126": "línea", "BG-21": "cargo", "BG-20": "descuento"}
    partes = ", ".join(f"{nombres[clase]} {numero}" for clase, numero in p.conceptos)
    return Textos("es", f"La base declarada para {grupo} no coincide con la suma de lo que "
                  "va a ese tipo.", f"Base imponible de {grupo}", f"{importe} ({partes})", declarado)


def para_incidencia(p: Parametros) -> dict:
    """Conservar el constructor, los atributos y los consumidores en castellano."""
    t = _castellano(p)
    return dict(mensaje=t.mensaje, campo=t.campo, esperado=t.esperado,
                encontrado=t.encontrado, parametros=p)


def _ingles(p: Parametros) -> Textos | None:
    if isinstance(p, FirmaExterna):
        return Textos("en", "The invoice has no embedded signature. This format does not require "
                      "one. If the invoice is issued through a private platform, Article 7(3) of "
                      "RD 238/2026 requires an advanced electronic signature by the issuer or "
                      "someone acting on their behalf. It may be sent separately. This file alone "
                      "cannot show whether a separate signature was sent or a private platform was used.",
                      "Electronic signature", "advanced electronic signature, embedded or sent separately",
                      "(not embedded)")
    # No expandir exponentes extremos ni traducir la advertencia de cifras a medias.
    if any(cifras._desmesurada(v) for v in (p.calculado, p.declarado)):
        return None
    importe = format(p.calculado, ".2f")
    declarado = cifras.tiene(p.declarado)
    if isinstance(p, SumaLineas):
        detalle = "one line" if p.cantidad == 1 else f"{p.cantidad} lines"
        return Textos("en", "The declared sum of invoice line net amounts differs from the sum "
                      "of the lines. Check whether a line was added or changed without updating "
                      "the total.", "Sum of invoice line net amounts",
                      f"{importe} (sum of {detalle})", declarado)
    if p.tipo is None or cifras._desmesurada(p.tipo):
        return None
    tipo = format(p.tipo.normalize(), "f")
    grupo = f"S (standard rate) at {tipo}%"
    nombres = {"BT-126": "line", "BG-21": "charge", "BG-20": "allowance"}
    partes = ", ".join(f"{nombres[clase]} {numero}" for clase, numero in p.conceptos)
    return Textos("en", f"The declared taxable amount for {grupo} does not match the sum "
                  "of the amounts at that rate.", f"Taxable amount for {grupo}",
                  f"{importe} ({partes})", declarado)


def _corresponde(i: Incidencia, original: Textos) -> bool:
    p = i.parametros
    return (p is not None and p.clave.partition(".")[0] == i.codigo
            and _castellano(p) == original)


def presentar(i: Incidencia, idioma: str = "es") -> Textos:
    """Devolver el idioma real. Si otra capa añadió contexto, conservarlo íntegro."""
    original = Textos("es", i.mensaje, i.campo, i.esperado, i.encontrado)
    if idioma == "en" and _corresponde(i, original):
        return _ingles(i.parametros) or original
    return original


def datos_locales(p: Parametros) -> dict:
    """Solo para presentar en memoria. Nunca incorporar al recuento ni al portapapeles."""
    datos = {"clave": p.clave, "campo": p.campo}
    for atributo in fields(p):
        valor = getattr(p, atributo.name)
        # str conserva la precisión y evita expandir exponentes extremos.
        datos[atributo.name] = str(valor) if isinstance(valor, Decimal) else valor
    return datos


# El piloto solo conoce los estados y motivos ensayados. Una fila nueva
# se conserva entera en español, sin adivinar su significado por fragmentos.
_CAPAS = {
    "Esquema": "Schema", "Contenido": "Content", "Perfil": "Profile",
    "Controles nacionales": "National checks", "Firma integrada": "Embedded signature",
    "Cadena": "Certificate chain", "Revocación": "Revocation",
}
_TERMINOS = {
    "ejecutada": "performed", "no aplica": "not applicable", "omitida": "skipped",
    "sin errores": "no errors", "con errores": "errors found", "con avisos": "warnings",
    "Solo reglas comunes": "Common rules only",
    "Sin firma incorporada": "No embedded signature",
    "Controles españoles no seleccionados": "Spanish checks not selected",
}
_AYUDA = {
    "BR-CO-10": (
        "Suma los importes netos de las líneas y compáralos con el total de la cabecera.",
        "Add the line net amounts and compare the sum with the line total in the header."),
    "BR-S-08": (
        "Suma las líneas de este grupo, resta sus descuentos generales y añade sus cargos generales.",
        "Add the lines in this group, subtract document-level allowances and add document-level charges for this group."),
    "FIRMA-POR-FUERA": (
        "Solicita al emisor la firma separada y la referencia al documento.",
        "Ask the issuer for the separate signature and the document reference."),
}


def vistas_del_piloto(informe: Informe) -> dict | None:
    """El cambio de idioma no vuelve a leer el XML ni repite la validación."""
    if (informe.validado and informe.cobertura and informe.deteccion
            and informe.deteccion.familia == "UBL" and informe.deteccion.tipo_documento == "factura"):
        return {idioma: vista_piloto(informe, idioma) for idioma in ("es", "en")}
    return None


def vista_piloto(informe: Informe, idioma: str = "es") -> dict:
    """Proyección interna de una factura para consola y Pyodide. Sin revalidar.

    No reemplaza el informe público ni su alcance. Cada fila indica su idioma.
    Solo el diagnóstico reducido se destina a copiarse.
    """
    from validador.factura import origen

    cobertura = informe.cobertura
    if (not informe.validado or not informe.deteccion or not cobertura
            or informe.deteccion.familia != "UBL" or informe.deteccion.tipo_documento != "factura"):
        raise ValueError("El piloto requiere una factura validada con cobertura")
    ingles = idioma == "en"
    capas = [{"idioma": "es", "texto": fila} for fila in cobertura.detalle()]
    if ingles:
        for n, (nombre, capa) in enumerate(cobertura.capas()):
            try:
                valores = [_CAPAS[nombre], _TERMINOS[capa.estado], capa.version]
                valores.extend(_TERMINOS[x] for x in (capa.resultado, capa.motivo) if x)
            except KeyError:
                continue
            capas[n] = {"idioma": "en", "texto": " · ".join(x for x in valores if x)}

    filas = []
    for i in informe.errores + informe.avisos + informe.notas:
        t = presentar(i, idioma)
        ayuda = _AYUDA.get(i.codigo) if _corresponde(i, presentar(i)) else None
        filas.append(dict(**asdict(t), codigo=i.codigo, gravedad=i.gravedad, norma=origen(i),
                          datos=datos_locales(i.parametros) if i.parametros else None,
                          ayuda=ayuda[int(t.idioma == "en")] if ayuda else None))
    cantidades = (len(informe.errores), len(informe.avisos), len(informe.notas))
    resumen = ("Errors: {} · Warnings: {} · Notes: {}".format(*cantidades)
               if ingles else informe.resumen())
    titulo = "Invoice checks" if ingles else "Comprobaciones de la factura"
    # El texto copiable no incluye nombres, referencias, valores XML ni mensajes.
    niveles = {"error": "Error", "aviso": "Warning", "nota": "Note"}
    codigos = [f'{niveles[f["gravedad"]] if ingles else f["gravedad"]} · {f["codigo"]}'
               for f in filas]
    # No producir una copia parcial que deje fuera incidencias o límites.
    completo = (all(f["idioma"] == ("en" if ingles else "es") for f in capas + filas)
                and all(f["ayuda"] for f in filas)
                and cobertura.perfil_comun == "urn:cen.eu:en16931:2017"
                and cobertura.perfil.estado == "no aplica"
                and cobertura.esquema.estado == cobertura.contenido.estado == "ejecutada"
                and cobertura.nacionales.estado == "ejecutada" and not informe.controles_solicitados
                and not informe.deteccion.firmado
                and not cobertura.sustituciones)
    limite = ("Pilot checks only. Recipient acceptance has not been verified."
              if ingles else "Solo comprobaciones del piloto. No se ha verificado la aceptación del receptor.")
    aviso = ("Some details are available only in Spanish."
             if ingles and any(f["idioma"] == "es" for f in capas + filas) else None)
    return dict(titulo=titulo, resumen=resumen, conforme=informe.conforme, aviso_idioma=aviso,
                idioma="en" if ingles else "es", capas=capas, incidencias=filas,
                diagnostico="\n".join([titulo, limite, *codigos]) if completo else None)
