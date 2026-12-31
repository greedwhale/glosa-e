# -*- coding: utf-8 -*-
"""La página que explica cada código de incidencia, generada del código fuente.

Por qué existe
--------------
Cuando a alguien le sale `REVOCACION-OCSP-NO-VALE` en un informe, lo que hace
es buscar ese código. Si no encuentra nada, se queda con una frase de veinte
palabras y ninguna forma de saber si eso es grave, de dónde sale la exigencia
ni a quién hay que reclamarle. Esta página contesta eso, y es enlazable código
a código: `incidencias.html#REVOCACION-OCSP-NO-VALE`.

Por qué se genera y no se escribe
---------------------------------
Porque un catálogo escrito a mano se queda atrás, y entonces manda a buscar a
un sitio donde no está, que es peor que no tenerlo. Los códigos salen de
`codigos.py`, que los lee con `ast` de los propios módulos y de las tablas de
reglas que los alimentan. Se añade uno nuevo en `firma.py` y aparece aquí sin
que nadie se acuerde de nada.

Los que se componen al validar —los `BR-{X}-8` del IVA, que llevan dentro la
categoría de la operación— no se pueden leer del fuente y **no están en la
lista**. Salen contados en la ficha de arriba, porque un catálogo al que le
faltan seis y lo dice sigue sirviendo, y uno al que le faltan y no lo dice no.

Lo que sí está escrito a mano son las explicaciones, en `glosario.py`, porque
el mensaje del informe se compone en tiempo de ejecución y no hay frase fija
que extraer. Los códigos sin explicación propia salen con la de su familia, y
los que no tienen ninguna salen **dichos como huecos** y contados arriba: un
catálogo que rellena con paráfrasis del propio código miente mejor que uno con
huecos a la vista.

Estática y sin Pyodide, a propósito
------------------------------------
Es una página de consulta: se llega a ella desde un buscador con un código
entre las manos. Hacerla depender de catorce megas de intérprete para leer una
tabla sería cobrar carísimo por nada.
"""
from __future__ import annotations

import hashlib
import html
import re
import subprocess
from pathlib import Path

from validador import comprobar_copia, en16931, errores_de_la_aeat, normas
from validador.codigos import (
    Codigo,
    SinLeer,
    codigos_del_paquete,
    sin_leer_del_paquete,
)
from validador.glosario import explicar
from validador.pasos_de_revision import PASOS
from validador.sintaxis import SIN_MAPA

__all__ = ["montar_pagina", "montar_fichas", "nombre_de", "NOMBRE"]

NOMBRE = "incidencias.html"
# La marca de la plantilla donde se pega el catálogo. Si desaparece, montar
# la página no falla solo: publica una página sin un solo código.
HUECO = "<!-- AQUI VA EL CATALOGO -->"
HUECO_RECHAZOS = "<!-- AQUI VA LA LISTA DE LA AEAT -->"
FUENTE_RECHAZOS = ("https://www.agenciatributaria.es/static_files/AEAT_Desarrolladores/"
                  "EEDD/Facturacion-electronica/errores_negocio.properties")


def ancla_de_rechazo(codigo: str) -> str:
    return f"rechazo-{codigo}"


def _rechazos_aeat() -> str:
    # El índice también se puede abrir sin JavaScript. El prefijo del ancla
    # preserva la ficha del validador cuando ambos usan el mismo código.
    partes = [
        '<details id="rechazos-aeat">',
        '<summary>Rechazos de la solución pública (AEAT)</summary>',
        f'<p>Lista de la AEAT del {errores_de_la_aeat.PUBLICADA}. '
        'Busca el código tal como sale en el acuse y contrasta su mensaje. '
        'El acuse también puede traer un mensaje general.</p>',
        f'<p><a href="{FUENTE_RECHAZOS}">Lista oficial de la AEAT</a></p>',
        '<dl>',
    ]
    for codigo, mensajes in sorted(errores_de_la_aeat.REGLAS.items()):
        ancla = html.escape(ancla_de_rechazo(codigo), quote=True)
        partes.append(f'<dt id="{ancla}" tabindex="-1"><code>{html.escape(codigo)}</code></dt>')
        lista = "".join(f"<li>{html.escape(mensaje)}</li>" for mensaje in mensajes)
        partes.append(f"<dd><ul>{lista}</ul></dd>")
    partes.extend(("</dl>", "</details>"))
    return "\n".join(partes)
# Lo que solo tiene sentido en el catálogo —su titular, el buscador y el
# filtro— y que en la página de un código suelto sobra. Va marcado en la
# plantilla en vez de duplicar el armazón en un séptimo fichero: cabecera,
# menú y pie se escriben una vez, como en la bitácora.
SOLO_CATALOGO = re.compile(
    r"<!-- SOLO EL CATALOGO -->.*?<!-- /SOLO EL CATALOGO -->", re.S
)

# El nombre del fichero de cada código. Planos y al lado de los demás, como
# los de la bitácora: en una subcarpeta habría que reescribir todas las rutas
# relativas del armazón —`./glosa.css`, `./letra/…`— y eso no se rompe al
# montar, se rompe en el navegador de quien entra.
FICHA = "codigo-{}.html"
# Un código que no se pueda escribir en un nombre de fichero no se publica a
# medias: se dice. Hoy son 160 y todos encajan, pero el catálogo se lee del
# fuente y mañana puede salir cualquier cosa de una llamada nueva.
_SEGURO = re.compile(r"^[A-Z0-9-]{2,60}$")


def nombre_de(codigo: str) -> str:
    """El fichero que le toca a un código. `BR-CO-10` → `codigo-BR-CO-10.html`."""
    return FICHA.format(codigo)


# Las explicaciones de `glosario.py` se escriben como el resto del
# repositorio: `**así**` para lo que pesa y comillas invertidas para el nombre
# de una etiqueta o de un código. Aquí solo se escapaban, y la página las
# enseñaba tal cual —medido el 23-09-2026: 15 páginas publicadas, cinco de
# ellas también en la descripción del buscador—. En HTML dicen algo que se
# quiere decir, así que se traducen; en la descripción, que es texto llano, se
# quitan.
_NEGRITA = re.compile(r"\*\*(.+?)\*\*", re.S)
_MONO = re.compile(r"`([^`]+)`")


def _con_marcas(texto: str) -> str:
    """El texto escapado, con las dos marcas vueltas etiquetas.

    Se escapa primero y se traduce después: al revés, una explicación que
    nombrara `<Invoice>` entre comillas invertidas metería una etiqueta de
    verdad en la página.
    """
    salida = _MONO.sub(r"<code>\1</code>", html.escape(texto))
    return _NEGRITA.sub(r"<strong>\1</strong>", salida)


def _sin_marcas(texto: str) -> str:
    """El mismo texto sin marcas, para donde no hay HTML que las pinte."""
    return _NEGRITA.sub(r"\1", _MONO.sub(r"\1", texto))

# La tabla la comparte con el informe y vive en `normas.py`, que no importa
# nada: aquí tenerla aparte costó que la página dijera «Ley del IVA» de doce
# códigos que son criterio propio. Ver el porqué entero allí.
_norma = normas.norma


