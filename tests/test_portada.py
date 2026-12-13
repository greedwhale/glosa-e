# -*- coding: utf-8 -*-
"""Lo que la portada enseña de muestra es lo que dice el validador.

Por qué existe
--------------
La portada permite desplegar tres glosas antes de descargar el motor.
Esas tres glosas están escritas a mano en `index.html`, para poder ver un
informe sin abrir una factura. Y todo lo que se escribe a mano se desvía:
cambie un mensaje o una regla, la portada enseñaría una glosa que el
validador ya no escribe, que es exactamente prometer de más.

Así que aquí se valida cada muestra y se compara, glosa a glosa: el código,
la gravedad, la norma, el campo, lo que tiene la factura y cada frase del
mensaje, que tiene que ser frase entera del mensaje de verdad. Y lo mismo con
las cuatro facturas de muestra que se pueden abrir: que existan, que viajen
con la página y que sean del formato que dice su etiqueta.
"""
from __future__ import annotations

import datetime
import html
import re
from pathlib import Path

import pytest

from validador import factura
from validador.formato import CII, EDIFACT, FACTURAE, UBL

RAIZ = Path(__file__).resolve().parents[1]
INDEX = RAIZ / "web" / "index.html"
GLOSA_JS = RAIZ / "web" / "glosa.js"
EJEMPLOS = RAIZ / "ejemplos"
HOY = datetime.date(2026, 9, 20)


def test_las_flechas_de_preguntas_tienen_tamano_y_trazo_propios():
    """Aunque cambie el CSS del menú, el SVG de cada pregunta sigue siendo pequeño."""
    from lxml import html as pagina

    raiz = pagina.fromstring(INDEX.read_text(encoding="utf-8"))
    preguntas = raiz.xpath('//*[@id="preguntas"]//div[@class="qa"]/details')
    assert preguntas
    for pregunta in preguntas:
        flecha, = pregunta.xpath('./summary//svg[@class="galon"]')
        assert 0 < int(flecha.get("width")) <= 24
        assert 0 < int(flecha.get("height")) <= 24
        assert flecha.get("fill") == "none"
        assert flecha.get("stroke") == "currentColor"
        assert flecha.get("aria-hidden") == "true"


def _comprobar_paneles():
    """Cada tarea tiene su panel y solo Validar está activa al abrir la página."""
    from lxml import html as pagina

    raiz = pagina.fromstring(INDEX.read_text(encoding="utf-8"))
    ids = raiz.xpath("//*[@id]/@id")
    assert len(ids) == len(set(ids))
    assert len(raiz.xpath("//meta[@name='viewport']")) == 1
    assert len(raiz.xpath("//meta[@name='description']")) == 1
    botones = raiz.xpath("//*[@role='tablist']/button[@role='tab']")
    assert [b.get("id") for b in botones] == ["tab-validar", "tab-preparar", "tab-errores"]
    for i, boton in enumerate(botones):
        panel, = raiz.xpath("//*[@role='tabpanel' and @id=$id]", id=boton.get("aria-controls"))
        assert panel.get("aria-labelledby") == boton.get("id")
        assert ("hidden" in panel.attrib) == (i != 0)
        assert boton.get("aria-selected") == ("true" if i == 0 else "false")
        assert boton.get("tabindex", "0") == ("0" if i == 0 else "-1")
    assert raiz.xpath("//*[@id='zona']//button[@id='elegir-archivo' and @type='button']")
    assert not raiz.xpath("//form[@action] | //input[@id='consulta-codigo' and @name]")
    assert raiz.xpath("//*[@id='panel-errores']//a[@href='./incidencias.html']")


