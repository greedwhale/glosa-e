# Comparación de Facturae y UBL

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md) · [Reglas SPFE](spfe.md)

## La copia fiel, y el número que cambia

Hasta el 07-10-2026 este apartado se titulaba «La copia fiel, y los dos números
que cambian»: el recargo de equivalencia era el segundo, y con la orden ya no
lo es (abajo). Las familias se escribieron contra el anexo de abril; donde la
orden dice otra cosa, la fila lo dice con fecha.

Quien no emita por la solución pública tiene que mandarle una **copia fiel** en
UBL de cada factura, a la vez que la emite. El original sigue siendo el que es
—Facturae, CII, EDIFACT— y a la AEAT viaja una copia escrita en otra sintaxis.
Esa traducción **no la publica nadie**: ni la orden ni el portal de la AEAT la
traen. La regla que decide el tono es de la orden (artículo 4.2): la copia
lleva los conceptos del original «que tengan correspondencia semántica
equivalente», y lo que no la tenga no tiene campo del anexo contra el que
comprobarse. Es decir, que a la copia
le falte algo del original no es el fallo de nadie. Por eso todo lo que sale de
`validador/copia_fiel.py` es **NOTA**.

**Por dónde se empezó, y por qué por ahí.** Midiendo, el 20-09-2026, qué llevan
de verdad las facturas que hay aquí. Lo primero que salió fue la asimetría
entre sintaxis:

| Sintaxis | Facturas miradas | Rutas del mapa | Caminos con datos que el mapa no lee |
|---|---:|---:|---:|
| CII | 20 | 100 | **12**, todos términos europeos conocidos |
| Facturae | 14 | 50 | **67** |

Y dentro de esos 67, lo que decidió el orden de trabajo: no es que falten
datos, es que **cambia una cifra**. El esquema de Facturae define su total como
la base más los impuestos repercutidos **menos los retenidos**, y `BT-112` es
la base más las cuotas, sin restar nada. Quien copie campo a campo pondrá en la
copia un total que no es el suyo, y un número equivocado no se ve, mientras que
un hueco sí.

**Hasta el 07-10-2026 aquí se contaban dos cifras, y la otra era la cuota.** El
total de impuestos repercutidos de Facturae incluye el **recargo de
equivalencia**, y se escribió que `BT-110` no lo lleva, porque el borrador de
abril le daba al recargo un grupo propio. La orden no tiene ese grupo: el
recargo va en el desglose del IVA, `BG-23` —«También proporcionará información
sobre el desglose del recargo de equivalencia, en su caso»—, con su cuota en
`BT-117` y su tipo en `BT-119`, y con la categoría `N` de L4. Y como la orden
exige ajustarse a la EN 16931 (artículo 3.1), cuya BR-CO-14 hace de `BT-110` la
suma de los `BT-117`, la cuota total de la copia **lleva el recargo**, igual que
la de Facturae, y `BT-112` es la base más esas cuotas. De las dos cifras, al
copiar una Facturae solo cambia el total, y solo por la retención.

**Cuántas facturas están en ese caso: 6 de las 14**, las seis que llevan
retenciones. Cuatro llevan recargo, las cuatro dentro de las seis, y el recargo
ya no cambia ninguna cifra. Dos llevan suplidos.

**La segunda familia: lo evidente**, escrita el mismo día. Se llama evidente
porque casi todas sus filas son «llega igual» —la calle, la población, el
código postal, la provincia, el país, el teléfono y el correo pasan de un campo
a otro sin discusión, y el anexo los recoge uno a uno—. Se escribió entera por
las tres que estaban escondidas entre ellas, que no son evidentes y sí son
frecuentes:

| Lo que no era evidente | De 14 | Qué pasa |
|---|---:|---|
| La **serie** va pegada al número | 8 | el anexo tiene **un solo campo**, `BT-1`, «número y serie de la factura», y Facturae tiene dos. Nadie dice cómo se juntan: aquí se pegan sin separador, que es como los junta el código único del RD 238/2026 |
| La dirección **de fuera de España** junta código postal y población | 3 | `PostCodeAndTown` es un campo y la copia pide dos. Ni el esquema de Facturae ni el anexo dicen por dónde se corta la cadena |
| El **periodo de facturación** no estaba en el anexo | 9 | la norma tiene `BG-14` y el anexo de abril no lo recoge, aunque el esquema de Facturae lo hace obligatorio en las recapitulativas. La orden sí lo recoge, desde el 05-10-2026: «PERIODO DE LA FACTURA RECAPITULATIVA», `0..1`, con `BT-73` y `BT-74` |

