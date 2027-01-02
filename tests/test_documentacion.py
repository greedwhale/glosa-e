# -*- coding: utf-8 -*-
"""Las cifras publicadas y el enlace al resultado de las pruebas."""

import ast
import hashlib
import html
import re
import shutil
import subprocess
import tokenize

from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
README = RAIZ / "README.md"
README_EN = RAIZ / "README.en.md"
REFERENCIA = RAIZ / "REFERENCIA.md"
CAPITULOS = sorted((RAIZ / "docs").rglob("*.md"))
GUIAS = [RAIZ / nombre for nombre in ("CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md")]
DOCUMENTACION = [README, README_EN, REFERENCIA, *CAPITULOS, *GUIAS]


def test_las_portadas_reproducen_los_mismos_casos_y_controles():
    from collections import Counter

    es, en = (ruta.read_text(encoding="utf-8") for ruta in (README, README_EN))
    assert "[English](README.en.md)" in es
    assert "[Español](README.md)" in en
    # Cada idioma lleva a su ficha de la regla y a su guía. El piloto
    # y el validador completo siguen teniendo alcances distintos.
    equivalencias = {
        "README.md": "README.en.md",
        "https://www.glosa-e.com/en/developers": "https://www.glosa-e.com/desarrolladores",
        "https://www.glosa-e.com/en/errors/BR-CO-10": "https://www.glosa-e.com/codigo-BR-CO-10",
    }
    destinos = r'(?:\]\(|src="|href=")([^\s")]+)'
    assert Counter(re.findall(destinos, es)) == Counter(
        equivalencias.get(url, url) for url in re.findall(destinos, en)
    )
    ordenes = r"```sh\n(.*?)\n```"
    assert re.findall(ordenes, es, re.S) == re.findall(ordenes, en, re.S)
    assert re.findall(r"(\d+,\d\d) €", es) == [
        cifra.replace(".", ",") for cifra in re.findall(r"€(\d+\.\d\d)", en)
    ]
    for texto in (es, en):
        assert "AGPL-3.0-only" in texto and "Python ≥ 3.10" in texto
        assert "BR-CO-10" in texto and "BR-S-08" in texto
        assert "](ejemplos/f-0006.xml)" in texto
        assert "](https://www.glosa-e.com/en)" in texto
        assert re.search(r"\| `1` \| `0` \|", texto)
    assert "one UBL invoice at a time" in en
    assert "command-line reports are in Spanish" in en

def test_el_readme_enlaza_el_resultado_de_la_suite():
    texto = README.read_text(encoding="utf-8")
    assert re.search(r"\]\(https://github\.com/greedwhale/glosa-e/actions/runs/\d+/job/\d+\)", texto)
    assert not re.search(r"^\s*[\d.]+ tests, todos en verde\.", texto, re.M)


def test_portada_y_referencia_conservan_los_destinos_locales():
    from urllib.parse import unquote, urlsplit

    portada = README.read_text(encoding="utf-8")
    assert "# Glosa-e · " in portada
    assert "](REFERENCIA.md)" in portada
    assert 'src="web/marca/glosa-e.svg"' in portada
    for caso in ("error", "corregido"):
        ruta = f"ejemplos/caso-ubl-cuadre-{caso}.xml"
        assert f"]({ruta})" in portada
        assert f"python -m validador {ruta}" in portada
    indice = REFERENCIA.read_text(encoding="utf-8")
    assert CAPITULOS
    for capitulo in CAPITULOS:
        assert f"]({capitulo.relative_to(RAIZ).as_posix()}" in indice, capitulo
        assert "](../REFERENCIA.md)" in capitulo.read_text(encoding="utf-8"), capitulo
    for documento in [*DOCUMENTACION, RAIZ / "web" / "LEEME.md"]:
        texto = documento.read_text(encoding="utf-8")
        assert "claude.ai/artifact/" not in texto, documento
        for orden in re.findall(r"^python -m http\.server .*$", texto, re.M):
            assert "--bind 127.0.0.1" in orden and "--directory sitio" in orden, documento
        for enlace in re.findall(r'(?:\]\(|src="|href=")([^\s")]+)', texto):
            url = urlsplit(enlace)
            if url.scheme or url.netloc:
                continue
            destino = (documento.parent / unquote(url.path)).resolve() if url.path else documento
            assert destino.is_relative_to(RAIZ) and destino.exists(), (documento, enlace)
            if url.fragment:
                titulos = re.findall(r"^#+ (.+)$", destino.read_text(encoding="utf-8"), re.M)
                assert unquote(url.fragment) in {
                    re.sub(r"[^\w -]", "", titulo.lower()).replace(" ", "-")
                    for titulo in titulos
                }, enlace


# --- Las cifras que la página publica --------------------------------------
#
# El mismo problema, un piso más arriba. La página Sobre Glosa-e
# (`web/sobre.html`, que fue la tesis hasta el 25-10-2026) publica cuatro
# cifras como argumento de credibilidad, y dos de ellas se
# mueven solas: los códigos de incidencia crecen cuando alguien añade una
# regla, y las comprobaciones del navegador cuando alguien añade una al banco.
#
# Una cifra vieja ahí es peor que en el README, porque el README lo lee quien
# trabaja en esto y la página la lee quien está decidiendo si fiarse.

TESIS = RAIZ / "web" / "sobre.html"
BANCO = RAIZ / "web" / "prueba.py"


def _cifra_de_la_tesis(rotulo: str) -> int:
    """La cifra que la página publica bajo ese rótulo."""
    texto = TESIS.read_text(encoding="utf-8")
    patron = (
        r"<dt>" + re.escape(rotulo) + r"</dt>\s*<dd>(\d+)"
    )
    hallado = re.search(patron, texto)
    assert hallado, f"«{rotulo}» ya no está en {TESIS.name} con la forma esperada"
    return int(hallado.group(1))


def test_la_tesis_dice_cuantos_codigos_hay_de_verdad():
    from validador.codigos import codigos_del_paquete

    hay = len(codigos_del_paquete())
    dice = _cifra_de_la_tesis("Códigos del validador")
    assert dice == hay, (
        f"web/sobre.html dice «{dice} códigos de aviso» y hay {hay}. La página "
        f"la lee quien está decidiendo si fiarse. Cámbiala a {hay}.")


def test_la_tesis_dice_cuantas_comprobaciones_corre_el_navegador():
    # Se cuentan los decoradores del banco, que es donde están de verdad. La
    # otra forma sería correr el banco entero aquí, que necesita el paquete
    # montado y los ejemplos: esta prueba tiene que valer en un clon recién
    # bajado.
    hay = len(re.findall(r"^@comprobar\(", BANCO.read_text(encoding="utf-8"),
                         re.MULTILINE))
    dice = _cifra_de_la_tesis("Comprobaciones en tu navegador")
    assert dice == hay, (
        f"web/sobre.html dice «{dice} comprobaciones» y el banco tiene {hay}. "
        f"Cámbiala a {hay}.")


def _cifra_de_la_portada(patron: str) -> int:
    """La cifra que la portada publica con esa frase, sobre el texto con los
    saltos de línea reducidos a un espacio."""
    texto = " ".join(PORTADA.read_text(encoding="utf-8").split())
    hallados = re.findall(patron, texto)
    assert len(hallados) == 1, (
        f"«{patron}» aparece {len(hallados)} veces en la portada y tiene que "
        "aparecer una: si se ha reescrito la frase, este guardián está ciego")
    return int(hallados[0])


