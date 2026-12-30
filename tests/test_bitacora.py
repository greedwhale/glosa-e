# -*- coding: utf-8 -*-
"""La bitácora, montada de verdad y rota a propósito.

Por qué existe
--------------
`bitacora.py` genera el índice y una página por artículo, y lo hace **durante
la construcción del sitio**. Sin pruebas, la primera vez que corre de verdad
es en Vercel, con el despliegue a medias: un fallo ahí no es un test rojo, es
una página publicada a la que le falta media entrada, o un sitio entero que no
sube. Es exactamente lo que le pasó al generador del catálogo de códigos y por
lo que aquel tiene ahora sus propias pruebas.

Lo que se comprueba, en este orden de importancia:

1. **Que el guardián se niegue.** Es lo único que evita publicar una entrada
   sin fecha o sin fuente, y las dos cosas son invisibles en la página ya
   montada: sale bien, se lee bien y nadie sabe de cuándo es. Cada negativa se
   provoca rompiendo una entrada de verdad.
2. **Que el armazón sea el mismo.** El motivo de generar en vez de escribir es
   que el menú y el aviso legal no se copien una vez por artículo. Si una
   entrada acabara con un menú distinto, el generador no estaría sirviendo
   para nada.
3. Que el índice liste todo lo que hay, que cada entrada tenga su título y su
   descripción, y que lo publicado se pueda analizar como HTML.
"""
from __future__ import annotations

import pathlib
import re

import pytest

from validador import bitacora

RAIZ = pathlib.Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"
PLANTILLA = WEB / bitacora.NOMBRE
ARTICULOS = WEB / bitacora.CARPETA


# --- Lo que hay publicado hoy ------------------------------------------------

def test_la_plantilla_conserva_su_hueco():
    """Sin la marca, la bitácora se publica vacía y nada falla."""
    assert bitacora.HUECO in PLANTILLA.read_text(encoding="utf-8"), (
        f"«{bitacora.NOMBRE}» ya no lleva `{bitacora.HUECO}`. Sin esa marca el "
        "índice sale sin una sola entrada y el montaje no se queja.")


def test_hay_al_menos_una_entrada():
    assert ARTICULOS.is_dir() and list(ARTICULOS.glob("*.html")), (
        f"no hay ni un artículo en «web/{bitacora.CARPETA}/». Una bitácora "
        "vacía enlazada desde el menú de todas las páginas es una promesa sin "
        "cumplir.")


def test_todas_las_entradas_de_hoy_pasan_el_guardian():
    """Lo publicado cumple. Si no, el sitio no se monta y esto lo dice antes."""
    entradas = bitacora.leer_entradas(ARTICULOS)
    assert len(entradas) == len(list(ARTICULOS.glob("*.html")))
    for e in entradas:
        assert e.fuentes >= 1
        assert e.titulo and e.entradilla


def test_las_entradas_van_de_la_mas_nueva_a_la_mas_vieja(tmp_path):
    for nombre, fecha in (("vieja", "2026-01-02"), ("nueva", "2026-08-09"),
                          ("media", "2026-05-05")):
        (tmp_path / f"{nombre}.html").write_text(
            _entrada(fecha=fecha), encoding="utf-8")
    assert [e.slug for e in bitacora.leer_entradas(tmp_path)] == [
        "nueva", "media", "vieja"]


# --- El guardián, provocado --------------------------------------------------
#
# Cada una de estas rompe una entrada por un sitio distinto y comprueba que no
# se monta. Se escriben a un directorio temporal, no sobre `web/`: una prueba
# que rompe lo publicado para comprobar que romperlo falla deja el repositorio
# roto si se corta a la mitad.

def _entrada(fecha: str = "2026-09-07", titulo: str = "Un título",
             entradilla: str = "Una entradilla.",
             fuentes: str = '<footer class="fuentes"><ul><li>'
                            '<a href="https://www.boe.es/">BOE</a></li></ul></footer>') -> str:
    atributos = []
    if fecha is not None:
        atributos.append(f'data-fecha="{fecha}"')
    if titulo is not None:
        atributos.append(f'data-titulo="{titulo}"')
    if entradilla is not None:
        atributos.append(f'data-entradilla="{entradilla}"')
    return (f'<article class="entrada" {" ".join(atributos)}>\n'
            f"  <h1>{titulo}</h1>\n  <p>Cuerpo.</p>\n  {fuentes}\n</article>\n")


