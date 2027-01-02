# Solución pública española · CIUS, reglas y estados

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md) · [Comparación de copias](copia.md)

- [El CIUS español, que no es UBL a secas](#el-cius-español-que-no-es-ubl-a-secas)
- [Por qué UBL 2.1 se queda corta para la SPFE](#por-qué-ubl-21-se-queda-corta-para-la-spfe)
- [Las reglas del anexo, y a quién se le aplican](#las-reglas-del-anexo-y-a-quién-se-le-aplican)
- [La dirección del QR, contra la factura](#la-dirección-del-qr-contra-la-factura)
- [La orden en el BOE, y la primera tanda: dejar de condenar](#la-orden-en-el-boe-y-la-primera-tanda-dejar-de-condenar)
- [Los mensajes de la orden: la anulación y los ocho estados](#los-mensajes-de-la-orden-la-anulación-y-los-ocho-estados)
- [El anexo del portal, del 21-10-2026](#el-anexo-del-portal-del-21-10-2026)

## El CIUS español, que no es UBL a secas

El RD 238/2026 admite cuatro sintaxis. La solución pública de la AEAT admite
**una**, y ni siquiera es UBL sin más: la respuesta de la Agencia en su
seminario del 19-05-2026 fue *«La SPFE solo admitirá facturas compatibles con
UBL 2.5 de acuerdo a la semántica europea EN16931 y ajustadas al contenido
mínimo del Anexo I»*. Ese anexo, el borrador de abril, define un CIUS español
propio, `urn:aeat.es:CIUS-ES-SPFE:1.0.0`, sobre la edición de 2026 de la norma.

**Lo que se cuenta de aquí a «Que no cambie en silencio» es, sobre todo, la
lectura de ese borrador**, que es de donde salió `validador/cius_es.py` hasta
el 11-10-2026. El anexo que rige desde el 06-10-2026 es el de la Orden
HAC/1028/2026, publicada en el BOE el 05-10-2026: declara otro identificador,
`urn:cen.eu:en16931:2026#conformant#urn:aeat.es:spfe:1.0.0:extended`, numera
de otra manera sus campos españoles y ya no da grupo propio al recargo de
equivalencia ni al grupo de entidades. Desde el 11-10-2026 `cius_es` sale del
XML del BOE y las reglas miden la orden: en «La orden en el BOE» y «La segunda
tanda», más abajo.

Lo que trae el borrador, contado: **174 filas, 155 identificadores distintos y
once listas de códigos**, de los cuales **52 son campos que la EN 16931 no
tiene** —el recargo de equivalencia, las retenciones, los suplidos, las
minoraciones, el régimen de grupo de entidades a nivel avanzado y el QR
fiscal—. Y no se publica como esquema ni como esquematrón: se publica como una
tabla dentro de un PDF. La orden tampoco trae esquema ni esquematrón, pero su
tabla viene también en el XML del BOE, que se lee sin coordenadas: 176 filas,
149 identificadores distintos y catorce listas.

Así que se leía el PDF, hasta el 11-10-2026: `herramientas/anexo_i.py` lo
sacaba a `validador/cius_es.py`, y no por columnas de texto sino por las
coordenadas de cada pieza, porque las columnas de texto mienten: `BT-179` sale partido en dos
renglones y el `21` de `BT-ES-21` aparece dentro de la columna del término. Un
parser que se fíe de eso da 174 filas plausibles y equivocadas.

### Cómo se sabe que la lectura es buena

Por dos caminos que no comparten una línea de código: las coordenadas, y una
expresión regular sobre el mismo PDF leído en plano. Los dos dan **el mismo
conjunto de 155 identificadores**, sin ninguno en uno y no en el otro. Los
recuentos brutos difieren y las dos diferencias están explicadas: sobran dos
menciones, que son las citas a `BT-179` y `BT-114` dentro de la descripción de
`BT-115`; y sobran cuatro cardinalidades, que son las de la introducción cuando
explica qué quiere decir `1..1`.

**Eso valía para la tabla, no para las listas**, y no se miró. Las listas de
códigos se leían también por coordenadas, y en cinco de las once —L3A, L3B,
L3C, L5 y L6— las descripciones salían corridas una fila: en una celda de dos
renglones el código va centrado entre los dos, y al repartir por altura el
primer renglón caía en el código de arriba. El 01 de L6 decía «País Vasco y
Navarra», que es justo lo que excluye. Los códigos estaban bien, y por eso no
saltó nada. Desde el 14-09-2026 las listas se leen en el orden en que el PDF
escribe el texto, que va por celdas, y una prueba compara descripciones
concretas contra el PDF. De paso salió lo que el extractor tiraba: debajo del
título de cada lista de claves de régimen va un «CALIFICADOR IVA», «IGIC» o
«IPSI», que es el valor de `BT-ES-44`.

### Dos cosas que el borrador hace mal

**El identificador no es una clave.** El anexo reutiliza a propósito unos
cuantos términos europeos como cajones para sus extensiones: `BG-34`, `BT-179`
y `BT-180` aparecen cinco veces cada uno, uno por grupo español. Lo que
distingue una fila de otra es su ruta UBL.

**Y hay un fallo de numeración**: `BT-ES-2` está puesto en dos términos que no
tienen nada que ver, «Identificador de la extensión para la gestión de facturas
rectificativas» y «Tipo de factura rectificativa». No es un fallo de
extracción: los dos métodos de lectura lo ven igual.

### Lo que esto obliga a corregir aquí

La lista L1 —los tipos de factura admitidos— es `380, 384, 388, 389, 471`, y
**no lleva el 381**. En España una rectificativa es siempre 384, o 471 si la
expide el destinatario; que rectifique por diferencias o por sustitución no se
dice en el BT-3 sino en `BT-ES-3`, con la lista L2.B (`I` o `S`).

`en16931.py` traduce hoy el `CorrectionMethod` 03 de Facturae a **381**, que es
correcto para la EN 16931 a secas y no vale dentro de este CIUS. Es decir: la
decisión que se documentó [para BT-3](facturae.md#bt-3-y-el-país-traducir-el-vocabulario-y-negarse-cuando-no-se-puede)
está bien razonada para la norma europea y hay que rehacerla para España. Sale
de leer el anexo cuatro días después de haberla escrito.

La otra diferencia está en la categoría de IVA, y aquí se contó al revés. Se
escribió que la lista L4 añade `L` y `M` —IGIC e IPSI— «que la UNCL5305 de la
norma europea no tiene». Sí las tiene: la lista que admite el esquematrón en
BR-CL-18 es `AE L M E S Z G O K B`, con reglas propias para las dos. Lo que
hace L4 es lo contrario, **quitar**: `S Z E AE O G L M`, sin `K` —la entrega
intracomunitaria— ni `B`. Corregido el 13-09-2026, el mismo día que la tabla del
IVA; las dos equivocaciones salían de la misma suposición.

### Las rutas UBL, y qué hay que hacerles para poder usarlas

De las 52 filas españolas, **50 traen su ruta UBL** —`BG-ES-4` y `BG-ES-34` se
quedan sin ella en el borrador— y son lo único que dice dónde se escribe cada
cosa: para los campos europeos el anexo deja la columna vacía, porque esos ya
los coloca el binding del CEN.

Están en `sintaxis.RUTAS_CIUS_ES`, y **no copiadas a mano**: se derivan de la
tabla al importar. Una tabla copiada se queda vieja el día que salga otro anexo
y no se entera nadie; una derivada cambia sola, y lo que se toca a mano es una
lista corta de excepciones con el porqué de cada una.

Tal y como vienen no se pueden evaluar. Hay que:

1. **Quitarles la raíz**, que viene absoluta: `/in:Invoice/…`.
2. **Arreglarles la caja.** Cinco de las cincuenta escriben `/in:invoice/` en
   minúscula. En XML eso no es estilo: es otro elemento, y no existe ninguno
   que se llame así.
3. **Deshacer el prefijo `aeat:`**, que el anexo usa en 26 pasos y **no declara
   en ninguna parte**. Esos pasos van por nombre local. No es elegante y es
   honrado: lo que identifica cada extensión no es su namespace sino el valor
   de su `ext:UBLExtension/cbc:ID`, y ese sí está publicado.

### Dieciséis campos que el anexo no distingue, y sí distingue

Seis rutas las comparten dieciséis campos —se escribió «diecisiete» hasta el
14-09-2026; ahora los cuenta una prueba—. Tal y como se publican, preguntar
por «la oficina destinataria» devuelve el órgano, y preguntar por «la
identificación de la retención» devuelve el suplido.

Pero el anexo **sí dice cómo se separan**: no en la columna de la ruta, sino en
la descripción de al lado.

| Rutas repartidas | Lo que las separa, dicho por el anexo |
|---|---|
| `BT-ES-9`, `BT-ES-10`, `BT-ES-11` | *«Atributos obligatorios: usar `schemeName="Organo"`»*, y «Unidad» y «Oficina» |
| `BT-ES-16`/`BT-ES-17` frente a `BT-ES-18`/`BT-ES-19` | *«Valor obligatorio: usar "false"»* en el descuento, *«"true"»* en el cargo |
| `BT-ES-40` y `BT-ES-41` | lo mismo, dentro de la línea |
| `BT-ES-20`, `BT-ES-21`, `BT-ES-27`, `BT-ES-31`, `BT-ES-32` | cada uno lleva su URN fijo: `…:SUPL`, `…:MINO`, `…:REEQ`, `…:REGE`, `…:RETE` |
| `BT-ES-43` y `BT-ES-44` | el nombre de la propiedad, que fija `BT-160`: *«Adoptará el valor fijo "RCAT"»* en la referencia catastral, *«"REGI"»* en la clave de régimen |

Así que el predicado se le añade a la ruta, y cada uno lleva apuntado **en qué
campo del anexo está escrito el valor**. Eso es lo que impide que esto se
convierta en opinión: hay una prueba que va a esa descripción y comprueba que
el literal sigue ahí. Si el anexo cambia de criterio, salta.

Después de eso no queda ninguna repartida, y `sintaxis.AMBIGUAS` está vacío.
Hasta el 14-09-2026 quedaban `BT-ES-43` y `BT-ES-44` —«situación del inmueble»
y «tipo de impuesto nacional», las dos en el `ValueQualifier` de un
`AdditionalItemProperty`—, declaradas con la frase «lo que las separaría es el
`cbc:Name` de esa propiedad, y el anexo no dice cuál». Lo dice, en la fila de
al lado: `BT-160`. Se leyó la ruta y no la fila.

### Dos rutas del anexo que no llevan a ninguna parte

Que una ruta compile como XPath no dice nada: `cac:Loquesea/cbc:Tal` compila
perfectamente. Lo que hay que comprobar es que **exista donde la ruta dice**,
paso a paso desde `InvoiceType`, y eso se hace recorriendo el esquema de UBL
2.5. Con las cincuenta:

- **`cac:ThirdPartyInvoicing` no existe en UBL.** Ni en la 2.1 ni en la 2.5:
  cero apariciones en los 18 ficheros del paquete. Es la ruta de `BT-ES-15`, y
  el anexo se delata solo, porque la descripción de ese mismo campo dice que
  «ThirdPartyInvoicing» es el **valor** que hay que escribir en el código.
  Alguien lo pegó dentro del camino. Lo correcto es
  `cac:ServiceProviderParty/cbc:ServiceTypeCode`.
- **`BG-ES-1` no cuelga de donde dice.** El grupo escribe `aeat:Extension` y
  sus seis hijos escriben `aeat:InvoiceExtension`. Uno contra seis, y el resto
  del anexo sigue el mismo patrón —`aeat:CollectionInvoiceLineExtension` en
  `BT-ES-30`—, así que el raro es el padre.

Arregladas esas dos, **las cincuenta andan enteras**. Y la prueba que lo
comprueba mide también la de antes del arreglo, para que la corrección esté
sostenida por una medida y no por lo que parece.

### Por qué UBL 2.1 se queda corta para la SPFE

Aquí se ve, y es una sola línea de la tabla:
**siete rutas del anexo cuelgan de `cac:CollectionInvoiceLine`** (los suplidos,
los impuestos y tasas cobrados en nombre de un tercero, las minoraciones y la
retención), y ese elemento **no existe en UBL 2.1**. En el borrador eran trece. La AEAT admite versiones
anteriores si la factura cumple el contenido mínimo del anexo I (validaciones
0.1.0, apartado 4.1), así que una factura sin esos datos cabe en 2.1. Una con
ellos, no: en 2.1 no hay dónde escribirlos.

### El anexo solo habla de facturas

Las cincuenta rutas arrancan en `/in:Invoice/`, y la lista L1 **no admite el
381**, que es el código del abono en la EN 16931. En este CIUS una rectificativa
es un `Invoice` con el código 384. Así que aquí no se inventan rutas de
`CreditNote`: el día que el anexo las traiga, se derivarán solas.

### Que no cambie en silencio

Era un borrador cuando se escribió esto, y la AEAT había dicho que el anexo
*«se alineará plenamente»* con UBL 2.5; la orden salió en el BOE el 05-10-2026,
con el anexo cambiado (ver «La orden en el BOE», más abajo). Una tabla generada
de una fuente que se mueve es justo lo que en este repositorio se rompe sin
avisar, así que hay dos guardianes, los dos provocados: la **huella SHA-256 de
la fuente** (el PDF de abril hasta el 11-10-2026, el XML del BOE desde
entonces) va declarada en el módulo generado y una prueba la comprueba, y otra
vuelve a extraer y exige que salga exactamente lo mismo, por si alguien toca el
extractor y la tabla se queda vieja. Con el XML compara cada fila entera y
cada lista con sus descripciones: una frase cambiada en una fila la pone en
rojo (provocado el 11-10-2026).

Ni el PDF ni el XML se versionan, porque son de Hacienda. El XML se baja a
`anexos/orden-hac-1028-2026.xml`, y sin él las dos pruebas se saltan diciendo
por qué; en GitHub no está, y allí se saltan.

### Las reglas del anexo, y a quién se le aplican

Leído el anexo, `validador/solucion_publica.py` le pide a la factura lo que el
anexo pide. **37 códigos, todos con el prefijo `SPFE-`**. La etiqueta «Anexo I»
identifica la Orden HAC/1028/2026. Cuatro códigos adicionales llevan «Anexo I · SPFE 0.2»
para distinguir el [borrador técnico de la AEAT del 22/12/2026](https://www.agenciatributaria.es/static_files/AEAT_Desarrolladores/EEDD/Facturacion-electronica/ReglasNegocio_AnexoUno.pdf).
Se comprueban BT-1 (BR-ES-32), la inversión del sujeto pasivo y ciertas incompatibilidades
del criterio de caja (CR-4, 15 y 16), los tipos de IGIC (L-1 y L-3) y el NIF
del comprador en IVA al 0 % (Z-1). Quedan pendientes el límite de redondeo
CO-25, el alcance de Z-3 para IGIC al 0 % y las consecuencias de retirar O-2.
La activación en la AEAT no se deduce de la publicación del borrador.

Hasta el 07-10-2026 decía «Anexo I (borrador)», y hasta el
11-10-2026 eran 24 y medían en buena parte el borrador de abril. Ese día
quedaron en 22 al ponerlos al texto de la orden. Después llegaron a 37 con lo que la
orden pide y no se medía y los cuatro controles de SPFE 0.2 descritos arriba.
Los 33 anteriores se documentan en «La segunda tanda», «Lo que la orden pide y no se
medía», «Los impuestos y tasas, y la información de la línea» y «La
autorización, los ficheros embebidos y lo que se quitaba sin una queja», más
abajo. Entre ellos figuran `SPFE-CALIFICADOR`, del 13-10-2026 (en «Lo que la orden deja
sin escribir», más abajo), y
`SPFE-GARANTIA` y `SPFE-CANJE`, dos notas del 19-10-2026 (en la lista de lo
que se comprueba, más abajo).

**Solo a las facturas UBL que declaran la solución pública** en su
`CustomizationID`: con el identificador de la orden, o con el CIUS del
borrador de abril, que se reconoce para decir en ERROR que ya no vale. Otro
identificador que nombre a la AEAT (`urn:aeat.es:`) recibe un AVISO,
`SPFE-ESPECIFICACION`, que dice que el anexo no se ha comprobado. El
anexo describe los campos en UBL y en nada más, y a qué corresponden en
Facturae, CII o EDIFACT no lo publica nadie (ni la orden ni el portal de la
AEAT, como se cuenta más abajo): aplicarlo a otra sintaxis
sería inventarse esa correspondencia. Un documento de otra sintaxis que declare el
CIUS recibe `SPFE-SINTAXIS`, un aviso de que no se ha comprobado, que es
distinto de callar. Y una factura UBL que no lo declara no se mide con el
anexo: quien emite para Peppol o para una plataforma privada no se ha
comprometido con este CIUS. Quien lo declara sí acepta sus listas, y con ellas
se le mide.

Lo que se comprueba:

| Qué | Códigos |
|---|---|
| La cabecera: el identificador de la orden en `BT-24`, su proceso `B2B` en `BT-23`, el que no lleva `ubl:` (el del BOE, que lo lleva, en AVISO desde el 13-10-2026), el tipo de factura de L1, el euro como moneda del IVA y la fecha efectiva de pago (`BT-ES-2`), una como mucho y del día de la operación al de la expedición; y, en notas, la factura sin indicador de copia, el importe pagado y la fecha de pago que no se puede comparar o que no libera de comunicar el pago | `SPFE-ESPECIFICACION`, `-PROCESO`, `-TIPO-DE-FACTURA`, `-MONEDA-DEL-IVA`, `-FECHA-DE-PAGO`, `-COPIA`, `-IMPORTE-PAGADO` |
| Los datos de la rectificativa en toda 384 y 471: un `BG-24` `RECT:TIPO` y uno `RECT:MODALIDAD`, con su código en `cbc:DocumentTypeCode`, de L2.A y L2.B; y, si los lleva, los `RECT:IMPORTES`, cada uno con su código de L2.C y su importe: más de cinco es ERROR, un código repetido un AVISO (`BT-3` dice hasta tres, el grupo es `0..5` en el BOE y `0..3` en el anexo del portal de la AEAT del 21-10-2026, y L2.C tiene tres códigos), y con la modalidad `I`, un AVISO, porque el grupo es para la sustitución | `SPFE-RECTIFICATIVA` |
| Las partes: el NIF de las dos en un esquema «VAT», con el prefijo ES, o en uno «LOC» con «FC», y en ese caso el registro legal del vendedor (`BT-30`), que tiene que ser su NIF; la dirección entera cuando está en España; y el tercero que expide la factura, con su razón social, su NIF y su tipología. El prefijo del comprador va en ERROR, como el del vendedor: su fila dice NIF del vendedor, una errata a la vista (`BT-48` es el comprador en la norma europea); hasta el 13-10-2026 iba en AVISO | `SPFE-NIF`, `-DIRECCION`, `-TERCERO` |
| Lo que la norma deja opcional y el anexo no: la fecha de la factura referenciada y el motivo en texto de descuentos y cargos | `SPFE-FACTURA-REFERENCIADA`, `-MOTIVO` |
| El IVA: «VAT» en los descuentos y cargos, las líneas y el desglose, y que esté; la categoría de L4, sin `K` ni `B`; el tipo también en la entrada no sujeta (`O`), que la norma deja sin él; el código de exención, solo VATEX-EU o VATEX-ES; y la `N`, la `D` y la `F` de la orden, en una nota | `SPFE-TIPO-DE-IMPUESTO`, `-CATEGORIA`, `-TIPO-DE-IVA`, `-EXENCION` |
| Cada línea: una o dos claves de régimen en la lista de su impuesto (la L3A de la orden ya no tiene la 18, la 19 ni la 20), como mucho una referencia catastral con su situación de L6, y ninguna otra propiedad del artículo que la información adicional, `INFO` (en AVISO) | `SPFE-CLAVE-DE-REGIMEN`, `-REFERENCIA-CATASTRAL`, `-INFORMACION-ADICIONAL` |
| Los impuestos y tasas que no son el IVA: el código de L9 en cada cargo de línea y en cada impuesto cobrado como cargo del documento, con su cuota en el impuesto y en el total del cargo, y la misma; el desglose del que se cobra en nombre de un tercero, con «VAT» y «S»; y la cuota de cada uno, la base por el tipo con el margen de la del IVA. Con dos impuestos en un cargo, una nota; y un cargo con el total del impuesto y sin su detalle no dice qué impuesto es | `SPFE-IMPUESTO-O-TASA` |
| Las líneas de cobro: un valor de la L7 de la orden, con su calificador delante (sin él, lo dice `SPFE-CALIFICADOR`), y un solo grupo de retenciones; las retenciones con su suma, su línea de cobro y su concepto de L5, y sus dos cuentas: cada una es su base por su porcentaje, y la suma es la de todas, y si no se detalla ninguna, una nota; y el QR fiscal, uno como mucho, con su dirección y, si lleva descripción, VERIFACTU o TICKETBAI (el escrito con la URN de abril no es el QR, y una nota lo dice) | `SPFE-LINEA-DE-COBRO`, `-RETENCION`, `-QR` |
| La dirección del QR (`BT-ES-25`) contra la factura: el NIF, la serie y el número, la fecha y el importe, y en TicketBAI sus dos CRC; una dirección que no es de la AEAT ni de una hacienda foral, y el entorno de pruebas de la AEAT. Todo en AVISO; en otra moneda que el euro el importe no se compara, y una nota lo dice | `SPFE-QR-URL` |
| La autorización de facturación: cada `BG-24` `AUT`, los que haya, con su número (`BT-ES-26`) | `SPFE-AUTORIZACION` |
| Los valores de L7, L8 y L10 con el calificador de su lista delante, desde el 13-10-2026: sin él, un AVISO por factura con todos los que lo llevan solo. Se siguen reconociendo de las dos formas, para medir lo demás | `SPFE-CALIFICADOR` |
| Ningún fichero dentro de la factura, ni en la original ni en la copia fiel, que no lo dice el anexo sino los artículos 3 y 4 de la orden; la firma vale en la original, y en la copia fiel es un aviso. La firma es solo lo que va en `cac:DigitalSignatureAttachment`, y si eso dice ser un PDF, un aviso | `SPFE-FICHERO-EMBEBIDO` |

Y dos notas: `SPFE-ALCANCE`, que sale en cada factura que se mide con el
anexo y dice con qué se ha medido y, por su nombre, lo que no se puede
comprobar (`NO_SE_COMPRUEBA`, cuyo porqué copia la ficha de la nota); si
algún día la orden pide algo que aquí todavía no se mide, va en
`LO_QUE_TODAVIA_NO_SE_MIDE`, vacía desde el 11-10-2026, y la nota y el
glosario lo dicen letra a letra, porque que no salga ninguna queja no
quiere decir que cumpla la orden; y `SPFE-TOTAL-A-PAGAR`, que sale cuando hay
líneas de cobro y es lo que sigue (con retenciones solas, en AVISO si el
total no cuadra). Un abono que declara la orden no recibe
`SPFE-ALCANCE`: no se le mide con el anexo, y `SPFE-TIPO-DE-FACTURA` ya lo
dice.

**Una regla europea que daba por mala una factura bien hecha.** El anexo dice
que el total a pagar suma «los importes correspondientes a los conceptos
BT-179» junto con el total con IVA. En la orden, `BT-179` es el importe de
cada grupo `BG-34`: los suplidos (`SUPL`), los impuestos y tasas cobrados en
nombre de un tercero, como el IEDMT (`IEDMT` y `OTROS`), las minoraciones
(`MINO`) y las retenciones (`RETE`). Hasta el 07-10-2026 esta lista era la
del borrador: suplidos, minoraciones, recargo y retenciones; y hasta el
11-10-2026 se aceptaban además las dos líneas de abril que la orden ya no
tiene, el recargo de equivalencia (`REEQ`) y el grupo de entidades (`REGE`),
que ahora son ERROR.
BR-CO-16, que es de la edición de 2017, no conoce esos importes: medido el
14-09-2026, una
factura del CIUS con un suplido de 50 euros sumado como manda el anexo salía
con BR-CO-16 en error. Y esos importes no se pueden sumar aquí, porque ni el
borrador ni la orden dicen dónde se escriben: son `BT-179`, un término de la
edición de 2026 sin ruta. Así que con líneas de cobro la nota dice que el
cuadre no se ha comprobado, y BR-CO-16 no sale. Sin líneas de cobro se
comprueba como siempre.

**Las retenciones sí tienen cifra, desde el 19-10-2026.** La orden define el
`BT-179` de su grupo y `BT-ES-17` con la misma frase ("sumatorio de todas las
retenciones practicadas en factura"), y `BT-ES-17` tiene ruta. Así que, si las
únicas líneas de cobro son retenciones, el total a pagar se cuadra: total con
IVA, menos lo pagado, más el redondeo, menos lo retenido. La orden no escribe
el signo ("junto con"), y se resta porque eso es una retención y porque
Facturae hace lo mismo (`TotalExecutableAmount`); por no estar escrito, lo que
no cuadra es un AVISO y no un ERROR, y si el total es justo el que saldría sin
restar, lo dice. Con suplidos, minoraciones o impuestos y tasas se queda la
nota: su importe no tiene ruta o el desglose es opcional, y medio cuadre sería
un aviso falso. Medido antes del arreglo: una factura de 121,00 con su
retención y 500,00 a pagar salía con la nota y sin una queja, con IRPF y con
la retención de concepto 11, que es como cabe la retención de garantía de una
obra. Las pruebas usan la factura de la orden de las pruebas, que escribió el
proyecto: el ejemplo de la AEAT no trae totales. Cuatro roturas provocadas (el
signo, la condición de solo retenciones, la frase de la retención olvidada y
la gravedad) ponen en rojo su prueba.

**Qué sale del anexo y qué no.** Las rutas de los campos españoles vienen de
`RUTAS_CIUS_ES`, y las de dentro de un grupo se piden relativas a él. Los
valores fijos —los URN, «VAT», «S», «WTH», «EUR»— se leen de la descripción de
su fila. Y cada campo que se exige tiene que ser obligatorio en la tabla. Todo
eso se comprueba **al importar**: si un anexo nuevo relaja un campo, cambia un
valor o mueve una ruta, el módulo lanza `AnexoCambiado` y no se monta. Las tres
formas están provocadas en las pruebas; la de la ruta, en un proceso aparte,
porque las rutas las calcula `sintaxis` al importarse y recargarlo en mitad de
la suite estropea a los demás módulos. Hasta el 11-10-2026 de esa se probaba
solo el trozo que se niega (en HALLAZGOS).

Los campos que la norma ya tiene no traen ruta en el anexo, ni en el borrador
ni en la orden —remiten a la vinculación de 2026, la
`UNE-CEN/TS 16931-3-2:2026`, que es de pago y aquí no se ha podido leer— y
van por la de 2017. Que esos elementos existen en UBL 2.5 donde se buscan está
comprobado contra el esquema; que la vinculación de 2026 los use para lo mismo
no se sabrá sin leerla.

**Lo que no se comprueba** está en `NO_SE_COMPRUEBA`, con el porqué. Entre
otras cosas: el importe y la descripción de los cobros (`BT-179`, `BT-180`),
que la orden tampoco ubica, y todo lo que depende de ellos; la restricción de
`BT-195` a VATEX-EU y VATEX-ES; que la tipología del tercero sea
«FacturaciónPorTercero» —«ThirdPartyInvoicing» en el borrador—, obligatoria en
un caso que no se ve en el documento; y las especificaciones técnicas que la
orden deja a la Sede electrónica de la Agencia. Lo que la orden pide y aquí
todavía no se mide, aunque se podría, no va ahí sino en
`LO_QUE_TODAVIA_NO_SE_MIDE`, que desde el 11-10-2026 está vacía: lo último
fue el número de la autorización de facturación. La nota `SPFE-ALCANCE`
nombra lo que no se comprueba en cada factura, y su ficha dice el porqué de
cada cosa. Hasta el 11-10-2026 la primera no
llegaba al informe, y la portada y la política de privacidad dicen que lo que
no se mide lo dice el informe (en HALLAZGOS).

**No hay facturas de verdad con las que medir.** La solución pública no está en
marcha y en el corpus hay cero documentos que declaren el CIUS. Las pruebas
van sobre una factura escrita al pie de la letra de la orden y veintinueve
variantes (la rectificativa, el tercero, los cobros, las categorías `N`, `D`,
`F`, `O` y `E`, la autorización, la fecha de la operación, los impuestos y
tasas, la información adicional, un documento por su dirección, la firma en
un fichero), que pasan **el validador entero** sin un
error ni un aviso: forma contra UBL 2.5, norma europea, código único y anexo. La forma,
con los esquemas de `web/paquete.zip`: la suite corre sin esquemas, y hasta el
11-10-2026 esto lo decía sin que se mirara (en HALLAZGOS). De ahí se rompe
cada regla. Hasta el 11-10-2026 la de partida era una escrita con el
borrador de abril; lo que solo decía el borrador se prueba ahora aparte, para
ver que sale en ERROR. Provocado al escribir el módulo: 37 roturas, las 37 en
rojo; al ponerlo al texto de la orden, catorce más (diez y una frase de la
tabla en la primera tanda, tres en la segunda), en la revisión antes de
publicar, catorce y luego nueve, y con lo que la orden pide y no se medía,
dieciocho, diecisiete y diecinueve (en HALLAZGOS).

**La frase de alcance lo dice, y solo cuando toca.** «Sin errores» en una
factura del CIUS quiere decir también algo del anexo, así que la línea del
informe que dice qué se ha mirado lo añade cuando en el lote hay una factura
que lo declara: «parte de» lo que el anexo pide, «lo que se puede comprobar en
UBL», y que lo que no se mide lo dice la nota `SPFE-ALCANCE` (hasta el
11-10-2026, «lo que todavía no se mide», que es la lista que ese día se quedó
vacía). Hasta el 07-10-2026 decía «el borrador del anexo I», y «sin errores» quería decir que
cumplía el borrador; hasta el 11-10-2026, que se medía lo que ya pedía el
borrador. En un lote sin ninguna no lo dice. Y cuelga de la nota, no de lo que
el documento declara: un lote con solo un abono que declara la orden lo
contaba como medido.

**Y con qué versión, desde el 03-11-2026.** La misma línea dice «las reglas EN
16931 de la versión 1.3.17 del CEN» y, cuando entra el anexo, «el del BOE del
05-10-2026 leído con el del portal de la AEAT del 21-10-2026». Después de un
rechazo lo primero que se pregunta es qué versión aplicó cada uno, y hasta ese
día el informe decía «las reglas EN 16931» a secas. Las versiones están en
`validador/normas.py` con el commit de la copia del esquematrón, y dos pruebas
de `tests/test_norma_oficial.py` se niegan si la copia de
`tests/en16931-oficial/` o la cabecera de `cius_es` no son las que se
anuncian. Provocado: con otro commit, otra fecha del BOE y otra versión, las
tres pruebas en rojo.

**Y lo que la factura declara y aquí no se mide, desde el 03-11-2026.** A una
XRechnung de la batería oficial de KoSIT se le quitó la referencia del
comprador (BT-10), que en Alemania es BR-DE-15 y fatal: salía sin errores, y
nada decía que las reglas alemanas no se habían mirado. Con una factura de
Peppol pasaba igual. Ahora lleva la nota `PERFIL-NO-MEDIDO`, de la casa,
siempre que el identificador de especificación declare algo más que la norma:
con `#compliant#` un CIUS, que añade reglas; con `#conformant#` una extensión,
que además puede cambiar alguna, y entonces la nota dice que un ERROR de una
regla cambiada puede no serlo para ella (la extensión de XRechnung sustituye
BR-CO-16 por BR-DEX-09; 2 de sus 6 facturas de prueba y 8 de los 10 ejemplos
extendidos franceses salen con algún ERROR del núcleo). Decide la forma del
identificador y no una lista: la lista solo pone nombre a XRechnung, su
extensión, el perfil extendido francés y Peppol BIS Billing, y lo demás sale
con el identificador tal cual. Lo que nombra a la AEAT queda fuera, porque la
solución pública se mide y un tercero de la AEAT ya tiene su aviso. Es nota y
no aviso porque en la factura no hay nada mal: lo que se dice es hasta dónde
llega lo comprobado. Medido después sobre lo oficial: las 66 XRechnung, las 6
de la extensión y los 10 franceses extendidos llevan la nota; los 16 ejemplos
franceses del perfil europeo, que declaran la norma a secas, no.

### La dirección del QR, contra la factura

La orden pide en `BT-ES-25` "la URL correspondiente al QR VERI*FACTU o
TICKETBAI, según corresponda conforme normativa aplicable", y no dice más.
Hasta el 22-10-2026 aquí se miraba que estuviera, y nada de lo que decía: una
dirección con el NIF de otro, la fecha de otra factura o el servidor de pruebas
de la AEAT pasaba sin una palabra. Es lo que el receptor escanea para cotejar
la factura con Hacienda.

La forma de la dirección no está en la orden: la dan dos especificaciones, que
`validador/qr_fiscal.py` cita con su dirección y su huella SHA-256. Las copias
no se versionan.

- **VERI\*FACTU**, la especificación técnica del QR de la AEAT, versión 0.5.0
  de 10-12-2025. La dirección del servicio de cotejo, de producción
  (`www2.agenciatributaria.gob.es`) o de pruebas (`prewww2.aeat.es`), lleva
  "únicamente" cuatro parámetros: `nif`, `numserie`, `fecha` en DD-MM-AAAA e
  `importe` con punto decimal. Se comparan con el NIF del vendedor, `BT-1`,
  `BT-2` y `BT-112`. El idioma y el formato los admite el servicio, pero no el
  QR, y del formato la especificación dice que "nunca podrá incorporarse".
- **TicketBAI**, la especificación de 2020, versión 1.1. El identificador
  `TBAI-NIF-DDMMAA-firma-CRC` lleva el NIF y la fecha, y la dirección la serie
  (`s`), el número (`nf`), el importe con IVA (`i`) y, la última, su CRC-8
  (`cr`). Los dos CRC se recalculan, con el algoritmo de su anexo 3 y
  comprobado con sus dos ejemplos. La serie y el número, juntos, son `BT-1`,
  como los trata `codigo_unico`.

Tres decisiones:

- **Todo es AVISO.** La orden no copia esas especificaciones en su anexo, y el
  validador no sabe qué sistema de facturación usó el emisor.
- **En otra moneda el importe no se compara.** Las especificaciones dicen
  "importe total de la factura" y no dicen en qué moneda; una nota lo dice.
- **Araba tiene dos direcciones.** La especificación de 2020 da
  `https://ticketbai.araba.eus/TBAI/QRTBAI`, sin barra final, y el anexo V de su
  orden foral `https://ticketbai.araba.eus/tbai/qrtbai/`, con ella. Se aceptan
  las dos. El CRC se calcula sobre la dirección tal cual va, así que no depende
  de cuál se elija.

Lo que no se hace: validar el registro de VERI\*FACTU ni su encadenamiento, ni
consultar en la AEAT si la factura está registrada. Eso pide red y el registro,
que no viaja con la factura. Tampoco se publica una dirección de pruebas de
TicketBAI, porque ninguna de las dos especificaciones la da: una dirección que
no es de las publicadas sale como tal, sin comparar sus datos.

### Lo que no está publicado, y lo que se decide aquí

Qué le corresponde en Facturae, CII o EDIFACT a cada campo del anexo no lo
publica nadie: ni la orden ni el portal de la AEAT traen esa correspondencia.
Para la semántica europea existen las partes de CEN (`16931-3-2` para UBL,
`-3-3` para CII y `-3-4` para EDIFACT, ratificadas por UNE en septiembre de
2026 y de pago), y esas partes mapean la EN 16931, no los campos españoles del
anexo. **Facturae no tiene ninguna parte CEN**, que es exactamente lo que
sostiene que el mapa de `SINTAXIS_FACTURAE` esté escrito aquí y sus decisiones
sean de esta casa. `SPFE-SINTAXIS` dice que el anexo no se ha comprobado en
otra sintaxis: una correspondencia que cada plataforma escriba para sí misma
no es una que este validador pueda dar por buena.

**Lo de la copia fiel es una decisión de diseño que se gana por adelantado.**
Que a la copia le falte un concepto del original no puede ser un error: la
orden (artículo 4.2) lleva a la copia los conceptos «que tengan
correspondencia semántica equivalente», y lo que no la tiene no tiene campo del
anexo contra el que comprobarse.

**Y los documentos del portal son el contraste.** Las reglas `SPFE-` salen de
leer una tabla, la de la orden desde el 11-10-2026 (hasta entonces, en buena
parte, la de un borrador), y una tabla que se lee no es algo con qué comparar
lo leído. Los documentos de validación del portal de desarrolladores son con
qué. Por eso el portal entra en la vigilancia mensual de las fuentes.

**El 381 y la `K`.** La orden publicada el 05-10-2026 no trae el 381 en su L1
ni la `K` en su L4. Una factura válida según la EN 16931 (el 381 es el tipo
con el que media Europa emite un abono, y la `K` es la categoría de las
entregas intracomunitarias) no pasa el anexo español.

El registro de las consultas hechas a la AEAT, sus respuestas y
lo que se decidió con ellas no se versiona: se conserva en
el registro privado de correspondencia. Lo que se publica cita solo lo que
cualquiera puede leer; lo decidió el titular el 06-11-2026, y lo vigila
`tests/test_sin_correos_privados.py`.

### El anexo cambió antes que el texto

Este apartado se empezó el 17-09-2026, con el texto nuevo sin publicar. Salió
en el BOE el 05-10-2026, y lo que se hizo entonces está en «La orden en el
BOE, y la primera tanda», más abajo. Hasta el 07-10-2026 este apartado se
titulaba «El anexo ya cambió, y el texto no está publicado»; la columna de la
derecha de la tabla está al día, y el resto es cómo se llegó.

Mirando el portal de entidades desarrolladoras el **17-09-2026** —se fue a
buscar dónde saldrán esos documentos de validación— apareció otra cosa: un
**seminario del 10-09-2026** con tres presentaciones, y una se titula
«Principales novedades anexo I». O sea que el anexo sobre el que estaban
escritas las 24 reglas `SPFE-` **ya no era el último**, la orden se quería en
vigor el **01-10-2026**, y el texto nuevo no estaba publicado: solo había
transparencias.

Es el fallo de siempre de esta casa con otro disfraz. La vigilancia mensual de
las fuentes miraba la huella del PDF del anexo, y esa huella no había cambiado
—porque lo que hay de nuevo es **otro documento en otro sitio**—. La fuente
seguía verde y el contenido estaba viejo.

Lo anunciado, y a qué regla le da:

| Novedad del 10-09-2026 | Qué pasa aquí hoy |
|---|---|
| La extensión de rectificativas **desaparece**: se usa `BG-24`, con L10 para el uso y las L2 para tipo, modalidad e importe | **Confirmado por la orden**: no tiene extensión de rectificativas. L10 entera (`QR`, `AUT`, `RECT:TIPO`, `RECT:MODALIDAD`, `RECT:IMPORTES`) ya estaba en la diapositiva 8 de este seminario, como imagen, y no se vio hasta el 05-10-2026. `SPFE-RECTIFICATIVA` ya no exige la extensión y **reconoce** los calificadores: dice cuáles hay y cuál falta, en una NOTA. Desde el **05-10-2026** comprueba también el **valor**, en `cbc:DocumentTypeCode`, y avisa del que no está en su L2 (ver «El identificador nuevo, y el valor de L10», abajo). Desde el 11-10-2026 todo esto sale en ERROR, y la extensión de abril ya no cuenta |
| El indicador de copia pasa a `0..1` | Confirmado por la orden. Desde el 07-10-2026, `SPFE-COPIA` es una NOTA |
| El **389** para la factura expedida por el destinatario, junto al 471: «La expedición de facturas por el destinatario o por tercero está plenamente contemplada en el Anexo I» | No es nuevo: la L1 de abril ya lo trae, y aquí se escribió que entraba. La de la orden es la misma, `380, 384, 388, 389, 471`, y `SPFE-TIPO-DE-FACTURA` mide con ella |
| El NIF del vendedor va en `BT-31` o en `BT-32`, este con esquema «LOC» y `@schemeID` «FC» | Confirmado por la orden. Desde el 07-10-2026, `SPFE-NIF` admite las dos formas |
| L4 gana las categorías de la EN 16931:2026, entre ellas la `N`; y se han pedido códigos VATEX propios de España | La L4 de la orden trae la `N`, la `D` y la `F`. Desde el 07-10-2026 se aceptan en las facturas de la solución pública, con una NOTA |
| L3A se recorta: fuera el recargo de equivalencia, el de agricultura, ganadería y pesca y el simplificado | Confirmado por la orden: sin la 18, la 19 ni la 20. `SPFE-CLAVE-DE-REGIMEN` las dio por buenas hasta el 11-10-2026; desde entonces, ERROR |
| `BG-34` (`BT-179`, `BT-180`) se usa para el IEDMT | Confirmado por la orden: el grupo «IMPUESTOS Y TASAS», con `IEDMT` u `OTROS` en `cac:CollectionInvoiceLine/cbc:ID`. Desde el 07-10-2026, `SPFE-LINEA-DE-COBRO` acepta los dos. `BT-179` y `BT-180` siguen en `NO_SE_COMPRUEBA`: son términos de la edición de 2026 y la orden tampoco les da ruta UBL |
| Mensaje de anulación de factura, un `ApplicationResponse` de UBL | Documento nuevo. Desde el 29-09-2026 **se reconoce y se le mide la forma y la firma**, y desde el 12-10-2026 también su tabla del anexo I de la orden (ver «Los mensajes de la orden: la anulación y los ocho estados») |

**No se tocó ni una regla, y fue a propósito.** Unas transparencias no son
un texto normativo: dicen qué va a cambiar, no cómo queda redactado. Reescribir
24 reglas sobre ocho viñetas es exactamente lo que este repositorio no hace. Lo
que sí se hizo fue **decirlo donde se ve**: la NOTA `SPFE-BORRADOR` que lleva
cada factura medida decía, hasta el 07-10-2026, que el anexo cambió el
10-09-2026 y que el texto no estaba publicado, así que alguna regla podía
haber quedado vieja; desde ese día dijo que el anexo es el de la orden y qué
se había puesto ya al día, y desde el 11-10-2026 se llama `SPFE-ALCANCE` y
dice qué de la orden falta por medir. La lista de arriba vivió también en la
cabecera de `validador/solucion_publica.py`, como lo que había que revisar el
día que saliera el texto. Salió, se revisó, y la cabecera cuenta ahora qué
cambió en cada paso.

**Y una cosa que la tercera presentación deja escrita.** La técnica, del
Departamento de Informática Tributaria, dice contra qué valida la solución
pública: `UNE-EN 16931-1:2026`, la de junio, y `UNE-CEN/TS 16931-3-2:2026`, la
de septiembre. Es la **edición de 2026**, la misma pregunta que quedó abierta
en `HALLAZGOS.md` al discutir a qué edición apunta el artículo 7.1. Para la
solución pública lo escribe también el documento de validaciones de la AEAT
(versión 0.1.0, del 16-10-2026, apartado 3): documentos basados en UBL 2.5.
Fuera de ella no lo dice ningún texto publicado, y aquí se mide con la de 2026
desde el 22-09-2026, con criterio de la casa. La misma presentación dice que los documentos de validación, el
catálogo de servicios y los WSDL se publicarán en ese portal antes de que haya
entorno de pruebas, con octubre de 2026 como referencia. Por eso el portal
entra ahora en la vigilancia mensual.

### El identificador nuevo, y el valor de L10

Antes de la orden, tres cosas de L10 no estaban en ningún texto publicado: si
su esquema lleva `ubl:`, en qué campo del `BG-24` va el valor del calificador
y dónde va el número de la autorización. Aquí se había apostado por la
descripción, por analogía con el QR, y no se programó porque razonable no es
publicado. Fue lo correcto: la orden pone el valor en `cbc:DocumentTypeCode`
(`BT-ES-27` a `BT-ES-29`), el número de la autorización en `cbc:UUID`
(`BT-ES-26`), y el esquema de L10 sin `ubl:`, también el del QR.

**Y el identificador de la especificación cambió.** La orden fija en `BT-24`
`urn:cen.eu:en16931:2026#conformant#urn:aeat.es:spfe:1.0.0:extended`, que no
es el del anexo de abril. En la práctica de la EN 16931, `#compliant#` marca
un CIUS y `#conformant#` una extensión; si va en serio, la AEAT declara su
formato como extensión. Es inferencia: el texto de la norma que lo define no
se ha podido leer. En `BT-23` pone
`urn:aeat:names:specification:ubl:schema:profile:B2B`, con `ubl:`, cuando el
resto de identificadores de la orden va sin él.

Medido el 05-10-2026 sobre `main`, antes de tocar nada: con el identificador
nuevo **no se aplicaba ni una regla del anexo y nada lo decía**, se le
suponía UBL 2.1 por no llevar `UBLVersionID`, el QR escrito sin `ubl:` no era
el QR y la autorización no se reconocía. Una rectificativa que no dice qué
rectifica salía «sin errores». Es el fallo de siempre, esta vez con el disfraz
de un identificador nuevo. El detalle está en `HALLAZGOS.md`.

Lo que se hizo, sin ninguna regla nueva que dé ERROR:

| Qué | Cómo sale |
|---|---|
| El identificador nuevo | Se reconoce por el valor entero y se mide con el anexo. Hasta el 07-10-2026 se medía con el de abril y `SPFE-ESPECIFICACION` lo decía en una NOTA; desde ese día no sale nota, porque es el de la orden |
| Otro identificador que nombre a la AEAT (`urn:aeat.es:`) y no lleve `CIUS-ES-SPFE` | `SPFE-ESPECIFICACION` como AVISO, y no se le aplica el anexo. La forma y la norma europea se miden como siempre, así que con líneas de cobro sale `BR-CO-16`, que solo se quita cuando se mide con el anexo. Si lleva `CIUS-ES-SPFE`, es otra versión del CIUS y sale ERROR, como antes |
| Sin `UBLVersionID` | Se supone UBL 2.5 con cualquier identificador de la AEAT, y no solo con el de abril |
| El `ProfileID` sin `ubl:` | `SPFE-PROCESO` como NOTA, con cualquiera de los dos identificadores |
| `QR` y `AUT` | Se reconocen con y sin `ubl:`, sin mirar los espacios de alrededor del identificador, y ninguno de los dos cuenta como dato de la rectificativa |
| `RECT:TIPO` y `RECT:MODALIDAD` | El código se lee en `cbc:DocumentTypeCode` y se compara con L2.A y L2.B: el que está se dice comprobado, y el que no, AVISO. Si un calificador viene repetido se leen todos, y la nota lo dice |

**Lo que sí cambia de gravedad, y hay que decirlo.** Ninguna regla nueva da
ERROR, pero lo que antes se colaba por no reconocerse recibe ahora los ERROR
que ya existían:

- **Todo el anexo, con el identificador nuevo.** Antes no se le aplicaba
  ninguna regla `SPFE-`; ahora todas. Una factura así sin `ProfileID`, con el
  tipo 381, escrita como `CreditNote` o con la moneda del IVA en dólares da el
  ERROR de su regla, y una 384 que no dice qué rectifica, el de
  `SPFE-RECTIFICATIVA`. Sin `CopyIndicator` o con el NIF en el esquema «LOC»
  también daba ERROR, hasta el 07-10-2026: desde ese día la falta de
  `CopyIndicator` es una NOTA y el NIF en «LOC» con «FC» se acepta, porque la
  orden admite las dos cosas. «LOC» sin «FC» sigue siendo ERROR.
- **Una 384 cuyo único `BG-24` es el QR escrito sin `ubl:`, o la
  autorización**, con cualquiera de los dos identificadores.
- **Un QR sin `ubl:` repetido, o sin dirección.** Sin descripción también,
  hasta el 07-10-2026: la orden la deja opcional (`BT-123`, `0..1`).
- **Un QR con espacios alrededor del identificador**, con o sin `ubl:`. Antes
  se buscaba por igualdad exacta y ahora se lee como los demás calificadores,
  sin esos espacios.

Antes salían limpios porque no se miraban, no porque estuvieran bien.

**Lo que no se hizo.** Lo que todavía no estaba en un texto publicado entró
como NOTA o AVISO. El texto salió en el BOE el 05-10-2026, y la negativa de L10
de `solucion_publica.py` salta el día que se regenere `cius_es` desde su XML,
que trae L10: es la tanda siguiente. Ese día el módulo no se dejaría importar
hasta confirmar el sitio del valor, exigir los importes cuando la modalidad es
S y pasar a ERROR lo que entonces no lo era. Se hizo el 11-10-2026: el sitio
del valor sale de las filas de la orden, lo que era NOTA o AVISO es ERROR, y
la modalidad S sin importes quedó en NOTA, porque la orden solo los prevé si
se optó por una única factura. Tampoco se carga la regla UBL-SR-43 del
esquematrón de sintaxis de CEN, de la vinculación de 2017 y de nivel fatal,
que en un `AdditionalDocumentReference` solo admite el código 130 (o el 50 en
un abono): `R1` y `S` la incumplen. La semántica de la EN 16931, que es la que
usa el anexo, no impone esa restricción, y si la vinculación de 2026 la
mantiene no se sabe, porque no se ha podido leer. Los importes rectificados
van cada uno en su `BG-24` `RECT:IMPORTES`, con el importe en `BT-123`, como
texto, y su código de L2.C (`Base`, `Cuota`, `CuotaRecargo`) en
`cbc:DocumentTypeCode`. Se leen desde el 11-10-2026. Y L7 pierde también el
`ubl:`: su calificador es `urn:aeat:names:specification:schema:add:`.

**Y una lección de proceso.** La L10 sin `ubl:` ya estaba en la diapositiva 8
de «Principales novedades anexo I», la del 10-09-2026, como imagen: `pdftotext`
no saca las tablas que van en imagen, y nadie la vio. Las transparencias se
miran como imagen.

### La orden en el BOE, y la primera tanda: dejar de condenar

La Orden HAC/1028/2026 salió en el BOE del **05-10-2026** (BOE-A-2026-20587) y
está en vigor desde el día siguiente. El XML del BOE trae las tablas del anexo
enteras, sin PDF que leer por coordenadas. Bajado el 07-10-2026: el XML pesa
249.350 bytes, con SHA-256
`14bb2dad06a5ce3278c395232db9185f18052b08602cae472a9b2af3ae9c354a`, y el PDF,
963.876 bytes, con
`6384b2bb755404829f184fc18d7e2b99ce013436387ffed12ff4124ee99cd5d7`. Ninguno se
versiona.

Medido ese día sobre `6b4a165`, antes de tocar nada, con una factura escrita al
pie de la letra del anexo publicado —el proceso de la orden, sin indicador de
copia, el vendedor en `BT-32` con «LOC» y «FC», un anticipo pagado y la
retención con el calificador de L7—: **seis ERROR** de reglas `SPFE-` que la
orden ya no sostiene. Con variantes, más: el tercero escrito como la orden, el
comprador en `BT-47`, el QR sin descripción, la clave de régimen con el
calificador de L8, y la categoría `N`, que tumbaban `BR-CL-17` y `BR-CL-18` y
dos avisos de IVA.

| Lo que la orden admite | Antes | Ahora |
|---|---|---|
| El proceso `urn:aeat:names:specification:ubl:schema:profile:B2B` | `SPFE-PROCESO`, ERROR | Se acepta. El que no lleva `ubl:` sale en una NOTA que dice que la orden fija otro |
| La especificación nueva, que es letra a letra la de la orden | NOTA: antes de la orden no estaba en un texto publicado | Sin nota |
| La factura sin `CopyIndicator` (`0..1`, «False (o sin informar): original») | `SPFE-COPIA`, ERROR | NOTA: la orden la toma por el original, y una copia fiel tiene que decirlo ahí (artículo 4, apartado 3) |
| Un importe pagado distinto de cero | `SPFE-IMPORTE-PAGADO`, ERROR | NOTA: lo que la orden prohíbe, un anticipo con el IVA devengado (artículo 75.Dos de la Ley del IVA), no se ve en la factura |
| El NIF con «LOC» y el atributo `schemeID` «FC», en `BT-32`, en `BT-47` y en el tercero | `SPFE-NIF` y `SPFE-TERCERO`, ERROR | Se acepta. «LOC» sin «FC», no |
| La L7 de la orden —`SUPL`, `MINO`, `RETE`, `IEDMT` y `OTROS`—, con su calificador `urn:aeat:names:specification:schema:add:` delante o sin él | `SPFE-LINEA-DE-COBRO` y `SPFE-RETENCION`, ERROR | Se aceptan, y la de abril también, todavía |
| El nombre del tercero en `cac:PartyLegalEntity/cbc:RegistrationName` | `SPFE-TERCERO`, ERROR | Se acepta, y en `cac:PartyName` también |
| El QR sin descripción (`BT-123`, `0..1`) | `SPFE-QR`, ERROR | Se acepta. La dirección sigue siendo obligatoria |
| La clave de régimen con el calificador de L8, `urn:aeat:names:specification:schema:lin:REGI` | `SPFE-CLAVE-DE-REGIMEN`, ERROR | Se acepta, y `REGI` a secas también |
| Las categorías `N`, `D` y `F` de la L4 | `BR-CL-17` y `BR-CL-18`, ERROR; `IVA-CATEGORIA-RARA` e `IVA-TIPO`, AVISO | `SPFE-CATEGORIA`, NOTA, y solo en las facturas de la solución pública: no en sus abonos, a los que no se mide con el anexo |
| La base de la `N` desligada de las líneas: el grupo de entidades la informa a coste (`BT-116`) y en la línea la contraprestación (`BT-131`), y el recargo de equivalencia va en el desglose sin línea propia; en la `D` y la `F` la base puede ser el margen | `IVA-BASE`, ERROR | No se compara con las líneas en la solución pública. `BR-CO-17`, la cuota con su base y su tipo, sigue |
| El registro del comprador (`BT-47`) en un `cac:PartyTaxScheme` con «LOC» y «FC», que es donde lo pone la fila de la orden | `BR-AE-02`, ERROR, en una inversión del sujeto pasivo | Cuenta, en la solución pública. Fuera de ella, `BT-47` es el de la vinculación de 2017 |
| El calificador de L10 a secas, `QR`, `AUT`, `RECT:TIPO` | No se reconocía: un QR así no se miraba | Se reconoce, como en L7 y L8 |
| La referencia catastral con el calificador de L8, `…:lin:RCAT` | No se leía: una situación fuera de L6 pasaba | Se lee, como la clave de régimen |

Esta tabla es la del 07-10-2026. La segunda tanda, el 11-10-2026, quitó lo que
la columna «Ahora» todavía aceptaba de abril (la L7 de abril y el nombre del
tercero en `cac:PartyName`) y la nota de la que habla el párrafo siguiente, que
pasó a ser `SPFE-ALCANCE`.

La nota `SPFE-BORRADOR` ya no dice que el anexo no está publicado: dice que es
el de la orden, que aquí se mide todavía en buena parte con el borrador de
abril, la lista entera de lo que ya se admite, y que «ninguna queja» no quiere
decir que la factura cumpla la orden. La lista está escrita una vez,
`solucion_publica.LO_QUE_YA_SE_ADMITE`; el glosario la copia letra a letra, y
cada frase tiene en las pruebas las facturas que la demuestran y que pasan el
validador entero sin una queja. La etiqueta del informe deja de ser «Anexo I
(borrador)» y pasa a «Anexo I», sin versión: mientras queden reglas que solo
existen en el borrador, como el recargo de equivalencia, ponerles el nombre de
la orden sería atribuirle quejas que no hace, y la ficha de la familia dice
las dos fuentes. La frase de alcance dice «parte de» lo que el anexo pide, y
cuál: lo que ya pedía el borrador, sin las reglas nuevas de la orden.

**Lo que se decidió sin preguntar, y por qué.**

- **Los calificadores de L7 y L8.** La orden da cada valor —«usar «RETE»»— y,
  aparte, el calificador de su lista, sin decir cómo se juntan. Se aceptan las
  dos lecturas: el calificador delante, que es como la AEAT escribió los de
  L10 en su ejemplo, y el valor solo, que es lo que dice la fila. Elegir una
  daría por mala una factura que siga la otra. Es una pregunta para el buzón.
- **La `N`, la `D` y la `F`, solo en la solución pública.** Ahí lo dice la L4
  de la orden. Qué lista rige para quien declara la edición de 2026 sin
  declarar la solución pública es una decisión del titular que no está
  tomada, y entretanto esa factura se mide como siempre: la `N` le sigue dando
  `BR-CL-17` y `BR-CL-18`.
- **Se ensancha la lista y no se borra la queja.** `factura` le pasa a las
  reglas europeas las categorías de la orden que la lista de 2017 no tiene
  —calculadas restando, no escritas—, y `BR-CL-17` y `BR-CL-18` las cuentan
  como buenas. Con `_SOBRA_SI`, que apaga el código entero, una `X` en otra
  línea de la misma factura se habría callado. Así sigue saliendo, y sola.
- **`BT-47` donde lo pone la orden, para la norma.** `BR-AE-02` pide el
  identificador de IVA del comprador o su registro legal, `BT-47`. La orden
  llama `BT-47` al NIF con «LOC» y «FC» en `cac:PartyTaxScheme`; la
  vinculación de 2017, a `cac:PartyLegalEntity/cbc:CompanyID`. Que la orden
  rotulara mal su fila también se puede sostener, y entonces el ERROR sería
  bueno; se elige la lectura que no condena lo que el texto admite.
- **`BR-G-02` se queda.** La exportación pide en la norma el identificador de
  IVA del vendedor (`BT-31`), y la orden deja elegir `BT-31` o `BT-32`. Pero
  el anexo es un mínimo, el artículo 3.1 exige la EN 16931 y nada deroga esa
  regla: con el vendedor solo en `BT-32`, una exportación sigue en ERROR.
- **Las constantes de la orden, a mano y juntas.** `cius_es` todavía sale del
  PDF de abril. Lo que esta tanda toma de la orden va escrito en un solo
  bloque de `solucion_publica.py`, con la fila de la que sale, y la guarda de
  L10 se niega a importar el módulo el día que la tabla traiga L10, que la del
  BOE trae: no hay que acordarse de moverlas.

**La revisión, antes de publicar.** Tres miradas sobre el cambio —que el
código haga lo que dice, que no acepte de más, que las pruebas lo fijen—, cada
hallazgo verificado aparte por otra, y el revisor de promesas. Cuatro fallos:
la rama de `BR-CO-18`, la de la factura sin desglose, no le pasaba a
`BR-AE-02` el `BT-47` de la orden; «LOC» y «FC» con un espacio alrededor
valían en `SPFE-NIF` y no en `BR-AE-02`, en el mismo informe; un abono que
declara la solución pública recibía la L4 de la orden sin la nota que lo dice;
y la `N` salía en `BR-CO-17` como «categoría no reconocida» junto a la nota
que la daba por buena. Siete cosas que el cambio hacía y ninguna prueba
fijaba: la `D` y la `F`, los calificadores de L10 a secas que no son el QR, dos
mensajes de la rectificativa, la etiqueta «Anexo I», el filtro de «LOC» del
`BT-47`, la `RCAT` con calificador y la fila del adjunto en la copia fiel. Y
frases que prometían de más: la nota, el alcance, la ficha de la familia, la
portada y la política. Arreglado todo, con la prueba en rojo antes.

**Lo que la revisión propuso y se quedó como estaba.**

- **`IVA-BASE` e `IVA-TIPO` siguen sin mirar la `N`, la `D` y la `F`** en la
  solución pública. Se propuso volver a pedir que la base tenga líneas
  detrás, salvo una `N` con la misma base que otra entrada. Rompía una factura
  buena: el recargo de equivalencia solo grava las entregas de bienes
  (artículo 154 de la Ley del IVA), y a un minorista con 80 de mercancía y 20
  de un servicio le toca una `S` con base 100 y una `N` al 5,2% con base 80,
  que no es la de ninguna otra entrada. Y en la `D` y la `F`, con la base en el
  precio y la cuota sobre el margen, `BR-CO-17` obliga a un tipo que no está
  en la tabla, y el aviso de tipos saltaría en falso. La nota `SPFE-CATEGORIA`
  nombra las reglas que no se les aplican.
- **Los espacios alrededor de `REGI` o de la línea `RETE`** se recortan, como
  en todo el módulo: el tipo de factura, el identificador del QR y el valor de
  la propia clave ya se recortaban. Antes, una línea `RETE` con espacios era
  buena para `SPFE-LINEA-DE-COBRO` y le faltaba a `SPFE-RETENCION` en el mismo
  informe.
- **La 384 con un `BG-24` ajeno** y **el proceso sin `ubl:`** siguen en
  NOTA. Pasarlos a ERROR es poner las reglas al texto,
  que es la tanda siguiente, y la nota lo dice: lo que la orden no admite
  todavía no siempre se rechaza.

**Lo que no se hizo, a propósito.** Rechazar lo que la orden ya no admite —las
claves 18, 19 y 20 de L3A, las líneas `REEQ` y `REGE`, el proceso y la
especificación de abril— y medir sus reglas nuevas. Las dos cosas piden
regenerar `cius_es` desde el XML del BOE y poner cada regla al texto, y van en
la tanda siguiente. Hasta entonces, la nota lo dice en cada factura.

### La segunda tanda: las reglas, al texto de la orden

El 11-10-2026 `cius_es` se regeneró del XML del BOE, con
`herramientas/anexo_i.py` reescrito para leer la tabla del XML en vez de las
coordenadas del PDF: 176 filas, 149 identificadores distintos, 39 grupos y
catorce listas. No trae la tabla del mensaje de anulación ni el anexo II, que
son de las reglas nuevas. Las rutas de los campos españoles
(`RUTAS_CIUS_ES`) salen de ahí, con sus arreglos a la vista.

Medido antes de tocar nada, sobre `faa3f5f`: una factura escrita con el
borrador de abril (su identificador, su proceso, la URN de abril en la
retención y en el QR, y la clave 18 del IVA) pasaba el validador entero **sin
un error**. Con las reglas al texto de la orden, sale con cinco.

| Lo que cambió | En `faa3f5f` | Ahora |
|---|---|---|
| El identificador de especificación del borrador | Era el que se pedía, y el de la orden se aceptaba como «el del ejemplo» | ERROR, que dice que es el de abril; vale el de la orden |
| El proceso del borrador, `urn:aeat:names:specification:ubl:schema:B2B` | Se aceptaba | ERROR |
| Las claves 18, 19 y 20 en el IVA | Se aceptaban | ERROR: la L3A de la orden no las tiene |
| Las líneas de cobro `REEQ` y `REGE` | Se medían con sus reglas, `SPFE-RECARGO-DE-EQUIVALENCIA` y `SPFE-GRUPO-DE-ENTIDADES` | ERROR en `SPFE-LINEA-DE-COBRO`, que dice que eran del borrador: la orden pone los dos regímenes en el desglose, con la `N`. Las dos reglas desaparecen |
| La 384 con un tipo de rectificativa fuera de L2.A | AVISO | ERROR. La extensión de rectificativas de abril ya no cuenta |
| La rectificativa bien escrita | NOTA | Nada |
| El QR con una descripción que no es VERIFACTU ni TICKETBAI | Se aceptaba | ERROR |
| El QR con la URN de abril | Era el QR | No es el QR de la orden. Como el QR es `0..1`, no llevarlo no es un fallo; desde la revisión antes de publicar, una NOTA lo dice |
| El nombre del tercero en `cac:PartyName` | Se aceptaba | ERROR: la orden lo pone en la razón social |
| La nota de cada factura | `SPFE-BORRADOR`: medida en buena parte con el borrador, y la lista de lo ya admitido | `SPFE-ALCANCE`: la orden, las nueve cosas que todavía no se miden y, por su nombre, las que no se pueden comprobar |

**Lo que todavía no se mide**, y es el paso siguiente: la fecha efectiva de
pago (`BT-ES-2`); el registro legal del vendedor cuando su NIF va con «LOC»
(`BT-30`); el prefijo ES del NIF-IVA del vendedor (`BT-31`) y el del
comprador (`BT-48`); el tipo de cada
entrada del desglose (`BT-119`); los impuestos y tasas que no son el IVA, con
su lista L9; el número de la autorización de facturación (`BT-ES-26`); la
información adicional de cada línea (`INFO` de L8); y los códigos de
exención, que solo pueden ser VATEX-EU o VATEX-ES. Fuera de esa lista, porque
no son de la factura, el mensaje de anulación y los del anexo II. Seis de las
nueve se miden desde el mismo día (en la sección siguiente).

**La `N`, la `D` y la `F` fuera de la solución pública.** Lo decidió el
titular el 11-10-2026: fuera de ella rige la lista de la norma, y `BR-CL-17` y
`BR-CL-18` las siguen dando por malas. Pero decían «no es de UNCL 5305» y nada
más, y quien escribió la `N` la sacó de la orden: ahora la queja añade que es
de la L4 de la orden, que solo rige en las facturas UBL que declaran en `BT-24`
el identificador de la orden, y lo escribe entero, y nombra la lista como lo
que es, «UNCL 5305 tal como la recoge la norma», porque la D y la F sí están
en la UNTDID 5305 entera; y que son facturas
(`Invoice`), no abonos (`CreditNote`), porque un abono UBL que declara la orden
lo leía como si cumpliera. Solo nombra los códigos que
son de la orden: una `X` junto a la `N` sale en la misma queja, sin la frase.

**Lo que se decidió sin preguntar, y por qué.**

- **El QR con la URN de abril no es el QR**: ni se le pide la dirección ni
  cuenta para estar repetido. La factura escrita con abril ya sale con su
  identificador en ERROR, y decirle además que su QR no tiene dirección sería
  medirle con el borrador. Pero se dice en una NOTA: con el identificador de
  la orden, ese QR sin dirección pasaba sin nada, y la factura parecía llevar
  un QR que para la orden no lleva.
- **El margen de las retenciones.** La orden define cada retención (`BT-ES-19`)
  como la base por el porcentaje y la suma (`BT-ES-17`) como la de todas, y no
  da margen. Se usan los de la norma para lo mismo: la retención es la cuenta
  de la cuota del IVA con otro porcentaje, y tiene el de `BR-CO-17`, una
  unidad, con una NOTA que dice cuánto se aparta si no cuadra al céntimo; la
  suma va exacta, como las de la cabecera. Sin ese margen, una retención
  calculada por líneas sería un ERROR que la norma no pondría en la cuota.
- **Cuántos importes rectificados.** La orden dice tres en `BT-3` y cinco en el
  grupo. Hasta el 13-10-2026 se aceptaba con el grupo, y con cuatro o cinco una
  NOTA decía la contradicción. Desde ese día se lee uno por código de L2.C,
  que tiene tres: es la lectura en la que casan las tres cifras, y el anexo
  del portal del 21-10-2026 le da hasta tres. Un código repetido sale en AVISO, y
  más de cinco sigue en ERROR, porque es lo que dice el BOE. Los importes con la
  modalidad `I` van en AVISO y no en ERROR: el grupo se describe para la
  sustitución, pero ninguna frase de la orden lo prohíbe en la otra.
- **Lo que no se mide va en la nota, y no en un AVISO.** No son fallos de la
  factura sino límites del validador, y un AVISO en cada factura de la
  solución pública diría lo contrario.
- **El calificador de L10 delante o sin él**, como los de L7 y L8: la orden da
  el valor en la fila y el calificador en la lista, sin decir cómo se juntan.
  Desde el 13-10-2026 se espera junto (`SPFE-CALIFICADOR`).

El detalle de lo medido y las catorce roturas provocadas (diez y una frase de
la tabla en la primera tanda, tres en la segunda), en HALLAZGOS.

### Lo que la orden pide y no se medía: la fecha de pago, el NIF y el desglose

El 11-10-2026 se miden seis de las nueve cosas que la orden pide y aquí no se
medían. Medido antes de tocar nada, sobre `a7c9c8c`, con el validador entero
y los esquemas de `web/paquete.zip`:

| Factura | En `a7c9c8c` | Ahora |
|---|---|---|
| la fecha efectiva de pago, posterior a la expedición | sin errores | ERROR `SPFE-FECHA-DE-PAGO` |
| anterior a la operación (`BT-7`) | sin errores | ERROR |
| anterior a la expedición, sin `BT-7` | sin errores | ERROR: sin `BT-7`, la operación es del día de la expedición |
| dos fechas de pago, una del día antes | sin errores | dos ERROR: que son dos, y que la segunda es anterior |
| posterior a la operación y anterior a la expedición | sin errores | NOTA: la fila la admite, y el apartado 4 del artículo 7 no libera con ella de comunicar el pago |
| anterior a la expedición, con un periodo (`BG-14`) en vez de `BT-7` | sin errores | NOTA: la orden no dice con qué fecha del periodo se compara |
| el NIF del vendedor con «LOC» y sin registro legal (`BT-30`) | `BR-CO-26` | `BR-CO-26` y `SPFE-NIF` |
| lo mismo, con el identificador del vendedor (`BT-29`) | **sin errores** | `SPFE-NIF` |
| el NIF-IVA del vendedor con FR | `CU-01` | `SPFE-NIF` y `CU-01` |
| el del comprador con FR | sin errores | AVISO `SPFE-NIF` |
| la entrada no sujeta (`O`) sin tipo | sin errores | ERROR `SPFE-TIPO-DE-IVA` |
| la no sujeta con tipo 0 | sin errores | sin errores |
| la exención con un VATEX-EU | sin errores | sin errores |
| con un VATEX-FR | sin errores | ERROR `SPFE-EXENCION` |
| con un VATEX-ES que no está en la lista | `BR-CL-22` | `BR-CL-22` |

**Lo que se decidió sin preguntar, y por qué.**

- **El prefijo del comprador, en AVISO hasta el 13-10-2026, y desde entonces
  en ERROR.** La fila `BT-48` copia la `BT-31` hasta en la descripción, que
  dice NIF a efectos de IVA del vendedor, y no se sabía si el prefijo ES era
  para el comprador. Es una errata a la vista: `BT-48` es el identificador
  del comprador en la norma europea. Esa frase del BOE se lee al importar: si la orden la corrige, el
  módulo no se monta hasta mirarlo otra vez.
- **`BT-30` sale aunque salga `BR-CO-26`.** No dicen lo mismo: la norma pide
  uno de tres identificadores del vendedor, y la orden pide este cuando el
  NIF va con «LOC». Con el identificador del vendedor (`BT-29`) la norma se
  calla y solo habla la orden. La orden no le da ruta, y se busca donde lo
  pone la vinculación de 2017, `cac:PartyLegalEntity/cbc:CompanyID`; si un
  anexo nuevo le da una, el módulo no se monta.
- **El FC en el registro legal sigue en ERROR, y se dice por qué.** El
  ejemplo UBL de la AEAT pone `schemeID="FC"` en
  `cac:PartyLegalEntity/cbc:CompanyID` (BT-30), y `BR-CL-11` lo da por malo:
  la norma pide un esquema de ISO 6523 o ninguno, y la orden pone el FC en el
  NIF de BT-32, en `cac:PartyTaxScheme`, sin darle esquema a BT-30. Como
  `BR-G-02`, la regla de la norma se queda. Desde el 18-10-2026 el mensaje dice
  de dónde sale el FC, que no se sabe si la solución pública lo acepta y que
  basta quitar el atributo. Está en HALLAZGOS.
- **`BT-119` solo en la no sujeta.** En las demás categorías, que falte el
  tipo ya lo dice `BR-48`, y dos quejas por lo mismo no dicen más que una.
  Medido: en Glosa, una entrada `O` con tipo 0 no hace saltar ninguna regla
  de la norma, así que lo que la orden pide se puede cumplir sin romper nada.
- **Los VATEX-ES los juzga `BR-CL-22`.** Hasta el 24-10-2026 la lista
  CEF-VATEX que llevaba Glosa-e no tenía ninguno; desde la 1.3.17 trae
  dieciocho, que valen con la nota `IVA-VATEX-ES`, y uno que no está en la
  lista sale ahí. La regla nueva solo dice lo que la norma admite y la orden
  no: los de otros países.
- **La fecha de pago sin `BT-7`.** La orden pide `BT-7` solo cuando la
  operación es de otro día que la expedición, así que sin él la operación es
  del día de la expedición, y un pago anterior es anterior a la operación.
  Salvo con un periodo de facturación: la orden no dice con qué fecha del
  periodo se compara, y sale una nota en vez de un error.
- **Lo que la fila admite y el artículo no libera.** La fila `BT-ES-2` pide
  el pago del día de la operación al de la expedición; el apartado 4 del
  artículo 7 da por comunicado el pago solo si coincide con la operación. Lo
  primero es la regla, y lo segundo, una nota: la factura está bien, pero
  quien la recibe tiene que comunicar el pago igual. Se vio al cotejar la
  ficha con el artículo, que decía que con la fecha no había que comunicarlo,
  sin más.

Quedaban sin medirse los impuestos y tasas que no son el IVA, con su lista
L9; el número de la autorización de facturación (`BT-ES-26`); y la
información adicional de cada línea (`INFO` de L8). Los primeros y la última
se miden desde el mismo día, en la sección siguiente. El detalle y las
dieciocho roturas provocadas, en HALLAZGOS.

### Los impuestos y tasas, y la información de la línea

El mismo 11-10-2026, la orden pide tres cosas de los impuestos y tasas que no
son el IVA, cada uno con su código de la lista L9 (`IEH`, `IEE`, `IMPTAS`… y
`RESTO` para lo que no es un impuesto): el código en cada cargo de línea
(`BT-ES-22`), el detalle de un impuesto cobrado como cargo del documento
(`BG-ES-2`) y el desglose del que se cobra en nombre de un tercero (`BG-ES-3`).
Y la información adicional de la línea es una propiedad del artículo con el
nombre fijo `INFO`. Medido antes de tocar nada, sobre `93a88c6`:

| Factura | En `93a88c6` | Ahora |
|---|---|---|
| un cargo de línea con `RESTO` o con `IEE` | sin errores | sin errores |
| sin código, o con uno que no es de L9 | sin errores | ERROR `SPFE-IMPUESTO-O-TASA` |
| un impuesto cobrado como cargo del documento, bien escrito | sin errores | sin errores |
| sin código, o con uno que no es de L9 | sin errores | ERROR |
| con una cuota en el impuesto y otra en el total del cargo | sin errores | ERROR |
| con una cuota que no es la base por el tipo | sin errores | ERROR |
| con dos impuestos en el mismo cargo | sin errores | NOTA |
| sin base ni tipo | sin errores | sin errores: no hay cuenta que hacer |
| el IEDMT cobrado para un tercero, con su desglose | sin errores | sin errores |
| con «IGIC» o con la categoría `E` en ese desglose | sin errores | ERROR |
| con una cuota que no sale | sin errores | ERROR |
| una propiedad `INFO`, con el calificador de L8 o sin él | sin errores | sin errores |
| una propiedad «Color» | sin errores | ERROR `SPFE-INFORMACION-ADICIONAL` (AVISO desde el 12-10-2026, abajo) |

**Lo que se decidió sin preguntar, y por qué.**

- **Con dos impuestos en un cargo, una nota.** La fila `BT-ES-8` pide «el
  mismo importe» en el impuesto y en el total del cargo, y un cargo de UBL
  tiene un solo total: con dos impuestos no se puede cumplir. Ningún texto
  publicado dice qué va, y no se compara. Con un impuesto, sí, y en ERROR.
- **La cuota es la base por el tipo, con el margen de la del IVA.** Las filas
  `BT-ES-8` y `BT-ES-14` la definen así, como la de las retenciones, y se le
  da el mismo trato: hasta una unidad, una nota que dice cuánto se aparta. La
  cuenta es una sola para las tres cosas, y la de las retenciones pasa a
  usarla. Sin base o sin tipo, que son `0..1`, no hay cuenta que hacer.
- **Sin dividir por cien, error y con la causa, desde el 19-10-2026.** Si la
  cuota es justo la base por el tipo sin dividir por cien, o el tipo va como
  fracción (0,0511 por un 5,11 %) o es un impuesto por unidad, con la cantidad
  en la base y el importe por unidad en el tipo. Es el caso de casi toda la
  L9: hidrocarburos, alcohol y tabaco por litro o por mil unidades, el
  plástico a 0,45 euros por kilo. La orden define la base como un importe y el
  tipo como un porcentaje, así que lo que cabe es dar solo la cuota, y el
  mensaje lo dice con las dos causas; los kilos que pide la Ley 7/2022 (art.
  82.9.a) no tienen campo. Antes daba la cuenta y no la causa, y por debajo de
  una unidad era una nota que la daba por buena: 1,11 kilos a 0,45 euros con
  cuota 0,50 salían así con un error del cien por cien. Ahora es ERROR aunque
  se aparte menos de una unidad, porque eso no es redondeo. Quitar la
  detección o el paso a ERROR pone en rojo su prueba.
- **La retención de garantía escrita como descuento, una nota desde el
  19-10-2026** (`SPFE-GARANTIA`). Ni la norma europea ni la orden tienen campo
  para ella, y un descuento rebaja la base. Lo correcto depende del contrato,
  que la factura no trae: si la certificación es un pago anticipado, lo
  retenido no entra en su base (consulta V2823-23 de la DGT); si es la
  factura de la entrega, la base es el importe entero; y la obra para un
  promotor o un contratista va por inversión del sujeto pasivo, sin cuota. La
  nota da las tres lecturas y no decide. Se reconoce por el texto del motivo,
  que es lo único que hay: un descuento de garantía con otro motivo no se ve.
  Antes pasaba sin una palabra.
- **El canje sin la simplificada que sustituye, una nota desde el 19-10-2026**
  (`SPFE-CANJE`). Un 388 sin BG-3 no dice qué tickets sustituye. La orden no
  lo exige (el grupo es opcional) y el Reglamento tampoco (art. 15.6), así que
  no es un error. Antes pasaba sin una palabra.
- **La rectificativa que no cita la rectificada, un aviso desde el 30-10-2026**
  (`SPFE-RECTIFICADA`). El Reglamento pide identificarla (art. 15.4), salvo en
  los descuentos por volumen y lo que autorice la AEAT, donde basta el periodo.
  La orden deja BG-3 opcional y la excepción no se ve en el fichero, así que no
  es un error. Antes pasaba sin una palabra.
- **«VAT» y «S» en el desglose de un cobro**, aunque no sea el IVA. Lo dice
  el grupo: «su uso implica» los dos valores. Se lee de la columna de la ruta,
  como los de las retenciones.
- **Cualquier propiedad que no sea de L8 se dice.** La norma deja el nombre
  libre, y la orden lo fija: `INFO` para la información adicional, `REGI` y
  `RCAT` para las otras dos. Un «Color: rojo» se escribe como `INFO` con el
  texto en el valor. Era un error hasta el 12-10-2026, y desde entonces es un
  aviso (en «Lo que el auditor encontró en las reglas de la factura»).

**Lo que salió al provocar.** La negativa de `BT-160` salió en verde: se
comprobaba que la fila dijera «valor fijo INFO», y «valor fijo INFORMACION»
lo dice. Las de `REGI` y `RCAT`, escritas así desde antes, tenían el mismo
hueco: un `REGIX` en la orden pasaba por `REGI`. Ahora el valor se lee entero,
entre sus comillas, y las tres roturas salen en rojo.

Quedaba el número de la autorización de facturación (`BT-ES-26`), que se
mide desde el mismo día, en la sección siguiente. El detalle y las diecisiete
roturas provocadas, en HALLAZGOS.

### La autorización, los ficheros embebidos y lo que se quitaba sin una queja

El mismo 11-10-2026 quedaba en `LO_QUE_TODAVIA_NO_SE_MIDE` el número de la
autorización de facturación (`BT-ES-26`), y fuera del anexo, en el articulado
de la orden, dos prohibiciones: las facturas emitidas o interconectadas «no
podrán incorporar otros ficheros integrados o embebidos» (apartado 6 del
artículo 3), salvo la firma de las interconectadas, y las copias fieles
tampoco, sin esa salvedad (apartado 4 del artículo 4).

Antes de dar la lista por vacía se quitó cada elemento de las veintiocho
facturas buenas, uno a uno, y se pasó el validador entero con los esquemas:
33 rutas salían sin una queja. Casi todas son opcionales en el anexo. Tres
eran cosas que la orden pide: el número de la autorización, el «VAT» del
impuesto en las líneas, el desglose y los cargos, y el detalle de un impuesto
cobrado como cargo. Y la suma de retenciones sin ninguna retención pasaba sin
una palabra. Medido antes de tocar nada, sobre `d839f64`:

| Factura | En `d839f64` | Ahora |
|---|---|---|
| una autorización con su número | sin errores | sin errores |
| sin número, a secas o con el número vacío | sin errores | ERROR `SPFE-AUTORIZACION` |
| dos, y la segunda sin número | sin errores | ERROR, que dice cuál |
| un contrato en PDF, o en texto, dentro de un documento | sin errores | ERROR `SPFE-FICHERO-EMBEBIDO` |
| el QR con su imagen dentro | sin errores | ERROR |
| un contrato por su dirección | sin errores | sin errores |
| la original con la firma en un fichero | sin errores | sin errores |
| la copia fiel con la firma en un fichero | sin errores | AVISO |
| la copia fiel con la firma envuelta | los de la firma, que en la prueba no se sostiene | los mismos, y un AVISO |
| la copia fiel con un contrato en PDF | sin errores | ERROR, con el artículo 4 |
| sin «VAT» en la línea, en el desglose o en un cargo | sin errores | ERROR `SPFE-TIPO-DE-IMPUESTO` |
| un cargo con el total del impuesto y sin su detalle | sin errores | ERROR `SPFE-IMPUESTO-O-TASA` |
| la suma de retenciones sin ninguna retención | sin errores | sin errores, y una NOTA |

**Lo que se decidió sin preguntar, y por qué.**

- **La firma en la copia fiel, en AVISO.** El artículo 3 deja ir con la firma
  a las facturas interconectadas; el 4 prohíbe los ficheros a las copias
  fieles sin esa salvedad, y la orden no dice si la firma es uno de ellos.
- **La firma envuelta cuenta como firma.** Un `ds:Signature` dentro del XML
  no es un fichero pegado, pero es la firma que el artículo 3 exceptúa, y se
  trata como la que va en un fichero. Una `cac:Signature` que solo nombra la
  firma, sin llevarla, no es una firma.
- **La firma en un fichero es solo `cac:DigitalSignatureAttachment`**
  (añadido el 09-11-2026). El esquema de UBL 2.1 la define como la firma
  codificada, y a `cac:OriginalDocumentReference`, la otra rama de
  `cac:Signature` que puede llevar un fichero, como el documento al que se
  aplica la firma: un fichero pegado, que da el error como cualquier otro.
  Y si lo que va en el sitio de la firma dice ser un PDF, sale un aviso y
  no un error, porque desde el fichero no se sabe qué es, pero un PDF no es
  como se escribe una firma.
- **Un documento por su dirección no es un fichero dentro**, y no se mira: la
  orden prohíbe incorporar ficheros, no nombrarlos.
- **Si lo que va dentro es un PDF, el error dice dónde va el del primer
  año** (añadido el 19-10-2026, al leer la sección de la Sede). Durante doce
  meses, quien factura más de 8 millones tiene que acompañar cada factura con
  un PDF legible, y lo natural es pegarlo dentro; el Real Decreto 238/2026 lo
  manda por cualquier medio y nunca a la solución pública (disposición
  transitoria segunda, apartado 2). Se reconoce por el tipo
  (`application/pdf`, sin mirar mayúsculas) o por el nombre, y no se dice en
  la copia fiel.
- **El «VAT» que falta es el mismo error que el que no es «VAT».** Las filas
  dicen que «su uso implica» que la ruta tome el valor, como las del desglose
  de los cobros y las de las retenciones, donde faltar ya era un error.
- **La suma de retenciones sin ninguna, en una nota.** La orden deja el
  detalle en `0..n`: sin él no hay con qué comparar la suma, y darla por mala
  sería suponer que lo que falta es el detalle y no la cifra.
- **Lo que la orden deja a la Sede, en lo que no se comprueba.** Las
  especificaciones técnicas, la volumetría y el tamaño máximo de las copias
  fieles (apartado 1 del artículo 3 y apartado 2 del 4) no son el anexo. Con
  `LO_QUE_TODAVIA_NO_SE_MIDE` vacía, la nota tenía que seguir diciendo que eso
  no se mide.

**Lo que salió al medir.** La cifra en negrita del principio de esta parte
decía 25 códigos cuando ya eran 27: la tanda anterior cambió la frase de
debajo y no esa. Ahora una prueba cuenta los códigos que el módulo escribe y
compara las dos cifras de este capítulo.

Desde ese día `LO_QUE_TODAVIA_NO_SE_MIDE` está vacía, y la nota
`SPFE-ALCANCE` deja de decir que falta algo del anexo: dice lo que no se puede
comprobar, con su porqué, y que una factura sin quejas no por eso cumple la
orden. Fuera de la nota quedan el mensaje de anulación y los del anexo II, que
no son facturas: se miden desde el 12-10-2026, con su propia nota (en la
sección siguiente). El detalle y las diecinueve roturas provocadas, en
HALLAZGOS.

### Lo que el auditor encontró en las reglas de la factura

El 12-10-2026, antes de publicar, el auditor rompió `solucion_publica.py`
sobre una copia y miró qué roturas pasaban la suite: pasaban cuatro. Y vio
dos reglas que decían más o menos de lo que dice la orden. Todo reproducido
antes de arreglarlo:

| Lo que pasaba | Ahora |
|---|---|
| un registro mercantil en `BT-30`, o el NIF de otro, pasaba sin una queja: se miraba que estuviera y no qué llevaba | tiene que ser el NIF del vendedor: ERROR con su NIF en `BT-32`, donde la orden lo pide, y AVISO sin él |
| una propiedad «Color» en la línea salía en ERROR | AVISO: la factura interconectada puede llevar contenido adicional que cumpla la norma |
| la ficha de `SPFE-IMPUESTO-O-TASA` decía que la norma «no tiene nada de esto» | dice también que el esquematrón de UBL del CEN avisa de la ruta de `BT-ES-22` (`UBL-CR-558`) |

Las cuatro roturas que la suite no veía: mirar solo el primer cargo de cada
línea, solo la primera entrada del desglose para `BT-119`, la copia fiel con
`true` y no con `1`, y pedir `BT-30` también con «LOC» sin «FC». Cada una
tiene ahora su prueba.

**Lo que se decidió, y por qué.**

- **`BT-30` es el NIF del vendedor**, porque la orden lo describe así:
  «Número de identificación fiscal (NIF) del vendedor». Esa frase se lee al
  importar, y si cambia el módulo no se monta. Vale con el prefijo ES o sin
  él, y se compara con el NIF que el vendedor da en `BT-31` o `BT-32` si
  alguno se lee como NIF español: con uno de otro país no hay con qué
  comparar, y su prefijo ya lo dice `SPFE-NIF`.
- **Sin `BT-32`, un aviso.** Entonces la orden no lo pide, y la norma admite
  en `BT-30` el identificador de cualquier registro oficial.
- **«INFO», en AVISO.** La factura que se emite con la solución pública se
  ajusta al anexo I (apartado 2 del artículo 3), pero la interconectada lo
  lleva «como mínimo» y puede incluir contenido adicional que cumpla la norma
  europea (apartado 3), que deja el nombre libre. Desde el fichero no se sabe
  por cuál de las dos va.
- **`UBL-CR-558`, en la ficha y no en el informe.** Es un aviso del
  esquematrón de sintaxis de UBL (`EN16931-UBL-syntax.sch`, `flag="warning"`),
  y esas reglas no se corren aquí (`test_norma_oficial`): decir una sola haría
  pensar que se miraron las demás. Con el IGIC a cero en CII es distinto,
  porque allí el esquematrón rechaza lo que la norma admite.

**Lo que se dejó como estaba.** El margen de una unidad en la cuota de los
impuestos y tasas, que es el de la cuota del IVA (`BR-CO-17`), y el cero del
IGIC en EDIFACT, que no se dice como no se dicen los márgenes de ese
esquematrón. De lo segundo solo se arregló el comentario de `sintaxis.py`, que
decía «hoy es una».

**En el corpus** no cambia nada: ninguna factura declara la solución pública,
y salen 1346 incidencias antes y después con el validador entero
(`factura.validar`) sin esquemas ni anclas. Provocado once veces, las once en
rojo (en HALLAZGOS).

### Los mensajes de la orden: la anulación y los ocho estados

La orden define nueve mensajes `ApplicationResponse`, cada uno con su tabla y
su `cbc:ResponseCode`: la anulación de una factura o copia fiel
(`CANCELINVOICE`, la segunda tabla del anexo I) y los ocho del anexo II. Son
el pago y el rechazo con sus bajas, que manda el destinatario (`PAYMENT`,
`CANCELPAYMENT`, `REJECTION`, `CANCELREJECTION`), y el cobro y el impago con
las suyas, que el emisor manda si quiere (`SETTLEMENT`, `CANCELSETTLEMENT`,
`DEFAULT`, `CANCELDEFAULT`). Hasta el 12-10-2026 a una respuesta se le miraba
la forma y la firma, y del contenido el informe decía que no se miraba.
Medido ese día sobre `9ce8c0e`, con mensajes escritos aquí y los esquemas de
`web/paquete.zip`, de nueve rotos ocho salían sin una queja:

| Mensaje | En `9ce8c0e` | Ahora |
|---|---|---|
| los nueve, bien escritos | sin errores | sin errores, y la NOTA `SPFE-MENSAJE-ALCANCE` |
| una anulación, un pago o un impago sin su fecha | sin errores | ERROR `SPFE-MENSAJE-FECHA` |
| un pago sin la fecha de vencimiento | sin errores | ERROR `SPFE-MENSAJE-VENCIMIENTO` |
| un rechazo sin motivo, o con el `03` | sin errores | ERROR `SPFE-MENSAJE-MOTIVO` |
| un pago sin el NIF ni el nombre del emisor | sin errores | ERROR `SPFE-MENSAJE-FACTURA` |
| la baja de un pago sin la fecha de la factura | sin errores | ERROR `SPFE-MENSAJE-FACTURA` |
| la anulación escrita como dice el BOE | ERROR `XSD-ORDEN` | el mismo, y sus datos se leen donde los pone la tabla |

**Cómo se reconocen.** Por su código, que es lo que dice cuál es cada uno: la
orden no les da identificador de especificación. Ninguno de los nueve está en
la lista de códigos de respuesta que usa Peppol (la UNCL 4343: `AP`, `RE`,
`AB`…), así que una respuesta de otra red sigue como estaba. El código se lee
letra a letra: `payment` no es `PAYMENT`, y no se mide.

**De dónde sale cada comprobación.** Las tablas se leen del mismo XML del BOE
que el anexo I, con `herramientas/mensajes.py`, y van a
`validador/mensajes_es.py` con su huella: nueve mensajes, 59 filas y la L1 de
motivos de rechazo, que no es la L1 del anexo I. `validador/mensajes.py` las
lee fila a fila al importar, y una fila que no sepa medir, un dato de la
factura que deje de ser obligatorio o un mensaje nuevo hacen que no se
importe. Una prueba vuelve a extraer y exige el mismo fichero, byte a byte.

**Las erratas.** La columna de la ruta trae tres clases de errata de
escritura, que se arreglan al leerla y se cuentan: un renglón partido detrás
de una barra (16), un espacio donde va una barra (1) y una barra doble (1).
Si el BOE corrige una, la cuenta cambia y una prueba salta. Se cuentan
también las celdas con dos rutas (8), la de la fecha y la de su condición,
cada una en su párrafo, que no son una errata: hasta el 12-10-2026 se
contaban entre ellas, porque al leer la celda los dos párrafos se juntan con
un espacio. La tabla de la anulación trae además dos que no tienen una sola
corrección (en «Lo que la orden deja sin escribir», abajo): la factura
colgada de `cac:Response`, cuyos datos se buscan donde los pone el anexo II,
en `cac:DocumentResponse`, y también donde los pone la tabla, para no decir
que faltan cuando están; y el nombre del vendedor dentro de
`cac:PartyTaxScheme`, que el anexo del portal pone en `cac:PartyLegalEntity`,
como el anexo II. En el otro arreglo posible, el
`cbc:RegistrationName` de `cac:PartyTaxScheme`, se encuentra y sale un AVISO.
Las dice la nota de cada anulación, porque un mensaje escrito al pie de la
letra no pasa el esquema. Que las rutas arregladas andan por UBL 2.5, y las dos de la
anulación tal cual no, lo comprueba una prueba con el esquema.

**Lo que se decidió sin preguntar, y por qué.**

- **El NIF, con el prefijo ES o sin él, y con el `cac:TaxScheme` vacío.** Se
  acepta con el prefijo y sin él, y con cualquier `cac:TaxScheme`, también
  vacío, porque la tabla lo pone donde la factura de la orden pone el NIF-IVA
  y el NIF (`BT-31` y `BT-32`) y el esquema exige un `cac:TaxScheme` que
  ninguna tabla da. Si van los dos, se mira cada uno. Uno de otro país sale en
  AVISO, y uno español con el control mal, en ERROR.
- **La fecha de vencimiento, en su propia regla.** Es la única fecha
  obligatoria que va en un `cac:Status`, y es lo que el apartado 1 del
  artículo 7 obliga a comunicar con el pago. Las demás fechas con condición
  son opcionales: si van, con su fecha y una vez.
- **Una fecha por `cac:Status`.** El esquema admite un `cbc:ReferenceDate`
  con varias condiciones, y la tabla pone cada fecha en su `cac:Status`: dos
  condiciones con una sola fecha salen en ERROR, porque no se sabe de cuál es.
- **Lo que la tabla no prevé, en AVISO.** Una condición, un
  `cbc:StatusReason` o un `cbc:ConditionCode` que el mensaje no lleva puede
  ser una errata (`Duedate` por `DueDate`), y entonces lo que quería decir no
  se ha leído; pero el mensaje no está mal por llevar algo de más.
- **Una sola factura en los del anexo II.** Su tabla le da `1..1`; la de la
  anulación, `1..n`.
- **Cada `cac:DocumentResponse` es un mensaje.** Un `ApplicationResponse`
  puede traer varias respuestas, y cada una se mide con su tabla: el `1..1`
  de la factura es de cada una. La orden no dice si cada comunicación va en
  su documento; el apartado 3 del artículo 8 habla de la «relación de
  comunicaciones» admitidas, así que un envío puede llevar varias.
- **Anexo II · SPFE 0.2**. El [borrador técnico de la AEAT](https://www.agenciatributaria.es/static_files/AEAT_Desarrolladores/EEDD/Facturacion-electronica/ReglasNegocio_AnexoDos.pdf)
  pide una sola recepción en cada pago, cobro e impago. El rechazo puede
  coincidir con la expedición de la factura o ser posterior. Se comparan
  fechas AAAA-MM-DD. Si el rechazo es posterior a la emisión del mensaje,
  se avisa para contrastar el envío efectivo con el justificante.
- **Límites**. No se acredita el envío, la existencia de la factura, la
  veracidad de las fechas ni la activación en la AEAT. El total BT-115
  exige disponer de la factura asociada.

**En el informe.** La frase del final dice que se ha mirado «parte de lo que
la orden de la solución pública pide a sus mensajes de anulación y de estado»
solo si a alguno se le midió, y de las demás respuestas, también de las que
van en el mismo documento que un mensaje de la orden, sigue diciendo que su
contenido no se mira. La norma de cada queja es «Anexo II» en las tres que
solo miden estados y «Anexos I y II» en las otras tres. Sin el esquema de `ApplicationResponse`, una respuesta sigue
saliendo SIN COMPROBAR aunque se le haya medido la tabla: su comprobación
principal sigue siendo la forma. Seis códigos nuevos, de 395 a 401. Lo que no
está medido: ningún mensaje real, porque los de las pruebas están escritos
aquí, con las tablas. En el navegador se midió al publicar, en la página de
producción, y sale lo mismo que en la consola (en HALLAZGOS).

### Lo que la orden deja sin escribir, y lo que se decidió el 13-10-2026

Con la orden publicada, cada dato que su anexo no deja claro se midió el
07-10-2026 contra el XML del BOE (el de la huella de arriba) y contra los
esquemas de UBL 2.5, escribiendo cada variante y validándola. El 13-10-2026 se
decidió qué hacer con cada uno, y esto es lo decidido y en qué se apoya:

| Qué no está claro | Lo medido | Qué se hace aquí, y en qué se apoya |
|---|---|---|
| La ruta del mensaje de anulación del anexo I (`CANCELINVOICE`; la tabla se titula «Mensaje de anulación» y los artículos 3.5 y 5 lo llaman «mensaje de baja») | Toda la factura anulada cuelga de `cac:Response/cac:DocumentReference`, y en UBL 2.5 `cac:Response` no lo admite, mientras que `cac:DocumentResponse` lo exige: al pie de la letra, el esquema la rechaza. Los ocho mensajes del anexo II cuelgan lo mismo de `cac:DocumentResponse/cac:DocumentReference` | Los datos se buscan en los dos sitios, para no decir que faltan cuando están, y la forma la dice `XSD-ORDEN`. El anexo del portal del 21-10-2026 la pone en `cac:DocumentResponse` |
| Dónde va el nombre del vendedor en esa misma anulación | `cac:PartyLegalEntity` no puede ir dentro de `cac:PartyTaxScheme`, y caben dos rutas válidas: `cac:IssuerParty/cac:PartyLegalEntity/cbc:RegistrationName`, la del anexo II, y `cac:IssuerParty/cac:PartyTaxScheme/cbc:RegistrationName` | En `cac:PartyTaxScheme/cbc:RegistrationName` se encuentra, y sale un AVISO de `SPFE-MENSAJE-FACTURA`: el anexo del portal lo pone en `cac:PartyLegalEntity`, como el anexo II |
| Qué `cac:TaxScheme/cbc:ID` lleva el NIF del vendedor en los nueve mensajes de estado (la anulación y los ocho del anexo II), y si va con «ES» | Va en `cac:IssuerParty/cac:PartyTaxScheme/cbc:CompanyID`; `cac:PartyTaxScheme` exige `cac:TaxScheme` y ninguna fila lo da: sin él, el esquema rechaza los nueve | El NIF se acepta con «ES» y sin él, y el `cac:TaxScheme` puede ir vacío, que el esquema admite. Criterio de la casa |
| Si en `BT-ES-8` va la suma de las cuotas | La fila pide el mismo importe en `cac:AllowanceCharge/cac:TaxTotal/cbc:TaxAmount` y en su `cac:TaxSubtotal`, y `BG-ES-2` es `0..n` dentro de cada cargo; `cac:AllowanceCharge` admite un solo `cac:TaxTotal` con un solo `cbc:TaxAmount`. Con dos impuestos en el mismo cargo no se puede cumplir | La cuota de esos cargos no se compara, porque ningún texto publicado dice qué va. NOTA hasta el 24-10-2026, y desde entonces AVISO (abajo) |
| El `ProfileID`: el de `BT-23`, con `ubl:`, o sin él | `BT-23` es el único sitio del XML con `specification:ubl:schema:`; los calificadores de L7, L8 y L10 van sin `ubl:` | `SPFE-PROCESO`: sin `ubl:`, limpio; el del BOE, AVISO. Hasta ese día era al revés. El anexo del portal lo escribe sin `ubl:` |
| El entorno de pruebas (PRE) como contraste | El artículo 11.1 exige certificado para «la utilización de la solución pública», y la orden no nombra ningún entorno de pruebas ni servicio de validación aparte del envío | No se usa, porque aquí no hay certificado. Se mide contra el BOE, el anexo del portal y los ejemplos publicados de la AEAT |
| El formato del código único | El artículo 6 lo remite al anexo I, y el anexo I no lo trae: ni orden, ni separador, ni formato de fecha, ni qué NIF (`BT-31` con «ES» o `BT-32` sin él), ni si serie y número son el `cbc:ID` entero. El título del artículo habla de su «inserción en la sintaxis de la factura», y no hay campo para él | `codigo_unico.py` y sus reglas `CU-`: los tres datos por separado, la fecha en AAAA-MM-DD, el NIF con ES o sin él y `BT-1` como la serie seguida del número, sin separador, como en VeriFactu, con su tope de 60 caracteres. Criterio de la casa |
| Si los calificadores de L7, L8 y L10 se escriben delante del valor | Las filas dan solo el valor («usar «QR»» en `BT-122`, «usar «SUPL»» en `BT-ES-10`, «INFO» en `BT-160`) y cada lista trae aparte su calificador | `SPFE-CALIFICADOR`, nuevo: se espera el calificador seguido del valor, que es lo que dice de qué lista es; el valor solo sale en AVISO, una vez por factura, y se sigue reconociendo para medir lo demás. Criterio de la casa |

Hay además dos erratas menores, y rutas que tienen una sola corrección
posible, que aquí se leen corregidas: en `BT-ES-5`, `cbc:ServiceTypeCode`
cuelga de `cac:ServiceProviderParty` y no de su `cac:Party`; en `BT-ES-6` a
`BT-ES-9` sobra `cac:Invoice` y `cac:TaxSubTotal` es `cac:TaxSubtotal`; en
`BT-ES-23` y `BT-ES-24`, `/in:invoice` es `/in:Invoice`. El anexo del portal
las corrige (abajo). Las dos erratas: el grupo `RECT:IMPORTES` es `0..5` y
`BT-3` habla de «hasta tres grupos», y desde el 13-10-2026 se lee uno por
código de L2.C, que tiene tres: un código repetido sale en AVISO, y más de
cinco sigue en ERROR. Y la descripción de `BT-48`, el NIF-IVA del comprador,
dice «del vendedor», una errata a la vista (`BT-48` es el comprador en la
norma europea): desde ese día el prefijo ES del comprador va en ERROR, como el
del vendedor.

El registro de las consultas hechas a la AEAT, sus respuestas y
lo que se decidió con ellas no se versiona: se conserva en
el registro privado de correspondencia. Lo que se publica cita solo lo que
cualquiera puede leer; lo decidió el titular el 06-11-2026, y lo vigila
`tests/test_sin_correos_privados.py`.

### El anexo del portal, del 21-10-2026

El 21-10-2026 la AEAT subió los anexos I y II a la página de la solución
pública de su Portal de Entidades Desarrolladoras, como `A1-Proyecto-OM-FE.pdf`
y `A2-Proyecto-OM-FE.pdf`. El nombre conserva el *Proyecto*, pero no es el
borrador de abril: lleva los 29 `BT-ES` del BOE con su numeración. Se midió el
24-10-2026. El anexo I se pasó a texto con `pdftotext -layout`, se comparó
renglón a renglón con el del BOE, y cada errata medida en el BOE se buscó en
él:

| Qué | BOE | Portal, 21-10 |
|---|---|---|
| `BT-23`, el proceso | con `ubl:` | sin `ubl:` |
| `BT-48`, la descripción | del vendedor | del comprador |
| `BT-ES-5`, `cbc:ServiceTypeCode` | bajo `cac:Party` | bajo `cac:ServiceProviderParty` |
| `BT-ES-6` a `BT-ES-9` | con `cac:Invoice` y `cac:TaxSubTotal` | `/in:Invoice/cac:AllowanceCharge/cac:TaxTotal/cac:TaxSubtotal/…` |
| `BG-ES-2`, impuestos o tasas por cargo | `0..n` | **`0..1`** |
| `BT-ES-23` y `BT-ES-24` | `/in:invoice` | `/in:Invoice` |
| `BG-24` de `RECT:IMPORTES` | `0..5` | **`0..3`** |
| La anulación | la factura en `cac:Response`, el nombre en `cac:PartyTaxScheme` | la factura en `cac:DocumentResponse`, el nombre en `cac:PartyLegalEntity` |
| `BT-10` | `0..n` | `0..n`: la errata sigue |

Corrige las rutas, la anulación, `BT-48` y el `ProfileID`, y cambia dos
cardinalidades: un solo impuesto o tasa por cargo, y tres importes
rectificados. Los tres de `BT-3` y los tres códigos de L2.C casan ahora
con el grupo.

El anexo II del portal, comparado palabra a palabra con el del BOE, solo
cambia la maquetación: la barra doble de `cac:Response//cac:Status` sigue en
una de sus rutas. Los niveles de sus filas no se compararon.

**Qué cambió aquí.**

- `SPFE-IMPUESTO-O-TASA`, con más de un impuesto en un cargo, pasa de NOTA a
  AVISO. No es un error porque el BOE lo admite; el anexo del portal no. La
  cuota
  de esos cargos sigue sin compararse.
- `SPFE-RECTIFICATIVA`: el aviso de un código repetido decía que el grupo
  quedaba en `0..1`, y el anexo publicado le da `0..3`. La regla no
  cambia: con tres códigos, cuatro o cinco grupos ya repiten uno y salen en
  ese aviso, y más de cinco sigue en ERROR.
- Los textos de la anulación y del nombre del vendedor dicen que el anexo
  del portal ya lo escribe así, y el aviso del `ProfileID` del BOE lo dice
  también.

**Lo que no cambia.** Las tablas salen del BOE: `cius_es` se genera de su
XML, que es la norma, y el anexo del portal no es la orden. Si la AEAT
publica en el BOE una corrección de errores, `cius_es` se regenera y el
módulo deja de importar en cada fila que cambie. Los PDF del portal se
guardan en el archivo privado, con su SHA-256.

[Volver al índice técnico](../REFERENCIA.md)