def test_la_portada_dice_cuantas_comprobaciones_hay_en_el_banco():
    """Desde el 25-10-2026 el banco no se corre en la portada: la portada lo
    cuenta, en "Compruébalo tú", y lleva a él."""
    hay = len(re.findall(r"^@comprobar\(", BANCO.read_text(encoding="utf-8"),
                         re.MULTILINE))
    dice = _cifra_de_la_portada(
        r'Las (\d+) comprobaciones del <a href="./banco.html">banco de pruebas</a>')
    assert dice == hay, (
        f"la portada dice que el banco tiene {dice} comprobaciones y tiene {hay}. "
        f"Cámbialo a {hay}.")


def test_la_portada_dice_cuantos_codigos_hay_explicados():
    from validador.codigos import codigos_del_paquete

    hay = len(codigos_del_paquete())
    dice = _cifra_de_la_portada(
        r'los (\d+) están <a href="./incidencias.html">explicados uno a uno')
    assert dice == hay, (
        f"la portada dice {dice} códigos explicados y hay {hay}. Cámbiala a {hay}.")


def test_sobre_dice_cuantos_codigos_tienen_ficha():
    """La misma cifra, en la lista de lo que hace, y con su propio guardián."""
    from validador.codigos import codigos_del_paquete

    texto = " ".join(TESIS.read_text(encoding="utf-8").split())
    hallados = re.findall(r"los (\d+) tienen <a href=\"\./incidencias\.html\">su ficha", texto)
    assert len(hallados) == 1, (
        "la frase de los códigos con ficha ya no está en Sobre Glosa-e con la "
        "forma esperada: o se ha reescrito, o este guardián está ciego")
    hay = len(codigos_del_paquete())
    assert int(hallados[0]) == hay, (
        f"Sobre Glosa-e dice que {hallados[0]} códigos tienen ficha y hay {hay}.")


def test_no_vuelven_los_botones_de_correo():
    """Ninguna página lleva el apartado de los tres botones de correo.

    Del 25-10-2026 al 21-11-2026 la portada y Sobre Glosa-e cerraban con
    Preguntas, propuestas o errores: tres botones con el asunto puesto y una
    nota sobre el recuento. El 21-11 el titular los quitó de las dos: el
    correo está a un clic en la barra, que desde ese día dice Contacto, y en
    el aviso legal. Su estilo se borró con ellos, así que si uno vuelve
    copiado de una versión vieja saldría sin forma.
    """
    con_botones = [p for p in PAGINAS
                   if 'class="escribir"' in (RAIZ / "web" / p).read_text(encoding="utf-8")]
    assert not con_botones, f"vuelven los botones de correo en {con_botones}"
    assert ".escribir" not in (RAIZ / "web" / "glosa.css").read_text(encoding="utf-8")


def test_la_barra_dice_contacto():
    """Desde el 21-11-2026 la entrada del correo en la barra es Contacto.

    Lo pidió el titular. Va en la barra y en el menú del móvil de las ocho
    páginas, que se copian enteros; esta prueba mira la portada y la del
    menú común se encarga del resto.
    """
    texto = (RAIZ / "web" / "index.html").read_text(encoding="utf-8")
    menu = _menu_de(RAIZ / "web" / "index.html")
    assert ">Contacto</a>" in texto and "<b>Contacto</b>" in texto
    assert "Escríbeme" not in menu


def test_la_tesis_lleva_a_sobre_glosa_e():
    """La dirección vieja está en los buscadores: que no se quede en nada.

    El 25-10-2026 la tesis pasó a ser parte de Sobre Glosa-e. Con `cleanUrls`,
    `/tesis.html` ya lleva a `/tesis`; esta redirección lleva de ahí a la
    página nueva, y permanente, para que el buscador cambie la dirección que
    guarda.
    """
    import json

    datos = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))
    r = {x["source"]: x for x in datos.get("redirects", [])}.get("/tesis")
    assert r and r.get("destination") == "/sobre" and r.get("permanent") is True, (
        "/tesis ya no redirige a /sobre: quien llegue por la dirección vieja "
        "se encuentra la página de error")
    assert (RAIZ / "web" / "sobre.html").is_file()
    assert not (RAIZ / "web" / "tesis.html").exists(), (
        "ha vuelto web/tesis.html: se publicaría al lado de la redirección y "
        "habría dos páginas diciendo lo mismo con palabras distintas")


def test_el_ejemplo_de_nota_de_la_portada_sale_de_verdad_como_nota():
    """La FAQ de las gravedades explica la diferencia entre aviso y nota con un
    caso concreto: `BR-01` pide el código del pedido, Facturae no tiene ese
    elemento, y por eso sale como nota y no como aviso.

    Es un hecho del código metido en un texto, y los hechos del código se
    mueven. El día que `BR-01` pase a aviso —o deje de tener rama de nota— la
    FAQ estaría enseñando de ejemplo justo lo contrario de lo que hace el
    programa, que es el fallo que este punto de la auditoría venía a cerrar.
    """
    from validador.codigos import codigos_del_paquete

    texto = " ".join(PORTADA.read_text(encoding="utf-8").split())
    assert "<code>BR-01</code></a> pide el identificador de la especificación" in texto, (
        "la FAQ de las gravedades ya no pone BR-01 de ejemplo: o se ha "
        "reescrito con otro código —y hay que cambiarlo aquí— o este guardián "
        "se ha quedado ciego")
    suyo = {c.codigo: c for c in codigos_del_paquete()}["BR-01"]
    assert "nota" in suyo.gravedades, (
        f"la portada usa BR-01 de ejemplo de nota y sale como "
        f"{'/'.join(suyo.gravedades)}")


def test_la_portada_no_promete_la_revocacion_a_secas():
    """De las tres cosas que se miran de una firma, la revocación es la única
    que puede quedarse sin contestar: hace falta una CRL o una respuesta OCSP,
    y este validador no sale a la red a buscarlas.

    La condición estaba escrita —en una FAQ, 300 líneas más abajo— y arriba, en
    la ficha, se prometía a secas. Quien lee de arriba abajo se lleva la
    promesa y puede no llegar nunca a la letra pequeña, así que la condición
    subió. Esto vigila que no vuelva a bajar: si la ficha nombra la revocación,
    tiene que nombrar también de qué depende.
    """
    texto = " ".join(PORTADA.read_text(encoding="utf-8").split())
    celdas = re.findall(r"<dt>La firma</dt><dd>(.*?)</dd>", texto)
    assert len(celdas) == 1, (
        f"«La firma» sale {len(celdas)} veces en la ficha y tiene que salir "
        "una: si se ha reescrito, este guardián está ciego")
    dice = celdas[0]
    if "revocación" in dice:
        # Decía «si hay lista», y en la página no hay dónde ponerla: desde el
        # 05-10-2026 la condición es la que de verdad vale allí.
        assert "si trae la prueba" in dice, (
            f"la ficha promete «{dice}» sin decir de qué depende la "
            "revocación. No siempre se puede comprobar: hace falta una CRL o "
            "una respuesta OCSP dentro de la factura, y de aquí no se sale a "
            "buscarlas.")


