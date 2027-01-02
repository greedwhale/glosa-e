# Mensajes EDIFACT

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

## EDIFACT: el cuarto formato

El RD 238/2026 admite cuatro formatos y este validador entendía tres. A un
EDIFACT le contestaba «solo se ha identificado, no validado», que para quien
recibe la factura es lo mismo que no tener validador.

Y había algo peor de lo que decía el aviso: **los ejemplos EDIFACT de la propia
Comisión Europea ni siquiera llegaban a esa frase**. Se publican en ISO 20625
—el mismo mensaje escrito como XML— y, como su raíz no es Facturae ni UBL ni
CII, salían por la puerta de «formato no reconocido». El validador decía no
saber qué era el fichero de referencia de uno de los cuatro formatos que admite
la ley.

### Por qué EDIFACT cuesta más que añadir un mapa

Los otros tres formatos son XML: se parsean con lxml y se leen con XPath, y por
eso a cada uno le basta con rellenar una `Sintaxis` en `sintaxis.py`. EDIFACT no
es XML. Es una tira de segmentos separados por apóstrofos donde **el significado
de cada dato es su posición**:

```
NAD+SU+++OTTO HARRASSOWITZ+KREUZBERGER RING 7C-D+WIESBADEN++65174+DE
```

Ahí no pone «nombre» ni «país» en ninguna parte. Pone que el cuarto elemento del
NAD es el nombre y el noveno el país, y eso hay que saberlo de antes.

**Y la dificultad de verdad: EDIFACT tampoco marca los grupos.** En XML, que una
línea tenga su propio IVA se ve porque el IVA está dentro de la línea. Aquí va
todo al mismo nivel y quién cuelga de quién se deduce del orden:

```
LIN+1   QTY+47:100   MOA+203:18550   TAX+7+VAT+++:::21+S   LIN+2
```

Ese TAX es el de la línea 1, y se sabe solo porque viene detrás del LIN y antes
del siguiente. Reconstruir esa jerarquía es casi todo el módulo, y es la parte
que puede fallar **en silencio**: un IVA de línea colgado del documento no da
error de lectura, da un desglose equivocado.

### La decisión que ahorra el resto

Una vez reconstruida la jerarquía se escribe como XML, con la forma de
ISO 20625. A partir de ahí no hay nada especial: las reglas de EN 16931 y la
aritmética del IVA son las de siempre, sobre un árbol y con XPath. Las dos
maneras de traer un EDIFACT —la tira y el XML— acaban en el mismo sitio, y las
reglas se escriben una sola vez.

`sintaxis.py` prometía desde el primer día que «añadir una sintaxis nueva
debería ser rellenar otra `Sintaxis` sin tocar ninguna regla». Nadie lo había
comprobado. Resultó ser cierto salvo en **un campo**: UBL y CII escriben «esto
suma» con un booleano y EDIFACT con una letra —C de cargo, A de descuento—, así
que la comparación con «true» daba descuento en todos los cargos y los restaba
en vez de sumarlos. Es un campo más en el mapa, no un `if` en las reglas.

### El mapa no nombra ningún grupo, y es lo importante

En EDIFACT los grupos van numerados —SG1, SG2, SG27— y **esa numeración depende
de la versión del directorio**. En la D.14B que publica la Comisión, las líneas
son el SG27; en otras versiones, otro. Un mapa con el número dentro obligaría a
una tabla por versión y a no saber leer las que no estuvieran, y las facturas
reales no usan la misma versión que los ejemplos oficiales.

Preguntando en cambio por lo que hay dentro —«el grupo que contiene un
`S_LIN`»— la misma ruta vale para las dos, y para las que vengan.

### El hueco que no era inofensivo

La tabla de qué cuelga de qué se dedujo al principio de los nueve ejemplos de
la Comisión, y le faltaba media docena de segmentos que esos nueve no usan.
Parecía inofensivo: lo que no está en la tabla, no se lee.

No es eso lo que pasa. **Un segmento que no está en el grupo no se queda fuera:
lo cierra.** Un `PAC` —el embalaje de una línea, que muchas facturas de almacén
llevan— cerraba la línea, y el `MOA` que viniera detrás dejaba de ser el
importe de esa línea para convertirse en un total de la factura. Sin un solo
error por ninguna parte: los importes de las líneas contados como totales.

