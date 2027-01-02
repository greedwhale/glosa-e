# Presentación, accesibilidad e historial de la marca

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [Por qué este y no otro, contestado sin pedir fe](#por-qué-este-y-no-otro-contestado-sin-pedir-fe)
- [Lo publicado, repasado contra lo hecho](#lo-publicado-repasado-contra-lo-hecho)
- [Lo que distingue a esto, contado por el navegador de quien mira](#lo-que-distingue-a-esto-contado-por-el-navegador-de-quien-mira)
- [La portada, repasada contra las de al lado](#la-portada-repasada-contra-las-de-al-lado)
- [La marca](#la-marca)

## Por qué este y no otro, contestado sin pedir fe

**Quitada el 25-10-2026.** La portada se acortó y esta sección salió
entera, con la tabla y su nota de procedencia. La tabla era una foto del
15-09-2026 que envejece sola y nombraba a otros por lo que hacen mal, y lo
que defendía ya lo prueban el testigo de la portada y el banco. Queda una
línea, "Compruébalo tú", que cuenta las comprobaciones y lleva al banco, y se
corren allí. Con la tabla se fue su guardián
(`test_lo_que_la_portada_dice_de_otros_lleva_fecha_y_donde_mirarlo`), y la
cifra de esa línea la vigila
`test_la_portada_dice_cuantas_comprobaciones_hay_en_el_banco`. Las anclas,
con su fecha y la de renovarse, las enseña el banco en "Lo que trae puesto".
Lo que sigue cuenta cómo era y por qué se hizo así.

Las fichas de la portada decían **qué** es esto —dónde corre, contra qué,
formatos, precio— y ninguna decía por qué este y no el de al lado. Además, la
del precio no distinguía nada: los validadores gratuitos son gratuitos. En su
sitio va **la firma** —cadena, revocación y sello—, que es la comprobación que
ninguno de los que se miraron hace entera, y el precio baja una línea, al lema.

Lo otro es más difícil. Una lista de virtudes la escribe cualquiera y quien lee
no tiene forma de distinguir al que ha hecho el trabajo del que dice que lo ha
hecho — es el mismo problema que tiene un informe que pone «FACTURA VÁLIDA» sin
decir contra qué, que es lo que este proyecto entero se dedica a no hacer. Así
que la sección nueva de la portada no enumera nada: **corre**. Un botón, y las
comprobaciones del banco se ejecutan en el navegador de quien mira, contra el
mismo código que acaba de leer su factura, con su resultado y su tiempo.

Una de ellas es «esta página no le pide nada a nadie». O sea que **la promesa
de privacidad del aviso legal se comprueba desde la portada, apretando un
botón**, sin creerse a nadie. Eso es lo que no puede copiar una lista de
virtudes: no es una afirmación mejor redactada, es una afirmación que se puede
ejecutar.

Se corren las que hay, todas, y no una selección: una demostración recortada es
otra forma de pedir fe. Y si falta el paquete de esquemas y anclas, el
resultado lo dice en la misma frase en que da el recuento — «pasan todas»
encima de una página que no comprueba ni la forma ni de quién es el certificado
sería exactamente la falsa tranquilidad que el resto de la página evita.

### Lo que se dice de los demás va con fecha, enlace y un sitio donde quejarse

La sección afirma dos cosas sobre terceros: que ninguno de los validadores
gratuitos que se miraron enseña sus comprobaciones corriendo, y que de la firma
dicen poco o no dicen nada. Las dos fueron verdad el **11-09-2026** y pueden
dejar de serlo mañana sin que aquí se entere nadie, que es lo peor que le puede
pasar a una afirmación.

Lo único que se le puede exigir a un dato así es que diga de qué día es, dónde
comprobarlo y por dónde avisar de que ya no vale. Eso es lo que vigila
`test_lo_que_la_portada_dice_de_otros_lleva_fecha_y_donde_mirarlo`: la nota de
procedencia tiene que llevar fecha en dígitos, dos enlaces como mínimo a lo que
cada uno publica de sí mismo, y una dirección de correo.

El segundo guardián es de otra clase. La sección entera dice «compruébalo tú», y
si el botón deja de funcionar **no da error**: se queda apagado, o se queda
«Corriendo…» para siempre, y justo la página que invita a comprobar es la que
ha dejado de poder comprobarse. `test_lo_que_las_paginas_llaman_existe_en_glosa_js`
compara cada `Glosa.loquesea` que llaman las seis páginas con lo que
`window.Glosa` entrega de verdad.

## Lo publicado, repasado contra lo hecho

El 15-09-2026 se leyó lo que dice la web contra lo que hace el repositorio, y
seis cosas se habían quedado atrás. Ninguna era mentira el día que se escribió:

| Qué decía | Qué pasaba |
|---|---|
| la portada: la ficha de quien está detrás «no está publicada» | lo estaba desde el 31-08, nombre y correo, en el aviso legal |
| el aviso legal: «Última actualización: 30 de agosto» | la política cambió el 31, con el buzón en Estados Unidos y la ficha |
| lo medido de la privacidad, «el 28 de agosto» | se volvió a medir: 23 ficheros al abrir, todos de `www.glosa-e.com`; 0 peticiones al validar `fe-0001.xml`; sin cookies y sin nada guardado |
| «Son unos 15 MB la primera vez» | 9,86 MB por el cable, con el HTML; 15 era lo que ocupa en disco |
| el alcance: «EN 16931 y RD 238/2026» | faltaban las 223 reglas —219 hechas y 4 imposibles—, el contraste con las pruebas oficiales y el borrador del anexo I |
| la licencia | ver «La línea de autoría» |

Dos guardianes nuevos, para que no vuelva a pasar por el mismo sitio:

- **Las cifras de la norma en la web** —portada, aviso legal y libro blanco—
  se leen de las páginas y se comparan con lo que mide `test_norma_oficial.py`:
  reglas, hechas, imposibles, cuántas tienen casos oficiales y cuántos casos.
  «Dice lo mismo que la prueba» exige además `DISCREPANCIAS` vacía.
- **La fecha de la política va atada a su texto.** Una fecha no se deduce de
  nada, así que `test_documentacion.py` guarda la huella SHA-256 de lo que la
  página dice —sin marcado, sin comentarios, con la ficha de `glosa.js`, que
  es de donde salen el responsable y el correo— al lado de la fecha. Cambiar
  una palabra sin cambiar la fecha es rojo.

Los dos se provocaron: una palabra de la política, solo la fecha, el correo de
la ficha, la licencia quitada, una regla de menos en la portada, otros casos en
el aviso legal, la frase reescrita y una discrepancia declarada, ocho rojos. Un
comentario HTML cambiado sigue en verde, que es lo que tiene que pasar.

## Lo que distingue a esto, contado por el navegador de quien mira

Que la factura no sale del ordenador, que no hay terceros, que no hay cookies
ni analítica: eso lo escribe cualquiera en una línea, y quien lee no distingue
al que lo cumple del que lo dice. Estaba en el aviso legal, medido, y en la
portada no se veía; en el móvil, «no se sube a ningún sitio» ni siquiera cabía
en la primera pantalla.

### El testigo

Debajo del lema, a la izquierda de la herramienta, un panel que **cuenta**
en lugar de afirmar: cuántos ficheros
ha pedido la página y a qué dominios, cuántas cookies hay, si hay algo guardado
en el navegador, y —en cuanto se suelta una factura— cuántas peticiones se han
hecho mientras se leía. Las cifras las da el propio navegador (Resource
Timing), suben en directo mientras se descarga el validador, y la lista de
ficheros con su peso está a un clic.

Cuatro decisiones, y las cuatro salen de no pintar una cifra que nadie ha
contado:

- **Un observador, no el búfer.** `performance.getEntriesByType` deja de
  apuntar a partir de 250 entradas, y el contador se quedaría quieto diciendo
  cero. Provocado con el búfer a 1: el búfer se quedó en 23 y el testigo contó
  24.
- **La ventana de la lectura se cierra al hacer otra cosa, no al acabar.** Una
  petición se apunta cuando termina, y cerrar antes la dejaría fuera. Si cae
  algo de más, se cuenta de más.
- **Dice lo que no ve.** Las cookies HttpOnly y lo que hagan las extensiones no
  se ven desde la página, y el pie lo dice —en el móvil, a un toque—. Si el
  navegador no deja contar, el testigo dice «sin contar» en vez de ceros.
- **Cuenta lo que ha viajado, no lo que ocupa.** Apuntaba
  `encodedBodySize` —el tamaño del cuerpo, venga de donde venga— y lo pintaba
  como red. Medido en una segunda visita: 21 de 23 ficheros no pasaron por la
  red y el testigo seguía diciendo 17,7 MB. Ahora se apunta también
  `transferSize`, que es cero cuando algo sale de la caché, y se enseñan las
  dos: «10,2 MB por la red y 7,5 MB de tu caché». Son tres casos y no dos,
  porque un dominio ajeno sin `Timing-Allow-Origin` deja las dos cifras a cero
  y eso no es venir de la caché: ese sale con una raya.

Provocado en el navegador: una imagen de otro dominio lo pone en rojo con el
nombre del dominio, una cookie y un dato guardado aparecen a los dos segundos,
y una petición ajena durante la lectura sale en rojo en la fila de la factura.

El mismo recuento va al pie del veredicto de cada informe: «Mientras se leía,
tu navegador no ha hecho ninguna petición».

### La política de contenido: de «no lo hace» a «no puede»

Contar las peticiones dice que no han pasado. `--sitio` pone ahora en cada
página, como primera cosa del `<head>`, una política de contenido que le
prohíbe al navegador pedir scripts, datos, imágenes o letras a otro dominio. Va
en un `<meta>` y no en una cabecera por tres razones: viaja con el sitio, se
prueba en local igual que en producción, y los scripts en línea se autorizan
**por su huella**, calculada sobre la página que se publica —y sobre el texto
con LF, que es como lo lee el navegador, no sobre los CRLF de Windows—.
`frame-ancestors`, que un `<meta>` no admite, va de cabecera en `vercel.json`
junto a `nosniff` y `Referrer-Policy: no-referrer`.

Medido antes de escribir nada: Pyodide arranca, valida y corre el banco con la
política puesta, sin una sola violación. Le basta `'wasm-unsafe-eval'`, que no
abre el `eval` de JavaScript.

Lo que la política bloquearía **en silencio** no se monta (`SinPolitica`): un
`onclick=`, un `href="javascript:"`, un `<script>` en línea con atributos, o
una página sin `<meta charset>` donde ponerla primero. Cinco roturas del
montaje, cinco rojos.

Y el banco tiene una comprobación nueva, la 42, «el navegador tiene orden de no
pedir nada fuera»: que la política está, que dice lo que tiene que decir, y
que el navegador la cumple. Esto último sin tocar la red: la política no
permite `eval`, así que si `eval` corre, está escrita y nadie la aplica. Probarlo
con una petición a otro dominio sería justo lo que la página no hace, y un
intento bloqueado deja apunte en Resource Timing y pondría en rojo al testigo.
Provocada en la página montada: sin la política, con `connect-src` abierto y con
la política movida al `<body>` —donde el navegador la ignora—, tres rojos con su
motivo. Un script tocado después de montar no llega a correr.

No es crítica: en la carpeta `web/` sin montar sale en rojo, y es verdad.

### Frente a los demás, con fecha y sin suponer

«Por qué este» lleva una tabla de seis preguntas —adónde va la factura, quién
más se entera, qué deja en el navegador, la firma, si se ve cómo comprueba y qué
formatos lee— con dos respuestas: la de los seis validadores gratuitos de
facturas españolas que salen buscando, y la de aquí. Sin nombres en la tabla;
van al pie, con su enlace, la fecha y un correo para avisar de que algo cambió.

Antes de escribir una celda se abrieron los seis el **15-09-2026**, sin aceptar
nada y sin subirles ninguna factura: lo que apuntó el navegador al abrir cada
herramienta, su formulario y lo que cada uno publica de sí mismo.

| | Lo medido |
|---|---|
| la factura | tres la envían a su servidor con un formulario `multipart`; dos dicen que se lee en el navegador; uno no lo aclara |
| terceros al abrir | cuatro le piden algo a Google: analítica o etiquetas |
| lo que dejan | tres ponen cookies sin aceptar nada, de 2 a 10; dos guardan datos en el navegador; cuatro en total |
| la firma | ninguno dice contra qué lista la comprueba ni si mira la revocación; dos solo miran que esté |
| las comprobaciones | ninguno las enseña corriendo |
| formatos | cuatro leen solo Facturae |

**Lo que no se esperaba, y va en la tabla igual:** dos de los seis dicen, como
esta página, que la factura no sale del navegador, y uno de ellos no le pide
nada a nadie al abrir. La frase «tu factura no se sube» no distingue a nadie.
Lo que distingue es poder comprobarla —el testigo, la política, el banco— y lo
que viene detrás: la firma hasta la lista del Estado y los cuatro formatos.
Escrita de memoria, la tabla habría dicho que «los demás la suben», y era falso
para un tercio.

### Una sola voz

La web hablaba en tres personas: «te decimos», «no nos gusta», «Escríbenos» al
lado de «Escríbeme», y el informe decía «no sabemos reproducir» junto a «solo
se sabe verificar RSA». Ahora habla como el informe, en impersonal, y en
primera del singular solo para el contacto. Cambiaron la portada, el aviso
legal, el banco, el libro blanco, el menú de las seis páginas, la entrada de la
bitácora y veintiún mensajes del informe —«aquí no se sabe reproducir»—.

`tests/test_voz.py` lo vigila con una red de forma: -amos, -emos, -imos, -áis,
-éis, nos, nuestro, en las páginas sin comentarios, en el JavaScript y en las
cadenas del informe y del banco sin docstrings. Primero se comprueba que la red
caza las frases que ya se colaron; lo que caiga sin ser un verbo va a una lista
con su motivo, que hoy tiene una palabra: «tramos». Provocado en el lema, en la
bitácora, en un mensaje del informe y en un texto que pinta el JavaScript:
cuatro rojos. En un comentario HTML, verde.

### Quién responde

La política decía «Responsable del tratamiento: Glosa-e», que es una marca y no
identifica a nadie ante quien ejercer un derecho. Desde el 15-09-2026 la ficha
de `glosa.js` lleva el nombre de quien responde —**Dunior Hernández Martínez**—
y la marca en su propio campo, y el aviso legal pinta las dos cosas.
`test_el_responsable_del_tratamiento_es_alguien_y_no_la_marca` impide que el
nombre vuelva a ser la marca. NIF y domicilio siguen sin publicarse, por lo de
siempre.

De paso se corrigió la nota interna sobre el representante en la Unión, que lo
ataba a cobrar: el artículo 3.2 del RGPD alcanza la oferta de servicios aunque
sea gratis. Lo que puede eximir es el 27.2, el tratamiento ocasional, y queda
para un asesor.

### Las cifras, en la portada

La ficha cambia «Dónde corre», que ya lo cuenta el testigo, por **219 de sus 223
reglas**; el botón del banco dice cuántas corre, y «Qué mira» cuántos códigos
hay explicados. Las tres con guardián contra lo que se mide.

Desde el 25-10-2026 el botón ya no está: la cifra del banco la dice la línea
"Compruébalo tú", y la de los códigos, la fila "Cada código, explicado" de la
lista "Qué hace". Los guardianes siguen, leyendo esas frases.

## La portada, repasada contra las de al lado

El 23-09-2026 se miró la página, en escritorio y en móvil, contra once que
hacen lo mismo o algo parecido: los cinco validadores españoles que siguen en
pie, Docuflair, el validador oficial de Baden-Württemberg, el HTTP Observatory
de Mozilla, Squoosh, FACe y ecosio. En ninguna se soltó una factura. De ahí
salieron dos direcciones, dibujadas en un lienzo privado, y diez propuestas.
**Se eligió la B, el folio glosado**: la zona de soltar dentro de un informe de
muestra, con tres glosas de verdad al margen.

Lo que se midió en la nuestra antes de proponer nada:

- **La zona de soltar empieza a 834 px** en cualquier escritorio. A 1366×768 no
  asoma, a 1440×900 asoman 66 de sus 208 px, y solo a 1920×1080 se ve entera.
  Los cinco españoles ponen la herramienta en la primera pantalla.
- **En el informe, el texto del margen pisa el filete**: 2 px en los 33
  rótulos de un informe medido a 1100 px. El cuerpo se corre 1,35rem a la
  izquierda y el hueco entre columnas es de 1,25rem.
- **El informe de ejemplo enseñaba los asteriscos** de «\*\*existen los 19\*\*».

### Las diez, en orden, y la tanda de cada una

Se hacen por tandas, con un commit por tanda y sin publicar ninguna; al final
se repasa todo junto y entonces se publica y se comprueba en producción.

1. **Las marcas que se ven tal cual.** No era un mensaje: eran seis, y además
   quince páginas de códigos que imprimían las explicaciones de `glosario.py`
   con sus `**` y sus comillas invertidas. — *Tanda 1, hecha.*
2. **La herramienta en la primera pantalla, con forma de informe.** A la
   derecha del titular, un folio con tres glosas de las facturas de muestra
   —un error, un aviso y una nota, con su texto de verdad— y, en el mismo
   folio, la zona de soltar: «Y aquí, al margen, las de la tuya». Enseña lo
   que da la herramienta antes de pedir nada. Sale de los españoles (la
   herramienta arriba), de Baden-Württemberg (la explicación a un lado, la
   herramienta al otro) y de Squoosh (la zona es la portada). — *Tanda 3, hecha.*
3. **Cuatro facturas de muestra en vez de una**: Facturae firmada, UBL, CII y
   EDIFACT. Hoy solo se puede ver cómo es un aviso, nunca un error. Ya viajan
   con la página, así que no pesan nada. De Squoosh. — *Tanda 3, hecha.*
4. **El informe, pasado a limpio.** El veredicto en Literata con la cuenta
   dentro de la frase, un «Qué se ha mirado» en tres columnas —la forma, el
   contenido y la firma— antes del detalle, aire entre el margen y el filete,
   y un corchete del color de la gravedad en vez de la raya lateral. Lo del
   resumen antes del detalle sale del Observatory. — *Tanda 2, hecha.*
5. **El testigo, compacto en el móvil**: tres líneas y un enlace a lo que ha
   pedido la página. Así la zona entra en la primera pantalla sin quitar el
   testigo de delante; a cambio, las explicaciones quedan a un toque. —
   *Tanda 3 y 4, hecha*: en una ventana de 375×812 la zona está entera en
   la primera pantalla, de 610 a 809 px, y el folio pone la zona delante de
   sus glosas por debajo de 54rem. En el teléfono el navegador se queda parte
   de la pantalla para sus barras: a 375×667 entra el rótulo y no el botón.
6. **La cabecera: el signo y el nombre en vez del bloque gris**, que a 40 px de
   alto parece una imagen que no ha cargado. **Reabre una decisión de
   [MARCA.md](../MARCA.md)** —el bloque plateado es la firma—, así que la decidía
   el titular: la aprobó el 23-09-2026. — *Tanda 3, hecha.*
7. **Pegar el XML**, además de soltar el fichero, para quien lo tiene copiado
   de un correo o de su programa de facturación. De Docuflair. — *Tanda 5,
   hecha.*
8. **«Desconecta la red y suelta la factura»**: una prueba que cualquiera hace
   por sí mismo. Medido antes de escribirlo: con la página cargada y el
   servidor apagado, las cuatro muestras dan el mismo informe y ninguna
   petición. Va con su condición, «Listo». — *Tanda 6, hecha.*
9. **El HTTP Observatory de Mozilla, con fecha**: A+, 140/100 y 12 de 12
   pruebas el 23-09-2026. Es un tercero que lo mide. En la política, con su
   fecha y su enlace. — *Tanda 6, hecha.*
10. **Decir cuál es la herramienta oficial** para la validez legal de una
    firma, como hace FacturaView con VALIDe. Antes hay que comprobar que la
    referencia es la buena y sigue viva: el enlace de FACe a su validador ya
    da «página no encontrada». VALIDe contestaba el 24-09-2026; va en la
    pregunta de la Agencia Tributaria, diciendo que allí la factura se envía.
    — *Tanda 6, hecha.*

Lo que se vio en los demás y **no** se copia: pastillas del tipo «100 %
Privado», rejillas de iconos, pasos 01/02/03, degradados, bloques de venta y
avisos de cookies.

Fuera de la lista, de antes: la tarjeta social (`web/marca/tarjeta.png`)
seguía pintada con el gris anterior al del 23-09-2026. Regenerada el
24-09-2026, con la Literata que sirve la página y sin bajar nada.

## La marca

Lo construido se llama **Glosa-e**, y en [MARCA.md](../MARCA.md) está por qué y qué
promete.

Una glosa es la explicación que se escribe al lado de un texto que no se
entiende solo: va en el margen, no toca el original y no lo sustituye. Es lo
que hace esto con un XML que nadie puede leer.

Lo que decidió el nombre fue lo que hay que descartar. **Cotejo**, que por
significado era el mejor, es la palabra oficial de la AEAT —la app de la
Agencia tiene «Cotejo de facturas VERI\*FACTU»—, y con ella prometeríamos
comprobar contra el registro de Hacienda, que no es lo que hacemos. Y queda
fuera todo nombre que signifique certificar o dar fe: el valor de este informe
es que **no afirma de más**, y un nombre que prometa fe pública pelea con el
producto todos los días. Una glosa explica; no certifica.

> Glosa-e: lo que dice tu factura, y lo que no se ha podido comprobar.

[Volver al índice técnico](../REFERENCIA.md)
