# Instalación y consola

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [Instalación](#instalación)
- [Cómo se usa](#cómo-se-usa)
- [Ejemplo de salida](#ejemplo-de-salida)

## Instalación

Una sola dependencia, lxml, y no es opcional: el parser endurecido, la
validación XSD y el XPath sobre namespaces salen todos de ahí.

```bash
pip install -e .
```

Deja disponible el mandato `factura-e` y también `python -m validador`, que
hacen lo mismo. Para pasar los tests, `pip install -e ".[dev]"`.

Necesita Python 3.10 o posterior. Está probado en 3.14.

## Cómo se usa

```bash
factura-e ejemplos --hoy 2026-09-20
```

Acepta ficheros sueltos, carpetas —**enteras**, subcarpetas incluidas— o comodines.
En el modo clásico devuelve 0 si el lote se ha validado sin errores en los
controles ejecutados, 1 si hay errores o archivos sin comprobar y 2 si no hay
nada que mirar. Con `--solo-errores` se filtran las incidencias y se conserva
el alcance de las comprobaciones.
Con `--esquemas CARPETA` comprueba además la forma, con `--anclas CARPETA` de
quién es la firma y con `--revocaciones CARPETA` si el certificado sigue vivo;
véanse [los esquemas](esquemas.md) y [la confianza](confianza.md). `--ver-anclas` y `--ver-revocaciones` enseñan lo que hay
instalado y no validan nada.

**Selección de controles españoles.** En modo automático se necesita el país
postal ES del emisor (ESP en Facturae), sin contradicción con sus prefijos
fiscales reconocidos. Antes, la falta de país y de prefijo podía activar estos
controles. Ahora, si falta el país, es desconocido o hay datos discordantes,
el informe explica qué se omite, incluso con `--solo-errores` y `--recuento`.
Puede cambiar el código de salida si el único error era de un control omitido.
Se conservan las comprobaciones europeas del formato y el examen de las firmas
presentes. La selección territorial no determina obligaciones legales.

Con `factura-e --controles-espanoles ejemplos` se solicitan para todo el lote
el contraste de tipos de IVA, la nota de firma externa y el código único
(incluidos los cruces), según el formato. En Python se usa
`controles_espanoles=True` en `factura.validar`, `validar_archivo` o
`validar_lote`. La web ofrece esa elección para el próximo lote de archivos
propios. El control del NIF del receptor requiere además un país español
coherente para esa parte. La llamada específica `codigo_unico.validar`
sigue siendo una petición directa de revisión del código.

### Modo estricto de consola

`--estricto` evalúa el alcance de cada archivo antes de aplicar los filtros.
Por ejemplo, para exigir las reglas comunes de referencia y el esquema
en una instalación que ya disponga de los XSD:

```sh
python -m validador --estricto --perfil urn:cen.eu:en16931:2017 --version-reglas 1.3.17 --capa esquema ejemplos/caso-ubl-cuadre-corregido.xml
```

| Salida | Significado en modo estricto |
|---|---|
| 0 | Se ejecutaron los controles exigidos y no se detectaron errores. |
| 1 | Se ejecutaron los controles exigidos y hay errores en archivos o cruces. |
| 2 | Falta cobertura, hay un fallo técnico, faltan archivos o la petición es inválida. |

En lotes, 2 prevalece sobre 1 y 1 sobre 0. Los avisos y notas conservan su
gravedad. Un aviso puede documentar que faltó una comprobación exigida.
`--solo-errores` y `--recuento` conservan la decisión. El detalle identifica
los archivos por su posición y el recuento agrupa los motivos.

El mínimo es el contenido y, para UBL, CII y EDIFACT, la selección inequívoca
del perfil común de 2017. Se evalúan las reglas implementadas. Una declaración
de 2026, un identificador ambiguo o ausente, Peppol y el anexo español parcial
devuelven 2. En Facturae se evalúa su contenido propio. Las respuestas con
contenido parcial tampoco satisfacen el mínimo.

- `--perfil` exige el identificador exacto en todos los archivos. No cambia
  el perfil detectado ni activa reglas adicionales.
- `--version-reglas` exige la versión ejecutada de las reglas de contenido,
  por ejemplo `1.3.17`. La versión de UBL y el año del marcador son independientes.
- `--capa` es repetible. Admite `contenido`, `perfil`, `esquema`, `nacionales`,
  `firma`, `cadena` y `revocacion`. Una capa exigida que no aplica, se omite
  o queda parcial da 2. Exigir controles nacionales no los activa. Para
  solicitarlos expresamente se conserva `--controles-espanoles`. Exigir cadena
  requiere que las firmas verificadas lleguen a un ancla.

Estas opciones requieren `--estricto`. Para exigir esquema, firma, cadena o
revocación hay que indicar las capas correspondientes. Un 0 solo se refiere
al alcance solicitado y no certifica la aceptación por el destinatario.

### Registro de ejecución por archivo

Las entradas de [factura](../validador/factura.py) guardan en `Informe.cobertura`
el esquema, el contenido, el perfil, los controles nacionales, la firma
incorporada, la cadena del firmante y la revocación. Cada capa distingue
ejecución, alcance parcial, omisión, fallo técnico y controles ajenos al
caso. Una capa sin ejecutar no tiene resultado. La versión queda vacía
si el control carece de una versión propia identificable.

El registro conserva los códigos antes de filtrar, las sustituciones entre
reglas y los XSD aplicados en orden. Un esquema posterior que ayude a
diagnosticar el fallo no sustituye al inicial. Las comprobaciones entre
archivos pertenecen al lote. El detalle identifica los archivos sin comprobar
y aquellos con reglas de perfil pendientes. El recuento compartible agrupa
las siete capas por estado, sin nombres ni identificadores del XML.
`PERFIL-NO-MEDIDO` sigue visible como límite incluso al combinar
`--solo-errores` con `--recuento`. Un código de salida 0 no acredita el
cumplimiento de un perfil.

### Cómo se seleccionan las reglas de una factura

[El registro de perfiles](../validador/perfiles.py) distingue la edición que
declara el documento de la versión del conjunto de reglas. Los identificadores
europeos de 2017 y 2026 usan las comprobaciones comunes implementadas y
contrastadas con los artefactos CEN 1.3.17. El segundo identificador por sí
solo no acredita cobertura de la edición de 2026. Nombrar Peppol, XRechnung
u otro perfil en el informe tampoco significa que se ejecuten sus reglas.

Para aplicar el anexo I español se requiere una factura UBL Invoice, una
versión compatible y un único identificador exacto de la orden. El valor
completo del borrador de abril se contrasta con la orden para explicar qué
debe cambiar y produce el error SPFE-ESPECIFICACION. Una coincidencia parcial
no autoriza excepciones. La elección del esquema XSD se hace por separado.

La lista L4 amplía las categorías admitidas en BR-CL-17 y BR-CL-18. La ruta
adicional de BT-47 cuenta en BR-AE-02. BR-CO-16 solo se retira al obtener
un resultado SPFE-TOTAL-A-PAGAR por las líneas de cobro, incluso si ese
resultado explica por qué no se puede cuadrar el importe. Sin ese resultado
se conserva BR-CO-16.

El montaje del sitio y la creación del paquete comprueban el registro antes
de escribir. Para cambiar la huella de la combinación probada, revisar
primero las fuentes, la compatibilidad y el alcance. Añadir casos positivos y
negativos a [las pruebas](../tests/test_perfiles.py) y contrastar las diferencias
con la referencia europea.

**`--recuento`, para mandar el resultado a otra persona, desde el 19-10-2026.**
En vez del informe de cada fichero saca cuántas veces sale cada código y en
cuántos documentos, con su gravedad y su norma, y cuántos documentos hay de
cada formato. Si quieres compartir las cifras, revisa el recuento antes de
mandarlo. El informe individual incluye el nombre de cada fichero, el
valor que está mal y, entre ficheros, el código único, que es el NIF, el
número y la fecha. El recuento no lleva mensajes ni campos (un mensaje puede
citar el valor), ni las carpetas de los esquemas y las anclas, que pueden
llevar el nombre de usuario del equipo. Lo vigila
`tests/test_recuento.py`, que no mira una lista de datos escrita a mano: saca
todos los textos de las facturas de `ejemplos/` (cada valor y cada atributo
del XML, cada elemento del EDIFACT) y los nombres de los ficheros, y falla si
alguno sale. Cuatro roturas provocadas la ponen en rojo: el nombre del fichero
en los formatos, el valor de la incidencia en su línea, contar las veces por
documento y que la consola imprima el informe normal. La tercera no mordía con
los ejemplos, donde ningún código sale dos veces en la misma factura, y por eso
hay una prueba con un lote hecho a mano.

**Con las combinaciones, también desde el 19-10-2026.** El recuento dice además
cuántos documentos llevan exactamente los mismos códigos, y en los formatos, el
código del tipo de factura (380, 381, 384...; en Facturae, el tipo y la clase,
como FC OO). Lo pidió la prueba del informe de ejemplo (paso 14b): con solo las
cuentas, que las 18 facturas de `SPFE-RETENCION` fueran las mismas 18 de
`BR-CO-16` se deducía de que los números coincidían, y el informe tenía que
decirlo como deducción. Con las combinaciones se lee: una línea de 18
documentos con los dos códigos juntos, y otra con las 3 rectificativas (384),
que son las que sí cuadran el total. Lo que llevan todos los documentos se
dice una vez arriba y no se repite en cada línea, porque las dos notas que
lleva cualquier factura de la solución pública tapaban lo demás; con un solo
documento no se saca nada en común. El tipo es texto del documento, así que
solo sale si es un código: tres cifras, o los de las listas cerradas de
Facturae; si trae otra cosa, dice "tipo sin código" y no lo copia. Seis
roturas provocadas lo ponen en rojo: contar lo que contiene en vez de lo
exacto, sacar lo común de un documento solo, quitar el filtro del tipo, poner
el formato en cada línea con un formato solo, y perder el tipo en Facturae o en
los abonos de UBL; y dos más, el tipo en CII y en EDIFACT.

Y antes de las combinaciones, **los códigos que van siempre juntos**: los que
salen exactamente en los mismos documentos, ni uno más ni uno menos, que casi
siempre son el mismo fallo visto por dos reglas. Las combinaciones lo dicen
también, pero en un lote desordenado no se ve. Medido el 19-10-2026 sobre las
146 muestras públicas de `muestras/`, de 11 formatos y con los esquemas (sin
ellos sale una combinación menos): 89 combinaciones, 70 de un solo documento y
diez con más de veinte códigos;
y 10 grupos de códigos juntos, el primero de 73 documentos (`BR-13` y `BR-14`,
los dos totales del documento) y el segundo de 31 (`BR-07` y `BR-10`, el
nombre y la dirección del comprador). Se agrupa por el conjunto de documentos y
no por la cuenta: dos códigos con 18 cada uno en facturas distintas no van
juntos, y la prueba lo provoca. Lo que sale en todos no se repite aquí.

**Y en la web, desde el mismo día.** Al pie de cada informe va el mismo
recuento, con un botón para copiarlo y una línea para escribir si hay dudas.
Iba cerrado en un desplegable hasta el 25-10-2026, y se titulaba por para quién
era y no por lo que era; ahora se ve entero. Lo escribe la misma
función de Python (`InformeLote.recuento`), y la página solo lo pinta, así que
no puede llevar algo que la consola no lleve; la prueba de los textos de las
facturas se repite con el Python de `glosa.js` tal cual corre allí. Si el
navegador no deja usar el portapapeles, el texto queda seleccionado y se dice
que se copie con Ctrl+C: medido el 19-10-2026 en el navegador de Claude, que
no lo deja ni con un clic de verdad. Para un fabricante pequeño, que antes
tenía que instalar Python y el programa para sacarlo, es la diferencia entre
probarlo y no probarlo.

**Cada fichero cae en uno de tres estados, no de dos:** correcto, con errores,
o **sin comprobar**. Lo tercero es el fichero que no existe, no se puede leer o
cuyo formato no se reconoce, y la respuesta de UBL a la que no se le ha podido
pasar su esquema (ver «Las respuestas: `ApplicationResponse`»). No es correcto
ni incorrecto: es que no se ha mirado, y también devuelve 1.

```
1 fichero(s) · 0 correcto(s) · 0 con errores · 1 SIN COMPROBAR.
```

Parece un detalle y no lo es. Antes ese fichero se contaba entre los buenos y
el programa devolvía 0, así que **una letra de más en la ruta daba un lote
entero por bueno sin haber abierto nada.** Dar por válido lo que no se ha visto
es lo peor que puede hacer un validador; era el fallo más grave que ha tenido
este proyecto y no lo cazó ningún test: lo cazó un usuario escribiendo mal una
carpeta.

La carpeta `ejemplos/` incluye cuatro XML de la guía de la bitácora y dos
UBL de prueba para las fichas de IVA. En `caso-ubl-vatex-es.xml`, sustituir
`VATEX-ES-IVA20` por `VATEX-ES-20-1` permite reproducir BR-CL-22. En
`caso-ubl-prefijo-el.xml`, el identificador de IVA empieza por EL y el país
de la dirección es GR. Los identificadores son ficticios.

Los otros diez documentos son dos facturas
correctas, una repetida en otro fichero, otra cuyas líneas no cuadran con el
total, una en sintaxis CII con dos tipos de IVA en las líneas y uno solo en el
desglose, un abono correcto, un Facturae 3.2.2 firmado (`fe-0001.xml`) y tres
en EDIFACT: `edi-0001.edi`, correcta; `edi-0002-cortado.edi`, a la que le
faltan tres segmentos y lo único que la delata es que la cuenta del sobre no
sale; y `edi-0003-una-de-cinco.edi`, correcta salvo el UNA, que trae cinco
caracteres de los seis que manda ISO 9735 y se lee con una nota.

La firma de `fe-0001.xml` está hecha con la clave de juguete de
`tests/test_firma.py`, y el fichero lo dice en un comentario: sirve para
comprobar que el documento no se ha tocado, **no** acredita a nadie, porque no
la avala ninguna autoridad de certificación. Un test se encarga de que siga
verificando: quien lo edite para cambiar un importe y no lo vuelva a firmar se
entera al pasar la suite, no al enseñarlo.

Junto al código va **de qué reglamento sale la queja**, porque cambia lo que
hay que hacer con ella: lo que firma una norma te lo rechaza el receptor, lo
que firmamos nosotros es una opinión que puedes discutir. Sale esto:

```
ejemplos\cii-A-0001.xml
  CII vD16B (factura) · dice seguir EN 16931 — 2 error(es).

  [BR-S-08 · EN 16931] La base declarada para S (tipo general) al 21% no
  coincide con la suma de lo que va a ese tipo.
    Campo: Base imponible de S (tipo general) al 21%
    Debería ser: 100,00 (línea 1)
    Tiene: 150.00

  [IVA-TIPO-SIN-DESGLOSE · De la casa] Hay 50,00 a S (tipo general) al 10%,
  pero el desglose no trae ninguna entrada a ese tipo. El desglose va por
  categoría y tipo, no solo por categoría.
    Campo: Desglose de IVA
    Debería ser: una entrada al 10%
    Tiene: línea 2

ejemplos\f-0006.xml
  UBL v2.1 (factura) · dice seguir EN 16931 — 2 error(es).

  [BR-CO-10 · EN 16931] La suma de importes de línea que declara la factura
  no coincide con la suma real de sus líneas. Suele ser una línea añadida o
  modificada sin recalcular el total.
    Campo: Suma de importes de línea
    Debería ser: 90,00 (suma de la única línea)
    Tiene: 100.00

  [BR-S-08 · EN 16931] La base declarada para S (tipo general) al 21% no
  coincide con la suma de lo que va a ese tipo.
    Debería ser: 90,00 (línea 1)
    Tiene: 100.00

ejemplos\fe-0001.xml
  Facturae v3.2.2 (factura) · firmado — sin errores, 1 aviso(s).

  [FIRMA-DEBIL · Firma electrónica] La clave del certificado es de 512 bits.
  Para firma electrónica se piden 2048 como mínimo.
    Campo: Clave del certificado
    Debería ser: 2048 bits o más
    Tiene: 512 bits

ejemplos\r-0001.xml
  UBL v2.1 (abono) · dice seguir EN 16931 — sin errores.

Entre ficheros:

  [CU-10 · RD 238/2026] Esta factura ya estaba registrada: mismo emisor,
  mismo número y misma fecha. Es la misma factura dos veces, salvo que sean
  los duplicados de una operación con varios destinatarios (art. 14.2 del
  Reglamento de facturación), que repiten el número a propósito. La primera
  viene en f-0002-bis.xml y esta en f-0002.xml.
    Campo: Código único
    Tiene: B12345674|F-2026-0002|2026-03-05

  [CU-13 · RD 238/2026] La serie tiene huecos: falta(n) 3 número(s) entre el
  primero y el último. Si son facturas anuladas, no pasa nada; si no, la
  numeración no es correlativa.
    Campo: Serie F-2026-*
    Debería ser: del 0001 al 0006 sin saltos
    Tiene: falta(n) 0003 al 0005

7 fichero(s) · 3 correcto(s) · 4 con errores · 2 incidencia(s) entre ficheros.
```

También se puede usar como biblioteca:

```python
from validador import factura

informe = factura.validar_archivo("factura.xml")
print(informe.detalle())

lote = factura.validar_lote(["a.xml", "b.xml"])   # además los compara entre sí
```

## Ejemplo de salida

```
UBL v2.1 (factura) · dice seguir EN 16931 — 4 error(es).

[BR-CO-10] La suma de importes de línea que declara la factura no coincide
con la suma real de sus líneas. Suele ser una línea añadida o modificada sin
recalcular el total.
  Campo: Suma de importes de línea
  Debería ser: 90,00 (suma de las 2 líneas)
  Tiene: 100.00
```

[Volver al índice técnico](../REFERENCIA.md)
