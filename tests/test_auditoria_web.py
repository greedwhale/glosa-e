from types import SimpleNamespace

from validador import __main__, auditoria_web
from validador.codigos import Codigo


def test_detecta_roturas_en_el_sitio_que_se_va_a_servir(tmp_path, monkeypatch):
    dominio = auditoria_web.DOMINIO
    codigo = Codigo("BR-01", ("error",), "en16931.py", 1)
    monkeypatch.setattr(auditoria_web, "codigos_del_paquete", lambda: [codigo])
    paginas = {
        "index": '<a href="./incidencias#BR-01">Consultar la regla</a>',
        "incidencias": '<article class="codigo-ficha" id="BR-01"><div class="margen">'
                       '<span>error</span></div></article>',
        "codigo-BR-01": '<p class="gravedades"><span>error</span></p>',
    }
    urls = []
    for nombre, cuerpo in paginas.items():
        url = dominio + ("/" if nombre == "index" else "/" + nombre)
        urls.append(url)
        (tmp_path / (nombre + ".html")).write_text(
            f'<html><head><title>{nombre}</title><meta name="description" content="{nombre}">'
            f'<link rel="canonical" href="{url}"><meta property="og:url" content="{url}">'
            f'<meta property="og:title" content="{nombre}">'
            f'<meta property="og:description" content="{nombre}"></head>'
            f'<body><main><h1>{nombre.removeprefix("codigo-")}</h1>{cuerpo}</main></body></html>',
            encoding="utf-8",
        )
    mapa = tmp_path / "sitemap.xml"
    def publicar(lista):
        return "<urlset>" + "".join(f"<url><loc>{u}</loc></url>" for u in lista) + "</urlset>"

    mapa.write_text(publicar(urls), encoding="utf-8")
    assert auditoria_web.auditar(tmp_path) == []

    def cambiar(nombre, antes, despues):
        pagina = tmp_path / nombre
        pagina.write_text(pagina.read_text(encoding="utf-8").replace(antes, despues), encoding="utf-8")

    mapa.write_text(publicar(urls[:-1] + urls[:1]), encoding="utf-8")
    cambiar("index.html", "./incidencias#BR-01", "./incidencias#BR-02")
    cambiar("index.html", "</main>", '<a href="./perdido">Perdido</a></main>')
    cambiar("incidencias.html", 'rel="canonical"', 'rel="alternate"')
    cambiar("codigo-BR-01.html", "<span>error</span>", "<span>nota</span>")
    errores = "\n".join(auditoria_web.auditar(tmp_path))
    for problema in (
        "Mapa: falta", "Mapa: se repite", "ancla ausente", "destino ausente",
        "dirección canónica incorrecta", "gravedades distintas",
    ):
        assert problema in errores


def test_el_montaje_para_publicar_sale_con_dos_si_la_auditoria_falla(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(__main__.paquete, "montar_sitio", lambda *a, **k: SimpleNamespace(carpeta=tmp_path))
    monkeypatch.setattr(auditoria_web, "auditar", lambda _: ["index.html: destino ausente"])
    assert __main__._montar_sitio(tmp_path, exigir_paquete=True) == 2
    assert "index.html: destino ausente" in capsys.readouterr().err
