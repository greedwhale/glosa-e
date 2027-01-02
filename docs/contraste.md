# Contraste con las pruebas oficiales de EN 16931

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [Contra las pruebas oficiales de la norma](#contra-las-pruebas-oficiales-de-la-norma)
- [Lo que salió el primer día](#lo-que-salió-el-primer-día)
- [Lo que se arregló, y cómo compara de verdad la norma](#lo-que-se-arregló-y-cómo-compara-de-verdad-la-norma)
- [Las reglas pendientes, por grupos: la cuota de cada categoría](#las-reglas-pendientes-por-grupos-la-cuota-de-cada-categoría)
- [La 1.3.17: los nombres de antes, EL y los VATEX-ES](#la-1317-los-nombres-de-antes-el-y-los-vatex-es)

## Contra las pruebas oficiales de la norma

Lo de IGIC e IPSI dejó una lección que no cabe en una regla: **las
comprobaciones que salen de la misma tabla coinciden también cuando la tabla
está mal.** Hacía falta una opinión que no saliera de este repositorio, y
existe. `ConnectingEurope/eInvoicing-EN16931`, donde la Comisión mantiene el
esquematrón oficial para el comité CEN/TC 434, publica al lado **una prueba
unitaria por regla**: un fragmento de factura y la regla que tiene que saltar
o no saltar. Son las pruebas con las que el comité comprueba su esquematrón.

Aquí se usan al revés, para comprobar el validador. `herramientas/norma_oficial.py`
trae una copia fijada a un commit —el de la v1.3.17, desde el 24-10-2026— a `tests/en16931-oficial/`:
279 ficheros de pruebas, el esquematrón del modelo, el de listas de códigos, la
vinculación de cada sintaxis —UBL, CII y EDIFACT, que es donde está la
expresión que se evalúa— y la EUPL 1.2, que es su licencia.
`tests/test_norma_oficial.py` hace seis cosas:

| Qué comprueba | Contra qué |
|---|---|
| que la copia es la fijada | su huella SHA-256, escrita en la prueba |
| que cada una de las **223 reglas** está hecha o pendiente, y ningún `BR-` del catálogo es inventado | las reglas leídas del esquematrón, no de una lista |
| que la gravedad es la de la norma | el `flag` de cada regla |
| que en cada caso oficial de cada regla hecha se dice lo mismo que la prueba | los 567 casos, uno a uno |
| que el margen de BR-CO-17, de cada BR-{X}-08 y de cada BR-{X}-09 es el de cada sintaxis | la expresión de la regla en la vinculación de UBL, CII y EDIFACT |
| que el desglose de EDIFACT se lee donde lo lee la norma | el grupo `VAT_breakdown` de la vinculación de EDIFACT, letra a letra |

**Se versiona, a diferencia del anexo de la AEAT**, y a propósito. Las pruebas
del anexo se saltan si falta el PDF; aquí eso sería un verde que no ha
comprobado nada en la máquina donde falta la copia, y lo que se comprueba es
si el motor dice lo mismo que la norma. No son facturas de nadie: son
fragmentos sintéticos del comité, bajo EUPL, 1,4 MB.

### Lo que salió el primer día

De las 223 reglas, **91 implementadas y 132 pendientes**, las 132 escritas en
la prueba por grupos. Y de las 90 implementadas que tienen prueba oficial
—`BR-IC-10` no tiene ninguna—, **coincidían en todos los casos 49**. Las otras
41 discrepaban en 107 casos, y no son 107 fallos sueltos: son seis motivos.

| Motivo | Reglas | Qué pasaba |
|---|---|---|
| sin desglose | 27 | sin desglose de IVA el módulo se paraba en BR-CO-18 y no miraba el tipo de ninguna línea, descuento o cargo |
| el desglose | 9 | lo mismo para la categoría que falta en el desglose, y además: los conceptos sin importe se descartaban, y en las categorías que exigen un desglose **y solo uno** no se contaban los repetidos |
| el céntimo | 2 | la norma exige que las sumas cuadren exactas; aquí se toleraba un céntimo |
| el céntimo y la cuenta | 1 | lo del céntimo, y BR-CO-15 exige además un único total de impuestos en la moneda del documento |
| la unidad | 1 | al revés: BR-CO-17 admite que la cuota se aparte hasta **una unidad** de base por tipo, y aquí se exigía el céntimo. Rechazaba lo que la norma acepta |
| el perfil | 1 | BR-01 solo pide que el identificador esté; aquí se usaba para opinar sobre lo que dice |

Los 107 casos están declarados en `DISCREPANCIAS`, cada uno con su motivo, y
la lista se comprueba en los dos sentidos: una discrepancia nueva es rojo, y
una declarada que ya no discrepa también. Así no puede quedarse vieja diciendo
que falla lo que ya funciona, que es como envejecen todas las listas de
excepciones. Los cinco guardianes se provocaron: tocar un byte de la copia,
borrar una pendiente, quitar y añadir una discrepancia, y bajar `BR-CL-01` a
aviso.

**Lo que no cubre**, dicho igual de alto: las pruebas oficiales son de UBL
—de CII hay dos ficheros— y no tocan EDIFACT ni Facturae, cuyos mapas se
siguen sosteniendo con sus propias pruebas. Y quedan fuera las 756 reglas de
sintaxis del esquematrón, que aquí no se han implementado.

### Lo que se arregló, y cómo compara de verdad la norma

Los 107 casos se cerraron en la tanda siguiente, y la lista `DISCREPANCIAS`
quedó vacía. Lo que hubo que cambiar, por orden de lo que pesa:

**Las cuentas no se comparaban como compara la norma.** Aquí todo usaba un
céntimo de margen. El esquematrón oficial no lo usa en ninguna regla:

| Reglas | Cómo compara el esquematrón | Qué pasaba aquí |
|---|---|---|
| BR-CO-10 a BR-CO-16, las sumas de la cabecera | redondea la suma a dos decimales y compara **sin margen** | un céntimo de diferencia salía limpio |
| BR-CO-17, la cuota de cada entrada | admite **hasta una unidad** de distancia a base por tipo | se rechazaba a partir de dos céntimos |

Lo segundo era lo peor: rechazar lo que la norma acepta. Una de las facturas de
ejemplo de la Comisión, en forintos, llevaba desde el principio anotada en
HALLAZGOS como «por la letra de BR-CO-17 tenemos razón»; la letra decía otra
cosa. Lo que la norma acepta y no cuadra al céntimo no se calla: sale como
`IVA-CUOTA-REDONDEO`, una nota con la distancia y la base con la que se dio por
buena. Y el redondeo es el de XPath —las mitades hacia arriba, sobre el valor
absoluto—, no el de `Decimal`, porque en el borde de la unidad eso decide.

Lo que se escribe como «Debería ser» sale de esa misma cuenta, desde el
05-10-2026. La regla comparaba con `redondear` y el texto escribía la cifra con
`:.2f`, que es el redondeo de `Decimal` y lleva las mitades al par: una línea de
100.125 con suma declarada 100.12 daba BR-CO-10 con «Debería ser: 100.12 ·
Tiene: 100.12», un error que decía que estaba bien. Pasaba igual en BR-CO-11 a
BR-CO-16, en la base de cada tipo y en negativo. Ahora cada regla escribe la
cifra que comparó, 100,13 en ese caso.

**Y los dos esquematrones oficiales no dicen lo mismo en el borde.** A
exactamente una unidad, el de UBL escribe `<` y el de CII `<=`, y las pruebas
de cada uno prueban ese punto. Aquí se sigue a cada uno en su sintaxis, con un
campo del mapa que dice cuál: `cuota_admite_la_unidad_justa`.

**Sin desglose, el IVA dejaba de mirar.** Se paraba en BR-CO-18. Ahora sigue
con el tipo de cada concepto y con la categoría que falta, y los conceptos sin
importe ya no desaparecen: una línea al tipo general con un 0% y sin importe
es un BR-S-05 aunque no entre en ninguna suma.

**Una sola entrada donde la norma dice una sola.** Tipo cero, exenta,
inversión del sujeto pasivo, intracomunitaria, exportación y no sujeta admiten
exactamente una entrada del desglose; el tipo general, el IGIC y el IPSI, al
menos una. La tabla del IVA lo lleva ahora como cuarta columna, y la prueba
que la compara con el texto del esquematrón también.

**BR-01 dejó de opinar.** Pide que el identificador de especificación esté.
Que no nombre a EN 16931 sigue siendo útil saberlo, y sale como
`PERFIL-SIN-EN16931`, un aviso de la casa.

**Un total de impuestos por moneda.** BR-CO-15 falla con dos en la moneda de
la factura. Solo se cuenta donde el importe dice su moneda: en EDIFACT el
`MOA+176` sale una vez en el resumen y otra por tipo, y contarlos acusaba a
cuatro facturas reales de algo que no hacen. Eso se vio al pasar el corpus, no
en ninguna prueba.

**Lo que cambió sobre las 179 facturas del corpus**: de 1241 incidencias a
1168. Se van 84 `BR-01` de aviso —74 eran EDIFACT sin identificador, que ya
tenían su `BR-01` de error, y 10 pasan a `PERFIL-SIN-EN16931`—; dos `BR-CO-17`
pasan a nota, entre ellas la de los forintos; y aparece un `BR-E-01`.

**Ese `BR-E-01` destapa algo que no es de esta tanda.** Es una factura EANCOM
con el mismo `TAX+7+VAT+++:::0+E` en la cabecera y en el resumen, y el mapa de
EDIFACT leía los dos como entradas del desglose. Aquí se escribió ese día que de
eso salían los `BR-45` y `BR-46` de 37 de las 73 facturas EDIFACT del corpus.
**Era falso**: 37 son las facturas que tenían la queja, no las que la tenían
por eso. Lo medido está en la sección siguiente.

### Las cifras: con coma, y «Tiene» tal cual

Hasta el 05-10-2026 el informe escribía todas las cifras con `:.2f`, cada
módulo con su `_fmt`: con punto decimal, que en castellano se lee como
separador de miles («Debería ser: 90.00», «se aparta 0.50»), y redondeando
también lo que copiaba del fichero. «Tiene» no decía lo que tenía: un 100
salía 100.00, y un 21.005 salía 21.00, una cifra que no está en el fichero.
Ahora todas pasan por `validador/cifras.py`, que tiene tres puertas según de
dónde sale la cifra:

| Función | Para | Cómo sale |
|---|---|---|
| `calculada` | lo que calcula el validador | `100,13`: coma, dos decimales y el redondeo de la regla |
| `en_castellano` | una cifra del fichero dentro de una frase o de la cuenta que explica un «Debería ser» | `0,125`: coma, sin redondear y con dos decimales como mínimo, para que la cuenta sume |
| `tiene` | una cifra del fichero, sola, en «Tiene» | `21.005`: tal cual, con su punto, que es lo que se busca en el XML |

Los miles van con punto desde cinco cifras (12.345,67, y 1234,56 sin él), que
es lo que hace `toLocaleString("es-ES")` en la portada. En «Tiene», nunca.
Lo que no se guarda es lo que `Decimal` no guarda: un «+» delante o ceros a
la izquierda. Y en EDIFACT con la coma como marca decimal, «Tiene» sale con
punto, porque el árbol que se valida ya lo trae así.

Dos guardias: ninguna línea de `validador/` escribe una cifra con `:.2f` ni
con un `fmt` propio (fuera de `cifras.py`, de `sintaxis.py`, que define el
`fmt` que ya no usa nadie, y de los megas que `__main__` escribe al montar), y
ningún mensaje ni «Debería ser» lleva un punto decimal, sobre las muestras y
sobre facturas con las cuentas rotas de los cuatro motores.

### Lo que se lee: tildes, fechas y bytes

El 06-10-2026, lo que quedaba del repaso del 05-10 en lo que lee una persona.

**Las tildes.** Si la página no arrancaba, decía «No esta el interprete en
./pyodide/. Traelo con `python -m validador --traer-pyodide`»: sin tildes, con
una ruta y con una orden que quien abre la página no puede dar. Ahora
`glosa.js` lanza esos fallos con `averia(paraQuienMira, paraQuienMantiene)`.
Lo primero es lo que sale en pantalla («No ha llegado el intérprete de Python
con el que corre la página. Recarga la página; si sigue igual, el fallo es de
la página y no de tu navegador.»), y lo segundo va a la consola del navegador
y viaja en `cause`. La portada y el banco enseñan `error.message`, sin el
«Error:» delante. En el banco, 13 de las 42 comprobaciones llevaban el nombre
sin tildes, y unas sesenta cadenas en total; también la ayuda de la consola.

La guardia está en `tests/test_voz.py`: una red de palabras que en castellano
no existen sin su tilde («aqui», «pagina», «deberia», «ningun», las acabadas en
«-cion»), sobre el texto de las páginas, las cadenas de `glosa.js` (y las del
Python que lleva dentro), las del banco y las del motor. Las que existen con y
sin tilde («esta», «valida», «solo», «que», «donde») cambian de sentido y no
de ortografía, y se quedan fuera: esas se corrigen leyendo. Otra en
`tests/test_fallos_de_la_pagina.py`: ningún `new Error` llega a la pantalla
sin pasar por `averia`, salvo dos con su motivo, y lo que lee quien mira pide
que recargue y no lleva rutas, huellas ni órdenes.

**Las fechas**, en dd-mm-aaaa, como el resto del sitio. La ficha del paquete
decía «Montadas el 2026-08-27» y el informe escribía así unas cincuenta.
`cifras.fecha` las escribe en el informe y `cifras.momento` cuando llevan hora
(«16-12-2015 a las 14:41:55 UTC»); en la portada y el banco, `Glosa.fecha`.
Se quedan en ISO, por función y con su motivo en `EN_ISO`
(`tests/test_cifras.py`): la fecha del fichero en «Tiene», que va tal cual
como las cifras; `PAQUETE.json` y las líneas del manifiesto de las anclas,
que son para máquina; y los inventarios de consola (`--ver-anclas`,
`--ver-revocaciones`, `--ver-tsl`), que son columnas y en ISO se ordenan
solas.

La frase de procedencia lleva la fecha **dentro del manifiesto** de las
anclas, que viaja en el paquete publicado: «publicada por ... el 2026-08-06».
Montar de nuevo ya la escribe en dd-mm-aaaa, pero el paquete de hoy no se
vuelve a montar hasta antes del 02-02-2027. Por eso se pasa al leerla, en
`Almacen.declarada` y en `Glosa.fecha`, que admite una frase con fechas dentro.

**Los bytes** con punto de miles: el banco decía «1247225 bytes», y ahora
«1.247.225», con `cifras.recuento` en Python y `toLocaleString("es-ES")` en
`glosa.js`.

### Un esquema que no compila no se publica

El 06-10-2026. `XSD-ESQUEMA-ROTO` sale cuando el esquema que le toca a un
documento está y no compila. Con el paquete publicado no salía, pero si hubiera
salido en la página habría dicho la ruta del disco virtual del navegador
(«/opt/factura-e/esquemas/ubl/maindoc/...») y «Suele ser una descarga a medias;
vuelve a bajarlo», que allí no se puede. Reproducido con el código de antes y
un `UBL-Invoice-2.1.xsd` cortado por la mitad en un catálogo con la procedencia
de la página.

Ahora hace lo mismo que `XSD-SIN-ESQUEMA`: con procedencia, dice que el
esquema «está entre los esquemas que vienen con esta página pero no se puede
leer», que es un fallo de la página y no de la factura y que recargar no lo
arregla; en «Tiene», el motivo de libxml2 sin la carpeta delante
(«ubl/maindoc/UBL-Invoice-2.1.xsd, line 501»). En consola sigue diciendo dónde
está y que se vuelva a bajar.

Y para que no llegue a salir, dos puertas:

| Dónde | Qué | Con qué libxml2 |
|---|---|---|
| `--empaquetar` | compila los esquemas de entrada uno a uno y se niega con `EsquemaQueNoCompila` si alguno no compila | la de esta máquina, 2.11.9 |
| el banco | «los esquemas de entrada compilan con este libxml2», crítica | la del navegador, 2.9.10 |

Hacen falta las dos porque compilar aquí no prueba lo de allí. Los de entrada
son los que `_nombres_esperados` puede pedir (`_DE_ENTRADA`, y una prueba
comprueba que todo lo que pide encaja): once en el paquete de hoy, que compilan
en un segundo aquí y en 1,85 s en el navegador, medido el 06-10-2026. Hasta
entonces, en el banco solo se compilaba el de Facturae.

Las negativas de `--empaquetar` eran dos y `__main__` las cazaba por su nombre.
Con la tercera se les puso raíz, `NoSeEmpaqueta`, como `NoSeMonta` la tiene
para `--sitio`, y la prueba que recorre `paquete.py` exige que toda excepción
cuelgue de una de las dos.

### El desglose de EDIFACT, y el margen de la base

Las dos cosas que la tanda anterior dejó apuntadas se cerraron el 14-09-2026, y
las dos con el texto oficial delante en vez de con una lectura.

**El desglose de EDIFACT es el grupo 54.** El esquematrón oficial de EDIFACT
—que existe, y no se había mirado— lo nombra así:
`/M_INVOIC/G_SG54[S_TAX/D_5283='7' and S_TAX/C_C241/D_5153='VAT']`, el grupo
de impuesto que va después del `UNS`, y solo si es de IVA. El mapa de aquí
pedía `./*[S_TAX]`, cualquier grupo de impuesto colgado de la raíz, y entraban
dos que no lo son: el de la cabecera, que es el impuesto del documento entero,
y uno del resumen que no dice de qué impuesto es. Ahora pide lo mismo que el
oficial, y una prueba compara el filtro letra a letra con la copia fijada.

**Y lo que se había escrito del corpus, medido antes de arreglarlo.** De las 85
facturas EDIFACT, **13** traen un TAX en la cabecera y **2** uno al final sin el
tipo VAT; esas 15 son las que cambian. En las demás la queja es buena: en 21
facturas la base, el `MOA+125`, va escrita fuera del grupo de impuesto, y no
dentro, que es donde la norma la lee; en otras la cuota viene con el
cualificador 150, 161 o 176 en vez del 124.

| Facturas EDIFACT, de 85 | antes | después |
|---|---|---|
| con `BR-45` | 37 | 25 |
| con `BR-46` | 26 | 14 |
| con `BR-CO-18` | 20 | 30 |

**Diez facturas pasan a «no trae desglose», y no se quedan ahí.** Donde el
único TAX estaba en la cabecera, o al final sin el tipo VAT, sale ahora
`BR-CO-18`. Es verdad donde la norma lo lee, pero quien lo lee va a buscar un
TAX que tiene delante; por eso sale al lado `EDI-IVA-FUERA-DEL-DESGLOSE`, un
aviso que dice cuál hay y por qué no cuenta. Es la idea de
`EDI-TOTALES-DE-OTRA-GUIA`, con el impuesto.

**El margen de la base, BR-{X}-08, sale ahora del esquematrón.** El modelo
abstracto solo dice `$BR-S-08`; la comparación de verdad está en la vinculación
de cada sintaxis, que desde hoy viaja en la copia oficial. Leída de ahí:

| Categoría | UBL | CII | EDIFACT, de 2017 |
|---|---|---|---|
| S, L, M | menos de una unidad | exacta | exacta |
| Z, E, AE, K, G | exacta | menos de una unidad | exacta |
| O | exacta | exacta | exacta |

Aquí había un céntimo para todas, y se equivocaba en las dos direcciones y en
las dos sintaxis: un céntimo de diferencia en la base del tipo general salía
limpio y el esquematrón de CII lo rechaza, y en UBL pasaba lo mismo con la
exenta. Ahora se sigue a cada esquematrón, y lo que dice `sintaxis.py` lo
comprueba una prueba que lee la expresión de cada regla: si el comité la cambia,
se pone en rojo. Lo que pasa por el margen no se calla: sale como
`IVA-BASE-TOLERADA`, un aviso y no una nota, porque una base es una suma y no
tiene redondeo que la explique.

**EDIFACT y Facturae siguen a UBL, y es una decisión.** El esquematrón de
EDIFACT compara todo exacto, BR-CO-17 incluida, pero su último cambio de
contenido es de febrero de 2017; los márgenes de UBL y CII llegaron después y
ese no se tocó. Seguirlo sería volver a rechazar lo que la norma ya acepta.
Facturae no tiene esquematrón europeo. Una prueba comprueba que el de EDIFACT
sigue sin márgenes: el día que un commit nuevo se los ponga, hay que volver a
decidir.

**Y las categorías de una sola entrada se suman sin mirar el tipo**, que es
como lo hacen los dos esquematrones. En el corpus lo cambia una factura: una
línea a tipo cero con un 20% escrito salía con tres errores —el tipo, la base
y la línea sin desglose— y sale con uno, `BR-Z-05`, que es el defecto que
tiene.

**Lo que cambió en las 179 facturas del corpus**: de 1168 incidencias a 1134.
Cada pieza se provocó rompiéndola —quitar el UNS, quitar el filtro de IVA, dar
a UBL el margen de CII, poner a EDIFACT el de 2017, volver al céntimo, volver
a la clave con tipo— y cada una se puso en rojo en su prueba.

**Los precios con el IVA dentro, desde el 18-10-2026.** La norma solo conoce
precios sin IVA, y el libro, el ticket que se canjea por factura y la tienda
los fijan con el IVA incluido. Para escribirlos hay que dividir por (1 + tipo)
y redondear, y el redondeo se multiplica por la cantidad. Quien factura así
suele cuadrar el total con lo cobrado y sacar la cuota por diferencia, y la
cuota se aparta de la base por el tipo: la nota `IVA-CUOTA-REDONDEO` si es
menos de una unidad, `BR-CO-17` si no. Medido con siete facturas de libros al
4%:

| La factura | Cómo cierra | Qué da |
|---|---|---|
| 157 libros, precio sin IVA a 4 decimales | a la letra de la norma, con o sin `BT-114` | limpia |
| 400 líneas de un ejemplar, a 4 decimales | cuota por diferencia | nota, 0,55 |
| 25.000 ejemplares en 3 líneas, a 4 decimales | cuota por diferencia | nota, 0,30 |
| los mismos, a 2 decimales | cuota por diferencia | `BR-CO-17` y `BR-S-09`, 28,80 de cuota de más |

El ERROR es justo, porque la base se queda 27,69 corta de lo cobrado sin IVA.
Lo que faltaba era decir por qué. Ahora, si cada precio por (1 + tipo),
redondeado al céntimo, da un precio con IVA y esos precios por sus cantidades
suman **justo** la base más la cuota, el mensaje lo dice y reparte el total en
base y cuota. Con precios sin IVA de verdad y un error cualquiera, que eso
cuadre al céntimo sería casualidad. No se dice nada si la entrada tiene
cargos o descuentos, si un precio no es por unidad (`BT-149`) o si una línea
no es su precio por su cantidad, ni en EDIFACT y Facturae, donde no se lee la
cantidad base del precio. En el corpus local (172 facturas) no sale en
ninguna: las cuatro con `BR-CO-17` o la nota no cuadran con precios con IVA.
Cada condición se provocó quitándola, y su prueba se puso en rojo. Está en
`tests/test_precios_con_iva.py` y en HALLAZGOS.

**La S se llama régimen general, y no tipo general**, desde el mismo día. En
España la S lleva el 21 %, el 10 % y el 4 %, y el tipo general es solo el
21 %: un libro salía como "S (tipo general) al 4%". El nombre es el de la
lista L4 de la Orden HAC/1028/2026, "Operaciones en régimen general", y una
prueba recorre el glosario para que no vuelva.

### Las reglas pendientes, por grupos: la cuota de cada categoría

De las 132 reglas pendientes, las que se hacen primero son las que tienen
prueba oficial: 101 la tienen y 31 no —las 21 de decimales, entre ellas—, y
una regla sin prueba oficial solo tiene la opinión de aquí. Cada una sale de
`PENDIENTES` al hacerse, y en ese momento sus casos oficiales pasan a
comprobarse uno a uno.

**La primera tanda es BR-{X}-09, la cuota de cada categoría: nueve reglas.**
Son dos reglas con el mismo número:

| Categorías | Qué pide | En qué se diferencia de BR-CO-17 |
|---|---|---|
| Z, E, AE, K, G, O | cuota **cero exacto** | BR-CO-17 redondea a entero a tipo cero y deja pasar 0,40 |
| S, L, M | base por tipo, a menos de una unidad | la misma cuenta; en CII, BR-CO-17 admite la unidad justa y BR-S-09 no |

Y otra vez las dos sintaxis no dicen lo mismo: el esquematrón de CII da las
09 del IGIC y del IPSI (sus BR-IP-09 y BR-IG-09 desde la 1.3.17, que cruzó los
nombres) por duplicadas de BR-CO-17 y las deja en `true()`. Aquí se
sigue a cada uno —EDIFACT y Facturae con UBL—, y qué categorías mira cada
sintaxis lo lee de la vinculación la misma prueba que lee los márgenes.

**Dos reglas de la norma son dos incidencias.** Donde BR-S-09 falla falla
también BR-CO-17, casi siempre, y salen las dos, que es lo que hace el
validador oficial. El caso en que no coinciden es el borde de CII —una cuota a
exactamente una unidad—, y ahí la nota `IVA-CUOTA-REDONDEO` se retira: no se
puede decir a la vez que la norma lo admite y que no.

**En el corpus**, tres facturas: dos EDIFACT con la cuota del tipo general
descuadrada, que ya tenían BR-CO-17 y ahora llevan también BR-S-09, y una con
inversión del sujeto pasivo que cobra 19,13 de cuota y hasta hoy salía sin
ninguna queja sobre la cuota. De 1134 incidencias a 1138.

Provocado cinco veces: el tipo cero con redondeo a entero, CII mirando el IGIC,
la unidad justa que pasa, la nota que no se retira y la regla de tipo cero
quitada; esta última se pone en rojo también en los casos oficiales. Quedan
123 pendientes.

### Los identificadores fiscales de cada categoría

**La segunda tanda es BR-{X}-02, 03 y 04: veintisiete reglas**, las de más
casos oficiales de todas —214—. Si una línea (02), un descuento de documento
(03) o un cargo (04) usa una categoría, la factura tiene que identificar a
quien esa categoría pide:

| Categorías | Del vendedor | Del comprador |
|---|---|---|
| S, Z, E, L, M | cualquiera: BT-31, BT-32 o el del representante, BT-63 | — |
| AE | cualquiera | su identificador de IVA, BT-48, o su registro, BT-47 |
| K | el de IVA: BT-31 o BT-63 | el de IVA, BT-48 |
| G | el de IVA: BT-31 o BT-63 | — |
| O | **ninguno** de IVA | **ninguno** de IVA |

La tabla vive en `iva.py` y una prueba la compara con el texto de cada una de
las veintisiete reglas en la vinculación de UBL: qué identificadores nombra, y
si los nombra para exigirlos o, en la no sujeta, para prohibirlos. Los mapas
miran si el elemento está, como el esquematrón: el `PartyTaxScheme`
de UBL separado por su esquema, el `schemeID` de CII, y en EDIFACT la
referencia VA, FC o GN detrás del NAD de cada parte. GN, el registro del
comprador, es una lectura por analogía: el esquematrón de EDIFACT lo usa para el
del vendedor y no nombra el del comprador en ninguna regla.

**Facturae no dice qué clase de identificador trae, y aquí no se elige.** Cada
parte lleva un `TaxIdentificationNumber`, obligatorio por esquema, y nada dice
si es el de IVA o otro. La regla se evalúa con tres valores —está, no
está, no se sabe—, y con «no se sabe» se calla: en las categorías que se
conforman con cualquiera no hace falta, porque el esquema ya exige el número;
en la intracomunitaria, la exportación y la no sujeta, que dependen de la
clase, no se afirma nada. El borrador del CIUS español sí elegía: leía el
número del comprador como BT-48. Con esa lectura, **toda factura no sujeta que
lleve el NIF del comprador sería error de BR-O-02**, que prohíbe BT-48 en la no
sujeta. Era una consecuencia del borrador, no de la norma. La orden publicada
el 05-10-2026 ya no elige uno solo: admite el NIF del comprador en BT-48, con
«VAT», o en BT-47, con «LOC» y el atributo «FC». Así que una no sujeta tiene
dónde llevarlo sin chocar con BR-O-02: en BT-47, que la regla no nombra y su
esquematrón de UBL no mira, porque busca el `PartyTaxScheme` del comprador con
«VAT».

**Las facturas correctas de las pruebas no tenían identificador.** Cincuenta
pruebas se pusieron en rojo el primer día: las facturas de ejemplo de UBL, CII y
EDIFACT montadas para «pasar limpias» no identificaban al vendedor, y la norma
lo pide. Ahora lo llevan, y las de la no sujeta no llevan ninguno de IVA.

**En el corpus**, cuatro facturas EDIFACT sin la referencia de IVA del
vendedor, y en una ni siquiera su NAD: de 1138 incidencias a 1142. Provocado
siete veces —la intracomunitaria conformándose con cualquiera, la inversión sin
comprador, la no sujeta sin prohibir, «no se sabe» leído como «no está», los
descuentos y cargos contados como líneas, el de IVA de UBL sin filtrar por
esquema y el NIF de EDIFACT buscado en el comprador—, y las siete en rojo.
Quedan 96 pendientes.

### La no sujeta sin nada más, y la entrega intracomunitaria

**Cinco reglas que cierran el IVA por categorías.** BR-O-12, 13 y 14: con una
entrada no sujeta en el desglose, ninguna línea, descuento o cargo de otra
categoría —BR-O-11 ya lo miraba en el desglose; estas lo miran en lo que lo
alimenta—. BR-IC-11 y 12: una entrega intracomunitaria dice cuándo, con la
fecha de entrega o el periodo, y adónde, con el país de entrega.

**Un elemento con solo un comentario dentro está vacío.** Es lo que salió al
pasar los casos oficiales: dos traen `<cbc:ActualDeliveryDate><!--comment
only--></cbc:ActualDeliveryDate>`, y lxml cuenta el comentario como hijo. El
esquematrón mide el texto, `string-length(...) > 1`, y aquí se mide igual.

**Y el esquematrón de CII no encuentra el periodo.** Lo busca con `../../`
desde la raíz del documento, que no lleva a ninguna parte, así que en CII solo
le vale la fecha de entrega. La norma dice «la fecha de entrega o el periodo»,
y aquí se sigue a la norma. En Facturae el periodo tiene sitio y se lee; la
fecha de entrega y el país no, y no se reclaman.

**En el corpus no cambia nada**: ninguna factura mezcla lo no sujeto ni trae
una entrega intracomunitaria incompleta. Provocado cinco veces, las cinco en
rojo; la del comentario, en los casos oficiales. Quedan 91 pendientes.

### Los grupos y lo que tienen que llevar dentro: 42 reglas

**Casi la mitad de lo que quedaba dice lo mismo**: si hay un X, tiene que traer
un Y. Si hay representante fiscal, su nombre, su dirección y su NIF (BR-18 a
BR-20 y BR-56); si hay un descuento o un cargo, su importe, su categoría y su
motivo (BR-31 a BR-33, BR-36 a BR-38, BR-41 a BR-44); si hay una instrucción de
pago, el medio, y si es transferencia, la cuenta (BR-49, BR-50, BR-61). Y las
de su familia: el beneficiario (BR-17), los precios no negativos (BR-27 y 28),
los periodos (BR-29, BR-30, BR-CO-19 y 20), la tarjeta (BR-51), la moneda de
contabilidad (BR-53), los atributos (BR-54), la factura anterior (BR-55), la
dirección de entrega (BR-57), los esquemas de los identificadores (BR-62 a
BR-65), la fecha de devengo (BR-CO-03), la categoría de cada línea (BR-CO-04),
el prefijo del NIF (BR-CO-09), el vendedor identificado (BR-CO-26) y cuatro
repetidas (BR-CO-21 a 24). Viven en `validador/modelo.py`, con 45 campos
nuevos en los cuatro mapas.

**Una tabla de grupos y no de campos.** El esquematrón evalúa cada una sobre un
contexto: sin representante fiscal, BR-18 no corre. Cada fila dice qué grupo,
qué pide y si pide que el elemento esté o que diga algo —texto solo donde las
dos vinculaciones lo piden, que son cuatro—.

**Lo que se decidió, uno a uno:**

| Qué | Decisión |
|---|---|
| Tres valores | Lo que la sintaxis no tiene dónde escribir no se reclama. Con una excepción marcada: la alternativa que una sintaxis no tiene —el código de un motivo en Facturae— no es «no se sabe», es «no está» |
| Las repetidas | BR-CO-21 a 24 piden lo mismo que BR-33, 38, 42 y 44. El oficial las da las dos y aquí salen las dos; una prueba comprueba que la expresión es la misma en UBL y en CII y la fila la misma aquí |
| BR-17 | Las dos vinculaciones dan por error un beneficiario que es el propio vendedor. La de UBL lo compara con el nombre comercial y la de CII con el legal; aquí con los dos |
| BR-53 | Con la moneda de contabilidad igual a la de la factura vale el total de siempre, como en UBL. La de CII exige que sean distintas, y la regla no lo dice |
| BR-CO-09 | La lista de prefijos es la de UBL, comparada con la oficial: la de CII trae AN, que ya no existe, y le falta SS |
| BR-51 | Aviso, como en la norma, y el informe no repite el número de la tarjeta |
| EDIFACT | Representante fiscal el NAD+LC (27 reglas del oficial) y no el AE (una). Sin instrucción de pago: no hay grupo que lo sea. El ALC de línea con importe 509 es el descuento sobre el precio y no uno de línea: 1.498 de bruto menos 225 son los 1.273 de neto del ejemplo 2 de la Comisión, igual que en su gemelo UBL |
| EDIFACT, BR-CO-09 | Se evalúa, aunque el esquematrón de EDIFACT la deje en `true()`: es de la norma, y el esquematrón no se ha tocado desde 2017. Los ejemplos 2 y 6 de la Comisión no la cumplen —`123456789MVA` sin el NO—, y sus gemelos UBL sí |
| Facturae | La transferencia es el 04 de su propia lista, y su esquema también exige la cuenta. Sin representante, beneficiario, direcciones electrónicas ni adjuntos con referencia: no se mira. `Corrective` no es BG-3, porque puede rectificar un periodo sin nombrar factura |

**Y salió uno en casa.** La factura de ejemplo, `ejemplos/fe-0001.xml`, pagaba
por transferencia sin cuenta de abono. Está en HALLAZGOS.

**Medido.** Los 218 casos oficiales de estas reglas pasan a la primera, y las
de CII, EDIFACT y Facturae se montan en `tests/test_modelo.py`. El corpus pasa
de 1142 a 1276 incidencias: 133 de las nuevas caen en 57 facturas EDIFACT y una
en una UBL de prueba sin nada en la línea. De esas 58, 56 ya tenían algún
error; las dos que cambian de veredicto son los ejemplos de la Comisión, por el
prefijo. Provocado quince veces, las quince en rojo. Quedan 49 pendientes.

### Cuántos decimales lleva cada importe: 21 reglas

**Dos como mucho, en todos los importes**: los descuentos y cargos y sus bases,
los totales, el desglose y el neto de cada línea (BR-DEC-01 a BR-DEC-28). Los
precios y las cantidades pueden llevar más. Viven en `validador/decimales.py`, y
buscan los descuentos, los cargos y las líneas con `modelo.grupos`: «descuento 2»
es el mismo en BR-DEC-01 que en BR-31.

**Lo escrito o el valor.** ¿`10.500` son tres decimales? Casi todas las
vinculaciones oficiales dicen que sí, porque cuentan los caracteres que hay
detrás del punto. Dos dicen que no: las de CII para el total del impuesto
redondean y comparan. Aquí se hace lo que haga cada una, regla a regla. Lo
guarda `Sintaxis.decimales_por_valor`, y `test_norma_oficial` lo lee de la
copia oficial. Cuando lo que sobra son ceros, el informe lo dice: el importe
está bien y basta con no escribirlos.

| Qué | Decisión |
|---|---|
| Facturae | Se mira el valor en las veintiuna: su esquema escribe los importes con hasta ocho decimales (`DoubleUpToEightDecimalType`), y `1500.00000000` es un importe de dos. No escribe la base de un descuento, y el total con IVA, el total del impuesto y el redondeo no se leen (ver sus mapas): esas ocho no se miran |
| BR-DEC-13 y 15 en UBL | La vinculación compara la moneda del importe con un `cbc:DocumentCurrencyCode` que busca dentro del importe. El filtro no deja pasar ninguno y la regla se cumple siempre; está medido evaluándola tal cual en `tests/test_decimales.py`. Aquí se miran como dice la norma |
| BR-DEC-15 | El total cuya moneda es la de contabilidad, lo sea también de la factura o no, como en la vinculación de CII |
| EDIFACT | Se cuenta lo escrito, como en su vinculación. BR-DEC-15 y 17 no se miran, porque la moneda de contabilidad y el redondeo no se leen |

**Y cambió cómo se nombra un descuento de línea.** El informe junta los sitios
con comas, y el nombre llevaba otra: «línea 1, cargo 2, línea 1, cargo 3». Ahora
es «cargo 2 de la línea 1», también en BR-41 a BR-44.

**Medido.** No hay ni una prueba oficial de estas reglas. Las 165 de
`tests/test_decimales.py` montan cada importe en las cuatro sintaxis y
comprueban que salte esa regla y ninguna otra. El corpus pasa de 1276 a 1291
incidencias. Las 15 nuevas caen en cuatro facturas EDIFACT que ya tenían
errores, y las 15 son ceros de más —`9999.990000`—; en UBL, CII y Facturae no
sale ninguna. Provocado diecisiete veces, las diecisiete en rojo. Las dos que
quitaban la llamada desde el validador salieron en verde a la primera, porque
las pruebas llamaban al módulo directamente; ahora hay una que pasa por la
entrada. Quedan 28 pendientes.

### Los códigos que tienen que salir de una lista: 22 reglas

**La moneda es de ISO 4217, el país de ISO 3166, la unidad de la recomendación
20 de UN/ECE**, y así hasta veintidós (BR-CL-03 a BR-CL-26). Viven en
`validador/listas_de_codigos.py`, con las listas escritas enteras: la copia
oficial vive en `tests/` y no viaja en la rueda. Las escribe
`python -m herramientas.listas_de_codigos` desde esa copia, y
`test_norma_oficial` las compara una a una con ella.

**Hicieron falta dos esquematrones más.** La copia oficial tenía el de códigos
de UBL y no los de CII y EDIFACT, y sin ellos no se podía saber si decían lo
mismo. Se trajeron del mismo commit con `herramientas/norma_oficial.py`; los
otros 285 ficheros salieron idénticos y la huella cambió por los dos nuevos.

**Una lista por regla, la más al día.** Los esquematrones de UBL y CII dicen la
misma lista en todas las reglas menos en cuatro, y una prueba lo comprueba:

| Qué | Decisión |
|---|---|
| Países (BR-CL-14 y 15) | La de UBL. La de CII todavía tiene AN, las Antillas Neerlandesas, disueltas en 2010, y le falta SS, Sudán del Sur. Es la diferencia de los prefijos de BR-CO-09 |
| Asunto de la nota (BR-CL-08) | La de CII, que tiene los 383 códigos de la de UBL y 18 más. En UBL el asunto va dentro del texto, `#AAI#Texto`, y se lee como en su vinculación |
| Fecha de devengo (BR-CL-06) | Otra lista en cada sintaxis: 3, 35 y 432 en UBL (UNTDID 2005); 5, 29 y 72 en CII (UNTDID 2475). Va en el mapa, `codigos_de_devengo` |
| Categoría del desglose | BR-CL-17, como en la norma y en UBL. El esquematrón de CII la mira con BR-CL-18 porque el elemento se llama igual que el de la línea |
| EDIFACT | Su esquematrón de códigos es de 2017, mira cada elemento de datos en cualquier sitio y ninguna comprobación tiene nombre de regla. Se miran los campos de la norma con las listas de hoy: moneda, países, categorías, motivos y unidades |
| Otra lista | Lo que la sintaxis escribe con una lista suya no se mide contra la europea: en Facturae el medio de pago, el impuesto y la unidad; en EDIFACT el esquema del identificador del artículo (UNTDID 7143) y el devengo, que es el cualificador del DTM. Lo dice `codigos_con_otra_lista` |

**Y salió uno en casa, otra vez.** Los tres ejemplos EDIFACT decían `PCE` como
unidad, que es la pieza de EANCOM y no está en la lista de la norma, ni en la
de hoy ni en la de EDIFACT de 2017. Está en HALLAZGOS.

**Medido.** Los 46 casos oficiales de las 18 reglas que los tienen pasan a la
primera. De las otras cuatro no hay ninguno. Las 43 pruebas de
`tests/test_listas_de_codigos.py` montan cada regla en CII y las que caben en
EDIFACT y Facturae, y exigen que salte esa y ninguna otra. El corpus pasa de
1291 a 1376 incidencias en 58 facturas:

- **53 son EDIFACT.** BR-CL-23 sale en 32, y siempre por `PCE`. BR-CL-19 y
  BR-CL-20 salen por códigos de motivo como `TD`, `DI`, `SF` o `G74`, que no
  están en ninguna de las listas. Solo `ADR`, `ADO` y `ZZZ` son de UNCL 7161
  escritos en un descuento, donde la norma pide UNCL 5189.
- **Las otras cinco son muestras de la extensión de XRechnung**, que usan a
  propósito códigos que la extensión admite y la norma no: `application/xml`,
  `XR01`, `CVD`. Son las únicas que cambian de veredicto.

Provocado dieciocho veces, las dieciocho en rojo. Con eso se vio que comprobar
si un código lleva un espacio dentro era código muerto, porque ninguna lista
tiene uno así, y se quitó. Quedan 6 pendientes.

### Las seis últimas: dos que se hacen y cuatro que no se pueden hacer

**El pago fraccionado italiano, BR-B-01 y BR-B-02.** La categoría B es un
régimen del IVA de Italia —*split payment*—, y la norma le pone dos
condiciones: que la factura sea nacional italiana y que no mezcle la B con la
S. Viven en `modelo.py`. «Nacional» se lee como en la vinculación de CII, con
los países de las direcciones. La de UBL mira todos los `IdentificationCode` y
cuenta así el país de origen de los artículos, que no dice dónde está nadie.

**BR-CO-05 a BR-CO-08 no se pueden comprobar, y no se hacen.** Piden que el
código del motivo de un descuento o de un cargo y el motivo escrito «indiquen
lo mismo»: que el 95 vaya con «descuento» y no con «transporte». Eso es
entender una frase, en cualquier idioma, y las tres vinculaciones oficiales las
escriben como `true()`. Están en `NO_EVALUABLES`, una tercera lista junto a
las hechas y las pendientes, y dos pruebas vigilan la decisión: que siguen
siendo `true()` en UBL, CII y EDIFACT, y que ninguna prueba oficial las hace
saltar. Si el comité les pone una expresión, se ponen en rojo.

**Con esto no queda ninguna pendiente.** Las 223 reglas de la norma están
hechas, 219, o declaradas imposibles con la prueba que lo sostiene, 4. De las
seis de esta tanda no hay ni un caso oficial, y sus pruebas están en
`tests/test_modelo.py`. En el corpus no sale ninguna B, y no cambia nada.
Provocado nueve veces. La primera pasada dejó una en verde: una guarda para
cuando no se sabe el país no hacía nada que no hiciera ya la ruta vacía, y se
quitó.

### El tipo que falta en la línea, el descuento y el cargo

**`BR-{X}-05`, `06` y `07` callaban cuando el tipo no estaba.** Piden el tipo
que toca a cada categoría en cada línea (`BT-152`), descuento (`BT-96`) y
cargo (`BT-103`) de documento. Aquí se miraba el valor cuando lo había, y si
faltaba se daba por bueno con un comentario: «que el tipo falte lo dice
BR-48». BR-48 es del desglose. Una línea exenta sin tipo, con su entrada del
desglose a cero, pasaba sin una queja. Salió el 11-10-2026, al quitar uno a
uno los elementos de las facturas buenas de la orden: el anexo deja esos tres
términos en `0..1`, como la norma, que los necesita opcionales para la O.

**La norma no lo deja ir.** En el esquematrón oficial las tres reglas son una
comparación con el tipo en las tres vinculaciones (`xs:decimal(cbc:Percent) =
0` en UBL, `ram:RateApplicablePercent = 0` en CII, `C_C243/D_5278 = 0` en
EDIFACT), y en XPath una comparación con nada es falsa: la regla salta. En la
O, que pide `not(...)`, es al revés. Las pruebas unitarias oficiales no lo
prueban: de los 78 conceptos que montan en sus casos de estas reglas, ninguno
va sin tipo fuera de la O. Medido antes de tocar nada, sobre `cbf52b4`:

| Factura | En `cbf52b4` | Ahora |
|---|---|---|
| el caso bueno de cada prueba oficial `BR-{X}-05`, `06` y `07`, sin el tipo: ocho categorías por tres conceptos | sin la regla, en los 24 | la regla, en los 24 |
| lo mismo en la O | sin la regla | sin la regla |
| la de la orden con AE, o la exenta, sin el tipo de la línea | sin errores | `BR-AE-05`, `BR-E-05` |
| las de la orden a tipo general, sin el tipo de la línea | `BR-S-08` e `IVA-TIPO-SIN-DESGLOSE` | los mismos y `BR-S-05`, que es la causa |

**Lo que se hizo.** En `iva.py` el tipo que falta cuenta como mal en todas las
categorías menos en la O, con su propio mensaje: dice que falta y no que no
está a cero, y en «Tiene» pone «(sin tipo)», como BR-48. «Falta» es lo mismo
que en BR-48, que no haya un número que leer; un tipo escrito que no es un
número lo denuncia además el XSD. Las fichas de las 24 reglas lo dicen, y la
de `BR-AG-05`, que decía lo contrario, se reescribió. No hay código nuevo ni
cambia ninguna gravedad.

**Lo que hace que no vuelva.** `test_norma_oficial` evalúa con lxml el texto
de las 27 reglas en las tres vinculaciones sobre un concepto sin tipo y lo
compara con lo que dice el motor. lxml habla XPath 1 y no conoce `xs:decimal`:
se cambia por `number`, que con el tipo ausente da lo mismo, y es la única
traducción. Si el comité reescribe alguna para admitir el tipo ausente, se
pone en rojo. No es correr el esquematrón, que aquí no se corre: es evaluar su
expresión en el único caso que importa.

**En el corpus**, de 157 facturas leídas y con el motor de la norma europea
solo (`en16931.validar`): de 1106 incidencias a 1108. Son dos
`BR-E-05`, en dos facturas EDIFACT con tres líneas exentas sin tipo cada una,
que ya traían otros nueve códigos de error de la norma. Provocado once veces,
las once en rojo (en HALLAZGOS).

### El IGIC a cero en CII: se sigue a la norma, y se dice

**`BR-AF-05`, `06` y `07` no dicen lo mismo en cada vinculación.** El texto de
la regla pide para el IGIC un tipo «0 (zero) or greater than zero». La
vinculación de UBL lo escribe `>= 0`; la de CII, `> 0`, y la del IPSI en CII,
al lado, `>= 0`. Una línea de IGIC al 0 % en CII es mala para el esquematrón
oficial de CII y buena para la norma. Está denunciado en el repositorio
oficial: la issue 519, abierta el 07-09-2026, se cerró el 29-09-2026 cambiando
los nombres de las reglas y no la comparación, que el 12-10-2026 seguía igual
en `master` (leído en la web, no descargado).

**Se sigue al texto.** Es lo que se hizo con el periodo que el esquematrón de
CII no encuentra y con el `D_D4461` de EDIFACT: cuando una vinculación no hace
lo que dice el texto de su propia regla, manda el texto. Con los márgenes es al
revés porque ahí el texto no dice nada. **Y se dice en una nota**,
`IVA-CERO-ESQUEMATRON`: quien reciba la factura y la pase por el esquematrón
de CII la verá rechazada, y eso no se calla. No es un aviso porque en la
factura no hay nada que arreglar.

Qué sintaxis rechaza qué está en `Sintaxis.cero_que_rechaza_su_esquematron`,
`{"L"}` en CII, y `test_norma_oficial` lo lee de cada vinculación con un cero
escrito: si el comité arregla CII, se pone en rojo. EDIFACT, cuyo esquematrón
rechaza también el cero del IPSI, va con UBL, como en los márgenes. En el
corpus no cambia nada: de las 19 facturas CII, ninguna lleva IGIC. De 394
códigos a 395. Provocado once veces, las once en rojo (en HALLAZGOS), donde
está también lo que se vio de paso: en `master` las reglas del IGIC y del IPSI
cambian de nombre, y en CII el cambio salió cruzado.

**Y la base que el esquematrón de CII no compara, desde el 08-11-2026.** En la
vinculación de CII, BR-IG-08 y BR-IP-08 empiezan por `every $rate in
../ram:RateApplicablePercent`, como BR-S-08, pero su regla se para en el
`ApplicableTradeTax` y no en su `CategoryCode`: `..` sube a
`ApplicableHeaderTradeSettlement`, donde no hay tipo, el `every` recorre una
lista vacía y sale verdadero sin comparar la base. Está denunciado desde el
12-10-2026 en la issue 534 del repositorio oficial, y se volvió a medir: con lxml
sobre cinco facturas CII de IGIC e IPSI hechas de `ejemplos/cii-A-0001.xml`, la
expresión selecciona 0 nodos y, sin el `..`, 1. No se ha ejecutado el XSLT
oficial, que es XSLT 2.0 y aquí no hay con qué correrlo.

Aquí la base se compara igual en todas las categorías, y una base de IGIC de
140 con las líneas sumando 150 ya salía con BR-IG-08 en ERROR. Lo que faltaba
es decir por qué otro validador da esa factura por buena: ahora lleva además
la nota `IVA-BASE-ESQUEMATRON`, de la casa, que cita la regla con los dos
nombres (en CII son cruzados) y dice que la base hay que corregirla. Es nota
porque no rebaja nada: el error sigue siendo un error. Solo sale al lado de un
error de la base; con la base bien, en UBL y con el IVA general de CII, no.
Qué categorías no compara cada esquematrón está en
`Sintaxis.base_que_su_esquematron_no_mira`, `{"L", "M"}` en CII, y
`test_norma_oficial` lo lee de la vinculación desde el elemento en que se para
cada regla. Provocado: con el campo vacío en CII, 4 pruebas en rojo; sin la
llamada, 3; con Facturae distinto de UBL, 1; con la regla del IGIC de la
vinculación movida al `CategoryCode`, como la arreglaría el comité, 1. De 431
códigos a 432.

**Y lo que se decía de esos nombres era falso.** Al pasar a `BR-AF-*` y
`BR-AG-*`, el 26-08-2026, se contó que `BR-IG-*` y `BR-IP-*` eran un invento
de este proyecto y que no existían en ninguna norma, y la frase se fue
copiando: ese día en el README de entonces, en la cabecera de `facturae.py` y en el
comentario de `iva.REGLAS`; el 06-09, en otro de `iva.py`, y el 12-09, en la
ficha de `BR-AG-01`, que sale en la página. El esquematrón del CEN los usó en
UBL en todas sus versiones publicadas, de la 1.0.0 (2018) a la 1.3.13; la
1.3.14 los cambió por `BR-AF-*` y `BR-AG-*`, que CII había usado siempre, y la
1.3.17, del 12-10-2026, vuelve a ellos. En EDIFACT, el texto de los mensajes
dice `BR-IG` y `BR-IP` también en la 1.3.16. Lo encontró la auditoría de la
1.3.17, el mismo día que salió. Se siguieron enseñando `BR-AF-*` y `BR-AG-*`,
que eran los de la copia fijada, hasta que se trajo la 1.3.17 (abajo). Y la
ficha de `BR-AF-01` contaba una familia de seis reglas, y son diez.

Una prueba de `test_documentacion.py` lee el validador y la documentación y se niega
si una frase nombra esos códigos y, ella o la de al lado, dice que no existen,
que se inventaron o que salieron por analogía, salvo que diga también que eso
es falso. Otras dos atan las fichas a la copia: las de `BR-IG-01` y `BR-IP-01`
tienen que nombrar la versión fijada, y la de `BR-IG-01`, contar las reglas
`BR-IG` que trae. Se pusieron en rojo al traer la 1.3.17, como estaba previsto,
y se volverán a poner el día que se traiga otra.

### La 1.3.17: los nombres de antes, EL y los VATEX-ES

El 24-10-2026 la copia fijada pasó de la 1.3.16 a la **1.3.17**, la del
12-10-2026 (commit `6e35e0ab`, huella `1f67b2a5…` en `test_norma_oficial`).
Sigue siendo la edición de 2017 de la norma. Con la copia nueva y nada más se
pusieron en rojo veinte pruebas, y cada una dijo una cosa que había cambiado.
Lo decidió el titular el 12-10-2026, con la auditoría delante.

**Los nombres del IGIC y del IPSI.** Aquí vuelven a ser `BR-IG-*` y `BR-IP-*`
en todas las sintaxis, que es como los llama el modelo de la norma en la 1.3.17
y como los llama UBL. CII los cruzó (su `BR-IP-*` es el IGIC y su `BR-IG-*`, el
IPSI) y EDIFACT sigue con `BR-AF-*` y `BR-AG-*`. Qué nombre da cada
esquematrón está en `Sintaxis.familias_de_su_esquematron`, y
`test_norma_oficial` ya no lo escribe a mano: lo lee de cada vinculación por la
categoría que nombra cada regla, no por su nombre. Con el mapa escrito por
nombre, el IGIC de CII se habría comparado con el IPSI de aquí sin que nada lo
dijera. La nota del cero cita las dos, `BR-IP-05 (aquí, BR-IG-05)`, porque la
primera es la que verá quien la valide con el esquematrón de CII. Las fichas
`BR-IG-01` y `BR-IP-01` cuentan los tres nombres, y las otras dieciocho dicen
en una frase que en CII es al revés y cuál es su ficha.

**Las direcciones.** Las veinte fichas `BR-AF-*` y `BR-AG-*` estaban
publicadas y en el sitemap: redirigen con un 308 a la de su categoría, número
a número. Las dieciocho sin cero que ya había (`/codigo-BR-AF-1`) van directas
a la nueva, sin cadena, y hay dieciocho nuevas para `BR-IG-1` y `BR-IP-1` a
9. Dos pruebas lo guardan: que cada vieja vaya a la de su categoría y no a la
otra, y que ninguna redirección lleve a otra.

**EL, Grecia.** La 1.3.17 lo quitó de la lista de `BR-CO-09` al ponerla al día
con ISO 3166, donde Grecia es GR. Pero EL es como escribe Grecia su prefijo en
el IVA europeo: el artículo 215 de la Directiva 2006/112/CE la autoriza, y el
VIES lo da así. Aquí se sigue admitiendo, con la nota `IVA-PREFIJO-EL`, que
explica que la 1.3.17 lo rechaza y la 1.3.16 lo admite. GR corresponde al
país de la dirección. El CEN restauró EL para UBL y CII en el
[cambio 07682d7](https://github.com/ConnectingEurope/eInvoicing-EN16931/commit/07682d7185214989c903923664ae5cf233b4cf31)
([incidencia 532](https://github.com/ConnectingEurope/eInvoicing-EN16931/issues/532)).
La corrección es posterior a los artefactos fijados. Al renovarlos,
`test_norma_oficial` comprueba si corresponde revisar la nota.

**Los VATEX-ES.** La lista CEF-VATEX trae dieciocho códigos de exención de
España, del IVA, del IGIC y del IPSI, que el CEN anunció para usarse en la
norma desde noviembre de 2026 (issue 525 de su repositorio). Valen, con la nota
`IVA-VATEX-ES`, que dice que la 1.3.16 no los tiene y los rechaza con
`BR-CL-22`. El día lo da el registro de la Comisión Europea, leído el
26-10-2026: la versión 9.0 de la lista y la 1.3.17, publicadas el 12-10-2026,
hay que tenerlas en uso desde el 15 de noviembre, y como ese día cae en domingo,
desde el lunes 16. La nota dice el mes.

**Las listas.** Se regeneraron las catorce. Además de los VATEX-ES: STD sale de
las monedas y entra STN (São Tomé cambió de moneda en 2018), ISO 6523 gana
0249, 0250 y 0251, y EAS pierde 0219 y 0220 y gana 9960. Y dos diferencias
entre UBL y CII que esto contaba desaparecen: los países de CII ya no traen AN
ni les falta SS, y los asuntos de nota de la vinculación de UBL son ya los
mismos que los de CII. `BR-DEC-13` y `15` de CII envuelven el valor en
`xs:decimal`, y siguen mirando el valor.

[Volver al índice técnico](../REFERENCIA.md)
