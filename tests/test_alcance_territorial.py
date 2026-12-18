"""Controles de ámbito territorial y de perfiles con facturas UBL sintéticas.

Los fallos conocidos tienen una expectativa estricta y se pueden reproducir
con --runxfail. Al resolver uno, quitar su marca y conservar la prueba.
"""
from datetime import date
from pathlib import Path

import pytest
from lxml import etree

from validador import __main__ as consola
from validador import factura

HOY = date(2026, 12, 17)
EJEMPLO = Path(__file__).resolve().parents[1] / "ejemplos/caso-ubl-cuadre-corregido.xml"
BASE = "urn:cen.eu:en16931:2017"
PEPPOL = BASE + "#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0"
OTRO = BASE + "#compliant#urn:ejemplo:sin-reglas:1"
SIN_PAIS = (None, None, "B12345674")
SIN_PAIS_EMISOR = (None, "ES", "B12345670")
CONTRADICTORIO = ("ES", "ES", "DE123456789")
NACIONAL = ("ES", "ES", "ESB12345674")
EXTRANJERO = ("DE", "ES", "DE123456789")
FILTROS = [(), ("--recuento",), ("--solo-errores",), ("--solo-errores", "--recuento")]
PENDIENTE_PAIS = pytest.mark.xfail(
    strict=True, raises=AssertionError, reason="Se aplican controles españoles sin país fiable")
PENDIENTE_PERFIL = pytest.mark.xfail(
    strict=True, raises=AssertionError, reason="Solo errores oculta el límite del perfil")


def ubl(partes=NACIONAL, *, numero="F-1", perfil=BASE):
    """Cambiar un dato de cada parte sin confundir los dos países del XML."""
    emisor, receptor, identificador = partes
    raiz = etree.parse(str(EJEMPLO)).getroot()
    ns = raiz.nsmap
    raiz.find("cbc:CustomizationID", ns).text = perfil
    raiz.find("cbc:ID", ns).text = numero
    raiz.find("cac:AccountingSupplierParty//cbc:CompanyID", ns).text = identificador
    for parte, pais in (("Supplier", emisor), ("Customer", receptor)):
        nodo = raiz.find(f"cac:Accounting{parte}Party//cac:PostalAddress/cac:Country", ns)
        if pais is None:
            nodo.getparent().remove(nodo)
        else:
            nodo.find("cbc:IdentificationCode", ns).text = pais
    return etree.tostring(raiz)


def archivos(carpeta, *documentos):
    rutas = []
    for n, contenido in enumerate(documentos):
        ruta = carpeta / f"prueba-{n}.xml"
        ruta.write_bytes(contenido)
        rutas.append(ruta)
    return rutas


def codigos(incidencias):
    return {i.codigo for i in incidencias}


@pytest.mark.parametrize("partes, errores_europeos", [
    (SIN_PAIS, {"BR-09", "BR-11", "BR-CO-09"}),
    (SIN_PAIS_EMISOR, {"BR-09", "BR-CO-09"}),
    ((None, "ES", "DE123456789"), {"BR-09"}),
    (("ES", "DE", "ESB12345674"), set()),
    (EXTRANJERO, set()),
    (CONTRADICTORIO, set()),
    (("DE", "ES", "ESB12345674"), set()),
])
def test_las_reglas_europeas_se_conservan_en_documento_y_lote(tmp_path, partes, errores_europeos):
    datos = ubl(partes)
    individual = factura.validar(datos, hoy=HOY)
    lote = factura.validar_lote(archivos(tmp_path, ubl(numero="F-2"), datos), hoy=HOY)
    for informe in (individual, lote.informes[1][1]):
        assert informe.contenido_factura_medido
        assert {c for c in codigos(informe.errores) if c.startswith("BR-")} == errores_europeos
    assert lote.informes[0][1].codigo_unico_comprobado
    assert not lote.informes[0][1].errores


def test_controles_nacionales_en_un_lote_mixto(tmp_path):
    bueno = ubl()
    malo = ubl(("ES", "ES", "ESB12345670"), numero="F-2")
    lote = factura.validar_lote(archivos(tmp_path, bueno, ubl(EXTRANJERO), malo, bueno), hoy=HOY)
    nacional, extranjero, incorrecto, repetido = [i for _, i in lote.informes]
    assert nacional.codigo_unico_comprobado and repetido.codigo_unico_comprobado
    assert not nacional.errores and "FIRMA-POR-FUERA" in codigos(nacional.notas)
    assert "CU-01" in codigos(incorrecto.errores)
    assert not extranjero.codigo_unico_comprobado
    assert "FIRMA-POR-FUERA" not in codigos(extranjero.incidencias)
    duplicados = [i.ficheros for i in lote.cruzadas if i.codigo == "CU-10"]
    assert duplicados == [("prueba-0.xml", "prueba-3.xml")]