def _texto(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", trozo)).split())


def _glosas_del_folio() -> list[dict]:
    pagina = INDEX.read_text(encoding="utf-8")
    folio = re.search(r'<div class="muestra"[^>]*>(.*?)\n          </div>\n', pagina, re.S)
    assert folio, "index.html ya no lleva las glosas de muestra en el folio"
    glosas = []
    for clase, ejemplo, cuerpo in re.findall(
            r'<div class="glosa (\w+)" data-ejemplo="([^"]+)">(.*?)\n            </div>',
            folio[1], re.S):
        campo = lambda patron: _texto(re.search(patron, cuerpo, re.S)[1])
        glosas.append({
            "gravedad": clase, "ejemplo": ejemplo,
            "codigo": campo(r'<span class="codigo">(.*?)</span>'),
            "norma": campo(r'<span class="norma">(.*?)</span>'),
            "campo": campo(r'<p class="dato"><span>(.*?)</span>'),
            "tiene": campo(r'<p class="dato">.*?<b>(.*?)</b>'),
            "mensaje": campo(r'<p class="mensaje">(.*?)</p>'),
        })
    return glosas


def _informe(nombre: str):
    return factura.validar_archivo(str(EJEMPLOS / nombre), hoy=HOY)


def test_el_folio_lleva_un_error_un_aviso_y_una_nota():
    """El folio y sus tres gravedades se conservan en el panel de validación."""
    _comprobar_paneles()
    assert [g["gravedad"] for g in _glosas_del_folio()] == ["error", "aviso", "nota"]


@pytest.mark.parametrize("glosa", _glosas_del_folio(), ids=lambda g: g["codigo"])
def test_cada_glosa_del_folio_es_la_que_escribe_el_validador(glosa):
    informe = _informe(glosa["ejemplo"])
    suyas = [i for i in informe.incidencias if i.codigo == glosa["codigo"]]
    assert len(suyas) == 1, (
        f"{glosa['ejemplo']} ya no saca {glosa['codigo']} (o lo saca "
        f"{len(suyas)} veces), y la portada lo enseña como suyo")
    i = suyas[0]
    assert i.gravedad == glosa["gravedad"]
    assert factura.origen(i) == glosa["norma"]
    assert i.campo == glosa["campo"]
    assert i.encontrado == glosa["tiene"]
    # Resumida, pero con frases enteras del mensaje de verdad: ni una palabra
    # que el validador no diga, ni una frase cortada.
    mensaje = " ".join(i.mensaje.split())
    assert glosa["mensaje"] in mensaje, (
        f"«{glosa['mensaje']}» no está en el mensaje de {i.codigo}: {mensaje}")
    empieza = mensaje.index(glosa["mensaje"])
    assert empieza == 0 or mensaje[:empieza].endswith(". "), (
        f"la glosa de {i.codigo} empieza a mitad de una frase")
    assert glosa["mensaje"].endswith("."), (
        f"la glosa de {i.codigo} acaba a mitad de una frase")


def _muestras() -> list[tuple[str, str, str]]:
    pagina = INDEX.read_text(encoding="utf-8")
    return re.findall(
        r'<li><button type="button" data-ejemplo="([^"]+)">([^<]+)</button> '
        r'<span>([^<]+)</span></li>', pagina)


def test_son_cuatro_y_todas_viajan_con_la_pagina():
    """Solo se puede abrir lo que la página se trae: `EJEMPLOS` de glosa.js."""
    muestras = _muestras()
    assert len(muestras) == 4, f"la portada ofrece {len(muestras)} muestras y son cuatro"
    viajan = GLOSA_JS.read_text(encoding="utf-8")
    for ejemplo, texto, _ in muestras:
        assert texto == ejemplo, f"el botón de {ejemplo} dice «{texto}»"
        assert (EJEMPLOS / ejemplo).is_file(), f"{ejemplo} no está en ejemplos/"
        assert f'"{ejemplo}"' in viajan, f"{ejemplo} no está en EJEMPLOS de glosa.js"


@pytest.mark.parametrize("ejemplo,texto,etiqueta", _muestras())
def test_cada_muestra_es_del_formato_que_dice(ejemplo, texto, etiqueta):
    deteccion = _informe(ejemplo).deteccion
    nombre = {FACTURAE: "Facturae", UBL: "UBL", CII: "CII", EDIFACT: "EDIFACT"}
    esperada = nombre[deteccion.familia] + (" firmada" if deteccion.firmado else "")
    assert etiqueta == esperada, f"{ejemplo} se anuncia como «{etiqueta}» y es «{esperada}»"


def test_entre_las_cuatro_salen_las_tres_gravedades():
    """Lo que dice el comentario de las muestras, y por lo que son estas cuatro."""
    salen = {i.gravedad for ejemplo, _, _ in _muestras()
             for i in _informe(ejemplo).incidencias}
    assert salen >= {"error", "aviso", "nota"}, f"entre las cuatro solo salen {salen}"
