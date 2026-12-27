"""Los acuses de la solución pública: el `DocumentStatus` con que contesta.

A qué se aplica
---------------
A todo `DocumentStatus` de UBL. Es el documento con que la solución pública
contesta a sus servicios, a todos menos a las dos descargas: lo dicen el
documento de formatos de entrada y salida de la AEAT (versión 0.1.2, del
20-10-2026, apartado 5.1.1) y su catálogo de servicios (versión 0.1.7, del
30-11-2026, que da el mismo documento de salida a la remisión, la anulación,
las dos consultas y las dos comunicaciones de estado). El acuse no dice de
quién es ni a qué servicio contesta: eso va en el sobre ebXML que lo acompaña,
en su `Action`, y el sobre aquí no llega. Se lee como acuse de la solución
pública porque es quien lo usa, y la nota `SPFE-ACUSE-ALCANCE` lo dice.

Hasta el 26-10-2026 no se reconocía: el acuse del ejemplo oficial de remisión
(`SendInvoicesSOAP.zip`, del 15-10-2026) salía SIN COMPROBAR, con «su elemento
raíz no es de ningún documento que se valide aquí».

De dónde sale cada comprobación
-------------------------------
De lo único publicado, que es poco, y del apartado 5.2.2 del documento de
formatos:

- la cabecera (`cac:DocumentResponse/cac:Response/cbc:ResponseCode`) es 200
  si todo se aceptó, 406 si solo una parte y 400 si nada;
- hay un `cac:DocumentReference` por factura, aceptada o con error, con su
  identificador y, la de una remisión, su localizador.

Y de los ejemplos: una factura con `cbc:DocumentStatusCode` 200 es una a la
que se le aceptó lo que se pedía. **Es el único código de aceptación que se ha
visto**, con la descripción «Factura Ok» en la remisión, «Anulacion correcta»
en la anulación y «Factura SETTLEMENT Ok» en el cobro (y en el pago, hasta que
la AEAT lo corrigió el 19-11-2026). De una factura con otro código se dice que
no consta que se aceptara, que es lo que se sabe, y el código y su
descripción van tal cual.

Lo que el acuse no dice: a qué contesta
---------------------------------------
Hasta el 11-11-2026 todo acuse con 200 se leía como el de una remisión: «la
factura consta como dada de alta». `acuses.py` se escribió el 26-10 con el
único acuse publicado, que era de una remisión. Con los ejemplos de la AEAT
del 10-11-2026, Glosa-e decía eso mismo de una factura anulada, y se quejaba
de que les faltara el localizador a los acuses de anulación, de pago y de
cobro, que lo traen vacío. Está en HALLAZGOS.md.

**No se adivina el servicio por la descripción.** Es texto libre, y el
ejemplo lo demostró: el acuse de pago (`RespuestaPagar.xml`, contestación a
un `PAYMENT`) decía «Factura SETTLEMENT Ok», que es el código del cobro,
hasta el 19-11-2026. Lo que
se dice de una factura con 200 vale para cualquier servicio: que se aceptó lo
que se pedía sobre ella. El localizador, si viene, se enseña con lo que
sirve. Si no viene, se dice que el acuse de una remisión lo lleva, como
condición y no como defecto, porque este acuse puede ser de otro servicio.

Los códigos de error
--------------------
Una regla del esquematrón de la norma europea que tiene ficha, como
`BR-CO-16`, se explica con la primera frase de la ficha, que es la de
cualquier factura que la incumpla. Un código propio de la solución pública,
como `SPFE-CORE-18` o `BR-ES-01`, se busca desde el 23-11-2026 en la lista de
mensajes de error de la AEAT con fecha de ese día (`errores_de_la_aeat`,
generado de su fichero): se dice qué mensaje o mensajes le da la lista y si la
descripción que trae el acuse es uno de ellos. Hasta ese día se nombraba y no
se traducía, porque la lista no existía.

**No se traduce más allá de la lista.** La lista es el fichero de mensajes
del programa de la AEAT, no una explicación de cada código, y el mensaje que
llega no es siempre el de la regla: en su propio ejemplo, `SPFE-IDEN-02`
llega con «El NIF tiene un formato erróneo», que es de las validaciones
generales de la lista, y la lista da para esa regla «Nif del Emisor no permitido». Se dicen las dos cosas
y no se elige entre ellas. Un código con la forma de los de la AEAT que no
está en la lista se dice así, sin más.

Nada publicado dice en qué campo va el código, así que se busca en el estado
y, si ahí no está, en la descripción. Los errores de esquema no se
reconocen: no se sabe cómo se escriben, y adivinarlo sería poner nombre a lo
que no se ha visto.

Lo que el ejemplo no traía
--------------------------
El acuse del ejemplo oficial no pasaba el esquema de UBL 2.5: le faltaba
`cbc:IssueDate`, que `DocumentStatus` exige una vez. La AEAT la puso en el de
remisión el 29-10-2026 y en la respuesta de su validador previo el
19-11-2026. Medido el 26-10-2026 con
lxml contra el `UBL-DocumentStatus-2.5.xsd` de OASIS: es su único fallo, y con
la fecha puesta valida. El error lo da el esquema, como a cualquier documento
(lo decidió el titular el 26-10-2026: un fallo de forma es un error, venga de
quien venga), y la nota `SPFE-ACUSE-FECHA` dice qué es, porque lo que el
esquema contesta es `XSD-ORDEN` sobre `cac:DocumentResponse`, «no puede ir en
este sitio», y eso no deja ver que lo que falta es la fecha.
"""