class TestLoQueVeElBuscador:
    """Desde el 19-11-2026, el título y la descripción con tope: el titular y
    la entradilla se quedan, y para el buscador va su versión corta."""

    LARGO = "Un titular largo de verdad, de los que se leen bien en la página entera"

    def test_un_titulo_que_no_cabe_no_se_publica(self, tmp_path):
        (tmp_path / "x.html").write_text(_entrada(titulo=self.LARGO), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="data-titulo-corto"):
            bitacora.leer_entradas(tmp_path)

    def test_con_el_corto_si(self, tmp_path):
        (tmp_path / "x.html").write_text(_entrada(titulo=self.LARGO).replace(
            "data-entradilla=", 'data-titulo-corto="Un titular corto" data-entradilla='),
            encoding="utf-8")
        e, = bitacora.leer_entradas(tmp_path)
        assert (e.titulo, e.en_el_buscador) == (self.LARGO, "Un titular corto")

    def test_el_tope_cuenta_la_marca(self, tmp_path):
        cabe = "x" * (bitacora.MAXIMO_DEL_TITULO - len(bitacora.MARCA_DEL_TITULO))
        (tmp_path / "x.html").write_text(_entrada(titulo=cabe), encoding="utf-8")
        assert bitacora.leer_entradas(tmp_path)
        (tmp_path / "x.html").write_text(_entrada(titulo=cabe + "x"), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="tope"):
            bitacora.leer_entradas(tmp_path)

    def test_una_descripcion_que_no_cabe_no_se_publica(self, tmp_path):
        larga = "Una entradilla larga. " * 8
        (tmp_path / "x.html").write_text(_entrada(entradilla=larga), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="data-descripcion"):
            bitacora.leer_entradas(tmp_path)
        (tmp_path / "x.html").write_text(_entrada(entradilla=larga).replace(
            "data-entradilla=", 'data-descripcion="La corta." data-entradilla='),
            encoding="utf-8")
        e, = bitacora.leer_entradas(tmp_path)
        assert (e.entradilla, e.resumen) == (larga.strip(), "La corta.")


class TestLoQueNoSePublica:
    def test_sin_fecha(self, tmp_path):
        (tmp_path / "x.html").write_text(_entrada(fecha=None), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="de cuándo es"):
            bitacora.leer_entradas(tmp_path)

    def test_con_una_fecha_que_no_es_una_fecha(self, tmp_path):
        (tmp_path / "x.html").write_text(
            _entrada(fecha="7 de septiembre"), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="de cuándo es"):
            bitacora.leer_entradas(tmp_path)

    def test_con_una_fecha_imposible(self, tmp_path):
        """`2026-02-31` cumple la forma y no existe."""
        (tmp_path / "x.html").write_text(
            _entrada(fecha="2026-02-31"), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="fecha imposible"):
            bitacora.leer_entradas(tmp_path)

    def test_sin_titulo(self, tmp_path):
        (tmp_path / "x.html").write_text(_entrada(titulo=None), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="data-titulo"):
            bitacora.leer_entradas(tmp_path)

    def test_sin_entradilla(self, tmp_path):
        (tmp_path / "x.html").write_text(
            _entrada(entradilla=None), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="data-entradilla"):
            bitacora.leer_entradas(tmp_path)

    def test_sin_pie_de_fuentes(self, tmp_path):
        (tmp_path / "x.html").write_text(_entrada(fuentes=""), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="fuentes"):
            bitacora.leer_entradas(tmp_path)

    def test_con_un_pie_de_fuentes_sin_un_solo_enlace(self, tmp_path):
        """El pie está y no lleva nada. Es el caso que más fácil se cuela."""
        (tmp_path / "x.html").write_text(
            _entrada(fuentes='<footer class="fuentes"><h2>De dónde sale</h2>'
                             "</footer>"), encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="fuentes"):
            bitacora.leer_entradas(tmp_path)

    def test_sin_el_hueco_de_la_plantilla_no_escribe_nada(self, tmp_path):
        plantilla = tmp_path / bitacora.NOMBRE
        plantilla.write_text("<html><body>sin marca</body></html>",
                             encoding="utf-8")
        articulos = tmp_path / "articulos"
        articulos.mkdir()
        (articulos / "x.html").write_text(_entrada(), encoding="utf-8")
        destino = tmp_path / "salida"
        destino.mkdir()
        with pytest.raises(bitacora.SinEntrada, match="HUECO|AQUI VA EL CUERPO"):
            bitacora.montar_bitacora(plantilla, articulos, destino, "https://www.glosa-e.com")
        assert not list(destino.iterdir()), (
            "se ha negado, pero ha dejado ficheros escritos a medias")


