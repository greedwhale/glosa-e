"""La evidencia por archivo sobrevive a la poda y a los filtros de la consola."""
from base64 import b64encode
from dataclasses import FrozenInstanceError, replace

import pytest
from lxml import etree

from validador import cadena, cobertura, factura, formato, revocacion
from validador.esquema import Catalogo
from validador.incidencias import AVISO, ERROR, NOTA, Incidencia
from test_alcance_territorial import (
    BASE, EXTRANJERO, FILTROS, OTRO, PEPPOL, SIN_PAIS, archivos, ejecutar, ubl,
)
import test_esquema as xsd
from test_esquema import catalogo
from test_firma import falsificada
from test_identificacion import ACUSE, CII, EDI, FE
from test_revocacion import DESPUES, HOY, RAIZ, factura_de_la_cadena, hoja, intermedia, lista, raiz
from test_solucion_publica import DEL_BOE


def test_el_limite_no_oculta_la_gravedad_ni_guarda_valores_privados():
    nota = Incidencia("SPFE-ALCANCE", NOTA, "SECRETO")
    aviso = Incidencia("SPFE-SINTAXIS", AVISO, "SECRETO")
    error = Incidencia("SPFE-ESPECIFICACION", ERROR, "SECRETO", encontrado="SECRETO")
    assert cobertura.registrar([nota]).resultado == "sin errores"
    assert cobertura.registrar([nota, aviso]).resultado == "con avisos"
    parcial = cobertura.registrar([aviso, error, nota, error], limite="Anexo parcial")
    assert parcial.estado == "parcial" and parcial.resultado == "con errores"
    assert parcial.codigos == (aviso.codigo, error.codigo, nota.codigo)
    assert "SECRETO" not in repr(parcial)


@pytest.mark.parametrize("filtros", FILTROS)
def test_la_consola_filtra_una_vista_sin_perder_pruebas(tmp_path, capsys, monkeypatch, filtros):
    rutas = archivos(tmp_path, *(ubl(numero=str(n), perfil=p)
                                 for n, p in enumerate((BASE, PEPPOL, OTRO), 1)))
    lote = factura.validar_lote(rutas)
    inicial = [tuple(i.incidencias) for _, i in lote.informes]
    monkeypatch.setattr(factura, "validar_lote", lambda *args, **kw: lote)
    ejecutar(rutas, filtros, capsys)
    assert inicial == [tuple(i.incidencias) for _, i in lote.informes]
    for n, (_, informe) in enumerate(lote.informes):
        vista = replace(informe, incidencias=informe.errores)
        assert vista.cobertura is informe.cobertura
        assert factura.alcance_de_factura(vista) == factura.alcance_de_factura(informe)
        assert ("PERFIL-NO-MEDIDO" in vista.cobertura.perfil.codigos) == (n != 0)
        assert vista.cobertura.perfil.estado == ("omitida" if n else "no aplica")


def test_sin_incidencias_no_equivale_a_sin_comprobar(catalogo, tmp_path):
    bien = factura.validar(xsd.CORRECTA, catalogo=catalogo).cobertura.esquema
    assert bien.ejecutada and bien.resultado == "sin errores" and not bien.codigos
    assert bien.version == "UBL-Invoice-2.1.xsd"
    assert factura.validar(xsd.CORRECTA, catalogo=catalogo).cobertura.esquemas_aplicados == (
        ("UBL-Invoice-2.1.xsd", True),)
    with pytest.raises(FrozenInstanceError):
        bien.version = "otra"
    vacio = factura.validar(ubl(), catalogo=Catalogo(tmp_path/"vacio")).cobertura
    assert not vacio.esquema.ejecutada and vacio.esquema.resultado is None
    assert vacio.esquema.motivo == "XSD-SIN-ESQUEMA"
    assert vacio.contenido.resultado == "sin errores" and not vacio.contenido.codigos
    assert vacio.nacionales.ejecutada and vacio.firma.estado == "no aplica"


def test_el_esquema_roto_no_es_un_incumplimiento_del_documento(tmp_path):
    (tmp_path/"UBL-Invoice-2.1.xsd").write_text("<roto/>")
    c = factura.validar(ubl(), catalogo=Catalogo(tmp_path)).cobertura
    assert c.esquema.estado == "fallo técnico"
    assert c.esquema.resultado is None and c.contenido.ejecutada


def test_entidades_impiden_el_xsd_aunque_este_instalado(catalogo):
    c = factura.validar(xsd.TestUnDocumentoConEntidades.CON_ENTIDAD, catalogo=catalogo).cobertura
    assert c.esquema.motivo == "XML-ENTIDADES" and not c.esquema.ejecutada
    assert factura.validar(ubl(), catalogo=catalogo).cobertura.esquema.resultado == "con errores"


@pytest.mark.parametrize("datos", [CII, EDI, FE, ACUSE, ubl(perfil=BASE[:-4] + "2026")])
def test_la_version_pertenece_a_lo_ejecutado(datos):
    c = factura.validar(datos).cobertura
    assert c.contenido.ejecutada
    if datos == EDI:
        assert c.esquema.estado == "no aplica"
    if datos == ACUSE:
        assert c.contenido.estado == "parcial" and not c.nacionales.ejecutada
    elif datos == FE:
        assert c.contenido.version != "1.3.17"
    else:
        assert c.contenido.version == "1.3.17"