from __future__ import annotations

import functools
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date

from validador import cifras, errores_de_la_aeat, glosario
from validador.formato import ACUSE, como_texto
from validador.incidencias import AVISO, NOTA, Incidencia

_CAC = "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
_CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
_NS = {"cac": _CAC, "cbc": _CBC}

# Lo que dice cada cabecera, con las palabras del documento de formatos:
# «correctamente (200), parcialmente (406) o rechazo completo (400)». Sin
# decir de qué: el mismo acuse contesta a la remisión, a la anulación y a las
# comunicaciones de estado, y en los ejemplos del 10-11-2026 la cabecera 200
# dice «Todas las facturas correctas» o «Todas las Acciones correctas».
CABECERAS = {
    "200": "se aceptó todo lo que se pedía",
    "406": "solo se aceptó una parte de lo que se pedía",
    "400": "no se aceptó nada de lo que se pedía",
}

# El estado de una factura a la que se le aceptó lo que se pedía. El único que
# se ha visto publicado, en los acuses de todos los servicios.
ACEPTADA = "200"

_CABECERA = "cac:DocumentResponse"
_CODIGO = "cac:Response/cbc:ResponseCode"
_DESCRIPCION = "cac:Response/cbc:Description"
_FACTURA = "cac:DocumentReference"
_NIF = "cac:IssuerParty/cac:PartyTaxScheme/cbc:CompanyID"
_LOCALIZADOR = "cbc:ReferencedDocumentInternalAddress"
# La cabecera de la respuesta a una consulta: cac:Status y no cbc:ResponseCode.
# Así vienen las dos de los ejemplos de la AEAT del 10-11-2026, por
# identificador y por filtro de fechas, y en ningún otro acuse.
_ESTADO_DE_LA_CONSULTA = "cac:Response/cac:Status/cbc:StatusReasonCode"
_MOTIVO_DE_LA_CONSULTA = "cac:Response/cac:Status/cbc:StatusReason"
_PAGINA = "cac:Response/cac:Status/cbc:SequenceID"
_ENCONTRADA = "cac:AdditionalDocumentResponse"


def _texto(nodo, ruta: str) -> str:
    encontrado = nodo.find(ruta, namespaces=_NS)
    return " ".join((como_texto(encontrado) if encontrado is not None else "").split())


def _fecha(texto: str) -> str:
    """La fecha como la escribe el resto del informe, si es una fecha.

    Si no lo es se deja tal cual: que la fecha esté bien escrita lo mide el
    esquema, y aquí solo se dice qué factura es.
    """
    try:
        return cifras.fecha(date.fromisoformat(texto))
    except ValueError:
        return texto


def _facturas(n: int) -> str:
    return "1 factura" if n == 1 else f"{n} facturas"


@dataclass(frozen=True)
class EstadoDeFactura:
    numero: str
    fecha: str
    nif: str
    estados: tuple[str, ...]