Y lo que se queda en el original, que no lo dice nadie: el **idioma** (11 de
14), el **lugar de expedición** (8), y el fax, la página web y el CNAE de las
partes (5). Salen en **una sola nota** con la lista entera, no en cinco notas
seguidas: los importes con su cifra —uno que se queda fuera ya no cuadra con
ningún total de la copia— y los demás solo nombrados.

**La tercera familia: las líneas** (21-09-2026): lo que se factura, con su
cantidad, su precio y su IVA. Es la más larga de las tres y la que más se queda
fuera, pero lo que la hace útil son tres filas que desde los totales no se ven:

| Lo que esconde una línea | De 14 | Qué pasa |
|---|---:|---|
| El **identificador de línea** no existe | 14 | `BT-126` es obligatorio en el anexo y Facturae no tiene ninguno. Su esquema da `SequenceNumber`, pero significa otra cosa —el orden de la línea en un pedido— y 11 de las 14 no traen ni uno. Lo pone quien copia, y tiene que ponerlo **siempre igual**: si la misma factura se copia hoy con las líneas numeradas de una manera y mañana de otra, las dos copias dicen cosas distintas del mismo original |
| La **unidad de medida** es de otra lista | 11 | Facturae tiene la suya, 36 códigos de dos dígitos, y la norma pide UN/ECE, recomendaciones 20 y 21. De esos 36: 13 llevan el europeo en su propia etiqueta y valen tal cual, 16 lo llevan pero necesitan una `X` delante —los de embalaje—, 1 solo cuadra en mayúsculas y **6 no lo llevan**. Entre esos seis está `01`, «Units», que es justo el que escriben las 18 líneas medidas aquí: en la copia es `C62`. Viaja como atributo de la cantidad, y en el anexo de abril ni siquiera tenía fila: `BT-130` no estaba. En la orden sí está, desde el 05-10-2026, y obligatorio (`1..1`) |
| El **importe neto** se puede copiar del campo de al lado | 6 | `BT-131` es `GrossAmount` y no `TotalCost`, aunque el nombre invite a lo contrario. El esquema define `TotalCost` como cantidad por precio y `GrossAmount` como «TotalCost − DiscountAmount + ChargeAmount», y lo que la norma pide es el importe **después** de los descuentos de la línea |

Y lo que el anexo no pide de una línea: la **nota** (6 de 14), el **código de
artículo** (3) y la **fecha de la línea** (3). No sacan nota, y es la misma
regla de siempre: lo que llega no se cuenta, aunque no lo mire nadie.

**Las referencias que Facturae mete dentro de la línea** —pedido, contrato,
expediente, albarán— no son de esta familia a propósito: son las mismas que las
del documento, el anexo tampoco las recoge, y partir esa historia en dos sería
contarla dos veces a medias. Van con la sexta, dos apartados más abajo, donde
se ve que lo de «dentro de la línea» es justamente el problema.

**La cuarta familia: los cargos y las minoraciones** (21-09-2026). Facturae los
pone en dos sitios —dentro de la línea y sobre el total— y la norma también, así
que la mayor parte pasa sin discusión: el importe, el texto del motivo y las tres
sumas. Lo que no pasa es el IVA de los generales:

| Lo que esconde un descuento | De 14 | Qué pasa |
|---|---:|---|
| El **general no lleva IVA propio** | 6 | la norma agrupa las minoraciones y los cargos del documento **por categoría de IVA** —`BT-95` y `BT-96` van dentro del grupo, `BT-102` y `BT-103` en el de cargos— y Facturae los aplica antes del desglose, sobre la base entera. Con una sola categoría la cuenta está forzada y basta con escribirla; **con dos o más hay que repartir** cada descuento entre ellas, y no lo dice ningún texto: a prorrata de la base de cada una es lo único que deja cuadrar el desglose de la copia. Aquí pasa en 1 de las 14 |
| El **porcentaje no tiene sitio** | 12 | Facturae define el descuento con un porcentaje y un importe, y el anexo no recoge ni el porcentaje —`BT-94`, `BT-138`— ni la base sobre la que se calcula —`BT-93`, `BT-137`—. A la copia llega el importe, que es lo que cuadra las cuentas; de dónde salía, no |
| El **código del motivo** tampoco | 0 | `BT-98`, `BT-105`, `BT-140` y `BT-145` no están en el anexo, y aquí no se pierde nada porque Facturae tampoco los tiene: escribe el motivo en texto, y ése sí pasa |

