# -*- coding: utf-8 -*-
"""La bitácora: lo que se va midiendo, publicado con la fecha y la fuente.

Por qué existe
--------------
Este proyecto produce sin parar una cosa que casi nadie publica: medidas sobre
facturas reales, contra normas que se mueven. Eso llevaba meses cayendo en
`HALLAZGOS.md`, que es un fichero de un repositorio y no lo lee un asesor
fiscal. La bitácora es el mismo material puesto donde sí se lee.

No es un blog de novedades del producto. La regla de qué entra es la misma que
la del resto de la casa: **si no está medido, no se publica**, y si está
medido se publica con la fecha en que se midió y con la fuente al lado.

Por qué se genera y no se escribe
---------------------------------
Porque el armazón —la cabecera, el menú, el pie, el aviso legal— es el mismo
en todas las páginas del sitio y ya hay una prueba que se niega a dejarlo
diverger. Si cada entrada fuera una página entera escrita a mano, publicar la
sexta sería copiar el menú por sexta vez, y el día que cambie una línea del
aviso legal habría que acordarse de siete sitios. Aquí se escribe **solo el
artículo** y el armazón lo pone `bitacora.html`, que es la plantilla.

El guardián, y por qué es de fecha y de fuente
----------------------------------------------
Una entrada sin fecha no es una medida: es una opinión con tipografía. Y una
entrada sin fuente le pide al lector que se fíe, que es exactamente lo que
este validador dice no hacer. Las dos cosas son fáciles de olvidar escribiendo
deprisa y **ninguna se nota al mirar la página publicada** —sale bien, se lee
bien, y no hay forma de saber de cuándo es ni de dónde salió—, que es el
disfraz de siempre.

Así que no se avisa: no se monta. `SinEntrada` para las dos.

Estática y sin Pyodide, a propósito
------------------------------------
Se llega desde un buscador a leer un texto. Bajar catorce megas de intérprete
para eso sería cobrar carísimo por nada, igual que en el catálogo de códigos.
"""
from __future__ import annotations

import datetime as _dt
import html
from validador import secciones
import re
from dataclasses import dataclass
from pathlib import Path

from validador import atom

__all__ = [
    "CANAL",
    "CARPETA",
    "Entrada",
    "HUECO",
    "NOMBRE",
    "PREFIJO",
    "SinEntrada",
    "canal",
    "leer_entradas",
    "montar_bitacora",
]

NOMBRE = "bitacora.html"
# El canal Atom de los artículos, desde el 25-10-2026. Hasta ese día iban en el
# de las novedades, mezclados con las reglas, y se contaban dos veces.
CANAL = "bitacora.xml"
# Donde viven los artículos, dentro de `web/`. Son trozos, no páginas: no
# llevan cabecera ni pie porque se los pone la plantilla.
CARPETA = "bitacora"
# La marca de la plantilla donde se pega el cuerpo. Si desaparece, montar no
# falla solo: publica una bitácora sin una sola entrada.
HUECO = "<!-- AQUI VA EL CUERPO -->"
# Cada entrada se monta **al lado** de la plantilla y no dentro de una carpeta.
# La razón es de rutas: la cabecera compartida enlaza `./glosa.css`, `./` y
# `./legal.html`, y el sello de la huella busca esa línea letra por letra. Una
# entrada un nivel más abajo obligaría a reescribir esas rutas a `../`, que es
# una transformación que **no da error cuando se hace mal**: la página sale, y
# sale sin estilo. Se prefiere una dirección más fea y ningún camino nuevo.
PREFIJO = "bitacora-"