@dataclass(frozen=True)
class ResumenDelAcuse:
    es_consulta: bool
    codigo: str
    resultado: str
    facturas: tuple[EstadoDeFactura, ...] = ()


def _es_consulta(cabecera, codigo: str) -> bool:
    return (cabecera is not None and not codigo
            and cabecera.find(_ESTADO_DE_LA_CONSULTA, _NS) is not None)


def _identidad(factura) -> tuple[str, str, str]:
    return (_texto(factura, "cbc:ID"), _texto(factura, "cbc:IssueDate"), _texto(factura, _NIF))


def _clave_de_factura(factura, posicion: int) -> tuple[tuple[str, str, str], int | None]:
    identidad = _identidad(factura)
    # Sin los tres datos, dos referencias podrían ser de facturas distintas.
    return identidad, None if all(identidad) else posicion


def resumen(raiz, deteccion) -> ResumenDelAcuse | None:
    """Los datos del XML para el encabezado, sin deducir el servicio de origen."""
    if raiz is None or not deteccion or deteccion.familia != ACUSE:
        return None
    cabecera = raiz.find(_CABECERA, _NS)
    if cabecera is None:
        return ResumenDelAcuse(False, "", "")
    codigo = _texto(cabecera, _CODIGO)
    if _es_consulta(cabecera, codigo):
        # La consulta comunica estados de negocio con otra cabecera. Sus
        # estados no son el resultado de pedir una operación sobre la factura.
        return ResumenDelAcuse(True, _texto(cabecera, _ESTADO_DE_LA_CONSULTA), "")
    por_factura: dict[tuple[tuple[str, str, str], int | None], dict[str, None]] = {}
    for n, factura in enumerate(cabecera.findall(_FACTURA, _NS)):
        clave = _clave_de_factura(factura, n)
        por_factura.setdefault(clave, {})[_texto(factura, "cbc:DocumentStatusCode")] = None
    return ResumenDelAcuse(False, codigo, CABECERAS.get(codigo, ""), tuple(
        EstadoDeFactura(numero, _fecha(fecha), nif, tuple(estados))
        for ((numero, fecha, nif), _), estados in por_factura.items()
    ))


def reglas(raiz, deteccion) -> list[Incidencia]:
    """Lo que se puede leer de un acuse: la cabecera y cada factura."""
    if raiz is None or not deteccion or deteccion.familia != ACUSE:
        return []
    cabecera = raiz.find(_CABECERA, _NS)
    codigo = _texto(cabecera, _CODIGO) if cabecera is not None else ""
    es_consulta = _es_consulta(cabecera, codigo)
    incidencias = [_alcance(raiz, es_consulta)]
    if raiz.find("cbc:IssueDate", _NS) is None:
        incidencias.append(_sin_fecha())
    if es_consulta:
        incidencias.append(_consulta(raiz, cabecera))
        return incidencias
    if cabecera is None:
        incidencias.append(
            Incidencia(
                "SPFE-ACUSE-CABECERA",
                AVISO,
                "El acuse no trae cac:DocumentResponse, que es donde la "
                "solución pública pone el resultado del envío y el estado de "
                "cada factura. Sin él, este acuse no dice si se aceptó nada.",
                campo="Cabecera",
                esperado="cac:DocumentResponse, con el código y una referencia por factura",
                encontrado="(no está)",
            )
        )
        return incidencias
    descripcion = _texto(cabecera, _DESCRIPCION)
    facturas = cabecera.findall(_FACTURA, _NS)
    estados = [_texto(factura, "cbc:DocumentStatusCode") for factura in facturas]
    # La respuesta del validador previo de la AEAT trae la misma factura una
    # vez por cada código que le da (cuatro en su ejemplo del 10-11-2026), y
    # contar referencias decía «4 facturas» de una sola. Una factura es su
    # NIF, su número y su fecha, como en el catálogo.
    distintas = len({_clave_de_factura(f, n) for n, f in enumerate(facturas)})
    incidencias.extend(_cabecera(codigo, descripcion, estados, distintas))
    incidencias.extend(_factura(factura) for factura in facturas)
    return incidencias


