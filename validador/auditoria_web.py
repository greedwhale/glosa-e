"""Comprueba el HTML y el mapa del sitio generado antes del despliegue."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from lxml import etree, html

from validador import pagina_incidencias, rutas_idiomas
from validador.codigos import codigos_del_paquete
from validador.paquete import DOMINIO


def _url(nombre: str) -> str:
    return DOMINIO + rutas_idiomas.ruta(nombre)


def auditar(raiz: Path) -> list[str]:
    raiz = raiz.resolve()
    documentos = {
        fichero.relative_to(raiz).as_posix(): html.parse(
            str(fichero), parser=html.HTMLParser(encoding="utf-8"))
        for fichero in sorted(raiz.rglob("*.html"))
    }
    fallos = []
    visibles = {n for n in documentos if n != "404.html"}
    archivos = {f.relative_to(raiz).as_posix() for f in raiz.rglob("*") if f.is_file()}
    try:
        mapa = etree.parse(str(raiz / "sitemap.xml"))
    except (OSError, etree.XMLSyntaxError) as error:
        return [f"sitemap.xml: {error}"]
    direcciones = mapa.xpath('/*[local-name()="urlset"]/*[local-name()="url"]/*[local-name()="loc"]/text()')
    esperadas = {_url(n) for n in visibles}
    fallos.extend(f"Mapa: falta {u}" for u in sorted(esperadas - set(direcciones)))
    fallos.extend(f"Mapa: sobra {u}" for u in sorted(set(direcciones) - esperadas))
    fallos.extend(f"Mapa: se repite {u}" for u, n in Counter(direcciones).items() if n > 1)

    titulos, descripciones = {}, {}
    anclas = {}
    for nombre, doc in documentos.items():
        ids = doc.xpath("//*[@id]/@id")
        anclas[nombre] = set(ids) | set(doc.xpath("//a[@name]/@name"))
        fallos.extend(f"{nombre}: id repetido «{i}»" for i, n in Counter(ids).items() if n > 1)
        if nombre not in visibles:
            continue
        for etiqueta, encontrados, vistos in (
            ("título", doc.xpath("//head/title/text()"), titulos),
            ("descripción", doc.xpath('//head/meta[@name="description"]/@content'), descripciones),
        ):
            if len(encontrados) != 1 or not encontrados[0].strip():
                fallos.append(f"{nombre}: falta {etiqueta} o hay más de uno")
            elif encontrados[0] in vistos:
                fallos.append(f"{nombre}: {etiqueta} repetido en {vistos[encontrados[0]]}")
            else:
                vistos[encontrados[0]] = nombre
        if doc.xpath('//head/link[@rel="canonical"]/@href') != [_url(nombre)]:
            fallos.append(f"{nombre}: dirección canónica incorrecta")
        par = rutas_idiomas.alternativas(nombre)
        idiomas = doc.xpath('//head/link[@hreflang]')
        if par and rutas_idiomas.archivo(par["en"]) in visibles:
            esperados = sorted((k, DOMINIO + v) for k, v in par.items())
            if sorted((e.get("hreflang"), e.get("href", "")) for e in idiomas
                      if e.get("rel") == "alternate") != esperados or len(idiomas) != 2:
                fallos.append(f"{nombre}: alternativos de idioma incorrectos")
            idioma = "en" if par["en"] == rutas_idiomas.ruta(nombre) else "es"
            if doc.xpath("/html/@lang") != [idioma]:
                fallos.append(f"{nombre}: idioma incorrecto")
        elif idiomas:
            fallos.append(f"{nombre}: alternativo sin pareja")
        for etiqueta, esperado in (
            ("url", [_url(nombre)]),
            ("title", doc.xpath("//head/title/text()")),
            ("description", doc.xpath('//head/meta[@name="description"]/@content')),
        ):
            if doc.xpath('//head/meta[@property=$propiedad]/@content',
                         propiedad="og:" + etiqueta) != esperado:
                fallos.append(f"{nombre}: og:{etiqueta} no coincide con la página")
        if len(doc.xpath("//main//h1")) != 1:
            fallos.append(f"{nombre}: debe haber un solo h1 en el contenido")

    codigos = {c.codigo: c for c in codigos_del_paquete()}
    fichas = {pagina_incidencias.nombre_de(c) for c in codigos}
    fallos.extend(f"Catálogo: falta la ficha {n}" for n in sorted(fichas - visibles))
    fallos.extend(f"Catálogo: sobra la ficha {n}" for n in sorted(
        {n for n in visibles if n.startswith("codigo-")} - fichas))
    catalogo = documentos.get(pagina_incidencias.NOMBRE)
    if catalogo is None:
        fallos.append("Falta el catálogo de códigos")
    else:
        ids = catalogo.xpath('//article[@class="codigo-ficha"]/@id')
        if Counter(ids) != Counter(codigos.keys()):
            fallos.append("Las anclas del catálogo no coinciden con sus códigos")
    for nombre in sorted(fichas & visibles):
        codigo = nombre.removeprefix("codigo-").removesuffix(".html")
        if documentos[nombre].xpath("//main//h1/text()") != [codigo]:
            fallos.append(f"{nombre}: el h1 no coincide con el código")
        en_ficha = documentos[nombre].xpath('//p[@class="gravedades"]/span/text()')
        en_catalogo = (catalogo.xpath(
            '//article[@id=$codigo]/div[@class="margen"]/span/text()', codigo=codigo,
        ) if catalogo is not None else [])
        esperadas_gravedades = list(codigos[codigo].gravedades) or ["sin gravedad fija"]
        if en_ficha != esperadas_gravedades:
            fallos.append(f"{nombre}: gravedades distintas de las del código fuente")
        if catalogo is not None and en_catalogo != esperadas_gravedades:
            fallos.append(f"Catálogo: gravedades de {codigo} distintas de las del código fuente")

    dominio = urlsplit(DOMINIO).hostname
    for nombre, doc in documentos.items():
        for enlace in set(doc.xpath("//a/@href | //link/@href | //*[@src]/@src")):
            try:
                destino = urlsplit(urljoin(_url(nombre), enlace))
            except ValueError:
                fallos.append(f"{nombre}: dirección mal formada «{enlace}»")
                continue
            if destino.scheme not in ("http", "https") or destino.hostname != dominio:
                continue
            ruta = raiz / unquote(destino.path).strip("/")
            if not ruta.resolve().is_relative_to(raiz):
                fallos.append(f"{nombre}: «{enlace}» queda fuera del sitio")
                continue
            if ruta == raiz:
                ruta = raiz / "index.html"
            elif not ruta.is_file():
                ruta = ruta.with_name(ruta.name + ".html")
            relativa = ruta.relative_to(raiz).as_posix()
            if relativa not in archivos or (destino.path != "/" and destino.path.endswith("/")):
                fallos.append(f"{nombre}: destino ausente «{enlace}»")
                continue
            fragmento = unquote(destino.fragment)
            if fragmento and ruta.suffix == ".html" and fragmento not in anclas.get(relativa, ()):
                fallos.append(f"{nombre}: ancla ausente «{enlace}»")
    return sorted(set(fallos))


def main() -> int:
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("carpeta", type=Path)
    errores = auditar(analizador.parse_args().carpeta)
    if errores:
        print("\n".join(errores), file=sys.stderr)
        return 2
    print("Mapa, metadatos, enlaces y catálogo comprobados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
