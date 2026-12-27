# -*- coding: utf-8 -*-
"""Lo que dice cada ejemplo publicado, fijado.

Por qué existe
--------------
Los diez ficheros de `ejemplos/` **viajan dentro del sitio publicado**: quien
abre glosa-e.com y pulsa «probar con un ejemplo» abre uno de estos. Son la
primera y muchas veces la única cosa que ve alguien que está decidiendo si
fiarse.

En septiembre de 2026 ocho de los diez estaban mal —sin cantidad, sin unidad y
sin precio en sus líneas— y llevaban así lo bastante como para desplegarse dos
veces. No lo cazó nada, y el motivo es simple: **solo se comprobaban los que
rompían alguna prueba**. `f-0002.xml`, `f-0002-bis.xml` y `f-0006.xml` no
aparecían en ninguna, así que podían decir cualquier cosa.

Lo que se fija aquí no es que pasen, sino **qué dice cada uno**. Un ejemplo
roto a propósito tiene que seguir roto por lo mismo que antes; si un día
adelgaza sus quejas o le salen otras, eso es una noticia, tanto si el
resultado es mejor como si es peor.

La tabla se lee en los dos sentidos: si aparece un ejemplo nuevo sin declarar,
esto se pone en rojo; si desaparece uno declarado, también.

Sin esquemas ni anclas, como toda la suite
------------------------------------------
`conftest.py` apunta el catálogo de esquemas y el almacén de anclas a carpetas
que no existen, y por buenas razones que están escritas allí. Eso vale también
aquí, y tiene dos consecuencias que conviene saber leyendo la tabla. **Los
códigos `XSD-*` no salen**: sobre el sitio publicado, que sí lleva los
esquemas del paquete, los tres ficheros EDIFACT añaden un `XSD-NO-APLICA` que
aquí no está.
Y **`fe-0001.xml` dice `CADENA-SIN-ANCLAS`**: con las anclas del paquete dice
`CADENA-DESCONOCIDA`, porque su certificado es de juguete. Eso lo fija
`test_cadena.py` con un almacén propio, que no depende de lo que tenga
instalado quien corra la suite.

No es un hueco disimulado: lo que estas pruebas fijan son las reglas de
negocio, el IVA y la sintaxis, que es donde estaban los ocho ejemplos rotos.
De la parte con esquemas se encarga el banco, en `/banco` y en
`test_banco.py`.
"""
from __future__ import annotations

import datetime
import pathlib

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
EJEMPLOS = RAIZ / "ejemplos"

# La fecha con la que se validan, y no `date.today()`: los certificados de las
# firmas caducan, y una prueba que depende del día en que se corra falla sola
# un martes cualquiera sin que nadie haya tocado nada.
HOY = datetime.date(2026, 9, 20)

