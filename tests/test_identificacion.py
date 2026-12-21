"""La lectura de entrada se comparte sin retener el árbol en los informes."""

from dataclasses import asdict
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest
from lxml import etree

from validador import codigo_unico, edifact, en16931, esquema, factura, formato
from validador import identificacion, solucion_publica


EJEMPLOS = Path(__file__).resolve().parents[1] / "ejemplos"
UBL = (EJEMPLOS / "caso-ubl-cuadre-corregido.xml").read_bytes()
CII = (EJEMPLOS / "cii-A-0001.xml").read_bytes()
EDI = b"UNH+1+INVOIC:D:96A:UN'BGM+380+1'FTX+DOC+++urn?:uno'UNT+4+1'"
ACUSE = (EJEMPLOS / "caso-acuse-anulacion-200.xml").read_bytes().split(b"?>", 1)[1]
SOAP = (b'<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"><s:Body>'
        + ACUSE + b"</s:Body></s:Envelope>")
FE = b"""<f:Facturae xmlns:f="http://www.facturae.es/Facturae/2009/v3.2/Facturae">
<FileHeader><SchemaVersion> 3.2.2 </SchemaVersion></FileHeader>
<Parties><SellerParty><Individual><AddressInSpain><CountryCode> esp </CountryCode>
</AddressInSpain></Individual></SellerParty></Parties>
<Invoices><Invoice><InvoiceHeader><InvoiceDocumentType>FC</InvoiceDocumentType>
<InvoiceClass>OO</InvoiceClass></InvoiceHeader></Invoice><Invoice><InvoiceHeader>
<InvoiceDocumentType>FC</InvoiceDocumentType><InvoiceClass>OR</InvoiceClass>
</InvoiceHeader></Invoice></Invoices></f:Facturae>"""


@pytest.mark.parametrize("validar", [
    formato.detectar, factura.validar, en16931.validar, esquema.validar,
    codigo_unico.extraer, codigo_unico.validar,
])
def test_una_lectura_en_cada_entrada(validar):
    with patch.object(etree, "fromstring", wraps=etree.fromstring) as abrir:
        validar(UBL.decode())
    assert [c.args[0] for c in abrir.call_args_list] == [UBL]


@pytest.mark.parametrize("datos", [
    UBL, CII, FE, b"<M_INVOIC/>", b"<otro/>", b"<roto",
    UBL.replace(b"</Invoice>", b"<!--Envelope--></Invoice>"),
], ids=["UBL", "CII", "FE", "EDI", "ajeno", "roto", "comentario"])
def test_una_lectura_por_archivo_tambien_en_lote(datos, tmp_path):
    ruta = tmp_path / "entrada.xml"
    ruta.write_bytes(datos)
    with patch.object(etree, "fromstring", wraps=etree.fromstring) as abrir:
        individual = factura.validar_archivo(ruta)
        lote = factura.validar_lote([ruta])
    assert [c.args[0] for c in abrir.call_args_list] == [datos, datos]
    assert individual == lote.informes[0][1]
    assert "VALIDADOR-SE-ATRAGANTA" not in {i.codigo for i in individual.incidencias}


def test_sobre_y_carga_se_leen_una_vez_cada_uno():
    carga, version = formato.sacar_del_sobre(SOAP)
    assert version and not formato.detectar(SOAP)
    with patch.object(etree, "fromstring", wraps=etree.fromstring) as abrir:
        informe = factura.validar(SOAP)
    assert [c.args[0] for c in abrir.call_args_list] == [SOAP, carga]
    assert informe.deteccion == formato.detectar(carga)
    ambiguo = SOAP.replace(ACUSE, ACUSE * 2)
    assert not factura.validar(ambiguo).deteccion


def test_una_particion_y_una_busqueda_de_tramos():
    with (patch.object(edifact, "partir", wraps=edifact.partir) as partir,
          patch.object(edifact, "_mensajes", wraps=edifact._mensajes) as tramos):
        informe = factura.validar(EDI)
    assert informe.deteccion.codigo_tipo == "380"
    assert partir.call_count == tramos.call_count == 1


