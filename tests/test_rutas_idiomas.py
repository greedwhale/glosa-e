"""Contrato de E01-A. Estos destinos de ensayo no se publican."""
from dataclasses import replace
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree

import pytest

from validador import auditoria_web, indexnow, paquete, rutas_idiomas, tarjetas

# La clave lógica conserva la identidad al cambiar de idioma.
PARES = {
    "portada": {"es": "/", "en": "/en"},
    "desarrolladores": {"es": "/desarrolladores", "en": "/en/developers"},
    "BR-CO-10": {"es": "/codigo-BR-CO-10", "en": "/en/errors/BR-CO-10"},
}


def destinos():
    return {ruta: (pagina, idioma) for pagina, par in PARES.items()
            for idioma, ruta in par.items()}


def preparar(carpeta):
    for ruta, (pagina, idioma) in destinos().items():
        fichero = indexnow._fichero(paquete.DOMINIO + ruta, carpeta)
        fichero.parent.mkdir(parents=True, exist_ok=True)
        fichero.write_text(
            f'<html lang="{idioma}"><head><title>{pagina}</title>'
            f'<meta name="description" content="Prueba {pagina}"></head>'
            f'<body>{pagina}</body></html>', encoding="utf-8")


def test_ida_y_vuelta_sin_colisiones(tmp_path):
    preparar(tmp_path)
    rutas = destinos()
    assert len(rutas) == 6
    assert len({r.casefold() for r in rutas}) == 6
    archivos = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.html"))
    assert archivos == ["codigo-BR-CO-10.html", "desarrolladores.html", "en.html",
                        "en/developers.html", "en/errors/BR-CO-10.html", "index.html"]
    mapa = ElementTree.fromstring(paquete._sitemap(archivos))
    urls = [n.text for n in mapa.findall("{*}url/{*}loc")]
    assert sorted(urls) == sorted(paquete.DOMINIO + r for r in rutas)
    for archivo in archivos:
        url = paquete._direccion(archivo)
        assert indexnow._fichero(url, tmp_path) == tmp_path / archivo
        ruta = url.removeprefix(paquete.DOMINIO)
        pagina, idioma = rutas[ruta]
        otra = "es" if idioma == "en" else "en"
        assert rutas[PARES[pagina][otra]] == (pagina, otra)
        assert PARES[pagina][idioma] == ruta
        assert rutas_idiomas.alternativas(archivo) == PARES[pagina]
        assert ruta == "/" or not ruta.endswith("/")


@pytest.mark.parametrize("recurso", [
    "glosa.js?v=12345678", "guia.json", "paquete.zip", "PAQUETE.json",
    "dist/rueda.json", "dist/12345678/factura_e.whl", "ejemplos/f-0006.xml",
    "pyodide/314.0.6/pyodide.js", "prueba.py", "glosa.css",
])
def test_recursos_no_dependen_de_la_profundidad(recurso):
    for ruta in destinos():
        assert urljoin(paquete.DOMINIO + ruta, "/" + recurso) == paquete.DOMINIO + "/" + recurso
    # Control negativo. La misma referencia relativa de la portada cambia de destino.
    ficha = paquete.DOMINIO + PARES["BR-CO-10"]["en"]
    assert urljoin(ficha, "./" + recurso) != paquete.DOMINIO + "/" + recurso


def test_descubrimiento_del_montaje(tmp_path):
    preparar(tmp_path)
    fichas = {p.relative_to(tmp_path).as_posix(): tarjetas.Tarjeta("t.png", "12345678", "Prueba")
              for p in tmp_path.rglob("*.html")}
    assert paquete._para_buscadores(tmp_path, de_cada_una=fichas) == 6
    mapa = ElementTree.parse(tmp_path / "sitemap.xml")
    assert sorted(n.text for n in mapa.findall("{*}url/{*}loc")) == sorted(
        paquete.DOMINIO + ruta for ruta in destinos())
    for nombre in fichas:
        texto = (tmp_path / nombre).read_text(encoding="utf-8")
        assert f'rel="canonical" href="{paquete._direccion(nombre)}"' in texto
        for idioma, ruta in rutas_idiomas.alternativas(nombre).items():
            assert f'hreflang="{idioma}" href="{paquete.DOMINIO}{ruta}"' in texto
        assert ('content="en_GB"' in texto) == nombre.startswith("en")


def test_una_ficha_anidada_sin_tarjeta_impide_el_montaje(tmp_path):
    preparar(tmp_path)
    planas = {p.name: tarjetas.Tarjeta("t.png", "12345678", "Prueba")
              for p in tmp_path.glob("*.html")}
    with pytest.raises(paquete.SinTarjetas, match="en/errors/BR-CO-10.html"):
        paquete._para_buscadores(tmp_path, de_cada_una=planas)


@pytest.mark.parametrize("ruta", ["/en/", "/en.html", "/index", "/en/../x", "//otro", "/en#ancla"])
def test_indexnow_solo_acepta_rutas_limpias(tmp_path, ruta):
    with pytest.raises(ValueError):
        indexnow._fichero(paquete.DOMINIO + ruta, tmp_path)


