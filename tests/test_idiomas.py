"""E01-A. Referencia española anterior a localizar los mensajes del piloto."""
import json
from dataclasses import FrozenInstanceError, replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from lxml import etree

from validador import __main__ as consola, factura, idiomas
from validador.incidencias import Incidencia
from validador.esquema import Catalogo
from test_alcance_territorial import BASE, EXTRANJERO, SIN_PAIS, archivos, ubl

DIA = date(2026, 12, 29)
EJEMPLO = Path(__file__).resolve().parents[1] / "ejemplos/f-0006.xml"
FIRMA = "FIRMA-POR-FUERA"


def recalculado():
    """La línea es correcta. Solo cambian las siete magnitudes que dependen de ella."""
    raiz = etree.fromstring(EJEMPLO.read_bytes())
    for ruta, antes, despues in (
        ("TaxTotal/cbc:TaxAmount", "21.00", "18.90"),
        ("TaxTotal/cac:TaxSubtotal/cbc:TaxAmount", "21.00", "18.90"),
        ("TaxTotal/cac:TaxSubtotal/cbc:TaxableAmount", "100.00", "90.00"),
        ("LegalMonetaryTotal/cbc:LineExtensionAmount", "100.00", "90.00"),
        ("LegalMonetaryTotal/cbc:TaxExclusiveAmount", "100.00", "90.00"),
        ("LegalMonetaryTotal/cbc:TaxInclusiveAmount", "121.00", "108.90"),
        ("LegalMonetaryTotal/cbc:PayableAmount", "121.00", "108.90"),
    ):
        nodo = raiz.find("cac:" + ruta, raiz.nsmap)
        assert nodo.text == antes and nodo.get("currencyID") == "EUR"
        nodo.text = despues
    return etree.tostring(raiz)


def muestras():
    return {
        "original": EJEMPLO.read_bytes(),
        "recalculado": recalculado(),
        "extranjero": ubl(EXTRANJERO, numero="DE-1"),
        "desconocido": ubl(SIN_PAIS, numero="XX-1"),
    }


# La nota se conserva incluso si el cuadre es correcto.
NOTA = (FIRMA, "nota", "Firma electrónica",
        "firma electrónica avanzada, dentro o junto al envío", "(no viene dentro)", "RD 238/2026")
ERRORES = [
    ("BR-CO-10", "error", "Suma de importes de línea",
     "90,00 (suma de la única línea)", "100.00", "EN 16931"),
    ("BR-S-08", "error", "Base imponible de S (régimen general) al 21%",
     "90,00 (línea 1)", "100.00", "EN 16931"),
]


@pytest.mark.parametrize("caso,esperadas", [
    ("original", ERRORES + [NOTA]), ("recalculado", [NOTA]),
])
def test_piloto(caso, esperadas, esquemas_del_paquete):
    i = factura.validar(muestras()[caso], hoy=DIA, catalogo=Catalogo(esquemas_del_paquete))
    d = i.deteccion
    assert (d.familia, d.version, d.tipo_documento, d.codigo_tipo, d.perfil) == (
        "UBL", "2.1", "factura", "380", BASE)
    assert i.validado and i.conforme == (caso == "recalculado")
    assert [(x.codigo, x.gravedad, x.campo, x.esperado, x.encontrado, factura.origen(x))
            for x in i.incidencias] == esperadas
    assert i.cobertura.perfil_comun == BASE
    assert i.cobertura.detalle() == [
        "Esquema · ejecutada · UBL-Invoice-2.1.xsd · sin errores",
        "Contenido · ejecutada · 1.3.17 · " + ("sin errores" if i.conforme else "con errores"),
        "Perfil · no aplica · 1.3.17 · Solo reglas comunes",
        "Controles nacionales · ejecutada · RD 238/2026 · sin errores",
        "Firma integrada · no aplica · Sin firma incorporada",
        "Cadena · no aplica · Sin firma incorporada",
        "Revocación · no aplica · Sin firma incorporada",
    ]
    assert factura.alcance_de_factura(i) == {
        "formato": "UBL 2.1", "declarado": "EN 16931", "perfil": BASE,
        "comprobaciones": "Comprobaciones de EN 16931 y control del código único del RD 238/2026",
        "version": "1.3.17", "sin_comprobar": "",
    }


