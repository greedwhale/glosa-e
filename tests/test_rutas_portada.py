"""El formulario orienta sobre intercambio, sin elegir obligaciones por país."""
from pathlib import Path

from lxml import html


PORTADA = Path(__file__).resolve().parents[1] / "web/index.html"


def test_las_tres_tareas_se_alcanzan_desde_portada():
    raiz = html.fromstring(PORTADA.read_text(encoding="utf8"))
    botones = raiz.xpath('//*[@role="tablist"]/*[@role="tab"]')
    assert [b.get("id") for b in botones] == ["tab-validar", "tab-preparar", "tab-errores"]
    for b in botones:
        panel = raiz.get_element_by_id(b.get("aria-controls"))
        assert panel.get("role") == "tabpanel"
        assert panel.get("aria-labelledby") == b.get("id")
        assert ("hidden" in panel.attrib) == (b.get("aria-selected") == "false")


def test_se_prepara_el_intercambio_en_ambos_sentidos():
    texto = PORTADA.read_text(encoding="utf8")
    for papel in ("emitir", "recibir"):
        pasos = texto.split('anadirPasos("Para ' + papel + '", [')[1].split("]);")[0]
        assert all(dato in pasos for dato in ("formato", "perfil", "canal")), papel
    lista = html.fromstring(texto).get_element_by_id("lista-preparacion")
    assert lista.xpath('.//a[@href="#tab-validar"]')
    assert "reglas pendientes" in lista.text_content()
    assert lista.xpath('.//*[@id="partes-operacion"]')