_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Lo que un buscador enseña de cada artículo: el `<title>`, con la marca detrás,
# y la descripción. Desde el 19-11-2026 tienen tope, porque los nueve artículos
# de ese día pasaban de los dos: títulos de 71 a 112 caracteres con la marca y
# descripciones de 254 a 867, y lo que pasa del corte sale con puntos
# suspensivos o Google escribe otro. Los topes son los de práctica habitual
# (Google corta por píxeles y no por letras, y aquí no está medido dónde); son
# los mismos que cumple la portada.
#
# El titular del artículo, `data-titulo`, se queda como está: es el que se lee
# en la página, en el índice y en el canal, y ahí no estorba que sea largo.
# Para el buscador va `data-titulo-corto`, y `data-descripcion` en vez de la
# entradilla; las dos solo hacen falta si lo de siempre no cabe.
MARCA_DEL_TITULO = " · Glosa-e"
MAXIMO_DEL_TITULO = 70
MAXIMO_DE_LA_DESCRIPCION = 160


class SinEntrada(Exception):
    """Una entrada no dice de cuándo es, o no dice de dónde sale."""


@dataclass(frozen=True)
class Entrada:
    """Un artículo leído de `web/bitacora/`, ya comprobado."""

    ruta: Path
    slug: str
    titulo: str
    fecha: _dt.date
    entradilla: str
    fuentes: int
    cuerpo: str
    # La fecha del último cambio que la entrada **dice** que tuvo: la suya, o
    # la de su último «Corregida el…» o «Actualizada el…», si es más tarde.
    cambiada: _dt.date
    # Lo que se le da al buscador cuando el titular o la entradilla no caben
    # (ver `MAXIMO_DEL_TITULO`). Vacíos, va lo de siempre.
    titulo_corto: str = ""
    descripcion: str = ""

    @property
    def en_el_buscador(self) -> str:
        """El título del `<title>`, sin la marca."""
        return self.titulo_corto or self.titulo

    @property
    def resumen(self) -> str:
        """La descripción de la cabecera."""
        return self.descripcion or self.entradilla

    @property
    def nombre(self) -> str:
        """Cómo se llama esta entrada una vez montada."""
        return f"{PREFIJO}{self.slug}.html"

    @property
    def dicha(self) -> str:
        """La fecha como la lee una persona: «7 de septiembre de 2026»."""
        return _fecha_visible(self.fecha)


_MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def _atributo(cuerpo: str, nombre: str) -> str:
    """El valor de `data-<nombre>` del `<article>` de cabeza, o cadena vacía.

    Se lee con expresión regular y no con lxml a propósito: esto corre al
    montar el sitio, donde lxml está, pero también lo llaman las pruebas sobre
    ficheros sueltos. Un trozo de HTML escrito aquí mismo no necesita un
    analizador entero para sacarle un atributo que está en la primera línea.
    """
    hallado = re.search(
        r'<article\b[^>]*\bdata-' + re.escape(nombre) + r'="([^"]*)"', cuerpo
    )
    return hallado.group(1).strip() if hallado else ""


def _fuentes_de(cuerpo: str) -> int:
    """Cuántos enlaces hay en el pie de fuentes. Cero es lo que se persigue."""
    pie = re.search(
        r'<footer class="fuentes">(.*?)</footer>', cuerpo, re.S
    )
    return len(re.findall(r"<a\b", pie.group(1))) if pie else 0


# Las marcas con que una entrada dice que se tocó después de publicarse. Es lo
# que va al `lastmod` del sitemap, y por qué no vale otra cosa está medido: el
# artículo de EDIFACT es del 7 de septiembre y se actualizó el 7 de octubre, y
# el de la copia fiel, del 21 de septiembre, se corrigió el 26 y se actualizó
# el 7 de octubre. Con `data-fecha` el sitemap le diría a Google que no han
# cambiado. La fecha del último commit tampoco vale: la historia se rehízo el
# 21-10-2026 y todas dicen ese día.
#
# Un retoque que no merece la marca —una errata, unas comillas— no cuenta, y
# está bien que no cuente: no es contenido nuevo que un buscador deba volver a
# leer. Lo que se cuenta al lector como cambio es lo que se le cuenta a Google.
_CAMBIO = re.compile(
    r"<b>(?:Corregida|Actualizada) el (\d{1,2}) de ([a-z]+) de (\d{4})"
)