def _alcance(raiz, es_consulta: bool = False) -> Incidencia:
    partes = [
        "Es un acuse de la solución pública de la AEAT (DocumentStatus), y se "
        "ha leído con lo que la AEAT ha publicado en su Portal de "
        "Desarrolladores: el documento de formatos de entrada y salida "
        "(versión 0.1.2, del 20-10-2026), el catálogo de servicios (versión "
        "0.1.7, del 30-11-2026) y los ejemplos publicados de remisión, "
        "anulación y comunicación de estados.",
        "Con este mismo acuse contesta la solución pública a la remisión, a "
        "la anulación y a las comunicaciones de estado, y con otra cabecera a "
        "las consultas, y el acuse no dice a cuál: eso va en el sobre ebXML "
        "que lo acompaña, que aquí no se lee. "
        "Por eso, de cada factura se dice si se aceptó lo que se pedía sobre "
        "ella, y no qué se pedía.",
        "La cabecera dice 200 si se aceptó todo, 406 si solo una parte y 400 "
        "si nada, y cada factura lleva su número, su fecha, el NIF de quien "
        "la emite y su estado; en la remisión, también el localizador con que "
        "se descarga. Una factura aceptada lleva el estado 200, el único de "
        "aceptación que sale en los ejemplos. Una con error lleva el código "
        "de la regla que incumple: se busca en " + _LISTA + ", y se enseña "
        "con la descripción que traiga.",
        "No se mira que las facturas existan o que el localizador sea válido. "
        "El acuse no dice de quién es: si no es de la solución pública, lo de "
        "esta nota no le aplica.",
    ]
    otras = raiz.findall(_ENCONTRADA, _NS)
    # En la respuesta a una consulta son las facturas encontradas, y se leen.
    if otras and not es_consulta:
        partes.append(
            f"Trae {len(otras)} cac:AdditionalDocumentResponse, que los "
            "ejemplos de remisión, anulación y estados de la AEAT no usan, y "
            "no se leen."
        )
    return Incidencia(
        "SPFE-ACUSE-ALCANCE",
        NOTA,
        " ".join(partes),
        campo="Acuse",
        encontrado="DocumentStatus",
    )


def _consulta(raiz, cabecera) -> Incidencia:
    """La respuesta a una consulta: qué dice su cabecera y qué encontró.

    No se dice nada de cada factura, una por una: una consulta por filtro trae
    hasta 1.000 (catálogo 0.1.7, apartado 6.5.3), y lo que trae de cada una
    es su estado, que no es un rechazo ni un fallo. Se cuentan por estado, y
    los estados van tal cual: el catálogo dice que son «los estados finales
    que pueda tener por parte del emisor y/o destinatario», y no publica sus
    códigos. En los ejemplos solo sale ACCEPTED.
    """
    codigo = _texto(cabecera, _ESTADO_DE_LA_CONSULTA)
    motivo = _texto(cabecera, _MOTIVO_DE_LA_CONSULTA)
    dice = f' ("{motivo}")' if motivo else ""
    estados = [_texto(e, "cac:Response/cbc:ResponseCode") or "(sin estado)"
               for e in raiz.findall(_ENCONTRADA, _NS)]
    if not estados:
        cuenta = "no trae ninguna factura."
    else:
        por_estado = Counter(estados)
        if len(por_estado) == 1:
            (estado,) = por_estado
            cuenta = (f"trae {_facturas(len(estados))}, "
                      + ("con" if len(estados) == 1 else "todas con")
                      + f" el estado {estado}.")
        else:
            trozos = [f"{n} con el estado {e}" for e, n in por_estado.items()]
            cuenta = (f"trae {_facturas(len(estados))}: "
                      + ", ".join(trozos[:-1]) + f" y {trozos[-1]}.")
    partes = [
        f"La cabecera no trae cbc:ResponseCode sino cac:Status, con el código "
        f"{codigo or '(vacío)'}{dice}: es la forma de la respuesta a una "
        "consulta de facturas, por identificador o por filtro de fechas, en "
        "los ejemplos de la AEAT del 10-11-2026. Las facturas encontradas van "
        f"en cac:AdditionalDocumentResponse, y esta {cuenta} Según el catálogo "
        "de servicios, de cada factura trae sus datos y los estados finales "
        "que tenga por parte del emisor o del destinatario. Qué quiere decir "
        "cada estado no está publicado, y van tal cual."
    ]
    pagina = _texto(cabecera, _PAGINA)
    if pagina:
        partes.append(
            f"Trae cbc:SequenceID ({pagina}). El catálogo dice que, si hay más "
            "de 1.000 facturas, se piden las siguientes con una clave que "
            "llama SECUENCE_ID, y no dice dónde va: que sea esta no se ha "
            "medido."
        )
    if cabecera.find(_FACTURA, _NS) is None:
        partes.append(
            "El esquema de UBL 2.5 pide al menos un cac:DocumentReference "
            "dentro de cac:DocumentResponse, y esta respuesta no lo trae, como "
            "las de los ejemplos de la AEAT: es el error de forma que sale con "
            "ella."
        )
    return Incidencia(
        "SPFE-ACUSE-CONSULTA",
        NOTA,
        " ".join(partes),
        campo="Cabecera",
        encontrado=codigo or "(vacío)",
    )