Y un cabo de la familia anterior que se cierra aquí: un descuento de línea hay
que escribirlo **dos veces** en la copia —como grupo `BG-27` y restado dentro de
`BT-131`—, que es exactamente la cuenta que hace `GrossAmount` en Facturae.

**La quinta familia: el pago** (21-09-2026). Aquí está el choque más feo de
toda la tabla, y no se ve sin abrir las dos listas a la vez:

| Lo que esconde el pago | De 14 | Qué pasa |
|---|---:|---|
| El **medio de pago** dice otra cosa | 12 | Facturae tiene 19 códigos propios y la norma pide UNCL4461. Medido contra la lista que trae el esquematrón oficial: **los 19 existen también en UNCL4461** —diez tal cual, y los nueve que empiezan por cero en cuanto se les quita—, así que copiar el dígito no da un error: da un código válido que dice otra cosa. El `19` de Facturae es la tarjeta y el `19` europeo es un abono de cámara de compensación; el `04` es la transferencia y el `4` europeo es la reversión de un adeudo. Glosa traduce **cinco**, las que se sostienen por nombre, y de las demás dice que hay que elegirlas |
| **Varios vencimientos** no caben | 0 | `Installment` es `maxOccurs="unbounded"` en Facturae y el anexo tiene `BG-16` con cardinalidad 0..1 y una sola fecha en `BT-9`. Hay que elegir cuál viaja. **Ninguna de las 14 de aquí trae más de uno: el corte existe y no se ha visto**, así que se prueba provocado |
| La **cuenta de cargo** no está en el anexo | 8 | `BT-91` es término de la norma y el anexo no lo recoge —y la traen más facturas que la de abono, que sí viaja— |
| La **dirección de la sucursal** no viaja | 8 | de la cuenta, la norma se queda con el identificador y, como mucho, el BIC. Sale en la nota de lo que se queda en el original |

**La sexta familia: las referencias** (22-09-2026). Es la única que se
escribe sabiendo de antemano que casi nada llega, y aun así es de las que más
falta hacían, porque lo que se pierde no lo avisa ninguna regla:

| Lo que pasa con una referencia | De 14 | Qué pasa |
|---|---:|---|
| **Ninguna tiene campo** en la copia | 8 | Facturae sabe llevar siete referencias —el pedido y el contrato, cada uno del emisor y del receptor, el expediente, el albarán y el número de línea del pedido— y el anexo **no recoge ni una**: de `BT-11` a `BT-19` no hay ninguna, ni tampoco `BT-132`, ni en el anexo de abril ni en el de la orden. Se omiten o van en una extensión, y no las valida nadie |
| Queda **un hueco libre**, y no es para ellas | — | el anexo sí conserva una referencia de documento: `BT-10`, «un identificador asignado por el comprador para especificar rutas internas de la factura». Es el único sitio donde cabría algo, y meter ahí el pedido deja una copia válida que dice otra cosa: el mismo fallo que copiar el dígito del medio de pago. Lo que en Facturae sí encamina —los centros administrativos— tiene sus propios campos españoles, `BT-ES-9`, `BT-ES-10` y `BT-ES-11` |
| Viven **dentro de la línea** | 8 | y la norma las pone en el documento. Ninguna de las 14 escribe una referencia en la cabecera, aunque el esquema lo permita: las 8 que traen alguna la traen en la línea, y **3 traen más de un albarán distinto**, así que este corte, al revés que el de los vencimientos, sí se ha visto |
| Las **fechas** no existen para la norma | 3 | Facturae le pone fecha a cada referencia —seis en total, contando la del albarán— y para la norma una referencia es un identificador suelto: ninguna de `BT-12` a `BT-17` lleva fecha al lado |
| La **factura anterior** pide una fecha que no hay | 0 | `BG-3` es el único grupo de referencia que sí viaja, y el anexo pone `BT-26` —la fecha de expedición de la referenciada— en **1..1**, donde la norma europea no obliga. La factura asociada de Facturae no lleva ninguna, y la rectificativa solo está obligada a escribir la suya con los criterios 01 y 02: sin fecha no se monta el grupo. Ninguna de las 14 se refiere a otra factura, así que se prueba provocado |
| El **adjunto** no cabe, y el grupo está ocupado | 2 | `BT-125` no está en el anexo, ni en el de abril ni en el de la orden, y el grupo donde iría, `BG-24`, lo usa para otra cosa: el **QR fiscal** —con valores fijos y la dirección aparte, en `BT-ES-47` en abril y en `cbc:UUID` en la orden— y el número de la **autorización** del Departamento de Gestión Tributaria. Las dos son contenido que la factura no tiene: las pone quien copia, sacándolas de su sistema. Desde la orden, `BG-24` lleva además los datos de la rectificativa: `RECT:TIPO`, `RECT:MODALIDAD` y `RECT:IMPORTES` |

