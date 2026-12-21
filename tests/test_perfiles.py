"""Las excepciones solo viajan con el perfil, la versión y el ámbito probados."""
from dataclasses import replace
from unittest.mock import patch

import pytest

from validador import perfiles
from validador import factura, formato, normas, paquete, solucion_publica
from test_alcance_territorial import BASE, PEPPOL, archivos, codigos, ubl
from test_solucion_publica import DEL_BOE, ESPECIFICACION, DEL_BORRADOR


def elegir(xml):
    lectura = formato.leer(xml.encode() if isinstance(xml, str) else xml)
    return perfiles.seleccionar(lectura.raiz, lectura.deteccion, lectura.identificacion)


@pytest.mark.parametrize("marca", formato.MARCADORES_EN16931)
def test_edicion_declarada_y_artefacto_ejecutado_son_distintos(marca):
    s = elegir(ubl(perfil=marca))
    assert s.comun.identificador == marca
    assert s.comun.edicion == marca[-4:]
    assert s.comun.version == normas.VERSION_DE_LA_EN16931 == "1.3.17"
    assert s.anexo is None


@pytest.mark.parametrize("valor", [BASE + "xyz", PEPPOL, BASE + "#compliant#urn:desconocido"])
def test_un_prefijo_no_activa_reglas(valor):
    datos = ubl(perfil=valor)
    s = elegir(datos)
    assert s.comun is s.anexo is None
    informe = factura.validar(datos)
    assert "PERFIL-NO-MEDIDO" in codigos(informe.notas)
    assert factura.alcance_de_factura(informe)["sin_comprobar"]


@pytest.mark.parametrize("identificador", [ESPECIFICACION, DEL_BORRADOR])
def test_sustitucion_rastreable_y_condicionada(identificador):
    xml = DEL_BOE.replace(ESPECIFICACION, identificador)
    s = elegir(xml)
    assert s.anexo.version == "1.0.0"
    assert s.amplia("L4") and s.amplia("BT-47")
    cambio, = s.anexo.sustituciones
    assert cambio.fuente and cambio.motivo and cambio.reglas == ("BR-CO-16",)
    assert s.sustituidas(set()) == set()
    informe = factura.validar(xml)
    salen = codigos(informe.incidencias)
    assert "SPFE-TOTAL-A-PAGAR" in salen and "BR-CO-16" not in salen
    assert s.sustituidas(salen) == {"BR-CO-16"}
    assert ("SPFE-ESPECIFICACION" in codigos(informe.errores)) == (identificador == DEL_BORRADOR)


@pytest.mark.parametrize("otro", [ESPECIFICACION + "x", DEL_BORRADOR + ":9", "urn:otro"])
def test_declaracion_parcial_no_reemplaza_el_cuadre(otro):
    datos = DEL_BOE.replace(ESPECIFICACION, otro)
    informe = factura.validar(datos)
    assert "BR-CO-16" in codigos(informe.errores)
    assert not codigos(informe.incidencias) & {"SPFE-ALCANCE", "SPFE-TOTAL-A-PAGAR"}
    assert elegir(datos).anexo is None


@pytest.mark.parametrize("otra", [BASE, ESPECIFICACION, ""])
@pytest.mark.parametrize("primera", [False, True])
def test_identificador_duplicado_en_cualquier_orden(otra, primera):
    def campo(valor):
        return f"<cbc:CustomizationID>{valor}</cbc:CustomizationID>"
    campos = [campo(ESPECIFICACION), campo(otra)]
    xml = DEL_BOE.replace(campos[0], "".join(campos[::-1] if primera else campos))
    informe = factura.validar(xml)
    assert "PERFIL-NO-MEDIDO" in codigos(informe.notas)
    assert "BR-CO-16" in codigos(informe.errores)
    assert "SPFE-ALCANCE" not in codigos(informe.notas)
    lectura = formato.leer(xml.encode())
    args = lectura.raiz, lectura.deteccion
    assert not solucion_publica.categorias_que_la_norma_no_tiene(*args)
    assert not solucion_publica.bt47_de_la_orden(*args)


def test_version_desconocida_y_compatible():
    assert elegir(DEL_BOE.replace(">2.5<", ">2.1<")).anexo
    xml = DEL_BOE.replace(">2.5<", ">9.9<")
    assert elegir(xml).anexo is None
    assert "BR-CO-16" in codigos(factura.validar(xml).errores)


def test_un_plan_por_archivo_sin_herencia(tmp_path):
    rutas = archivos(tmp_path, DEL_BOE.encode(), DEL_BOE.replace(ESPECIFICACION, BASE).encode())
    with patch.object(perfiles, "seleccionar", wraps=perfiles.seleccionar) as selector:
        lote = factura.validar_lote(rutas)
    assert selector.call_count == 2
    assert ["BR-CO-16" in codigos(i.errores) for _, i in lote.informes] == [False, True]


def alteraciones():
    base, _, anexo = perfiles.REGISTRO
    cambio, = anexo.sustituciones
    for clave, valor in (("motivo", ""), ("fuente", " ")):
        yield replace(anexo, sustituciones=(replace(cambio, **{clave: valor}),))
    inversa = replace(cambio, reglas=(cambio.medida,), medida="BR-CO-16")
    yield replace(anexo, sustituciones=(cambio, inversa))
    yield replace(anexo, identificador=base.identificador)
    yield replace(anexo, version="")
    yield replace(anexo, base="9.9")
    yield replace(anexo, cobertura="completa")
    yield replace(anexo, exclusiones=(cambio,))
    yield replace(anexo, familias=(formato.CII,))


@pytest.mark.parametrize("alterado", list(alteraciones()))
def test_registro_incoherente_impide_montar_y_empaquetar(tmp_path, monkeypatch, alterado):
    monkeypatch.setattr(perfiles, "REGISTRO", (*perfiles.REGISTRO[:2], alterado))
    with pytest.raises(paquete.PerfilesNoMontables):
        paquete.montar_sitio(tmp_path / "sitio")
    with pytest.raises(paquete.PerfilesNoEmpaquetables):
        paquete.armar(tmp_path / "paquete.zip")
    assert not list(tmp_path.iterdir())


def test_la_huella_vigila_tambien_la_declaracion_original(monkeypatch):
    perfiles.comprobar()
    original = perfiles.REGISTRO[-1]
    alterado = replace(original, cobertura="anexo I completo")
    monkeypatch.setattr(perfiles, "_ANEXO", alterado)
    monkeypatch.setattr(perfiles, "REGISTRO", (*perfiles.REGISTRO[:2], alterado))
    with pytest.raises(perfiles.RegistroInvalido, match="cobertura"):
        perfiles.comprobar()


def test_un_sufijo_no_declara_la_edicion_europea_en_ubl_ni_cii():
    from pathlib import Path
    for datos in (ubl(), Path("ejemplos/cii-A-0001.xml").read_bytes()):
        alterada = datos.replace(BASE.encode(), (BASE + "xyz").encode())
        assert not formato.detectar(alterada).conforme_en16931
        informe = factura.validar(alterada)
        assert "PERFIL-NO-MEDIDO" in codigos(informe.notas)
        assert factura.alcance_de_factura(informe)["declarado"] == "Perfil sin identificar"
