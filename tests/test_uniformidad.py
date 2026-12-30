"""Coherencia entre los nombres públicos, los canales y los términos de búsqueda."""

from pathlib import Path

from lxml import html

from validador import bitacora, novedades, secciones


WEB = Path(__file__).resolve().parents[1] / "web"


def test_cabeceras_y_pies_comparten_destinos():
    for ruta in WEB.rglob("*.html"):
        if ruta.parent.name == "bitacora":
            continue
        pagina = html.fromstring(ruta.read_text(encoding="utf-8"))
        if ruta.name == "en.html" or "en" in ruta.relative_to(WEB).parts:
            assert pagina.get("lang") == "en"
            assert {"/en", "/en/developers"} <= set(pagina.xpath("//header//a/@href"))
            assert pagina.xpath('//header//a[@hreflang="es" and @lang="es"]')
            assert pagina.xpath('//footer//a[@href="/legal" and @hreflang="es"]')
            continue
        for zona in ("header", "footer"):
            enlaces = pagina.xpath(f"//body/{zona}//a")
            for clave in ("novedades", "bitacora", "incidencias", "banco", "preguntas", "preparar"):
                titulo, destino, *_ = secciones.DESTINOS[clave]
                destino = destino if "#" in destino else destino + ".html"
                assert any(a.get("href") == destino and titulo in a.text_content()
                           for a in enlaces), (ruta.name, zona, destino)
            assert any(a.get("href") == secciones.BOLETIN for a in enlaces) == (zona == "header")
        for canal in pagina.xpath('//link[@rel="alternate" and @type="application/atom+xml"]'):
            clave = Path(canal.get("href")).stem
            assert canal.get("title") == "Glosa-e · " + secciones.DESTINOS[clave][0]
        assert "Sigue las novedades" not in pagina.text_content()


def test_los_canales_se_identifican_por_su_contenido():
    entradas = bitacora.leer_entradas(WEB / "bitacora")
    cambios = novedades.leer(WEB / "novedades.txt")
    dominio = "https://www.glosa-e.com"
    for canal, nombre in ((bitacora.canal(entradas, dominio), secciones.GUIAS),
                          (novedades.canal(cambios, dominio), secciones.CAMBIOS)):
        assert f"<title>Glosa-e · {nombre}</title>" in canal


def test_los_casos_se_pueden_encontrar_por_codigo_y_concepto():
    entradas = bitacora.leer_entradas(WEB / "bitacora")
    indice = html.fromstring(bitacora._indice(entradas, "https://www.glosa-e.com"))
    for slug, termino in (("tres-pruebas-con-glosa-e", "BR-CO-10"),
                          ("mismo-xml-distintas-reglas", "Peppol"),
                          ("iva-griego-el-gr-erp", "BT-31"),
                          ("acuse-200-solucion-publica", "PAYMENT"),
                          ("rectificativas-sin-bg-es-1", "SPFE-RECTIFICATIVA")):
        enlace = f"./bitacora-{slug}.html"
        conceptos = indice.xpath("//li[a/@href=$ruta]/@data-conceptos", ruta=enlace)
        assert len(conceptos) == 1 and termino in conceptos[0].split()


def test_los_pasos_de_revision_identifican_codigos_reales():
    from validador import pasos_de_revision
    from validador.codigos import codigos_del_paquete

    codigos = {entrada.codigo for entrada in codigos_del_paquete()}
    assert pasos_de_revision.PASOS.keys() <= codigos
    assert all(paso.strip() for paso in pasos_de_revision.PASOS.values())
