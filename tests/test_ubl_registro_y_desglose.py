"""Caracterización de la referencia actual con una factura sintética de categoría O."""

import pytest
from lxml import etree

from tests.test_solucion_publica import CON_EL_COMPRADOR_EN_BT47, _sin_cuota
from validador import factura


@pytest.mark.parametrize("registros", [(), (0,), (1,), (0, 1)],
                         ids=["solo-fiscal", "vendedor", "comprador", "ambos"])
@pytest.mark.parametrize("neto", ["100.00", "100.000000"])
@pytest.mark.parametrize("tipo", [None, "0"], ids=["omitido", "cero"])
def test_fc_registro_precision_y_tipo_no_se_enmascaran(registros, neto, tipo):
    # El cero caracteriza BT-119 en el perfil actual, sin prescribirlo al emisor.
    xml = _sin_cuota(CON_EL_COMPRADOR_EN_BT47, "O", None, tipo, "VATEX-EU-O")
    raiz = etree.fromstring(xml.encode())
    for indice, parte in enumerate(("AccountingSupplierParty", "AccountingCustomerParty")):
        sujeto = raiz.find(f"{{*}}{parte}/{{*}}Party")
        fiscal = sujeto.find("{*}PartyTaxScheme/{*}CompanyID")
        assert fiscal.get("schemeID") == "FC"
        registro = sujeto.find("{*}PartyLegalEntity")
        legal = registro.find("{*}CompanyID")
        if legal is None:
            legal = etree.SubElement(registro, fiscal.tag)
            legal.text = fiscal.text
        assert "schemeID" not in legal.attrib
        if indice in registros:
            legal.set("schemeID", "FC")

    linea = raiz.find("{*}InvoiceLine")
    linea.find("{*}LineExtensionAmount").text = neto
    # La precisión del precio unitario no debe disparar la regla del neto.
    linea.find("{*}Price/{*}PriceAmount").text = "100.000000"
    informe = factura.validar(etree.tostring(raiz), controles_espanoles=True)
    esperados = []
    if registros:
        esperados.append("BR-CL-11")  # Glosa-e agrupa el mismo código de esquema.
    if neto == "100.000000":
        esperados.append("BR-DEC-23")
    if tipo is None:
        esperados.append("SPFE-TIPO-DE-IVA")
    assert sorted(i.codigo for i in informe.errores) == sorted(esperados)
