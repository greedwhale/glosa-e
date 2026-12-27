# -*- coding: utf-8 -*-
"""De qué norma sale cada código, en un solo sitio.

Por qué existe
--------------
Esto estaba escrito dos veces: `factura.origen`, que pone la etiqueta al lado
de cada queja del informe, y `pagina_incidencias._norma`, que la pone en la
ficha de cada código del catálogo publicado. El comentario de la segunda decía
«el mismo reparto que `factura.origen`, pero por prefijo», y explicaba por qué
se copiaba: importar `factura` arrastra lxml y el catálogo entero para
contestar una pregunta que es una tabla de prefijos.

La razón era buena y el resultado no: **el 15-09-2026 los dos repartos no
decían lo mismo en 16 de los 371 códigos**. Los doce `IVA-*` salían en la
página como «Ley del IVA» —o sea, que lo exige una ley— cuando en el informe
salían, con razón, como criterio propio; `PERFIL-SIN-EN16931`, `SIN-SOPORTE` y
`VALIDADOR-SE-ATRAGANTA` caían en el informe en un cajón que se leía «Formato»;
y `ANCLAS-SIN-RENOVAR` salía como «Formato» en el informe y como firma en la
página. Lo que decide si una queja es de una norma o es una opinión nuestra no
puede depender de dónde la leas.

Así que la tabla vive aquí, en un módulo sin dependencias —ni lxml, ni
catálogo, ni nada—, para que las dos puedan usarla sin arrastrar nada. Lo
guarda `tests/test_pagina_incidencias.py`, que compara los dos caminos código
a código sobre el catálogo entero.

La etiqueta se escribe una sola vez y se lee en dos sitios: en el informe, al
lado del código —`[IVA-TIPO · De la casa]`—, y en la ficha de la página, bajo
«Norma». Por eso empieza en mayúscula: en la ficha es un título.
"""

from __future__ import annotations

# Lo que se dice cuando ninguna norma lo exige. Es la respuesta por defecto, y
# es la honrada: si no se sabe de qué norma sale una queja, lo que no se puede
# hacer es dar a entender que sale de alguna.
CASA = "De la casa"
_DETALLE_CASA = "no lo exige ninguna norma concreta, es criterio de este validador"

EUROPEA = "EN 16931"
# Con qué versión de las reglas se ha comprobado, para decirlo en el informe.
# Después de un rechazo, lo primero que se pregunta es qué versión aplicó cada
# uno: el comentario de FacturX API a la publicación de Phorm del 01-11-2026 lo
# contaba con el paquete francés, que pasó de la 1.4.0 a la 1.4.0.04 en dos
# meses. Hasta el 03-11-2026 el informe decía «las reglas EN 16931» a secas.
#
# La versión no se deduce del código: la dice la copia del esquematrón contra
# la que se mide el motor, en `tests/en16931-oficial/`. Por eso va con su
# commit, y `test_la_version_del_informe_es_la_de_la_copia` compara el de aquí
# con el de su `PROCEDENCIA.md`: quien traiga una copia nueva sin cambiar la
# versión que se anuncia ve la prueba en rojo. El 6e35e0ab es el de la etiqueta
# `validation-1.3.17`, del 12-10-2026 (mirado en GitHub el 03-11-2026).
VERSION_DE_LA_EN16931 = "1.3.17"
COMMIT_DE_LA_EN16931 = "6e35e0ab8b09eb183f7d84b282e24ef95f9f5715"
# El anexo I sale del BOE (`cius_es`, generado del XML del BOE) y se lee con el
# que la AEAT publicó en su portal, que corrige erratas y cambia dos
# cardinalidades. No es uno ni otro a secas, y la frase dice los dos.
ANEXO_I_DEL_BOE = "05-10-2026"
ANEXO_I_DEL_PORTAL = "21-10-2026"
# Referencia 2.5. La SPFE admite versiones anteriores si cumplen el
# contenido mínimo (validaciones 0.1.0, §4.1). El XSD se elige por separado.
VERSIONES_UBL_DEL_ANEXO = ("2.0", "2.1", "2.2", "2.3", "2.4", "2.5")
ESPANOLA = "RD 238/2026"
# El contenido mínimo de la solución pública. No es el real decreto: es el
# anexo I de la Orden HAC/1028/2026. Hasta el 07-10-2026 la etiqueta decía
# «Anexo I (borrador)», y desde el BOE del 05-10-2026 eso ya no es verdad.
# Hasta el 11-10-2026 la ficha tampoco podía nombrar la orden a secas: quedaban
# reglas que medían lo que solo estaba en el borrador de abril —el recargo de
# equivalencia, el grupo de entidades—, y habría puesto el nombre de la orden a
# quejas que la orden no hace. Desde ese día todas miden la orden, y la ficha
# la nombra; la etiqueta se queda corta, «Anexo I», como las demás.
SOLUCION_PUBLICA = "Anexo I"
# Los mensajes de la orden. La anulación es del anexo I y los estados del
# anexo II: los tres códigos que solo miden estados llevan el segundo, y los
# que miden también la anulación, los dos.
ESTADOS = "Anexo II"
REGLAS_FACTURA_SPFE = "Anexo I · SPFE 0.2"
REGLAS_MENSAJES_SPFE = "Anexo II · SPFE 0.2"
MENSAJES = "Anexos I y II"
# Los acuses con que contesta la solución pública. No los define la orden.
ACUSES = "Servicios web de la AEAT"
FORMA = "Esquema XSD"
NACIONAL = "Formato Facturae"
# Los tres órganos de una factura a la Administración no salen del formato:
# los pide en la factura la Ley de Contratos del Sector Público, y FACe los
# valida con el anexo II de la Orden HAP/492/2014. Con la etiqueta de Facturae
# la ficha diría que es una regla del formato, y el esquema no la tiene.
CONTRATOS = "Ley 9/2017"
SELLO = "Firma electrónica"
# La norma que manda en la sintaxis de EDIFACT: cómo se separan los segmentos,
# y sobre todo las cuentas del sobre.
SINTAXIS_EDI = "ISO 9735"