def _cambios(ruta: Path, cuerpo: str) -> list[_dt.date]:
    """Las fechas de las marcas de cambio. Se niega ante una que no se lee."""
    fechas = []
    for dia, mes, anyo in _CAMBIO.findall(cuerpo):
        if mes not in _MESES:
            raise SinEntrada(
                f"«{ruta.name}» dice que se cambió el «{dia} de {mes} de {anyo}», "
                "y ese mes no existe. Ignorarla dejaría en el sitemap una fecha "
                "anterior al cambio, que es decirle a un buscador que no lo hubo."
            )
        try:
            fechas.append(_dt.date(int(anyo), _MESES.index(mes) + 1, int(dia)))
        except ValueError as error:
            raise SinEntrada(
                f"«{ruta.name}» tiene una marca de cambio imposible: {error}"
            ) from error
    return fechas


def leer_entradas(carpeta: Path) -> list[Entrada]:
    """Lee y comprueba todas las entradas. La más nueva primero.

    Se niega en cuanto una no cumple, con el nombre del fichero delante: una
    bitácora a la que le falta la mitad de una entrada es peor que una a la
    que le falta la entrada entera, porque la primera no se ve.
    """
    entradas: list[Entrada] = []
    for ruta in sorted(carpeta.glob("*.html")):
        cuerpo = ruta.read_text(encoding="utf-8")
        slug = ruta.stem

        crudo = _atributo(cuerpo, "fecha")
        if not _FECHA.match(crudo):
            raise SinEntrada(
                f"«{ruta.name}» no dice de cuándo es. Hace falta "
                f'`<article data-fecha="AAAA-MM-DD">` y hay «{crudo or "nada"}». '
                "Una entrada sin fecha no es una medida: es una opinión con "
                "tipografía, y publicada no hay forma de notarlo."
            )
        try:
            fecha = _dt.date.fromisoformat(crudo)
        except ValueError as error:
            raise SinEntrada(f"«{ruta.name}» tiene una fecha imposible: {error}") from error

        titulo = _atributo(cuerpo, "titulo")
        if not titulo:
            raise SinEntrada(
                f"«{ruta.name}» no tiene `data-titulo`, así que en el índice "
                "saldría una fila sin nombre y en la pestaña del navegador, "
                "nada."
            )

        entradilla = _atributo(cuerpo, "entradilla")
        if not entradilla:
            raise SinEntrada(
                f"«{ruta.name}» no tiene `data-entradilla`. Es lo que se lee "
                "en el índice y lo que se lleva un buscador; sin ella la "
                "entrada existe y no la encuentra nadie."
            )

        titulo_corto = _atributo(cuerpo, "titulo-corto")
        largo = len(html.unescape(titulo_corto or titulo)) + len(MARCA_DEL_TITULO)
        if largo > MAXIMO_DEL_TITULO:
            raise SinEntrada(
                f"{ruta.name} tendría un título de {largo} caracteres con la "
                f"marca, y el tope es {MAXIMO_DEL_TITULO}: el buscador lo cortaría "
                "o escribiría otro. Pon uno más corto en `data-titulo-corto`; el "
                "titular de la página se queda como está."
            )
        descripcion = _atributo(cuerpo, "descripcion")
        largo = len(html.unescape(descripcion or entradilla))
        if largo > MAXIMO_DE_LA_DESCRIPCION:
            raise SinEntrada(
                f"{ruta.name} tendría una descripción de {largo} caracteres, y "
                f"el tope es {MAXIMO_DE_LA_DESCRIPCION}: el buscador la cortaría "
                "o escribiría otra. Pon una más corta en `data-descripcion`; la "
                "entradilla del índice se queda como está."
            )

        cuantas = _fuentes_de(cuerpo)
        if not cuantas:
            raise SinEntrada(
                f"«{ruta.name}» no lleva `<footer class=\"fuentes\">` con al "
                "menos un enlace. Una entrada sin fuente le pide al lector "
                "que se fíe, que es justo lo que esta herramienta dice no "
                "hacer."
            )

        entradas.append(Entrada(
            ruta=ruta, slug=slug, titulo=titulo, fecha=fecha,
            entradilla=entradilla, fuentes=cuantas, cuerpo=cuerpo,
            cambiada=max([fecha, *_cambios(ruta, cuerpo)]),
            titulo_corto=titulo_corto, descripcion=descripcion,
        ))

    repetidos = sorted({e.slug for e in entradas
                        if sum(1 for o in entradas if o.slug == e.slug) > 1})
    if repetidos:
        raise SinEntrada(
            "Dos entradas se llaman igual y una pisaría a la otra al montar: "
            + ", ".join(repetidos)
        )

    return sorted(entradas, key=lambda e: (e.fecha, e.slug), reverse=True)