Así que la tabla se contrastó contra la gramática D.96A de `bots-edi`, un
proyecto de EDI que no tiene nada que ver con este. Salieron once grupos que
faltaban, y la tabla de ahora es la unión de las dos: lo que enseñan los
ejemplos de la D.14B y lo que dice esa gramática de la D.96A. La prueba del
`PAC` va con su control: quitando ese segmento de la tabla, el importe de la
línea se pierde.

La D.93A, que es la de EANCOM 93, se contrastó igual el 13-10-2026: contra su
gramática en `bots-edi` y contra el directorio que publican edifactory.de y
Stylus Studio, que dicen lo mismo. Faltaban dos segmentos que la D.96A ya no
tiene: `QVA`, las diferencias de cantidad, suelto en la línea, y `API`, la
información adicional del precio, en el grupo del precio. Con cualquiera de
los dos, la línea perdía su importe o su IVA, y una factura correcta salía con
BR-24, BR-26 y BR-CO-04. Están en la tabla desde ese día, con su prueba y su
control. Las posiciones de los datos que leen las reglas son las mismas en la
D.93A que en la D.96A.

Queda un caso que la tabla no sabe distinguir, porque no mira el contexto: un
`RFF` detrás del `MOA` de una línea se cuelga del `MOA`, y no de la línea. Detrás
del `MOA` de los totales sí es suyo. Ninguna regla lee el `RFF` de una línea.
Medido con un segundo lector que coloca cada segmento según la gramática, pasa
en 2 de los 247 segmentos de los cuatro mensajes D.93A del corpus, y en 9 de
los 46.949 de los 258 D.96A.

Lo que distingue un dato de otro no es dónde está sino el **cualificador**: el
total sin impuestos y el importe de una línea son los dos un `MOA`, y lo único
que los separa es que uno dice 389 y el otro 203. Esos códigos no se copiaron de
una tabla: se comprobaron **haciendo la cuenta en los nueve ejemplos de la
Comisión**. El 79 es la suma de los 203 en los nueve; el 388 es el 389 más el
176 en los nueve. Es la única manera de saber que un cualificador significa lo
que uno cree.

### Contra ficheros que no ha escrito este proyecto

**Los nueve ejemplos de la Comisión pasan sin un solo error.** Antes ni se
reconocían. Y no es que no se lea nada: hay una prueba de que a los nueve se les
encuentran las líneas, el desglose y los totales, porque una factura de la que
no se saca ningún importe tampoco da errores de cuadre.

**Y cuatro facturas en tira, de las que viajan.** Estas traen dentro su propia
respuesta: el UNT declara cuántos segmentos lleva el mensaje y el UNZ cuántos
mensajes el sobre. Esas cuentas las escribió quien emitió la factura, así que
cuadrar con ellas es una prueba que no se aprueba uno solo.

La de **Otto Harrassowitz** es la que más dice: una librería alemana facturando
suscripciones a una biblioteca universitaria, 2.964 caracteres en una sola tira
sin un salto de línea, con apóstrofos dentro de los títulos de las revistas.
Declara 138 segmentos. **Salen 138 si el carácter de escape se trata bien y 139
si no**, y hay una prueba de las dos cosas: la que comprueba que salen, y la que
comprueba que sin tratarlo no saldrían.

De ese lote, una viene mal de origen: la de `ballerina` dice llevar dos grupos
funcionales y lleva uno. Es un fichero de demostración y está mal; que salte es
lo correcto, y la prueba lo dice con su nombre en vez de bajar el listón.

### Lo que la norma obliga a contar

Un EDIFACT al que le falta un trozo **sigue pareciendo legible**: los segmentos
que quedan están perfectamente formados. Lo único que lo delata es que la cuenta
no sale. Por eso `ejemplos/edi-0002-cortado.edi` es la misma factura que
`edi-0001.edi` con tres segmentos menos y sin tocar el UNT:

```
ejemplos\edi-0002-cortado.edi
  EDIFACT v96A (factura) · dice seguir EN 16931 — 1 error(es), 1 aviso(s).

  [EDI-MENSAJE-DESCONTADO · ISO 9735] El mensaje dice tener un número de
  segmentos distinto del que tiene. Esa cuenta incluye el UNH y el UNT, y es
  lo único que delata un fichero al que le falta un trozo.
    Campo: UNT, número de segmentos
    Debería ser: 38
    Tiene: 35
```

### Un total que está, pero con el código de antes de la norma

EN 16931 fijó qué cualificador va en cada campo, pero las facturas EDIFACT
llevan décadas circulando con las guías de cada sector, que eligieron otros.

Lo que se vio primero en cuatro facturas reales no es que se ignore la norma,
sino algo más incómodo: **se solapan**. Y contando los 64 ficheros ajenos —251
mensajes con totales— la cosa sale más nítida de lo que parecía:

| Cualificador | Qué es | En cuántos de los 64 |
|---|---|---|
| `79` | suma de las líneas — **de la norma** | 47 |
| `125` | base por categoría — **de la norma** | 44 |
| `124` | cuota por categoría — **de la norma** | 40 |
| `77` | total del documento — *no es de la norma* | 31 |
| `9` | lo que hay que pagar — **de la norma** | 20 |
| `86`, `131`, `129`, `128` | totales de guías de sector | 16, 6, 6, 1 |
| `388` | total con impuestos — **de la norma** | 1 |
| `389` | total sin impuestos — **de la norma** | **0** |

Los códigos de la norma para las **líneas** están en casi todos: el 79 en 47 de
los 64. Los códigos de la norma para el **total del documento** casi no están:
el 389 no aparece ni una sola vez en 265 mensajes, y el 388 en uno solo. En su
lugar, el 77 en 31 ficheros.

De los 251 mensajes que llevan totales, **192 no usan ninguno** de los tres
que EN 16931 mira, 43 los mezclan con otros y 16 usan solo los suyos.

O sea que un documento puede ir con los códigos de la norma en casi todo y
salirse justo en el que más se mira. Y no es una rareza de un emisor: es lo
normal.

Sin decirlo, esa factura recibe «falta el importe total con impuestos
incluidos». Es verdad que falta donde la norma lo pone, pero quien lo lee
entiende que no está y se va a buscar un dato que su factura ya trae. Decirlo
entero cuesta una línea y cambia la tarea:

```
[EDI-TOTALES-DE-OTRA-GUIA · ISO 9735] Los totales de esta factura no llevan los
códigos que usa EN 16931, sino estos: 128 (el total). Por eso las reglas
europeas dan por ausente el total sin impuestos, el total con impuestos y lo
que hay que pagar: el importe está escrito, pero con un código que la norma no
mira. Es lo normal en las facturas EDIFACT de antes de la norma, y para
cumplirla hay que cambiar el código, no añadir el importe.
  Debería ser: 389 sin impuestos, 388 con impuestos, 9 a pagar
  Tiene: 128
```

### Tres cosas que se saltaban en silencio

Salieron al conectar EDIFACT, y ninguna es de EDIFACT:

- **`codigo_unico.extraer` reventaba** con un `XMLSyntaxError` ante cualquier
  EDIFACT plano. Era verdad que no es XML, y no venía a cuento. Estaba así desde
  antes de esta rama, y se comprobó en un árbol de trabajo del commit anterior
  para no atribuirse un fallo ajeno ni escaparse de uno propio.
- **Apuntar a una carpeta no recogía los `.edi`**, y el resumen contaba los
  ficheros que sí había mirado. Es la forma exacta de dejar a alguien creyendo
  que ha revisado un lote entero.
- **El navegador no dejaba ni elegir un EDIFACT**: el selector admitía `.xml` y
  `.xsig`, así que el cuarto formato era invisible ahí.

### Y dos frases que prometían de más

Prometer de más es el peor fallo que puede tener un informe, porque lo que
promete es de lo que se fía quien lo lee.

La primera decía «no se ha comprobado la forma: **falta** el esquema de este
formato. Los que le tocan se llaman **(ninguno)**» —dos mitades que se
contradicen— sobre algo que no tiene esquema porque no es XML. Ahora es una
nota, que es lo que corresponde a algo que se ha dado por bueno y con qué:

```
[XSD-NO-APLICA · Esquema XSD] La forma no se ha comprobado contra un esquema
XSD, y no hace falta: EDIFACT no es XML y no tiene ninguno. En su lugar se han
comprobado las cuentas que la propia norma obliga a llevar en el sobre.
```

La segunda es la frase del final, la que dice de qué se ha fiado quien lee. Se
apuntaba «se ha comprobado la forma contra el esquema XSD» en un lote de puro
EDIFACT, donde no se había mirado ningún esquema, y a la vez **no se apuntaba
las reglas EN 16931**, que sí se habían pasado. Prometía de más por un lado y de
menos por el otro.

### Contra 64 ficheros que no ha escrito nadie de aquí

Los nueve ejemplos de la Comisión son facturas conformes hechas por quien
escribió la norma, y por eso valen para comprobar el mapa de campos. Pero no
se parecen a lo que llega: son limpios, todos del mismo directorio, y todos
declaran los separadores de siempre. Así que se buscaron ficheros EDIFACT
INVOIC en repositorios públicos de proyectos de EDI que traen casos de
prueba, y se bajaron **64**: facturas de Otto Harrassowitz a bibliotecas
universitarias, de Casalini Libri y W.S. Hein a Cornell, del mercado
energético alemán, y un corpus anonimizado de un proyecto de validación.
Siete versiones del directorio —D.93A, D.96A, D.96B, D.97A, D.01B, D.06A,
D.07A—, seis subconjuntos de sector, y **265 mensajes**.

**Lo que aguantó**, que es lo que más importa: la reconstrucción de grupos,
la parte que puede fallar sin dar error. En los 64 se comprobaron tres
cuentas que no dependen de este código —que cada `LIN` del fichero plano
salga como una línea del árbol, que ningún `MOA+203` acabe fuera de su línea,
y que las etiquetas sean etiquetas—. Las tres cuadran en todos. No apareció
ningún caso nuevo del tipo del `PAC`.

**Lo que no aguantó**: dos averías, y las dos de aquí.

#### El UNA de cinco caracteres

El UNA es lo que declara los separadores, y la norma dice seis caracteres:
componente, elemento, decimal, escape, un hueco reservado y terminador. **23
de los 64 escriben cinco**, saltándose el hueco: `UNA:+.?'UNB…` en vez de
`UNA:+. Son 18 emisores distintos en el UNB, asi que
no es la mania de uno.? 'UNB…`.

El lector cogía el sexto carácter, que era la `U` del `UNB`, y partía el
fichero por cada letra U. Ni un solo `UNH`, y la respuesta era esta:

```
[EDI-SIN-MENSAJE · ISO 9735] El fichero no trae ningún segmento UNH, que es
el que abre un mensaje. Sin él no hay nada que validar: lo que hay es un
sobre vacío.
```

Sobre un fichero con veinticuatro facturas dentro. Eso no se parece a un
fallo: no hay excepción, no hay aviso a medias. Hay una frase entera, en buen
castellano, que explica con precisión algo que no ha ocurrido — y quien la
lea archivará el fichero como vacío.

Leerlo bien no es adivinar. Detrás del UNA solo puede venir el UNB, porque
ISO 9735 no admite otra cosa ahí; así que se prueban las dos longitudes y se
queda la que deja un UNB detrás. Se acepta, y **se dice sobre qué base**:

```
[EDI-UNA-DE-CINCO · ISO 9735] El UNA declara cinco caracteres de servicio en
vez de los seis que manda ISO 9735: falta el hueco reservado. Se ha leído el
último como terminador de segmento, que es la única lectura posible porque
detrás del UNA solo puede venir el UNB.
```

#### Un apóstrofo sin soltar, y una traza de Python

Tres de los 64 traen un carácter de servicio dentro de un dato sin soltar con
`?`: el título de una revista checa en uno, un nombre de empresa con
apóstrofo —«…ER'S HANDELSGESELLSCHAFT MBH»— en los otros dos. El segmento se
parte por ahí, y el trozo de detrás no es un segmento: su «etiqueta» era
`A HISTORICKY <FORMERLY`. Con eso `lxml` no puede montar un elemento y
levanta un `ValueError` — que no salía por el informe sino por la consola,
como una traza, **y se llevaba por delante los otros 63 ficheros del lote**.