def test_el_resultado_sustituido_no_reaparece_como_error():
    informe = factura.validar(DEL_BOE)
    c = informe.cobertura
    assert c.sustituciones == (("BR-CO-16", "SPFE-TOTAL-A-PAGAR", "nota"),)
    assert c.perfil.estado == "parcial" and c.perfil.version == "1.0.0"
    assert "BR-CO-16" not in c.contenido.codigos
    assert factura.alcance_de_factura(replace(informe, incidencias=[])) == factura.alcance_de_factura(informe)


@pytest.mark.parametrize("partes", [EXTRANJERO, SIN_PAIS])
def test_ambito_y_peticion_sin_datos_privados(partes):
    datos = ubl(partes, numero="SECRETO", perfil=OTRO)
    c = factura.validar(datos).cobertura
    assert c.nacionales.estado == "omitida" and c.nacionales.motivo
    assert c.contenido.ejecutada
    assert all(valor not in repr(c) for valor in ("SECRETO", OTRO, partes[-1]))
    assert factura.validar(datos, controles_espanoles=True).cobertura.nacionales.ejecutada


def test_un_fallo_no_se_hereda_en_lote(tmp_path, monkeypatch):
    rutas = archivos(tmp_path, b"<pedido/>", ubl(), ubl())
    real = factura._reglas
    llamadas = iter([True, False])

    def fallar_una_vez(*args, **kwargs):
        if next(llamadas):
            raise RuntimeError("SECRETO")
        return real(*args, **kwargs)

    monkeypatch.setattr(factura, "_reglas", fallar_una_vez)
    lote = factura.validar_lote([tmp_path/"ausente", *rutas])
    assert [i.cobertura.contenido.estado for _, i in lote.informes] == [
        "fallo técnico", "omitida", "fallo técnico", "ejecutada"]
    assert "SECRETO" not in repr(lote.informes[2][1].cobertura)


def test_la_firma_no_acredita_por_si_sola_la_cadena(tmp_path):
    incierta = factura.validar(falsificada()).cobertura
    assert incierta.firma.estado == "parcial" and not incierta.cadena.ejecutada
    datos = factura_de_la_cadena(tmp_path).read_bytes()
    c = factura.validar(datos, almacen=cadena.Almacen(tmp_path)).cobertura
    assert c.firma.ejecutada and c.cadena.motivo == "CADENA-SIN-ANCLAS"
    assert not c.revocacion.ejecutada
    (tmp_path/"hoja.cer").write_bytes(hoja())
    c = factura.validar(datos, almacen=cadena.Almacen(tmp_path)).cobertura
    assert c.cadena.ejecutada and c.revocacion.estado == "no aplica"
    rota = factura.validar(datos.replace(b"121.00", b"122.00"))
    assert rota.firma == formato.FIRMA_ROTA
    assert rota.cobertura.firma.resultado == "con errores"
    assert not rota.cobertura.cadena.ejecutada


def test_el_diagnostico_con_un_xsd_posterior_no_borra_el_fallo(catalogo):
    principal = catalogo.carpeta/"ubl"/"maindoc"/"UBL-Invoice-2.1.xsd"
    principal.rename(principal.with_name("UBL-Invoice-2.5.xsd"))
    principal.write_text(xsd.PRINCIPAL.replace('name="Invoice"', 'name="Otra"'), encoding="utf-8")
    # El esquema de juguete no declara UBLVersionID. La detección ya usa
    # 2.1 por defecto, de modo que basta la muestra original.
    c = factura.validar(xsd.CORRECTA, catalogo=catalogo).cobertura
    assert c.esquemas_aplicados == (("UBL-Invoice-2.1.xsd", False), ("UBL-Invoice-2.5.xsd", True))
    assert c.esquema.resultado == "con errores" and c.esquema.version == "UBL-Invoice-2.1.xsd"


def test_version_disponible_distinta_de_la_declarada(catalogo):
    principal = catalogo.carpeta/"ubl"/"maindoc"/"UBL-Invoice-2.1.xsd"
    principal.rename(principal.with_name("UBL-Invoice-2.5.xsd"))
    informe = factura.validar(xsd.CORRECTA, catalogo=catalogo)
    assert informe.deteccion.version == "2.1"
    assert informe.cobertura.esquema.version == "UBL-Invoice-2.5.xsd"
    assert informe.cobertura.esquemas_aplicados == (("UBL-Invoice-2.5.xsd", True),)


@pytest.mark.parametrize("cantidad", [0, 1, 2])
def test_revocacion_incluso_si_solo_falta_el_intermedio(tmp_path, cantidad):
    ruta = factura_de_la_cadena(tmp_path)
    (tmp_path/"raiz.cer").write_bytes(raiz())
    # Si instalamos la intermedia como ancla, la cadena termina en ella
    # y nunca se comprueba la revocación de la propia intermedia.
    xml = etree.parse(str(ruta))
    cert, = xml.xpath("//*[local-name()='X509Certificate']")
    etree.SubElement(cert.getparent(), cert.tag).text = b64encode(intermedia()).decode()
    xml.write(str(ruta), encoding="utf-8")
    if cantidad:
        (tmp_path/"hoja.crl").write_bytes(lista(desde=DESPUES))
    if cantidad == 2:
        (tmp_path/"ca.crl").write_bytes(lista(emisor="Raiz de pruebas", clave_emisor=RAIZ, desde=DESPUES))
    c = factura.validar_archivo(ruta, almacen=cadena.Almacen(tmp_path), hoy=HOY.date(),
                                listas=revocacion.AlmacenDeListas(tmp_path)).cobertura
    assert c.cadena.ejecutada
    assert c.revocacion.estado == ("ejecutada" if cantidad == 2 else "parcial")
    assert ("CONFIANZA-REVOCACION" in c.revocacion.codigos) == bool(cantidad)
