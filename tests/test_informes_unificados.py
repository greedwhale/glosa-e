"""La cobertura de la vista filtrada y el recuento procede del mismo registro."""
import json
from dataclasses import replace

import pytest

from validador import cadena, factura
from test_alcance_territorial import FILTROS, HOY, PEPPOL, archivos, ejecutar, ubl
from test_lo_que_ensena_la_pagina import la_pagina
from test_mensajes import BUENO, mensaje
from test_revocacion import factura_de_la_cadena, intermedia
from test_solucion_publica import DEL_BOE


LIMITE = "Reglas del perfil sin comprobar (PERFIL-NO-MEDIDO)"
PRIVADO = "urn:cen.eu:en16931:2017#compliant#urn:proyecto-privado:7"


def mixto():
    return [ubl(numero="F-1"), ubl(numero="F-2", perfil=PEPPOL),
            b"<Invoice", ubl(numero="F-4", perfil=PRIVADO), b"<pedido/>"]


@pytest.mark.parametrize("filtros", FILTROS)
def test_limites_por_archivo_y_recuento_sin_identificadores(tmp_path, capsys, filtros):
    rutas = archivos(tmp_path, *mixto())
    codigo, salida = ejecutar(rutas, filtros, capsys)
    assert codigo == 1
    if "--recuento" in filtros:
        assert LIMITE + " en 2 archivos." in salida
        assert "2 archivos sin comprobar" in salida
        assert "Perfil · no aplica 1, omitida 4" in salida
        assert all(dato not in salida for dato in (PRIVADO, PEPPOL, "proyecto-privado", "prueba-"))
    else:
        for n, ruta in enumerate(rutas):
            bloque = salida.split(str(ruta), 1)[1].split("\n\n", 1)[0]
            assert (LIMITE in bloque) == (n in (1, 3))
            assert ("Archivo sin comprobar." in bloque) == (n in (2, 4))
            if n in (0, 1, 3):
                assert "Contenido · ejecutada · 1.3.17" in bloque
    if "--solo-errores" in filtros:
        assert "NOTA " not in salida and "AVISO " not in salida


def test_la_pagina_y_la_consola_comparten_el_limite_y_las_cuentas(la_pagina, capsys):
    datos = json.loads(la_pagina({f"privado-{n}.xml": d for n, d in enumerate(mixto())}))
    espacio = la_pagina.espacio
    lote = espacio["_lote"]
    assert datos["resumen_recuento"]["limites"] == [LIMITE + " en 2 archivos."]
    assert len(datos["resumen_recuento"]["cobertura"]) == 7
    for n, (doc, (ruta, informe)) in enumerate(zip(datos["documentos"], lote.informes, strict=True)):
        assert doc["limite_perfil"] == (LIMITE if n in (1, 3) else "")
        assert doc["validado"] == (n not in (2, 4))
        assert all(fila in informe.detalle() and fila in lote.detalle() for fila in doc["cobertura"])
    rutas = [ruta for ruta, _ in lote.informes]
    for opciones in (("--recuento",), ("--solo-errores", "--recuento")):
        codigo, texto = ejecutar(rutas, opciones, capsys)
        assert codigo == 1
        if "--solo-errores" not in opciones:
            assert texto.strip() == datos["recuento"].strip()
        for linea in datos["resumen_recuento"]["limites"] + datos["resumen_recuento"]["cobertura"]:
            assert linea in texto
        assert "privado-" not in texto and PRIVADO not in texto and PEPPOL not in texto


def test_no_confundir_perfil_parcial_con_perfil_omitido():
    informe = factura.validar(DEL_BOE)
    vista = replace(informe, incidencias=informe.errores)
    assert vista.limite_perfil == "Comprobación parcial del anexo I (SPFE-ALCANCE)"
    assert vista.limite_perfil in vista.detalle()
    assert "PERFIL-NO-MEDIDO" not in vista.detalle()


def test_contenido_y_firma_conservan_el_alcance_despues_de_filtrar(tmp_path):
    lote = factura.validar_lote(archivos(tmp_path, ubl(), ubl(numero="F-2", perfil=PEPPOL)))
    vista = replace(lote, informes=[(p, replace(i, incidencias=i.errores)) for p, i in lote.informes])
    assert vista.alcance() == lote.alcance()
    assert vista.partes() == lote.partes()
    assert "reglas del perfil en 1 archivo" in vista.alcance()
    assert "Sin firma integrada" == vista.partes()[-1].resultado


def test_filtrar_no_borra_cadena_revocacion_anexo_ni_mensajes(tmp_path):
    firmada = factura_de_la_cadena(tmp_path)
    (tmp_path/"ca.cer").write_bytes(intermedia())
    rutas = archivos(tmp_path, DEL_BOE.encode(), mensaje(next(iter(BUENO))).encode())
    lote = factura.validar_lote([firmada, *rutas], almacen=cadena.Almacen(tmp_path), hoy=HOY)
    vista = replace(lote, informes=[(p, replace(i, incidencias=i.errores)) for p, i in lote.informes])
    assert vista.con_cadena_que_llega == lote.con_cadena_que_llega == 1
    assert vista.con_revocacion_sin_contestar == lote.con_revocacion_sin_contestar == 1
    alcance = vista.alcance(anclas=True)
    assert alcance == lote.alcance(anclas=True)
    assert "SPFE-MENSAJE-ALCANCE" in alcance and "SPFE-ALCANCE" in alcance
    assert "que no lo hayan anulado" not in alcance
