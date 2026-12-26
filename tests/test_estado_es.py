"""Calendario español, controles editoriales independientes y cambios de fuente."""
from datetime import date, timedelta
import json
from pathlib import Path

import pytest

from herramientas.revisar_espana import contrastar
from validador import estado_es as es, guia

WEB = Path(__file__).resolve().parents[1] / "web"


@pytest.fixture
def registro():
    return json.loads((WEB / es.FICHERO).read_bytes())


def test_plazos_distintos_y_ultimo_dia_incluido(registro, monkeypatch):
    lectura = date.fromisoformat(registro["revision"])
    monkeypatch.setattr(guia, "TEMAS_LEIDOS_EL", lectura)
    assert es.comprobar(registro, lectura + timedelta(days=7)) == lectura
    with pytest.raises(guia.GuiaMal, match="siete"):
        es.comprobar(registro, lectura + timedelta(days=8))
    guia.revisar_la_lectura(lectura + timedelta(days=8))
    guia.revisar_la_lectura(lectura + timedelta(days=30))
    with pytest.raises(guia.GuiaMal):
        guia.revisar_la_lectura(lectura + timedelta(days=31))
    with pytest.raises(guia.GuiaMal):
        es.comprobar(registro, lectura - timedelta(days=1))


@pytest.mark.parametrize("campo", ["sha256", "url", "apartado"])
def test_no_basta_con_conservar_la_fecha(registro, campo):
    registro["fuentes"]["orden"][campo] += "otra versión"
    with pytest.raises(guia.GuiaMal, match="cambiado"):
        es.comprobar(registro, date.fromisoformat(registro["revision"]))


def test_misma_url_otro_contenido(registro, tmp_path, monkeypatch):
    dia = date.fromisoformat(registro["revision"])
    lecturas = {}
    for clave, fuente in registro["fuentes"].items():
        lecturas[clave] = "Prueba de " + clave
        fuente["sha256"] = es.huella(lecturas[clave])
        (tmp_path / (clave + ".txt")).write_text(lecturas[clave], encoding="utf-8")
    monkeypatch.setattr(es, "APROBADA", es.sello(registro))
    assert es.comprobar(registro, dia, lecturas) == dia
    assert contrastar(registro, tmp_path) == []
    url = registro["fuentes"]["rd"]["url"]
    lecturas["rd"] += " con un plazo nuevo"
    (tmp_path / "rd.txt").write_text(lecturas["rd"], encoding="utf-8")
    assert url in contrastar(registro, tmp_path)[0]
    with pytest.raises(guia.GuiaMal) as error:
        es.comprobar(registro, dia, lecturas)
    assert url in str(error.value)
    del lecturas["rd"]
    with pytest.raises(guia.GuiaMal):
        es.comprobar(registro, dia, lecturas)


def test_no_hay_fecha_sin_fuentes_ni_revision_inventada(registro, tmp_path):
    (tmp_path / "sobre.html").write_text('<a href="./espana.html">España</a>', encoding="utf-8")
    with pytest.raises(guia.GuiaMal):
        es.revisar(tmp_path)
    registro["revision"] = "2099-01-01"
    (tmp_path / es.FICHERO).write_text(json.dumps(registro), encoding="utf-8")
    with pytest.raises(guia.GuiaMal):
        es.revisar(tmp_path)


def test_el_calendario_y_la_pagina_comparten_fechas_y_fuentes(registro):
    pagina = es.pagina((WEB / "sobre.html").read_text("utf-8"), registro)
    datos = es.calendario(registro)
    assert datos.endswith(b"END:VCALENDAR\r\n")
    assert all(len(linea) <= 75 for linea in datos.split(b"\r\n"))
    eventos = datos.decode().replace("\r\n ", "").split("BEGIN:VEVENT\r\n")[1:]
    assert len(eventos) == len(es.hitos()) == 6
    assert len({clave for _, clave, *_ in es.hitos()}) == 6
    for evento, (dia, clave, titulo, _, fuente) in zip(eventos, es.hitos()):
        assert f"DTSTART;VALUE=DATE:{dia:%Y%m%d}\r\n" in evento
        assert f"DTEND;VALUE=DATE:{dia + timedelta(days=1):%Y%m%d}\r\n" in evento
        assert f"UID:es-{clave}@glosa-e.com" in evento
        assert titulo in pagina and titulo in evento
        assert f'datetime="{dia}"' in pagina
        assert registro["fuentes"][fuente]["url"] in evento
        assert registro["revision"] in evento
    assert all(f["url"] in pagina for f in registro["fuentes"].values())
    assert "antes del 6 de octubre de 2028" in pagina
    tema = next(t for t in guia._temas() if t["id"] == "tema-fechas")
    assert "antes del 6 de octubre de 2028" in tema["texto"]
    assert guia.FECHA_RESTO == date(2028, 10, 6)
    assert 'id="descarga-es" hidden' in pagina
    assert pagina.count("<main>") == 1
    assert pagina.count("</main>") == 1


def test_la_convalidacion_no_reinicia_el_plazo_de_adaptacion(registro):
    pagina = es.pagina((WEB / "sobre.html").read_text("utf-8"), registro)
    assert "convalidó el 22 de diciembre de 2026" in pagina
    assert "BOE-A-2026-27040" in pagina
    assert "acuerdo de convalidación</a> el 24 de diciembre" in pagina
    eventos = es.calendario(registro).decode().replace("\r\n ", "").split("BEGIN:VEVENT\r\n")
    sif, = (e for e in eventos if "UID:es-sif@" in e)
    assert "DTSTART;VALUE=DATE:20281005" in sif
    assert "antes del 6 de octubre de 2028" in sif
    assert all("DTSTART;VALUE=DATE:202612" not in e for e in eventos)