def _fila(uno: Codigo) -> str:
    texto, propia = explicar(uno.codigo, uno.familia)
    etiqueta, detalle = _norma(uno.codigo)
    gravedades = "".join(
        f'<span class="cuenta {g}">{g}</span>' for g in uno.gravedades
    ) or '<span class="cuenta">sin gravedad fija</span>'

    if not texto:
        cuerpo = (
            '<p class="sin-explicar">Sin explicación escrita todavía. Lo que '
            "se sabe de él está aquí: su gravedad, la norma a la que responde "
            "y el módulo que lo emite.</p>"
        )
    else:
        cuerpo = f"<p>{_con_marcas(texto)}</p>"
        if not propia:
            cuerpo += (
                '<p class="de-familia">Es la explicación de la familia '
                f'<b>{html.escape(uno.familia)}</b>: este código todavía no '
                "tiene una suya.</p>"
            )

    varias = (
        '<p class="de-familia">Sale con más de una gravedad según el caso, y '
        "eso no es un descuido: el mismo hecho vale distinto según con qué "
        "esté probado.</p>"
        if len(uno.gravedades) > 1 else ""
    )

    return (
        f'<article class="codigo-ficha" id="{html.escape(uno.codigo)}">'
        f'<div class="margen"><a class="codigo" href="./{html.escape(nombre_de(uno.codigo))}">'
        f"{html.escape(uno.codigo)}</a>{gravedades}</div>"
        f'<div class="cuerpo">{cuerpo}{varias}'
        f'<dl><dt>Norma</dt><dd>{html.escape(etiqueta)}: {html.escape(detalle)}</dd>'
        f"<dt>Se emite en</dt><dd>validador/{html.escape(uno.modulo)}"
        f":{uno.linea}</dd></dl></div></article>"
    )


def _cuerpo(codigos: list[Codigo], sin_leer: list[SinLeer]) -> str:
    familias: dict[str, list[Codigo]] = {}
    for uno in codigos:
        familias.setdefault(uno.familia, []).append(uno)

    sin_explicar = sum(1 for c in codigos if not explicar(c.codigo, c.familia)[0])
    partes = [
        '<div id="resumen" class="total-catalogo">'
        f'{len(codigos)} códigos de Glosa-e en {len(familias)} familias'
        + (f"<dl><dt>Sin explicar</dt><dd>{sin_explicar}</dd></dl>" if sin_explicar else "")
        + (f"<dl><dt>Compuestos al validar</dt><dd>{len(sin_leer)}</dd></dl>"
           "<p>Estos códigos se componen al validar y no están en esta lista.</p>" if sin_leer else "")
        + "</div>",
    ]

    for familia, suyos in familias.items():
        texto, _ = explicar("", familia)
        partes.append(
            f'<section id="familia-{html.escape(familia)}">'
            f'<p class="rotulo">{html.escape(familia)}</p>'
            f'<h2 class="titulo">{len(suyos)} '
            f"{'código' if len(suyos) == 1 else 'códigos'}</h2>"
            + (f'<p class="texto" style="color:var(--tinta-2)">'
               f"{_con_marcas(texto)}</p>" if texto else "")
            + '<div class="fichas">'
            + "".join(_fila(uno) for uno in suyos)
            + "</div></section>"
        )
    return "\n".join(partes)


def montar_pagina(plantilla: Path, destino: Path,
                  carpeta: Path | None = None) -> int:
    """Escribe la página y devuelve cuántos códigos ha metido.

    `plantilla` es `web/incidencias.html`, que trae la cabecera, el pie y el
    hueco donde va esto. Se separa así para que la página comparta cabecera y
    estilo con las demás sin copiarlos, que es como acaban derivando.
    """
    codigos = codigos_del_paquete(carpeta)
    sin_leer = sin_leer_del_paquete(carpeta)
    texto = plantilla.read_text(encoding="utf-8")
    if HUECO not in texto:
        raise ValueError(
            f"«{plantilla}» ya no lleva la marca {HUECO}, que es donde va el "
            "catálogo. Sin ella se publicaría la página con el hueco vacío y "
            "sin un solo código, que es de las cosas que no dan error."
        )
    if texto.count(HUECO_RECHAZOS) != 1:
        raise ValueError(f"«{plantilla}» debe llevar una vez la marca {HUECO_RECHAZOS}.")
    texto = texto.replace(HUECO_RECHAZOS, _rechazos_aeat())
    destino.write_text(texto.replace(HUECO, _cuerpo(codigos, sin_leer)), encoding="utf-8")
    return len(codigos)

# --- Una página por código -------------------------------------------------
#
# Por qué, si el catálogo ya los trae todos. Porque un ancla no es una página:
# `incidencias.html#BR-CO-10` es la misma dirección que `incidencias.html` para
# cualquiera que no sea el navegador de quien ya está dentro. Quien tiene el
# problema delante no busca «validador de facturas»: busca el código que le
# acaba de escribir su programa, y hasta hoy no había nada que contestara a esa
# búsqueda.
#
# Se genera del mismo sitio que el catálogo y del mismo armazón, así que no hay
# una segunda verdad que mantener: si mañana aparece un código nuevo en
# `firma.py`, aparece su página sin que nadie se acuerde.


def _chips(gravedades) -> str:
    return "".join(
        f'<span class="cuenta {g}">{g}</span>' for g in gravedades
    ) or '<span class="cuenta">sin gravedad fija</span>'


def _resumen(uno: Codigo) -> str:
    """La descripción de la página, que es lo que sale en el buscador.

    **Empieza por el código, y no es un capricho.** De los 160, sólo 15 tienen
    explicación propia: los otros 145 llevan la de su familia. Con la
    explicación a secas, esas 145 páginas salían en el buscador con la misma
    frase —medido: 27 descripciones distintas para 160 páginas—, y quien
    viera cuatro resultados idénticos no sabría cuál abrir. Empezando por el
    código son 160 distintas, y encima la primera línea contesta ya lo que se
    ha venido a preguntar: qué gravedad tiene y de qué norma sale.

    Se corta por la última frase entera que quepa y no a media palabra: un
    resumen cortado por la mitad se lee como un fallo de la página.

    **El presupuesto se cuenta ya escapado.** El corte medía caracteres del
    texto y lo que acaba en el atributo `content` es el texto escapado, donde
    un `<` ocupa cuatro. Una explicación que nombre una etiqueta XML en su
    primera frase salía más larga de lo que se había presupuestado: medido el
    21-09-2026, 159 caracteres que en la página eran 168. Sólo le pasaba a una
    de las 381, y por eso no se había visto nunca; la que lo destapó fue la
    prueba, no la página.
    """
    texto = _sin_marcas(explicar(uno.codigo, uno.familia)[0])
    etiqueta, _detalle = _norma(uno.codigo)
    # «error o aviso o nota» no lo escribe nadie. Con coma hasta el último.
    gs = list(uno.gravedades)
    gravedad = (
        ", ".join(gs[:-1]) + " o " + gs[-1] if len(gs) > 1 else (gs or ["aviso"])[0]
    )
    # La procedencia va en su propia frase: pegarle una preposición a un
    # rótulo de tabla produce fórmulas como «aviso de De la casa».
    origen = "Código de Glosa-e" if etiqueta == normas.CASA else etiqueta
    cabeza = f"{uno.codigo}: {gravedad}. {origen}."
    if not texto:
        return f"{cabeza} Qué gravedad tiene y de dónde sale la exigencia."
    sitio = 158 - len(html.escape(cabeza))
    if len(html.escape(texto)) <= sitio:
        return f"{cabeza} {texto}"
    # Se recorta sobre el texto sin escapar —es donde están las frases— pero
    # se mide sobre el escapado, que es lo que ocupa de verdad.
    recorte = texto[:sitio]
    while len(html.escape(recorte)) > sitio:
        recorte = recorte[:-1]
    corte = max(recorte.rfind(". "), recorte.rfind(" "))
    return f"{cabeza} {recorte[: corte + 1].strip().rstrip(',;:')}…"