_PORTADA = """<div class="portada">
  <h1>Guías y casos</h1>
  <p class="entrada-lema">Elige el problema que tienes delante. Cada caso incluye la fecha y las fuentes de la prueba.</p>
  <p>Si la factura tiene errores pero la prueba pasa, consulta el
  <a href="./banco.html#ejemplo-cuadre">ejemplo del banco con dos errores de cuadre</a>.</p>
  <p><a href="./novedades.html">Cambios del validador</a></p>
  <!-- AQUI VA COMO SEGUIR EL BLOG -->
</div>
"""

_TEMAS = (
    ("El total o el desglose de impuestos no cuadra",
     ("tres-pruebas-con-glosa-e", "desglose-igic-cii", "precios-con-iva-incluido")),
    ("Dos validadores dan resultados distintos",
     ("iva-griego-el-gr-erp", "mismo-xml-distintas-reglas", "validador-oficial-1-3-17")),
    ("Cómo interpretar un acuse o un rechazo de la AEAT",
     ("acuse-200-solucion-publica", "lista-de-errores-y-reglas")),
    ("La copia UBL difiere del Facturae original",
     ("copia-fiel-comparada", "copia-fiel-nadie-traduce")),
    ("Qué campos exige cada formato",
     ("orden-contra-el-borrador", "rectificativas-sin-bg-es-1", "edifact-reglas-de-2018")),
)
_RESUMEN_DEL_INDICE = {
    "orden-contra-el-borrador": "Los campos españoles pasan de 52 filas a 33 y 13 de las 61 rutas de los anexos publicados en el BOE no existen en UBL.",
    "rectificativas-sin-bg-es-1": "La Orden lleva las referencias de las rectificativas al grupo de documentos justificativos y añade cinco calificadores L10.",
    "acuse-200-solucion-publica": "Los ejemplos de la AEAT muestran el 200 en remisión, anulación y comunicación de estados.",
}


def _fecha_visible(dia: _dt.date) -> str:
    return f"{dia.day} de {_MESES[dia.month - 1]} de {dia.year}"