# --- Lo que se monta ---------------------------------------------------------

@pytest.fixture(scope="module")
def montado(tmp_path_factory) -> pathlib.Path:
    """El sitio de verdad: la plantilla y los artículos que hay publicados."""
    destino = tmp_path_factory.mktemp("bitacora")
    bitacora.montar_bitacora(PLANTILLA, ARTICULOS, destino, "https://www.glosa-e.com")
    return destino


def test_se_escribe_el_indice_y_una_pagina_por_entrada(montado):
    entradas = bitacora.leer_entradas(ARTICULOS)
    esperados = {bitacora.NOMBRE} | {e.nombre for e in entradas}
    assert {p.name for p in montado.iterdir()} == esperados


def test_el_indice_enlaza_todas_las_entradas(montado):
    indice = (montado / bitacora.NOMBRE).read_text(encoding="utf-8")
    for e in bitacora.leer_entradas(ARTICULOS):
        assert f'href="./{e.nombre}"' in indice, (
            f"«{e.slug}» está publicada y el índice no lleva a ella: existe y "
            "no la encuentra nadie.")


def test_los_recorridos_no_duplican_articulos_y_llevan_al_caso_del_banco(montado):
    from lxml import html

    indice = html.parse(str(montado / bitacora.NOMBRE))
    enlaces = indice.xpath('//div[@class="tema-blog"]//li/a/@href')
    assert sorted(enlaces) == sorted("./" + e.nombre for e in bitacora.leer_entradas(ARTICULOS))
    assert indice.xpath('//main//a[@href="./banco.html#ejemplo-cuadre"]')
    banco = html.parse(str(WEB / "banco.html"))
    ejemplo, = banco.xpath('//main/section[@id="ejemplo-cuadre"]')
    assert ejemplo.xpath('.//a[@download]/@href') == ["./ejemplos/f-0006.xml"]
    assert not ejemplo.xpath('ancestor-or-self::*[@hidden] | .//script')
    assert banco.xpath('//*[@id="trae" and not(ancestor-or-self::*[@hidden])]')


def test_cada_entrada_lleva_su_titulo_y_su_descripcion(montado):
    for e in bitacora.leer_entradas(ARTICULOS):
        texto = (montado / e.nombre).read_text(encoding="utf-8")
        assert f"<title>{e.en_el_buscador} &middot; Glosa-e</title>" in texto
        assert f'<meta name="description" content="{e.resumen}">' in texto
        assert texto.count("<title>") == 1


def test_el_menu_de_cada_entrada_es_el_del_resto_del_sitio(montado):
    """La razón de generar en vez de escribir. Si esto falla, no sirve de nada."""
    def menu(texto: str) -> str:
        return texto[texto.index("<!-- MENU"):
                     texto.index("<!-- FIN MENU -->") + len("<!-- FIN MENU -->")]

    referencia = menu((WEB / "index.html").read_text(encoding="utf-8"))
    for pagina in sorted(montado.iterdir()):
        assert menu(pagina.read_text(encoding="utf-8")) == referencia, (
            f"«{pagina.name}» lleva un menú distinto del de la portada")


def test_lo_publicado_es_html_que_se_puede_analizar(montado):
    from lxml import html as lhtml

    for pagina in sorted(montado.iterdir()):
        arbol = lhtml.fromstring(pagina.read_text(encoding="utf-8"))
        assert arbol.xpath("//header") and arbol.xpath("//footer")