# Cuántos hermanos se enlazan, como mucho, desde una ficha.
#
# Hasta el 25-09-2026 se enlazaban todos los de la familia. En casi todas son
# pocos —la mayor después de la europea tiene 25—, pero la europea tiene 219, y
# cada una de sus fichas llevaba 218 enlaces. Medido en BR-47: de sus 532
# palabras visibles, 223 eran esa lista, un 42 %. Con 12 vecinos se quedan en
# 331, y la lista en 22. (La primera medida dio 304 y estaba mal: juntaba los
# enlaces seguidos sin espacio y la lista entera contaba casi como una
# palabra.) Así, 219 páginas eran en buena parte la misma lista, y ese día Search
# Console tenía 295 páginas «descubiertas» sin visitar y 13 «rastreadas» sin
# indexar, todas fichas BR-. **Que la causa sea la lista es una hipótesis**:
# Google no dice por qué no indexa una página. Se comprueba a las cuatro
# semanas, en `informes/2026-09-25-buscadores.md`.
#
# Por encima del tope se enlazan los vecinos de la misma serie —la de BR-CO-10
# es BR-CO, la de BR-47 es BR—, que son los que se buscan juntos, y la familia
# entera queda a un clic, en el catálogo.
_TOPE_DE_HERMANOS = 24
_VECINOS = 12
_RE_NUMERO_FINAL = re.compile(r"-\d+$")


def _serie(codigo: str) -> str:
    """`BR-CO-10` → `BR-CO`; `BR-47` → `BR`; un código sin número, él mismo."""
    return _RE_NUMERO_FINAL.sub("", codigo)