def _conceptos(e: Entrada) -> str:
    """Códigos citados y términos técnicos, sin indexar el pie ni la navegación."""
    terminos = re.findall(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+\b", e.cuerpo)
    for nombre in ("PAYMENT", "Peppol", "IGIC", "IPSI", "EANCOM", "CII", "UBL",
                   "Facturae", "EDIFACT", "AEAT", "CEN", "IVA", "XRechnung", "ZUGFeRD"):
        if re.search(r"\b" + nombre + r"\b", e.cuerpo, re.I):
            terminos.append(nombre)
    return html.escape(" ".join(sorted(set(terminos))))


def _indice(entradas: list[Entrada], dominio: str) -> str:
    """La lista del índice. Sin entradas dice que no hay, en vez de callar."""
    if not entradas:
        return _PORTADA.replace("<!-- AQUI VA COMO SEGUIR EL BLOG -->", "") + (
            '<p class="vacio">Todavía no hay ninguna entrada publicada.</p>'
        )
    portada = _PORTADA.replace(
        "<!-- AQUI VA COMO SEGUIR EL BLOG -->",
        atom.suscripcion("Recibir guías y casos por Atom", f"{dominio}/{CANAL}") + atom.GUION_DE_COPIA,
    )

    def fila(e: Entrada) -> str:
        revisada = (
            f'<span>Revisado el <time datetime="{e.cambiada.isoformat()}">'
            f'{_fecha_visible(e.cambiada)}</time></span>' if e.cambiada > e.fecha else ""
        )
        return (
            f'<li data-conceptos="{_conceptos(e)}">\n'
            f'  <a href="./{e.nombre}">\n'
            f'    <time datetime="{e.fecha.isoformat()}">{html.escape(e.dicha)}</time>\n'
            f'    <span class="tema-caso">{html.escape(_tema(e.slug))}</span>\n'
            f'    <b>{html.escape(e.titulo)}</b>\n'
            f'    <span>{html.escape(_RESUMEN_DEL_INDICE.get(e.slug, e.entradilla))}</span>\n'
            + revisada +
            '  </a>\n'
            '</li>'
        )
    asignadas = {slug for _, slugs in _TEMAS for slug in slugs}
    temas = (*_TEMAS, ("Otros artículos", tuple(e.slug for e in entradas if e.slug not in asignadas)))
    bloques = [portada]
    for titulo, slugs in temas:
        filas = [fila(e) for e in entradas if e.slug in slugs]
        if filas:
            bloques.append(f'<div class="tema-blog"><h2>{html.escape(titulo)}</h2>'
                           '<ul class="entradas">' + "\n".join(filas) + "</ul></div>")
    return "\n".join(bloques)


def _pagina(plantilla: str, titulo: str, descripcion: str, cuerpo: str) -> str:
    """Mete un cuerpo en la plantilla y le pone su título y su descripción."""
    salida = plantilla.replace(HUECO, cuerpo)
    salida = re.sub(
        r"<title>.*?</title>",
        "<title>{} &middot; Glosa-e</title>".format(html.escape(titulo)),
        salida, count=1, flags=re.S,
    )
    return re.sub(
        r'<meta name="description" content="[^"]*">',
        '<meta name="description" content="{}">'.format(html.escape(descripcion)),
        salida, count=1,
    )


def _cuadros_con_teclado(cuerpo: str) -> str:
    # El desbordamiento depende del ancho y del navegador. El acceso por
    # teclado va en el HTML, también para quien desactive JavaScript.
    def rotular(cuadro: re.Match[str]) -> str:
        titulo = html.unescape(re.sub(r"<[^>]+>", "", cuadro["titulo"]))
        nombre = html.escape(" ".join(titulo.split()), quote=True)
        return f'<div class="cuadro" tabindex="0" role="region" aria-label="{nombre}">' + cuadro["inicio"]

    return re.sub(
        r'<div class="cuadro">(?P<inicio>\s*<table\b[^>]*>\s*<caption>(?P<titulo>.*?)</caption>)',
        rotular, cuerpo, flags=re.S,
    )


def montar_bitacora(plantilla: Path, carpeta: Path, destino: Path, dominio: str) -> list[Entrada]:
    """Escribe el índice y una página por entrada. Devuelve lo publicado.

    `destino` es la carpeta del sitio montado, no un fichero: de aquí salen
    `bitacora.html` y un `bitacora-<slug>.html` por cada artículo.
    """
    texto = plantilla.read_text(encoding="utf-8")
    if HUECO not in texto:
        raise SinEntrada(
            f"«{plantilla.name}» ya no lleva `{HUECO}`, así que la bitácora se "
            "publicaría sin una sola entrada y sin que nada fallara."
        )

    entradas = leer_entradas(carpeta) if carpeta.is_dir() else []

    (destino / NOMBRE).write_text(
        _pagina(
            texto,
            secciones.GUIAS,
            secciones.DESCRIPCION_GUIAS,
            _indice(entradas, dominio),
        ),
        encoding="utf-8",
    )

    for e in entradas:
        volver = (
            '<p class="volver"><a href="./bitacora.html">&larr; '
            "Guías y casos</a></p>"
        )
        # Solo la fecha editorial aislada. Las rectificaciones fechadas se conservan.
        cuerpo = e.cuerpo.replace(
            f'<p class="metodo"><b>Actualizada el {_fecha_visible(e.cambiada)}.</b></p>', "", 1
        )
        fecha = f'<p class="fechas-caso">Publicado el <time datetime="{e.fecha}">{e.dicha}</time>'
        if e.cambiada > e.fecha:
            fecha += f' · Revisado el <time datetime="{e.cambiada}">{_fecha_visible(e.cambiada)}</time>'
        cuerpo = re.sub(r'<time datetime="[^"]+">[^<]+</time>\s*(<h1>.*?</h1>)',
                        r'\1' + "\n  " + fecha + "</p>", cuerpo, count=1, flags=re.S)
        (destino / e.nombre).write_text(
            _pagina(texto, e.en_el_buscador, e.resumen,
                    volver + _ambito_del_caso(e.slug) + "\n" + _cuadros_con_teclado(cuerpo)),
            encoding="utf-8",
        )

    return entradas


def _tema(slug: str) -> str:
    """La fecha y la procedencia deben quedar visibles al entrar desde un buscador."""
    ambitos = {
        "tres-pruebas-con-glosa-e": "UBL · Importes y casos de la AEAT en España",
        "mismo-xml-distintas-reglas": "Perfiles · UBL y CII",
        "iva-griego-el-gr-erp": "Grecia · IVA del vendedor en UBL",
        "precios-con-iva-incluido": "EN 16931 · Importes y redondeo",
        "validador-oficial-1-3-17": "EN 16931 · Versión 1.3.17 · España",
        "desglose-igic-cii": "España · IGIC e IPSI en CII",
        "copia-fiel-comparada": "España · Copia UBL",
        "copia-fiel-nadie-traduce": "España · De Facturae a UBL",
        "edifact-reglas-de-2018": "EDIFACT · EANCOM",
        "rectificativas-sin-bg-es-1": "España · Rectificativas",
        "orden-contra-el-borrador": "España · Comparación histórica",
        "acuse-200-solucion-publica": "España · Acuses de la AEAT",
        "lista-de-errores-y-reglas": "España · Códigos de la AEAT",
    }
    return ambitos.get(slug, "Caso práctico")


def _ambito_del_caso(slug: str) -> str:
    return f'<p class="ambito-caso">{html.escape(_tema(slug))}</p>'


def canal(entradas: list[Entrada], dominio: str) -> str:
    """El canal Atom de la bitácora: un artículo por entrada, con su entradilla.

    El id de cada una es la dirección del artículo, la misma que tenía en el
    canal de las novedades, para que quien ya lo leyó allí no lo vea como
    nuevo si se cambia de canal. Se niega sin artículos: el canal tendría que
    inventarse una fecha.
    """
    if not entradas:
        raise SinEntrada("la bitácora no tiene artículos, y su canal no tendría "
                         "ni una entrada ni una fecha cierta")
    ordenadas = sorted(entradas, key=lambda e: (e.fecha, e.slug), reverse=True)
    return atom.canal(
        dominio=dominio, nombre=CANAL, pagina=NOMBRE.removesuffix(".html"),
        titulo="Glosa-e · " + secciones.GUIAS,
        subtitulo="Lo que Glosa-e va midiendo sobre facturas y normas reales, "
                  "con la fecha en que se midió y la fuente al lado.",
        entradas=[atom.Entrada(
            titulo=e.titulo, enlace=atom.direccion(dominio, f"./{e.nombre}"),
            publicada=e.fecha, cambiada=e.cambiada, resumen=e.entradilla)
            for e in ordenadas],
        sin_entradas=ordenadas[0].fecha)