def test_limite_antes_de_abrir(monkeypatch):
    monkeypatch.setattr(formato, "TAMANO_MAXIMO", 10)
    with patch.object(etree, "fromstring", side_effect=AssertionError):
        assert not factura.validar(SOAP).deteccion
        assert not factura.validar(b"").deteccion


def test_opcion_de_fecha_y_perfil_desconocido():
    datos = UBL.replace(b"2017</cbc:CustomizationID>", b"2017xyz</cbc:CustomizationID>")
    antes = factura.validar(datos, hoy=date(2026, 3, 1))
    despues = factura.validar(datos, hoy=date(2026, 12, 17))
    assert antes.deteccion == despues.deteccion
    assert antes.deteccion.perfil.endswith("2017xyz")
    assert "CU-06" in {i.codigo for i in antes.incidencias}
    assert "CU-06" not in {i.codigo for i in despues.incidencias}
    assert "identificacion" not in asdict(antes)


def test_declarado_no_se_confunde_con_supuestos_ni_con_el_proceso():
    datos = UBL.replace(b"<cbc:UBLVersionID>2.1</cbc:UBLVersionID>", b"")
    datos = datos.replace(b"urn:cen.eu:en16931:2017", b" urn:aeat.es:desconocido ")
    datos = datos.replace(b"</cbc:CustomizationID>", b"""</cbc:CustomizationID>
        <cbc:CustomizationID>otro</cbc:CustomizationID>
        <cbc:ProfileID> </cbc:ProfileID><cbc:ProfileID> proceso </cbc:ProfileID>""")
    lectura = formato.leer(datos.replace(b">ES<", b"> de <", 1))
    h = lectura.identificacion
    assert h.versiones == () and lectura.deteccion.version == "2.5"
    assert [v.original for v in h.especificaciones] == [" urn:aeat.es:desconocido ", "otro"]
    assert lectura.deteccion.perfil == "urn:aeat.es:desconocido"
    assert [v.normalizado for v in h.procesos] == [None, "proceso"]
    assert h.emisor[0].original == " de " and h.emisor[0].normalizado == "DE"
    assert h.receptor[0].normalizado == "ES"
    assert type(h.emisor[0].original) is str


def test_abono_con_codigo_discordante():
    datos = (UBL.replace(b"Invoice-2", b"CreditNote-2")
             .replace(b"<Invoice ", b"<CreditNote ").replace(b"</Invoice>", b"</CreditNote>")
             .replace(b"InvoiceTypeCode", b"CreditNoteTypeCode"))
    lectura = formato.leer(datos)
    assert lectura.deteccion.tipo_documento == "abono"
    assert lectura.identificacion.tipos[0].original == "380"
    assert lectura.identificacion.tipos[0].origen.endswith("}CreditNoteTypeCode")


def test_cii_con_proceso_y_sin_edicion_declarada():
    inicio = b"<rsm:ExchangedDocumentContext>"
    lectura = formato.leer(CII.replace(inicio, inicio + b"""
        <ram:BusinessProcessSpecifiedDocumentContextParameter><ram:ID> x </ram:ID>
        </ram:BusinessProcessSpecifiedDocumentContextParameter>"""))
    h = lectura.identificacion
    assert h.versiones == () and lectura.deteccion.version == "D16B"
    assert h.procesos[0].original == " x "
    assert h.especificaciones[0].original == "urn:cen.eu:en16931:2017"
    assert h.emisor[0].normalizado == h.receptor[0].normalizado == "ES"