def test_el_testigo_cuenta_lo_que_ha_ido_por_la_red():
    """El testigo de la portada dice cuánto se ha pedido, y tiene que ser
    cuánto ha **viajado**.

    Apuntaba `encodedBodySize`, que es lo que ocupa el cuerpo del fichero
    venga de donde venga, y lo pintaba como si fuera red. Medido el 22-09-2026
    en una segunda visita: 21 de 23 ficheros no pasaron por la red y el
    testigo seguía diciendo 17,7 MB. `transferSize` vale cero cuando algo sale
    de la caché, que es justo la diferencia que hay que enseñar.
    """
    portada = PORTADA.read_text(encoding="utf-8")
    assert "cable: entrada.transferSize" in portada, (
        "el testigo ya no apunta `transferSize`: sin él no puede distinguir "
        "lo que ha viajado de lo que salió de la caché")
    assert "tamano(porLaRed)" in portada, (
        "la cifra que enseña el testigo ya no se calcula de lo que viajó")


def test_el_catalogo_no_se_puede_publicar_vacio():
    """La plantilla tiene que llevar la marca donde se pega el catálogo.

    Si desaparece, montar el sitio no falla: publica una página de consulta con
    cero códigos y un título que dice que están todos.
    """
    from validador import pagina_incidencias

    plantilla = RAIZ / "web" / pagina_incidencias.NOMBRE
    assert plantilla.is_file(), "no está la plantilla del catálogo"
    assert pagina_incidencias.HUECO in plantilla.read_text(encoding="utf-8"), (
        f"«{plantilla.name}» ya no lleva {pagina_incidencias.HUECO}")


# --- El menú -----------------------------------------------------------------
# Todas las páginas llevan el mismo menú copiado, porque no hay plantilla que
# lo monte: se sirven tal cual están en `web/`, y en desarrollo se abren desde
# el repositorio sin construir nada. Copiado no es problema; copiado y
# **divergiendo**, sí: se toca una página, se olvida otra, y el sitio empieza a
# decir que tiene cosas distintas según por dónde se entre. Nadie ve el fallo,
# porque cada página por separado está bien.
#
# Se comprueba letra por letra a propósito. «Que estén los mismos enlaces» deja
# pasar un texto cambiado en una sola, que es justo la forma en que esto se
# rompe de verdad.
PAGINAS = ("index.html", "banco.html", "legal.html", "incidencias.html",
           "sobre.html", "bitacora.html", "novedades.html", "404.html")
PRINCIPIO, FIN = "<!-- MENU", "<!-- FIN MENU -->"


def _menu_de(pagina: Path) -> str:
    texto = pagina.read_text(encoding="utf-8")
    assert PRINCIPIO in texto and FIN in texto, (
        f"«{pagina.name}» se ha quedado sin el menú: entre {PRINCIPIO}… y "
        f"{FIN} es donde va, y ahí no hay nada.")
    return texto[texto.index(PRINCIPIO):texto.index(FIN) + len(FIN)]


def test_el_menu_es_el_mismo_en_todas_las_paginas():
    menus = {p: _menu_de(RAIZ / "web" / p) for p in PAGINAS}
    referencia = menus["index.html"]
    distintas = [p for p, m in menus.items() if m != referencia]
    assert not distintas, (
        "el menú de la portada y el de "
        + ", ".join(f"«{p}»" for p in distintas)
        + " ya no son el mismo. Se copia entero, no se retoca en una sola: "
        "quien entre por esa página verá un sitio distinto del que ve quien "
        "entre por otra.")


# Lo mismo que el menú, con una función: `escapar()` está copiada en la portada
# y en el banco, y las dos pegan su resultado dentro del HTML del informe.
_CON_ESCAPAR = ("index.html", "banco.html")


def _escapar_de(pagina: str) -> str:
    """La declaración entera. Se corta en el `;` **de final de línea**: los
    otros están dentro de las entidades, `&amp;` el primero."""
    texto = (RAIZ / "web" / pagina).read_text(encoding="utf-8")
    trozo = texto[texto.index("const escapar ="):]
    return trozo[:trozo.index(";" + chr(10)) + 1]


def test_escapar_escapa_las_cinco():
    """Punto 39 de la auditoría: escapaba tres y se usa dentro de un atributo.

    En la portada el resultado se pega en `class='glosa " + escapar(...) + "'`,
    y ahí una comilla cierra el atributo: lo que venga detrás se lee como
    marcado. Hoy por ahí solo pasan «error», «aviso» y «nota», así que no tiene
    impacto; el día que pase otra cosa, el fallo sería de esta línea y no de
    quien la escribió.
    """
    for pagina in _CON_ESCAPAR:
        trozo = _escapar_de(pagina)
        for que, como in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"),
                          ('"', "&quot;"), ("'", "&#39;")):
            assert como in trozo, (
                f"«{pagina}» no escapa {que!r}, y eso acaba dentro de un "
                "atributo del informe")


def test_escapar_es_la_misma_en_las_dos_paginas():
    """Dos copias de una función se separan solas, igual que dos menús."""
    primera, segunda = (_escapar_de(p) for p in _CON_ESCAPAR)
    assert primera == segunda, (
        "la `escapar()` de la portada y la del banco ya no son la misma: una "
        "de las dos escapa menos, y el informe que pinte saldrá distinto")


def test_el_menu_no_apunta_a_paginas_que_no_existen():
    """Un menú con un enlace roto es peor que uno corto: manda a un 404."""
    import re

    for bloque in (_menu_de(RAIZ / "web" / "index.html"),
                   _pie_de(RAIZ / "web" / "index.html")):
        for destino in re.findall(r'href="\./([^"#]+)"', bloque):
            assert (RAIZ / "web" / destino).is_file(), (
                f"el menú o el pie llevan a «{destino}» y ese fichero no está "
                "en web/")


# El pie y la barra deben ofrecer los mismos destinos en todas las páginas.
PIE_PRINCIPIO, PIE_FIN = "<!-- PIE", "<!-- FIN PIE -->"


def _pie_de(pagina: Path) -> str:
    texto = pagina.read_text(encoding="utf-8")
    assert PIE_PRINCIPIO in texto and PIE_FIN in texto, (
        f"«{pagina.name}» se ha quedado sin el pie común: entre "
        f"{PIE_PRINCIPIO}… y {PIE_FIN} es donde va, y ahí no hay nada.")
    return texto[texto.index(PIE_PRINCIPIO):texto.index(PIE_FIN) + len(PIE_FIN)]


def test_el_pie_es_el_mismo_en_todas_las_paginas():
    pies = {p: _pie_de(RAIZ / "web" / p) for p in PAGINAS}
    distintas = [p for p, m in pies.items() if m != pies["index.html"]]
    assert not distintas, (
        "el pie de la portada y el de "
        + ", ".join(f"«{p}»" for p in distintas)
        + " ya no son el mismo. Se copia entero, no se retoca en una sola.")


def test_el_pie_lleva_todo_lo_que_lleva_la_barra():
    """Lo que la barra enseña tiene que estar también abajo."""
    menu = _menu_de(RAIZ / "web" / "index.html")
    pie = _pie_de(RAIZ / "web" / "index.html")
    barra = menu[menu.index('<nav class="principal"'):]
    barra = barra[:barra.index("</nav>")]
    for destino in re.findall(r'href="(\./[^"]*)"', barra):
        assert f'href="{destino}"' in pie, (
            f"la barra lleva a «{destino}» y el pie no: quien baja al final "
            "de la página no lo encuentra")