_DE_LOS_ESTADOS = (
    "los mensajes de estado de la factura de la solución pública: el anexo II "
    "de la Orden HAC/1028/2026"
)

# Prefijo -> (etiqueta, de qué se trata). El orden importa solo en que el
# primero que encaja gana. Desde el 12-10-2026 hay prefijos que se solapan: los
# de los mensajes van delante de «SPFE-», y los códigos enteros delante de su
# familia. `test_ningun_prefijo_tapa_a_otro` mira que el orden no esconda
# ninguno.
#
# «REVOCA» y no «REVOCACION-» a propósito: el código de la anulación
# confirmada es `REVOCADO`, a secas, y sin esto salía en el cajón de por
# defecto. Lo mismo le pasaba a todo lo de los sellos de tiempo, que es lo
# contrario de un problema de formato: es de lo que cuelga la fecha de la firma.
NORMAS: tuple[tuple[str, str, str], ...] = (
    ("BR-", EUROPEA, "la norma europea de factura electrónica"),
    ("CU-", ESPANOLA, "el real decreto español del código único"),
    # Del 07-10-2026 al 11-10-2026 decía también «o, en las reglas que todavía
    # no se han puesto al día, el del borrador de abril»: con la orden a
    # secas, la ficha de SPFE-RECARGO-DE-EQUIVALENCIA, que solo existía en el
    # borrador, decía «De dónde viene: el anexo I de la Orden HAC/1028/2026»
    # dos líneas por debajo de decir que la orden ya no tiene esa línea. Lo vio
    # el revisor de promesas el 07-10-2026, antes de publicar. Esa regla ya no
    # existe.
    # Hasta el 12-10-2026 los mensajes salían con el «Anexo I» de las facturas,
    # y la ficha del motivo del rechazo decía «Esa L1 no es la del anexo I»
    # justo encima de «Norma: Anexo I». Lo vio el revisor de promesas.
    # La edición de las reglas técnicas es independiente de las tablas del BOE.
    *((codigo, etiqueta, f"el borrador de reglas de negocio de la AEAT, {etiqueta}")
      for etiqueta, codigos in (
          (REGLAS_FACTURA_SPFE, ("SPFE-SERIE", "SPFE-TIPO-IGIC", "SPFE-IVA-CERO",
                                  "SPFE-REGIMEN-INCOMPATIBLE")),
          (REGLAS_MENSAJES_SPFE, ("SPFE-MENSAJE-RECEPCION", "SPFE-MENSAJE-RECHAZO")),
      ) for codigo in codigos),
    ("SPFE-MENSAJE-ESTADO", ESTADOS, _DE_LOS_ESTADOS),
    ("SPFE-MENSAJE-VENCIMIENTO", ESTADOS, _DE_LOS_ESTADOS),
    ("SPFE-MENSAJE-MOTIVO", ESTADOS, _DE_LOS_ESTADOS),
    ("SPFE-MENSAJE-", MENSAJES,
     "los mensajes de la solución pública: la anulación de una factura, del "
     "anexo I, y los estados del anexo II de la Orden HAC/1028/2026"),
    # Los acuses no salen de la orden: sus servicios web «se ajustarán a las
    # especificaciones, condiciones técnicas y volumetría previstos en la Sede
    # electrónica» de la AEAT, y lo que se sabe de su respuesta está en los
    # documentos que la AEAT publicó en su portal.
    # Las peticiones de consulta y de descarga, lo mismo: no son mensajes de la
    # orden, y lo que se sabe de ellas está en el catálogo de servicios.
    ("SPFE-PETICION-", ACUSES,
     "las peticiones de consulta y de descarga a la solución pública: el "
     "catálogo de servicios web que la AEAT publica en su Portal de "
     "Desarrolladores"),
    ("SPFE-ACUSE-", ACUSES,
     "los acuses de la solución pública: el documento de formatos de entrada "
     "y salida y el catálogo de servicios web que la AEAT publica en su "
     "Portal de Desarrolladores"),
    # La orden pide la dirección del QR (BT-ES-25) y su forma la dan otros.
    ("SPFE-QR-URL", SOLUCION_PUBLICA,
     "el anexo I de la Orden HAC/1028/2026, que pide la dirección del QR, con "
     "la forma que le dan la especificación del QR de la AEAT y la de "
     "TicketBAI"),
    ("SPFE-", SOLUCION_PUBLICA,
     "el contenido mínimo de las facturas de la solución pública: el anexo I de la "
     "Orden HAC/1028/2026"),
    # Estos códigos explican por qué falta la comprobación o se abrevia el
    # informe. El esquema oficial solo es la fuente de los fallos que detecta.
    ("XSD-DEMASIADOS", CASA, "el límite de incidencias que muestra Glosa-e"),
    ("XSD-ESQUEMA-ROTO", CASA, "el esquema está presente y Glosa-e no pudo compilarlo"),
    ("XSD-NO-APLICA", CASA, "la comprobación XSD no se realiza en EDIFACT"),
    ("XSD-SIN-ESQUEMA", CASA, "Glosa-e carece del esquema para este documento"),
    ("XSD-", FORMA, "el esquema oficial del formato"),
    ("FE-DIR3-", CONTRATOS,
     "la disposición adicional 32.ª de la Ley de Contratos del Sector "
     "Público, que pide los tres órganos en la factura, y las validaciones de "
     "FACe del anexo II de la Orden HAP/492/2014, que añadió la Orden "
     "HAP/1650/2015"),
    ("FE-", NACIONAL, "la especificación española de Facturae"),
    ("EDI-", SINTAXIS_EDI, "la sintaxis de EDIFACT"),
    # La nota del art. 7.3 no sale de eIDAS: lo que dice es que el real
    # decreto pide la firma, no cómo se comprueba.
    ("FIRMA-POR-FUERA", ESPANOLA,
     "el real decreto español: la firma de las facturas que emiten las "
     "plataformas privadas, en su artículo 7, apartado 3"),
    ("FIRMA-", SELLO, "eIDAS y las normas ETSI de firma"),
    ("CADENA-", SELLO, "eIDAS y las normas ETSI de firma"),
    ("REVOCA", SELLO, "eIDAS y las normas ETSI de firma"),
    ("CONFIANZA-", SELLO, "eIDAS y las normas ETSI de firma"),
    ("SELLO-", SELLO, "eIDAS y las normas ETSI de firma"),
    ("ANCLAS-", SELLO, "eIDAS y las normas ETSI de firma"),
    # El NIF del receptor no lo firma el RD 238/2026 —el código único solo usa
    # el del emisor—, así que no puede salir con su etiqueta.
    ("NIF-", CASA, "no lo exige ninguna norma de las anteriores"),
    # Las de IVA son nuestras. La página las daba por «Ley del IVA», que es
    # decir que las exige una ley: el desglose lo pide EN 16931 con sus BR-*, y
    # lo que comprueban estas —tipos vigentes, categorías, redondeos— es
    # criterio de la casa.
    ("IVA-", CASA, "el desglose de impuestos, con criterio de este validador"),
    # La copia fiel la manda el real decreto, pero **la correspondencia entre
    # sintaxis no la publica nadie**: ni la orden ni el portal de la AEAT la
    # traen. Así que estas notas
    # salen de leer las fórmulas del esquema de Facturae y el anexo, y eso es
    # criterio de la casa mientras no haya un texto que las firme.
    ("COPIA-", CASA, "la correspondencia con la copia fiel, que no publica nadie"),
)


def norma(codigo: str) -> tuple[str, str]:
    """La etiqueta de la norma de un código, y de qué trata esa norma."""
    for prefijo, etiqueta, detalle in NORMAS:
        if codigo.startswith(prefijo):
            return etiqueta, detalle
    return CASA, _DETALLE_CASA