def test_cada_entrada_publica_su_fecha_en_forma_de_maquina(montado):
    """`<time datetime>` para que un lector o un buscador la lea sin adivinar."""
    for e in bitacora.leer_entradas(ARTICULOS):
        texto = (montado / e.nombre).read_text(encoding="utf-8")
        assert f'datetime="{e.fecha.isoformat()}"' in texto


def test_ninguna_entrada_promete_certificar():
    """La tesis de la casa, aplicada a lo que se publica en su nombre.

    Es la palabra que este proyecto no puede usar sobre sí mismo: una glosa
    explica, no da fe. En un artículo suelto se cuela con facilidad, y en el
    sitio publicado nadie la va a ver hasta que la cite alguien.
    """
    prohibidas = re.compile(
        r"\b(certificamos|certifica que|garantizamos|damos fe)\b", re.I)
    for ruta in sorted(ARTICULOS.glob("*.html")):
        hallado = prohibidas.findall(ruta.read_text(encoding="utf-8"))
        assert not hallado, (
            f"«{ruta.name}» dice {hallado}. Glosa-e no certifica nada y no "
            "puede decir que lo haga ni de pasada.")


# Lo que hizo sonar a máquina el "Cómo se midió" del borrador del 24-11-2026:
# contar el procedimiento con sus herramientas y sus cautelas de laboratorio
# («leída como lo lee Java», «se comprobó en el PDF, no solo en el texto sacado
# de él», «con esa búsqueda»). Una persona cuenta qué bajó, cuándo, si cambió
# y qué quiere decir lo que afirma, y ya.
_ACTA = re.compile(
    r"como lo lee|huella|esta máquina|a propósito|no solo en el|sacado de|"
    r"con esa búsqueda|trozo a trozo|elemento a elemento|uno por uno|"
    r"se rompió|las pruebas lo detectan|\bpypdf\b|\bgrep\b|\bpython\b|"
    r"con el código que se sirve|con el código publicado", re.I)
_PALABRAS_DEL_METODO = 90
# Desde aquí vale; los artículos de antes se escribieron sin esta regla.
_METODO_DESDE = "2026-11-24"


def _tono_de_acta(metodo: str) -> list[str]:
    """Lo que hace que el párrafo de método suene a acta de una máquina."""
    texto = " ".join(re.sub(r"<[^>]+>", " ", metodo).split())
    fallos = [f"«{m}»" for m in _ACTA.findall(texto)]
    if len(texto.split()) > _PALABRAS_DEL_METODO:
        fallos.append(f"{len(texto.split())} palabras (como mucho {_PALABRAS_DEL_METODO})")
    return fallos


def test_el_metodo_de_las_entradas_nuevas_no_suena_a_maquina():
    """Pedido por el titular el 24-11-2026: que no se note la IA.

    El párrafo de método se escribe como lo contaría quien lo hizo: qué se
    bajó y cuándo, si cambió, de qué fecha es y qué quiere decir que algo no
    esté. Sin herramientas, sin cautelas de laboratorio y corto.
    """
    for ruta in sorted(ARTICULOS.glob("*.html")):
        texto = ruta.read_text(encoding="utf-8")
        fecha = re.search(r'data-fecha="([\d-]+)"', texto)
        metodo = re.search(r'<p class="metodo">(.*?)</p>', texto, re.S)
        if not fecha or fecha.group(1) < _METODO_DESDE or not metodo:
            continue
        fallos = _tono_de_acta(metodo.group(1))
        assert not fallos, (
            f"«{ruta.name}»: el párrafo de método suena a acta: {', '.join(fallos)}. "
            "Cuéntalo como lo contaría quien lo hizo.")


def test_el_vigilante_del_metodo_caza_el_texto_que_lo_motivo():
    """Roto a mano: el párrafo que hubo que cambiar el 24-11-2026 no pasa."""
    viejo = ("<b>Cómo se midió.</b> Los ficheros se bajaron el 23 de noviembre de "
             "2026 y se guardó su huella; el 24 se volvieron a bajar y son los "
             "mismos. Las reglas de la lista se contaron con su fichero, leído como "
             "lo lee Java. La página 23 se comprobó en el PDF, no solo en el texto "
             "sacado de él. Que una regla no esté quiere decir que no se ha "
             "encontrado con esa búsqueda.")
    assert len(_tono_de_acta(viejo)) >= 4
    bueno = ("<b>Cómo se comprobó.</b> Los dos ficheros se descargaron del portal "
             "de la AEAT el 23 y el 24 de noviembre, sin cambios de un día a otro. "
             "Cada regla de la lista se buscó en el documento por los campos que "
             "nombra y por su texto, y donde dice que una regla no está, es que no "
             "se encontró.")
    assert _tono_de_acta(bueno) == []