De propina, el que cierra el cabo de la tercera familia: `SequenceNumber`, el
que no servía como identificador de línea, es `BT-132` —la línea **del
pedido**—, que tampoco está en el anexo. El esquema lo declara `xs:double`, así
que las tres facturas que lo traen escriben `1.0` y `2.0`: una referencia con
decimales.

**La séptima familia: el desglose del IVA** (22-09-2026). Base, cuota y tipo
llegan igual. Lo caro es lo otro:

| Lo que esconde el desglose | De 14 | Qué pasa |
|---|---:|---|
| Al **0 %** no se sabe de qué categoría es | 3 | `BT-118` es obligatorio y el código de impuesto de Facturae dice **qué impuesto** es, no de qué categoría. A tipo positivo la deducción está forzada —IVA a tipo positivo es la `S`—; un cero puede ser `E`, `O`, `Z`, `K`, `G` o `AE`. Lo único que lo estrecha es la fiscalidad especial de la línea, y solo a dos: su `01` es la `E` y su `02` es la `O` |
| El **motivo de la exención** está en prosa | 3 | la norma lo quiere colgando de la entrada del desglose y Facturae lo escribe en texto libre dentro de la línea, precedido del código del impuesto —lo manda su propio esquema: «07 exenta por…»—. Hay que **leer esa cadena**, y ni el prefijo es fiable: la muestra oficial del Ministerio no lo escribe. Y si no se lee, el motivo no llega por ningún otro sitio, porque `BT-127` no está en el anexo. En la copia deja de ser opcional en cuanto la categoría es `E`: lo exige `BR-E-10` |
| El **código del motivo** no existe en Facturae | 0 | el anexo pide la lista **CEF VATEX** —solo `VATEX-EU` y `VATEX-ES`—, en el desglose y en la línea. Facturae escribe prosa: el código lo elige quien copia |

Y una fila que hasta el 22-09-2026 estaba **mal** y se ha corregido: la **clave
de régimen**. Decía que era `SpecialTaxableEventCode` y que llegaba a `BG-32`.
No lo es. La clave de régimen es la lista L3A y el anexo la pide **obligatoria**,
una o dos por línea; `SpecialTaxableEventCode` solo distingue dos casos —`01`
«sujeta y exenta» y `02` «no sujeta»— y en L3A el `01` es «operación de régimen
general», que es lo contrario. El mismo dígito diciendo lo otro, como en el
medio de pago. Las 3 facturas de aquí que traen fiscalidad especial traen el
`01`.

**La octava familia: la cabecera** (22-09-2026). Es la que más «lo pone quien
copia» tiene, y no por casualidad: la cabecera es donde la copia se identifica a
sí misma, y eso no está en el original.

| Lo que esconde la cabecera | De 14 | Qué pasa |
|---|---:|---|
| La **moneda del IVA** no hay que copiarla | 14 | y es el único caso de toda la tabla en el que el fallo es copiar **de más**. `TaxCurrencyCode` es obligatorio en Facturae y repite la moneda de la factura; `BT-6` solo tiene sentido cuando el IVA se contabiliza en otra. En cuanto se escribe, `BR-53` exige `BT-111` —la cuota en esa moneda—, que Facturae no lleva: lleva el tipo de cambio. Copiar el campo por estar escrito deja una copia que **no cumple la norma** por un dato que no aportaba nada |
| El **tipo de factura** se arma con tres campos | 14 | `BT-3` sale de `InvoiceDocumentType`, de `InvoiceClass` y de `FileHeader/InvoiceIssuerType`, que está fuera de la factura y es lo que separa la 380 de la **389** y la 384 de la **471**. Las 14 de aquí son `FC` + `OO`, o sea 380 |
| La **especificación** la escribe quien copia | 14 | `BT-23` y `BT-24` son obligatorias y de valor fijo: el proceso (`urn:aeat:names:specification:ubl:schema:profile:B2B`, fijo, ni siquiera distingue el B2G) y la especificación que sigue el documento (`urn:cen.eu:en16931:2026#conformant#urn:aeat.es:spfe:1.0.0:extended`). Son los de la orden; hasta el 07-10-2026 aquí estaban los de abril, que terminaban en `…:schema:B2B` y `…:CIUS-ES-SPFE:1.0.0`. Una factura no dice eso de sí misma |
| Cinco **huecos** sin origen | — | `BT-10`, `BT-20`, `BT-21`, `BT-114` y `BT-166` son opcionales y Facturae no tiene ninguno: la referencia interna del comprador, las condiciones de pago, el código de la nota, el importe de redondeo y la hora de expedición. Lo correcto es dejarlos vacíos; el fallo no es olvidarlos, es rellenarlos con lo que más se les parezca |

