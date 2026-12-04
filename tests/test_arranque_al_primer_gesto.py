"""Leer la portada o el banco no debe descargar el motor.

El 26-10-2026 se observó que Search Console fallaba cuando la descarga
empezaba al abrir la página. Ahora la inicia la entrada que se va a validar
o el botón del banco, no un gesto genérico de navegación.
"""

from pathlib import Path

from lxml import html

WEB = Path(__file__).resolve().parents[1] / "web"


def test_el_ejemplo_esta_disponible_antes_de_descargar():
    texto = (WEB / "index.html").read_text(encoding="utf-8")
    pagina = html.fromstring(texto)
    botones = pagina.xpath('//button[@data-ejemplo]')
    assert len(botones) == 5
    assert all("disabled" not in boton.attrib for boton in botones)
    assert "Descargando" not in pagina.xpath('string(//*[@id="arranque-titulo"])')
    assert 'soltar([], "<p class=' in texto
    assert texto.count("await empezar();") == 1
    assert "alPrimerGesto" not in texto


def test_el_banco_espera_a_que_pulsen_el_boton():
    texto = (WEB / "banco.html").read_text(encoding="utf-8")
    assert 'ejecutar.addEventListener("click", async () => {' in texto
    assert texto.count("await Glosa.arrancar(marcar)") == 1
    assert "Arrancando…" not in texto
    assert "alPrimerGesto" not in texto
