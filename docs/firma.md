# Firma electrónica y sellos de tiempo

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [La firma XAdES](#la-firma-xades)
- [El sello de tiempo: quién pone la fecha](#el-sello-de-tiempo-quién-pone-la-fecha)

## La firma XAdES

En Facturae la firma no es un adorno. Lo dice el propio esquema, en la
anotación de su bloque `Signature`:

> «Se define como opcional para facilitar la verificación y el tránsito del
> fichero. No obstante, debe cumplimentarse este bloque de firma electrónica
> para que se considere una factura electrónica válida legalmente frente a
> terceros.»

### Y en UBL, CII y EDIFACT, la nota del art. 7.3

En esas tres sintaxis la firma no es parte del formato: se pone por fuera, en
el sobre del envío, y en EDIFACT no hay manera de llevarla dentro. Por eso a un
UBL sin firma no se le da `FIRMA-FALTA`, que sería inventarse un requisito que
la sintaxis no tiene. Pero el requisito existe, y lo pone el real decreto:

> "Todas las facturas electrónicas emitidas por medio de plataformas privadas
> de intercambio de facturas electrónicas deberán estar firmadas con firma
> electrónica avanzada, ya sea directamente por el emisor o mediante firma
> delegada autorizada [...]" (RD 238/2026, art. 7.3)

Desde el 21-10-2026, una factura española en UBL, CII o EDIFACT que no trae la
firma dentro lleva la **NOTA `FIRMA-POR-FUERA`**, con esa base. Es nota y no
aviso porque el fichero no dice las dos cosas que decidirían si falta: si pasó
por una plataforma privada (la solución pública y el envío directo entre dos
empresas no están en el artículo) y si la firma viaja aparte. Si la factura sí
trae la firma, la nota no sale y la firma se comprueba como se cuenta abajo. A
una factura extranjera no se le pone, porque el artículo es del real decreto,
ni a una respuesta (`ApplicationResponse`), porque no es una factura.

`firma.reglas` exige que quien la llama diga si el documento es español, sin
valor por defecto: callar por defecto dejaría sin la nota a todas las facturas
el día que alguien la llame sin pasarlo, y hablar por defecto se la pondría a
las extranjeras.

Lo que falta es el segundo paso: aceptar la firma en un fichero aparte, junto
a la factura, y comprobarla con lo que ya existe. Espera a que la Sede diga
cómo viaja; la orden solo dice que las facturas interconectadas "podrán
remitirse junto con la firma electrónica" (art. 3.6).

### Qué se comprueba

Todo esto sin salir a la red:

1. **Que nadie haya tocado el documento desde que se firmó.** Cada `Reference`
   de la firma lleva el resumen de un trozo del documento. Se canonicaliza ese
   trozo, se le rehace el resumen y se compara. Es solo *hash*: no hace falta
   ninguna clave, y es lo que caza el fallo más común de todos —alguien edita
   el XML después de firmarlo, o una herramienta lo vuelve a guardar y lo
   rompe—. Basta un espacio de más.
2. **Que la firma la hiciera la clave privada del certificado que se enseña.**
3. **Que lo que la firma cubre sea esta factura**, y no otra cosa.
4. **Que el certificado estuviera vigente** el día que la firma declara —fecha
   que se lee de lo firmado, no de cualquier parte del documento—.
5. **Que el certificado presentado sea el que XAdES dice haber usado.**
6. **Que los algoritmos no estén retirados.**
7. **Que el certificado sirva para firmar**, según lo que él mismo declara en
   su `keyUsage`. Uno de cifrado o de autenticación en web puede firmar un XML
   perfectamente; lo que dice esta comprobación es que quien lo emitió no lo
   emitió para eso (`FIRMA-USO-NO-PERMITIDO`, aviso).

La tercera y el inciso de la cuarta son del 15-09-2026 y salen de una
auditoría; el porqué está más abajo, en «Una firma auténtica sobre otra cosa».
La séptima es del 20-09-2026 y sale de la misma auditoría.

### Qué no, y por qué se dice

- **De quién es el certificado.** Exige la lista de confianza europea (TSL),
  que cambia y hay que descargar.
- **Si está revocado.** Exige OCSP o CRL, o sea red.
- **Los sellos de tiempo.** Sin ellos la fecha de firma la escribe quien firma;
  sirve para contrastarla con la vigencia del certificado, no para demostrar
  cuándo se firmó.

Traducido: responde **«¿ha cambiado alguien este documento después de
firmarlo?»** y **«¿es esta factura lo que se firmó?»**. No responde «¿de quién
es este certificado?». Un documento firmado con un certificado que el remitente
se ha inventado pasa las seis comprobaciones —de hecho es justo lo que hacen los
tests—, y por eso el informe dice lo que no mira:

```
No se comprueba de quién es el certificado ni si está anulado (sin
anclas de confianza no se sabe a qué autoridad llega, y sin eso no se
puede creer ninguna prueba de revocación), ni si lo que dice la
factura es cierto.
```

Hasta el 05-10-2026 decía que lo segundo necesitaba «salir a la red».
No: la prueba puede venir dentro del documento, y lo que falta sin
anclas es saber a quién creérsela.

Ese párrafo cambia solo cuando el lote trae firmas. Sobre uno sin firmar sería
explicar qué mitad de algo que no hay se comprueba.

Y cambia también **cuando alguna firma no se ha sabido comprobar**. La frase
decía «se ha comprobado que las firmas no estén rotas» aunque la única firma
del lote fuera una que nadie ha podido mirar: el documento lo decía en su línea
de estado y en su aviso, y la frase que resume el informe entero se lo callaba.
Ahora la promesa cuelga de haber comprobado alguna, y las que no se han sabido
mirar se cuentan al otro lado:

```
No se comprueba la firma de este documento —su aviso dice por qué—,
ni si lo que dice la factura es cierto.
```

El porqué no se repite ahí: son cuatro motivos distintos —un algoritmo que no
se conoce, una canonicalización que no se sabe reproducir, un `SignedInfo` que
no está en su sitio, un certificado ilegible— y cada documento lleva el suyo
escrito. Una firma que se ha mirado y está rota **sí** cuenta como comprobada:
ahí la promesa se cumple, y de que esté rota se queja el error.

Lo mismo con la cadena, desde el 16-09-2026. «Se ha comprobado que ese
certificado lleve a una autoridad de confianza» salía en cuanto había
anclas puestas, también con `CADENA-DESCONOCIDA` en el informe: un aviso, así
que el veredicto seguía siendo «sin errores» debajo de una frase que prometía
lo que el aviso negaba. Ahora se promete si **todas** las firmas que se
sostienen llegan a un ancla —se cuenta una nota de confianza por firma—, y los
documentos que no llegan van al otro lado: «no se comprueba de quién es el
certificado de este documento —su aviso dice por qué—».

Y con la revocación, desde el 05-10-2026. La promesa colgaba de un solo
interruptor, «¿hay alguna lista en la carpeta?», que no miraba lo que pasó
con cada documento. En la página, donde no hay carpeta, salía «No se
comprueba si el certificado está anulado (hace falta la lista de revocación
de su autoridad)» al lado de un `REVOCADO` sacado de la lista que traía la
propia factura; en consola, una lista de otra autoridad bastaba para
prometer la revocación de todo el lote. Ahora se cuenta por documento: se
promete cuando la cadena llega y ninguna firma lleva uno de los avisos de
`revocacion.SIN_CONTESTAR` (no se sabe del que firma, o solo con una lista
vencida), y los demás van al otro lado: «no se comprueba si está anulado el
certificado de este documento (su aviso dice por qué)».

Y el código único se promete solo donde se mira: en UBL, CII y Facturae. De un
EDIFACT no se saca, y la frase decía haberlo comprobado sobre dos copias
idénticas que salían «2 correctos». Con EDIFACT en el lote, ahora dice que el
suyo no se comprueba; y un lote en el que no se ha podido leer nada dice «no se
ha comprobado nada», que antes salía como «se ha comprobado el código único».

### Una firma auténtica sobre otra cosa

Las dos primeras comprobaciones —los resúmenes cuadran, el valor de la firma
cuadra— se pueden cumplir enteras **sobre otro documento**. Una firma XAdES
cualquiera, hecha por quien sea sobre lo que sea, se despega de su documento y
se cuelga de una factura inventada: si la referencia va por identificador y la
canonicalización es exclusiva —que es lo corriente—, lo que cubre viaja con
ella y sigue verificando. No hace falta ninguna clave privada: basta una firma
suya sobre cualquier cosa, y un certificado suyo lo hay en cada factura que
manda.

Hasta el 15-09-2026 eso salía **sin un solo error**, y con la nota que nombra al
firmante y a la autoridad que lo avala. Ahora se exige que alguna referencia
comprobada cubra la factura que se está leyendo, y si ninguna lo hace sale
`FIRMA-NO-CUBRE` en error.

La misma maniobra dentro de un solo fichero es el señuelo. En una firma
envolvente —la factura va dentro de un `ds:Object` al que la firma apunta por
identificador, que es como referencian su contenido 9 de las 24 firmas del
corpus— basta meter un `Facturae` inventado **delante** del que está firmado:
`formato.detectar`, `facturae.py` y
`en16931.py` se quedan con el primero, y la firma sigue cubriendo el segundo.
Por eso «cubrir» no es «tener una referencia que verifique», sino cubrir el
elemento que las reglas leen como factura.

Tres cosas más salieron del mismo sitio, y son la misma idea con tres caras:

- **Las referencias son las del `SignedInfo`, y solo esas.** Estaban cogidas de
  cualquier parte de la firma. Un resumen lo rehace cualquiera sin ninguna
  clave, así que bastaba colgar de un `ds:Object` una referencia al documento
  con su resumen bien calculado. Con el `SignedInfo` fuera de su sitio, además,
  no quedaba valor de firma que comprobar y el informe salía sin una sola queja
  de firma.
- **La fecha y el certificado declarados se leen de las propiedades firmadas.**
  `SigningTime` y `SigningCertificate` se buscaban con `.//` y mandaba el
  primero en orden de documento. Un `ds:Object` sin firmar metido delante del
  de verdad no rompe ningún resumen y decidía la fecha con la que se miden la
  caducidad del certificado y su revocación: un tercero que ni firmó borraba un
  `FIRMA-CADUCADA` del informe.
- **Un identificador repetido no se resuelve a ciegas.** Quedarse con el primer
  elemento que lleve ese `Id` es la maniobra clásica contra los verificadores de
  XML firmado. Ahora, si aparece más de uno, se dice que no se sabe cuál es el
  firmado en vez de elegir.

Y la puerta que lo ata todo: **`cadena.py` no dice de quién es un certificado
cuya firma no se ha comprobado.** Era el agujero de fondo. `firma.py` decía
correctamente «no se ha podido comprobar la firma» —con un método de firma
inventado basta— y `cadena.py`, que miraba por su cuenta, escribía igual «La
firma de Fulano llega a tal autoridad». Esa nota es la única frase del informe
que nombra a alguien. Ahora las dos preguntan a la misma función, `examinar`, y
la nota sale solo si la firma se sostiene: el valor cuadra, ninguna referencia
está alterada y alguna cubre la factura.

Y la última pieza, del 15-09-2026: **la línea de estado dice en qué quedó la
firma, no que haya una.** Decía «· firmado» por el mero hecho de traer un
bloque `Signature`, así que una factura falsificada —certificado ajeno copiado,
resúmenes rehechos, algoritmo de firma inventado para que nadie llegue a
comprobar el valor— se leía así:

```
Facturae v3.2.2 (factura) · firmado — sin errores, 2 aviso(s).
```

Ya no se nombraba a nadie y un aviso decía que la firma no se había podido
comprobar, pero encima de «sin errores» la palabra que se lleva quien lee es
«firmado». Ahora hay cuatro etiquetas y la diferencia entre las dos malas
importa:

| Cuándo | Qué dice |
|---|---|
| todas las firmas se sostienen | `· firmado` |
| se ha mirado y no se sostiene: el valor no cuadra, alguien tocó un trozo firmado, o lo que firma no es esta factura | `· firma que no se sostiene` |
| no se ha sabido mirar —un algoritmo que aquí no se conoce— | `· firma sin comprobar` |
| nadie la ha mirado: una detección a secas, sin validar | `· con firma` |

«Sin comprobar» y «no se sostiene» van aparte a propósito: hay algoritmos
legítimos fuera de la tabla —RSA-PSS, sin ir más lejos— y acusar a una firma
correcta de estar rota es el error simétrico del que se acaba de cerrar. Con
varias firmas manda la peor: que una cuadre no arregla que otra no.

El estado sale de los **mismos** exámenes con los que se escriben las glosas de
la firma, hechos una sola vez y pasados a las dos partes. Que cada uno mirara
por su cuenta es exactamente lo que dejó a `cadena.py` nombrando al firmante de
una firma sin comprobar; repetirlo en la línea de estado habría costado otra
pasada entera y habría permitido que la línea dijera una cosa y las glosas
otra.

Lo que cuesta, medido: 0,9 ms de examen en una factura de 3 KB y 160 ms en una
de 1 MB con 4.000 líneas; se hace tres veces por firma —el informe, la cadena y
los sellos— y sale a un 4 % del tiempo de validar la grande. No se guarda en
caché a propósito: una caché que no sepa cuándo el documento dejó de ser el
mismo es el fallo que este repositorio ya ha tenido cuatro veces.

Las 19 facturas firmadas del corpus dan exactamente el mismo informe que antes
del arreglo, código por código y campo por campo.

### Sin dependencias nuevas

Verificar RSA es `pow(firma, e, n)`: aritmética de enteros, que Python hace
nativa y con precisión arbitraria. Leer la clave pública del certificado son
unas líneas de DER.

Traer `cryptography` habría costado una extensión compilada, y esto está
pensado para correr dentro del navegador con Pyodide: cada dependencia nativa
es otro *wheel* que buscar, otra versión que casar y varios megas de descarga.
`firma.py` **no añade ni un byte a la descarga**: son unos kilobytes dentro del
wheel de 97 KB que ya se bajaba. Medido después de añadirlo, el navegador
descomprime 14,71 MB, y todo eso es Pyodide y lxml. Cuesta 3-5 ms por factura
firmada.

Aquí no se firma nada: no hay ninguna clave privada de por medio y por tanto no
hay secreto que filtrar por tiempos de ejecución. El riesgo de una
implementación propia es el contrario —dar por buena una firma falsa—, y contra
eso está escrita.

### El detalle que no se deja al azar

`_verificar_rsa` reconstruye el bloque PKCS#1 entero y compara bytes. La forma
natural de escribirlo es la contraria —abrir el bloque descifrado, saltarse el
relleno y leer el resumen de dentro—, y así se escribió durante años en medio
mundo. Un lector permisivo acepta bloques con el relleno corto y basura detrás,
y con eso se fabrican firmas falsas sin tener la clave privada: es el fallo de
Bleichenbacher de 2006, que volvió en 2014 como «BERserk».

Que la diferencia es real está comprobado, no supuesto. Sobre el mismo bloque
forjado `00 01 FF 00 <DigestInfo> <basura>`, la versión ingenua da la firma por
buena y esta la rechaza.

Con precisión, porque conviene no exagerar: fabricar uno de esos bloques exige
que el exponente público sea pequeño —3 o 17—, y con 65537, que es lo normal,
no se puede. Pero certificados con exponente 3 los hay, escribirlo bien cuesta
cero, y la alternativa es un validador que da por buena una firma falsa.

### Cómo se prueba sin facturas firmadas

`MuestrasFE/` no se versiona, así que los tests **firman de verdad**: montan un
certificado X.509 a mano en DER y firman con una clave RSA de 512 bits cuyos
primos están escritos en el fichero de tests.

Tener la clave privada es lo que permite lo que ninguna factura real permite:
fabricar bloques PKCS#1 a medida —incluida la falsificación de arriba— y
comprobar que se rechazan uno por uno.

### El resultado sobre las muestras

Las cinco muestras firmadas del Gobierno verifican enteras, resúmenes y RSA.
Una de ellas, `sample-factura-firmada-31`, sale con el certificado **caducado**:
vencía el 31-01-2009 y la firma declara el 25-02-2009. Es la misma factura que
ya traía el descuadre de 22,08 € en la base imponible.

Las cinco usan RSA-SHA1 y cuatro tienen claves de 1024 bits, así que salen con
aviso y no con error: la firma puede ser auténtica, el algoritmo ya no da
garantías.

### La firma con curva elíptica

Este validador nació verificando solo RSA, y estaba dicho. Dejó de ser
aceptable con un dato concreto: **46 de las 129 autoridades cualificadas
concedidas de la lista española firman con curva elíptica**. Un tercio de las
autoridades de España se quedaba fuera del almacén, y sus facturas salían como
«no llega a ninguna autoridad conocida» sin que ese fuera el motivo real.

Ahora se verifican las tres curvas que aparecen de verdad en esa lista —P-256,
P-384 y P-521, sin ninguna brainpool— y el conjunto pasa de **87 a 133 anclas**.

Sigue sin haber dependencias nuevas. Una curva es aritmética de enteros módulo
un primo, igual que RSA; lo que cambia es que el grupo no son los números sino
los puntos de la curva, y hay que escribir la suma.

**Los parámetros van escritos a mano, y por eso se comprueban.** Una errata en
una de esas constantes no da un error: da «esta firma no verifica», que es
indistinguible de una firma falsificada. Se comprueba con la definición —que el
generador esté en la curva y que n·G sea el punto del infinito— y no es
ceremonia: al escribirlos se perdieron dos dígitos de la `n` de P-521 en un
corte de línea, y esa comprobación fue quien lo cazó, antes de escribir ni una
línea de ECDSA.

**Coordenadas jacobianas, y una prueba que las vigila.** En coordenadas
normales cada suma de puntos necesita un inverso modular, y una verificación
son cientos de sumas: P-521 tardaba 200 ms. En jacobianas —un solo inverso al
final— baja a 33, y con el truco de Shamir para hacer las dos multiplicaciones
a la vez. El precio es que las fórmulas no se leen solas; la defensa es que hay
una prueba que las contrasta contra la versión lenta y evidente, que sí se lee.

Medido dentro del navegador, que era la duda: **P-256 10 ms, P-384 16 ms,
P-521 29 ms**. Prácticamente lo mismo que fuera.

**Dos trampas que costaron su comprobación cada una:**

- **La firma viene en dos formatos distintos.** Dentro de un certificado o una
  CRL es DER —`SEQUENCE { r, s }`—; dentro de una firma XML son los dos números
  pegados y rellenos con ceros. Confundirlos no da un error de formato: daría
  una firma buena que no verifica, y hay una prueba que exige que cada
  codificación se rechace en el sitio de la otra.
- **El resumen hay que recortarlo.** Cuando el resumen es más largo que la
  curva —P-256 firmado con SHA-384, que existe— la norma manda quedarse con los
  bits de la izquierda. Quien no lo haga verifica mal exactamente esas. Hay un
  vector de `openssl` para ese caso concreto.

**Y la fuerza de la clave, que había que separar.** 256 bits de curva equivalen
a unos 3072 de RSA. Con un solo mínimo —los 2048 de RSA— toda clave de curva
saldría avisada por «corta», que es justo al revés de la realidad, y ahora que
son un tercio de las autoridades el informe se habría llenado de un aviso
falso.

**Cómo se prueba.** Con `openssl`, que es lo que saca esto del círculo: se le
pide una clave, un certificado autofirmado y una firma por cada curva, y se
verifican con la aritmética de aquí. Y una autoridad de curva entera —CA P-384
que emite una hoja P-256, la revoca y publica su CRL— para comprobar que
`cadena.py` encadena firmas ECDSA y que `revocacion.py` se cree una CRL firmada
con ECDSA, que son los dos sitios donde el despachador tenía que enterarse de
que la clave no es RSA.

## El sello de tiempo: quién pone la fecha

Hasta aquí la fecha de una firma salía de `SigningTime`, que **la escribe quien
firma**. No es un detalle de formato: es la bisagra de la que cuelgan las dos
comprobaciones más caras de todo el validador.

- La **vigencia** del certificado se mide contra esa fecha.
- La **revocación** también: «se anuló el 3 de marzo» solo dice algo si se sabe
  si la factura es de antes o de después.

Con la fecha en manos del firmante las dos se esquivan a la vez y con el mismo
gesto: fechar hacia atrás. Un certificado caducado o anulado ayer firma hoy una
factura que dice ser del año pasado, y las dos reglas la dan por buena.

Un sello de tiempo cierra eso. Una autoridad de sellado —una TSA— firma «he
visto estos bytes en este instante». Los bytes que ve son el `SignatureValue`,
que no se puede fabricar sin la clave privada; así que el sello demuestra que
**la firma ya existía** entonces. La fecha deja de ser una afirmación del
interesado y pasa a ser el testimonio de otro.

### Lo que se comprueba

Un sello es un `TimeStampToken` de RFC 3161: un CMS `SignedData` con un
`TSTInfo` dentro, metido en las propiedades XAdES que la firma **no** cubre
—que es lo que permite sellar después de firmar—.

1. Que lo que la autoridad firmó sea **este** sello y no otro. El atributo
   `messageDigest`, que va dentro de lo firmado, tiene que ser el resumen del
   `TSTInfo` que trae el documento.
2. Que la firma de la autoridad cuadre con su certificado.
3. Que el certificado del sello sea el que la autoridad dice haber usado
   (`signingCertificate`, lo mismo que XAdES hace por fuera).
4. Que ese certificado **esté autorizado a sellar el tiempo**.
5. Que el sello sea **de esta firma**: su resumen tiene que ser el del
   `ds:SignatureValue` canonicalizado.

Y con la fecha ya acreditada, dos cosas que antes no se podían ni mirar: que el
sello no sea anterior a la emisión del certificado —imposible— y que no sea
posterior a su caducidad —posible, pero entonces nada acredita que la firma se
hiciera mientras el certificado valía—.

### La comprobación que no es criptografía, y es la que más pesa

La cuarta. RFC 3161 lo pide con una rotundidad rara en una norma: la extensión
de uso extendido tiene que estar, tiene que llevar `id-kp-timeStamping` y **no
puede llevar nada más**. Sin eso, cualquiera con un certificado de firma
corriente se fabrica los sellos que quiera, y la fecha vuelve a ser suya.

Que la norma sea estricta no la hace realista, así que se contrastó contra la
lista española. De los **69 certificados de sellado concedidos**, 60 son
certificados de firma —los que de verdad sellan— y **los 60 llevan la
extensión, con ese uso y solo ese**. Los otros nueve son autoridades de
certificación, que no sellan nada: son los emisores, y ahí la regla no aplica
(seis la llevan igual y tres no).

Hay un vector de prueba dedicado a esto, y es el más importante de los dos: un
sello **perfectamente firmado**, cuya firma verifica y cuyo resumen cubre lo
que dice cubrir, emitido por un certificado que no está autorizado a sellar. Se
rechaza. Si un día alguien afloja esa comprobación, esa es la única prueba que
se pone roja —y la misma comprobación está marcada como crítica en el
navegador, porque es de sobre-confianza y esas no avisan solas—.

### Dos trampas que solo se ven probando

Las dos salieron de contrastar el código contra un sello hecho con `openssl`,
no de leer la norma:

- **La firma no va sobre los atributos tal y como vienen.** En el DER los
  atributos firmados llevan la etiqueta `[0]`; lo que se firma es esa misma
  secuencia **reetiquetada como `SET OF`**. Verificar sobre los bytes tal cual
  falla en todos los sellos del mundo, que es un fallo ruidoso y por tanto
  benigno; hay una prueba que exige que la forma ingenua **no** verifique.
- **El algoritmo de resumen no sale de donde parece.** El `signatureAlgorithm`
  del firmante suele ser `rsaEncryption` a secas, sin decir con qué resumen. El
  bueno es el `digestAlgorithm`, que va aparte.

Y una tercera que costó encontrar porque falla en silencio hacia el lado malo:
**el resumen por defecto del certificado no es el mismo en las dos versiones
del atributo**. En `SigningCertificate` es SHA-1 siempre; en
`SigningCertificateV2`, SHA-256. Escribir un único valor por defecto —lo
natural— hace que la comprobación del certificado no case en ningún sello
moderno, que es exactamente donde hace falta.

Cuando cuadra, sale así:

```
[SELLO-TIEMPO · Firma electrónica] La firma lleva un sello de tiempo de «TSU de
prueba» del 27-08-2026 a las 22:32:13 UTC, con una precisión de ±1 s 500 ms
100 µs, y el sello cuadra: esa autoridad vio esta firma ese día, así que la
firma ya existía entonces. Esa es la fecha que se usa para la vigencia y la
revocación, en vez de la que declara quien firma. Lo que todavía no se
comprueba es quién es esa autoridad: que el sello sea coherente no dice que
esté en la lista de confianza del Estado.
```

### La fecha acreditada gana, y se nota en el veredicto

Leer el sello no arregla nada por sí solo. Lo que arregla el agujero es que la
fecha del sello **sustituya** a la declarada en todo lo que cuelga de ella, y
eso cambia resultados:

```
[REVOCACION-POSTERIOR · Firma electrónica] El certificado que firma se anuló el
02-03-2026, después del 01-01-2026 en que el sello de tiempo de «TSU de prueba»
acredita que esta firma ya existía. La factura se firmó cuando el certificado
aún valía, y eso no depende de lo que declare quien firma.
```

Ese mismo caso, sin sello, es un **aviso** que acaba diciendo «esa fecha la
escribe quien firma: sin un sello de tiempo de un tercero no hay forma de
comprobarla». Con sello es una **nota**: ya no hay nada de que avisar, solo que
declarar en qué se ha confiado. El hecho es el mismo; lo que cambia es quién
responde por la fecha.

Al revés también: una anulación anterior al sello sigue siendo un error, y
ahora lo dice sin rodeos —«estaba ya anulado cuando el sello acredita que ya
existía esta firma»—, que es una acusación que antes no se podía sostener.

### Cuando no hay sello, se dice

```
[SELLO-FALTA · Firma electrónica] La firma no lleva sello de tiempo de un
tercero. La fecha que se ha usado para comprobar la vigencia del certificado y
la revocación es la que declara quien firma, el 02-03-2026: quien firma puede
escribir la que quiera, y fechando hacia atrás se esquivan las dos
comprobaciones a la vez.
```

Ninguna de las muestras del Gobierno lleva sello de origen, así que esta nota
es lo que sale en la práctica con lo que se descarga de `facturae.gob.es`. Es la misma política que con las anclas: **una
decisión tomada por otro solo es aceptable si se declara**.

### De quién es la autoridad que sella

Que el sello cuadre no dice quién lo puso. Es la otra mitad, y el reparto es el
mismo que con la firma: `sellos.py` dice que el sello se sostiene, `cadena.py`
dice de quién es. Primero que cuadre, después de quién es.

La fuente es la misma lista del Estado, que publica **69 servicios de sellado
concedidos**. Se montan con la misma orden y en el mismo momento que las otras,
porque salen de la misma lista:

```
Montadas 133 anclas en anclas.
  de 243 servicios: 129 concedidos, 114 retirados (fuera), 0 sin certificado (fuera).

Montadas 69 anclas de sellado en anclas-sellos.
  de 120 servicios de sellado: 69 concedidos, 51 retirados (aparte).
  van en otra carpeta a propósito: una autoridad cualificada solo para sellar
  el tiempo no avala la firma de una factura.
```

Y cuando la autoridad se reconoce, se declara igual que con las anclas de
firma:

```
[SELLO-CONFIANZA · Firma electrónica] La fecha la acredita «TSU de prueba», que
está publicada como autoridad de sellado en la lista de confianza del Estado:
de la lista de confianza de ES, publicada por MINISTERIO DE ASUNTOS ECONOMICOS
Y TRANSFORMACION DIGITAL el 06-08-2026.
```

Cuando no:

```
[SELLO-TSA-DESCONOCIDA · Firma electrónica] El sello de tiempo de «TSU de
prueba» cuadra, pero esa autoridad no llega a ninguna de las de sellado que hay
instaladas: la cadena se queda en «AC de sellos de prueba», que no está entre
ellas. El sello es coherente; lo que no consta es que quien lo firmó sea una
autoridad de sellado cualificada.
```

Y cuando no hay ninguna instalada, se dice eso y no se calla, que es la misma
política que con las anclas de firma:

```
[SELLO-SIN-CONTRASTAR · Firma electrónica] El sello de tiempo de «TSU de
prueba» cuadra, pero no hay anclas de sellado instaladas, así que no se ha
comprobado que sea una autoridad cualificada. Un sello se puede fabricar
entero, autoridad incluida, y este pasaría igual: la fecha vale lo que valga
esa autoridad, y de eso aquí no consta nada.
```

### Dos carpetas, y por qué no una

`anclas/` y `anclas-sellos/`, hermanas y no una dentro de otra. Es la misma
lección de las retiradas —**ampliar el conjunto no debe ampliar la
confianza**— aplicada a otra cosa.

Los números lo dicen mejor que el argumento. De las 121 anclas de sellado que
salen de la lista española, **solo 2 están también entre las de firma**. Las
otras 119 son autoridades que el Estado tiene por cualificadas para sellar el
tiempo y **no** para avalar la firma de una factura, y **once de ellas son
autoridades de certificación**: juntando las carpetas, esas once pasarían a
poder emitir certificados que el validador aceptaría como firmantes de
facturas. Nadie lo habría decidido y nada lo diría.

Que sean hermanas y no una dentro de la otra tiene un motivo concreto: el
almacén recorre su carpeta entera con `rglob`, así que un subdirectorio se
leería como anclas de firma. Puestas al lado, el error posible es el contrario
—olvidarse de copiar la carpeta—, y entonces no se reconoce ninguna autoridad
de sellado y **se dice**. Ese es el lado por el que hay que fallar.

El almacén encuentra a su hermana solo, así que no hay que acordarse de nada:
`anclas/` busca `anclas-sellos/` al lado, o donde diga `FACTURAE_ANCLAS_SELLOS`.

### Pasado por sellos de verdad

Las pruebas de arriba las escribe el mismo que escribió el código. Lo que dice
si el módulo sirve es otra cosa: **tokens que no ha hecho este proyecto**.

**Facturae con sello no hay publicadas.** Una factura sellada lleva datos
reales de una empresa real, así que nadie las sube; en el índice de código de
GitHub no aparece ninguna. Así que se hicieron dos cosas.

**Una: sellos españoles de verdad, aunque no sean de facturas.** El repositorio
del cliente de firma oficial del Estado —`clienteafirma`— trae documentos
XAdES-XL y XAdES-A firmados de verdad, con sellos de «Sello de tiempo TS@ -
@firma», la autoridad de sellado del Estado, entre 2015 y 2019. Son **18
tokens**: los 18 se leen y los 18 verifican, con su cadena, sus OCSP y sus CRL
dentro.

**Dos: una factura española de verdad con un sello cualificado de verdad.** A
las facturas firmadas oficiales de `facturae.gob.es` se les pidió un sello a la
TSA pública de la **ACCV** —la Generalitat Valenciana, que está en la lista de
confianza del Estado—. El sello es real y cualificado, y la factura no sale del
ordenador: a una TSA se le mandan 59 bytes con el resumen del valor de la
firma, que es exactamente para lo que existe.

Y entonces el camino entero, sobre una factura del Gobierno de 2007:

```
[SELLO-TIEMPO · Firma electrónica] La firma lleva un sello de tiempo de «TSA1
ACCV 2016» del 27-08-2026 a las 23:53:44 UTC, con una precisión de ±0 s 500 ms
1 µs, y el sello cuadra: esa autoridad vio esta firma ese día, así que la firma
ya existía entonces. Esa es la fecha que se usa para la vigencia y la
revocación, en vez de la que declara quien firma.

[SELLO-CONFIANZA · Firma electrónica] La fecha la acredita «TSA1 ACCV 2016»,
que está publicada como autoridad de sellado en la lista de confianza del
Estado: de la lista de confianza de ES, publicada por MINISTERIO DE ASUNTOS
ECONOMICOS Y TRANSFORMACION DIGITAL el 06-08-2026.

[SELLO-DESPUES-DE-CADUCAR · Firma electrónica] El certificado (Usuario ejemplo
FacturaE) caducó el 10-12-2008, y lo único que hay acreditado de esta firma es
que ya existía el 27-08-2026, después. …
```

La última es correcta y conviene entenderla: son facturas de 2007-2009 selladas
hoy, así que lo único acreditado de esas firmas es posterior a la caducidad de
sus certificados. El aviso dice justo eso.

### Dos defectos que solo enseñó el fichero real

Los dos de la clase que no avisa sola.

**Un sello que no sabemos leer se daba por un sello que no está.** XAdES admite
el token de dos formas: en base64 —`EncapsulatedTimeStamp`, la que se usa— y el
mismo sello escrito como XML. Solo se lee la primera, que está bien; lo que no
estaba bien es que la segunda se ignorara **en silencio**. Sobre
`XAdES-XL_con_sello_xml.xml`, un documento con tres sellos del Estado dentro,
el informe decía «La firma no lleva sello de tiempo de un tercero».

**Y de ahí colgaba uno peor.** La misma frase salía con *cualquier* sello
inservible: roto, ilegible o copiado de otro documento. Las dos situaciones
acaban en la misma fecha —la que declara quien firma— pero no son la misma
noticia: a un documento sin sello hay que ponerle uno; a uno que ya lo lleva,
decirle que no lo lleva manda a poner dos veces lo mismo. Ahora son
`SELLO-FALTA` y `SELLO-SIN-USAR`, y hay una prueba de cada una que exige que la
otra no salga.

### Y una confirmación que vale más que el argumento

El sello de @firma lo firma un certificado que emite «DEFENSA-EC-WPG2016». Esa
autoridad **sí está entre las anclas de firma y no entre las de sellado**: el
Estado la publica para emitir certificados, no para sellar el tiempo.

Con las carpetas separadas, el validador dice la verdad —no consta que sea una
autoridad de sellado cualificada—. Juntándolas, encadena, y afirmaría que lo
es. No es un caso de laboratorio: pasa con un fichero del cliente de firma
oficial del Estado. Es la razón de que `anclas/` y `anclas-sellos/` sean
carpetas distintas, vista en un documento real, y hay una prueba que la fija en
las dos direcciones.

### Cómo se prueba sin ningún sello real

Ninguna muestra trae uno, así que el círculo se rompe igual que con las curvas:
**el sello no lo fabrica este código**. Los vectores los hizo `openssl`, y el
bueno está sellado sobre el `SignatureValue` exacto del documento de pruebas
—determinista— canonicalizado por lxml. Los bytes que la autoridad selló no los
eligió este módulo: los eligió la norma, los serializó lxml y los resumió
`openssl`.

Van escritos en el fichero de pruebas para que corran sin `openssl` instalado y
dentro del navegador. Las que necesitan sellar bytes a medida —las que cruzan
la fecha del sello con otra cosa— montan una autoridad entera con `openssl` y
se saltan solas cuando no está.

[Volver al índice técnico](../REFERENCIA.md)
