"""La lista de mensajes de error de la solución pública, del fichero de la AEAT.

Está en el Portal de Desarrolladores de la AEAT con fecha del 14-12-2026, y
`validador/errores_de_la_aeat.py` la lleva generada por
`herramientas/errores_de_la_aeat.py`. Tres cosas:

1. **Que la tabla sea la del fichero.** Si está `anexos/errores_negocio.properties`
   (no se versiona, como el XML del BOE), su huella es la declarada y volver a
   generarla da lo mismo. Donde no está, como en GitHub, se saltan.
2. **Que se niegue con lo que no lee como Java**, que es quien lo usa: una
   línea que sigue en la siguiente, una clave con dos puntos o espacios, una
   línea sin `=`, una regla dos veces. Lo que no se entiende no se convierte
   en una tabla que parece buena.
3. **Que la tabla traiga lo que se contó a mano** el día que salió.
"""

import hashlib
import pathlib
import re

import pytest

from herramientas import errores_de_la_aeat as generador
from validador import errores_de_la_aeat

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FICHERO = RAIZ / "anexos" / "errores_negocio.properties"


# --- 1. Que la tabla sea la del fichero ------------------------------------------

@pytest.mark.skipif(not FICHERO.exists(), reason="no está `anexos/errores_negocio.properties`")
def test_la_huella_es_la_del_fichero():
    declarada = re.search(r"SHA-256 ([0-9a-f]{64})", errores_de_la_aeat.__doc__).group(1)
    assert hashlib.sha256(FICHERO.read_bytes()).hexdigest() == declarada


@pytest.mark.skipif(not FICHERO.exists(), reason="no está `anexos/errores_negocio.properties`")
def test_volver_a_generar_da_exactamente_lo_mismo(tmp_path):
    """No basta con que el fichero no cambie: alguien puede tocar el lector."""
    destino = tmp_path / "errores_de_la_aeat.py"
    generador.escribe_modulo(FICHERO, destino, errores_de_la_aeat.PUBLICADA)
    hoy = (RAIZ / "validador" / "errores_de_la_aeat.py").read_bytes().replace(b"\r\n", b"\n")
    assert destino.read_bytes().replace(b"\r\n", b"\n") == hoy


def test_la_fecha_es_la_de_la_cabecera():
    assert errores_de_la_aeat.PUBLICADA == "14-12-2026"
    assert f"con fecha del {errores_de_la_aeat.PUBLICADA}" in " ".join(errores_de_la_aeat.__doc__.split())


# --- 2. Que se niegue con lo que no lee como Java ---------------------------------

def _fichero(tmp_path, texto):
    camino = tmp_path / "errores.properties"
    camino.write_bytes(texto.encode("latin-1"))
    return camino


@pytest.mark.parametrize("linea", [
    "RULE_SPFE-CORE-01_MENSAJE=Sigue en la \\",
    "RULE_SPFE-CORE-01:MENSAJE=Java partiría en los dos puntos",
    "RULE SPFE-CORE-01_MENSAJE=Java partiría en el espacio",
    "Una línea sin igual",
    "RULE_raro=Una clave de regla con otra forma",
])
def test_se_niega_con_lo_que_no_lee_como_java(tmp_path, linea):
    camino = _fichero(tmp_path, "#MENSAJES\nRULE_SPFE-CORE-02_MENSAJE=Bien\n" + linea + "\n")
    with pytest.raises(generador.FicheroQueNoSeEntiende):
        generador.tablas(camino)


def test_una_regla_dos_veces_con_textos_distintos_se_niega(tmp_path):
    camino = _fichero(tmp_path, "RULE_SPFE-CORE-02_MENSAJE=Uno\nRULE_SPFE-CORE-02_MENSAJE=Otro\n")
    with pytest.raises(generador.FicheroQueNoSeEntiende):
        generador.tablas(camino)


def test_la_fecha_tiene_que_ir_como_se_escribe_aqui(tmp_path):
    camino = _fichero(tmp_path, "RULE_SPFE-CORE-02_MENSAJE=Bien\n")
    with pytest.raises(ValueError):
        generador.escribe_modulo(camino, tmp_path / "x.py", "2026-11-23")