def test_los_cuatro_grupos_de_la_barra_reproducen_el_pie():
    """En escritorio y en móvil se utiliza un único árbol de destinos."""
    pagina = RAIZ / "web" / "index.html"
    barra, pie = _menu_de(pagina), _pie_de(pagina)
    assert barra.count('<nav class="principal"') == 1
    assert 'aria-controls="navegacion"' in barra and 'id="navegacion"' in barra
    grupos = re.findall(r'<summary>([^<]+)</summary>(.*?)</details>', barra, re.S)
    columnas = re.findall(r'<div><b>([^<]+)</b>(.*?)</div>', pie, re.S)
    orden = ["Herramientas", "Proyecto", "Recursos", "Contacto"]
    assert [g for g, _ in grupos] == [g for g, _ in columnas] == orden
    for (_, lista), (_, columna) in zip(grupos[:-1], columnas[:-1]):
        destinos = re.findall(r'href="([^"]+)"', lista)
        assert destinos and destinos == re.findall(r'href="([^"]+)"', columna)
    correo, x, linkedin, boletin = re.findall(r'href="([^"]+)"', grupos[-1][1])
    assert re.findall(r'href="([^"]+)"', columnas[-1][1]) == [correo]
    cierre = pie.split('<div class="cierre-pie">', 1)[1]
    assert '<p class="firma-pie">' in cierre
    assert re.findall(r'href="([^"]+)"', cierre) == [x, linkedin, REPOSITORIO]
    assert boletin not in pie


REPOSITORIO = "https://github.com/greedwhale/glosa-e"


def test_la_columna_de_lectura_se_centra_sin_estrechar_el_mapa():
    hoja = (RAIZ / "web" / "glosa.css").read_text(encoding="utf-8")
    selectores = (
        "body.vista-legal main :is(.portada, section, article)",
        "body.vista-sobre main article > :not(.mapa)",
        "body.vista-sobre main .agenda-es :is(.corte, article)",
        "body.vista-404 main :is(.portada, .donde, #rescate)",
        "body.vista-novedades main :is(.portada, .partida, .novedades, .novedad, .canal-atom)",
    )
    for selector in selectores:
        regla = re.search(re.escape(selector) + r"[^{}]*\{([^{}]*)\}", hoja)
        assert regla and "max-width: 50rem" in regla[1], selector
        assert "margin-inline: auto" in regla[1], selector


def test_github_en_el_pie_y_en_las_dos_guias_sin_javascript():
    from lxml import html
    from validador import paquete

    web = RAIZ / "web"
    guias = {"desarrolladores.html", "en/developers.html"}
    revisadas = set()
    iconos = set()
    for ruta in [*web.glob("*.html"), *(web / "en").rglob("*.html")]:
        nombre = ruta.relative_to(web).as_posix()
        texto = ruta.read_text(encoding="utf-8")
        if "<footer>" not in texto:
            continue
        revisadas.add(nombre)
        # La 404 queda fuera del índice y no pasa por _hacia_fuera.
        if nombre != "404.html":
            texto, _ = paquete._hacia_fuera(texto)
        pagina = html.fromstring(texto)
        enlaces = pagina.xpath('//a[@href=$url]', url=REPOSITORIO)
        assert len(enlaces) == (2 if nombre in guias else 1), nombre
        for enlace in enlaces:
            assert enlace.get("target") == "_blank", nombre
            assert set(enlace.get("rel", "").split()) == {"noopener", "noreferrer"}, nombre
        pie, = pagina.xpath('//footer//span[@class="redes"]/a[@href=$url]', url=REPOSITORIO)
        etiqueta = ("Glosa-e source code on GitHub" if pagina.get("lang") == "en"
                    else "Código fuente de Glosa-e en GitHub")
        assert pie.get("aria-label") == pie.get("title") == etiqueta, nombre
        svg, = pie.xpath('./svg[@aria-hidden="true" and @focusable="false"]')
        assert not pie.xpath('.//img|.//use|.//image|.//*[@src or @href]'), nombre
        trazo, = svg.xpath("./path/@d")
        iconos.add(trazo)
        if nombre in guias:
            principal, = pagina.xpath('//main//a[@href=$url]', url=REPOSITORIO)
            assert "GitHub" in principal.text_content(), nombre
    assert guias | {"index.html", "404.html", "en.html", "en/errors/BR-CO-10.html"} <= revisadas
    assert len(iconos) == 1
    aviso = (web / "legal.html").read_text(encoding="utf-8")
    assert "Octicons" in aviso and "Copyright (c) 2026 GitHub Inc." in aviso
    assert "Permission is hereby granted" in aviso and "this permission notice" in aviso


# --- La ficha de quien esta detras -------------------------------------------
# La ficha del aviso identifica a la persona responsable del tratamiento.
GLOSA_JS = RAIZ / "web" / "glosa.js"
PORTADA = RAIZ / "web" / "index.html"
LEGAL = RAIZ / "web" / "legal.html"


def _ficha() -> dict:
    """Lo que dice el literal TITULAR de `glosa.js`, campo a campo."""
    codigo = GLOSA_JS.read_text(encoding="utf-8")
    dentro = codigo[codigo.index("const TITULAR = {"):]
    dentro = dentro[:dentro.index("};")]
    return dict(re.findall(r'(\w+):\s*"([^"]*)"', dentro))


def test_la_ficha_solo_contiene_datos_publicos_de_contacto():
    assert set(_ficha()) == {"nombre", "marca", "correo"}
    legal = LEGAL.read_text(encoding="utf-8")
    assert "Glosa.hayIdentificacion()" in legal
    assert set(re.findall(r'<dd id="t-([^"]+)"', legal)) == {"nombre", "marca", "correo"}


def test_la_comunidad_encuentra_el_contacto_publico_sin_abrir_una_incidencia():
    for portada in (README, README_EN):
        texto = portada.read_text(encoding="utf-8")
        for guia in GUIAS:
            assert f"]({guia.name})" in texto
    correo = _ficha()["correo"]
    for nombre in ("SECURITY.md", "CODE_OF_CONDUCT.md"):
        assert f"(mailto:{correo})" in (RAIZ / nombre).read_text(encoding="utf-8")
    pr = (RAIZ / ".github/pull_request_template.md").read_text(encoding="utf-8")
    assert correo in pr and "facturas reales" in pr


def test_los_formularios_advierten_antes_de_pedir_datos():
    # Controles de la convención local. GitHub presenta los formularios
    # y la casilla no puede detectar datos sensibles pegados como texto.
    directorio = RAIZ / ".github/ISSUE_TEMPLATE"
    config = (directorio / "config.yml").read_text(encoding="utf-8")
    assert "blank_issues_enabled: false" in config.splitlines()
    for nombre in ("SECURITY.md", "CODE_OF_CONDUCT.md"):
        assert f"url: https://github.com/greedwhale/glosa-e/blob/main/{nombre}" in config
    formularios = {p.stem: p for p in directorio.glob("*.yml") if p.stem != "config"}
    assert {"01-funcionamiento", "02-falso-positivo", "03-falso-negativo",
            "04-normativa", "05-documentacion"} <= formularios.keys()
    for ruta in formularios.values():
        bloques = re.split(r"^  - type: ", ruta.read_text(encoding="utf-8"), flags=re.M)[1:]
        assert bloques[0].startswith("markdown\n"), ruta
        assert "facturas reales" in bloques[0] and _ficha()["correo"] in bloques[0], ruta
        assert bloques[-1].startswith("checkboxes\n    id: privacidad\n"), ruta
        assert "required: true" in bloques[-1], ruta
        assert len(bloques) > 2, ruta
        for bloque in bloques[1:-1]:
            assert bloque.startswith(("input\n", "textarea\n")), ruta
            if bloque.startswith("textarea\n"):
                assert "      render: text" in bloque.splitlines(), ruta