@PENDIENTE_PAIS
@pytest.mark.parametrize("partes", [SIN_PAIS, SIN_PAIS_EMISOR, CONTRADICTORIO],
                         ids=["sin-paises", "sin-pais-emisor", "pais-y-prefijo"])
@pytest.mark.parametrize("en_lote", [False, True], ids=["documento", "lote"])
def test_sin_contexto_claro_no_se_presupone_espana(tmp_path, partes, en_lote):
    datos = ubl(partes)
    if en_lote:
        rutas = archivos(tmp_path, datos, ubl(numero="F-2"))
        informe = factura.validar_lote(rutas, hoy=HOY).informes[0][1]
    else:
        informe = factura.validar(datos, hoy=HOY)
    aplicadas = codigos(informe.incidencias) & {"CU-01", "FIRMA-POR-FUERA"}
    assert (informe.codigo_unico_comprobado, aplicadas) == (False, set())


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="El cruce de duplicados también presupone España")
def test_dos_documentos_sin_pais_no_generan_un_duplicado_espanol(tmp_path):
    datos = ubl(SIN_PAIS)
    lote = factura.validar_lote(archivos(tmp_path, datos, datos), hoy=HOY)
    assert "CU-10" not in codigos(lote.cruzadas)


def test_el_alcance_es_de_cada_archivo_y_no_del_lote(tmp_path):
    rutas = archivos(tmp_path, ubl(), ubl(numero="F-2", perfil=PEPPOL),
                     ubl(numero="F-3", perfil=OTRO), b"<Invoice", b"<pedido/>")
    lote = factura.validar_lote(rutas, hoy=HOY)
    base, peppol, otro, roto, desconocido = [i for _, i in lote.informes]
    assert not lote.conforme
    for informe in (roto, desconocido):
        assert not informe.validado
        assert factura.alcance_de_factura(informe) is None
    for informe, perfil in ((base, BASE), (peppol, PEPPOL), (otro, OTRO)):
        alcance = factura.alcance_de_factura(informe)
        assert alcance["perfil"] == perfil
        assert informe.contenido_factura_medido and not informe.errores
        assert bool(alcance["sin_comprobar"]) == (perfil != BASE)
        assert ("PERFIL-NO-MEDIDO" in codigos(informe.notas)) == (perfil != BASE)
    assert "Peppol" in factura.alcance_de_factura(peppol)["sin_comprobar"]
    assert factura.alcance_de_factura(otro)["declarado"] == "Otro perfil"


def ejecutar(rutas, filtros, capsys):
    estado = consola.main(["--hoy", HOY.isoformat(), *filtros, *map(str, rutas)])
    return estado, capsys.readouterr().out


@pytest.mark.parametrize("filtros", FILTROS, ids=["detalle", "recuento", "errores", "ambos"])
def test_la_consola_clasica_conserva_el_estado_y_los_errores(tmp_path, capsys, filtros):
    base, peppol, otro, sin_pais, roto, pedido = archivos(
        tmp_path, ubl(), ubl(numero="F-2", perfil=PEPPOL), ubl(numero="F-3", perfil=OTRO),
        ubl(SIN_PAIS, numero="F-4"), b"<Invoice", b"<pedido/>")
    for rutas in ([base], [peppol], [otro], [base, peppol, otro]):
        estado, texto = ejecutar(rutas, filtros, capsys)
        assert estado == 0
        if rutas == [base]:
            assert "PERFIL-NO-MEDIDO" not in texto
        if "--recuento" in filtros:
            assert all(ruta.name not in texto for ruta in rutas)
            assert PEPPOL not in texto and OTRO not in texto
    estado, texto = ejecutar([base, peppol, otro, sin_pais], filtros, capsys)
    assert estado == 1
    assert all(c in texto for c in ("BR-09", "BR-11", "BR-CO-09"))
    estado, texto = ejecutar([base, peppol, roto, pedido], filtros, capsys)
    assert estado == 1
    assert "sin comprobar" in texto.lower()


@pytest.mark.parametrize("perfiles", [(PEPPOL,), (OTRO,), (BASE, PEPPOL, OTRO)],
                         ids=["peppol", "desconocido", "mixto"])
@pytest.mark.parametrize("filtros", [
    pytest.param(opciones, marks=PENDIENTE_PERFIL if "--solo-errores" in opciones else ())
    for opciones in FILTROS
], ids=["detalle", "recuento", "errores", "ambos"])
def test_los_filtros_conservan_el_limite_del_perfil(tmp_path, capsys, perfiles, filtros):
    rutas = archivos(tmp_path, *(ubl(numero=f"F-{n}", perfil=p) for n, p in enumerate(perfiles)))
    _, texto = ejecutar(rutas, filtros, capsys)
    assert "PERFIL-NO-MEDIDO" in texto
