# Facturae y correspondencia con EN 16931

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [Facturae: la aritmética del formato nacional](#facturae-la-aritmética-del-formato-nacional)
- [El binding EN 16931 de Facturae, que no existía](#el-binding-en-16931-de-facturae-que-no-existía)
- [BR-22, BR-23 y BR-26: lo que toda línea tiene que traer](#br-22-br-23-y-br-26-lo-que-toda-línea-tiene-que-traer)
- [BT-3 y el país: traducir el vocabulario, y negarse cuando no se puede](#bt-3-y-el-país-traducir-el-vocabulario-y-negarse-cuando-no-se-puede)

## Facturae: la aritmética del formato nacional

Facturae es el formato que España usa de verdad y el único que la
Administración acepta por FACe. Hasta ahora este validador lo reconocía, le
comprobaba la forma contra el XSD y le sacaba el código único —pero **no le
miraba ni un número**. Un Facturae con el total inventado salía «sin errores».

Se demostró inyectando nueve defectos de uno en uno sobre una factura oficial
de prueba: total a 999.999,99, cuota de IVA a 1,00, una línea que ya no suma,
tipo al 77 %, el coste que no es la cantidad por el precio... **Nueve defectos,
nueve silencios.** Los mismos nueve, hoy, dan veinte quejas.

### De dónde salen estas reglas

Del propio esquema, no de la memoria de nadie. El XSD de Facturae lleva la
aritmética escrita en sus anotaciones, en castellano:

> **TotalGrossAmountBeforeTaxes.** Total importe bruto antes de impuestos.
> Resultado de: TotalGrossAmount - TotalGeneralDiscounts +
> TotalGeneralSurcharges.

Cada regla cita en su comentario la frase de la que sale. Es la misma
disciplina que en su día encontró que toda la familia `BR-{X}-05` colgaba de la
línea y no del desglose: ir al artefacto normativo en vez de recordarlo.

La cadena entera, tal como la escribe el esquema:

```
TotalGrossAmount            = Σ GrossAmount de las líneas
TotalGrossAmountBeforeTaxes = TotalGrossAmount − descuentos + cargos generales
TotalTaxOutputs             = Σ cuotas y recargos de equivalencia
InvoiceTotal                = base + repercutidos − retenidos
TotalOutstandingAmount      = InvoiceTotal − subvenciones − anticipos
TotalExecutableAmount       = a pagar − retenido − especie + suplidos + financieros
```

Y en cada línea: `TotalCost = Quantity × UnitPriceWithoutTax`, y
`GrossAmount = TotalCost − descuentos + cargos`.

### Dónde el esquema se abstiene, nosotros también

`TaxAmount` lleva esta anotación: «La legislación del impuesto correspondiente
determina cómo se calcula la cuota». Y `TaxRate`: «Téngase en cuenta que no
siempre son porcentajes».

Así que `FE-CUOTA` va como **aviso**, no como error —al revés que `BR-CO-17`,
que en UBL y CII sí es error porque la norma europea sí lo manda—, y no se le
mide la cuota a los impuestos que no se liquidan por porcentaje: los especiales
van por litro o por kilo, y multiplicar su «tipo» por la base no significa
nada.

Los códigos (`FE-BASE`, `FE-TOTAL`...) son **nuestros** y se llaman por lo que
comprueban. Facturae no numera sus reglas como EN 16931 numera las `BR-*`, y
un «FE-07» sonaría a oficial: quien lo buscara en una norma no lo encontraría.

### Lo que se factura y no se grava

La comprobación que más dinero mueve no está escrita como fórmula en ninguna
parte: que la base declarada en el desglose cubra lo que la factura cobra. Va
como aviso, porque hay regímenes —agencias de viajes, grupo de entidades— donde
la base del impuesto legítimamente no es el importe facturado.

Sale sola en **dos de las nueve facturas oficiales de prueba**: 33,75 € en una
y 22,08 € en otra, facturados y sin base declarada. Las mismas dos cifras que
un revisor independiente había encontrado antes a mano, al céntimo.

### Un fichero Facturae son varias facturas

`Facturae/Invoices/Invoice*`, con una cabecera de lote encima que declara
cuántas hay y cuánto suman. En UBL y en CII el fichero *es* la factura. Por eso
no basta con rellenar otra `Sintaxis`: hay una capa de reglas —`FE-LOTE-*`— que
en las otras sintaxis no existe, y cuando hay más de una factura cada queja
tiene que decir de cuál habla.

### La tolerancia depende de cuántas cifras se sumen

Cada importe se escribe redondeado, así que al sumarlos los medios céntimos se
acumulan: para N cifras, la desviación legítima llega a `0,005 × (N+1)`. Con
una sola cifra eso es el céntimo de siempre.

No es teórico. `alphp_factura-prueba-v1-2-0.xml`, que es correcta, suma tres
cuotas —34,91 + 34,91 + 209,43 = 279,25— y declara 279,24: con la tolerancia
fija se salva por el pelo, y con una cuota más ya no. **Y se cuentan cifras, no
entradas**: una entrada de impuesto con recargo de equivalencia aporta dos
importes redondeados, no uno. Ese detalle lo cazó un test, no la lectura.

### El resultado sobre las muestras

Nueve ficheros oficiales que no hemos escrito nosotros, ninguna queja de
aritmética sobre las que están bien —incluida la más enrevesada, con descuento
general, descuento y cargo de línea, dos impuestos repercutidos, recargo de
equivalencia y retención— y las dos defectuosas señaladas con la cifra exacta.

### Los tres órganos de una factura a la Administración

Una factura a la Administración tiene que decir a qué tres órganos va: la
oficina contable, el órgano gestor y la unidad tramitadora. Lo pide la Ley
9/2017 de Contratos del Sector Público, en su disposición adicional 32.ª,
apartado 2 (los pliegos los identifican, y "deberán constar en la factura
correspondiente"), y FACe lo comprueba al recibirla: el punto 8 del anexo II
de la Orden HAP/492/2014, que añadió la Orden HAP/1650/2015, valida que los
tres códigos DIR3 tengan valor, que existan y que la relación entre ellos esté
dada de alta.

Facturae los escribe como centros administrativos del comprador, cada uno con
su rol. La pareja de rol y órgano sale del manual del proveedor de FACe
(v1.2.2): el órgano gestor con el rol `02` (receptor), la unidad tramitadora
con el `03` (pagador) y la oficina contable con el `01` (fiscal). La tabla del
mismo manual, pasada a texto, sale con la columna de la descripción corrida una
fila; leída así, cambiaría el órgano gestor por la unidad tramitadora. Vale la
frase, que no se puede leer de dos maneras.

- **`FE-DIR3-FALTA`, aviso.** Cuando el NIF del comprador es de una entidad
  pública (empieza por P, Q o S: artículo 3 de la Orden EHA/451/2008) y falta
  alguno de los tres. Dice cuál, y los dos tropiezos que se ven desde el
  fichero: los centros puestos en el vendedor, donde FACe no los busca, y un
  código sin rol. Es aviso y no error porque **el fichero no dice si va a
  FACe**, y hay entidades con esas letras que no reciben por ahí.
- **`FE-DIR3-ALCANCE`, nota.** Cuando están los tres: sus códigos, y que no se
  ha comprobado que existan en el directorio ni que la relación esté dada de
  alta, porque el directorio no viaja con el validador. Sin la nota, tres
  códigos inventados saldrían sin una palabra y se leería que están bien.

No se mira la forma de cada código: DIR3 tiene varias según el tipo de unidad,
el esquema solo pide diez caracteres como mucho, y una forma mal deducida
rechazaría códigos buenos.

Medido sobre las nueve facturas Facturae de prueba de fuentes oficiales: cinco
van a un comprador con NIF de entidad pública y **ninguna lleva los centros**.
Las cinco son de 2007 a 2012, en las versiones 3.0 y 3.1, que FACe ya no
admite (punto 1 del mismo anexo); hoy saldrían con el aviso, y salen.

## El binding EN 16931 de Facturae, que no existía

Añadido el **06-09-2026**. Hasta ese día `en16931.py` devolvía lista vacía ante
un Facturae, con este motivo escrito al lado:

> «Facturae no es un perfil de EN 16931 y no tiene por qué serlo: es el formato
> nacional, con su propio esquema y su propia aritmética.»

Era cierto, y dejó de serlo. El **artículo 7.1 del RD 238/2026** exige que la
factura se ajuste al modelo semántico EN 16931 **bajo cualquiera de las cuatro
sintaxis admitidas**, y Facturae es la cuarta.

**Cuándo obliga, que no es lo que aquí se escribió primero.** El decreto está
en vigor desde el 20-04-2026, pero su aplicación efectiva queda **diferida**:
su disposición final cuarta, apartado 1, la cuenta «desde la entrada en vigor
de la orden ministerial prevista en el apartado 1 de la disposición final
tercera». Esa orden es la HAC/1028/2026, publicada en el BOE el 05-10-2026 y
en vigor desde el **06-10-2026**, el día siguiente. De ahí salen «Doce meses
después» para quien facture más de 8 M€ (**06-10-2027**) y «Veinticuatro
meses después» para el resto (**06-10-2028**), contados de fecha a fecha; y el
apartado 2 lleva al 06-10-2027 la copia fiel, la interconexión y los
requisitos de las plataformas privadas. El 06-10-2026 no obliga a nadie: es
cuando empieza a contar. Hasta el 07-10-2026 aquí ponía 01-10-2027 y
01-10-2028: la orden era un proyecto, publicado el 16-04-2026, con entrada en
vigor prevista el 01-10-2026.

### No hay mapa oficial, y por eso hay que escribirlo

CEN publicó `CEN/TS 16931-3-2` para UBL, `-3-3` para CII y `-3-4` para
EDIFACT —tres ediciones, 2017, 2020 y 2026, y esta última mapea a `UN/CEFACT
INVOIC D.24A S4` aunque su portada siga diciendo `D16B`, que no se actualizó—.
**Para Facturae no publicó nada.** No existe ninguna parte de la norma que diga
qué elemento de Facturae es qué término de negocio, así que el mapa de
`SINTAXIS_FACTURAE` está escrito aquí y las decisiones son nuestras. Por eso
cada hueco lleva escrito el porqué, y por eso están aquí también.

Un detalle de forma que sale gratis: **solo la raíz lleva espacio de nombres**.
Medido sobre `ejemplos/fe-0001.xml` —116 elementos, 27 con espacio de nombres y
los 27 son la firma XAdES—. Como la única diferencia entre 3.0, 3.1, 3.2, 3.2.1
y 3.2.2 es la URI de esa raíz, que el mapa no nombra nunca, **el mismo mapa vale
para las cinco versiones**.

### Los seis huecos, y qué se decidió en cada uno

| Término | Qué pide EN 16931 | Qué tiene Facturae | Decisión |
|---|---|---|---|
| **BT-24** | identificador de especificación | nada. Lo más parecido es `SchemaVersion`, que dice «3.2.2» | `SIN_MAPA`; BR-01 sale como **NOTA** |
| **BT-118** | categoría de IVA de la lista UNCL5305 (S, Z, E, AE, K, G, O, L, M) | `TaxTypeCode`, que dice **qué impuesto** es (01 IVA, 02 IPSI…), no de qué categoría | `SIN_MAPA`; una NOTA por documento |
| **BT-112** | total con impuestos = base + IVA | `InvoiceTotal`, que además **resta las retenciones** | `SIN_MAPA` |
| **BT-110** | suma de las cuotas de IVA por categoría | `TotalTaxOutputs`, que además **suma el recargo de equivalencia** | `SIN_MAPA` |
| **BT-126** | identificador de línea | nada. `SequenceNumber` existe pero significa el orden en un pedido | `SIN_MAPA` |
| **BT-114** | redondeo | nada | `SIN_MAPA`, igual que en EDIFACT |

La decisión de BT-24 es la que sostiene el resto. Aplicando BR-01 en estricto,
**todas las facturas de España suspenden**, hoy y siempre, y no por estar mal
hechas sino porque el formato no tiene dónde escribirlo. Un validador que
devuelva eso no informa de nada.

Por eso sale NOTA y no error. NOTA es la gravedad que existe para decir *qué se
aceptó y con qué base*, y esto es exactamente eso: no hay nada que arreglar en
el documento.

Y no es lo mismo que AVISO, aunque las dos digan «no se ha podido comprobar».
Lo que las separa es **de quién es el hueco**: `REVOCACION-SIN-COMPROBAR` sale
como aviso porque falta la lista y con otra lista podría salir otra cosa —queda
algo pendiente—, y `BR-01` sale como nota porque el formato no tiene dónde
guardar ese dato y no hay nada que esperar. La portada lo decía mal hasta el
22-09-2026: daba «no se ha podido comprobar» como definición de aviso, que es
la frase que llevan dentro varias notas. Está en HALLAZGOS, punto 35.

### Los totales de Facturae son superconjuntos de los europeos

BT-112 y BT-110 son el mismo descubrimiento dos veces, y es el más importante
de todos porque **no se ve leyendo: solo aparece midiendo**.

España carga en la factura impuestos que el modelo básico de EN 16931 no
modela. El `InvoiceTotal` de Facturae resta las retenciones —el IRPF de una
factura profesional— y su `TotalTaxOutputs` suma el recargo de equivalencia,
que no es IVA. Los importes se llaman igual que los europeos y **miden cosas
distintas**.

Con el mapa directo, sobre las 13 Facturae reales disponibles:

| | Facturas acusadas | Facturas realmente defectuosas |
|---|---|---|
| BR-CO-15 (total con IVA) | 6 | 0 |
| BR-CO-14 (total de IVA) | 4 | 0 |

Diez acusaciones falsas sobre facturas correctas. Una de ellas al céntimo:
`1.163,52 + 279,24 = 1.442,76`, menos `58,18` de retención, da exactamente los
`1.384,58` que escribe el fichero.

Se podría leer la retención y el recargo y ajustar la resta, pero entonces lo
que se compara ya no es BT-112 ni BT-117, y la regla diría comprobar una cosa
mientras comprueba otra. La aritmética que Facturae **sí** garantiza —la que
escriben las anotaciones de su propio esquema— ya la comprueba `facturae.py`
con los códigos `FE-*`, que conocen el recargo y la retención y los tratan como
lo que son.

No es que Facturae esté mal escrito ni que la norma se quede corta: es que
miden cosas distintas, y llamarlas igual sería el error.

### Dos fallos que este binding destapó en código que ya estaba

Ninguno de los dos daba error: los dos devolvían una respuesta plausible.

**`texto()` cogía la primera letra.** Una ruta que llama a una función de XPath
devuelve el valor suelto y no una lista de nodos, así que `encontrados[0]`
sacaba un carácter: `name(.)` daba «D» en vez de «Discount» y «C» en vez de
«Charge». Ningún cargo casaba con su marca, todos se restaban como descuentos,
y dos facturas correctas salían incumpliendo BR-CO-11. Hasta Facturae ninguna
sintaxis necesitaba una función en una ruta, así que la rama no existía.

**`marcas_de_cargo` se compara en minúscula.** Quien compara pasa la marca por
`.lower()` antes —por eso EDIFACT lleva `("c",)`—, y el mapa nuevo llevaba
`("Charge",)`. Mismo síntoma que el anterior y encontrado detrás de él.

### El fallo que destapó

`_reglas_obligatorios` no conocía `SIN_MAPA`. EDIFACT ya traía dos huecos
—BT-114 y BT-121— pero ninguno cae en la tabla de campos obligatorios, así que
nunca llegó a verse. Facturae es la primera sintaxis que pone un hueco en un
campo obligatorio, y sin arreglarlo BR-01 salía como `ERROR · (falta)` en todas
las facturas del país.

Ahora la regla distingue dos cosas que se parecen y no son iguales: **que la
factura no haya escrito el campo**, que es un defecto suyo, y **que la sintaxis
no tenga dónde escribirlo**, que no lo es. Lo mismo se arregló en `iva.py` para
BR-47 y para `IVA-SIN-CATEGORIA`.

### Otras dos divergencias que no son huecos

No impiden leer el dato, pero significan cosas distintas a los dos lados y
constan aquí para que nadie las dé por equivalentes:

- **BT-3, el tipo de documento.** EN 16931 usa UNCL1001 —380 factura, 381
  abono—. Facturae usa `InvoiceDocumentType` con FC, FA y AF, más
  `InvoiceClass` con OO, OR, OC, CO, CR y CC. Se lee el elemento tal cual y
  **no se traduce**: BR-04 comprueba lo que puede comprobar, que el documento
  diga de qué tipo es.
- **BT-40, el país.** Facturae escribe `ESP`, en ISO 3166-1 alfa-3; EN 16931
  pide alfa-2, `ES`. BR-09 solo mira que esté, así que hoy no salta.

### Lo que el binding añade de verdad, medido

Comparado con lo que ya había —el XSD oficial más las reglas de `facturae.py`—
el solape es alto y hay que decirlo: de cinco defectos inyectados, **el XSD ya
cazaba cuatro** (sin nombre del comprador, sin país del vendedor, sin líneas,
sin fecha). Las reglas de campo obligatorio de EN 16931 sobre Facturae en gran
parte repiten lo que el esquema ya obliga, con mejor mensaje y nombrando el BT.

Donde sí añade es donde **el XSD de Facturae es más permisivo que la norma**, y
eso ya no es teoría: sobre las 13 Facturae reales disponibles, **10 salen sin un
solo error** y las 3 que quedan fallan `BR-46` por el mismo motivo —una entrada
del desglose sin `TaxAmount`, que el esquema declara opcional (`TaxAmount?`) y
EN 16931 exige—. Son ficheros que pasan el XSD oficial y pasan las reglas de
`facturae.py`.

El otro caso de la misma familia es `UnitOfMeasure`, opcional en Facturae y
obligatorio en EN 16931 por BR-23.

## BR-22, BR-23 y BR-26: lo que toda línea tiene que traer

Añadidas el **06-09-2026**, y son las tres que separan «esta factura está bien
formada» de «esta factura dice qué se vendió»:

| Regla | Término | Qué exige |
|---|---|---|
| **BR-22** | BT-129 | cada línea dice **cuántas** unidades factura |
| **BR-23** | BT-130 | y **en qué unidad** se miden |
| **BR-26** | BT-146 | y a **qué precio** por unidad, sin impuestos |

Sin las tres, una línea es una descripción y un importe: se puede pagar, pero
no se puede comprobar, ni casar con un albarán, ni discutir.

Los mapas salen del esquematrón oficial de CEN, no de la memoria. Para EDIFACT,
literal: `BR-22 = S_QTY/C_C186[D_6063='47']/D_6060`, `BR-23` el mismo compuesto
un dato más allá (`D_6411`), y `BR-26 = S_PRI/C_C509[D_5125='AAA']/D_5118`. En
UBL la unidad **va en un atributo** (`InvoicedQuantity/@unitCode`), que es el
único campo de todo el mapa que lo hace, y en un abono la cantidad se llama
`CreditedQuantity`: la unión coge la que haya, o BR-22 y BR-23 saldrían
inventadas en todos los abonos correctos.

### El resultado, con su control

Nueve ficheros EDIFACT escritos por la Comisión Europea frente a nueve
EANCOM reales del gran consumo español:

| | Ficheros | BR-22 | BR-23 | BR-26 |
|---|---:|---:|---:|---:|
| Ejemplos oficiales de CEF | 9 | 0 | 0 | 0 |
| **EANCOM real español** | 9 | 0 | **8** | **7** |

**El control es la primera fila.** Que los ejemplos de quien escribió la norma
salgan a cero es lo que dice que las reglas están bien puestas; si fallaran
también ahí, el defecto sería del mapa y no de las facturas. Sobre las 157
facturas de terceros disponibles en total, CII sale a cero en las tres y UBL
falla una de 43: no hay ruido.

La segunda fila es el hallazgo. **Ocho de cada nueve facturas EANCOM reales no
dicen en qué unidad miden lo que facturan**, y siete no traen precio unitario.
No es un descuido de un emisor: es cómo se factura en el sector.

Y en Facturae, 3 de 13 fallan BR-23 por la misma razón que documenta la sección
anterior: `UnitOfMeasure` es opcional en el esquema nacional y obligatoria en la
norma europea. Son ficheros que pasan el XSD oficial.

### BR-21 y BR-25: quién es cada línea y qué se factura en ella

Las dos que faltaban del mismo grupo. BR-21 pide que cada línea lleve
identificador (BT-126) y BR-25 que diga qué se factura (BT-153).

| Sintaxis | BT-126 | BT-153 |
|---|---|---|
| UBL | `./cbc:ID` | `./cac:Item/cbc:Name` |
| CII | `./ram:AssociatedDocumentLineDocument/ram:LineID` | `./ram:SpecifiedTradeProduct/ram:Name` |
| EDIFACT | `./S_LIN/D_1082` | `./S_IMD/C_C273/D_7008` |
| Facturae | **no existe** | `./ItemDescription` |

Sobre 157 facturas de terceros: BR-21 en 15 y BR-25 en 14. Los 13 BR-21 de
Facturae **no son un defecto de esas facturas**: el formato no tiene dónde
escribir un identificador de línea, y por eso salen como nota y no como error.

### BT-118: deducir la categoría de IVA que Facturae no escribe

Facturae no tiene categoría UNCL5305. Su `TaxTypeCode` contesta a otra
pregunta —qué impuesto es: 01 IVA, 02 IPSI, 03 IGIC— y durante un tiempo eso
dejó **todas** las reglas de categoría calladas en toda factura española.

Ahora se deduce lo que se puede deducir:

| Lo escrito | Se deduce | Por qué |
|---|---|---|
| `01` con tipo > 0 | **S** | IVA a tipo positivo solo puede ser sujeta y no exenta |
| `03` | **L** (BR-IG-*) | el IGIC identifica su familia de reglas |
| `02` | **M** (BR-IP-*) | ídem el IPSI |
| `01` con tipo 0 | **nada** | y se dice |

La última fila es la importante. Un cero en Facturae puede ser exenta, no
sujeta, intracomunitaria, exportación o inversión del sujeto pasivo —Z, E, O, K,
G o AE—. Elegir la más probable y presentarla como leída sería inventar; en su
lugar sale `IVA-CATEGORIA-A-CERO`, una vez por documento y como nota. Pasa en
3 de 13 facturas Facturae de terceros.

**Aquí había una frase falsa, y estuvo publicada.** Decía que «no hay ningún
campo donde se haya escrito cuál». Lo hay a medias: Facturae 3.2.2 tiene
`SpecialTaxableEvent/SpecialTaxableEventCode` a nivel de línea, con dos únicos
valores —`01` operación sujeta y exenta, `02` operación no sujeta—, que separan
**E** de **O**. Es opcional, así que puede no venir; y no dice nada de Z, K, G
ni AE, que siguen siendo indistinguibles. Pero cuando está, dice algo, y
nosotros afirmábamos que no existía sin haberlo mirado. Es el fallo de siempre:
**deducir una ausencia sin ir a ver**.

**Ya se lee.** `linea_fiscalidad_especial` en `sintaxis.py` y
`_categoria_de_las_lineas` en `iva.py`, con tres condiciones a la vez: que haya
líneas a tipo cero, que **todas** traigan el código y que **todas digan lo
mismo**. Si una sola calla, su cero puede ser una Z, una K o una G, y
atribuirle la categoría de sus vecinas sería el dedazo de siempre: se devuelve
`None` y vuelve a salir `IVA-CATEGORIA-A-CERO`.

Lo que fija `tests/test_fiscalidad_especial.py` no es el caso bonito sino el
borde —**basta una línea muda para que no se conteste**—, y se provocó dejando
la lectura sin efecto: caen las cuatro pruebas del caso que sí contesta y
ninguna de las otras cinco.

Lo que esto abre: las reglas BR-S-*, BR-IG-* y BR-IP-* ya corren de verdad
sobre facturas españolas, que antes no las miraba nadie.

### BT-3 y el país: traducir el vocabulario, y negarse cuando no se puede

Los dos huecos que quedaban del binding. Los dos son lo mismo: Facturae escribe
un dato **en su vocabulario** y EN 16931 lo pide en el suyo.

**El país.** Facturae lo escribe en tres letras (`ESP`) y la norma lo pide en
dos (`ES`). La tabla de `validador/paises.py` se construyó contrastando por los
dos extremos: los 235 códigos de `CountryType` del XSD oficial de Facturae
contra los 249 de la lista ISO 3166 que UN/CEFACT publica con los esquemas CII.
Resultado: **233 parejas y cero discrepancias**.

Los dos que no tienen pareja son `ANT` y `ZAR` —Antillas Neerlandesas y Zaire—,
que Facturae sigue admitiendo e ISO retiró. No se traducen: convertir `ZAR` en
`CD` sería decidir qué quiso decir quien escribió esa factura. Sale
`FE-PAIS-RETIRADO`.

Esto arregló de paso algo peor. `pais_emisor` devolvía `"ES"` para todo
Facturae **sin leer el país**, con el argumento de que es el formato nacional
español. Lo es, y su emisor no siempre lo es: a un proveedor extranjero que
factura a una administración española se le estaban aplicando las reglas CU-*
del RD 238/2026 sin mirar. Es la misma familia del fallo grande que abre
`HALLAZGOS.md`.

**El tipo de documento.** Aquí lo que uno esperaría está mal: `InvoiceDocumentType`
distingue factura completa de simplificada, que es otra pregunta, y su tercer
valor —AF, autofactura— **está en desuso** desde el RD 1789/2010. Lo que fija
BT-3 son otros dos campos:

| Lo escrito | BT-3 | Por qué |
|---|---|---|
| `InvoiceIssuerType` = RE | **389** | «self-billed invoice: an invoice the invoicee is producing instead of the seller» |
| `InvoiceClass` OO, OC, CO, CC | **380** | original, recapitulativa o copia siguen siendo factura ordinaria |
| `InvoiceClass` OR, CR | **según el método** | ver abajo |

Una rectificativa española es 384 (factura corregida) o 381 (abono) según cómo
rectifique, y eso lo dice `CorrectionMethod`. Aquí se dijo durante meses que su
lista de valores «no se ha podido contrastar contra fuente oficial», y era
falso: está en `CorrectionMethodType` del esquema `Facturaev3_2_2.xsd`, que
**este repositorio sirve dentro de `web/paquete.zip`**. Se buscó fuera, en un
PDF del Ministerio y en UNECE, y no se abrió lo que ya estaba dentro. Es el
mismo fallo que con la fiscalidad especial, dos secciones más arriba, y la
misma semana.

Con la lista delante, de los cuatro métodos **dos se traducen y dos no**:

| Método | Qué es | BT-3 | Por qué |
|---|---|---|---|
| `01` | rectificación íntegra | **384** | rehace la factura entera con los datos corregidos, que es la definición literal de 384: «revised information differing from an earlier submission of the same invoice» |
| `03` | descuento por volumen en un periodo | **381** | solo puede restar de lo ya facturado, y eso es un abono |
| `02` | por diferencias | **no se decide** | factura solo la diferencia, y si sube o baja no lo dice el método sino los importes. Sacarlo del signo sería deducir el tipo de una cuenta y no leerlo del documento |
| `04` | autorizada por la Agencia Tributaria | **no se decide** | dice quién la autorizó, no cómo rectifica |

Cuando se traduce **sale dicho con qué base**, en una `FE-TIPO-POR-METODO`:
la correspondencia sale de las definiciones del propio esquema de Facturae y
no de ningún mapa publicado —el anexo I del proyecto de orden no mencionaba
Facturae ni una vez, y la orden publicada el 05-10-2026 tampoco, ni en sus
artículos ni en sus anexos—. Cuando no, sigue saliendo
`FE-TIPO-SIN-EQUIVALENTE`, y ahora dice cuál de las dos razones es.

Y con la traducción puesta se pudo encender **BR-CL-01**: que el tipo salga de
la lista UNTDID 1001. Los 62 códigos admitidos se sacaron del esquematrón
oficial de la Comisión, no de memoria. Sobre 157 facturas de terceros salta
**una**, un EDIFACT cuyo BGM declara `220` —que es «pedido», no una factura—.

[Volver al índice técnico](../REFERENCIA.md)
