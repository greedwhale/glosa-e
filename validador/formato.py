"""Detección del formato y la versión de una factura electrónica.

El RD 238/2026 admite cuatro formatos estructurados: Facturae, UBL, CII y
EDIFACT. Antes de poder validar nada hay que saber cuál de los cuatro tienes
delante, en qué versión, y si dice ser conforme a la norma europea EN 16931.

Nota de diseño: la versión **no** se deduce solo del namespace. Facturae ha
cambiado de convención de namespace entre versiones y hay documentación que se
contradice sobre la 3.2.1, así que se usa el namespace para identificar la
familia y el campo `SchemaVersion` del propio documento para la versión. Si
aparece un namespace desconocido pero la raíz se llama `Facturae`, se reconoce
la familia igualmente y se informa del namespace no catalogado, en vez de
fallar.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from lxml import etree

from validador import cius_es, identificacion
from validador.identificacion import primero

# --- Namespaces conocidos --------------------------------------------------

NS_FACTURAE: dict[str, str] = {
    "http://www.facturae.es/Facturae/2007/v3.1/Facturae": "3.1",
    "http://www.facturae.es/Facturae/2009/v3.2/Facturae": "3.2",
    "http://www.facturae.es/Facturae/2014/v3.2.1/Facturae": "3.2.1",
    "http://www.facturae.gob.es/formato/Versiones/Facturaev3_2_1.xml": "3.2.1",
    "http://www.facturae.gob.es/formato/Versiones/Facturaev3_2_2.xml": "3.2.2",
}

NS_UBL_FACTURA = "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
NS_UBL_ABONO = "urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2"
NS_UBL_RESPUESTA = "urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2"
NS_UBL_ACUSE = "urn:oasis:names:specification:ubl:schema:xsd:DocumentStatus-2"
NS_UBL_CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"

# Los dos sobres SOAP, el 1.2 del ejemplo del validador previo de la AEAT y el
# 1.1, que es el mismo sobre con otro namespace. Ver `sacar_del_sobre`.
NS_SOAP = {
    "http://www.w3.org/2003/05/soap-envelope": "1.2",
    "http://schemas.xmlsoap.org/soap/envelope/": "1.1",
}

NS_CII = "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
NS_CII_RAM = (
    "urn:un:unece:uncefact:data:standard:"
    "ReusableAggregateBusinessInformationEntity:100"
)

NS_FIRMA = "http://www.w3.org/2000/09/xmldsig#"

# Marcadores de conformidad con la norma europea, tanto en UBL como en CII.
#
# **Son dos y no uno desde mayo de 2026**, que es cuando se publicó la EN
# 16931-1:2026 y se retiró formalmente la de 2017. Las dos ediciones van a
# convivir años: Peppol y todo lo que hay hoy en circulación declaran la de
# 2017, y la solución pública española pide la de 2026
# —`urn:cen.eu:en16931:2026#conformant#urn:aeat.es:spfe:1.0.0:extended`, que
# es el valor literal de la fila BT-24 del anexo I y está en
# `cius_es.ESPECIFICACION`—.
#
# Con un solo marcador, una factura del CIUS español salía «no declara
# conformidad con EN 16931» **por declarar la edición correcta**. No es un
# detalle: BR-01 avisa de eso, y avisar de lo que está bien es peor que
# callarse.
MARCADORES_EN16931 = ("urn:cen.eu:en16931:2017", "urn:cen.eu:en16931:2026")

# El de 2017 a secas, que es el que sigue viéndose en el 99 % de lo que llega
# y el que se enseña como ejemplo cuando falta.
MARCADOR_EN16931 = MARCADORES_EN16931[0]

# El CIUS del borrador de abril, que no llegó al BOE. La orden del 05-10-2026
# fija otro identificador (`cius_es.ESPECIFICACION`, de su fila BT-24), y el
# de abril se sigue reconociendo por este trozo para medirlo y poder decir que
# ya no vale: `SPFE-ESPECIFICACION` sale en ERROR. Sin él, una factura escrita
# con el borrador saldría sin una regla del anexo y sin que nada lo dijera.
MARCADOR_CIUS_ES = "urn:aeat.es:CIUS-ES-SPFE"

# El identificador de la orden se reconoce **entero**, y no por un trozo.
#
# Lo fijó la orden (BOE del 05-10-2026) en su fila BT-24, letra a letra, y no
# es el del borrador:
#
# | Dónde | Identificador |
# |---|---|
# | el borrador de abril | `urn:cen.eu:en16931:2026#compliant#urn:aeat.es:CIUS-ES-SPFE:1.0.0` |
# | la orden | `urn:cen.eu:en16931:2026#conformant#urn:aeat.es:spfe:1.0.0:extended` |
#
# `MARCADOR_CIUS_ES` no está en el segundo, y medido: una factura escrita con
# el identificador nuevo **no se reconocía** como de la solución
# pública. No se le aplicaba ni una regla del anexo y nada lo decía, así que
# una rectificativa que no dice qué rectifica salía «sin errores»; y sin
# `UBLVersionID` se suponía la 2.1, con lo que unas líneas de cobro, que solo
# existen en la 2.5, salían «cambiadas de sitio». El fallo de siempre: todo
# verde, y no es lo que crees haber probado.
#
# Un trozo ancho daría por de la solución pública cualquier cosa que nombre a
# la AEAT, y la orden da un valor, no un patrón. Lo que nombre a la AEAT sin
# ser ninguno de los dos no se calla tampoco: lo avisa `solucion_publica` (ver
# `NOMBRA_A_LA_AEAT`).
#
# Que `#conformant#` marque una extensión de la norma y `#compliant#` un CIUS
# es como lo usan otros: Factur-X declara su perfil EXTENDED con
# `#conformant#…:extended` y los demás con `#compliant#` (visto el 05-10-2026
# en `Profiles.java` de mustangproject), y XRechnung, su extensión con
# `#conformant#` (en su esquematrón). El texto de la EN 16931-1 que lo define
# no se ha podido leer. La orden declara su formato como extensión y no como
# CIUS; aquí no cambia nada, se mide igual.

# Lo que llevan delante los dos identificadores de la AEAT, el de la orden y
# el del borrador. No identifica la solución pública: sirve para no callarse ante
# un tercero que no sea ninguno de los dos, y para saber que lo que lo declara
# va en UBL 2.5 cuando no declara versión.
NOMBRA_A_LA_AEAT = "urn:aeat.es:"


def declara_la_solucion_publica(perfil: str | None) -> bool:
    """Si el `CustomizationID` es de la solución pública: el de la orden o el de abril.

    El de la orden, por el valor entero. El del borrador de abril, por el
    trozo que nombra a su CIUS, con cualquier edición de la norma o versión
    del CIUS: se le mide igual, y `SPFE-ESPECIFICACION` dice que no es el que
    fija la orden.
    """
    return bool(perfil) and (
        perfil.strip() == cius_es.ESPECIFICACION or MARCADOR_CIUS_ES in perfil
    )


def _supone_ubl_25(perfil: str | None) -> bool:
    """Sin `UBLVersionID`, si lo que declara es de la AEAT.

    Basta con que nombre a la AEAT, y no hace falta que sea uno de los dos
    identificadores conocidos: la referencia de la solución pública es UBL
    2.5, así que un tercero de la AEAT sin versión es mucho más probable que
    sea 2.5 que 2.1. Suponer 2.1 era lo que hacía salir «cambiadas de sitio» unas
    líneas de cobro que en la 2.1 no existen.
    """
    return bool(perfil) and NOMBRA_A_LA_AEAT in perfil

# Familias
FACTURAE = "Facturae"
UBL = "UBL"
CII = "CII"
EDIFACT = "EDIFACT"

# El `ApplicationResponse` de UBL: una respuesta a otro documento (aceptada,
# rechazada, en trámite). **Es UBL pero no es una factura**, y por eso no lleva
# `UBL` como familia: hay nueve sitios que deciden por `familia == UBL` y todos
# suponen una factura, así que una respuesta con esa familia recibía, medido
# con una que valida contra su esquema, 16 errores que no le tocan: `XSD-RAIZ`,
# 13 reglas `BR-*` y dos `CU-*`. Con una familia propia, todo `if familia == X`
# y todo `SINTAXIS.get(familia)` contestan «no me toca», que es lo que hay que
# contestar; y lo único que hay que enseñar a mirarla es el esquema y la firma.
#
# El nombre es el del elemento raíz y no «respuesta a factura»: el mismo
# documento sirve para lo que Peppol llama respuesta de mensaje o de factura, y
# para el mensaje de anulación de la solución pública, cuyo texto no está
# publicado. Reconocerlo no es saber de cuál es.
RESPUESTA = "ApplicationResponse"

# El `DocumentStatus` de UBL: el acuse con que la solución pública contesta a
# todos sus servicios menos a las descargas (documento de formatos de la AEAT,
# versión 0.1.2 del 20-10-2026, apartado 5.1.1). Tampoco es una factura, y por
# lo mismo que `RESPUESTA` lleva familia propia: hasta el 26-10-2026 no se
# reconocía, y el acuse del ejemplo oficial salía SIN COMPROBAR. Lo que se le
# mide está en `acuses`.
ACUSE = "DocumentStatus"

# Los documentos de UBL que contestan a otro y no son facturas. Lo que decide
# «a esto no le toca, porque no es una factura» pregunta por esta tupla y no
# por cada familia: con dos, la que se olvide recibe las reglas de factura.
RESPUESTAS = (RESPUESTA, ACUSE)

# La cabecera de mensaje: UNH+referencia+TIPO:D:96A:UN. De ahí sale el tipo
# de mensaje y la versión del directorio. Y el BGM, de donde sale si es una
# factura o un abono. Los saltos de línea entre segmentos son opcionales: unos
# ficheros vienen en una sola tira y otros con un segmento por línea. Sin
# admitir los dos, la mitad de las facturas se quedaban sin tipo de documento.
#
# **Los separadores no se dan por supuestos.** Estaban escritos aquí a pelo
# —`+` entre elementos, `:` entre componentes, `'` al final del segmento—, que
# son los de por defecto de ISO 9735 y los que usa casi todo el mundo. Pero un
# fichero puede declarar los suyos en el UNA, que es para lo que existe, y
# entonces aquí no casaba nada: la detección contestaba «Mensaje EDIFACT, pero
# sin cabecera UNH: no se ve de qué tipo es», que es **falso** —el partidor de
# `edifact.py` sí lo encuentra, porque él sí lee el UNA— y además dejaba la
# versión y el tipo de documento en blanco. Medido el 22-09-2026 sobre la
# factura de W.S. Hein del corpus, que declara `UNA^<.? >`: familia EDIFACT,
# versión None, tipo None. Es el único de los 64 ficheros ajenos con
# separadores propios, y por eso esto aguantó tanto sin verse.
@lru_cache(maxsize=16)
def _regex_edifact(componente: str, elemento: str, terminador: str):
    """La de la cabecera, montada con los separadores de este fichero.

    Eran dos, y la del BGM se cambió por `_buscar_bgm`: ver allí por qué.
    """
    comp = re.escape(componente.encode("latin-1"))
    elem = re.escape(elemento.encode("latin-1"))
    fin = re.escape(terminador.encode("latin-1"))
    unh = re.compile(
        rb"UNH" + elem + rb"[^" + elem + rb"]*" + elem + rb"([A-Z]{6})("
        + comp + rb"[^" + fin + rb"]*)?",
        re.IGNORECASE,
    )
    return unh


@lru_cache(maxsize=16)
def _regex_bgm(elemento: str):
    return re.compile(
        rb"BGM" + re.escape(elemento.encode("latin-1")) + rb"([0-9]{3})",
        re.IGNORECASE,
    )


_BLANCOS = b" \t\n\r\f\v"  # los de `\s` en una expresión de bytes


def _buscar_bgm(datos: bytes, elemento: str, terminador: str) -> bytes | None:
    r"""El código del primer BGM que empieza un segmento, o `None`.

    Dice lo mismo que la expresión de antes, `(?:^|[fin\r\n])\s*BGM...`: un
    BGM al principio, o detrás de un terminador o de un salto de línea, con
    los blancos que sea en medio. Esa expresión retrocedía: en cada salto de
    línea, `\s*` se tragaba todos los blancos que venían detrás, no encontraba
    el BGM y volvía hacia atrás de uno en uno. Con el doble de saltos tardaba
    cuatro veces más; medido, 3,1 s con 20.000 saltos, y un fichero que empieza
    por `UNH` seguido de 1 MB de saltos de línea eran unas dos horas con la
    pestaña congelada (en HALLAZGOS). Aquí se busca el BGM y se mira hacia
    atrás desde él, por los blancos que tiene delante y nada más: cada blanco
    se mira una vez, y la búsqueda es lineal.
    """
    fin = terminador.encode("latin-1")
    for hallado in _regex_bgm(elemento).finditer(datos):
        inicio = atras = hallado.start()
        while atras > 0 and datos[atras - 1] in _BLANCOS:
            atras -= 1
        blancos = datos[atras:inicio]
        if (atras == 0 or datos[atras - 1:atras] == fin
                or b"\n" in blancos or b"\r" in blancos):
            return hallado.group(1)
    return None


def _separadores(datos: bytes) -> tuple[str, str, str]:
    """Componente, elemento y terminador, según el UNA si lo hay.

    Quien sabe leer un UNA es `edifact.py`, y se le pregunta a él en vez de
    escribirlo otra vez aquí. La importación va dentro porque `edifact.py`
    importa de este módulo y al revés habría un ciclo.

    Se le dan los primeros bytes y no el fichero entero: el UNA, si está, son
    los nueve primeros caracteres, y `cuantos_de_servicio` necesita ver el UNB
    que viene detrás para saber si el UNA trae cinco caracteres o seis.
    """
    from validador.edifact import servicio_de

    cabeza = sin_marca(datos)[:64].decode("latin-1", errors="replace")
    servicio, _ = servicio_de(cabeza)
    return servicio.componente, servicio.elemento, servicio.terminador
_RE_EDIFACT_DIR = re.compile(rb"([0-9]{2}[A-Z])", re.IGNORECASE)
# En EDIFACT el perfil no va en un campo suyo: viaja dentro de un FTX de
# texto libre, asi que se busca en los bytes. Los dos marcadores, por lo
# mismo que arriba.
_MARCADORES_EDIFACT = tuple(
    m.encode("latin-1") for m in MARCADORES_EN16931
)

# En EDIFACT el tipo va en el mismo código que en CII: 380 factura, 381 abono.
_TIPOS_EDIFACT = {b"380": "factura", b"381": "abono"}


def _version_edifact(bruto: bytes | None) -> str | None:
    """La versión del directorio, «96A» o «14B», de donde venga."""
    if not bruto:
        return None
    encontrado = _RE_EDIFACT_DIR.search(bruto)
    return encontrado.group(1).decode("latin-1").upper() if encontrado else None


# En qué queda la firma del documento después de mirarla. Los tres estados
# viven aquí, y no en `firma.py`, porque quien los escribe es la línea de
# estado de `Deteccion` y `firma.py` ya importa de este módulo: al revés habría
# un ciclo de importación.
FIRMA_EN_PIE = "en pie"
FIRMA_SIN_COMPROBAR = "sin comprobar"
FIRMA_ROTA = "rota"

# Lo que sale en la línea de estado por cada uno. `None` es el cuarto caso y no
# es lo mismo que «sin comprobar»: significa que nadie ha llegado a mirarlas
# —una detección a secas, sin validar—, y por eso dice solo lo que se ve.
#
# Antes había una sola etiqueta, «· firmado», y salía por el mero hecho de que
# el documento trajera un bloque `Signature`. Una factura con una firma
# falsificada —un algoritmo inventado, que no se puede comprobar— se leía
# «Facturae v3.2.2 (factura) · firmado — sin errores», y ese «firmado» al lado
# de «sin errores» es justo lo que este proyecto no puede decir.
_ETIQUETA_FIRMA = {
    FIRMA_EN_PIE: "· firmado",
    FIRMA_SIN_COMPROBAR: "· firma sin comprobar",
    FIRMA_ROTA: "· firma que no se sostiene",
    None: "· con firma",
}


@dataclass(frozen=True)
class Deteccion:
    """Lo que se ha podido averiguar sobre un documento."""

    familia: str | None = None
    version: str | None = None
    tipo_documento: str | None = None  # "factura" o "abono"; ninguno en una respuesta
    # El código del tipo, tal cual lo trae el documento: el BT-3 (380, 381,
    # 384...) en UBL, CII y EDIFACT; en Facturae, el tipo y la clase ("FC OO"),
    # si todas las facturas del fichero llevan los mismos. "factura" no basta
    # para leer un lote: una rectificativa 384 es "factura" en UBL, y es justo
    # la que hay que separar. Va crudo; quien lo enseñe fuera lo filtra (ver
    # `factura._tipo_que_se_cuenta`).
    codigo_tipo: str | None = None
    perfil: str | None = None
    conforme_en16931: bool = False
    firmado: bool = False
    namespace: str | None = None
    motivo: str = ""

    def __bool__(self) -> bool:
        return self.familia is not None

    def resumen(self, firma: str | None = None) -> str:
        """Una línea legible, para logs y para el informe al usuario.

        `firma` es en qué quedó la firma al comprobarla, que aquí no se sabe
        —esto es la detección, y la detección solo ve que hay un bloque de
        firma—. Lo trae quien sí lo sabe: `Informe.resumen`. Ver
        `_ETIQUETA_FIRMA`.
        """
        if not self:
            return f"Formato no reconocido: {self.motivo}"
        partes = [self.familia]
        if self.version:
            partes.append(f"v{self.version}")
        if self.tipo_documento:
            partes.append(f"({self.tipo_documento})")
        if self.conforme_en16931:
            # «Dice seguir» y no «conforme». Esto es la **detección**: lo único
            # que se ha mirado es el identificador de perfil que el documento
            # lleva escrito, y eso lo pone quien la emite. Decía «· conforme
            # EN 16931» y salía igual en una factura con dos errores de esa
            # misma norma —«UBL v2.1 (factura) · conforme EN 16931 — 2
            # error(es)»—, que es la línea contradiciéndose a sí misma en ocho
            # palabras. Si cumple o no lo dicen los errores, no esta etiqueta.
            partes.append("· dice seguir EN 16931")
        if self.firmado:
            partes.append(_ETIQUETA_FIRMA[firma])
        return " ".join(partes)


def parser() -> etree.XMLParser:
    """Parser endurecido para XML que llega de fuera.

    Sin resolución de entidades ni acceso a red: un fichero subido por un
    tercero no debe poder leer ficheros del servidor ni hacer peticiones
    salientes.
    """
    return etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        huge_tree=False,
        recover=False,
    )


# `string()` de XPath, que es lo que la norma llama el valor de un elemento:
# el texto de dentro y el de todos sus hijos, sin comentarios. **Todo valor del
# documento se lee con esto y no con `.text`**, y no es cuestión de gusto.
# `.text` es solo el trozo anterior al primer hijo, y un comentario es un hijo:
# en `<InvoiceNumber>1<!-- -->23</InvoiceNumber>` vale «1». La firma, en
# cambio, no ve el comentario, porque la canonicalización habitual lo quita
# antes de calcular el resumen. Con `.text` un tercero sin clave cambiaba lo que
# leían las reglas sin romper la firma. Lo encontró el escaneo de seguridad del
# 01 al 03-11-2026 en tres sitios, y leían igual 38 líneas de 14 módulos; lo
# vigila `tests/test_comentarios_en_lo_firmado.py`.
#
# Lo que no se hace es quitar los comentarios en `parser()`: una firma con
# `#WithComments` sí los cubre, y quitarlos daría por rota una firma buena.
#
# Se compila una vez por hilo —se llamaba 4.800 veces en una factura de 800
# líneas— porque un `XPath` compilado no se comparte entre hilos.
_COMO_TEXTO = threading.local()


def como_texto(nodo) -> str:
    """El `string()` de un nodo: su valor, con los comentarios fuera."""
    cual = getattr(_COMO_TEXTO, "ruta", None)
    if cual is None:
        cual = _COMO_TEXTO.ruta = etree.XPath("string()")
    return cual(nodo)


def entidades_sin_resolver(raiz) -> list[str]:
    """Los elementos cuyo contenido es una entidad que aquí no se expande.

    Viene de `parser()`, que lleva `resolve_entities=False` para que un fichero
    de un tercero no pueda leerse ficheros del servidor. La decisión es buena y
    tiene un efecto que hay que decir: donde el documento escribió `&monto;`,
    el árbol se queda con un nodo de referencia y el `.text` del elemento vale
    `None`. Medido el 21-09-2026 sobre un Facturae con
    `<!ENTITY monto "1.00">`: el `TotalAmount` se lee vacío, no «1.00».

    Eso es peor que una caída. Un importe que desaparece no se nota: la factura
    sale sin ese dato y las reglas se quejan —o no— de algo que el documento sí
    dice. Y el documento no es recuperable leyéndolo de otra manera, porque el
    siguiente que lo abra puede expandir la entidad y leer un importe distinto
    del que hemos leído aquí: una factura que dice dos cosas según quién la
    abra no dice ninguna.

    Devuelve los nombres de los elementos afectados, sin repetir y en el orden
    del documento, para poder nombrarlos en la queja.
    """
    if raiz is None:
        return []
    afectados: list[str] = []
    for nodo in raiz.iter():
        if not isinstance(nodo, etree._Entity):
            continue
        padre = nodo.getparent()
        nombre = _partir_nombre(padre.tag)[1] if padre is not None else "(raíz)"
        if nombre not in afectados:
            afectados.append(nombre)
    return afectados


# Nombre anterior, cuando el parser era privado de este módulo. Se mantiene
# porque lo usan los tests de seguridad y no cuesta nada.
_parser = parser


def _partir_nombre(etiqueta: str) -> tuple[str | None, str]:
    """Separa '{namespace}nombre' en sus dos partes."""
    if etiqueta.startswith("{"):
        namespace, _, nombre = etiqueta[1:].partition("}")
        return namespace, nombre
    return None, etiqueta


def _texto(raiz: etree._Element, ruta: str, espacios: dict[str, str]) -> str | None:
    encontrados = raiz.xpath(ruta, namespaces=espacios)
    if not encontrados:
        return None
    valor = encontrados[0]
    texto = valor if isinstance(valor, str) else como_texto(valor)
    texto = texto.strip()
    return texto or None


def _tiene_firma(raiz: etree._Element) -> bool:
    return bool(raiz.xpath("//ds:Signature", namespaces={"ds": NS_FIRMA}))


def _detectar_facturae(raiz, namespace, hechos) -> Deteccion:
    version = primero(hechos.versiones)
    version_ns = NS_FACTURAE.get(namespace or "")

    if version and version_ns and version != version_ns:
        motivo = (
            f"El documento declara SchemaVersion {version} pero su namespace "
            f"corresponde a la versión {version_ns}. Se toma SchemaVersion."
        )
    elif not version and version_ns:
        version = version_ns
        motivo = "Versión deducida del namespace: el documento no trae SchemaVersion."
    elif version and not version_ns:
        motivo = (
            f"Namespace no catalogado ({namespace}). "
            f"Versión tomada de SchemaVersion."
        )
    elif version:
        motivo = "Formato reconocido."
    else:
        motivo = (
            "Se reconoce como Facturae por el elemento raíz, pero no trae "
            "SchemaVersion ni un namespace conocido."
        )

    # En Facturae el tipo va en cada factura, no en la cabecera. Si hay al
    # menos un documento rectificativo, se marca como abono.
    tipo = None
    if hechos.tipos:
        rectifica = any("RECTIFICATIVA" in t.original.upper() for t in hechos.tipos)
        tipo = "abono" if rectifica else "factura"
    parejas = {
        " ".join((primero(c.tipos) or "", primero(c.clases) or ""))
        for c in hechos.cabeceras
    }

    return Deteccion(
        familia=FACTURAE,
        version=version,
        tipo_documento=tipo,
        codigo_tipo=parejas.pop() if len(parejas) == 1 else None,
        perfil=None,
        conforme_en16931=False,  # Facturae es formato nacional, no CIUS de EN 16931
        firmado=_tiene_firma(raiz),
        namespace=namespace,
        motivo=motivo,
    )


def _declara_en16931(hechos):
    """Una extensión declara una base. Un sufijo arbitrario no la declara."""
    if len(hechos.especificaciones or ()) != 1:
        return False
    valor = primero(hechos.especificaciones) or ""
    base, separador, resto = valor.partition("#")
    return base in MARCADORES_EN16931 and (
        not separador or resto.startswith(("compliant#", "conformant#")))


def _detectar_ubl(raiz, namespace, nombre, hechos) -> Deteccion:
    perfil = primero(hechos.especificaciones)
    version = primero(hechos.versiones)
    # Lo que el documento declara manda siempre. Cuando no declara nada hay
    # que suponer, y la suposición no es la misma para todos: un documento que
    # dice ser de la solución pública **se supone UBL 2.5**, porque es la
    # referencia de la SPFE y porque media docena de sus campos —los que
    # cuelgan de `CollectionInvoiceLine`: suplidos, minoraciones, recargo de
    # equivalencia, régimen de grupo— usan elementos que en UBL 2.1 no
    # existen. Comprobado contra los dos esquemas.
    #
    # Hasta el 29-10-2026 esto decía que la SPFE no admite otra versión, y
    # no es así: su documento de validaciones (versión 0.1.0, apartado 4.1)
    # admite versiones anteriores si el documento cumple el contenido mínimo
    # del anexo I. Una factura que declara la 2.1 se mide con la 2.1, como
    # cualquier otra; si usa algo de la 2.5, lo dice `XSD-VERSION`.
    #
    # Suponer 2.1 ahí no era una imprecisión: mandaba a comprobar la factura
    # contra un esquema que la rechaza entera, y el informe habría acusado de
    # inventarse elementos a una factura correcta.
    #
    # Y volvió a pasar con el identificador que fijó la orden: la defensa
    # colgaba de la cadena del CIUS de abril, y la orden declara otro. Ahora cuelga de que nombre a la AEAT
    # (`_supone_ubl_25`), que es lo que de verdad dice «solución pública».
    if version:
        motivo = "Formato reconocido."
    elif _supone_ubl_25(perfil):
        version = "2.5"
        motivo = (
            "Sin UBLVersionID, pero declara una especificación de la AEAT, y "
            "la referencia de la solución pública es UBL 2.5."
        )
    else:
        version = "2.1"
        motivo = "Sin UBLVersionID; se asume UBL 2.1, que es lo habitual."
    return Deteccion(
        familia=UBL,
        version=version,
        tipo_documento="abono" if nombre == "CreditNote" else "factura",
        codigo_tipo=primero(hechos.tipos),
        perfil=perfil,
        conforme_en16931=_declara_en16931(hechos),
        firmado=_tiene_firma(raiz),
        namespace=namespace,
        motivo=motivo,
    )


def _detectar_respuesta(raiz: etree._Element, namespace: str) -> Deteccion:
    """Un `ApplicationResponse`: se reconoce, y se dice hasta dónde.

    Sin `tipo_documento`, porque no es ni factura ni abono, y sin
    `conforme_en16931`, que no puede ser cierto de un documento al que esa
    norma no se aplica. Declarar el `CustomizationID` de una factura no la hace
    factura: sigue sin traer nada de lo que esa norma pide.

    La versión se deduce igual que en `_detectar_ubl`, a propósito: una sola
    regla para todo lo que es UBL. Sin `UBLVersionID`, la 2.1, salvo que
    declare una especificación de la AEAT, porque la referencia de la
    solución pública es UBL 2.5. Que
    una respuesta de verdad lo declare es una suposición: la tabla del mensaje
    de anulación, en el anexo I de la orden publicada el 05-10-2026, no dice
    qué identificador de especificación lleva, ni si lleva alguno. Con el
    paquete de hoy da igual, porque de
    la 2.1 se sube a la 2.5 (ver `esquema._VERSIONES_UBL`); cambia la versión
    que dice el informe y el nombre del esquema que pide si falta.
    """
    espacios = {"cbc": NS_UBL_CBC}
    perfil = _texto(raiz, "./cbc:CustomizationID", espacios)
    version = _texto(raiz, "./cbc:UBLVersionID", espacios)
    if version:
        motivo = "Formato reconocido."
    elif _supone_ubl_25(perfil):
        version = "2.5"
        motivo = (
            "Sin UBLVersionID, pero declara una especificación de la AEAT, y "
            "la referencia de la solución pública es UBL 2.5."
        )
    else:
        version = "2.1"
        motivo = "Sin UBLVersionID; se asume UBL 2.1, que es lo habitual."
    return Deteccion(
        familia=RESPUESTA,
        version=version,
        tipo_documento=None,
        perfil=perfil,
        conforme_en16931=False,
        firmado=_tiene_firma(raiz),
        namespace=namespace,
        motivo=motivo,
    )


def _detectar_acuse(raiz: etree._Element, namespace: str) -> Deteccion:
    """Un `DocumentStatus`, el acuse de la solución pública.

    Como una respuesta: ni factura ni abono, y sin `conforme_en16931`. Sin
    `UBLVersionID` es de la 2.5, y no de la 2.1 como lo demás: quien contesta
    con `DocumentStatus` es la solución pública, cuya referencia es UBL 2.5,
    y el acuse del ejemplo oficial no lleva ni versión ni especificación. Va
    aparte de `_detectar_respuesta`, con su familia escrita, para que
    `test_respuesta` la vea al recorrer este fichero.
    """
    espacios = {"cbc": NS_UBL_CBC}
    version = _texto(raiz, "./cbc:UBLVersionID", espacios)
    if version:
        motivo = "Formato reconocido."
    else:
        version = "2.5"
        motivo = (
            "Sin UBLVersionID; se asume UBL 2.5, porque quien contesta con "
            "DocumentStatus es la solución pública, y esa es su referencia."
        )
    return Deteccion(
        familia=ACUSE,
        version=version,
        tipo_documento=None,
        perfil=_texto(raiz, "./cbc:CustomizationID", espacios),
        conforme_en16931=False,
        firmado=_tiene_firma(raiz),
        namespace=namespace,
        motivo=motivo,
    )


def _detectar_cii(raiz, namespace, hechos) -> Deteccion:
    perfil = primero(hechos.especificaciones)
    codigo = primero(hechos.tipos)
    tipo = {"380": "factura", "381": "abono"}.get(codigo or "")
    return Deteccion(
        familia=CII,
        version="D16B",
        tipo_documento=tipo,
        codigo_tipo=codigo,
        perfil=perfil,
        conforme_en16931=_declara_en16931(hechos),
        firmado=_tiene_firma(raiz),
        namespace=namespace,
        motivo="Formato reconocido."
        if perfil
        else "Sin perfil declarado: no dice a qué guía se ajusta.",
    )


# La marca de orden de bytes de UTF-8. La pone delante el Bloc de notas de
# Windows al «Guardar como UTF-8», y también Excel al exportar: no es un error
# de quien manda la factura, es lo que hace su editor.
#
# En XML da igual —el parser la reconoce y la salta— y en EDIFACT no: la tira
# empieza por UNA, UNB o UNH y con tres bytes delante deja de empezar por
# ninguna de las tres. El fichero se caía al otro lado —«no es XML válido y
# tampoco EDIFACT»— y no se comprobaba nada de nada.
#
# Solo la de UTF-8: un EDIFACT en UTF-16 vendría lleno de bytes cero y eso no
# es esto, es otro problema y se vería.
MARCA_DE_BYTES = b"\xef\xbb\xbf"


def sin_marca(datos: bytes) -> bytes:
    """Los bytes sin la marca de orden de UTF-8, si la traían."""
    return datos[len(MARCA_DE_BYTES):] if datos.startswith(MARCA_DE_BYTES) else datos


def _detectar_edifact(datos: bytes) -> Deteccion | None:
    """El EDIFACT de toda la vida: una tira de segmentos, no XML."""
    cabeza = sin_marca(datos).lstrip()[:3].upper()
    if cabeza not in (b"UNA", b"UNB", b"UNH"):
        return None
    separadores = _separadores(datos)
    re_unh = _regex_edifact(*separadores)
    encontrado = re_unh.search(datos)
    if encontrado is None:
        return Deteccion(
            familia=EDIFACT,
            motivo="Mensaje EDIFACT, pero sin cabecera UNH: no se ve de qué "
            "tipo es.",
        )
    tipo = encontrado.group(1).decode("latin-1").upper()
    # Una vez y no dos: antes se buscaba para el tipo y otra vez para el código.
    bgm = _buscar_bgm(datos, separadores[1], separadores[2]) if tipo == "INVOIC" else None
    if tipo != "INVOIC":
        return Deteccion(
            familia=EDIFACT,
            version=_version_edifact(encontrado.group(2)),
            motivo=f"Mensaje EDIFACT de tipo {tipo}, que no es una factura. "
            "El mensaje de factura es el INVOIC.",
        )
    return Deteccion(
        familia=EDIFACT,
        version=_version_edifact(encontrado.group(2)),
        tipo_documento=_TIPOS_EDIFACT.get(bgm or b"", None),
        codigo_tipo=(bgm or b"").decode("latin-1") or None,
        conforme_en16931=any(m in datos for m in _MARCADORES_EDIFACT),
        motivo="Formato reconocido.",
    )


def _detectar_edifact_xml(raiz, nombre, hechos, perfil) -> Deteccion:
    """El mismo EDIFACT escrito como XML, que es la forma de ISO 20625.

    Es la que publica la Comisión Europea en sus ejemplos de EN 16931, y
    hasta ahora salía por la puerta de «formato no reconocido»: el validador
    decía no saber qué era un fichero que es justamente uno de los cuatro
    formatos que admite la ley, y encima el de referencia.
    """
    codigo = primero(hechos.tipos)
    directorio = primero(hechos.versiones)
    familia_mensaje = (primero(hechos.mensajes) or "").upper()
    if nombre != "M_INVOIC" and familia_mensaje != "INVOIC":
        return Deteccion(
            familia=EDIFACT,
            version=_version_edifact(
                (directorio or "").encode("latin-1")
            ),
            motivo=f"Mensaje EDIFACT en XML de tipo {familia_mensaje or nombre}, "
            "que no es una factura.",
        )
    return Deteccion(
        familia=EDIFACT,
        version=_version_edifact((directorio or "").encode("latin-1")),
        tipo_documento=_TIPOS_EDIFACT.get((codigo or "").encode("latin-1")),
        codigo_tipo=codigo,
        perfil=perfil,
        conforme_en16931=bool(perfil and perfil.startswith(MARCADORES_EN16931)),
        firmado=_tiene_firma(raiz),
        motivo="Formato reconocido."
        if perfil
        else "Sin perfil declarado: no dice a qué guía se ajusta.",
    )


# --- Cuando el XML ni siquiera abre ----------------------------------------
#
# libxml2 explica bien por qué no abre, pero lo explica en inglés y con sus
# palabras —«Premature end of data in tag FileHeader», «xmlParseEntityRef: no
# name»—, y eso se iba entero al informe. Medido el 22-09-2026 sobre los 172
# ficheros ajenos de los tres corpus: **cero**. Sólo sale con un fichero roto,
# que es justo cuando quien lo recibe menos sabe qué mirar, y por eso llevaba
# tanto sin verse.
#
# La traducción se cuelga del **código** del error y no de su frase. El código
# es la enumeración de libxml2 y no cambia; la frase es texto y cambia entre
# versiones, y este proyecto fija la suya pero la del navegador es otra —lxml
# 6.1.2 aquí, 6.0.2 en Pyodide—. Del mensaje sólo se saca el nombre del
# elemento cuando lo trae, con una expresión por código: si algún día deja de
# casar, se pierde el nombre y queda la explicación, que es la degradación
# correcta.
#
# Los quince están medidos rompiendo un XML de veinticinco maneras distintas;
# lo que no salga de ahí cae en el remate, que pasa las palabras de libxml2
# diciendo que son suyas en vez de hacerlas pasar por nuestras.

_NOMBRE_EN_TAG = re.compile(r"in tag (\S+)")
_NOMBRE_EN_CIERRE = re.compile(r"mismatch: (\S+)")
_NOMBRE_EN_INICIO = re.compile(r"end of Start Tag (\S+)")
_NOMBRE_DE_ATRIBUTO = re.compile(r"Attribute (\S+) redefined")
_NOMBRE_DE_ENTIDAD = re.compile(r"Entity '([^']+)'")
_NOMBRE_DE_PREFIJO = re.compile(r"Namespace prefix (\S+)")
_NOMBRE_DE_CODIFICACION = re.compile(r"Unsupported encoding (\S+)")

# nombre del error en libxml2 -> (qué decir, de dónde sacar el nombre del
# elemento si el mensaje lo trae)
_NO_ABRE: dict[str, tuple[str, "re.Pattern[str] | None"]] = {
    "ERR_DOCUMENT_EMPTY": (
        "el fichero no empieza por el signo <, así que donde tenía que ir la primera "
        "etiqueta hay otra cosa. Un PDF, un ZIP, un correo o un texto suelto "
        "no son una factura en XML.", None),
    "ERR_TAG_NOT_FINISHED": (
        "una etiqueta{nombre} se abre y el fichero se acaba sin cerrarla. Suele "
        "ser una copia o una descarga a medias.", _NOMBRE_EN_TAG),
    # Este no salía aquí y sí en el navegador: el mismo fichero cortado a
    # medias da ERR_TAG_NOT_FINISHED con libxml2 6.1.2 y ERR_LTSLASH_REQUIRED
    # con el 6.0.2 que lleva Pyodide. Es la razón de que esto se cuelgue del
    # código y no de la frase, y de que haya remate: se vio soltándole los
    # veintidós ficheros rotos a la página, no leyendo el código.
    "ERR_LTSLASH_REQUIRED": (
        "se esperaba el cierre de una etiqueta (un </) y no está. Suele ser "
        "una copia o una descarga a medias.", None),
    "ERR_GT_REQUIRED": (
        "una etiqueta{nombre} se queda sin su signo de cierre, >.", _NOMBRE_EN_INICIO),
    "ERR_TAG_NAME_MISMATCH": (
        "una etiqueta{nombre} se cierra con un nombre distinto del que se "
        "abrió. En XML las dos tienen que decir lo mismo.", _NOMBRE_EN_CIERRE),
    "ERR_NAME_REQUIRED": (
        "después de un signo & o < tiene que venir un nombre, y aquí no lo "
        "hay. Si forman parte del texto de la factura, van escritos &amp; y "
        "&lt;.", None),
    "ERR_ATTRIBUTE_NOT_STARTED": (
        "el valor de un atributo va entre comillas y aquí no las lleva.", None),
    "ERR_ATTRIBUTE_REDEFINED": (
        "el mismo atributo{nombre} está puesto dos veces en la misma etiqueta.",
        _NOMBRE_DE_ATRIBUTO),
    "ERR_UNDECLARED_ENTITY": (
        "el documento usa una entidad{nombre} que no declara en ninguna parte.",
        _NOMBRE_DE_ENTIDAD),
    "ERR_DOCUMENT_END": (
        "hay contenido después de donde el documento tenía que acabar. Un XML "
        "lleva un solo elemento raíz y todo lo demás va dentro.", None),
    "NS_ERR_UNDEFINED_NAMESPACE": (
        "se usa un prefijo de espacio de nombres{nombre} que no se declara en "
        "ninguna parte.", _NOMBRE_DE_PREFIJO),
    "ERR_COMMENT_NOT_FINISHED": (
        "hay un comentario que se abre con <!-- y no se cierra con -->.",
        None),
    "ERR_CDATA_NOT_FINISHED": (
        "hay una sección CDATA que se abre y no se cierra con ]]>.", None),
    "ERR_INVALID_CHAR": (
        "hay un carácter que XML no admite: o el fichero no está en la "
        "codificación que declara, o lleva dentro un carácter de control.",
        None),
    "ERR_UNSUPPORTED_ENCODING": (
        "el prólogo declara una codificación{nombre} que no se reconoce.",
        _NOMBRE_DE_CODIFICACION),
    "ERR_VERSION_MISSING": (
        "el prólogo <?xml …?> está mal escrito: le falta la versión.", None),
}


# Los nombres se traducen a los números de esta versión de libxml2 una sola
# vez, y preguntando por el **atributo público** de `ErrorTypes`. La tentación
# era `ErrorTypes._names`, que da el camino inverso en una línea, pero empieza
# por guión bajo: aquí corre lxml 6.1.2 y en el navegador 6.0.2, y de lo
# privado no hay nada que garantice que siga estando. Un nombre que esta
# versión no conozca se cae de la tabla y su error acaba en el remate, que es
# lo que tiene que pasar.
_POR_CODIGO = {
    codigo: dicho
    for nombre, dicho in _NO_ABRE.items()
    if (codigo := getattr(etree.ErrorTypes, nombre, None)) is not None
}


def por_que_no_abre(error: etree.XMLSyntaxError) -> str:
    """Por qué no abre este XML, dicho en castellano y con dónde mirar."""
    donde = ""
    if error.lineno:
        donde = f" Línea {error.lineno}"
        # La columna la cuenta libxml2 desde 1 y `offset` desde 0; sin sumar
        # uno, el informe manda un carácter antes de donde está la cosa.
        if error.offset is not None:
            donde += f", columna {error.offset + 1}"
        donde += "."
    if error.code not in _POR_CODIGO:
        # No se inventa una traducción de lo que no se ha medido: se pasan las
        # palabras de libxml2 **diciendo que son suyas**, que es distinto de
        # colarlas como si fueran las de este validador.
        return f"el analizador de XML lo describe así: \"{error.msg}\".{donde}"
    plantilla, saca_nombre = _POR_CODIGO[error.code]
    cual = ""
    if saca_nombre is not None and (casa := saca_nombre.search(error.msg or "")):
        # El \S+ de la expresión se lleva por delante la coma con la que
        # libxml2 separa el nombre de la posición —«Unsupported encoding
        # PEPE-9, line 1»—, y sin quitarla el informe dice «PEPE-9,».
        if apodo := casa[1].strip(" ,.:;"):
            cual = f" \"{apodo}\""
    return plantilla.format(nombre=cual) + donde


# Lo más grande que se valida. No es un límite de la norma: está para que un
# fichero no pueda colgar la página ni el lote por puro tamaño, que en el
# navegador comparte hilo con lo que se pinta. Medido el 08-11-2026: de los 173
# ficheros de muestras, el mayor pesa 3,3 MB, con sus adjuntos dentro; esto es
# más de siete veces eso. Si algún día llega una factura de verdad que no
# cabe, se sube el tope, y el mensaje dice cuál es para que se sepa.
TAMANO_MAXIMO = 25_000_000


def _lo_que_trae_el_sobre(raiz) -> list:
    """Los elementos dentro del Body de un sobre SOAP, o None si no es uno."""
    namespace, nombre = _partir_nombre(raiz.tag)
    if nombre != "Envelope" or namespace not in NS_SOAP:
        return None
    cuerpo = raiz.find(f"{{{namespace}}}Body")
    if cuerpo is None:
        return []
    return [hijo for hijo in cuerpo if isinstance(hijo.tag, str)]


NS_EBMS = "http://docs.oasis-open.org/ebxml-msg/ebms/v3.0/ns/core/200704/"

# Lo que dicen los WSDL de la solución pública del 29-10-2026, los nueve, y
# que el motivo cita: con qué se contesta un error del servicio y por dónde
# viajan los documentos. Se miró el 11-11-2026.
_LOS_WSDL = "según los WSDL de la solución pública de la AEAT del 29-10-2026"


def _texto_de(elemento) -> str:
    return " ".join("".join(elemento.itertext()).split()) if elemento is not None else ""


def _motivo_del_sobre(raiz, namespace: str, dentro: list) -> str:
    """Qué trae un sobre SOAP que no se abre, dicho para quien lo tiene.

    Hasta el 11-11-2026 se decía solo el nombre de lo que traía el Body, y de
    los 17 sobres ebXML de los ejemplos de la AEAT, que «no trae nada dentro
    de su Body». Era cierto y no ayudaba: en la mensajería ebMS el Body va
    vacío a propósito y los documentos van aparte, como adjuntos MIME, que un
    XML suelto no lleva. Lo mismo un SOAP Fault: es un error del servicio, y
    lo que hay que leer es su texto.
    """
    version = NS_SOAP[namespace]
    principio = f"XML válido, y es un sobre SOAP {version}"
    nombres = [_partir_nombre(hijo.tag)[1] for hijo in dentro]

    if nombres == ["Fault"]:
        (fallo,) = dentro
        if version == "1.2":
            texto = _texto_de(fallo.find(f"{{{namespace}}}Reason/{{{namespace}}}Text"))
            codigo = _texto_de(fallo.find(f"{{{namespace}}}Code/{{{namespace}}}Value"))
        else:
            texto = _texto_de(fallo.find("faultstring"))
            codigo = _texto_de(fallo.find("faultcode"))
        dice = f'"{texto}"' if texto else "sin texto"
        con_codigo = f" (código {codigo})" if codigo else ""
        return (
            f"{principio} con un SOAP Fault, un error del servicio que "
            f"contesta y no de la factura: {dice}{con_codigo}. Así devuelven "
            f"los errores los servicios de la solución pública, {_LOS_WSDL}, "
            "con un HTTP 400 o 500. No hay ningún documento que validar."
        )

    mensajeria = raiz.find(f"{{{namespace}}}Header/{{{NS_EBMS}}}Messaging")
    if mensajeria is not None:
        accion = _texto_de(mensajeria.find(f".//{{{NS_EBMS}}}Action"))
        adjuntos = len(mensajeria.findall(f".//{{{NS_EBMS}}}PartInfo"))
        con_accion = f", con la acción {accion}" if accion else ", sin acción"
        cuantos = ("no cita ningún adjunto" if adjuntos == 0
                   else "cita un adjunto" if adjuntos == 1
                   else f"cita {adjuntos} adjuntos")
        body = ("y el Body vacío" if not nombres
                else f"y en el Body {', '.join(nombres)}")
        # Tres de las peticiones de ejemplo del 10-11-2026 (la anulación y
        # los dos estados) son SOAP 1.1, y los WSDL dicen que los mensajes
        # son SOAP 1.2. Quien copie el ejemplo tiene que saberlo.
        version_de_los_wsdl = (
            " Los WSDL dicen que los mensajes son SOAP 1.2, y este es 1.1."
            if version == "1.1" else "")
        return (
            f"{principio} de mensajería ebMS 3.0{con_accion} {body}. "
            f"{_LOS_WSDL[0].upper()}{_LOS_WSDL[1:]}, los documentos UBL no "
            "van en el Body: van como adjuntos MIME, fuera del XML del "
            f"sobre. Este mensaje {cuantos}.{version_de_los_wsdl} Glosa-e no "
            "lee los adjuntos de un mensaje: cada documento se valida por "
            "separado."
        )

    if nombres == ["Invoice"]:
        return (
            f"{principio} que trae una factura UBL, Invoice, en su Body. Así va la "
            "petición al validador previo de la AEAT, según su WSDL del "
            "29-10-2026. La factura se valida fuera del sobre: sacarla lo "
            "cambiaría, y una firma dentro de ella ya no cuadraría."
        )

    trae = (f"trae {', '.join(nombres)}" if nombres
            else "no trae nada dentro de su Body")
    return (
        f"{principio} que {trae}. De un sobre SOAP solo se abre un acuse "
        "DocumentStatus que venga solo, como el del validador previo de la "
        "AEAT; lo demás se valida fuera del sobre."
    )


def sacar_del_sobre(datos: bytes) -> tuple[bytes, str | None]:
    """El acuse que viene dentro de un sobre SOAP, y la versión del sobre.

    El validador previo de la AEAT (catálogo de servicios 0.1.7, apartado
    6.10) devuelve, dice el catálogo, «Directamente XML (DocumentStatus)», y su
    ejemplo del 10-11-2026 lo trae dentro de un sobre SOAP 1.2. No se
    contradicen: su WSDL del 29-10-2026 dice que es «SOAP 1.2 document/literal
    (sin mensajería ebXML)» y que el Body de la respuesta es el DocumentStatus;
    el «directamente» es sin ebXML, frente a los demás servicios. Hasta el
    11-11-2026 salía SIN COMPROBAR, por la raíz.

    Solo se abre un sobre cuyo Body trae un único elemento y que es un
    `DocumentStatus`: es lo único que se ha visto así, y abrir cualquier cosa
    sería meterse en lo que no se ha medido. Una factura firmada dentro de un
    sobre, por ejemplo, firma un documento que al sacarla ya no es el mismo.
    Con cualquier otra cosa se devuelve lo que llegó, y `detectar` dice qué
    trae el sobre.

    Lo que se devuelve conserva las líneas: delante del acuse van los saltos
    de línea que lo separaban del principio del fichero, para que «línea 7»
    en un error del esquema sea la línea 7 del fichero que tiene quien lo
    lee, no la del acuse suelto. Un XML puede empezar con espacios si no lleva
    declaración, y `tostring` no la pone.
    """
    if (len(datos) > TAMANO_MAXIMO or b"Envelope" not in datos
            or _detectar_edifact(datos) is not None):
        return datos, None
    try:
        raiz = etree.fromstring(datos, parser=_parser())
    except (etree.XMLSyntaxError, ValueError):
        return datos, None
    return _extraer_acuse(raiz, datos)


def _extraer_acuse(raiz, datos: bytes) -> tuple[bytes, str | None]:
    dentro = _lo_que_trae_el_sobre(raiz)
    if not dentro or len(dentro) != 1:
        return datos, None
    (acuse,) = dentro
    if _partir_nombre(acuse.tag) != (NS_UBL_ACUSE, "DocumentStatus"):
        return datos, None
    version = NS_SOAP[_partir_nombre(raiz.tag)[0]]
    sacado = etree.tostring(acuse, encoding="utf-8", xml_declaration=False,
                            with_tail=False)
    return b"\n" * ((acuse.sourceline or 1) - 1) + sacado, version


def _megas(cuantos: int) -> int:
    """Los megas, redondeando hacia arriba: 25.000.001 bytes son 26, no 25.

    Enteros a propósito. Con decimales habría que pasar por `cifras`, y
    `cifras` depende de `sintaxis`, que depende de este módulo.
    """
    return -(-cuantos // 1_000_000)


@dataclass
class Lectura:
    """Temporal. Solo la detección pública pasa al informe."""

    deteccion: Deteccion
    raiz: etree._Element | None = None
    sobre: str | None = None
    identificacion: identificacion.Identificacion | None = None


def detectar(datos: bytes | str) -> Deteccion:
    """Identifica el formato de una factura a partir de su contenido."""
    return leer(datos).deteccion


def leer(datos: bytes | str, *, abrir_sobre: bool = False) -> Lectura:
    """Mantiene el árbol para las reglas. Solo el orquestador abre acuses SOAP."""
    if isinstance(datos, str):
        datos = datos.encode("utf-8")
    if len(datos) > TAMANO_MAXIMO:
        return Lectura(Deteccion(
            motivo=f"El fichero pesa {_megas(len(datos))} MB, y aquí no se "
            f"valida nada de más de {_megas(TAMANO_MAXIMO)} MB. El tope está "
            "para que un solo fichero no pueda colgar la página ni el lote."
        ))
    if not datos.strip():
        return Lectura(Deteccion(motivo="El fichero está vacío."))

    edifact = _detectar_edifact(datos)
    if edifact is not None:
        return Lectura(edifact)

    try:
        raiz = etree.fromstring(datos, parser=_parser())
    except etree.XMLSyntaxError as error:
        return Lectura(Deteccion(
            motivo="No es XML válido y tampoco EDIFACT: "
            + por_que_no_abre(error)
        ))

    if abrir_sobre and b"Envelope" in datos:
        carga, version = _extraer_acuse(raiz, datos)
        if version:
            # La carga es un documento distinto. Conserva sus líneas y pasa
            # los mismos límites que cualquier otro XML, sin abrir más sobres.
            lectura = leer(carga)
            lectura.sobre = version
            return lectura
    return _clasificar(raiz)


def _clasificar(raiz: etree._Element) -> Lectura:
    namespace, nombre = _partir_nombre(raiz.tag)

    # Facturae firmado en modo «enveloping»: la raíz es la firma y la factura
    # cuelga de dentro. Se busca el Facturae real antes de rendirse.
    if nombre == "Signature" and namespace == NS_FIRMA:
        internos = raiz.xpath("//*[local-name()='Facturae']")
        if internos:
            interno = internos[0]
            namespace_interno, _ = _partir_nombre(interno.tag)
            hechos = identificacion.facturae(interno)
            deteccion = _detectar_facturae(interno, namespace_interno, hechos)
            firmada = Deteccion(**{**deteccion.__dict__, "firmado": True})
            return Lectura(firmada, raiz, identificacion=hechos)

    if nombre == "Facturae":
        hechos = identificacion.facturae(raiz)
        deteccion = _detectar_facturae(raiz, namespace, hechos)
    elif (namespace, nombre) in ((NS_UBL_FACTURA, "Invoice"), (NS_UBL_ABONO, "CreditNote")):
        hechos = identificacion.ubl(raiz)
        deteccion = _detectar_ubl(raiz, namespace, nombre, hechos)
    elif namespace == NS_CII and nombre == "CrossIndustryInvoice":
        hechos = identificacion.cii(raiz)
        deteccion = _detectar_cii(raiz, namespace, hechos)
    elif namespace is None and nombre.startswith("M_"):
        hechos, perfil = identificacion.edifact_xml(raiz)
        deteccion = _detectar_edifact_xml(raiz, nombre, hechos, perfil)
    elif namespace == NS_UBL_RESPUESTA and nombre == "ApplicationResponse":
        return Lectura(_detectar_respuesta(raiz, namespace), raiz)
    elif namespace == NS_UBL_ACUSE and nombre == "DocumentStatus":
        return Lectura(_detectar_acuse(raiz, namespace), raiz)
    else:
        return Lectura(_no_reconocido(raiz, namespace, nombre))
    return Lectura(deteccion, raiz, identificacion=hechos)


def _no_reconocido(raiz, namespace, nombre) -> Deteccion:

    # Un sobre SOAP que no trae un acuse solo (ese lo saca `sacar_del_sobre`
    # antes de llegar aquí). Decir que «Envelope» no es nada que se valide
    # sería cierto, pero no diría qué hay dentro.
    dentro = _lo_que_trae_el_sobre(raiz)
    if dentro is not None:
        return Deteccion(namespace=namespace,
                         motivo=_motivo_del_sobre(raiz, namespace, dentro))

    # Con el nombre de uno de ellos y otro namespace, lo que está mal es el
    # namespace, y decir que la raíz no es de nada que se valide mandaría a
    # buscar a otro sitio.
    esperado = _NAMESPACE_DE_LA_RAIZ.get(nombre)
    if esperado is not None and namespace != esperado:
        return Deteccion(
            namespace=namespace,
            motivo=(
                f"XML válido, y su elemento raíz se llama \"{nombre}\", pero "
                + (f"su namespace es \"{namespace}\" y tendría que ser {esperado}"
                   if namespace else
                   f"no lleva namespace, y tendría que llevar {esperado}")
                + ". Sin ese namespace no es el documento de UBL o de CII que "
                "parece, y no se valida."
            ),
        )
    # La lista de lo que sí se valida, entera: decía «no corresponde a
    # Facturae, UBL, CII ni EDIFACT», y un `Order` de UBL es UBL. Lo que no se
    # valida de UBL no es el formato, es el documento.
    return Deteccion(
        namespace=namespace,
        motivo=(
            f"XML válido, pero su elemento raíz \"{nombre}\" no es de ningún "
            "documento que se valide aquí: facturas Facturae, UBL, CII o "
            "EDIFACT, respuestas ApplicationResponse de UBL y acuses "
            "DocumentStatus de la solución pública, también dentro de un "
            "sobre SOAP."
        ),
    )


# El namespace que tiene que llevar cada raíz que se reconoce por su nombre y su
# namespace a la vez. Facturae no está: se reconoce por el nombre, en cualquiera
# de sus versiones, y EDIFACT en XML no lleva.
_NAMESPACE_DE_LA_RAIZ = {
    "Invoice": NS_UBL_FACTURA,
    "CreditNote": NS_UBL_ABONO,
    "ApplicationResponse": NS_UBL_RESPUESTA,
    "DocumentStatus": NS_UBL_ACUSE,
    "CrossIndustryInvoice": NS_CII,
}


def detectar_archivo(ruta: str | Path) -> Deteccion:
    """Igual que `detectar`, leyendo de un fichero."""
    camino = Path(ruta)
    try:
        return detectar(camino.read_bytes())
    except FileNotFoundError:
        return Deteccion(motivo=f"No existe el fichero {camino}.")
    except OSError as error:
        return Deteccion(motivo=f"No se ha podido leer {camino}: {error}")