Conviene decir de quién es el destrozo, porque no es de quien parece. Ese
fichero es **la misma factura** que la de Harrassowitz que ya estaba entre
las muestras —número 246816, 8 de febrero de 2021—, publicada en otro
repositorio como caso de prueba: le quitaron la dirección del comprador y le
metieron el apóstrofo. El emisor escribe bien el escape; lo rompió quien lo
manipuló después. En el corpus anonimizado pasa algo parecido, con el
anonimizador sustituyendo un nombre de empresa. Da igual: ficheros así
circulan, y la respuesta a uno de ellos no puede ser una traza.

Ahora se aparta el trozo y se dice qué pasa. Apartarlo importa por algo más
que por no reventar: un trozo con una etiqueta que no está en la tabla de
grupos no se queda fuera del grupo, **lo cierra**, que es exactamente lo del
`PAC`. Si el corte cae dentro de una línea, los importes de esa línea pasan a
contarse como totales de la factura sin dar ningún error.

Y hay una forma de saber que apartarlo era lo correcto y no una comodidad:
**la cuenta la lleva otro**. A ese fichero le tocaron el título pero no el
UNT, que sigue declarando 138 segmentos. Con el trozo dentro salen 139;
apartándolo, 138. El otro declara 32 y salen 35; apartando los tres, 32. Es
decir: la cuenta que escribió el emisor sirve para detectar un destrozo
posterior al emisor.

Es además el reverso exacto de la muestra que ya había. En el original de esa
misma factura el escape está bien puesto y los 138 solo salen si se trata; en
la copia manipulada falta uno y los 138 solo salen si se aparta el trozo. La
misma comprobación caza las dos cosas, en las dos direcciones, porque el 138
no lo ha escrito este código.

#### Y un fichero que se llevaba el lote por delante

Ese `ValueError` está arreglado, pero que se llevara el lote es otra cosa y
había que arreglarla aparte. Apuntar a una carpeta de quinientas facturas y
que la séptima esté mal terminaba en una traza y **ninguna** de las otras
cuatrocientas noventa y nueve revisada; desde un script, en un código de
salida distinto de cero, que es el mismo que se ve cuando hay facturas con
errores.

Los ficheros son de otros y siempre habrá uno que traiga algo no previsto.
Ahora eso se cuenta como un error del fichero —para que el lote no dé por
bueno lo que no ha mirado— y se dice de quién es la culpa:

```
[VALIDADOR-SE-ATRAGANTA · Fichero] Este fichero ha hecho fallar al validador:
ValueError: … El fallo es del validador, no necesariamente de la factura, y
hay que arreglarlo aquí. Los demás ficheros del lote sí se han revisado.
```

#### Lo que los ficheros traían mal de origen

De los 64, unos cuantos vienen con defectos suyos, y separarlos de los de
aquí es la prueba de que las cuentas del sobre sirven:

- **W.S. Hein** cierra el intercambio con una referencia distinta de la que
  abrió: el UNB dice `000000767` y el UNZ `000000751`. Es también el único de
  los 64 con separadores propios —`UNA^<.? >`: componente `^`, elemento `<`,
  terminador `>`—, que es justo para lo que existe el UNA y hasta este
  fichero no había ninguno que lo demostrara. Todos los demás declaran los de
  por defecto, así que un lector que se saltara el UNA habría pasado igual.
- Varios del corpus anonimizado declaran en el UNZ más mensajes de los que
  llevan: se extrajo un trozo del intercambio y no se rehízo la cuenta.
- Uno declara 48 segmentos en un mensaje y lleva 47. Los otros seis mensajes
  del mismo fichero cuadran exactamente, y eso es lo que dice que el
  descuadre es suyo y no de la lectura.

Cinco de los 64 se han quedado como muestras permanentes, con su procedencia
anotada. Como el resto de `muestras/`, no se versionan: son facturas de
terceros.

[Volver al índice técnico](../REFERENCIA.md)