def test_la_portada_solo_incluye_las_secciones_publicas():
    # Revisar también el marcado oculto, aunque JavaScript no llegue a mostrarlo.
    portada = PORTADA.read_text(encoding="utf-8")
    html_estatico = re.sub(r"<script\b[^>]*>.*?</script>", "", portada, flags=re.S | re.I)
    secciones = re.findall(r"<section\b[^>]*>", html_estatico, flags=re.I)
    assert len(secciones) == 3
    for etiqueta, nombre in zip(secciones, ("herramienta", "que-hace", "preguntas")):
        assert f'id="{nombre}"' in etiqueta


def test_los_recursos_publicos_no_incluyen_notas_internas():
    # El README viaja en los metadatos de la rueda.
    fuentes = [*DOCUMENTACION, *(RAIZ / "validador").glob("*.py")]
    fuentes.extend(p for p in (RAIZ / "web").rglob("*")
                   if p.suffix in {".html", ".js", ".md", ".py", ".txt", ".css"})
    for ruta in fuentes:
        texto = " ".join(ruta.read_text(encoding="utf-8").casefold().split())
        assert "nota interna," not in texto, ruta.relative_to(RAIZ)


def test_la_identificacion_solo_depende_del_nombre_y_el_correo():
    node = shutil.which("node")
    if not node:
        pytest.skip("Hace falta Node.js para probar la identificación del titular")
    codigo = GLOSA_JS.read_text(encoding="utf-8")
    programa = """
    const assert = require("node:assert/strict");
    const window = {};
    """ + codigo + """
    const g = window.Glosa;
    assert.deepEqual(Object.keys(g.titular).sort(), ["correo", "marca", "nombre"]);
    assert.deepEqual(Object.keys(g).sort(), [
      "arrancar", "correrBanco", "fecha", "hayIdentificacion",
      "paquete", "titular", "validar", "validarEjemplo"
    ]);
    for (let mascara = 0; mascara < 8; mascara++) {
      for (const [pos, campo] of ["nombre","correo","marca"].entries()) {
        g.titular[campo] = mascara & (1 << pos) ? "ejemplo" : "";
      }
      assert.equal(g.hayIdentificacion(), (mascara & 3) === 3);
    }
    """
    subprocess.run([node, "-"], input=programa, encoding="utf-8", check=True, timeout=15)


def test_si_la_pagina_se_identifica_la_privacidad_dice_quien_responde():
    """Publicar un correo de contacto y no decir quien trata los datos, no.

    El RGPD pide identificar al responsable del tratamiento. Mientras la ficha
    estuvo vacia no habia nada que decir; desde que hay nombre y correo, la
    politica tiene que llevarlos, y los lleva de la misma fuente que el aviso
    legal para que no puedan decir cosas distintas.
    """
    ficha = _ficha()
    if not (ficha.get("nombre") and ficha.get("correo")):
        pytest.skip("la ficha esta vacia: no hay nada que publicar todavia")

    legal = LEGAL.read_text(encoding="utf-8")
    for hueco in ('id="p-responsable"', 'id="p-correo"'):
        assert hueco in legal, (
            f"la politica de privacidad ya no tiene {hueco}, asi que no dice "
            "quien responde del tratamiento")
    assert '$("p-responsable").textContent = t.nombre;' in legal, (
        "el responsable ya no se rellena desde la ficha de glosa.js, y dos "
        "sitios que dicen quien esta detras acaban diciendo cosas distintas")


def test_el_responsable_del_tratamiento_es_alguien_y_no_la_marca():
    """Hasta el 15-09-2026 la política decía «Responsable del tratamiento:
    Glosa-e». Es un nombre comercial: el RGPD pide la identidad de quien
    responde, y ante una marca no se ejerce ningún derecho. La marca va en su
    propio campo, y el nombre no puede volver a ser ella."""
    ficha = _ficha()
    if not (ficha.get("nombre") and ficha.get("correo")):
        pytest.skip("la ficha esta vacia: no hay responsable que publicar")
    assert ficha.get("marca"), "la ficha ha perdido el campo de la marca"
    assert ficha["nombre"].strip().lower() != ficha["marca"].strip().lower(), (
        "el titular y responsable del tratamiento vuelve a ser la marca "
        f"«{ficha['marca']}», que no identifica a nadie")
    legal = LEGAL.read_text(encoding="utf-8")
    assert '$("t-marca").textContent = t.marca;' in legal, (
        "el aviso legal ya no pinta la marca, y la ficha dice un nombre sin "
        "decir de qué")


def test_el_menu_escribe_a_la_direccion_de_la_ficha():
    """La única copia de la dirección que no sale de `glosa.js`.

    El menú es HTML plano en cinco páginas, y dos de ellas -el catálogo y la
    tesis- no cargan `glosa.js` a propósito: son páginas de consulta y no
    arrastran el validador para pintar una tabla. Asi que el correo del menú va
    escrito, no inyectado, y esa es la única forma de que exista una segunda
    copia de la dirección.

    Una dirección en dos sitios se separa el día que se cambia una. Aquí no
    puede: si dejan de decir lo mismo, esto se queja. Y si la ficha se vacía, el
    menú no puede seguir mandando correo a nadie.
    """
    correo = _ficha().get("correo", "")
    escritos = [d for pagina in sorted((RAIZ / "web").glob("*.html"))
                for d in re.findall(r'href="mailto:([^"?]+)',
                                    pagina.read_text(encoding="utf-8"))]

    if not correo:
        assert not escritos, (
            "la ficha de `glosa.js` no tiene correo y el menú sigue llevando "
            f"{escritos}: manda a escribir a una dirección que ya no es de nadie")
        return

    assert escritos and set(escritos) == {correo}, (
        f"el menú escribe a {escritos} y la ficha de `glosa.js` dice "
        f"«{correo}». Son la misma dirección o no son nada: quien cambie una "
        "tiene que cambiar la otra.")


def test_si_hay_buzon_publicado_la_politica_dice_quien_lo_aloja():
    """Publicar una dirección es abrir un tratamiento, y hay que contarlo.

    El día que se puso el correo, el buzón se fue a Zoho y a un centro de datos
    de Estados Unidos: un encargado del tratamiento y una transferencia
    internacional que antes no existían. La política lo dice.

    Lo que esta prueba impide es lo fácil: cambiar de proveedor -o poner una
    direccion de otro dominio- y dejar la política contando el anterior. No
    puede comprobar a quién apuntan los MX, que eso es la red y aquí no se sale;
    comprueba lo que sí puede, que es que el apartado exista mientras haya
    buzón que explicar.
    """
    if not _ficha().get("correo"):
        pytest.skip("no hay correo publicado: no hay buzón que explicar")

    legal = LEGAL.read_text(encoding="utf-8")
    assert "<h3>Correo de contacto</h3>" in legal, (
        "hay un correo publicado y la política de privacidad no tiene el "
        "apartado que explica qué pasa con lo que se manda ahí")
    assert "<b>Zoho</b>" in legal and "encargado" in legal, (
        "la política no dice que el buzón lo lleva un encargado del "
        "tratamiento, que es lo que es en cuanto el correo no lo alojas tú")