def sobre(version: str) -> Incidencia:
    """La nota de un acuse que llegó dentro de un sobre SOAP.

    Lo saca `formato.sacar_del_sobre`, y quien lo valida pone esta nota: el
    acuse, una vez fuera, ya no sabe que venía dentro de nada.
    """
    return Incidencia(
        "SPFE-ACUSE-SOBRE",
        NOTA,
        f"El acuse viene dentro de un sobre SOAP {version} (env:Envelope), y se "
        "ha leído lo que trae en su Body. Así contesta el validador previo de "
        "la AEAT: su WSDL del 29-10-2026 dice que es un servicio SOAP 1.2 "
        "document/literal, sin mensajería ebXML, cuyo Body es el "
        "DocumentStatus, y así viene en su ejemplo del 10-11-2026. Es lo que "
        "su catálogo de servicios (versión 0.1.7, apartado 6.10) llama "
        "devolverlo directamente."
        + (" Este sobre es SOAP 1.1, y ese WSDL dice SOAP 1.2: si viene de "
           "ese validador, no es como él lo describe." if version == "1.1" else "")
        + " Ese validador solo existe en el entorno de pruebas de "
        "la AEAT, y el catálogo dice que validar con él no garantiza que la "
        "factura se acepte después. Del sobre no se mira nada más que dónde "
        "va el acuse; las líneas que citen los errores son las del fichero.",
        campo="Sobre",
        encontrado=f"SOAP {version}",
    )


def _sin_fecha() -> Incidencia:
    return Incidencia(
        "SPFE-ACUSE-FECHA",
        NOTA,
        "Al acuse le falta cbc:IssueDate, su fecha, que el esquema de UBL 2.5 "
        "exige, y sin ella el acuse no pasa su forma. El esquema lo marca en "
        "cac:DocumentResponse, que es lo que viene donde esperaba la fecha, y "
        "por eso su error dice que cac:DocumentResponse no puede ir ahí. El "
        "acuse del ejemplo de remisión que la AEAT publica la lleva desde el "
        "29-10-2026, y la respuesta de ejemplo de su validador previo, desde "
        "el 19-11-2026.",
        campo="cbc:IssueDate",
        esperado="la fecha del acuse, detrás de cbc:ID",
        encontrado="(no está)",
    )


