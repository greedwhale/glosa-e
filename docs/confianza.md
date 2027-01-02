# Anclas, revocación y listas de confianza

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [Las anclas de confianza](#las-anclas-de-confianza)
- [La revocación](#la-revocación)
- [La lista de confianza: de dónde salen las anclas](#la-lista-de-confianza-de-dónde-salen-las-anclas)

## Las anclas de confianza

`firma.py` responde «este documento no se ha tocado y la firma cuadra con el
certificado que trae dentro». Falta lo otro: **de quién es ese certificado**.
Sin eso, un documento firmado con un certificado que el propio remitente se ha
inventado pasa todas las comprobaciones.

`cadena.py` lo responde encadenando: el certificado de la factura lo emitió
otro, y ese otro lo emitió otro, hasta llegar a uno que ya conocemos. Los que
conocemos son las **anclas de confianza**.

### Esto no necesita red, y esa es la idea

Un ancla no se consulta: se conoce. El navegador no llama a nadie para saber
qué es una autoridad raíz; las lleva dentro. El sistema operativo, igual.

Así que las anclas se instalan en una carpeta —como los esquemas XSD— y a
partir de ahí encadenar es aritmética local: la misma verificación RSA que ya
estaba escrita, aplicada hacia arriba. **La promesa de que la factura no sale
del ordenador queda intacta.**

```bash
factura-e facturas/ --anclas anclas/
```

Por defecto busca en `./anclas` o en la variable `FACTURAE_ANCLAS`. Lee `.cer`,
`.crt`, `.der` y `.pem`, y un `.pem` con varios certificados dentro.

### Por qué no vienen en el repositorio

Porque meter un certificado raíz en el paquete es una decisión de seguridad, no
de comodidad: **quien controle ese fichero controla a quién cree el
validador.** Bajarlos «como sea» y hornearlos dentro sería crear justo el
problema que este módulo viene a resolver.

Se instalan a mano, y el validador enseña la huella de cada uno para poder
contrastarla con la que publica su autoridad:

```bash
factura-e --ver-anclas
```

```
Anclas de confianza en anclas:

  Talleres Ejemplo SL
    SHA-256  85:71:67:71:3B:24:89:78:09:D5:C5:4D:4C:49:64:1C:53:73:C6:15:A8:14:83:E6:A9:1F:F1:B1:CA:9C:3E:89

Contrasta cada huella con la que publica su autoridad antes de fiarte de ella.
```

Esa de ahí arriba es la del certificado de juguete de `ejemplos/fe-0001.xml`,
que es lo que hay a mano para enseñar el formato. **No se copian huellas de
aquí ni de ningún sitio que no sea la propia autoridad**: el sentido de la
huella es cortar la cadena de «me fío de quien me lo pasó», y una huella
copiada de un README la reanuda.

No hay que fiarse de por dónde llegó el fichero: se comprueba.

### Cómo se mantienen al día

No hay que suscribirse a nada, y no conviene. **Un almacén de confianza que se
actualiza solo por la red es un almacén con mando a distancia**: quien pueda
servirte ese fichero decide en quién crees. Los navegadores no lo hacen así
—las raíces les llegan dentro de una actualización firmada del sistema—, y aquí
tampoco.

Lo que sí hace falta es saber **cuándo hay que tocarlo**, y para eso hay tres
mecanismos, ninguno de ellos una descarga automática:

1. **La caducidad, que es lo único que se apaga solo.** Una raíz dura veinte o
   treinta años; una intermedia, cinco o diez. `--ver-anclas` dice cuándo
   caduca cada una y avisa de las que están a menos de 90 días o ya vencidas.

   ```
     Raiz de pruebas
       SHA-256  7B:52:69:B5:…  (aquí sale entera; se corta para no invitar a copiarla)
       caduca   2027-03-02  (quedan 46 días)

   Hay 1 ancla(s) caducada(s) o a punto: consigue la nueva en la web de su
   autoridad y comprueba su huella allí mismo.
   ```

2. **Lo que te falta te lo dicen tus propias facturas.** Cuando una cadena no
   llega, el informe nombra a la autoridad que falta: *«no tenemos el
   certificado de «AC DNIE 001»»*. Se instala lo que hace falta para lo que de
   verdad recibes, no un paquete entero de raíces del mundo por si acaso.
   Cuantas menos anclas, menos gente en la que estás confiando.

3. **La huella, para comprobar lo que instalas.** Cada vez que se añade o
   renueva un ancla, se contrasta su SHA-256 con la que publica su autoridad.
   Es lo que corta la cadena de «me fío de quien me lo pasó».

Para instalar muchas de golpe —recibir facturas de cualquiera, sin saber de
antemano de qué autoridad— el catálogo con autoridad para esto en la UE es la
**lista de confianza (TSL)** que publica cada Estado miembro, y ya se lee: ver
«La lista de confianza» más abajo. Sigue siendo un catálogo que se baja a mano
y se verifica, no un canal de actualización.

En la práctica: media hora dos veces al año, y cuando el validador te lo pida.

### El informe dice en qué ha confiado

Hasta aquí este validador solo sabía hablar de lo que está mal, y el silencio
hacía de aprobado. Con las anclas eso deja de valer: **que una firma llegue a
una autoridad no es la ausencia de un problema, es una decisión** —creerle a esa
autoridad— y quien la toma no es quien lee el informe.

Así que hay un tercer nivel además de error y aviso: la **nota**, que dice lo
que se ha dado por bueno y con qué.

```
[CONFIANZA-ANCLA · Firma electrónica] La firma de «Talleres Paco SL» llega a
«CA intermedia» en 2 eslabones. Esta validación se fía de esa autoridad porque
es un ancla instalada en anclas/intermedia.cer, con huella SHA-256
EE:CA:8D:AA:…

[CONFIANZA-REVOCACION · Firma electrónica] No consta anulado ningún
certificado de la cadena: se ha comprobado 1 certificado contra la lista de
«CA intermedia», publicada el 18-09-2026. Una lista solo responde por lo que
se sabía el día que se publicó.
```

La huella entera va a propósito, aunque ocupe: **es lo que hace la validación
reproducible.** Quien guarde ese informe puede demostrar años después contra
qué se contrastó, que es lo que pide una inspección y lo que ninguna captura de
un tic verde puede dar. Con `--solo-errores` desaparecen, como los avisos.

Y si las anclas no las instaló quien valida, la ruta de un fichero no le dice
nada. Quien distribuya un conjunto de anclas declara su procedencia y manda esa:

```python
Almacen(carpeta, procedencia="viene con esta página")
```

Es la condición que hace aceptable traer anclas puestas en una distribución:
**la decisión se toma por quien lee, así que hay que decírsela.** Traerlas y
callarlo sería fabricar confianza en silencio, que es justo lo que este
validador existe para no hacer.

### Los cinco fallos clásicos, y dónde se paran

1. **`basicConstraints`.** Un certificado que no es de autoridad no puede haber
   emitido a otro. Los validadores que no lo miraban —que fueron muchos y
   grandes— dejaban que cualquiera con un certificado normal emitiera
   certificados a nombre de quien quisiera. Es `ERROR`.

   Y **tampoco vale el que no dice nada**. La extensión es opcional: un
   certificado puede traerla diciendo «no soy autoridad» o no traerla en
   absoluto, y aquí solo se miraba el primer caso. Con eso, un certificado sin
   extensiones —o con un `keyUsage` puesto a mano— hacía de eslabón y la cadena
   subía por él hasta una raíz de verdad. Lo encontró la auditoría del
   15-09-2026; desde el 20-09-2026 un eslabón tiene que **declararse**
   autoridad.
2. **Encadenar solo por el nombre.** Que el emisor declarado coincida con el
   sujeto del siguiente no prueba nada: los nombres los escribe quien hace el
   certificado. Cada eslabón se **verifica criptográficamente**.
3. **Una raíz falsa con el nombre de una buena.** El almacén compara **byte a
   byte**, no por sujeto.
4. **Una extensión crítica que no se entiende.** En X.509, «crítica» quiere
   decir exactamente esto: quien no sepa aplicarla no puede dar el certificado
   por bueno. La que importa es `nameConstraints`, que limita a qué nombres
   puede emitir una autoridad —saltársela es aceptar certificados que esa
   autoridad no tenía derecho a emitir—. Aplicarla de verdad no está hecho, así
   que la cadena **no llega** y se dice por qué, en vez de afirmar que llega.
5. **Firmar con un certificado que no es para firmar.** El `keyUsage` del que
   firma el documento —no el del que emite certificados— tiene que traer
   `digitalSignature` o `contentCommitment`. Si declara otros usos y ninguno de
   esos dos, sale `FIRMA-USO-NO-PERMITIDO`, y es **aviso**: la firma puede
   cuadrar, lo que no cuadra es para qué se emitió ese certificado. Si no
   declara ninguno, no se dice nada: en X.509 eso significa «sin restricción».

Las tres primeras van sobre cualquier eslabón **menos el ancla**, y eso es
deliberado: un ancla no es un hallazgo, es la decisión de quien montó el
almacén, y X.509 tampoco procesa sus extensiones. Exigírselas dejaría fuera
raíces viejas sin extensiones y dos de las 268 anclas instaladas aquí, que
traen una crítica que este validador no lee. Lo que viaja **dentro del
documento** lo elige quien firma: ahí no se afloja nada.

Cada una de estas defensas tiene un test que se pone rojo al quitarla:
comprobado desactivándolas una por una.

### Lo que sale cuando no llega

```
[CADENA-DESCONOCIDA · Firma electrónica] El certificado que firma no lleva a
ninguna autoridad conocida: no tenemos el certificado de «AC DNIE 001». Puede
ser que falte un certificado en el almacén, o que no lo emitiera nadie de
fiar. No es lo mismo y desde aquí no se distingue.
```

Es **aviso, no error**, y la distinción importa: «no lo reconozco» no es «es
falso». Hacerlo error llenaría de acusaciones falsas a quien tenga el almacén
incompleto —que al principio es todo el mundo—. El mensaje nombra la autoridad
que falta, que es lo accionable.

Lo que sí es error es una cadena **mal formada**: una hoja emitiendo
certificados, o un eslabón cuya firma no verifica. Eso no es desconocimiento,
es que algo está mal.

### Un dato práctico

Ninguna de las nueve muestras del Gobierno trae sus certificados intermedios:
solo el de quien firma. Así que para encadenar de verdad hay que instalar la
raíz **y** los intermedios, no solo la raíz. Es el caso normal, no el raro.

### Quién avisa de que hay que renovarlas

De que las anclas vencen avisaban tres cosas, y ninguna avisaba a quien tiene
que arreglarlo:

| Quién | Cuándo | A quién |
|---|---|---|
| `--montar-anclas` y `--empaquetar` | 90 días antes, por pantalla | a quien los ejecute |
| `--empaquetar` | el día después: **se niega**, `SinRenovar` | a quien lo ejecute |
| El informe y la página | el día después, en cada visita | **a quien entra** |

El paquete está montado y versionado, así que no hay ningún motivo para volver
a ejecutar nada: el día que venzan, **el sitio se lo dice a quien lo visita
antes que a quien lo mantiene**, y la suite sigue verde, y el gancho de empujar
deja publicar tan tranquilo. El reparto de papeles al revés.

`tests/test_anclas_al_dia.py` lo pone del derecho. Mira lo único que de verdad
está publicado —`web/PAQUETE.json`, que se versiona a propósito— y compara su
`siguiente` con el día de hoy: **en rojo pasada la fecha**, y con aviso de
pytest desde los 90 días, el mismo margen que usan las dos órdenes. En rojo
significa que el gancho de `git push` no deja publicar, que es donde hacía
falta que apareciera.

Y no se pone en rojo antes de tiempo a propósito: una fecha que se acerca es un
recordatorio, y bloquear los empujes con un mes por delante sólo enseña a
saltarse el gancho.

Hay una segunda prueba, y es la que sostiene a la primera: si el manifiesto se
queda sin el campo `siguiente` —porque la lista del Estado deje de decirlo o
porque alguien lo quite al tocar el formato—, la de arriba se salta sola con un
`skip` **verde**. Provocado: quitando el campo, la primera dice «skipped» y la
segunda se pone en rojo.

Lo que esto **no** hace, también a propósito: no rompe el despliegue. Vercel
monta con `--sitio --exigir-paquete`, y negarse ahí dejaría en pie el despliegue
anterior —con el mismo paquete vencido— y de paso bloquearía cualquier arreglo
que no tenga que ver. La página ya dice la verdad sobre sus anclas cuando
vencen; lo que faltaba era que se enterara su autor.

## La revocación

Es la última pregunta de la firma y la única que un certificado no puede
contestar sobre sí mismo: **si lo anularon antes de usarlo**. Un certificado no
sabe que ha muerto. Lleva su fecha de caducidad dentro, pero no lleva —no puede
llevar— la noticia de que su titular perdió la clave el mes pasado.

```bash
factura-e facturas/ --anclas anclas/ --revocaciones revocaciones/
```

Por defecto busca en `./revocaciones` o en la variable
`FACTURAE_REVOCACIONES`. Lee `.crl`, `.der` y `.pem`.

### Este paquete no abre ni una conexión

Y se puede comprobar con un `grep`. Las pruebas de revocación salen de dos
sitios, los dos locales:

1. **De dentro del documento.** XAdES-XL guarda las listas del momento en que
   se firmó, que es lo que la norma inventó para poder comprobar una firma
   dentro de veinte años, cuando la autoridad que la emitió ya no exista. Se
   leen y se usan.
2. **De una carpeta**, como los esquemas y las anclas. Solo en consola.

Bajar una lista es un acto explícito de quien usa la herramienta. Lo que hace
el validador es decir **cuál le falta y dónde dice el propio certificado que
está**:

```
[REVOCACION-SIN-COMPROBAR · Firma electrónica] No se ha comprobado si el
certificado está anulado: no hay ninguna lista de esa autoridad. El propio
certificado dice que su lista está en http://…/crl.crl; bájala y ponla en la
carpeta de revocaciones.
```

### En la página, solo la prueba que trae la factura

En la página no hay carpeta ni forma de poner una lista, y hasta el
05-10-2026 el aviso de arriba salía igual: mandaba a hacer algo imposible, y
la portada prometía la revocación «si el documento trae la prueba o la tienes
instalada». Ahora la página arma su almacén de listas con
`AlmacenDeListas.sin_carpeta()`, y el aviso cuenta lo que pasó de verdad, sin
mandar a ninguna parte:

```
No se ha comprobado si el certificado está anulado: el documento no trae
dentro la lista de revocación de la autoridad que emitió el certificado, ni
una respuesta OCSP, y aquí no se sale a buscarlas.
```

Los otros dos casos ya llevaban su motivo: la lista que trae es anterior a la
firma («se publicó el …, 1 hora antes de la fecha de la firma, así que no pudo
enterarse de una anulación posterior»), o el respondedor OCSP contestó
«unknown». Se decidió así, la opción A del informe del 05-10-2026, porque es
lo mismo que se hizo con los esquemas: decir lo que trae la página y no lo que
podría traer. Dejar soltar un `.crl` junto a la factura (la B) queda para
cuando alguien lo pida; bajarla el navegador por su cuenta rompería «dominios
de terceros: 0», y repartir listas con la página sería un visto bueno sacado
de una foto vieja.

### Por qué CRL y no OCSP

Las dos contestan lo mismo y filtran cosas muy distintas.

Una **CRL** es la lista entera de anulados de una autoridad. Al bajarla no
dices qué certificado te interesa: los pides todos.

Una consulta **OCSP** lleva dentro el número de serie. Le dice a la autoridad
exactamente qué certificado estás mirando y a qué hora: o sea, de qué factura
se trata y cuándo te llegó. Para un validador cuya promesa es que la factura no
sale de tu ordenador, la diferencia no es un detalle.

Y no es teórico. De las cinco facturas firmadas de muestra, **cuatro apuntan a
una CRL y la firmada con DNIe no publica CRL ninguna**: solo OCSP. Con ese
certificado no hay forma de comprobar la revocación sin decirle al emisor qué
estás mirando. Se dice, y que elija quien valida:

```
[REVOCACION-SOLO-OCSP · Firma electrónica] No se ha comprobado si el
certificado está anulado: su autoridad no publica lista de revocación, solo un
servicio de consulta (http://ocsp.dnie.es). Preguntarle lleva dentro el número
de serie del certificado, o sea que le diría a la autoridad qué factura se está
mirando y cuándo. Esa consulta no se hace desde aquí.
```

### Y la respuesta OCSP que ya viene dentro, que sí se lee

Preguntar es una cosa. **Leer la respuesta que el documento ya trae** es la
contraria: no abre ninguna conexión, no le cuenta nada a nadie, y aprovecha
algo que el firmante metió ahí justamente para que se pudiera comprobar sin
red. Un XAdES-XL moderno guarda OCSP y muchas veces no guarda CRL, así que sin
esto la revocación de esos documentos no se comprobaba nunca.

Que la traiga quien firma no la hace de fiar, y ahí está el trabajo: la mete él,
así que sin verificarla cualquiera adjunta un «este certificado está
perfectamente» escrito por sí mismo. Se le exigen tres cosas —las mismas que a
una lista—: que el `CertID` cuadre con este certificado y su emisor, que la
firme la autoridad o un respondedor con `id-kp-OCSPSigning` **emitido por ella
de verdad**, y que la firma cuadre. Si falla una, la respuesta no se usa y se
dice cuál falló.

**Y el hueco de los 27 segundos.** Un XAdES-XL se construye preguntando el
estado, firmando y sellando, por ese orden: la respuesta es *anterior* a la
firma casi siempre. Medido sobre los seis documentos de muestra que traen OCSP,
el hueco va de 27 segundos a poco más de una hora. Tratarlo como «no se sabe»
levantaría el aviso en prácticamente toda factura archivada, y un aviso que
sale siempre deja de leerse.

Quien dice si la respuesta seguía valiendo en el momento de firmar no es este
validador: es el respondedor, con su `nextUpdate`. Si lo cubre, se acepta y la
nota dice el hueco y en qué se apoya. Si el respondedor no dijo hasta cuándo
valía —su manera de pedir que no se guarde— o dijo que ya no, se sigue sin
saber:

```
[CONFIANZA-REVOCACION · Firma electrónica] No consta anulado ningún certificado
de la cadena: se ha comprobado 1 certificado contra la respuesta OCSP de
«Servidor de OCSP - Fabrica Nacional de Moneda y Timbre Q2826004J» que trae el
propio documento, del 16-12-2015 a las 14:41:55 UTC (mirada 27 segundos antes
de la firma, y el propio respondedor la daba por vigente hasta el 16-12-2015 a
las 18:42:22 UTC). Una respuesta OCSP dice cómo estaba el certificado el día y la
hora en que se miró, no cómo está hoy.
```

Cuando la respuesta que trae el documento no sirve, se dice cuál era el
problema en vez de dejarlo en un «no se ha comprobado» genérico:

```
[REVOCACION-OCSP-NO-VALE · Firma electrónica] El documento trae dentro 4
respuestas OCSP, y con ellas no se ha podido comprobar si el certificado estaba
anulado: el respondedor contestó que no sabe nada de ese certificado
(«unknown»), que no es lo mismo que decir que está bien.
```

La lista (CRL) se queda más estricta a propósito: una publicada antes de la
firma no cuenta, aunque su plazo llegue. La ventana de una respuesta OCSP se
mide en horas y la de una lista en días o semanas, así que aplicar allí el
mismo argumento se tragaría un plazo mucho mayor. Queda dicho, que es distinto
de quedar escondido.

### El problema de las fechas, que casi nadie cuenta

Una revocación tiene fecha, y la firma también. Que un certificado esté anulado
**hoy** no invalida una factura firmada **hace dos años**: en su momento valía.
Rechazarla sería tirar una factura buena, que es el error caro de esta parte.

Salvo que lo anularan porque le robaron la clave, y entonces al revés: todo lo
que esa clave firmó pasa a ser sospechoso, **también lo anterior a la
denuncia**, porque quien la robó pudo firmar con fecha atrasada.

| Situación | Qué sale |
|---|---|
| Anulado antes de la fecha de firma | `REVOCADO`, error |
| Anulado por clave comprometida, sea cuando sea | `REVOCACION-COMPROMISO`, error |
| Anulado después de la fecha de firma, por otro motivo | `REVOCACION-POSTERIOR`, aviso |
| Suspendido (`certificateHold`) | `REVOCACION-SUSPENDIDO`, aviso |

Y hay una vuelta más, que también se dice: **la fecha de firma la escribe quien
firma**. Sin un sello de tiempo de un tercero —XAdES-T, que ninguna muestra
trae— comparar las dos fechas es fiarse de su palabra.

### La trampa de la respuesta negativa

«No está en la lista» solo significa «no está revocado» si la lista está
firmada por la autoridad que toca, es posterior al momento que se juzga y cubre
a ese certificado. Si falla cualquiera de las tres, la ausencia no prueba nada
—y es justo ahí donde un validador tiene la tentación de pintar el tic verde—.
Aquí no se pinta. Casos en que se dice «no se sabe» en vez de «vigente»:

- La lista **no la firmó** quien dice. Es el ataque con más sentido contra esta
  parte: una CRL vacía a nombre de la autoridad «demuestra» que un certificado
  revocado sigue vivo. Se verifica su firma con la clave del emisor.
- El emisor **no tenía permiso** para firmar listas (`cRLSign`).
- La lista es **incremental** (delta CRL). Es el fallo más traicionero, porque
  parece una lista normal: solo trae los cambios desde otra, así que quien la
  lea como completa dará por vigente a todo el que no aparezca. Sí puede
  acusar; lo que no puede es absolver.
- La lista está **acotada** a otra clase de certificados
  (`issuingDistributionPoint`).
- La lista trae una **extensión crítica** que no sabemos leer.
- La lista es **anterior** a la fecha de la firma: no pudo enterarse de una
  anulación posterior.
- La lista de la carpeta está **vencida**: `REVOCACION-LISTA-VIEJA`, porque
  no aparecer en una lista caducada no es lo mismo que estar vigente. Se mide
  con `--hoy` o, sin él, con la fecha de hoy: hasta el 05-10-2026 sin `--hoy`
  no se medía, y una lista vencida el 01-04-2026 daba «no consta anulado»
  medio año después. Una lista que trae el documento no avisa, igual que una
  respuesta OCSP: si ha servido para contestar es posterior a la firma, y lo
  que dice de aquel momento no caduca. Avisar ahí llenaría de ruido toda
  factura archivada.

Manda **la lista más nueva, y solo ella**. Recorrerlas todas buscando el número
de serie parece más prudente y es lo contrario: una suspensión que se levanta
desaparece de las listas siguientes, y una lista vieja resucitaría una
anulación que ya no existe.

Cada una de estas defensas tiene un test que se pone rojo al quitarla:
comprobado desactivándolas una por una, las nueve.

### Ver lo que hay instalado

```bash
factura-e --ver-revocaciones
```

```
Listas de revocación en revocaciones:

  CA intermedia
    anulados  1
    publicada 2026-09-18
    vale      hasta 2027-04-06
```

### Lo que sigue sin comprobarse

- **Las respuestas OCSP que vengan dentro del documento.** Se detectan y se
  dice que están, pero no se leen todavía.
- **Si anularon el certificado después de la última lista que tengas.** Eso no
  lo arregla ningún validador: ninguna lista sabe lo que pasó después de
  publicarse.

## La lista de confianza: de dónde salen las anclas

Encadenar hasta un ancla contesta «de quién es este certificado». Debajo hay
otra pregunta, y es la que decide si lo demás significa algo: **¿de dónde ha
salido esa ancla?** Es el único sitio de este validador donde equivocarse no
produce un error, produce un aprobado.

Recopilar raíces a mano no vale, y no por trabajo: **quien elige el montón
elige a quién cree el validador**. La respuesta correcta ya existe, es pública
y va firmada.

### La respuesta la da el artículo 22 de eIDAS

Cada Estado miembro está obligado a publicar, firmada y en formato procesable,
la lista de sus prestadores cualificados: quién es autoridad de certificación
cualificada, desde cuándo y con qué certificado. El formato es **ETSI TS 119
612** y se le llama TSL. La Comisión publica además la lista de esas listas
(LOTL).

O sea que «¿en quién hay que confiar?» tiene respuesta oficial, publicada,
firmada y con fecha. No hay que inventar el conjunto: hay que leerlo.

### La cadena de la cadena, y dónde acaba

Una lista bajada de una dirección no vale nada por sí sola: si no compruebas
quién la firmó, has aceptado la lista de en quién confiar de manos de quien
contestara al DNS. Así que hay que verificarla contra algo que ya sepas, y ese
algo es otra lista:

| # | Quién | Dice | Se comprueba contra |
|---|---|---|---|
| 1 | El **DOUE** | dónde está la LOTL y qué certificados la firman | nada: es el final, y está fuera de internet |
| 2 | La **LOTL** | dónde está la lista de cada país y quién la firma | la huella del DOUE |
| 3 | La **lista del país** | qué autoridades son cualificadas | los certificados que dice la LOTL |

Lo bonito del asunto es dónde termina: en un **documento del Diario Oficial**,
con número de expediente. La raíz de toda esta confianza no es un servidor, es
un boletín. Encaja exactamente con la idea de la que sale este proyecto: las
reglas son públicas.

### Las direcciones, verificadas y no escritas de memoria

Están en este apartado y **no en el código**, a propósito: una dirección metida
en el código parece un dato de confianza y no lo es.

- **Lista de listas (LOTL):** `https://ec.europa.eu/tools/lotl/eu-lotl.xml`,
  con los seis certificados que pueden firmarla y sus huellas SHA-256, en el
  anexo del **DOUE C/2026/1944, de 15 de abril de 2026**.
- **Lista de España:** `https://tsl.digital.gob.es/TSL.xml` (3,0 MB), que
  publica el Ministerio para la Transformación Digital y de la Función Pública.
  Al lado hay una versión legible (`TSL.pdf`), su resumen (`TSL.sha2`) y el
  registro de cambios (`cambiosTSL.pdf`).

Merece la pena contar por qué me molesté en comprobarlas. La dirección del
ministerio que yo tenía en la cabeza —`sede.serviciosmin.gob.es`— **ya no
existe**: responde con una redirección permanente a otro sitio. Es exactamente
el fallo que iba a cometer, y del que ya había una constancia en este mismo
fichero: una huella inventada de memoria. Por eso la lista de España no se
escribe en ningún sitio del programa: **la dice la LOTL**, que es quien tiene
autoridad para decirla, y `--ver-tsl` la enseña.

### Mirar una lista

```
python -m validador --ver-tsl TSL.xml
```

```
  territorio  ES
  operador    MINISTERIO DE ASUNTOS ECONOMICOS Y TRANSFORMACION DIGITAL
  secuencia   188
  publicada   2026-08-06
  siguiente   2027-02-02

Servicios que emiten certificados cualificados: 243
  concedidos       129
  retirados        114
  sin certificado  0
  no utilizables   0

  anclas que saldrían: 133

Retirados —no se instalan, y las facturas que firmaron antes de
retirarse eran buenas—:
  2016-06-30  withdrawn    Banco Santander, S.A.
  2016-06-30  withdrawn    Fábrica Nacional de Moneda y Timbre - Real Casa …
  2023-09-14  withdrawn    Dirección General de la Policía
  …

La firma de esta lista no se ha comprobado aquí: mirarla es una cosa y
creérsela es otra. Para lo segundo, --montar-anclas.
```

Eso es la lista española de verdad, la del 6 de agosto de 2026.

Sobre la lista de listas enseña la dirección de cada país y cuántos
certificados pueden firmarla. Eso es lo que evita escribir ninguna a mano.

### Montar el conjunto

```
python -m validador --montar-anclas TSL.xml --segun eu-lotl.xml \
                    --firmante <huella del DOUE> --en anclas/
```

Y lo que pasa si te saltas un paso:

```
$ python -m validador --montar-anclas TSL.xml --en anclas/
Falta decir quién tenía que firmar la lista, y sin eso no se monta nada:
verificarla contra el certificado que ella misma trae dentro no demuestra
nada, porque cualquiera firma su propia lista.
  --firmante HUELLA   la huella SHA-256 de quien la firma
  --segun LOTL        sacarla de la lista de listas europea
```

```
$ python -m validador --montar-anclas TSL.xml --segun eu-lotl.xml --en anclas/
Falta --firmante. La lista de listas también hay que comprobarla: si te la
crees porque sí, lo que has hecho es elegir en quién confiar a partir de un
fichero que no has verificado.
```

**Se niega, no avisa.** Un aviso deja la decisión en manos de quien tiene
prisa, y lo que sale de aquí es la raíz de confianza de todo lo demás.

### Cómo se renueva el conjunto

Tres cosas se quedan viejas aquí, y **cada una tiene su propio reloj**. Vale la
pena no mezclarlas, porque la respuesta a «¿cada cuánto hay que tocar esto?» es
distinta para cada una.

| Qué | Cada cuánto | Cómo te enteras |
|---|---|---|
| Las **listas** (`listas/`) | se republican varias veces al año | la lista dice hasta cuándo responde por sí misma |
| Las **anclas** (`anclas/`) | cuando cambia la lista | `--ver-anclas`, que avisa a 90 días de caducar |
| Las **retiradas** (`anclas/retiradas/`) | se acumulan, no caducan | no hay que vigilarlas: solo amparan lo de antes |
| Las de **sellado** (`anclas-sellos/`) | a la vez que las otras | salen de la misma orden y de la misma lista |
| Las **huellas del DOUE** | años | un anuncio nuevo en el Diario Oficial |

El mandato es siempre el mismo, y lo único que cambia entre una vez y la
siguiente son los dos ficheros de `listas/`:

```
python -m validador --montar-anclas listas/TSL.xml --segun listas/eu-lotl.xml \
                    --firmante <huella> [--firmante <otra>...]
```

Sin `--en`, escribe en `anclas/`, que es donde el validador las busca sola. La
carpeta se **rehace entera**, no se parchea: por eso el manifiesto dice «no se
edita a mano, se vuelve a montar».

**Qué mirar cuando ya está montado.** `--ver-anclas` lo dice todo de un vistazo:
de dónde salió el conjunto, qué hay dentro, con qué huella y qué se está
apagando. De las de agosto de 2026, dos caducan el 31 de diciembre; el resto aguanta
años, y hay tres que llegan a 2047.

**Cuándo hay que rehacerlo, en la práctica.** La lista española del 6 de agosto
de 2026 promete volver a publicarse antes del 2 de febrero de 2027, pero se
republica bastante más a menudo —iba por la secuencia 188—. Con revisarlo cada
tres meses sobra, y hay dos avisos que lo piden solos:

- `--ver-anclas` marca lo que caduca en menos de 90 días;
- una factura cuyo informe diga *«no tenemos el certificado de X»* con X en la
  lista, que significa que el conjunto se quedó atrás.

**Lo único que no se automatiza, y a propósito:** las huellas del Diario
Oficial. Ahí acaba la cadena, y si se cogen de un fichero del disco en vez de
del boletín, la cadena deja de acabar en ninguna parte. Se comprueban a mano,
las pocas veces que cambian.

### Una lista no es un montón de certificados

Es la trampa del formato, y es la misma forma que ya tenía la revocación: **un
servicio de la lista es un certificado con un estado y una fecha**. Quien se
quede solo con los certificados monta un conjunto que incluye a las autoridades
retiradas, que es justo lo contrario de lo que se pretendía.

Aquí se filtra por tipo (solo lo que emite certificados cualificados: ni sellos
de tiempo ni servicios de estado) y por estado (solo `granted`), se quitan los
repetidos —una autoridad que emite para firma y para sello aparece dos veces
con el mismo certificado— y se cuenta lo que se deja fuera, incluidos los
servicios que se identifican **sin** certificado, que son legales y no dan
ancla.

### Lo que no resuelve, dicho

Que una autoridad esté cualificada **hoy** no dice que lo estuviera cuando se
firmó la factura. Una autoridad retirada el año pasado firmó certificados
buenos hace dos, y con este conjunto sus facturas antiguas salen como «no llega
a ninguna autoridad conocida»: un aviso, no un error, y el mensaje ya dice que
eso no se distingue de que falte un certificado. La lista trae la fecha de cada
cambio de estado y aquí se lee, se cuenta y se anota en el manifiesto; cerrarlo
del todo es darle al almacén una ventana de validez por ancla, que es otro
trabajo.

Y lo más gordo, que se descubrió al pasarlo por la lista de verdad: **46 de
las 129 autoridades cualificadas concedidas usan curva elíptica**, y este
validador solo verifica RSA. Se dice y se cuenta; ver abajo.

### Pasado por las listas de verdad

Ya está hecho, y era lo que faltaba. Las dos listas bajadas de donde dice
arriba, el 27 de agosto de 2026:

| | Lista de listas | Lista de España |
|---|---|---|
| tamaño | 478 KB | 3,0 MB |
| secuencia | 392 | 188 |
| publicada | 2026-08-25 | 2026-08-06 |
| vuelve a publicarse | 2027-02-17 | 2027-02-02 |
| la firma | EUROPEAN COMMISSION, 4096 bits | SPANISH TRUST SCHEME OPERATOR |
| comprobada contra | las seis huellas del DOUE | lo que dice la lista de listas |

Las dos verifican. Y de propina, el ministerio publica el SHA-256 de su lista
en `TSL.sha2`: **cuadra** con el fichero bajado, que es una confirmación
independiente de que la descarga llegó entera.

De los 436 servicios de la lista española, 243 emiten certificados
cualificados: **129 concedidos y 114 retirados**. De ahí salen **133 anclas de
33 prestadores** —87 de RSA y 46 de curva elíptica— —la Fábrica Nacional de Moneda y Timbre, la Dirección General
de la Policía, Camerfirma, Izenpe, Firmaprofesional, ANF, el Consejo General de
la Abogacía...—. Leer la lista cuesta 0,5 s y verificarla 0,2 s.

Y **5 de cada 6 anclas no son autofirmadas**, que confirma sobre datos reales
lo que ya se había arreglado a ciegas: una lista de confianza publica las CA
**emisoras**, no las raíces.

### Lo que se encontró al pasarlas: 46 autoridades que el validador no sabía usar

De los 129 servicios concedidos, **46 traen un certificado de curva elíptica**.
El validador solo verificaba RSA, así que esas 46 autoridades cualificadas se
quedaban fuera del conjunto —87 anclas en vez de 133—. No era un fallo de la
lista ni del certificado: el corto era este validador.

**Ya está resuelto**: ver «La firma con curva elíptica». La cuenta se conserva
igualmente, porque la maquinaria que la lleva sigue haciendo falta —hay
certificados de Ed25519 y curvas fuera de las tres, y el día que aparezca uno
tiene que salir contado y con su motivo, no desaparecer en silencio—:

```
  no utilizables  0  (traen certificado y no sabemos usarlo)
```

Y se cuenta aparte de las retiradas a propósito, porque **no es la misma
noticia**: una autoridad retirada dejó de ser cualificada; una que no sabemos
usar sigue siéndolo. Las facturas de ambas salen igual —«no llega a ninguna
autoridad conocida»— y el manifiesto explica la diferencia.

### Cuatro fallos que solo enseñó el fichero real

Ninguno de los cuatro se ve con listas inventadas, y los cuatro son de los que
no dan error: dan un resultado que parece bueno.

1. **El puntero de un país apuntaba al PDF.** En la lista de listas, once
   países aparecen **dos veces** —una entrada para la versión legible y otra
   para el XML—, y la del PDF va primero. España es uno de los once. Quedarse
   con «la primera que case» mandaba a bajar un documento que ninguna máquina
   va a leer, y de paso daba por buenos los certificados de esa entrada
   confiando en que fueran los mismos que los de la otra: hoy lo son, y nadie
   lo ha prometido. Ahora se mira el tipo de fichero declarado.

2. **La lista de España pasaba por lista de listas.** Porque trae un puntero
   —de vuelta a la lista de listas, que el formato se lo exige—, y yo estaba
   distinguiéndolas por «¿trae punteros?». Resultado: `--ver-tsl` sobre la
   lista española enseñaba el puntero de vuelta en lugar de sus 243
   autoridades. Ahora manda el tipo que la lista declara de sí misma, que
   además va dentro de lo firmado.

3. **«Sin certificado: 425».** Un servicio sano trae **varias** formas de
   identificarse —el certificado, el nombre del sujeto, la huella de la clave—
   y yo contaba «las que no son un certificado»: dos de cada tres en cada
   servicio correcto. Un número enorme, sin significado, y que además **tapaba**
   la noticia de verdad, que era la de las 46. Ahora se cuentan servicios, que
   es lo que se pierde: autoridades, no líneas.

4. **«DER truncado» sobre un certificado impecable.** Al intentar leer el punto
   de una curva elíptica como si fuera una pareja de enteros salían tres
   errores distintos —«DER truncado», «longitud DER indefinida o truncada», «no
   parece una clave RSA»— acusando al fichero de estar roto. Ahora se mira el
   OID del algoritmo **antes** de leer la clave, y sale una sola frase que es
   verdad. Hay una excepción propia, `ClaveNoSoportada`, para que quien lea una
   carpeta de certificados pueda distinguir «este fichero está roto» de «este
   fichero está bien y el corto soy yo».

### Y una comprobación que salió al revés, que también vale

Ninguna de las cinco muestras firmadas del Gobierno encadena hasta las 87
anclas. El motivo no es el conjunto: **cada una lleva dentro un solo
certificado, el del firmante, sin ningún intermedio**. Sin el intermedio no hay
cadena que construir por muy completo que sea el almacén, y el informe ya lo
dice con esas palabras: *«no tenemos el certificado de «AC DNIE 001»»*.

La del DNIe además tiene el otro problema, y es el ejemplo real del hueco
temporal que queda abierto: su raíz —«AC RAIZ DNIE»— figura en la lista como
**retirada el 14 de septiembre de 2023**. La factura es de antes y era buena
entonces.

### Las autoridades retiradas, y la fecha de la firma

Una factura se guarda años. La autoridad que la firmó puede haber dejado de ser
cualificada desde entonces, y eso **no** invalida la factura: en la lista
española hay 114 autoridades retiradas entre 2016 y 2026, y todas emitieron
certificados buenos mientras estuvieron.

Montando solo lo concedido hoy, esas facturas salían como «no llega a ninguna
autoridad conocida»: ni era verdad ni era el motivo.

Ahora la carpeta de anclas tiene dos plantas:

```
anclas/
  ESTADOS.tsv                      qué dice la lista de cada una
  ac-camerfirma-…-2016-3a80….cer   133 vigentes
  …
  retiradas/
    ac-de-antano-…-7f21….cer       135 retiradas, con su fecha
```

Una retirada solo ampara lo que se firmó **antes** de la fecha en que la
retiraron. Fuera de ahí no es que falle la firma: es que esa autoridad ya no
respondía por ella, y se dice con un código propio.

```
[CADENA-RETIRADA · Firma electrónica] El certificado que firma lleva a una
autoridad que ya no era cualificada cuando se firmó: «AC de antaño» dejó de ser
una autoridad cualificada el 01-02-2025, antes de la fecha de la firma. La
firma puede ser auténtica; lo que no la ampara es la lista de confianza del
Estado.
```

Y cuando sí ampara, **se declara**, porque aceptar una firma por una autoridad
que ya no lo es —aunque sea correcto— es una decisión más discutible que la
normal:

```
[CONFIANZA-ANCLA · Firma electrónica] … Esa autoridad dejó de ser cualificada
el 01-02-2025: se acepta porque la factura es anterior, no porque siga vigente.
```

**Por qué van en una subcarpeta, y no mezcladas.** Porque ampliar el conjunto
no debe ampliar la confianza. Si estuvieran revueltas con las vigentes, copiar
la carpeta sin `ESTADOS.tsv` convertiría 135 autoridades caducadas en 135
autoridades de confianza sin fecha de caducidad, y nada en el informe lo diría.
Separadas y con la tabla aparte, **si falta la fila, el ancla no se usa**: una
ventana que no se sabe dónde acaba no es una ventana. Hay una prueba para eso,
y otra en el navegador.

**Una asimetría a propósito: solo se mira el final de la ventana.** El final es
real —si el Estado retiró a una autoridad el 14 de septiembre de 2023, lo
firmado después no está amparado—. El principio no dice lo que parece: casi
todas las anclas concedidas ponen 2016-06-30, que no es el día en que esa
autoridad se volvió fiable sino el día en que empezó a aplicarse eIDAS.
Rechazar por ahí tiraría todas las facturas anteriores a 2016 de autoridades
que existían y valían, contestando a una pregunta que la lista no responde.

**Sin fecha de firma, una retirada no se usa.** Su único aval es la fecha; sin
nada que comparar, dar por buena la lectura más generosa sería lo contrario de
lo que hace este validador.

### La procedencia viaja con los ficheros

Montar el conjunto deja un `PROCEDENCIA.txt` en la carpeta, y su primera línea
es la que sale en el informe de cada factura:

```
de la lista de confianza de ES, publicada por Ministerio para la
Transformacion Digital el 01-08-2026
```

Va en un fichero y no en el código de quien construye el almacén porque **la
procedencia tiene que viajar con los ficheros**. Si hay que acordarse de
pasarla en la llamada, el día que alguien copie la carpeta a otro sitio se
quedará sin ella, y un conjunto de anclas que no dice de dónde viene es
exactamente lo que habíamos quedado en no repartir.

El resto del fichero es para quien lo abra a mano: la secuencia de la lista,
cuándo se publicó, cuándo prometía volver a publicarse, quién la firmó y con
qué huella, cuántas anclas salieron y cuántas se quedaron fuera y por qué.

### Dos fallos que salieron montando esto

**`"".join(texto.split())` se come los espacios de dentro.** Servía para el
base64 de un certificado, donde hay que quitar los saltos de línea, y es
destructivo para un nombre: la lista española habría acabado diciendo
«FABRICANACIONALDEMONEDAYTIMBRE» en el informe de cada factura. No sale con
datos inventados de una sola palabra; sale en cuanto el nombre lleva un
espacio, o sea siempre. Lo cazó la primera prueba que puso un nombre realista.

**El aviso de SHA-1 disparaba contra el propio ancla.** La regla excluía las
raíces autofirmadas —su firma no la comprueba nadie, así que su algoritmo da
igual— y eso es lo mismo que excluir el ancla **solo mientras las anclas son
raíces**. Una TSL no publica raíces: publica las CA **emisoras**, que están
firmadas por alguien. Con el conjunto montado desde la lista, el validador
avisaba de la autoridad de media España por un algoritmo que aquí no se usa
para nada. Reproducido con una sonda antes de tocar el código, y la prueba de
regresión se pone roja al deshacer el arreglo.

[Volver al índice técnico](../REFERENCIA.md)