@pytest.mark.parametrize("casos,expreso,esperadas,estado", [
    (["original"], False, [["BR-CO-10", "BR-S-08", FIRMA]], 1),
    (["recalculado"], False, [[FIRMA]], 0),
    (["extranjero"], False, [[]], 0),
    (["extranjero"], True, [["CU-01", FIRMA]], 1),
    (["desconocido"], False, [["BR-09", "BR-11", "BR-CO-09"]], 1),
    (["original", "extranjero", "desconocido"], False,
     [["BR-CO-10", "BR-S-08", FIRMA], [], ["BR-09", "BR-11", "BR-CO-09"]], 1),
])
def test_contexto_y_consola(casos, expreso, esperadas, estado, tmp_path, capsys,
                           esquemas_del_paquete):
    datos = muestras()
    rutas = archivos(tmp_path, *(datos[k] for k in casos))
    lote = factura.validar_lote(rutas, hoy=DIA, controles_espanoles=expreso,
                                catalogo=Catalogo(esquemas_del_paquete))
    assert not lote.cruzadas
    for caso, (_, i), codigos in zip(casos, lote.informes, esperadas, strict=True):
        assert [x.codigo for x in i.errores + i.avisos + i.notas] == codigos
        nacional = i.cobertura.nacionales
        assert nacional.ejecutada == (FIRMA in codigos)
        if caso == "desconocido":
            assert "falta el país del emisor" in nacional.motivo
        if caso == "extranjero" and not expreso:
            assert nacional.motivo == "Controles españoles no seleccionados"
        if expreso:
            assert "petición expresa" in factura.alcance_de_factura(i)["comprobaciones"]
    opciones = ["--hoy", DIA.isoformat(), "--esquemas", str(esquemas_del_paquete)]
    if expreso:
        opciones.append("--controles-espanoles")
    assert consola.main([*opciones, *map(str, rutas)]) == estado
    salida = capsys.readouterr().out
    for grupo in esperadas:
        for codigo in grupo:
            assert codigo in salida
    assert (FIRMA in salida) == any(FIRMA in grupo for grupo in esperadas)


@pytest.mark.parametrize("caso", ["original", "recalculado"])
def test_mismos_hechos_en_dos_idiomas(caso, esquemas_del_paquete):
    informe = factura.validar(muestras()[caso], hoy=DIA, catalogo=Catalogo(esquemas_del_paquete))
    antes = [i.texto() for i in informe.incidencias]
    es = idiomas.vista_piloto(informe)
    en = idiomas.vista_piloto(informe, "en")
    assert es["resumen"] == informe.resumen()
    assert es["conforme"] == en["conforme"] == informe.conforme
    assert [c["texto"] for c in es["capas"]] == informe.cobertura.detalle()
    assert len(en["capas"]) == 7 and all(c["idioma"] == "en" for c in en["capas"])
    assert en["capas"][1]["texto"].startswith("Content · performed · 1.3.17")
    assert en["capas"][-1]["texto"] == "Revocation · not applicable · No embedded signature"
    for a, b in zip(es["incidencias"], en["incidencias"], strict=True):
        assert a["idioma"] == "es" and b["idioma"] == "en"
        for k in ("codigo", "gravedad", "norma", "datos"):
            assert a[k] == b[k]
        for k in ("mensaje", "campo", "esperado", "ayuda"):
            assert a[k] != b[k]
        assert b["codigo"] in en["diagnostico"]
    assert [i.texto() for i in informe.incidencias] == antes
    assert json.loads(json.dumps(en))["conforme"] == informe.conforme
    if caso == "original":
        suma, base, firma = en["incidencias"]
        assert suma["datos"] == dict(clave="BR-CO-10.suma", campo="BT-106", cantidad=1,
                                     calculado="90.00", declarado="100.00", literal="100.00", moneda="EUR")
        assert base["datos"]["campo"] == "BT-116"
        assert base["datos"]["tipo"] == "21"
        assert base["esperado"] == "90.00 (line 1)"
        assert firma["datos"]["clave"] == "FIRMA-POR-FUERA.ausente"