**La novena familia: las partes** (22-09-2026). Las direcciones y los contactos
ya estaban en la segunda. Lo que quedaba es quién es cada uno, y la nota sale de
la fila que menos se espera:

| Lo que esconde una parte | De 14 | Qué pasa |
|---|---:|---|
| El **nombre de una persona física** va en tres campos | 7 | `Name`, `FirstSurname` y `SecondSurname`, y en la copia va en uno solo y obligatorio. Nadie dice en qué orden ni con qué separador: no es lo mismo «Juana Mauriño» que «Mauriño, Juana» para quien busque la factura por su titular. Y quedarse solo con el nombre —que es lo que hace el validador para **leer** la factura, porque pegarle los apellidos sería inventar un formato— aquí perdería dos apellidos |
| Los **datos registrales** son seis campos | 8 | libro, registro, hoja, folio, sección y tomo, y `BT-33` es una línea de texto libre. Hay que redactarla, no copiarla |
| El **NIF** es la fila que mueve la orden | 14 | en Facturae es un solo campo por parte, y la orden publicada el 05-10-2026 da dos sitios a cada una: el vendedor en `BT-31`, con «VAT» y el prefijo de España, o en `BT-32` con esquema «LOC» y `@schemeID` «FC»; el comprador en `BT-48` con «VAT» o en `BT-47` con «LOC» y «FC». `BT-31` ni estaba en el anexo de abril. Hasta el 07-10-2026 esta fila decía que el texto nuevo la movería seguro, con lo anunciado el 10-09-2026 |
| El **nombre comercial** no está en el anexo | 8 | ni `BT-28` ni ninguno de los identificadores de las partes. De las dos, el anexo se queda con el nombre y el NIF |

Lo que dice el módulo, con los importes al lado:

| Nota | Cuándo sale | Qué dice |
|---|---|---|
| `COPIA-TOTAL` | hay retenciones | el total de la copia es la base más las cuotas, sin restar la retención |
| `COPIA-SERIE` | la serie trae texto | en la copia, el número de la factura es la serie y el número juntos |
| `COPIA-DIRECCION` | hay dirección de fuera de España | el código postal y la población hay que partirlos en dos campos |
| `COPIA-PAGO-MEDIO` | hay medio de pago | el código es de la lista de Facturae y en la europea significa otra cosa |
| `COPIA-VENCIMIENTOS` | hay más de un vencimiento | en la copia cabe uno |
| `COPIA-CARGO-IVA` | hay descuentos o cargos generales | en la copia van agrupados por categoría de IVA, y aquí no la llevan |
| `COPIA-LINEA-UNIDAD` | una línea trae unidad de medida | el código es de la lista de Facturae y la copia pide uno de UN/ECE |
| `COPIA-LINEA-NETO` | `TotalCost` y `GrossAmount` no valen lo mismo | el importe neto de la línea es el segundo, no el primero |
| `COPIA-MONEDA-DEL-IVA` | hay moneda de contabilización del IVA | en la copia no debe ir si repite la de la factura: pide `BT-111` |
| `COPIA-DESGLOSE-CERO` | hay una entrada al 0 % | la copia necesita una categoría que el código de impuesto no dice |
| `COPIA-NOMBRE` | una parte es persona física | su nombre va en tres campos y en la copia va en uno |
| `COPIA-REFERENCIAS` | hay pedido, contrato, expediente o albarán | ninguna tiene campo en la copia, y el hueco que queda libre no es el suyo |
| `COPIA-FACTURA-PREVIA` | se refiere a otra factura | el número va con su serie, y la fecha de la referenciada es obligatoria |
| `COPIA-SUPLIDO` | hay suplidos | son `BT-179` y `BT-180`, de la edición de 2026: la orden los pone en el `BG-34` de los cargos en nombre de un tercero, con «SUPL» en `cac:CollectionInvoiceLine/cbc:ID`, y no les da ruta |
| `COPIA-SIN-SITIO` | hay algo que no viaja | la lista de lo que se queda en el original |

