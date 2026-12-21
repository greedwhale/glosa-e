"""Salidas para automatizar. Los filtros nunca deciden el alcance."""
from dataclasses import asdict
from pathlib import Path
import subprocess
import sys

import pytest

from validador import __main__ as consola
from validador import cadena, estricto, factura, normas
from test_alcance_territorial import (
    BASE, CONTRADICTORIO, FILTROS, HOY, OTRO, PEPPOL, SIN_PAIS, archivos, ejecutar, ubl,
)
from test_revocacion import factura_de_la_cadena, intermedia, lista, DESPUES, HOY as FECHA_FIRMA
from test_solucion_publica import DEL_BOE, ESPECIFICACION

VERSION = normas.VERSION_DE_LA_EN16931
BASE_FIJA = ("--estricto", "--perfil", BASE, "--version-reglas", VERSION)


@pytest.mark.parametrize("filtros", FILTROS)
def test_prioridad_filtros_y_compatibilidad(tmp_path, capsys, filtros):
    bueno, mal, peppol, otro, roto, ajeno = archivos(
        tmp_path, ubl(), ubl(SIN_PAIS, numero="F-2"), ubl(perfil=PEPPOL, numero="F-3"),
        ubl(perfil=OTRO, numero="F-4"), b"<Invoice", b"<pedido/>")
    for rutas, clasico, estricto_esperado in (
        ([bueno], 0, 0), ([mal], 1, 1), ([peppol], 0, 2), ([otro], 0, 2),
        ([roto], 1, 2), ([ajeno], 1, 2), ([tmp_path/"ausente.xml"], 1, 2),
        ([bueno, mal], 1, 1), ([bueno, peppol], 0, 2), ([bueno, mal, otro], 1, 2),
        ([otro, mal, bueno], 1, 2), ([mal, roto], 1, 2), ([bueno, bueno], 1, 1),
    ):
        codigo, original = ejecutar(rutas, filtros, capsys)
        assert codigo == clasico and "Modo estricto" not in original
        codigo, texto = ejecutar(rutas, ["--estricto", *filtros], capsys)
        assert codigo == estricto_esperado
        assert texto.partition("Modo estricto")[0] == original
        assert f"Modo estricto · salida {codigo}" in texto
        if "--recuento" in filtros:
            assert all(dato not in texto for dato in (PEPPOL, OTRO, "prueba-", str(tmp_path)))
        if peppol in rutas or otro in rutas:
            assert "PERFIL-NO-MEDIDO" in texto and "perfil sin cobertura" in texto


@pytest.mark.parametrize("perfil", [PEPPOL, OTRO, BASE + "xyz", BASE[:-4] + "2026", "", ESPECIFICACION])
def test_exigir_lo_declarado_no_lo_convierte_en_cobertura(tmp_path, capsys, perfil):
    xml = DEL_BOE.encode() if perfil == ESPECIFICACION else ubl(perfil=perfil)
    rutas = archivos(tmp_path, xml)
    for opciones in ([], ["--perfil", perfil or BASE]):
        codigo, texto = ejecutar(rutas, ["--estricto", "--recuento", *opciones], capsys)
        assert codigo == 2 and "perfil sin cobertura" in texto
        assert not perfil or perfil not in texto


@pytest.mark.parametrize("opciones,esperado", [
    ((), 0), (("--capa", "contenido", "--capa", "perfil", "--capa", "nacionales"), 0),
    (("--capa", "firma"), 2), (("--capa", "cadena"), 2), (("--capa", "revocacion"), 2),
    (("--capa", "esquema"), 2),
])
def test_capas_requeridas_no_se_suponen(tmp_path, capsys, opciones, esperado):
    codigo, _ = ejecutar(archivos(tmp_path, ubl()), [*BASE_FIJA, *opciones], capsys)
    assert codigo == esperado