# Qué texto tiene que haber al lado de cada etiqueta SPDX. La tabla es corta a
# propósito y **rechaza lo que no conoce**: cambiar `license` a algo que no
# esté aquí no puede salir en verde por no saber contra qué comparar, que es
# como se cuela una licencia sin texto.
TEXTO_DE_CADA_LICENCIA = {
    "AGPL-3.0-only": ("GNU AFFERO GENERAL PUBLIC LICENSE", "Version 3",
                      "13. Remote Network Interaction"),
    "MIT": ("MIT License",),
}


def test_la_licencia_declarada_trae_su_texto_al_lado():
    """Una etiqueta SPDX sin el texto es una licencia que no se ha puesto.

    El 01-09-2026 esto pasó de MIT a AGPL-3.0-only, y hasta ese día el
    repositorio no tenía `LICENSE` **ninguno**: la licencia vivía en una línea
    de `pyproject.toml`, la rueda anunciaba «MIT» y no adjuntaba condiciones, y
    todo el mundo se la bajaba así. Con una copyleft eso ya no es un descuido
    de forma: las condiciones son el producto de la licencia.

    Se comprueban las dos direcciones. Que hay texto, y que el texto es el de
    la etiqueta —no vale dejar el de antes—.
    """
    from validador.paquete import licencia_declarada

    declarada = licencia_declarada(RAIZ)
    assert declarada, "`pyproject.toml` no declara ninguna licencia"
    assert declarada in TEXTO_DE_CADA_LICENCIA, (
        f"«{declarada}» no está en la tabla de esta prueba, así que nadie ha "
        "mirado qué texto le corresponde. Añádela con sus señas antes de "
        "declararla")

    licencia = RAIZ / "LICENSE"
    assert licencia.is_file(), (
        f"el proyecto se publica como «{declarada}» y no hay fichero LICENSE: "
        "la rueda anunciaría unas condiciones que no entrega")

    texto = licencia.read_text(encoding="utf-8")
    for senal in TEXTO_DE_CADA_LICENCIA[declarada]:
        assert senal in texto, (
            f"LICENSE no parece el texto de «{declarada}»: le falta "
            f"«{senal}». ¿Se cambió la etiqueta y se dejó el texto anterior?")


def test_el_readme_dice_bajo_que_licencia_se_publica():
    """Quien se baja la rueda se lleva la licencia dentro; quien lee el
    repositorio, no. La primera pantalla de un proyecto copyleft tiene que
    decir cuál es, y con la etiqueta exacta —«AGPL» a secas no distingue
    `only` de `or-later`, que es justo lo que aquí se decidió a mano."""
    from validador.paquete import licencia_declarada

    declarada = licencia_declarada(RAIZ)
    assert declarada in README.read_text(encoding="utf-8"), (
        f"el proyecto se publica como «{declarada}» y el README no lo dice")

def test_el_aviso_legal_dice_bajo_que_licencia_se_publica():
    """El código viaja entero al navegador; el aviso legal dice con qué
    condiciones.

    Hasta el 15-09-2026 decía «el código del validador y los textos de esta
    página son de su autor», mientras `security.txt` decía AGPL-3.0-only y el
    README contaba que el sitio publicaba la licencia. No la publicaba.
    """
    from validador.paquete import licencia_declarada

    declarada = licencia_declarada(RAIZ)
    legal = LEGAL.read_text(encoding="utf-8")
    titulo = "<h3>De quién es cada cosa</h3>"
    assert titulo in legal, (
        "el aviso legal ya no tiene la sección «De quién es cada cosa» con esa "
        "forma, y este guardián se ha quedado ciego")
    seccion = legal[legal.index(titulo) + len(titulo):]
    seccion = seccion[:seccion.index("<h3>")]
    assert declarada in seccion, (
        f"el proyecto se publica como «{declarada}» y el aviso legal no lo "
        "dice donde dice de quién es cada cosa")


# --- La fecha de la política -------------------------------------------------
#
# «Última actualización: 30 de agosto de 2026» siguió ahí después de que el 31
# se añadieran a la política el buzón en Estados Unidos y la ficha del titular.
# En una política de privacidad la fecha es parte de lo que se promete: dice
# desde cuándo vale lo que pone. No se puede deducir de nada, así que se ata al
# texto. Cambiar una palabra de la página, o de la ficha que la página pinta,
# sin cambiar esto deja la suite en rojo.

FECHA_DE_LA_POLITICA = "1 de enero de 2027"
HUELLA_DE_LA_POLITICA = "31e290bed92fec516774c80bcd5be1227b5efab1b216b8e6ccef50be3a95b9c2"


def _texto_de_la_politica() -> str:
    """Lo que dice la página, sin marcado, sin comentarios y sin la fecha.

    Los comentarios fuera: no son lo que se promete. La ficha de `glosa.js`
    dentro: el responsable del tratamiento y el correo salen de ahí.
    """
    pagina = LEGAL.read_text(encoding="utf-8")
    cuerpo = pagina[pagina.index("<main>"):pagina.index("</main>")]
    cuerpo = re.sub(r"<!--.*?-->", " ", cuerpo, flags=re.S)
    cuerpo = re.sub(r'<p class="fecha">.*?</p>', " ", cuerpo, flags=re.S)
    cuerpo = html.unescape(re.sub(r"<[^>]+>", " ", cuerpo))
    ficha = " ".join(f"{campo}={valor}" for campo, valor in sorted(_ficha().items()))
    return " ".join(f"{cuerpo} {ficha}".split())


def test_la_fecha_de_la_politica_es_la_de_su_ultimo_cambio():
    fechas = re.findall(r'<p class="fecha">Última actualización: (.*?)\.</p>',
                        LEGAL.read_text(encoding="utf-8"))
    assert fechas == [FECHA_DE_LA_POLITICA], (
        f"legal.html dice {fechas} y aquí consta «{FECHA_DE_LA_POLITICA}»")
    hay = hashlib.sha256(_texto_de_la_politica().encode("utf-8")).hexdigest()
    assert hay == HUELLA_DE_LA_POLITICA, (
        "La política o el aviso legal han cambiado y su fecha no. Pon la de "
        "hoy en `legal.html` y en FECHA_DE_LA_POLITICA, y "
        f'HUELLA_DE_LA_POLITICA = "{hay}".')


# --- Lo que la portada promete que se puede correr ---------------------------
# La seccion «Por qué este» no cuenta las comprobaciones: las corre, delante de
# quien mira. Eso la hace fuerte y la hace fragil por el mismo motivo — si el
# boton deja de funcionar, **no da error**: se queda apagado, o se queda
# «Corriendo…» para siempre, y la pagina que dice «compruébalo tú» es
# justamente la que ha dejado de poder comprobarse. Nadie lo ve, porque la
# pagina carga perfecta.


def _exportado_por_glosa_js() -> str:
    js = (RAIZ / "web" / "glosa.js").read_text(encoding="utf-8")
    marca = "window.Glosa = {"
    assert marca in js, "glosa.js ya no exporta window.Glosa"
    return js[js.index(marca):]


def test_lo_que_las_paginas_llaman_existe_en_glosa_js():
    """Cada `Glosa.loquesea` de una pagina, contra lo que glosa.js entrega."""
    entregado = _exportado_por_glosa_js()
    for pagina in PAGINAS:
        texto = (RAIZ / "web" / pagina).read_text(encoding="utf-8")
        for usada in sorted(set(re.findall(r"Glosa\.(\w+)", texto))):
            assert usada in entregado, (
                f"«{pagina}» llama a Glosa.{usada} y glosa.js no lo exporta. "
                "No falla nada: el boton se queda muerto y la pagina sigue "
                "diciendo que eso se puede comprobar.")