Hasta el 07-10-2026 había una nota más, `COPIA-CUOTA`, que salía con recargo de
equivalencia y decía que la cuota de la copia no lo lleva porque el anexo le
daba grupo propio; y `COPIA-TOTAL` salía también con recargo, no solo con
retenciones. Con la orden el recargo va en el desglose del IVA y la cuota de la
copia lo lleva (arriba, al principio del apartado), así que la una desaparece y
la otra sale solo cuando hay retenciones.

Sobre las 14 facturas de aquí: **las 14 sacan alguna nota**. Eran 11 hasta la
tercera familia, y las tres que callaban no eran facturas más limpias: eran las
que no tocaban ningún concepto de los once primeros. Todas tienen líneas. El
ejemplo publicado `ejemplos/fe-0001.xml` saca cinco —su serie, su idioma, la
unidad de su línea, su medio de pago y su moneda del IVA— y sigue saliendo
conforme, porque ninguna es un error.

**La tabla se escribe entera, con el porqué de cada fila**, en
`CORRESPONDENCIAS`: **107 conceptos** que nombran **los 33 campos españoles y
104 de los 116 términos europeos** de la orden, cada uno con lo que le pasa y
de dónde sale esa decisión. Hasta el 11-10-2026, con el anexo de abril, eran
97 que nombraban 92 de 104 europeos; ese día, 98 que nombraban 96 de 116; y el
13-10-2026, antes de mirar los españoles, 100 que nombraban 102. Los 12
europeos que quedan sin nombrar no son un hueco: son **los grupos**,
contenedores (`BG-4` a `BG-9`, `BG-22`, `BG-25`, `BG-29` a `BG-31` y `BG-33`).
Lo que se deja vacío a propósito sí tiene fila, la de los huecos: `BT-154`, la
descripción del artículo, `BT-149`, la cantidad a la que se aplica el precio,
y siete campos más que Facturae no tiene.

Los siete términos que la orden trae y el borrador no se miraron el
13-10-2026. El NIF va como NIF-IVA (`BT-31`), con el prefijo ES que Facturae
no escribe, o como NIF, y entonces el del vendedor va dos veces (`BT-32` y
`BT-30`); el del comprador, en `BT-48` o en `BT-47`, que la orden reutiliza.
La unidad de medida es `BT-130`, y no `BT-129` como decía la fila con abril.
La base de un impuesto de la línea que no es IVA es `BT-142`: en la copia ese
impuesto va como cargo de la línea, con un código de la L9 que Facturae no
tiene (su 07 vale para todos los impuestos especiales). Y el tipo de cambio es
`BT-167`, que se queda en «no se sabe»: en qué elemento va y en qué sentido se
lee lo dice `UNE-CEN/TS 16931-3-2:2026`, que aquí no está.

Los 33 campos españoles (`BT-ES-` y `BG-ES-`) se miraron el mismo día. Casi
todos tienen origen en la factura, y muy pocos llegan tal cual:

- **las retenciones** van en su grupo, pero el concepto de cada una
  (`BT-ES-21`, de la L5: siete supuestos del reglamento del IRPF, tres del de
  Sociedades y «Otros») no está en Facturae, que dice qué impuesto se retiene
  y no por qué;
- **un impuesto que no es IVA** va como cargo, en la línea o en el documento y
  nunca en los dos sitios, porque los dos suman a la base;
- **los anticipos** no van enteros a `BT-113`: la orden aparta los que
  devengaron el IVA, y la fecha de pago (`BT-ES-2`) es una sola, y solo si la
  factura quedó pagada;
- **la rectificativa**: el motivo de Facturae dice qué dato estaba mal, y la
  L2.A al amparo de qué artículo. Se traducen el 82, el 83 y el 84 (R1) y el
  85 (R2); el R3, los créditos incobrables, no tiene código en Facturae;
- **el indicador de copia** (`BT-ES-1`) es siempre «true» en una copia fiel, y
  no sale de `InvoiceClass`, que tiene su propia «copia» y habla de otra cosa.