def test_se_lee_como_lo_lee_java(tmp_path):
    camino = _fichero(tmp_path, "\n".join([
        "#MENSAJES VALIDACIONES GENERALES",
        "ERROR_GENERAL=El de antes",
        "ERROR_GENERAL=El de después",
        "#MENSAJES COMUNES REGLAS",
        "BR-X-09-ALGO=Con nombre de regla, sin ser de ella",
        "#MENSAJES REGLAS SPFE-CORE",
        "#RULE_SPFE-CORE-09_MENSAJE=Comentada, no cuenta",
        "! también es comentario",
        "RULE_SPFE-CORE-01_MENSAJE_1=Primero: con dos puntos y = dentro",
        "RULE_SPFE-CORE-01_MENSAJE_2=  Segundo, sin los espacios de delante",
        "RULE_BR-CO-10_MENSAJE=Con \\u2211 y \\u2013",
        "",
    ]))
    reglas, generales, comunes = generador.tablas(camino)
    assert reglas == {
        "SPFE-CORE-01": ["Primero: con dos puntos y = dentro", "Segundo, sin los espacios de delante"],
        "BR-CO-10": ["Con ∑ y –"],
    }
    # Java se queda con la última; la de antes se guarda para reconocerla.
    assert generales == [("ERROR_GENERAL", "El de antes"), ("ERROR_GENERAL", "El de después")]
    assert comunes == [("BR-X-09-ALGO", "Con nombre de regla, sin ser de ella")]


@pytest.mark.parametrize("cabecera", ["", "#MENSAJES REGLAS SPFE-CORE\n", "#MENSAJES OTROS\n"])
def test_un_mensaje_sin_regla_fuera_de_los_dos_apartados_se_niega(tmp_path, cabecera):
    """Si no va en uno de los dos apartados que se conocen, no se sabe qué es."""
    camino = _fichero(tmp_path, cabecera + "ERROR_SUELTO=Sin apartado\n")
    with pytest.raises(generador.FicheroQueNoSeEntiende):
        generador.tablas(camino)


# --- 3. El contenido del fichero del 14-12-2026 -----------------------------------

@pytest.mark.parametrize("codificacion", ["utf-8", "utf-8-sig", "latin-1"])
def test_conserva_las_tildes_de_las_descargas(tmp_path, codificacion):
    camino = tmp_path / "errores.properties"
    camino.write_bytes("RULE_BR-ES-08_MENSAJE=Dirección obligatoria\n".encode(codificacion))
    assert generador.tablas(camino)[0] == {"BR-ES-08": ["Dirección obligatoria"]}

def test_trae_los_recuentos_del_fichero():
    assert len(errores_de_la_aeat.REGLAS) == 323
    assert sum(len(m) for m in errores_de_la_aeat.REGLAS.values()) == 470
    assert len(errores_de_la_aeat.GENERALES) == 37
    assert len(errores_de_la_aeat.COMUNES) == 21


def test_los_cuatro_codigos_del_ejemplo_de_la_aeat():
    """Los de la respuesta de ejemplo de su validador previo (el 09)."""
    reglas = errores_de_la_aeat.REGLAS
    assert reglas["SPFE-IDEN-02"] == ("Nif del Emisor no permitido",)
    assert reglas["SPFE-IDEN-05"] == ("Nif del Destinatario no permitido",)
    assert len(reglas["SPFE-REPR-01"]) == 5
    assert "El valor del identificador de la cuenta de pago (BT-84) debe ser un IBAN válido" in reglas["SPFE-CORE-18"]
    generales = dict(errores_de_la_aeat.GENERALES)
    assert generales["ERROR_NIF_FORMATO_INCORRECTO"] == "El NIF tiene un formato erróneo"


def test_las_claves_con_sufijo_raro_van_con_su_regla(tmp_path):
    """`_CERO`, `_DET` y un `2` pegado: son de la regla, no generales."""
    # El 14-12 se retiró el mensaje _CERO de BR-46. Se conserva el caso de lectura.
    camino = _fichero(tmp_path, "RULE_BR-46_MENSAJE_CERO=Importe distinto de cero\n")
    assert generador.tablas(camino)[0] == {"BR-46": ["Importe distinto de cero"]}
    assert len(errores_de_la_aeat.REGLAS["BR-46"]) == 1
    assert len(errores_de_la_aeat.REGLAS["BR-CO-48"]) == 2
    assert len(errores_de_la_aeat.REGLAS["BR-CO-51"]) == 2
    assert not any(clave.startswith("RULE_") for clave, _ in
                   errores_de_la_aeat.GENERALES + errores_de_la_aeat.COMUNES)