def test_ninguna_entrada_lleva_rayas():
    """La raya (—) hace que un texto suene escrito por una máquina.

    Lo decidió el titular el 28-09-2026, y es justo lo contrario de lo que
    quiere un artículo firmado por una persona. Los incisos van entre comas o
    entre paréntesis. Una entrada nueva se escribe cada lunes, así que es donde
    más fácil se cuela.
    """
    for ruta in sorted(ARTICULOS.glob("*.html")):
        texto = ruta.read_text(encoding="utf-8")
        assert "—" not in texto, (
            f"«{ruta.name}» lleva {texto.count('—')} raya(s). Los incisos, "
            "entre comas o entre paréntesis.")


def test_el_menu_del_sitio_lleva_a_la_bitacora():
    """Publicada y sin enlazar sería una carpeta bonita que no lee nadie."""
    portada = (WEB / "index.html").read_text(encoding="utf-8")
    assert f'href="./{bitacora.NOMBRE}"' in portada


# --- La fecha del último cambio, para el sitemap ------------------------------
#
# Va al `lastmod`, y por eso tiene que ser la que la entrada dice y no otra:
# con `data-fecha` a secas, el artículo de EDIFACT (del 7 de septiembre,
# actualizado el 7 de octubre) le diría a Google que no ha cambiado.


class TestLaFechaDelUltimoCambio:
    def test_sin_marcas_es_la_suya(self, tmp_path):
        (tmp_path / "x.html").write_text(_entrada(fecha="2026-09-07"), encoding="utf-8")
        (una,) = bitacora.leer_entradas(tmp_path)
        assert una.cambiada == una.fecha

    def test_con_marcas_es_la_ultima(self, tmp_path):
        cuerpo = _entrada(fecha="2026-09-07").replace(
            "<p>Cuerpo.</p>",
            "<p><b>Actualizada el 7 de octubre de 2026.</b> Algo.</p>"
            "<p><b>Corregida el 26 de septiembre de 2026, a mano.</b> Otro.</p>")
        (tmp_path / "x.html").write_text(cuerpo, encoding="utf-8")
        (una,) = bitacora.leer_entradas(tmp_path)
        assert una.cambiada.isoformat() == "2026-10-07"

    def test_con_una_marca_de_un_mes_que_no_existe(self, tmp_path):
        """Ignorarla dejaría en el sitemap una fecha anterior al cambio."""
        cuerpo = _entrada().replace(
            "<p>Cuerpo.</p>", "<p><b>Corregida el 7 de setiembre de 2026.</b></p>")
        (tmp_path / "x.html").write_text(cuerpo, encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="ese mes no existe"):
            bitacora.leer_entradas(tmp_path)

    def test_con_una_marca_imposible(self, tmp_path):
        cuerpo = _entrada().replace(
            "<p>Cuerpo.</p>", "<p><b>Actualizada el 31 de septiembre de 2026.</b></p>")
        (tmp_path / "x.html").write_text(cuerpo, encoding="utf-8")
        with pytest.raises(bitacora.SinEntrada, match="marca de cambio imposible"):
            bitacora.leer_entradas(tmp_path)

    def test_las_revisadas_el_3_de_diciembre_lo_dicen(self):
        """Se actualizó la fecha del cambio sin sustituir la de publicación."""
        por_nombre = {e.slug: e for e in bitacora.leer_entradas(ARTICULOS)}
        for slug in (
            "acuse-200-solucion-publica", "copia-fiel-comparada",
            "copia-fiel-nadie-traduce", "desglose-igic-cii", "edifact-reglas-de-2018",
            "mismo-xml-distintas-reglas",
            "orden-contra-el-borrador", "precios-con-iva-incluido",
            "rectificativas-sin-bg-es-1", "validador-oficial-1-3-17",
        ):
            marca = "Corregida" if slug == "rectificativas-sin-bg-es-1" else "Actualizada"
            assert f"{marca} el 3 de diciembre de 2026" in por_nombre[slug].cuerpo, slug
            assert por_nombre[slug].cambiada > por_nombre[slug].fecha, slug
        lista = por_nombre["lista-de-errores-y-reglas"]
        assert "Actualizada el 4 de diciembre de 2026" in lista.cuerpo
        assert lista.fecha.isoformat() == "2026-11-24"
        for entrada in por_nombre.values():
            if entrada.slug == "validador-oficial-1-3-17":
                assert entrada.fecha.isoformat() == "2026-10-26"
                assert entrada.cambiada.isoformat() == "2026-12-30"
                assert "issues/532" in entrada.cuerpo
                assert "commit/07682d7185214989c903923664ae5cf233b4cf31" in entrada.cuerpo
                assert "GR-R-003" in entrada.cuerpo
            elif entrada.fecha.isoformat() <= "2026-12-07":
                assert entrada.cambiada.isoformat() == "2026-12-13", entrada.slug
                assert "Actualizada el 13 de diciembre de 2026" in entrada.cuerpo