Dos no salen de ninguna parte, la minoración en nombre de un tercero y la
situación del inmueble, y van a la fila de los huecos. Al mirarlos salieron
dos frases de la tabla que ya no eran verdad: la del tipo de factura contaba
las 14 de aquí como 380, y una la expide el destinatario (389); y la del
nombre comercial daba `BT-30` y `BT-47` por no recogidos, cuando la orden los
recoge para el NIF.

Los estados son nueve, y los cuatro que fueron añadiéndose
familia a familia son los que no se pueden juntar con ningún otro sin borrar
justo lo que hay que decidir:

| Estado | Qué significa | Ejemplo |
|---|---|---|
| llega igual | mismo dato, mismo sitio | la población, `BT-37` |
| llega, pero en la extensión española | el anexo le da grupo propio | las retenciones |
| llega con otro número | el importe de la copia no es el de la factura | `BT-112` |
| **llega, pero cortado de otra manera** | el dato viaja entero y los campos no se cortan igual en los dos formatos | la serie, que se junta; el código postal de fuera, que se parte |
| **llega, pero el anexo no lo pide** | la norma tiene el término y el anexo no lo lista: llega y no lo mira nadie | la persona de contacto; el porcentaje del cargo del documento |
| **llega, pero el código es de otra lista** | el campo existe en los dos sitios y el valor no vale: cada formato lo escribe con su vocabulario | la unidad de medida, `01` frente a `C62` |
| **no está en la factura: lo pone quien copia** | el anexo pide un campo que Facturae no tiene | el identificador de línea |
| no tiene sitio | se queda en el original | el idioma |
| no se sabe todavía | lo desbloquearía una ruta para `BT-179`, que tampoco da la orden publicada | el total a pagar |

Tres filas siguen en «no se sabe» a propósito: el total a pagar (la misma duda
de `SPFE-TOTAL-A-PAGAR`), los importes retenidos que no son de impuestos y el
tipo de cambio. Los suplidos salieron de aquí el 07-10-2026, al leer la orden.

Y tres cepos, porque una nota cuyo porqué ya no está escrito es peor que no
tenerla:

- si alguien quita una fila de la tabla y deja la regla que la usa, **el
  paquete no se monta** (`TablaIncompleta`);
- y los términos que cada fila nombra **se comparan con el anexo**, con los
  116 europeos y los 33 españoles de `cius_es.CAMPOS`: una fila que diga que
  algo llega a un término que el anexo no recoge, o que diga «el anexo no lo
  pide» de uno que sí recoge, deja la suite en rojo. Provocado por los dos
  lados;
- y ningún término del anexo se queda sin fila, europeo o español, salvo los
  grupos europeos: uno que ninguna fila nombre deja la suite en rojo. Hasta el
  13-10-2026 apartaba además los dos campos que se dejan vacíos; desde
  entonces tienen fila, la de los huecos, y el cepo no tiene excepciones.
  Provocado.

El segundo cepo saltó como se esperaba el 11-10-2026, al salir `cius_es` del
XML del BOE, en dos filas que decían «el anexo no lo pide» de términos que la
orden sí pide: el periodo de facturación (`BG-14`) y el porcentaje del cargo
de línea (`BT-143`). Las dos se corrigieron, la segunda partiéndose en dos. Lo
que ese cepo no veía eran los términos nuevos que ninguna fila nombra: así
pasaron dos días los siete de arriba sin que nada saltara. Para eso es el
tercero, del 13-10-2026.

Lo que esto **no** es: no convierte nada (aquí no se escribe ninguna copia) y
no valida la copia, que es otro documento con sus propias reglas `SPFE-`. Hasta
el 13-10-2026 decía también que no adivinaba de dónde salen en Facturae los
campos españoles del anexo. Ahora la tabla lo dice, con su porqué, y es
lectura de aquí: la orden los describe en UBL y de Facturae no dice nada.

**Comparar la copia con su original.** Desde el 01-11-2026, si un lote trae un
Facturae y su copia en UBL, `validador/comprobar_copia.py` los empareja por el
NIF del emisor y el número, y compara lo que la tabla deja comparar sin
inventar: datos, dirección y contacto, totales, desglose, líneas, pago y textos.

- **Son avisos, y de la casa.** `COPIA-DATOS`, `COPIA-PARTES`, `COPIA-IMPORTES`,
  `COPIA-DESGLOSE`, `COPIA-LINEAS`, `COPIA-PAGO` y `COPIA-TEXTOS` dicen que los dos
  ficheros no dicen lo mismo, que está comprobado. Decir que la copia incumple sería firmar una
  correspondencia que la orden no publica. `COPIA-COMPARADA` es la nota con qué se
  comparó y qué no, y `COPIA-SIN-PAREJA` la de la copia que no encuentra original.