def _cabecera(codigo: str, descripcion: str, estados: list[str],
              distintas: int | None = None) -> list[Incidencia]:
    dice = f' ("{descripcion}")' if descripcion else ""
    if not codigo:
        return [
            Incidencia(
                "SPFE-ACUSE-CABECERA",
                AVISO,
                "La cabecera del acuse no trae su código, el cbc:ResponseCode "
                "de cac:Response, que es el que dice si se aceptó todo lo que "
                "se pedía (200), una parte (406) o nada (400). Lo que dice de "
                "cada factura se lee abajo.",
                campo="Cabecera",
                esperado="200, 406 o 400",
                encontrado="(no está)",
            )
        ]
    if codigo not in CABECERAS:
        return [
            Incidencia(
                "SPFE-ACUSE-CABECERA",
                AVISO,
                f"La cabecera del acuse trae el código {codigo}{dice}, y la "
                "AEAT solo ha publicado tres: 200 si se aceptó todo, 406 si "
                "una parte y 400 si nada. Qué quiere decir "
                "este no se sabe. Lo que dice de cada factura se lee abajo.",
                campo="Cabecera",
                esperado="200, 406 o 400",
                encontrado=codigo,
            )
        ]
    # Se cuenta por el estado y no por lo que quiere decir: «aceptada» es
    # también un estado de la factura en la solución pública (el catálogo
    # 0.1.7: «todas las facturas que se incorporan a la SPFE se consideran
    # inicialmente aceptadas»), y de una factura anulada no se puede decir eso.
    altas = sum(1 for estado in estados if estado == ACEPTADA)
    otras = len(estados) - altas
    repetidas = distintas is not None and distintas < len(estados)
    if repetidas:
        cuenta = (f"El acuse trae {len(estados)} referencias de "
                  f"{_facturas(distintas)}, porque "
                  + ("la misma factura sale" if distintas == 1
                     else "alguna factura sale")
                  + " una vez por cada código que se le da")
    else:
        cuenta = f"El acuse trae {_facturas(len(estados))}"
    # Sin ninguna, «0 facturas, todas con el estado 200» (visto el 12-11-2026).
    if not estados:
        cuenta = "El acuse no trae ninguna factura."
    elif otras == 0:
        cuenta += (", con el estado 200." if altas == 1
                   else ", todas con el estado 200.")
    elif altas == 0:
        cuenta += (", sin el estado 200." if otras == 1
                   else ", ninguna con el estado 200.")
    else:
        cuenta += f": {altas} con el estado 200 y {otras} sin él."
    if repetidas:
        cuenta = cuenta.replace("se le da, ", "se le da: ", 1)
    incidencias = [
        Incidencia(
            "SPFE-ACUSE-RESULTADO",
            NOTA,
            f"La cabecera es {codigo}{dice}: según la AEAT, "
            f"{CABECERAS[codigo]}. {cuenta}",
            campo="Cabecera",
            encontrado=codigo,
        )
    ]
    desacuerdo = _desacuerdo(codigo, altas, otras)
    if desacuerdo:
        incidencias.append(
            Incidencia(
                "SPFE-ACUSE-NO-CUADRA",
                AVISO,
                f"La cabecera y las facturas no dicen lo mismo: la cabecera es "
                f"{codigo}, que quiere decir que {CABECERAS[codigo]}, {desacuerdo} "
                "Lo que vale para cada factura es su estado, que va en su "
                "referencia; la cabecera es un resumen, y aquí no cuadra.",
                campo="Cabecera",
                esperado=_esperado(codigo),
                encontrado=f"{altas} con el estado 200, {otras} sin él",
            )
        )
    return incidencias


def _desacuerdo(codigo: str, altas: int, otras: int) -> str:
    if codigo == "200" and otras:
        return (f"y {otras} de las facturas no tiene{'n' if otras != 1 else ''} "
                "el estado 200.")
    if codigo == "400" and altas:
        return (f"y {altas} de las facturas tiene{'n' if altas != 1 else ''} "
                "el estado 200.")
    if codigo == "406" and not (altas and otras):
        return ("y las facturas tienen todas el estado 200." if altas else
                "y ninguna de las facturas tiene el estado 200.")
    return ""


def _esperado(codigo: str) -> str:
    return {
        "200": "todas las facturas con el estado 200",
        "400": "ninguna factura con el estado 200",
        "406": "unas facturas con el estado 200 y otras no",
    }[codigo]


# Los códigos que no son de la norma europea y se esperan de la solución
# pública. Van antes que las europeas porque `BR-ES-` también empieza por `BR-`.
# Desde el 11-11-2026, también todo `SPFE-` con familia y número: en la
# respuesta de ejemplo del validador previo de la AEAT, del 10-11-2026, salen
# SPFE-CORE-18, SPFE-IDEN-02, SPFE-IDEN-05 y SPFE-REPR-01, y las dos familias
# del medio no estaban en la lista. Los códigos de Glosa-e no llevan números
# (lo guarda `tests/test_paginas_de_codigo.py`), así que no se confunden.
_DE_LA_AEAT = re.compile(
    r"(?<![\w-])(?:SPFE-[A-Z]+-[0-9]+|(?:SPFE-CORE|SPFE-LIST)-[A-Z0-9]+"
    r"|BR-ES(?:-[A-Z0-9]+)+|BR-(?:PAGO|COBRO|IMPAGO|RECHAZO)-[0-9]+)(?![\w-])")