def test_identificador_y_version_exactos(tmp_path, capsys):
    rutas = archivos(tmp_path, ubl())
    for opcion, valor in (("--perfil", OTRO), ("--version-reglas", "2017"),
                          ("--version-reglas", "2.1"), ("--version-reglas", VERSION + ".0")):
        codigo, texto = ejecutar(rutas, ["--estricto", opcion, valor, "--recuento"], capsys)
        assert codigo == 2 and OTRO not in texto
    duplicado = ubl().replace(b"<cbc:CustomizationID>",
                              b"<cbc:CustomizationID>otro</cbc:CustomizationID><cbc:CustomizationID>")
    assert ejecutar(archivos(tmp_path, duplicado), BASE_FIJA, capsys)[0] == 2


def test_xsd_ausente_roto_invalido_y_valido(tmp_path, capsys, esquemas_del_paquete):
    rutas = archivos(tmp_path, ubl())
    (tmp_path/"UBL-Invoice-2.1.xsd").write_text("<roto/>")
    assert ejecutar(rutas, ["--estricto", "--esquemas", str(tmp_path)], capsys)[0] == 2
    opciones = [*BASE_FIJA, "--capa", "esquema", "--esquemas", str(esquemas_del_paquete)]
    assert ejecutar(rutas, opciones, capsys)[0] == 0
    invalido = ubl().replace(b"</Invoice>", b"<ajeno/></Invoice>")
    codigo, texto = ejecutar(archivos(tmp_path, invalido), opciones, capsys)
    assert codigo == 1 and "XSD-" in texto


def test_no_activa_controles_espanoles_por_exigirlos(tmp_path, capsys):
    rutas = archivos(tmp_path, ubl(CONTRADICTORIO))
    opciones = ["--estricto", "--capa", "nacionales"]
    codigo, texto = ejecutar(rutas, opciones, capsys)
    assert codigo == 2 and "por petición expresa" not in texto
    codigo, texto = ejecutar(rutas, [*opciones, "--controles-espanoles"], capsys)
    assert codigo == 1 and "por petición expresa" in texto


def test_firma_cadena_y_revocacion_son_exigencias_separadas(tmp_path, capsys):
    firmada = factura_de_la_cadena(tmp_path)
    opciones = ["--estricto", "--solo-errores", "--capa", "firma", "--anclas", str(tmp_path)]
    # El documento sintético firmado tiene errores de contenido.
    assert ejecutar([firmada], opciones, capsys)[0] == 1
    opciones.extend(["--capa", "cadena"])
    assert ejecutar([firmada], opciones, capsys)[0] == 2
    (tmp_path/"intermedia.cer").write_bytes(intermedia())
    assert ejecutar([firmada], opciones, capsys)[0] == 1
    opciones.extend(["--capa", "revocacion", "--revocaciones", str(tmp_path)])
    assert ejecutar([firmada], opciones, capsys)[0] == 2
    (tmp_path/"lista.crl").write_bytes(lista(desde=DESPUES))
    assert consola.main([*opciones, "--hoy", FECHA_FIRMA.date().isoformat(), str(firmada)]) == 1
    assert ejecutar([firmada], opciones, capsys)[0] == 2  # caducada en diciembre


def test_sin_documentos_o_sin_evidencia_no_hay_exito(tmp_path):
    assert consola.main(["--estricto", str(tmp_path)]) == 2
    informe = factura.validar(ubl())
    informe.cobertura = None
    assert estricto.Requisitos().pendientes(informe)


def test_sin_reconstruir_el_perfil_de_un_edifact_fragmentado(capsys):
    ruta = Path(__file__).resolve().parents[1]/"ejemplos"/"edi-0001.edi"
    assert ejecutar([ruta], [], capsys)[0] == 0
    assert ejecutar([ruta], BASE_FIJA, capsys)[0] == 2


def test_error_interno_aislado_en_archivo(tmp_path, monkeypatch, capsys):
    rutas = archivos(tmp_path, ubl(), ubl(numero="F-2"))
    real = factura._reglas
    intentos = iter([True, False])

    def fallar_una_vez(*args, **kwargs):
        if next(intentos):
            raise RuntimeError("dato-privado")
        return real(*args, **kwargs)

    monkeypatch.setattr(factura, "_reglas", fallar_una_vez)
    codigo, texto = ejecutar(rutas, ["--estricto", "--recuento"], capsys)
    assert codigo == 2 and "fallo técnico del validador · 1 archivo" in texto
    assert "dato-privado" not in texto