# fichero -> (conforme, los códigos que saca)
#
# `fe-0001.xml` sale conforme **con once incidencias**, y no es
# contradictorio: nueve son NOTA -tres del binding de Facturae diciendo lo que
# esa sintaxis no tiene dónde escribir, y cinco de lo que le pasaría al
# copiarse a la solución pública- y dos son AVISO de una firma de juguete.
# Ninguna es ERROR, y `conforme` mira los errores.
#
# Los demás, que son UBL, CII y EDIFACT españoles sin firma dentro, sacan
# desde el 21-10-2026 la NOTA del art. 7.3 del RD 238/2026, `FIRMA-POR-FUERA`:
# si la factura se emite por una plataforma privada tiene que ir firmada, y
# desde el fichero no se sabe si la firma viaja aparte. No cambia ningún
# `conforme`, porque es una nota.
ESPERADO: dict[str, tuple[bool, tuple[str, ...]]] = {
    "caso-acuse-anulacion-200.xml": (True, ("SPFE-ACUSE-ACEPTADA", "SPFE-ACUSE-ALCANCE",
                                           "SPFE-ACUSE-RESULTADO")),
    "caso-copia-ubl-fecha-cambiada.xml": (True, ("FIRMA-POR-FUERA",)),
    "caso-ubl-cuadre-corregido.xml": (True, ("FIRMA-POR-FUERA",)),
    # Ambas partes están en Grecia. El control español de firma queda fuera.
    "caso-ubl-prefijo-el.xml": (True, ("IVA-PREFIJO-EL",)),
    "caso-ubl-vatex-es.xml": (True, ("FIRMA-POR-FUERA", "IVA-VATEX-ES")),
    "caso-ubl-cuadre-error.xml": (False, ("BR-CO-10", "FIRMA-POR-FUERA", "IVA-BASE-TOLERADA")),
    "cii-A-0001.xml": (False, ("BR-S-08", "FIRMA-POR-FUERA",
                                "IVA-TIPO-SIN-DESGLOSE")),
    "edi-0001.edi": (True, ("FIRMA-POR-FUERA",)),
    "edi-0002-cortado.edi": (False, ("EDI-MENSAJE-DESCONTADO",
                                     "FIRMA-POR-FUERA",
                                     "IVA-AJUSTES-SIN-DETALLAR")),
    "edi-0003-una-de-cinco.edi": (True, ("EDI-UNA-DE-CINCO", "FIRMA-POR-FUERA")),
    "f-0001.xml": (True, ("FIRMA-POR-FUERA",)),
    "f-0002.xml": (True, ("FIRMA-POR-FUERA",)),
    "f-0002-bis.xml": (True, ("FIRMA-POR-FUERA",)),
    "f-0006.xml": (False, ("BR-CO-10", "BR-S-08", "FIRMA-POR-FUERA")),
    # BR-21 es la cuarta nota del binding: Facturae no tiene identificador de
    # linea (BT-126), asi que la regla no se puede comprobar y se dice.
    # `IVA-CATEGORIA-SIN-MAPA` ya no sale: desde que la categoria se deduce
    # del `TaxTypeCode` y del tipo, esta factura va a S al 21% y las BR-S-*
    # corren de verdad sobre ella.
    # Las cinco `COPIA-*` salen de la tabla de correspondencia: este ejemplo
    # lleva serie -«FE» y «0001», que en la copia son un solo campo-, idioma,
    # que en la copia no tiene dónde ir, una línea con la unidad `01` -que es
    # de la lista de Facturae y en la copia se escribe `C62`-, una
    # transferencia, el `04` de Facturae, que en la lista europea no es una
    # transferencia sino la reversión de un adeudo, y la moneda del IVA, que
    # el esquema obliga a escribir y la copia no debería llevar porque repite
    # la de la factura.
    "fe-0001.xml": (True, ("BR-01", "BR-14", "BR-21", "CADENA-SIN-ANCLAS",
                           "COPIA-LINEA-UNIDAD", "COPIA-MONEDA-DEL-IVA",
                           "COPIA-PAGO-MEDIO", "COPIA-SERIE",
                           "COPIA-SIN-SITIO", "FIRMA-DEBIL", "SELLO-FALTA")),
    "r-0001.xml": (True, ("FIRMA-POR-FUERA",)),
}


def test_la_tabla_cubre_la_carpeta_entera():
    """Ni de más ni de menos: un ejemplo sin declarar es uno que nadie mira."""
    hay = {f.name for f in EJEMPLOS.iterdir() if f.is_file()}
    faltan = sorted(hay - set(ESPERADO))
    sobran = sorted(set(ESPERADO) - hay)
    assert not faltan, (
        f"estos ejemplos no están declarados aquí: {', '.join(faltan)}. Van "
        "dentro del sitio publicado, así que hay que decir qué se espera de "
        "ellos."
    )
    assert not sobran, (
        f"estos ejemplos están declarados y ya no existen: {', '.join(sobran)}."
    )


@pytest.mark.parametrize("nombre", sorted(ESPERADO))
def test_cada_ejemplo_dice_lo_que_tiene_que_decir(nombre, esquemas_del_paquete):
    from validador import factura
    from validador.esquema import Catalogo

    conforme, codigos = ESPERADO[nombre]
    catalogo = Catalogo(esquemas_del_paquete) if nombre.startswith("caso-") else None
    informe = factura.validar_archivo(str(EJEMPLOS / nombre), hoy=HOY, catalogo=catalogo)
    assert informe.validado, (
        f"{nombre} no se ha llegado a mirar. Sobre un fichero que no se mira, "
        "`conforme` contesta que sí porque no hay errores, así que sin esta "
        "línea la prueba saldría verde con la carpeta vacía."
    )
    salen = tuple(sorted({i.codigo for i in (informe.incidencias or [])}))
    assert salen == codigos, (
        f"{nombre} saca {salen} y se esperaba {codigos}.\n"
        + informe.detalle()
    )
    assert informe.conforme is conforme, (
        f"{nombre}: conforme={informe.conforme}, se esperaba {conforme}.\n"
        + informe.detalle()
    )


