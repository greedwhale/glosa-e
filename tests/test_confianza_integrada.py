"""La cobertura debe reaccionar al retirar las pruebas de confianza."""
from datetime import timedelta

from tests.test_revocacion import DESPUES, HOY, factura_de_la_cadena, intermedia, lista
from validador import cadena, factura, revocacion


def test_integridad_cadena_y_revocacion_independientes(tmp_path):
    datos = factura_de_la_cadena(tmp_path).read_bytes()
    anclas = tmp_path / "autoridades"
    anclas.mkdir()
    listas = tmp_path / "listas"
    listas.mkdir()
    ancla = anclas / "intermedia.cer"
    ancla.write_bytes(intermedia())
    crl = listas / "estado.crl"

    def medir(xml, dias=0):
        informe = factura.validar(
            xml, hoy=(HOY + timedelta(days=dias)).date(),
            almacen=cadena.Almacen(anclas), listas=revocacion.AlmacenDeListas(listas),
        )
        return informe.cobertura

    # Una lista aún vigente pero emitida antes de firmar no cubre esa firma.
    crl.write_bytes(lista())
    anterior = medir(datos)
    assert "REVOCACION-SIN-COMPROBAR" in anterior.revocacion.codigos
    crl.write_bytes(lista(desde=DESPUES, hasta=HOY + timedelta(days=1)))
    vigente = medir(datos)
    vencida = medir(datos, 3)
    alterada = datos.replace(b"<InvoiceTotal>121.00", b"<InvoiceTotal>999.00")
    assert alterada != datos
    rota = medir(alterada)
    ancla.unlink()
    sin = medir(datos)
    assert vigente.firma == vencida.firma == sin.firma
    assert vigente.cadena == vencida.cadena
    assert "CONFIANZA-ANCLA" in vigente.cadena.codigos
    assert "CONFIANZA-REVOCACION" in vigente.revocacion.codigos
    assert "REVOCACION-LISTA-VIEJA" in vencida.revocacion.codigos
    assert vigente.revocacion.estado == "ejecutada"
    assert anterior.revocacion.estado == vencida.revocacion.estado == "parcial"
    assert "FIRMA-ALTERADA" in rota.firma.codigos
    assert rota.firma.resultado == "con errores"
    assert rota.cadena.estado == rota.revocacion.estado == "omitida"
    assert sin.cadena.estado == sin.revocacion.estado == "omitida"
    assert sin.cadena.motivo == "CADENA-SIN-ANCLAS"