def test_la_linea_de_autoria_es_la_misma_en_todas_las_paginas():
    """Copiada en siete sitios, y por lo mismo que el menú: sin plantilla.

    Una línea de autoría que dice una cosa en la portada y otra en el aviso
    legal es peor que no tenerla — dice que nadie mira. Se compara letra por
    letra, que es como se rompen estas cosas.
    """
    RE_FIRMA = re.compile(r'<p class="firma-pie">(.*?)</p>', re.S)
    dicen = {}
    for pagina in PAGINAS:
        texto = (RAIZ / "web" / pagina).read_text(encoding="utf-8")
        encaje = RE_FIRMA.search(texto)
        assert encaje, f"«{pagina}» se ha quedado sin la línea de autoría"
        dicen[pagina] = encaje.group(1)

    distintas = {p: d for p, d in dicen.items() if d != dicen["index.html"]}
    assert not distintas, (
        "la línea de autoría de la portada y la de "
        + ", ".join(f"«{p}»" for p in distintas)
        + " ya no dicen lo mismo")

    # «Todos los derechos reservados» sería falso aquí: el validador se publica
    # bajo AGPL y cualquiera puede usarlo y modificarlo. Desde el 24-09-2026 la
    # línea es «© año Glosa-e» a secas; de quién es cada cosa lo dice el aviso
    # legal.
    assert "derechos reservados" not in dicen["index.html"].lower(), (
        "el código es AGPL-3.0-only: decir que todos los derechos están "
        "reservados contradice la licencia que el propio sitio publica")
    assert dicen["index.html"] == "© 2027 Glosa-e", (
        f"la línea de autoría dice «{dicen['index.html']}», y desde el "
        "24-09-2026 es «© año Glosa-e» y nada más: lo decidió el titular")


def test_donde_la_portada_nombra_el_anexo_dice_que_es_parte_de_el():
    """Ni «comprueba el anexo I de su orden» a secas.

    El revisor de promesas, el 07-10-2026: el pie decía «Comprueba lo que
    dicen EN 16931, el RD 238/2026 y el anexo I de su orden», y la pregunta
    frecuente lo mismo entre paréntesis, cuando de la orden solo se había
    recogido lo que dejaba de condenar a una factura bien hecha. Hasta el
    11-10-2026 los tres párrafos decían además que se medía «en buena parte»
    con el borrador de abril; desde ese día las reglas miden la orden, pero no
    todo lo que pide (`solucion_publica.LO_QUE_TODAVIA_NO_SE_MIDE`), y dicen
    «parte». Si sale un cuarto párrafo, que lo diga también o que esta prueba
    cambie a la vista.
    """
    portada = (RAIZ / "web" / "index.html").read_text(encoding="utf-8")
    parrafos = [" ".join(p.split()) for p in re.findall(r"<p\b.*?</p>", portada, re.S)]
    con_el_anexo = [p for p in parrafos if re.search(r"\banexo I\b", p)]
    assert len(con_el_anexo) == 3, con_el_anexo
    for parrafo in con_el_anexo:
        assert "parte del anexo I" in parrafo, parrafo
        assert "borrador de abril" not in parrafo, parrafo


# --- Lo que el validador dice de la orden -------------------------------------
#
# La Orden HAC/1028/2026 salió en el BOE el 05-10-2026. El 07-10-2026 la nota
# `SPFE-BORRADOR` dejó de decir que no estaba publicada, y el 11-10-2026 se vio
# que lo seguían diciendo la cabecera de `codigo_unico.py` y la ficha de
# `CU-03`, que se publica en la página. Era la misma frase escrita en más sitios
# de los que se cambiaron: buscarla a mano ya falló una vez.

_POR_PUBLICAR = re.compile(
    r"no se ha publicado|no está publicad[ao]|(?:aún|todavía) sin publicar", re.I)


def _frases_de(modulo: Path) -> list[str]:
    """Lo que dice un módulo, sus cadenas y sus comentarios, partido en frases.

    Se lee con `tokenize` y no con una expresión sobre el fichero porque las
    frases largas van partidas en cadenas seguidas o en varias líneas de
    comentario, y la de `CU-03` lo estaba justo por la mitad: «todavía» al final
    de una cadena y «no se ha publicado» en la siguiente.
    """
    trozos = []
    with modulo.open("rb") as f:
        for ficha in tokenize.tokenize(f.readline):
            if ficha.type == tokenize.COMMENT:
                trozos.append(ficha.string.lstrip("#"))
            elif ficha.type == tokenize.FSTRING_MIDDLE:
                trozos.append(ficha.string)
            elif ficha.type == tokenize.STRING:
                valor = ast.literal_eval(ficha.string)
                if isinstance(valor, str):
                    trozos.append(valor)
    texto = " ".join(" ".join(trozos).split())
    return re.split(r"(?<=[.!?»])\s+", texto)


def test_el_validador_no_dice_que_la_orden_este_por_publicar():
    """Ni en una ficha, ni en un mensaje, ni en un comentario.

    Una frase que diga a la vez que algo no se ha publicado y que nombre la
    orden. Lo histórico se escribe en pasado —«no estaba publicada»— y no
    salta; si un día hace falta decir en presente que otra cosa de la orden
    sigue sin publicarse, que se diga sin esas palabras o que esta prueba
    cambie a la vista.
    """
    encontradas = [
        f"{modulo.relative_to(RAIZ)}: «{frase[:160]}»"
        for modulo in sorted((RAIZ / "validador").glob("*.py"))
        for frase in _frases_de(modulo)
        if _POR_PUBLICAR.search(frase) and re.search(r"\borden\b", frase, re.I)]
    assert not encontradas, (
        "La Orden HAC/1028/2026 está publicada desde el 05-10-2026 y esto "
        "sigue diciendo que no:\n" + "\n".join(encontradas))


def test_el_validador_no_dice_que_la_lista_de_la_aeat_este_por_publicar():
    """La lista de errores de la solución pública salió el 23-11-2026.

    Hasta ese día, «la lista de códigos de la solución pública no está
    publicada» estaba en los avisos de los acuses, en su ficha, en la cabecera
    de `acuses.py` y en el README. Es la misma frase en varios sitios que
    llevó a la prueba de arriba; aquí, la que nombra una lista de códigos o de
    mensajes de error.
    """
    encontradas = [
        f"{modulo.relative_to(RAIZ)}: «{frase[:160]}»"
        for modulo in sorted((RAIZ / "validador").glob("*.py"))
        for frase in _frases_de(modulo)
        if _POR_PUBLICAR.search(frase)
        and re.search(r"lista de (?:sus )?(?:códigos|mensajes) de (?:error|rechazo)|"
                      r"lista de códigos de la solución pública", frase, re.I)]
    assert not encontradas, (
        "La AEAT publicó su lista de mensajes de error el 23-11-2026 y esto "
        "sigue diciendo que no:\n" + "\n".join(encontradas))


# --- Lo que se dice de BR-IG y BR-IP ------------------------------------------
#
# El 26-08-2026 las reglas del IGIC y del IPSI pasaron aquí de BR-IG y BR-IP a
# BR-AF y BR-AG, al comprobarlas contra el esquematrón oficial, y se contó
# diciendo que BR-IG y BR-IP eran un invento de este proyecto que no existía en
# ninguna norma. Era falso: el esquematrón del CEN los usó en UBL en todas sus
# versiones publicadas, de la 1.0.0 (2018) a la 1.3.13, y la 1.3.17 vuelve a
# ellos. La frase acabó en cinco sitios del validador y del README, uno de
# ellos la ficha de `BR-AG-01` (hoy `BR-IP-01`), que sale en la página. Lo
# destapó la auditoría de la 1.3.17, el 12-10-2026.