def _cercanos(uno: Codigo, todos: list[Codigo]) -> list[Codigo]:
    """Los `_VECINOS` más cercanos a `uno` en su serie, en el orden del catálogo."""
    familia = [c for c in todos if c.familia == uno.familia]
    serie = [c for c in familia if _serie(c.codigo) == _serie(uno.codigo)]
    if len(serie) < 2:
        serie = familia
    donde = next(i for i, c in enumerate(serie) if c.codigo == uno.codigo)
    inicio = max(0, min(donde - _VECINOS // 2, len(serie) - _VECINOS - 1))
    return [c for c in serie[inicio:inicio + _VECINOS + 1] if c.codigo != uno.codigo]


def _hermanos(uno: Codigo, todos: list[Codigo]) -> str:
    otros = [c for c in todos if c.familia == uno.familia and c.codigo != uno.codigo]
    if not otros:
        return ""
    familia = html.escape(uno.familia)
    if len(otros) <= _TOPE_DE_HERMANOS:
        titulo = f"Los otros {len(otros)} de {familia}"
        elegidos, al_catalogo = otros, ""
    else:
        titulo = f"Cerca de {html.escape(uno.codigo)}"
        elegidos = _cercanos(uno, todos)
        al_catalogo = (
            f'<p class="todos"><a href="./{NOMBRE}#familia-{familia}">Los '
            f"{len(otros) + 1} de {familia}, en el catálogo</a></p>"
        )
    enlaces = "".join(
        f'<li><a href="./{nombre_de(o.codigo)}">{html.escape(o.codigo)}</a></li>'
        for o in elegidos
    )
    return (
        f'<section class="hermanos"><h2>{titulo}</h2><ul>{enlaces}</ul>'
        f"{al_catalogo}</section>"
    )


_REVISION_DE_LA_FICHA = {
    "BR-CO-10": (
        "Suma los importes netos de las líneas y compara el resultado con el total de líneas de la cabecera. "
        "Si las líneas suman 90,00 € y la cabecera indica 100,00 €, la diferencia es de 10,00 €. En ese caso, revisa si falta una línea o si cambió su importe. "
        "Corrige el dato en origen y vuelve a generar el archivo.",
        "./bitacora-tres-pruebas-con-glosa-e.html",
        "Probar otro caso con una diferencia de 0,01 €",
    ),
    "BR-01": (
        "En UBL, revisa CustomizationID. En CII, revisa el identificador de la guía de especificación. "
        "Si el informe lo muestra como nota en Facturae, ese formato no tiene un campo equivalente.",
        "./bitacora-mismo-xml-distintas-reglas.html",
        "Cómo influye el perfil en la validación",
    ),
    "SPFE-RECTIFICATIVA": (
        "En una rectificativa 384 o 471, comprueba los justificativos BG-24 del tipo y la modalidad. "
        "Si emitiste una sola factura por sustitución, revisa también los justificativos de los importes rectificados.",
        "./bitacora-rectificativas-sin-bg-es-1.html",
        "Ejemplos y fuentes de las rectificativas",
    ),
    "COPIA-PAGO-MEDIO": (
        "Compara el significado del medio de pago en Facturae con el de BT-81 en la copia UBL. "
        "El código 19 significa pago con tarjeta en Facturae y abono de cámara de compensación en UNCL4461.",
        "./bitacora-copia-fiel-nadie-traduce.html",
        "Correspondencia de los medios de pago",
    ),
}


def _implementaciones(carpeta: Path, modulos: set[str]) -> dict[str, str]:
    """Enlaza solo archivos cuyo contenido coincide con el commit de montaje."""
    raiz = carpeta.parent
    if carpeta.name != "validador":
        return {}
    try:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=raiz, text=True, stderr=subprocess.DEVNULL,
        ).strip()
        arbol = subprocess.check_output(
            ["git", "ls-tree", "-r", revision, "--", "validador"],
            cwd=raiz, text=True, stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        return {}
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        return {}

    enlaces = {}
    for entrada in arbol.splitlines():
        cabecera, _, ruta = entrada.partition("\t")
        _, tipo, huella = cabecera.split()
        modulo = ruta.removeprefix("validador/")
        if tipo != "blob" or modulo not in modulos:
            continue
        contenido = (carpeta / modulo).read_bytes()
        # Git puede entregar CRLF en Windows. La normalización no cambia
        # las líneas que el enlace tiene que señalar.
        for candidato in (contenido, contenido.replace(b"\r\n", b"\n")):
            blob = f"blob {len(candidato)}\0".encode("ascii") + candidato
            if hashlib.sha1(blob, usedforsecurity=False).hexdigest() == huella:
                enlaces[modulo] = f"https://github.com/greedwhale/glosa-e/blob/{revision}/{ruta}"
                break
    return enlaces


_CUANDO_CAMBIA_LA_GRAVEDAD = {
    "SPFE-MENSAJE-RECHAZO": (
        ("Error", "El rechazo es anterior a la expedición de la factura."),
        ("Aviso", "El rechazo es posterior a la emisión del mensaje. Contrasta el envío efectivo con el justificante de la AEAT."),
    ),
    "CU-04": (
        ("Error", "El número de factura contiene caracteres de control."),
        ("Aviso", "El número contiene caracteres fuera de ASCII, como letras acentuadas."),
    ),
    "REVOCACION-POSTERIOR": (
        ("Aviso", "La fecha de firma la declara el firmante."),
        ("Nota", "Un sello de tiempo acredita que la firma existía antes de la revocación."),
    ),
    "SPFE-PROCESO": (
        ("Error", "Falta el tipo de proceso o su valor queda fuera de los dos que contempla esta comprobación."),
        ("Aviso", "El valor coincide con el texto publicado en el BOE y difiere del anexo del portal de la AEAT."),
    ),
    "SPFE-RECTIFICATIVA": (
        ("Error", "Por ejemplo, falta un justificativo obligatorio o su contenido es inválido."),
        ("Aviso", "Entre otros casos, hay importes rectificados repetidos o informados con la modalidad por diferencias."),
        ("Nota", "La sustitución no trae importes rectificados y el XML no permite saber si se emitió una sola factura."),
    ),
    "SPFE-CATEGORIA": (
        ("Error", "La categoría de IVA queda fuera de la lista L4."),
        ("Nota", "La lista L4 admite N, D o F. Las comprobaciones que dependen de esas categorías en la edición de 2026 quedan fuera del informe."),
    ),
    "SPFE-ESPECIFICACION": (
        ("Error", "Se reconoce la declaración del borrador de abril y la comprobación del anexo encuentra un identificador distinto del exigido en BT-24."),
        ("Aviso", "El identificador menciona a la AEAT, pero el validador no reconoce un perfil al que pueda aplicar las reglas del anexo."),
    ),
    "SPFE-FECHA-DE-PAGO": (
        ("Error", "Entre otros casos, se informa más de una fecha efectiva de pago, o el pago es posterior a la expedición o anterior a la operación."),
        ("Nota", "La fecha se admite, pero sigue pendiente comunicar el pago. También sale como nota si solo consta un periodo y falta una fecha de operación con la que comparar."),
    ),
    "SPFE-FICHERO-EMBEBIDO": (
        ("Error", "El validador encuentra un fichero embebido fuera de la salvedad que aplica a la firma."),
        ("Aviso", "Por ejemplo, un PDF ocupa el lugar reservado a la firma, o la copia fiel lleva una firma y la orden no aclara esa salvedad para las copias."),
    ),
    "SPFE-IMPUESTO-O-TASA": (
        ("Error", "Por ejemplo, falta un código de la lista L9, el código queda fuera de la lista o la cuota difiere entre los dos campos que deben coincidir."),
        ("Aviso", "Por ejemplo, un cargo incluye varios impuestos. El BOE los admite, mientras que el anexo del portal de la AEAT indica uno como máximo."),
        ("Nota", "La cuota calculada y la declarada difieren dentro del margen que Glosa-e toma de la regla del IVA."),
    ),
    "SPFE-MENSAJE-ESTADO": (
        ("Error", "Por ejemplo, falta una fecha exigida, varias condiciones comparten una sola fecha o se repite una condición."),
        ("Aviso", "El mensaje trae un valor de estado que su tabla de la orden no prevé."),
    ),
    "SPFE-MENSAJE-FACTURA": (
        ("Error", "Por ejemplo, falta la referencia a la factura, aparecen varias donde se exige una o el NIF del emisor es inválido."),
        ("Aviso", "Por ejemplo, el nombre del emisor de una anulación va en RegistrationName de PartyTaxScheme, o el identificador fiscal pertenece a otro país."),
    ),
    "SPFE-QR": (
        ("Error", "El justificativo del QR está repetido, carece de dirección o lleva una descripción fuera de las previstas."),
        ("Nota", "El justificativo usa el identificador del borrador de abril y queda fuera de la comprobación del QR fiscal."),
    ),
    "SPFE-QR-URL": (
        ("Aviso", "Por ejemplo, la dirección queda fuera de las de cotejo publicadas o uno de sus parámetros difiere de la factura."),
        ("Nota", "La factura está en otra moneda y el informe deja sin comparar el importe de la dirección del QR."),
    ),
    "SPFE-RETENCION": (
        ("Error", "Por ejemplo, faltan datos obligatorios o el importe o la suma de retenciones no cuadran."),
        ("Nota", "El validador admite la diferencia dentro del margen que toma de la regla del IVA, o deja sin comparar la suma porque el documento no detalla las retenciones."),
    ),
    "SPFE-TOTAL-A-PAGAR": (
        ("Aviso", "El total no cuadra al restar las retenciones con el criterio que aplica Glosa-e."),
        ("Nota", "El total cuadra con ese criterio, o el informe deja sin comprobar el cuadre porque los importes de otras líneas de cobro no tienen un lugar indicado en la orden."),
    ),
}


_REVISION_DE_CODIGOS_PROPIOS = {
    "COPIA-CARGO-IVA": "Comprueba cómo se reparte el cargo o descuento general entre los tipos de impuesto.",
    "COPIA-COMPARADA": "Si hay diferencias, abre los avisos de la pareja y revisa los campos señalados.",
    "COPIA-DATOS": "Compara los datos generales de la factura que señala el informe con los del original.",
    "COPIA-DESGLOSE": "Compara cada base y cuota con la entrada del mismo impuesto y tipo en el original.",
    "COPIA-DESGLOSE-CERO": "Comprueba qué categoría corresponde a la operación antes de trasladar el tipo cero.",
    "COPIA-DIRECCION": "Separa la población y el código postal al trasladar la dirección a UBL.",
    "COPIA-FACTURA-PREVIA": "Comprueba el número y la serie de la factura referenciada y revisa si consta su fecha.",
    "COPIA-IMPORTES": "Compara primero el total que señala el informe y luego sus líneas, ajustes e impuestos.",
    "COPIA-LINEA-NETO": "Contrasta BT-131 con GrossAmount de la línea original y comprueba sus cargos y descuentos.",
    "COPIA-LINEA-UNIDAD": "Busca el equivalente de la unidad de Facturae en la lista que utiliza la copia UBL.",
    "COPIA-LINEAS": "Revisa las líneas señaladas y compara cantidad, precio, neto e impuestos con el original.",
    "COPIA-MONEDA-DEL-IVA": "Comprueba si la moneda de contabilización del IVA difiere de la moneda de la factura.",
    "COPIA-NOMBRE": "Comprueba que la copia conserva el nombre y los apellidos de la persona.",
    "COPIA-PAGO": "Compara el vencimiento, el medio de pago o la cuenta de abono que indique el informe.",
    "COPIA-PARTES": "Contrasta la dirección o el dato de contacto señalado con el de la misma parte del original.",
    "COPIA-REFERENCIAS": "Conserva el original para consultar las referencias que no tienen campo en la copia.",
    "COPIA-SEPARADOR": "Comprueba que la serie y el número siguen identificando la misma factura.",
    "COPIA-SERIE": "Comprueba que BT-1 conserva la serie y el número del original.",
    "COPIA-SIN-PAREJA": "Carga el Facturae original junto con la copia y comprueba el NIF del emisor y la numeración.",
    "COPIA-SIN-SITIO": "Identifica los conceptos señalados y conserva el original para poder consultarlos.",
    "COPIA-SUPLIDO": "Revisa cómo se representa el suplido y si se ha incluido en el total que corresponde.",
    "COPIA-TEXTOS": "Compara el concepto o el motivo del ajuste que indica el aviso con el texto del original.",
    "COPIA-TOTAL": "Si hay retenciones, revisa por separado el total con impuestos y el importe a pagar.",
    "COPIA-VENCIMIENTOS": "Comprueba que el vencimiento de la copia coincide con uno de los del original.",
    "CUENTA-DISTINTA": "Confirma con el emisor por un canal conocido qué cuenta corresponde a cada factura.",
    "IVA-AJUSTES-SIN-DETALLAR": "Revisa el detalle de los descuentos y cargos de documento y el tipo al que corresponde cada uno.",
    "IVA-BASE": "Recalcula la base de la categoría y el tipo señalados con sus líneas y sus ajustes.",
    "IVA-BASE-ESQUEMATRON": "Revisa el descuadre junto al error BR-IG-08 o BR-IP-08 que lo identifica.",
    "IVA-BASE-TOLERADA": "Contrasta la diferencia con el redondeo aplicado a las líneas y los ajustes.",
    "IVA-CATEGORIA-A-CERO": "Comprueba qué clase de operación hay detrás del tipo cero antes de asignarle una categoría.",
    "IVA-CATEGORIA-RARA": "Revisa el código de categoría y la lista que corresponde al perfil de la factura.",
    "IVA-CATEGORIA-SIN-DESGLOSE": "Comprueba si el desglose incluye la categoría que aparece en los conceptos señalados.",
    "IVA-CATEGORIA-SIN-MAPA": "Lee el alcance del informe para saber qué comprobaciones quedaron fuera por el formato.",
    "IVA-CERO-ESQUEMATRON": "Si otro validador discrepa sobre el IGIC al 0 %, compara las versiones de las reglas que aplicó cada uno.",
    "IVA-CUOTA-REDONDEO": "Comprueba si la diferencia se explica al comparar el redondeo por línea con el del desglose.",
    "IVA-PREFIJO-EL": "Compara el prefijo del identificador de IVA con el país de la dirección. En Grecia cada campo lleva un código distinto.",
    "IVA-SIN-CATEGORIA": "Revisa la categoría de IVA de los conceptos señalados antes de contrastar el desglose.",
    "IVA-SIN-TOTAL": "Comprueba si el documento declara la cuota total de impuestos para poder cuadrar los importes.",
    "IVA-TIPO": "Contrasta el tipo detectado con el aplicable a la operación y a su territorio.",
    "IVA-TIPO-SIN-DESGLOSE": "Comprueba si el desglose recoge el tipo señalado dentro de su categoría.",
    "IVA-VATEX-ES": "Revisa que el motivo de exención corresponda a la operación, además de comprobar el código.",
    "NIF-RECEPTOR": "Contrasta el identificador fiscal del receptor con el que figura en sus datos de facturación.",
    "PERFIL-NO-MEDIDO": "Consulta el alcance del informe y comprueba las reglas del perfil declarado con una herramienta que lo cubra.",
    "PERFIL-SIN-EN16931": "Comprueba que el identificador declara el perfil que el destinatario espera recibir.",
    "RESPUESTA-NO-MEDIDA": "Comprueba qué mensaje indica el XML y consulta su documentación antes de interpretar el resultado.",
    "SIN-SOPORTE": "Lee el motivo del aviso para ver si afecta al formato o a la posibilidad de leer el documento.",
    "VALIDADOR-SE-ATRAGANTA": "Si se repite, comparte el diagnóstico con el código y la versión para que se pueda revisar el fallo.",
    "XML-ENTIDADES": "Pide una exportación XML que incluya los datos directamente, sin declaraciones de entidades.",
    "XSD-DEMASIADOS": "Corrige los primeros errores del esquema y vuelve a validar para ver qué queda pendiente.",
    "XSD-ESQUEMA-ROTO": "Si aparece en la web, comparte el diagnóstico con soporte. En consola, revisa el esquema instalado.",
    "XSD-NO-APLICA": "Consulta los avisos EDI del informe si necesitas revisar la estructura del mensaje.",
    "XSD-SIN-ESQUEMA": "Comprueba el formato y la versión detectados. En consola, revisa si está instalado su esquema.",
}


def _detalle_de_gravedad(uno: Codigo, sin_campo: tuple[str, ...]) -> str:
    casos = _CUANDO_CAMBIA_LA_GRAVEDAD.get(uno.codigo)
    if sin_campo:
        casos = (
            ("Error", "Falta el dato requerido en un formato que tiene dónde escribirlo."),
            ("Nota", f"El campo carece de correspondencia en {', '.join(sin_campo)}."),
        )
    if not casos:
        return ""
    filas = "".join(f"<div><dt>{gravedad}</dt><dd>{html.escape(texto)}</dd></div>"
                    for gravedad, texto in casos)
    return f'<h2>Cuándo cambia la gravedad</h2><dl class="procedencia">{filas}</dl>'


def _detalle_de_campo(campo_por_formato: tuple[str, bool, dict[str, str]] | None) -> str:
    if campo_por_formato is None:
        return ""
    campo, por_linea, rutas = campo_por_formato
    contexto = "desde cada línea" if por_linea else "desde el documento"
    filas = []
    for formato, ruta in rutas.items():
        if ruta == SIN_MAPA:
            donde = "Sin campo equivalente."
        else:
            donde = f"<code>{html.escape(ruta)}</code>"
            if formato == "EDIFACT":
                donde += " <span>Ruta en el árbol que Glosa-e construye a partir de los segmentos.</span>"
        filas.append(f"<div><dt>{html.escape(formato)}</dt><dd>{donde}</dd></div>")
    return (
        f'<details><summary>Dónde está el dato según el formato</summary>'
        f'<p>{html.escape(campo)}. Ruta {contexto}.</p>'
        f'<dl class="procedencia">{"".join(filas)}</dl></details>'
    )


_ORDEN = "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-20587"
_FACTURAE = ("Especificaciones de Facturae", "https://www.facturae.gob.es/formato")
_PORTAL_AEAT = (
    "Documentación técnica de la SPFE (AEAT)",
    "https://www.agenciatributaria.es/AEAT.desarrolladores/Desarrolladores/_menu_/Documentacion/"
    "Solucion_Publica_de_Facturacion_Electronica__SPFE_/"
    "Solucion_Publica_de_Facturacion_Electronica__SPFE_.html",
)
_REGLAS_AEAT = ("https://www.agenciatributaria.es/static_files/AEAT_Desarrolladores/"
                "EEDD/Facturacion-electronica/ReglasNegocio_Anexo")
_FUENTES_DE_LA_FICHA = {
    normas.REGLAS_FACTURA_SPFE: (("Reglas del anexo I (AEAT, borrador 0.2)",
                                  _REGLAS_AEAT + "Uno.pdf"),),
    normas.REGLAS_MENSAJES_SPFE: (("Reglas del anexo II (AEAT, borrador 0.2)",
                                   _REGLAS_AEAT + "Dos.pdf"),),
    normas.EUROPEA: ((f"Reglas del CEN {normas.VERSION_DE_LA_EN16931} para UBL y CII",
                     "https://github.com/ConnectingEurope/eInvoicing-EN16931/releases/tag/"
                     f"validation-{normas.VERSION_DE_LA_EN16931}"),),
    normas.ESPANOLA: (("Real Decreto 238/2026 (BOE)",
                      "https://www.boe.es/buscar/act.php?id=BOE-A-2026-7295"),),
    normas.SOLUCION_PUBLICA: (("Orden HAC/1028/2026 (BOE)", _ORDEN), _PORTAL_AEAT),
    normas.ESTADOS: (("Orden HAC/1028/2026 (BOE)", _ORDEN),),
    normas.MENSAJES: (("Orden HAC/1028/2026 (BOE)", _ORDEN),),
    normas.ACUSES: (("Catálogo de servicios web de la SPFE (AEAT)",
                    "https://www.agenciatributaria.es/static_files/AEAT_Desarrolladores/"
                    "EEDD/Facturacion-electronica/CatalogoServicios.pdf"), _PORTAL_AEAT),
    normas.FORMA: (_FACTURAE, ("Esquemas de UBL 2.5 (OASIS)",
                               "https://docs.oasis-open.org/ubl/os-UBL-2.5/xsd/"),
                   ("Referencia al esquema CII D16B (UN/CEFACT)",
                    "https://unece.org/fileadmin/DAM/cefact/cf_plenary/2018_plenary/"
                    "ECE_TRADE_C_CEFACT_2018_12E.pdf#page=3")),
    normas.NACIONAL: (_FACTURAE,),
    normas.CONTRATOS: (("Ley 9/2017, disposición adicional 32.ª (BOE)",
                       "https://www.boe.es/buscar/act.php?id=BOE-A-2017-12902#da-32"),
                      ("Validaciones de los códigos DIR3 (BOE)",
                       "https://www.boe.es/buscar/doc.php?id=BOE-A-2015-8844")),
    normas.SELLO: (("Reglamento eIDAS (EUR-Lex)", "https://eur-lex.europa.eu/eli/reg/2014/910/oj?locale=es"),
                   ("Normas de firma electrónica (ETSI)", "https://www.etsi.org/technical-groups/esi/")),
    normas.SINTAXIS_EDI: (("Sintaxis de EDIFACT (UNECE)", "https://unece.org/DAM/trade/untdid/texts/d423.htm"),),
}


_LECTURA = {
    "FIRMA-FALTA": ("codigo-FIRMA-VACIA", "Cómo reconocer una firma presente pero sin referencias"),
    "FIRMA-NO-CUBRE": ("codigo-FIRMA-VACIA", "Qué ocurre si SignedInfo no contiene ninguna referencia"),
    "SPFE-RETENCION": ("codigo-SPFE-GARANTIA", "Cómo distinguir una garantía de obra de una retención fiscal"),
    "BR-01": ("codigo-PERFIL-NO-MEDIDO", "Qué reglas del perfil pueden quedar pendientes"),
    "FE-TOTAL": ("codigo-COPIA-TOTAL", "Cómo comparar este importe con el UBL"),
    "COPIA-COMPARADA": ("bitacora-copia-fiel-comparada", "Probar una pareja con fechas distintas"),
    "SPFE-ACUSE-RECHAZADA": ("incidencias", "Consultar los mensajes de la AEAT"),
    "SPFE-ACUSE-ACEPTADA": ("bitacora-acuse-200-solucion-publica", "Interpretar el ejemplo de anulación"),
    "SPFE-ACUSE-ALCANCE": ("codigo-SPFE-ACUSE-ACEPTADA", "Qué permite afirmar el estado 200"),
    "IVA-PREFIJO-EL": ("bitacora-validador-oficial-1-3-17", "Resultados por versión del CEN"),
    "IVA-VATEX-ES": ("bitacora-validador-oficial-1-3-17", "Versiones del CEN y de Peppol"),
    "PERFIL-NO-MEDIDO": ("bitacora-mismo-xml-distintas-reglas", "Ver la prueba con PHIVE"),
    "ANCLAS-SIN-RENOVAR": ("banco", "Consultar el paquete de verificación"),
}
_ALCANCE = {
    "SPFE-ALCANCE": (
        ("Comprobado", "Identificadores, calificadores y repeticiones en los grupos controlados del anexo I. En BT-ES-5 se comprueba la presencia de la tipología."),
        ("Datos externos", "Quién expidió la factura (BT-ES-5), el tratamiento del anticipo (BT-113) y la obligación de una mención (BT-21) dependen de la operación."),
        ("Pendiente", "Importes y descripciones de cobro (BT-179 y BT-180), cuadre del recargo, BT-195 y límites técnicos de envío. La comprobación de cardinalidades es parcial."),
    ),
    "COPIA-COMPARADA": (
        ("Comparados", "Referencias, fechas, monedas, periodo, partes y contactos, bases, cuotas, retenciones, total con impuestos, desglose, vencimiento, medio de pago, cuenta de abono y detalle de líneas y ajustes."),
        ("Cotejo parcial", comprobar_copia.ALCANCE_PARCIAL),
        ("Otras exclusiones del cotejo parcial",
         "Al tratar esos impuestos como cargos, se omiten la suma de líneas y los totales de descuentos y cargos generales. "
         "En cada línea se omiten la comparación directa del importe del cargo (BT-141), su porcentaje (BT-143) y el tipo impositivo (BT-152)."),
        ("Fuera del cotejo", "Saldo a pagar, anticipos, suplidos, nombre de persona física, localidad y código postal extranjeros, medios sin equivalencia y notas."),
        ("Criterio", "Glosa-e omite los campos sin correspondencia fiable o sin ruta en la orden española. Una coincidencia solo cubre los campos comparados."),
    ),
}


_CASOS = {
    "IVA-VATEX-ES": (
        '<h2>Prueba con un motivo de exención español</h2>'
        '<p>En este UBL de ejemplo, la línea y el desglose llevan la categoría E. '
        'La base es de 100 € y la cuota es cero. En el desglose, busca '
        '<code>TaxExemptionReasonCode</code> (BT-121) dentro de <code>TaxCategory</code>.</p>'
        '<p><a href="./ejemplos/caso-ubl-vatex-es.xml" download>Descargar el UBL de prueba con VATEX-ES-IVA20</a></p>'
        '<p>Abre el archivo en el <a href="./#herramienta">validador</a>. Con la lista del CEN '
        '1.3.17, Glosa-e muestra la nota IVA-VATEX-ES. La presencia del código en la lista '
        'no acredita que la operación esté exenta.</p>'
        '<p>En una copia, cambia solo <code>VATEX-ES-IVA20</code> por el código inventado '
        '<code>VATEX-ES-20-1</code>. Al repetir la prueba aparecerá el error '
        '<a href="./codigo-BR-CL-22.html">BR-CL-22</a>.</p>'
    ),
    "BR-CO-09": (
        '<h2>Si el identificador empieza por EL</h2>'
        '<p>Conserva EL en el número de IVA griego. Usa GR en el campo de país si la dirección está en Grecia. '
        'Si el validador rechaza EL, comprueba la versión de las reglas y consulta el '
        '<a href="./codigo-IVA-PREFIJO-EL.html">ejemplo de IVA-PREFIJO-EL</a>.</p>'
    ),
    "IVA-PREFIJO-EL": (
        '<h2>Dónde se escribe EL y dónde se escribe GR</h2>'
        '<p>En el <a href="./ejemplos/caso-ubl-prefijo-el.xml" download>UBL de prueba con dos partes griegas</a>, '
        'busca al vendedor. Su identificador de IVA (BT-31) figura como '
        '<code>EL000000000</code> en <code>PartyTaxScheme</code>, dentro de <code>CompanyID</code>. '
        'El país de su dirección (BT-40) figura como <code>GR</code> en '
        '<code>Country</code>, dentro de <code>IdentificationCode</code>.</p>'
        '<p>El número es ficticio. Al abrir el ejemplo en Glosa-e verás la nota IVA-PREFIJO-EL. '
        'Conserva EL en el número de IVA. Si recibes <a href="./codigo-BR-CO-09.html">BR-CO-09</a>, '
        'pide la versión exacta de las reglas. La corrección de EL en el repositorio del CEN '
        'es posterior a la versión 1.3.17 usada en la comparación.</p>'
        '<p><a href="./bitacora-iva-griego-el-gr-erp.html">Cómo comprobar si el ERP conserva el número de IVA</a></p>'
    ),
    "FIRMA-VACIA": (
        '<h2>Cómo distinguir una firma vacía de una ausente</h2>'
        '<p>En una copia de lectura del XML, localiza <code>Signature</code> y abre '
        '<code>SignedInfo</code>. Si hay un <code>SignatureValue</code> pero ninguna '
        '<code>Reference</code>, la firma tiene valor y aun así no identifica qué datos cubre.</p>'
        '<p>Si el archivo Facturae carece de firma integrada, consulta '
        '<a href="./codigo-FIRMA-FALTA.html">FIRMA-FALTA</a>. Si hay referencias, '
        'comprueba <a href="./codigo-FIRMA-NO-CUBRE.html">qué parte de la factura cubren</a>. '
        'Conserva el original sin editar.</p>'
    ),
    "SPFE-GARANTIA": (
        '<h2>Una garantía de 500 € en una certificación de obra</h2>'
        '<p>Sobre 10.000 €, el cliente retiene un 5 % como garantía. Si el programa resta '
        '500 € como descuento del documento, quedan 9.500 € antes de impuestos. '
        'Comprueba si el contrato prevé un descuento o si esos 500 € se cobrarán más adelante.</p>'
        '<p>Glosa-e busca en UBL un <code>AllowanceCharge</code> con '
        '<code>ChargeIndicator</code> igual a <code>false</code> y un motivo '
        '(<code>AllowanceChargeReason</code>) que contenga <code>garant</code>. Si solo dice <code>5 %</code>, '
        'esta comprobación no identifica la garantía.</p>'
        '<p>Contrasta la certificación, la cláusula de devolución y la fecha de entrega. '
        'La nota no confirma la base aplicable ni la aceptación por la AEAT. Para una retención '
        'fiscal, consulta <a href="./codigo-SPFE-RETENCION.html">SPFE-RETENCION</a>.</p>'
    ),
}


def _lectura(codigo: str) -> str:
    partes = []
    if codigo in _ALCANCE:
        filas = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in _ALCANCE[codigo])
        partes.append(f'<dl class="procedencia">{filas}</dl>')
    if codigo in _LECTURA:
        pagina, titulo = _LECTURA[codigo]
        ancla = {"incidencias": "#rechazos-aeat", "banco": "#trae"}.get(pagina, "")
        partes.append(f'<p><a href="./{pagina}.html{ancla}">{titulo}</a></p>')
    return "".join(partes)


def _origen_acuse(codigo: str) -> str:
    partes = []
    if codigo in errores_de_la_aeat.REGLAS:
        ancla = ancla_de_rechazo(codigo)
        partes.append(
            f'<aside class="origen-acuse"><b>¿El código aparece en un acuse de la AEAT?</b> '
            f'Contrasta el texto recibido con los <a href="./{NOMBRE}#{ancla}">'
            f'mensajes de {codigo}</a> de la lista del {errores_de_la_aeat.PUBLICADA}.</aside>'
        )
    return "".join(partes)


def _explicacion(texto: str) -> str:
    """Separar párrafos solo entre frases completas, fuera de marcas de código."""
    parrafos = []
    inicio = 0
    for fin in re.finditer(r"[.?!] (?=[A-ZÁÉÍÓÚ¿¡])", texto):
        i = fin.end()
        trozo = texto[inicio:i]
        if (len(trozo) >= 120 or (not parrafos and len(trozo) >= 55)) and trozo.count(chr(96)) % 2 == 0 and trozo.count("**") % 2 == 0:
            parrafos.append(trozo.strip())
            inicio = i
    if inicio < len(texto):
        parrafos.append(texto[inicio:])
    salida = [f'<p class="dice">{_con_marcas(p)}</p>' for p in parrafos]
    if len(texto) > 350 and len(salida) > 1:
        return (salida[0] + "<details><summary>Explicación completa y excepciones</summary>"
                + "".join(salida[1:]) + "</details>")
    return "".join(salida)


def que_revisar(codigo: str) -> str:
    """La misma orientación para la ficha completa y la búsqueda por mensaje."""
    if codigo in _REVISION_DE_LA_FICHA:
        return _REVISION_DE_LA_FICHA[codigo][0]
    return _REVISION_DE_CODIGOS_PROPIOS.get(codigo) or PASOS.get(codigo, "")


def _ficha(uno: Codigo, todos: list[Codigo], implementacion: str | None = None,
           campo_por_formato: tuple[str, bool, dict[str, str]] | None = None) -> str:
    texto, propia = explicar(uno.codigo, uno.familia)
    etiqueta, detalle = _norma(uno.codigo)

    if texto:
        dice = _explicacion(texto)
    else:
        dice = (
            '<p class="dice">Todavía no tiene una explicación escrita. Lo que '
            "se sabe de él está aquí abajo: con qué gravedad sale, de qué "
            "norma viene la exigencia y qué parte del validador lo emite.</p>"
        )
    matices = []
    if texto and not propia:
        matices.append(
            "Esta es la explicación de la familia "
            f"<b>{html.escape(uno.familia)}</b>: dice de dónde viene la "
            "exigencia, no qué ha pasado exactamente en tu factura. Este "
            "código todavía no tiene una suya."
        )
    origen = "Glosa-e · Solución pública española" if uno.codigo.startswith("SPFE-") else "Glosa-e"
    aviso_origen = ""
    if uno.codigo.startswith("SPFE-"):
        aviso_origen = (
            '<details><summary>Distinguir un acuse de la AEAT</summary>'
            '<p>Este código es de Glosa-e, no de la AEAT. Los códigos SPFE- de rechazo '
            'de la AEAT terminan en un número, como SPFE-CORE-18. Los de Glosa-e no llevan números.</p></details>'
        )
    matiz = "".join(f'<p class="matiz">{m}</p>' for m in matices)
    revision = _REVISION_DE_LA_FICHA.get(uno.codigo)
    detalle_revision = ""
    if revision:
        que, enlace, rotulo = revision
        detalle_revision = (
            f'<div class="probar"><b>Qué revisar</b><p>{html.escape(que)}</p>'
            f'<p><a href="{enlace}">{html.escape(rotulo)}</a>.</p></div>'
        )
    elif que := que_revisar(uno.codigo):
        detalle_revision = f'<div class="probar"><b>Qué revisar</b><p>{html.escape(que)}</p></div>'
    procedencia = f"{etiqueta}: {detalle}"
    if etiqueta == normas.CASA:
        tema = {
            "COPIA": "Correspondencia entre Facturae y la copia UBL.",
            "IVA": "Comprobaciones y notas del desglose fiscal.",
        }.get(uno.familia, "")
        procedencia = ("Código de Glosa-e. " + tema).rstrip()
    lugar = f"<code>validador/{html.escape(uno.modulo)}:{uno.linea}</code>"
    if implementacion:
        lugar = f'<a href="{html.escape(implementacion, quote=True)}#L{uno.linea}">{lugar}</a>'
    fuentes = _FUENTES_DE_LA_FICHA[etiqueta] if etiqueta != normas.CASA else ()
    enlaces = " · ".join(
        f'<a class="fuente-ficha" href="{html.escape(url, quote=True)}">{html.escape(nombre)}</a>'
        for nombre, url in fuentes
    )
    fila_de_fuentes = f"<div><dt>Fuentes</dt><dd>{enlaces}</dd></div>" if enlaces else ""
    rutas = campo_por_formato[2] if campo_por_formato else {}
    sin_campo = tuple(nombre for nombre, ruta in rutas.items() if ruta == SIN_MAPA)

    inicio, separador, resto = dice.partition("<details>")
    ampliacion = separador + resto
    if uno.codigo == "SPFE-INFORMACION-ADICIONAL":
        detalle_revision += (
            '<ul class="propiedades-linea"><li><code>INFO</code> Información adicional</li>'
            '<li><code>REGI</code> Clave de régimen</li><li><code>RCAT</code> Referencia catastral</li></ul>'
        )
    return (
        '<article class="ficha-codigo">'
        f'<p class="migas"><a href="./{NOMBRE}">Catálogo de códigos</a> '
        f"&middot; familia {html.escape(uno.familia)}</p>"
        '<div class="titulo-ficha">'
        f"<h1>{html.escape(uno.codigo)}</h1>"
        f'<p class="gravedades">{_chips(uno.gravedades)}</p></div>'
        f'<p class="origen-ficha">{origen}</p>{_origen_acuse(uno.codigo)}'
        f'<h2 class="significado">Qué significa</h2>{inicio}{detalle_revision}{ampliacion}'
        f"{_CASOS.get(uno.codigo, '')}{_lectura(uno.codigo)}{matiz}{aviso_origen}"
        f"{_detalle_de_gravedad(uno, sin_campo)}{_detalle_de_campo(campo_por_formato)}"
        '<details class="origen-regla"><summary>Fuentes y origen de la regla</summary>'
        '<dl class="procedencia">'
        f"<div><dt>De dónde viene</dt><dd>{html.escape(procedencia)}</dd></div>"
        f"{fila_de_fuentes}"
        '</dl></details><details><summary>Detalles técnicos</summary>'
        f'<p>Implementación · archivo y línea<br>{lugar}</p></details>'
        '<p><a href="./#herramienta">Ir al validador</a></p>'
        f"{_hermanos(uno, todos)}"
        "</article>"
    )


def _enmarcar(plantilla: str, titulo: str, descripcion: str, cuerpo: str) -> str:
    """Mete un cuerpo en el armazón y le pone su título y su descripción.

    Hace la misma cirugía que `bitacora._pagina` sobre otra plantilla. No se
    comparten porque comparten la operación y no la decisión: allí el título
    es el del artículo y aquí se compone con el código, y una función que
    sirva para las dos acabaría con un parámetro que diga cuál de las dos es.
    """
    salida = SOLO_CATALOGO.sub("", plantilla).replace(HUECO, cuerpo)
    salida = re.sub(
        r"<title>.*?</title>",
        f"<title>{html.escape(titulo)} &middot; Glosa-e</title>",
        salida, count=1, flags=re.S,
    )
    return re.sub(
        r'<meta name="description" content="[^"]*">',
        f'<meta name="description" content="{html.escape(descripcion)}">',
        salida, count=1,
    )


def montar_fichas(plantilla: Path, destino: Path,
                  carpeta: Path | None = None) -> list[str]:
    """Escribe una página por código. Devuelve los ficheros escritos.

    `destino` es la carpeta del sitio montado, no un fichero.
    """
    texto = plantilla.read_text(encoding="utf-8")
    if HUECO not in texto:
        raise ValueError(
            f"«{plantilla}» ya no lleva la marca {HUECO}, que es donde va cada "
            "código. Sin ella se publicarían 160 páginas vacías, que es de las "
            "cosas que no dan error."
        )
    if not SOLO_CATALOGO.search(texto):
        raise ValueError(
            f"«{plantilla}» ya no marca con `<!-- SOLO EL CATALOGO -->` lo que "
            "es solo del catálogo. Sin esa marca, cada página de un código "
            "saldría con el titular «Qué significa cada aviso» y un buscador "
            "que no filtra nada."
        )

    codigos = codigos_del_paquete(carpeta)
    malos = [c.codigo for c in codigos if not _SEGURO.match(c.codigo)]
    if malos:
        raise ValueError(
            "estos códigos no se pueden escribir en un nombre de fichero, así "
            f"que no tendrían página propia: {', '.join(malos)}. Antes de "
            "publicarlos hay que decidir cómo se llaman."
        )

    escritos = []
    implementaciones = _implementaciones(
        carpeta if carpeta is not None else Path(__file__).parent,
        {c.modulo for c in codigos},
    )
    campos = en16931.campos_obligatorios_por_formato() if carpeta is None else {}
    for uno in codigos:
        nombre = nombre_de(uno.codigo)
        (destino / nombre).write_text(
            _enmarcar(
                texto,
                f"{uno.codigo} · qué significa y de dónde sale",
                _resumen(uno),
                _ficha(uno, codigos, implementaciones.get(uno.modulo),
                       campos.get(uno.codigo)),
            ),
            encoding="utf-8",
        )
        escritos.append(nombre)
    return escritos