def test_facturae_envuelta_con_varias_facturas():
    datos = b'<Signature xmlns="http://www.w3.org/2000/09/xmldsig#">' + FE + b"</Signature>"
    lectura = formato.leer(datos)
    h = lectura.identificacion
    assert lectura.raiz.tag.endswith("}Signature") and lectura.deteccion.firmado
    assert h.raiz.endswith("3.2/Facturae}Facturae")
    assert h.versiones[0].original == " 3.2.2 " and lectura.deteccion.version == "3.2.2"
    assert [(c.factura, c.clases[0].original) for c in h.cabeceras] == [(1, "OO"), (2, "OR")]
    assert lectura.deteccion.codigo_tipo is None
    assert h.emisor[0].normalizado == "ES" and h.receptor == ()
    assert h.especificaciones is h.procesos is None


def test_edifact_conserva_componentes_y_solo_el_primer_mensaje():
    datos = EDI.replace(b"urn?:uno", b"urn?:uno::tres") + EDI.replace(b"uno", b"otro")
    lectura = formato.leer(datos)
    _, incidencias = edifact.completar(datos, lectura)
    h = lectura.identificacion
    assert incidencias and h.raiz is None
    assert [d.original for d in h.especificaciones] == ["urn:uno", "", "tres"]
    assert h.versiones[0].original == "96A" and h.versiones_mensaje[0].original == "D"
    assert h.mensajes[0].original == "INVOIC" and h.tipos[0].original == "380"
    assert lectura.deteccion.perfil is None
    xml = formato.leer(etree.tostring(lectura.raiz))
    assert xml.identificacion.raiz == "M_INVOIC"
    assert xml.identificacion.especificaciones[0].original == "urn:uno"


def test_una_linea_edifact_no_declara_el_perfil_ni_el_emisor_del_documento():
    datos = (b"UNH+1+INVOIC:D:96A:UN'BGM+380+1'NAD+BY++++++++DE'"
             b"LIN+1'FTX+DOC+++linea'NAD+SE++++++++FR'UNT+7+1'")
    lectura = formato.leer(datos)
    raiz, _ = edifact.completar(datos, lectura)
    xml = formato.leer(etree.tostring(raiz))
    for h in (lectura.identificacion, xml.identificacion):
        assert h.emisor == ()
        assert h.especificaciones == ()
        assert h.receptor[0].original == "DE"
    # La señal histórica de la detección XML sigue separada de los hechos.
    assert xml.deteccion.perfil == "linea"


def test_la_solucion_publica_conserva_el_primer_proceso_no_vacio():
    datos = UBL.replace(b"urn:cen.eu:en16931:2017", solucion_publica.ESPECIFICACION.encode())
    fin = b"</cbc:CustomizationID>"
    datos = datos.replace(fin, fin + b"<cbc:ProfileID/><cbc:ProfileID>otro</cbc:ProfileID>")
    lectura = formato.leer(datos)
    args = lectura.raiz, lectura.deteccion
    anteriores = solucion_publica.reglas(*args)
    assert any(i.encontrado == "otro" for i in anteriores)
    assert solucion_publica.reglas(*args, lectura.identificacion) == anteriores


def test_identificacion_unica_y_aislada_en_lote(tmp_path, monkeypatch):
    rutas = []
    for i, datos in enumerate((UBL, b"<roto", CII, FE, EDI, UBL.replace(b">ES<", b">DE<"))):
        ruta = tmp_path / str(i)
        ruta.write_bytes(datos)
        rutas.append(ruta)
    individuales = [factura.validar_archivo(p) for p in rutas]
    lectores = {}
    for nombre in ("ubl", "cii", "facturae", "edifact_plano"):
        lector = getattr(identificacion, nombre)
        lectores[nombre] = []

        def registrar(*args, funcion=lector, lecturas=lectores[nombre]):
            resultado = funcion(*args)
            lecturas.append(resultado)
            return resultado

        monkeypatch.setattr(identificacion, nombre, registrar)
    lote = factura.validar_lote(rutas)
    assert [i for _, i in lote.informes] == individuales
    assert {n: len(v) for n, v in lectores.items()} == {
        "ubl": 2, "cii": 1, "facturae": 1, "edifact_plano": 1,
    }
    assert [h.emisor[0].normalizado for h in lectores["ubl"]] == ["ES", "DE"]