_LOS_NOMBRES = re.compile(r"\bBR-I[GP]\b|«I[GP]»|\bIG(?: e | y |/)IP\b")
# Lo de «en España» va fuera desde el 24-10-2026: con las fichas llamándose
# otra vez BR-IG-*, la de BR-IG-08 nombra la familia en su primera frase y en
# la siguiente habla de «un tipo que no existe en España», que es del IGIC y
# no de su nombre.
_SIN_NORMA = re.compile(
    r"no exist\w*\b(?! en España)|nunca exist\w*|inexistent\w*|invent\w*|"
    r"no aparec\w* en ningun\w*|por analog\w*", re.I)
_LO_DICE_FALSO = re.compile(r"\bfals[oa]s?\b", re.I)


def _en_frases(texto: str) -> list[str]:
    """Partido en frases, pero no detrás de cualquier «»».

    `_frases_de` corta también detrás de una comilla de cierre, y con eso «una
    regla «BR-IG-5» que no existe» quedaba en dos frases y no se veía.
    """
    return re.split(r"(?<=[.!?])\s+|(?<=[.!?][»)])\s+", " ".join(texto.split()))


def test_nadie_dice_que_br_ig_y_br_ip_sean_un_invento_de_aqui():
    """Ni el validador, que escribe las fichas y viaja en la rueda, ni el README.

    Una frase que nombre BR-IG o BR-IP y en la que, o en la de al lado, se diga
    que no existen, que se inventaron o que salieron por analogía. La de al
    lado cuenta porque la ficha de `BR-AG-01` lo decía así: el nombre en una
    frase y «no existe en ninguna norma» en la siguiente. Contarlo como
    historia vale si se dice ahí mismo que era falso. Qué nombre les ha dado
    el CEN en cada versión y en cada sintaxis está en `iva.REGLAS`.
    """
    fuentes = [(modulo.relative_to(RAIZ), _en_frases(" ".join(_frases_de(modulo))))
               for modulo in sorted((RAIZ / "validador").glob("*.py"))]
    for documento in DOCUMENTACION:
        fuentes.append((documento.relative_to(RAIZ), _en_frases(documento.read_text(encoding="utf-8"))))
    encontradas = []
    for donde, frases in fuentes:
        for i, frase in enumerate(frases):
            alrededor = " ".join(frases[max(0, i - 1):i + 2])
            if (_LOS_NOMBRES.search(frase) and _SIN_NORMA.search(alrededor)
                    and not _LO_DICE_FALSO.search(alrededor)):
                encontradas.append(f"{donde}: «{alrededor[:200]}»")
    assert not encontradas, (
        "BR-IG y BR-IP son los nombres que el CEN dio en UBL al IGIC y al IPSI "
        "hasta la 1.3.13, y otra vez en la 1.3.17, y esto dice que no existen:\n"
        + "\n".join(encontradas))


# Lo que las fichas del IGIC y del IPSI cuentan de la copia con la que se
# comparan. Las dos nombran la versión fijada, y la de `BR-IG-01` cuenta las
# reglas de la familia (contaba seis cuando la copia traía diez): las dos cosas
# quedan viejas en silencio el día que se trae otra copia. Con la 1.3.16, la
# ficha que nombraba la versión era la de `BR-AG-01`, y al traer la 1.3.17
# esta prueba se puso en rojo y obligó a reescribirlas.

_HUELLA_DE_LA_1_3_17 = "1f67b2a5d86f0f161d2cfa7ed14d7479a9e0562b299495b8545157a160b97de4"


@pytest.mark.parametrize("ficha", ["BR-IG-01", "BR-IP-01"])
def test_las_fichas_del_igic_y_del_ipsi_nombran_la_copia_con_la_que_se_compara(ficha):
    """Dicen «la 1.3.17», y la huella fijada tiene que ser la de la 1.3.17."""
    from validador.glosario import CODIGOS

    fijada = re.search(r'^HUELLA = "([0-9a-f]{64})"',
                       (RAIZ / "tests" / "test_norma_oficial.py").read_text(encoding="utf-8"),
                       re.M).group(1)
    assert fijada == _HUELLA_DE_LA_1_3_17, (
        f"La copia oficial ya no es la 1.3.17, y la ficha de {ficha} cuenta los "
        "nombres que ha tenido la familia hasta ella: hay que reescribirla con la "
        "versión nueva, y esta prueba con ella.")
    assert "con la que se compara, la 1.3.17," in " ".join(CODIGOS[ficha].split())


def test_la_ficha_de_br_ig_01_cuenta_las_reglas_que_trae_la_copia():
    """«Familia entera de diez reglas», y la copia trae diez BR-IG en UBL."""
    from validador.glosario import CODIGOS

    reglas = set(re.findall(
        r'name="(BR-IG-\d+)"',
        (RAIZ / "tests" / "en16931-oficial" / "EN16931-UBL-model.sch").read_text(encoding="utf-8")))
    en_letra = {10: "diez"}
    assert len(reglas) in en_letra, (
        f"La copia oficial trae {len(reglas)} reglas BR-IG y la ficha de BR-IG-01 "
        "cuenta diez: hay que reescribirla, y esta prueba con ella.")
    assert (f"familia entera de {en_letra[len(reglas)]} reglas"
            in " ".join(CODIGOS["BR-IG-01"].split()))


def test_cada_pie_enlaza_las_dos_cuentas():
    """El pie de cada página lleva la cuenta de X y el perfil de LinkedIn.

    Los pies están escritos a mano, uno por página, y no se parecen: por eso
    se mira cada uno. Las direcciones salen de `paquete`, que es de donde sale
    también la ficha de la portada: si cambia una cuenta, cambia en un sitio y
    esta prueba avisa de los pies que se quedaron con la vieja.

    `rel="me"` dice que la cuenta es de quien firma la página. No cuesta nada
    y algunos sitios lo usan para comprobarlo en sentido contrario.

    Desde el 18-10-2026 van como iconos, sin texto: el nombre lo lleva el
    `aria-label`, y sin él un lector de pantalla diría solo "enlace". Y el
    icono va dentro de la página, nunca como imagen de la red: pedirla
    rompería el "cero dominios de terceros" de la política de privacidad.
    """
    from validador import paquete

    pies = 0
    for pagina in sorted((RAIZ / "web").glob("*.html")):
        texto = pagina.read_text(encoding="utf-8")
        if "<footer>" not in texto:
            continue
        pies += 1
        pie = texto[texto.index("<footer>"):texto.index("</footer>")]
        for cuenta in (paquete.CUENTA_DE_LA_MARCA, paquete.PERFIL_DEL_TITULAR):
            enlace = re.search(
                rf'<a href="{re.escape(cuenta)}" rel="me" aria-label="([^"]+)"[^>]*>(.*?)</a>',
                pie, re.S)
            assert enlace, (pagina.name, cuenta)
            assert enlace.group(2).startswith("<svg"), (pagina.name, cuenta)
            assert "<img" not in enlace.group(2) and "src=" not in enlace.group(2)
    assert pies >= 7, "han desaparecido pies: esta prueba ya no mira lo que creía"