# Las del esquematrón de la norma europea, como `BR-CO-16` o `UBL-SR-43`.
_EUROPEA = re.compile(r"(?<![\w-])(?:BR|UBL)(?:-[A-Z0-9]+)+(?![\w-])")
# La primera frase de una ficha: lo que dice de cualquier factura que incumple
# esa regla, sin lo que explica del porqué.
_PRIMERA_FRASE = re.compile(r"(.+?[.!?])(?=\s|$)", re.S)


# Cómo se nombra la lista en los avisos, con su fecha: si la AEAT la cambia y
# se vuelve a generar, la fecha cambia sola.
# La fecha es la del fichero en el servidor de la AEAT, no la de cuando salió,
# que no se sabe (no estaba el 10-11, estaba el 23-11): por eso no se dice
# «que publicó el».
_LISTA = f"la lista de mensajes de error de la AEAT del {errores_de_la_aeat.PUBLICADA}"
# Lo mínimo que tiene que traer un mensaje antes de su primer hueco para
# reconocerlo en una descripción. Tres generales empiezan por el hueco
# («%s en la línea %s») y casarían con casi cualquier descripción.
_SIN_HUECO = 8


@functools.cache
def _patron(mensaje: str):
    """El mensaje de la lista como patrón: cada `%s`, cualquier texto.

    Casa con el principio de la descripción, que lleva detrás lo que añade la
    solución pública (en sus ejemplos, dos puntos y la ruta del campo).
    """
    limpio = " ".join(mensaje.strip().strip('"').split())
    return re.compile(".*?".join(re.escape(t) for t in limpio.split("%s")), re.S)


def _es_uno_de(descripcion: str, mensajes) -> bool:
    return any(_patron(m).match(descripcion) for m in mensajes)


def _general(descripcion: str) -> str:
    """De cuál de los dos apartados sin regla de la lista es la descripción, o ''.

    Son los dos con que empieza el fichero, y se nombran con su cabecera:
    llamarlos a todos «generales, que no son de ninguna regla» era falso, porque
    en el segundo hay claves con el nombre de una regla (`BR-X-09-...`)."""
    for apartado, filas in (("de validaciones generales", errores_de_la_aeat.GENERALES),
                            ("comunes a las reglas", errores_de_la_aeat.COMUNES)):
        if _es_uno_de(descripcion, [
                m for _, m in filas
                if len(m.strip().strip('"').split("%s")[0].strip()) >= _SIN_HUECO]):
            return apartado
    return ""


def _a_la_vista(mensaje: str) -> str:
    """El mensaje entre comillas: sin sus comillas sueltas, sin el punto final
    y con «…» en cada hueco."""
    return '"' + mensaje.strip().strip('"').strip().rstrip(".").replace("%s", "…") + '"'


def _mensajes(mensajes) -> str:
    if len(mensajes) == 1:
        return f"un mensaje, {_a_la_vista(mensajes[0])}"
    if len(mensajes) <= 3:
        vistos = [_a_la_vista(m) for m in mensajes]
        return f"{len(mensajes)} mensajes: " + ", ".join(vistos[:-1]) + f" y {vistos[-1]}"
    return f"{len(mensajes)} mensajes; el primero, {_a_la_vista(mensajes[0])}"


def _de_la_lista(codigo: str, descripcion: str) -> str:
    """Lo que dice de un código propio de la solución pública la lista de la AEAT."""
    mensajes = errores_de_la_aeat.REGLAS.get(codigo)
    if not mensajes:
        return (f"{codigo} tiene la forma de los códigos de la solución "
                f"pública, pero no está en {_LISTA}: aquí no se traduce, y el "
                "motivo es el que diga la descripción.")
    if descripcion and _es_uno_de(descripcion, mensajes):
        cual = ("su mensaje" if len(mensajes) == 1
                else f"uno de sus {len(mensajes)} mensajes")
        return (f"{codigo} es una regla propia de la solución pública, y la "
                f"descripción es {cual} en {_LISTA}.")
    texto = (f"{codigo} es una regla propia de la solución pública, y {_LISTA} "
             f"le da {_mensajes(mensajes)}.")
    if descripcion:
        apartado = _general(descripcion)
        texto += (" La descripción que trae no es "
                  + ("ese" if len(mensajes) == 1 else "ninguno de ellos")
                  + (f": es uno de los mensajes {apartado} de la lista"
                     if apartado else "")
                  + ". La lista no dice cuándo se usa cada mensaje.")
    return texto