def test_dependencias_y_revisiones(tmp_path, monkeypatch):
    preparar(tmp_path)
    actuales = rutas_idiomas.unidades(tmp_path, tmp_path)
    revisadas = tuple(rutas_idiomas.Revision(k, "en", contrato, h, "revisada")
                      for k, (contrato, h) in actuales.items())
    assert len(revisadas) == 6
    assert not rutas_idiomas.pendientes(actuales, revisadas)
    assert rutas_idiomas.pendientes(actuales, revisadas[1:]) == ["BR-CO-10.suma"]
    with pytest.raises(ValueError, match="duplicada"):
        rutas_idiomas.pendientes(actuales, revisadas + revisadas[:1])
    for cambio in (dict(estado="borrador"), dict(parametros=()), dict(huella="caducada")):
        mal = (replace(revisadas[0], **cambio), *revisadas[1:])
        assert rutas_idiomas.pendientes(actuales, mal) == ["BR-CO-10.suma"]
    monkeypatch.setitem(rutas_idiomas.idiomas._AYUDA, "BR-S-08", ("Nueva", "New"))
    assert rutas_idiomas.pendientes(rutas_idiomas.unidades(tmp_path, tmp_path), revisadas) == [
        "BR-S-08.suma", "portada", "desarrolladores"]


def test_auditoria_de_anclas_y_mayusculas(tmp_path):
    preparar(tmp_path)
    (tmp_path / "sitemap.xml").write_text("<urlset/>", encoding="utf8")
    origen = tmp_path / "en/developers.html"
    ficha = tmp_path / "en/errors/BR-CO-10.html"
    ficha.write_text('<p id="suma">Sum</p>', encoding="utf8")
    origen.write_text('<a href="/en/errors/BR-CO-10#suma">OK</a>'
                      '<a href="/en/errors/BR-CO-10#otro">Bad</a>'
                      '<a href="/en/errors/br-co-10">Bad</a>', encoding="utf8")
    errores = [e for e in auditoria_web.auditar(tmp_path) if "en/developers.html:" in e]
    assert any("ancla ausente" in e and "#otro" in e for e in errores)
    assert any("destino ausente" in e and "br-co-10" in e for e in errores)
    assert not any("#suma" in e for e in errores)


def test_plural_sin_traduccion_bloquea_la_revision(tmp_path, monkeypatch):
    preparar(tmp_path)
    ingles = rutas_idiomas.idiomas._ingles
    monkeypatch.setattr(rutas_idiomas.idiomas, "_ingles",
                        lambda p: None if getattr(p, "cantidad", 1) > 1 else ingles(p))
    with pytest.raises(ValueError, match="BR-CO-10.suma"):
        rutas_idiomas.unidades(tmp_path, tmp_path)


def test_guia_movil_en_las_tres_cabeceras_inglesas():
    from lxml import html

    web = Path(paquete.__file__).parents[1] / "web"
    for ruta in ("en.html", "en/developers.html", "en/errors/BR-CO-10.html"):
        doc = html.fromstring((web / ruta).read_text("utf8"))
        assert len(doc.xpath('//header/nav[contains(concat(" ", @class, " "), " rutas-piloto ")]')) == 1
    js = (web / "guia.js").read_text("utf8")
    assert 'enIngles && document.querySelector("header .rutas-piloto")' in js
    situar = js.split("function situarAcceso() {")[1].split("situarAcceso();")[0]
    assert "if (pantallaEstrecha.matches && menu) barra.insertBefore(lanzador, menu);" in situar
    assert "else if (pantallaEstrecha.matches && piloto) piloto.append(lanzador);" in situar
    assert "else raizDelGuia.append(lanzador);" in situar
    assert 'pantallaEstrecha.addEventListener("change", situarAcceso)' in js


def test_el_guia_sigue_identificado_al_cerrar():
    js = (Path(paquete.__file__).parents[1] / "web/guia.js").read_text("utf8")
    assert 'raizDelGuia.lang = "es"' in js
    assert 'enIngles ? "Guía (ES)" : "Guía"' in js
    assert 'rotulo.textContent = nombreGuia;' in js
    assert js.count('lanzador.setAttribute("aria-label", abrirGuia)') == 2


def test_parejas_del_piloto_y_revisiones_reales(tmp_path):
    from lxml import html
    from validador import pagina_incidencias

    web = Path(paquete.__file__).parents[1] / "web"
    nuevas = rutas_idiomas.fuentes(web)
    assert nuevas == {"desarrolladores.html", "en.html", "en/developers.html", "en/errors/BR-CO-10.html"}
    pagina_incidencias.montar_fichas(web / "incidencias.html", tmp_path)
    ficha = tmp_path / "codigo-BR-CO-10.html"
    ficha.write_text(ficha.read_text("utf8").replace(
        '<p class="migas">', '<p class="migas"><a href="/en/errors/BR-CO-10" '
        'lang="en" hreflang="en">English</a> · ', 1), encoding="utf8")
    unidades = rutas_idiomas.unidades(web, tmp_path)
    assert not rutas_idiomas.pendientes(unidades, rutas_idiomas.REVISIONES)
    for nombre in nuevas:
        doc = html.fromstring((web / nombre).read_text("utf8"))
        assert len(doc.xpath("//main//h1")) == 1
        assert doc.xpath('//a[@href="mailto:contacto@glosa-e.com"]')
        assert doc.xpath("//noscript")
        assert doc.xpath('//a[@hreflang and @lang]')
        assert doc.xpath('//script[@type="application/ld+json"]')


def test_sin_una_traduccion_no_se_monta(tmp_path):
    preparar(tmp_path)
    (tmp_path / "en/errors/BR-CO-10.html").unlink()
    with pytest.raises(ValueError, match="BR-CO-10"):
        rutas_idiomas.fuentes(tmp_path)
