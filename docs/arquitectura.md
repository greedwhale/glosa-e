# Arquitectura y decisiones de diseño

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [El orquestador](#el-orquestador)
- [Decisiones de diseño](#decisiones-de-diseño)
- [Estado de los módulos en la primera etapa](#estado-de-los-módulos-en-la-primera-etapa)
- [Lo que falta para estar operativo del todo](#lo-que-falta-para-estar-operativo-del-todo)

## El orquestador

`en16931` mira lo que exige la norma europea y `codigo_unico` lo que exige el
RD 238/2026. Quien recibe una factura necesita las dos cosas a la vez y no le
importa de qué reglamento sale cada queja. `factura.py` las junta, y hace tres
cosas que no salen gratis de concatenar las dos listas.

**Un solo árbol.** El documento se parsea una vez y se les pasa ya parseado a
los dos conjuntos de reglas. Por eso `en16931.reglas()` y `codigo_unico.reglas()`
existen aparte de sus respectivos `validar()`: reciben el árbol, no los bytes.

**No decir dos veces lo mismo.** BR-02 («falta el número de factura») y CU-00
(«no se puede componer el código único») son la misma queja escrita por dos
reglamentos distintos. Si ya lo ha dicho la norma europea, la española se
calla. La tabla de qué tapa a qué está en `_SOBRA_SI` y es explícita a
propósito: es una decisión editorial, no una deducción.

**Mirar el lote entero.** Un duplicado entre dos ficheros no lo puede detectar
ninguno de los dos por separado; es una propiedad del conjunto. `validar_lote`
valida fichero a fichero y después pasa una segunda vez sobre todas las
facturas juntas, y lo que sale de ahí va en `InformeLote.cruzadas`.

**Tres reglamentos sobre el mismo documento.** A un UBL o un CII se le miden
las reglas europeas; a un Facturae, la aritmética de su propio esquema; a los
tres, la forma contra el XSD y el código único del RD 238/2026. Ninguno sabe de
los otros, y quien recibe la factura no tiene por qué saber de qué reglamento
sale cada queja.

**Y decir de dónde sale cada queja.** Junto al código va la norma que la firma:

```
[BR-S-08 · EN 16931]              te lo rechaza el receptor
[CU-10 · RD 238/2026]            te lo rechaza Hacienda
[XSD-ORDEN · Esquema XSD]        no pasa ni de la puerta
[IVA-TIPO-SIN-DESGLOSE · De la casa]   opinamos nosotros
```

No es adorno: cambia lo que hay que hacer con la queja. Lo que firma una norma
hay que arreglarlo; lo que firmamos nosotros se puede discutir, y quien lo lea
tiene derecho a saber cuál es cuál sin ir a buscar la tabla de la [primera etapa](#estado-de-los-módulos-en-la-primera-etapa).

Esto ya estaba escrito —`origen()` existía desde el primer día— pero **no
llegaba al informe** y solo lo ejercitaban los tests. De paso tenía un fallo:
las comprobaciones propias de IVA, que empiezan por `IVA-`, caían en el cajón
de «Formato», que es el de «no reconozco este fichero». Un aviso sobre el
desglose de IVA no es un problema de formato.

### Un detalle que costó un fallo

Las incidencias del lote y las del fichero **no se pueden comparar por su
texto**. El mensaje del lote añade de qué fichero venía la factura anterior y
el del fichero no, así que dos quejas idénticas nunca coincidían y un duplicado
dentro de un mismo fichero salía dos veces en el informe. Se comparan por
`(código, campo, esperado, encontrado)`, que es lo que identifica la queja sin
depender de cómo esté redactada.

## Decisiones de diseño

**Los festivos son un dato, no una constante.** El calendario laboral que
publica el BOE cada año puede trasladar festivos que caen en domingo, y las
comunidades autónomas añaden los suyos. Por eso `Calendario` acepta
`festivos_extra` y no hay una lista enterrada en el código.

**Los mensajes de error van en castellano llano.** La validación EN 16931 son
955 reglas con códigos tipo `BR-CO-10`, y ese es exactamente el motivo por el
que la gente paga a alguien que se lo traduzca. Cada `Resultado` lleva un campo
`motivo` que explica qué falla y qué debería poner en su lugar.

**El día de partida no cuenta en los plazos.** Si recibes una factura el lunes
y el plazo es de cuatro días hábiles, vence el viernes.

**La versión no se deduce solo del namespace.** Facturae cambió de convención
de namespace entre versiones, y hay documentación que se contradice sobre la
3.2.1: unas fuentes dan `facturae.es/Facturae/2014/v3.2.1/Facturae` y otras
`facturae.gob.es/formato/Versiones/Facturaev3_2_1.xml`. Se aceptan las dos, se
usa el namespace solo para identificar la familia, y la versión se toma del
campo `SchemaVersion` del propio documento. Si el namespace es desconocido pero
la raíz se llama `Facturae`, se reconoce igual y se avisa.

**El parser está endurecido.** El servicio va a recibir XML de terceros, así
que se parsea con `resolve_entities=False` y `no_network=True`. Sin eso, un XML
con una entidad externa podría leer ficheros del servidor. Hay dos tests que lo
comprueban, y el de XXE verifica primero que el documento **sí** se parsea, para
que la comprobación de fuga no pueda pasar en vacío.

**Las reglas van en Python, no en Schematron.** Los artefactos oficiales de
CEN/TC 434 son Schematron, que compila a XSLT 2.0. lxml solo habla XSLT 1.0, y
`saxonche` —la vía habitual para XSLT 2.0 en Python— todavía no publica ruedas
para Python 3.14. Comprobado, no supuesto.

Lejos de ser un problema, resulta ser lo correcto: el valor del producto está
en el mensaje, no en la regla. Las reglas son públicas y las tiene cualquiera;
lo que nadie da es una frase que explique qué hay que corregir. Escribirlas en
Python permite controlar cada mensaje y calcular el importe que *debería*
figurar, no solo señalar que está mal.

**El dinero se maneja con `Decimal`, nunca con `float`.** Con float,
`0.1 + 0.2 != 0.3`, y una factura correcta se rechazaría por un céntimo
fantasma. Hay un test que lo deja por escrito.

**Nada de caracteres exóticos en los mensajes.** El signo menos tipográfico
(U+2212) reventaba al imprimir en una consola Windows con cp1252. Los mensajes
se quedan en caracteres que sobreviven a una terminal española.

## Estado de los módulos en la primera etapa

| Módulo | Qué hace | Estado |
|---|---|---|
| `validador/nif.py` | Valida NIF, NIE y CIF con sus dígitos de control | Terminado |
| `validador/calendario.py` | Días hábiles españoles y plazo de 4 días de los estados | Terminado |
| `validador/formato.py` | Detección de formato y versión (Facturae, UBL, CII, EDIFACT, las respuestas `ApplicationResponse` de UBL y los acuses `DocumentStatus` de la solución pública) | Terminado |
| `validador/acuses.py` | Los acuses de la solución pública: la cabecera, el estado de cada factura y su localizador | Terminado |
| `validador/sintaxis.py` | El mapa: dónde vive cada campo de EN 16931 en UBL, CII y EDIFACT | Terminado |
| `validador/en16931.py` | Campos obligatorios y cuadre aritmético, sobre UBL, CII y EDIFACT | Terminado |
| `validador/iva.py` | El desglose de IVA: bases, cuotas, categorías y exenciones | Terminado |
| `validador/codigo_unico.py` | Código único de factura: duplicados, numeración y fechas | Terminado |
| `validador/cuentas_de_cobro.py` | Las cuentas en que cada emisor pide el pago, comparadas entre sus facturas | Terminado |
| `validador/comprobar_copia.py` | Un Facturae y su copia fiel en UBL, comparados cuando vienen en el mismo lote | Terminado |
| `validador/solucion_publica.py` | Facturas UBL que declaran el CIUS de la solución pública | Anexo I de la orden y controles seleccionados de SPFE 0.2 |
| `validador/qr_fiscal.py` | La dirección del QR de VERI*FACTU o de TicketBAI, comparada con la factura que la lleva | Terminado |
| `validador/incidencias.py` | Tipos comunes (`Incidencia`, `Informe`) que comparten los módulos de reglas | Terminado |
| `validador/cifras.py` | Cómo se escriben cifras y fechas en lo que lee una persona: coma decimal, miles, «Tiene» tal cual y dd-mm-aaaa | Terminado |
| `validador/esquema.py` | Validación de forma contra los XSD oficiales, con los errores traducidos | Terminado |
| `validador/facturae.py` | La aritmética del formato nacional: totales, líneas, impuestos y lote, y los tres órganos de FACe | Terminado |
| `validador/firma.py` | La firma XAdES: integridad del documento y verificación RSA y ECDSA, sin salir a la red | Terminado |
| `validador/cadena.py` | De quién es el certificado: la cadena hasta un ancla de confianza instalada | Terminado |
| `validador/revocacion.py` | Si anularon el certificado: listas de revocación (CRL), sin salir a la red | Terminado |
| `validador/ocsp.py` | Las respuestas OCSP que el documento trae dentro: leídas, verificadas y consultadas por el informe | Terminado |
| `validador/tsl.py` | De dónde salen las anclas: la lista de confianza (TSL) del Estado, verificada | Terminado |
| `validador/sellos.py` | El sello de tiempo (RFC 3161 dentro de XAdES): quién acredita la fecha de la firma | Terminado |
| `validador/edifact.py` | El cuarto formato: la tira de ISO 9735, sus grupos y sus cuentas | Terminado |
| `validador/factura.py` | El orquestador: forma y contenido sobre el mismo documento, y lotes | Terminado |
| `validador/bitacora.py` | La bitácora del sitio: índice y artículos, generados de una plantilla | Terminado |
| `validador/novedades.py` | Las novedades: cada regla nueva o retirada del validador, en una página y en un canal Atom | Terminado |
| `validador/atom.py` | Los dos canales Atom del sitio, el de las novedades y el de la bitácora, con el mismo molde | Terminado |
| `validador/indexnow.py` | El aviso a Bing, por IndexNow, de las páginas que cambiaron desde el último | Terminado |
| `validador/__main__.py` | La línea de órdenes | Terminado |

[Ejecución de la suite en GitHub Actions](https://github.com/greedwhale/glosa-e/actions/runs/49536132769/job/152512772658).

```bash
.venv/Scripts/python.exe -m pip install --no-deps -r requisitos-pruebas.txt
.venv/Scripts/python.exe -m pytest -q
```

Corren también en GitHub, en cada push y en cada pull request
(`.github/workflows/pruebas.yml`), sobre una copia recién sacada y con las
versiones de `requisitos-pruebas.txt`. Allí se saltan las que necesitan lo que
no se versiona —facturas de terceros, el anexo de Hacienda, los esquemas y las
anclas montados— y el registro dice cuáles.

En una primera etapa se publicaba un recuento de 985 pruebas que quedó
desactualizado. Ahora `tests/test_documentacion.py` exige en la portada
el enlace a una ejecución concreta. Consulta su registro para ver cuántas
pruebas se ejecutaron y cuáles se omitieron.

## Lo que falta para estar operativo del todo

Los tres tipos de rechazo que existen —el de forma, el de contenido y el de
firma— están cubiertos, y probados contra 82 facturas ajenas. La firma está
entera y sin red: integridad, RSA y ECDSA, cadena hasta una autoridad de la
lista de confianza del Estado, ventana de validez por ancla y revocación contra
listas locales.

Lo que queda, ordenado por lo que de verdad estorba.

### Cobertura de validación

| Hueco | Por qué importa | Tamaño |
|---|---|---|
| **El directorio de EDIFACT, por partes** | Se leen los segmentos que INVOIC usa de verdad, no el directorio entero. Un segmento que no esté escrito se guarda por posiciones y no lo mira ninguna regla | pequeño |
| **Los mensajes de estado del RD** | `calendario.py` calcula el plazo de cuatro días hábiles, pero no se valida un documento de estado en sí | medio |
| **El IVA por línea** | Que el tipo de cada línea case con lo que se vende no es EN 16931: es la Ley del IVA, y hace falta saber qué se vende | dudoso |

**EDIFACT ya está**, que era el más gordo por ser un cuarto del alcance legal
declarado. Se lee en sus dos formas, los nueve ejemplos de la Comisión pasan
limpios, y 64 ficheros ajenos con 265 mensajes dentro —siete versiones del
directorio, de 1993 a 2007— cuadran con las cuentas que traen dentro. Lo que queda de esa parte es de grado, no de fondo: dos campos sin
situar —el redondeo (BT-114) y el código del motivo de exención (BT-121)—, que
constan como hueco declarado en el mapa en vez de leerse de un sitio
equivocado, porque un importe sacado del cajón de al lado entra en las cuentas
y las descuadra sin avisar.

**El sellado ya está entero**: un sello se lee, se comprueba, se contrasta
contra las autoridades de sellado del Estado y su fecha manda sobre la que
declara quien firma. Lo que queda de esa parte no es código sino ficheros:
ninguna de las muestras que hay trae sello, así que todo lo que se sabe de cómo
se comportan los sellos españoles de verdad está por ver.

### Producto

- ~~La página de verdad.~~ **Hecha**: `web/index.html` es **Glosa-e**, la
  herramienta —se suelta una factura y sale su glosa, con las incidencias
  separadas por gravedad y el alcance debajo—, y el banco de pruebas se ha
  movido a `web/banco.html`, que sigue siendo la prueba de que todo esto corre
  en el navegador de quien la usa. Lo que queda no es interfaz: es qué se
  vende encima.
- ~~Alojar Pyodide aquí.~~ **Hecho**: `--traer-pyodide` lo baja y `--sitio` lo
  mete dentro, y se niega a montar si falta. Medido después: **cero** dominios
  de terceros.
- **Los 9,4 MB del primer arranque** (15 en disco, 9,4 por el cable). Hay compilaciones de Pyodide más
  ligeras. La primera visita no va a ser instantánea nunca, y la página tiene
  que decirlo en vez de parecer rota.
- ~~Repartir los esquemas y las anclas con la página.~~ **Hecho**:
  `--empaquetar` arma el zip, la página lo carga y enseña de qué lista salen
  las anclas, de cuándo son y cuándo toca renovarlas. Ver «Lo que la página se
  lleva puesto».
- **Facturas de un cliente de verdad.** Es lo único que va a decir si los
  mensajes están bien escritos, y suele mover la lista entera. Los sellos ya
  se han pasado por documentos reales del Estado y por una TSA cualificada
  —ver «Pasado por sellos de verdad»—, y de ahí salieron dos defectos.

### Deuda conocida

- **Numeración con barra** (`1/2026`): CU-13 y CU-14 no llegan a dispararse.
- **`Catalogo` no es seguro entre hilos.** Da igual en consola; no daría igual
  en un servidor.
- **Control de CIF tipo L y M** sin contrastar contra la AEAT.
- **Claves comprimidas, Ed25519 y RSA-PSS**: se dicen por su nombre y no se
  verifican. No corre prisa —no hay ninguna en la lista española— y el día que
  aparezca una, sale contada y con su motivo en vez de desaparecer.

### Por dónde empezaría

1. **Facturas reales de un cliente**, que ya no es programar sino
   conseguirlas. Es lo único que va a decir si los mensajes están bien
   escritos, y ahora hay cuatro formatos que enseñar en vez de tres.
2. **Las respuestas OCSP embebidas**, que completan la revocación sin red.
3. ~~La página de verdad.~~ **Hecha.** Lo que queda es lo de después:
   publicarla, y decidir qué servicio va encima de la herramienta gratis.

[Volver al índice técnico](../REFERENCIA.md)