def _regla(estado: str, descripcion: str) -> str:
    """Qué se sabe del código de rechazo de una factura, o nada si no es de ninguna familia.

    Se mira el primero de los textos que traiga un código: el estado manda
    sobre la descripción, que puede citar otras reglas de pasada.
    """
    for texto in (estado, descripcion):
        aeat = _DE_LA_AEAT.search(texto)
        if aeat:
            return _de_la_lista(aeat.group(0), descripcion)
        europea = _EUROPEA.search(texto)
        if europea:
            codigo = europea.group(0)
            ficha = glosario.CODIGOS.get(codigo)
            if not ficha:
                return (
                    f"Es la regla {codigo} de la norma europea, por su nombre, "
                    "pero Glosa-e no la tiene: el motivo es el que diga la "
                    "descripción."
                )
            frase = _PRIMERA_FRASE.match(ficha).group(1)
            return (
                f"Es la regla {codigo} de la norma europea: \"{frase}\" La "
                f"explicación entera, en glosa-e.com/codigo-{codigo}."
            )
    return ""


def _quien(factura) -> str:
    """La factura, dicha por lo que la identifica: NIF, número y fecha."""
    numero = _texto(factura, "cbc:ID")
    fecha = _texto(factura, "cbc:IssueDate")
    nif = _texto(factura, _NIF)
    texto = f"La factura {numero}" if numero else "Una factura sin número"
    if fecha:
        texto += f", del {_fecha(fecha)}"
    if nif:
        texto += f", de {nif}"
    return texto


def _factura(factura) -> Incidencia:
    numero = _texto(factura, "cbc:ID") or "(sin número)"
    estado = _texto(factura, "cbc:DocumentStatusCode")
    descripcion = _texto(factura, "cbc:DocumentDescription")
    localizador = _texto(factura, _LOCALIZADOR)
    dice = f', "{descripcion}"' if descripcion else ""
    if estado == ACEPTADA:
        if localizador:
            despues = (
                " Su localizador es lo que sirve para descargarla después, con "
                "el servicio de descarga por localizador, que la AEAT recomienda "
                "frente a la descarga por identificador: conviene guardarlo."
            )
        else:
            # Ni defecto ni silencio: falta donde el acuse es de una remisión,
            # y viene vacío a propósito en los de anulación y de estados. Cuál
            # de los dos es no lo dice el acuse.
            despues = (
                " No trae localizador, que es lo que lleva cada factura si es el "
                "acuse de una remisión, según el documento de formatos: sin él, "
                "solo se podría descargar por su identificador (NIF, número y "
                "fecha). El acuse no dice a qué servicio contesta, porque eso va "
                "en el sobre ebXML, y en los de anulación y de comunicación de "
                "estados el localizador viene vacío, como en los ejemplos de la "
                "AEAT del 10-11-2026."
            )
        return Incidencia(
            "SPFE-ACUSE-ACEPTADA",
            NOTA,
            f"{_quien(factura)}: la solución pública aceptó lo que se le pedía "
            f"sobre ella (estado {estado}{dice}).{despues}",
            campo=f"Factura {numero}",
            esperado=None,
            encontrado=localizador or "(sin localizador)",
        )
    if estado:
        motivo = f"el acuse le da el estado {estado}{dice}"
    else:
        motivo = "el acuse no le da ningún estado"
    regla = _regla(estado, descripcion) or (
        f"Este código no es de ninguna regla de {_LISTA}, ni de ninguna que "
        "Glosa-e reconozca: el motivo es el que diga la descripción."
        if estado or descripcion else
        "Sin estado no hay código que leer.")
    return Incidencia(
        "SPFE-ACUSE-RECHAZADA",
        AVISO,
        f"{_quien(factura)}: no consta que se aceptara lo que se pedía sobre "
        f"ella, porque {motivo}. {regla}",
        campo=f"Factura {numero}",
        esperado=f"el estado {ACEPTADA}",
        encontrado=estado or "(sin estado)",
    )