def test_fallo_tecnico_en_cruces_y_en_el_proceso(tmp_path, monkeypatch, capsys):
    rutas = archivos(tmp_path, ubl(), ubl(numero="F-2"))

    def fallo(*args, **kwargs):
        raise RuntimeError("dato-privado")

    monkeypatch.setattr(factura.cuentas_de_cobro, "reglas_de_lote", fallo)
    codigo, texto = ejecutar(rutas, ["--estricto", "--recuento"], capsys)
    assert codigo == 2 and "comprobaciones del lote" in texto and "dato-privado" not in texto
    monkeypatch.setattr(factura, "validar_lote", fallo)
    assert consola.main(["--estricto", "--recuento", str(rutas[0])]) == 2
    error = capsys.readouterr().err
    assert "fallo técnico" in error and "dato-privado" not in error


@pytest.mark.parametrize("opciones", [
    ["--perfil", BASE], ["--version-reglas", VERSION], ["--capa", "contenido"],
    ["--estricto", "--perfil", " "], ["--estricto", "--version-reglas", ""],
    ["--estricto", "--perfil", BASE, "--perfil", OTRO], ["--estricto", "--capa", "otra"],
    ["--estricto", "--ver-anclas"], ["--estricto", "--ver-revocaciones"],
])
def test_no_se_ignora_una_exigencia(opciones):
    with pytest.raises(SystemExit) as salida:
        consola.main(opciones)
    assert salida.value.code == 2


def test_evaluacion_sin_mutar_evidencia(tmp_path):
    lote = factura.validar_lote(archivos(tmp_path, ubl(), ubl(perfil=PEPPOL)), hoy=HOY)
    antes = asdict(lote)
    r = estricto.evaluar(lote, estricto.Requisitos(perfil=BASE, version=VERSION))
    assert r.codigo == 2 and not r.pendientes[0] and r.pendientes[1]
    assert "Archivo 2" in r.texto(False) and "Archivo 2" not in r.texto(True)
    assert asdict(lote) == antes
    assert estricto.evaluar(factura.InformeLote(), estricto.Requisitos()).codigo == 2


@pytest.mark.parametrize("abono", [False, True])
@pytest.mark.parametrize("referencia", [None, "", "   ", "PED-1"])
def test_peppol_sin_cobertura_incluso_con_referencia(tmp_path, capsys, abono, referencia):
    # Variantes de R003/R008. No atribuirse la ejecución de esas reglas.
    datos = ubl(perfil=PEPPOL)
    if referencia is not None:
        campo = f"<cbc:BuyerReference>{referencia}</cbc:BuyerReference>".encode()
        datos = datos.replace(b"<cac:AccountingSupplierParty>", campo + b"<cac:AccountingSupplierParty>")
    if abono:
        datos = (datos.replace(b"Invoice-2", b"CreditNote-2").replace(b"<Invoice ", b"<CreditNote ")
                 .replace(b"</Invoice>", b"</CreditNote>").replace(b"InvoiceTypeCode", b"CreditNoteTypeCode")
                 .replace(b">380<", b">381<").replace(b"InvoiceLine", b"CreditNoteLine")
                 .replace(b"InvoicedQuantity", b"CreditedQuantity"))
    codigo, texto = ejecutar(archivos(tmp_path, datos), ["--estricto", "--perfil", PEPPOL], capsys)
    assert codigo == 2 and "PERFIL-NO-MEDIDO" in texto


def test_codigo_real_del_proceso(tmp_path):
    rutas = archivos(tmp_path, ubl(), ubl(SIN_PAIS), ubl(perfil=PEPPOL))
    for esperado, ruta in enumerate(rutas):
        proceso = subprocess.run([sys.executable, "-B", "-m", "validador", *BASE_FIJA,
                                  "--hoy", HOY.isoformat(), "--recuento", "--solo-errores", str(ruta)],
                                 capture_output=True, cwd=Path(__file__).resolve().parents[1])
        assert proceso.returncode == esperado and not proceso.stderr