- **BT-112 contra la base más las cuotas**, que es lo que dice la fila del total,
  y no contra `InvoiceTotal`. Si la copia lleva ese total tal cual, el aviso lo nombra.
- **El separador del número es una nota**, `COPIA-SEPARADOR`: nadie dice cómo se
  juntan la serie y el número, y hay conversores que usan un guion.
- **Un abono se compara sin signo.** Facturae rectifica en negativo, y el 381 va
  en positivo.
- **Margen de medio céntimo**, y no el céntimo de `sintaxis.cuadra`. Redondear
  ocho decimales a dos aparta hasta 0,005; un céntimo entre dos importes de dos
  decimales es la diferencia que esto busca.
- **El medio de pago, solo en los cinco códigos** que la tabla sostiene por su
  nombre, y con los códigos más precisos de la misma cosa: 58 y 59 los SEPA, 54 y 55
  las tarjetas. Si la copia lleva el dígito de Facturae tal cual, el aviso lo nombra.
- **Con varios vencimientos vale cualquiera**, porque la copia solo admite uno. Y una
  calle repartida en dos líneas de la copia es la misma calle: `gobl` lo hace sin
  perder nada, y salía como otra.
- **Lo que no se compara**, porque la tabla no lo deja: BT-115, BT-113, suplidos,
  el nombre de una persona física, la categoría al 0 %, la base del recargo, el código
  postal y la población de fuera de España, y las notas de la factura. Con impuestos
  que no son IVA, IGIC ni IPSI, ni totales ni desglose.
- **Ninguna fila igual se queda sin mirar, y hay cepo.** Toda fila de la tabla marcada
  como igual nombra sus términos, y `test_comprobar_copia.py` se niega si alguno no
  aparece en el comparador. Hasta el 01-11-2026 faltaban BT-6, BT-7, BG-14, BG-3 con
  BT-26, BT-106 a BT-108, BT-136, BT-141 y BT-143, escritas aquí en una lista que
  pedía memoria.
- **Lo que se escribe distinto y dice lo mismo.** Sin fecha aparte, la operación es la
  de expedición; sin moneda aparte, el IVA va en la de la factura, y la copia no debe
  escribirla si es esa (`COPIA-MONEDA-DEL-IVA`). Una suma vale también si es la de sus
  sumandos ya redondeados. Y un impuesto que no es IVA, escrito como cargo de línea,
  va dentro del neto: esa copia correcta salía acusada hasta ese día.
- **Medido el 01-11-2026 con la salida real de un conversor ajeno**, `gobl` v0.511.2
  de Invopop, sobre sus 10 Facturae públicas: en HALLAZGOS. 4 hubo que retocarlas,
  porque su programa las rechaza sin datos que les faltan. Ese programa escribe UBL
  EN 16931, y no la copia de la orden. Con facturas reales, 13 ficheros que son 7 facturas
  distintas: dan copia 5, y ningún aviso falso, quitándole a la copia de trabajo un elemento
  con el que su importador pierde las líneas sin error. Las otras 2 llevan un código de
  impuesto que no admite. **No está medido** contra un conversor hecho para la SPFE.
- **La dirección, el pago y los textos, medidos ese mismo día** con las mismas fuentes:
  9 Facturae públicas por `gobl`, las 5 facturas reales que dan copia, también por
  `gobl` y solo en recuentos, y 6 parejas de FACe con datos inventados. Ningún aviso
  falso una vez arreglada la calle repartida; el único aviso nuevo es cierto: FACe no
  escribe en su UBL el motivo de un descuento.
- **Las filas que faltaban, medidas igual:** ningún aviso falso. En las 9 públicas, 0
  avisos nuevos; 8 traen una fecha de operación igual a la de expedición que `gobl` no
  escribe, y sin la regla de arriba habrían sido 8 falsos. En las 5 reales, 3 avisos
  ciertos: `gobl` no lee el periodo de facturación de Facturae, comprobado en sus
  fuentes. En FACe, 1 cierto: en una pareja, su Facturae escribe 0,00 en la suma de
  las líneas y 105 en la línea, y su UBL, 100.

[Volver al índice técnico](../REFERENCIA.md)
