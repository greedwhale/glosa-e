"""Una selección por archivo, con los mismos límites en detalle y recuento."""
from pathlib import Path
from unittest.mock import patch

import pytest

from validador import contexto
from validador import en16931, factura
from test_alcance_territorial import (
    CONTRADICTORIO, EXTRANJERO, FILTROS, HOY, SIN_PAIS_EMISOR, archivos, codigos,
    ejecutar, ubl,
)
import test_factura as datos


def test_una_decision_por_archivo_y_cruces_solo_entre_elegidos(tmp_path):
    rutas = archivos(tmp_path, ubl(), ubl((None, "ES", "ESB12345674")), ubl(EXTRANJERO))
    with patch.object(contexto, "resolver", wraps=contexto.resolver) as resolver:
        lote = factura.validar_lote(rutas, hoy=HOY)
    assert resolver.call_count == len(rutas)
    assert [i.codigo_unico_comprobado for _, i in lote.informes] == [True, False, False]
    assert "CU-10" not in codigos(lote.cruzadas)
    lote = factura.validar_lote(rutas + [rutas[0]], hoy=HOY)
    assert "CU-10" in codigos(lote.cruzadas)


@pytest.mark.parametrize("pais", ["", "ZZ", "ESP"])
def test_pais_invalido_no_se_suple_con_el_prefijo(pais):
    informe = factura.validar(ubl((pais, "ES", "ESB12345670")))
    assert not informe.codigo_unico_comprobado
    assert informe.limite_territorial
    assert "CU-01" not in codigos(informe.errores)


def test_paises_contradictorios_en_la_misma_parte():
    marca = b"</cbc:IdentificationCode>"
    xml = ubl().replace(marca, marca + b"<cbc:IdentificationCode>DE" + marca, 1)
    informe = factura.validar(xml)
    assert not informe.codigo_unico_comprobado
    assert "países contradictorios" in informe.limite_territorial


@pytest.mark.parametrize("partes", [CONTRADICTORIO, ("DE", "ES", "ESB12345674")])
def test_no_se_reproduce_el_identificador_en_el_limite(partes):
    informe = factura.validar(ubl(partes))
    assert "discordantes" in informe.limite_territorial
    assert partes[2] not in informe.limite_territorial
    assert not informe.codigo_unico_comprobado


def test_receptor_extranjero_sin_prefijo_no_recibe_el_control_espanol():
    xml = datos.TestElNifDelReceptor.con_nif("B12345670")
    vendedor, comprador = xml.split("<cac:AccountingCustomerParty>")
    xml = vendedor + "<cac:AccountingCustomerParty>" + comprador.replace(">ES<", ">DE<")
    informe = factura.validar(xml)
    assert informe.codigo_unico_comprobado
    assert "NIF-RECEPTOR" not in codigos(informe.incidencias)


@pytest.mark.parametrize("validar", [factura.validar, en16931.validar])
def test_tipo_espanol_solo_con_contexto(validar):
    assert "IVA-TIPO" in codigos(validar(datos.al_25()).avisos)
    sin = validar(datos.al_25(pais=None))
    assert "IVA-TIPO" not in codigos(sin.incidencias)
    assert "BR-09" in codigos(sin.errores)


def test_facturae_sin_pais_conserva_la_exigencia_de_firma():
    xml = datos.facturae(nif=datos.NIF_MALO).replace("<CountryCode>ESP</CountryCode>", "")
    informe = factura.validar(xml)
    assert not informe.codigo_unico_comprobado
    assert "FIRMA-FALTA" in codigos(informe.incidencias)
    assert "falta el país del emisor" in informe.limite_territorial


def test_edi_sin_pais_no_presupone_espana():
    edi = datos.edi_al_25().replace(b"47001+ES'", b"47001+'")
    informe = factura.validar(edi)
    assert "falta el país del emisor" in informe.limite_territorial
    assert not codigos(informe.incidencias) & {"IVA-TIPO", "FIRMA-POR-FUERA"}
    assert "IVA-TIPO" in codigos(factura.validar(edi, controles_espanoles=True).avisos)


def test_cii_con_prefijo_discordante():
    xml = Path("ejemplos/cii-A-0001.xml").read_bytes()
    assert factura.validar(xml).codigo_unico_comprobado
    informe = factura.validar(xml.replace(b"ESB12345674", b"DE123456789"))
    assert "discordantes" in informe.limite_territorial
    assert not informe.codigo_unico_comprobado


@pytest.mark.parametrize("filtros", FILTROS)
def test_peticion_explicita_no_se_hereda(tmp_path, capsys, filtros):
    rutas = archivos(tmp_path, ubl(SIN_PAIS_EMISOR))
    estado, texto = ejecutar(rutas, (*filtros, "--controles-espanoles"), capsys)
    assert estado == 1 and "BR-09" in texto and "CU-01" in texto
    assert "por petición expresa" in texto
    estado, texto = ejecutar(rutas, filtros, capsys)
    assert estado == 1 and "BR-09" in texto and "CU-01" not in texto
    assert "falta el país del emisor" in texto
    assert "por petición expresa" not in texto