# --- El canal Atom de la bitácora, desde el 25-10-2026 ------------------------

def test_el_ensayo_del_iva_griego_separa_los_campos_y_enlaza_la_comparacion():
    entradas = {e.slug: e for e in bitacora.leer_entradas(ARTICULOS)}
    ensayo = entradas["iva-griego-el-gr-erp"]
    comparacion = entradas["validador-oficial-1-3-17"]
    assert ensayo.fecha.isoformat() == "2026-12-30"
    for dato in ("BT-31", "BT-40", "GR-R-003", "EL000000000", "GR000000000"):
        assert f'<code class="dato">{dato}</code>' in ensayo.cuerpo
    assert f'href="./{ensayo.nombre}"' in comparacion.cuerpo
    assert f'href="./{comparacion.nombre}"' in ensayo.cuerpo


def test_el_canal_lleva_cada_articulo_con_su_direccion_limpia():
    from lxml import etree
    atom = {"a": "http://www.w3.org/2005/Atom"}
    dominio = "https://www.glosa-e.com"
    entradas = bitacora.leer_entradas(ARTICULOS)
    raiz = etree.fromstring(bitacora.canal(entradas, dominio).encode("utf-8"))
    assert raiz.find("a:link[@rel='self']", atom).get("href") == f"{dominio}/bitacora.xml"
    ids = [e.findtext("a:id", namespaces=atom) for e in raiz.findall("a:entry", atom)]
    # El id es la dirección del artículo, la misma que tenía en el canal de
    # las novedades hasta el 25-10-2026: quien ya lo leyó allí no lo ve nuevo.
    assert sorted(ids) == sorted(f"{dominio}/{e.nombre.removesuffix('.html')}"
                                 for e in entradas)
    assert len(set(ids)) == len(ids) == len(entradas)
    ultima = max(e.cambiada for e in entradas)
    assert raiz.findtext("a:updated", namespaces=atom) == f"{ultima.isoformat()}T00:00:00Z"


def test_sin_articulos_el_canal_se_niega():
    with pytest.raises(bitacora.SinEntrada, match="no tiene artículos"):
        bitacora.canal([], "https://www.glosa-e.com")


# --- Se llama Blog, desde el 28-10-2026 ---------------------------------------

def test_en_la_pagina_se_llama_guias_y_casos():
    """La biblioteca se presenta por su utilidad y conserva las direcciones.
    Las direcciones se quedan (`bitacora.html`, `bitacora-*.html` y su canal,
    `bitacora.xml`): están indexadas y hay lectores suscritos, y cambiarlas
    rompería los dos sin ganar nada que se vea."""
    sin_comentarios = re.compile(r"<!--.*?-->|/\*.*?\*/", re.S)
    for pagina in sorted(WEB.glob("*.html")):
        texto = sin_comentarios.sub("", pagina.read_text(encoding="utf-8"))
        assert "Bitácora" not in texto and ">bitácora<" not in texto, (
            f"«{pagina.name}» vuelve a llamar Bitácora a lo que en la página es el Blog")
    assert "<h1>Guías y casos</h1>" in bitacora._PORTADA