def test_el_ejemplo_estatico_del_banco_coincide_con_el_xml():
    from lxml import etree, html
    from validador import factura

    xml = EJEMPLOS / "f-0006.xml"
    raiz = etree.parse(str(xml))
    ns = raiz.getroot().nsmap
    prefijos = {k: v for k, v in ns.items() if k}
    assert raiz.xpath("/*/cac:InvoiceLine/cbc:LineExtensionAmount/text()", namespaces=prefijos) == ["90.00"]
    assert raiz.xpath("/*/cac:LegalMonetaryTotal/cbc:LineExtensionAmount/text()", namespaces=prefijos) == ["100.00"]
    assert raiz.xpath("//cac:TaxSubtotal/cbc:TaxableAmount/text()", namespaces=prefijos) == ["100.00"]
    assert raiz.xpath("//cac:TaxSubtotal/cac:TaxCategory/cbc:Percent/text()", namespaces=prefijos) == ["21"]
    caso, = html.parse("web/banco.html", html.HTMLParser(encoding="utf-8")).xpath('//*[@id="ejemplo-cuadre"]')
    for dato in ("90,00 €", "100,00 €", "10,00 €", "21 %"):
        assert dato in caso.text_content()
    informe = factura.validar_archivo(str(xml), hoy=HOY)
    assert {i.codigo for i in informe.errores} == {"BR-CO-10", "BR-S-08"}
    for error in informe.errores:
        assert f"./codigo-{error.codigo}.html" in caso.xpath(".//a/@href")


def test_control_de_la_ficha_vatex(esquemas_del_paquete):
    from validador import factura
    from validador.esquema import Catalogo

    xml = (EJEMPLOS / "caso-ubl-vatex-es.xml").read_bytes()
    assert xml.count(b"VATEX-ES-IVA20") == 1
    copia = xml.replace(b"VATEX-ES-IVA20", b"VATEX-ES-20-1")
    informe = factura.validar(copia, hoy=HOY, catalogo=Catalogo(esquemas_del_paquete))
    assert informe.validado and not informe.conforme
    assert {i.codigo for i in informe.incidencias} == {"BR-CL-22", "FIRMA-POR-FUERA"}


def test_la_pareja_del_blog_seniala_solo_la_fecha(esquemas_del_paquete):
    from validador import factura
    from validador.esquema import Catalogo

    original = EJEMPLOS / "fe-0001.xml"
    copia = EJEMPLOS / "caso-copia-ubl-fecha-cambiada.xml"
    lote = factura.validar_lote([original, copia], hoy=HOY, catalogo=Catalogo(esquemas_del_paquete))
    assert [i.codigo for i in lote.cruzadas] == ["COPIA-COMPARADA", "COPIA-DATOS"]
    assert "fecha de expedición (BT-2): 2026-03-02 en el original y 2026-03-03 en la copia" in lote.cruzadas[1].mensaje


def test_el_duplicado_de_f_0002_es_el_que_enciende_cu_10():
    """`f-0002-bis.xml` es copia byte a byte de `f-0002.xml`, y ese es su oficio.

    Nació sin querer, en `40248bc` («Orquestador: … y lotes de ficheros»): iba
    a ser el segundo de un lote de dos y la diferencia que debía tener se
    perdió por el camino. Durante un tiempo fue solo eso, un duplicado que no
    demostraba nada, y aquí había una prueba que lo dejaba anotado como
    **decisión pendiente**: ni borrarlo ni inventarle una diferencia, pero que
    no se olvidara.

    La decisión está tomada y es quedárselo, porque mientras tanto se ganó un
    trabajo: **es lo único de `ejemplos/` que hace saltar una comprobación
    entre ficheros**. Quien valida la carpeta entera desde la página ve
    funcionar CU-10 —la misma factura dos veces: mismo emisor, mismo número y
    misma fecha— y esa es una regla del RD 238/2026 que mirando un fichero
    solo no hay manera de enseñar.

    Así que esto ya no vigila una duda, vigila un trabajo. Si alguien le
    cambia un byte a cualquiera de los dos, CU-10 deja de salir en los
    ejemplos publicados y no se enteraría nadie.
    """
    from validador import factura

    uno = EJEMPLOS / "f-0002.xml"
    bis = EJEMPLOS / "f-0002-bis.xml"
    assert uno.read_bytes() == bis.read_bytes(), (
        "`f-0002-bis.xml` ya no es una copia de `f-0002.xml`, así que el par "
        "ha dejado de encender CU-10 en los ejemplos publicados. Si es a "
        "propósito, busca otra forma de enseñar la comprobación entre "
        "ficheros y cambia esta prueba."
    )

    lote = factura.validar_lote([uno, bis], hoy=HOY)
    assert "CU-10" in {i.codigo for i in lote.cruzadas}, (
        "el par ya no enciende CU-10, que es la única razón por la que se "
        "conserva un duplicado en `ejemplos/`"
    )
    # Y por separado no dicen nada: eso es lo que hace la demostración útil.
    for _, informe in lote.informes:
        assert "CU-10" not in {i.codigo for i in informe.incidencias}