def test_literales_privados_y_precision(esquemas_del_paquete):
    xml = muestras()["original"].replace(b"<cbc:ID>1</cbc:ID>", b"<cbc:ID>privado-9</cbc:ID>")
    xml = xml.replace(b">100.00<", b">0100.00<")
    i = factura.validar(xml, hoy=DIA, catalogo=Catalogo(esquemas_del_paquete))
    vista = idiomas.vista_piloto(i, "en")
    for f in vista["incidencias"][:2]:
        assert f["datos"]["literal"] == "0100.00"
        assert f["encontrado"] == "100.00"
    assert "line privado-9" in vista["incidencias"][1]["esperado"]
    assert all(t not in vista["diagnostico"] for t in ("privado", "100.00", "90.00"))
    p = idiomas.SumaLineas(Decimal("9007199254740993.12"), Decimal("1.20"), 2, "1.20", "EUR")
    error = Incidencia("BR-CO-10", "error", **idiomas.para_incidencia(p))
    assert idiomas.presentar(error, "en").esperado == "9007199254740993.12 (sum of 2 lines)"
    with pytest.raises(FrozenInstanceError):
        p.cantidad = 1
    assert error == replace(error, parametros=None)
    assert hash(error) == hash(replace(error, parametros=None))
    assert repr(error) == repr(replace(error, parametros=None))


def test_falta_de_traduccion_y_contexto_añadido():
    i = factura.validar(muestras()["original"], hoy=DIA).errores[0]
    assert idiomas.presentar(i, "fr") == idiomas.presentar(i)
    for otro in (replace(i, campo="Factura 2 · " + i.campo), replace(i, parametros=None),
                 replace(i, codigo="BR-S-08"), replace(i, mensaje="Otra variante")):
        assert idiomas.presentar(otro, "en") == idiomas.presentar(otro)
    sin_pais = factura.validar(muestras()["desconocido"], hoy=DIA)
    vista = idiomas.vista_piloto(sin_pais, "en")
    assert vista["diagnostico"] is None
    assert vista["capas"][3]["idioma"] == "es"
    assert "only in Spanish" in vista["aviso_idioma"]
    assert "falta el país del emisor" in vista["capas"][3]["texto"]
    assert all(f["idioma"] == "es" for f in vista["incidencias"])


def test_ajustes_y_referencias_no_se_deducen_del_texto():
    p = idiomas.BaseGeneral(Decimal("20.50"), Decimal("21.00"), Decimal("6.50"),
                            (("BT-126", "cargo 3"), ("BG-20", "1"), ("BG-21", "2")),
                            "21.00", "EUR")
    i = Incidencia("BR-S-08", "error", **idiomas.para_incidencia(p))
    assert i.esperado == "20,50 (línea cargo 3, descuento 1, cargo 2)"
    en = idiomas.presentar(i, "en")
    assert en.esperado == "20.50 (line cargo 3, allowance 1, charge 2)"
    assert "6.5%" in en.campo


def test_importes_desmesurados_no_se_expanden_al_localizar():
    p = idiomas.SumaLineas(Decimal("90.00"), Decimal("1E-900000000"), 1, "1E-900000000", "EUR")
    i = Incidencia("BR-CO-10", "error", **idiomas.para_incidencia(p))
    assert idiomas.presentar(i, "en").idioma == "es"
    assert idiomas.datos_locales(p)["declarado"] == "1E-900000000"
