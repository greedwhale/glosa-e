# Catálogo, buscadores y difusión

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [Que a esto se llegue desde fuera](#que-a-esto-se-llegue-desde-fuera)
- [El sitemap, el robots y la canónica](#el-sitemap-el-robots-y-la-canónica)
- [El aviso a Bing, por IndexNow](#el-aviso-a-bing-por-indexnow)
- [La tarjeta social, una por página](#la-tarjeta-social-una-por-página)

## Que a esto se llegue desde fuera

Una herramienta que nadie encuentra no le sirve a nadie, y esto no se nota
desde dentro: la página funciona perfectamente para quien ya sabe la dirección.
Se notó buscando `"glosa-e.com"` en un buscador el 11-09-2026 y comprobando que
**no salía ni una vez**. No estaba abajo: no estaba.

No había `robots.txt`, ni `sitemap.xml`, ni canónica, ni tarjeta social. Ahora
las tres cosas se escriben al montar, sobre lo que haya quedado en la carpeta,
y no página a página: así no puede pasar que una página nueva salga sin ellas y
no se entere nadie.

### Los 160 códigos, cada uno con su dirección

El catálogo ya traía los 160 con su ancla. **Un ancla no es una página**:
`incidencias.html#BR-CO-10` es, para un buscador, la misma dirección que
`incidencias.html`, así que esas 160 puertas contaban como una.

Y son exactamente lo que se teclea. Nadie busca «validador de facturas
electrónicas»: busca **el código que le acaba de escribir su programa**, con el
problema delante y ahora mismo. Son 160 búsquedas de poquísimo volumen cada una
y de intención altísima.

Cada código tiene ahora su página —`/codigo-BR-CO-10`— con lo que el catálogo
ya sabía y una cosa más, que es la que ningún otro validador puede imprimir:

| | |
|---|---|
| De dónde viene | EN 16931 — la norma europea de factura electrónica |
| Lo escribe | `validador/en16931.py:412` |
| Puede salir como | error |

La línea del fuente que emite el aviso. Es la tesis del proyecto puesta en una
fila de una tabla, ciento sesenta veces.

Se generan del mismo catálogo y del mismo armazón que la página de todos, así
que no hay una segunda verdad que mantener: un código nuevo en `firma.py`
aparece con su página sin que nadie se acuerde de nada. Lo que es sólo del
catálogo —su titular y el buscador— va marcado en la plantilla con
`<!-- SOLO EL CATALOGO -->` y se quita al generar cada ficha; si esa marca
desaparece, **no se monta**, porque 160 páginas con el titular «Qué significa
cada aviso» y un buscador que no filtra nada es de las cosas que no dan error.

### El fallo que casi se publica: 160 páginas y 27 descripciones

De los 160 códigos, aquel día sólo **15 tenían explicación propia**. Los otros
145 llevaban la de su familia, y eso estaba dicho en la página. Hoy la llevan
los 214, uno a uno; lo de abajo cuenta cómo se cerró. Poniendo esa explicación como
descripción de la página —que es lo natural, y lo primero que se escribió— el
recuento salía así:

```
descripciones distintas: 27 de 160
```

Ciento cuarenta y cinco páginas que en un buscador salen con la misma frase. No
falla nada, no se cae nada: simplemente quien viera cuatro resultados idénticos
no sabría cuál abrir, y probablemente no abriría ninguno.

La descripción empieza ahora por el código, que es lo único que los distingue a
todos, y sigue con la explicación:

> `BR-CO-10` en una factura electrónica: error de EN 16931. Reglas de negocio
> de la norma europea EN 16931. No las pone este validador: las pone la norma…

Son 160 de 160, y encima la primera línea contesta ya lo que se ha venido a
preguntar. Hay una prueba que lo comprueba, porque esto se estropea solo: basta
con que alguien «simplifique» la descripción para que vuelvan a ser 27.

### Los que no estaban escritos: de 160 a 206

El catálogo se lee del fuente, y eso deja fuera a los que no están escritos.
`iva.py` compone seis de sus códigos al validar, pegándole la categoría de la
operación a un patrón:

```python
Incidencia(f"BR-{regla.codigo}-08", ERROR, …)
```

Ahí no hay una cadena que leer: cuál es no se sabe hasta que hay una factura
delante. Se contaban a la vista como huecos —la página decía «otros 6 se
componen al validar»—, que era honrado y dejaba a **46 códigos reales sin
página**. Le salen a alguien en su informe y no tiene dónde mirar. `BR-E-10`
sale en once de las 179 facturas medidas aquí, que lo pondría entre los veinte
más frecuentes de todo el catálogo.

Ahora el módulo que los compone **declara lo que compone**, en un
`CODIGOS_COMPUESTOS` pegado a la tabla de la que salen, y `codigos.py` lo
recoge. Sigue sin adivinarse nada: lo que no esté declarado sigue contándose
como hueco, y `HUECOS_CONOCIDOS` —hoy vacía— sigue poniéndose en rojo el día
que aparezca una forma nueva de emitir un código.

**Aquí ponía «son 46 y no 54», y era falso.** Se decía que IGIC e IPSI
llevan `tipo = cualquiera` y `motivo = libre`, que por eso ocho de esos
códigos no se disparan nunca y que publicarlos sería inventarlos. Lo primero
era verdad del código y lo segundo no era verdad de la norma: el esquematrón
tiene esas ocho reglas. Son 54. La corrección está en la sección siguiente, y
esto se deja escrito en vez de borrado.

Por eso la declaración no se cree sola. `tests/test_compuestos.py` la sostiene
con tres opiniones que tienen que coincidir, y una cuarta al revés:

| Quién lo dice | Qué aporta |
|---|---|
| La lista escrita a mano en la prueba | envejece, y por eso está: se pone en rojo si la derivación cambia sin que nadie lo diga |
| Lo que `iva.py` declara | sale de la tabla de reglas, no de la memoria |
| Lo que sale al provocar las cuatro reglas con cada categoría | la medida, contra las dos lecturas |
| ~~Los ocho que no existen~~ | comprobaba que **no** salían, y era la equivocación: se sustituyó por el texto del esquematrón, ver abajo |

Las 46 explicaciones se escribieron antes de enchufar nada, y el catálogo pasó
de 160 a 206 en un solo movimiento. Es deliberado: hacerlo al revés habría
publicado «46 códigos con la explicación de su familia» el día siguiente de
haber publicado que no quedaba ninguno.

### Los ocho que se dieron por inexistentes, y treinta y nueve códigos sin su cero

La sección de arriba publicó que eran 46 y no 54, y era falso. Se vio al día
siguiente, el 13-09-2026, al hacer lo que no se había hecho: medir la
cobertura contra el esquematrón oficial (`eInvoicing-EN16931`, v1.3.16,
`EN16931-model.sch`, 201 reglas) regla por regla y no contra la tabla propia.
Salieron dos cosas.

**La primera, los nombres.** Buscando los códigos de aquí en el esquematrón
coincidían 43. Quitando los ceros, 82. La norma escribe `BR-S-08` y `BR-O-05`,
y el IVA de aquí publicaba `BR-S-8` y `BR-O-5`: treinta y nueve códigos con
otro nombre. Quien copiara el código de un rechazo de otro validador para
buscarlo en la página de incidencias no encontraba la ficha. Ninguna prueba lo
vio porque todas estaban escritas con el mismo nombre que el código.

Ahora `iva.py` compone con dos cifras; un guardián en `tests/test_codigos.py`
exige esa forma a todo código `BR-` del catálogo —la forma y no una lista, que
la escribiría mal la misma mano—, y `vercel.json` lleva una redirección
permanente de cada nombre sin cero a su ficha. Son 46: las 39 direcciones que
llegaron a publicarse, más `BR-CL-1` y las seis de abajo, porque sin el cero
es como lo teclea de memoria quien lo busca. Otras dos pruebas comprueban que
no falte ninguna y que ninguna tape una ficha o lleve a una que no existe; las
dos se provocaron rompiendo `vercel.json`.

**Toda ficha que existió, en la lista.** Lo que impide que retirar un código
deje su ficha en un 404 es `tests/fichas_publicadas.txt`: lo que está ahí y ya
no en el catálogo tiene que redirigir. Pero se escribió el 11-10-2026, y
`COPIA-CUOTA`, retirada el 07-10, dio 404 hasta el 25-10 con la prueba en
verde. Desde ese día la lista sale de la historia y no de la memoria:
`herramientas/fichas_que_existieron.py` recorre cada commit desde el primero
con fichas y junta los códigos de cada catálogo (con el lector de hoy, y con
el suyo los de antes del 23-09, que el de hoy no entiende). Ese día dio esas
39 direcciones de septiembre, que redirigían como alias pero no estaban
apuntadas, y nada más; con `--produccion`, cada retirado acabó en 200.

El recorrido entero lleva unos diez minutos y en GitHub la copia viene sin
historia, así que no va en la suite. Lo que va, y se provocó: que cada ficha
redirigida esté en la lista (o sea el alias sin cero de una que lo esté); que
la lista solo crezca, comparada con cada commit que la tocó, que es lo único
que ve quitar a la vez una línea y su redirección; y que la herramienta siga
sabiendo leer, sobre tres commits: ve irse `COPIA-CUOTA` y lee uno de
septiembre con su propio lector. Las dos últimas se saltan en una copia sin
historia.

**La segunda, IGIC e IPSI.** La tabla de `iva.py` les ponía `tipo = cualquiera`
y `motivo = libre`, con un comentario que decía que la norma no ataba a esas
dos categorías. Nadie lo había leído en el esquematrón. Dice esto:

| Regla | Texto |
|---|---|
| BR-AF-05, 06, 07 | el tipo del IGIC *«shall be 0 (zero) or greater than zero»* |
| BR-AF-10 | la entrada de IGIC *«shall not have a VAT exemption reason»* |
| BR-AG-05 a 10 | lo mismo para el IPSI |

Reproducido antes de tocar nada: una entrada «IGIC al 7%, Régimen especial de
Canarias» salía **limpia**, y una línea de IGIC al −7% también. La norma rechaza
las dos. Y la prueba que lo sostenía se llamaba *«del IGIC y el IPSI no se
opina»*: exigía que esa factura pasara.

El arreglo es un estado nuevo, `NO_NEGATIVO`, y el motivo `PROHIBIDO`, y se
quitaron `CUALQUIERA` y `LIBRE`, que solo existían para esto. Lo que hace que
no vuelva a pasar son tres cosas, y las tres se provocaron:

| Guardián | Rompiéndolo |
|---|---|
| `test_la_tabla_dice_lo_que_dice_el_esquematron`, con el texto de cada regla copiado en la prueba | devolver el motivo a obligatorio en el IGIC: nueve pruebas en rojo |
| las pruebas de IGIC e IPSI de `test_iva.py`, por UBL y por CII | dejar de cazar el negativo: seis en rojo |
| la tabla se niega a cargar con un estado que las reglas no saben comprobar | poner `"cualquiera"` al IPSI: `ValueError` al importar |

La tercera es la importante. El estado mudo entró por un `else: mal = False`:
un estado que no se queja de nada no rompe nada y no se nota nunca. Ahora esa
rama no existe.

**Lo que no cambió, medido.** Las 179 facturas del corpus dan las mismas 1241
incidencias antes y después: nueve salen con el nombre nuevo y no hay ninguna
queja nueva, porque ninguna lleva IGIC o IPSI con motivo ni con tipo negativo.
El catálogo pasa de 206 a 214 códigos.

**Por qué no lo cazó la comprobación de cuatro opiniones.** Porque tres
opiniones que salen de la misma tabla coinciden también cuando la tabla está
mal. La cuarta, «los ocho que no existen no salen», comprobaba justo la
equivocación. Lo que faltaba era una opinión de fuera del repositorio, y ahora
está: el texto del esquematrón, escrito en la prueba.

### El sitemap, el robots y la canónica

`vercel.json` lleva `cleanUrls`, así que lo que se sirve de verdad es
`/incidencias` y `/incidencias.html` contesta con un 308. El sitemap y la
canónica dicen **la de destino**, no la que redirige: mandar a un buscador a
una mudanza es hacerle perder el viaje.

**Y los enlaces de una página a otra también**, desde el 25-09-2026. Hasta
entonces seguían diciendo `./legal.html`: 225 por ficha de código y 396 en el
catálogo, cada uno un 308. Search Console contaba las dos formas de la misma
página por separado. Las plantillas de `web/` siguen escribiendo `.html`,
porque se sirven en local con `http.server`, que no sabe de `cleanUrls`. Es el
montaje el que los pasa a la forma limpia, y **se niega** si queda un enlace
de casa con `.html` que no ha sabido limpiar. Para ver en local el sitio
montado como lo sirve Vercel —direcciones limpias, 308, `404.html` y
mayúsculas distinguidas— está `herramientas/servir_sitio.py`, que es el
servidor `sitio` de `.claude/launch.json`.

**Y al pie de cada ficha, los vecinos y no la familia entera.** La familia
europea tiene 219 códigos y cada ficha suya enlazaba a los otros 218: en BR-47
eran 223 de sus 532 palabras visibles. Por encima de 24 hermanos se enlazan los
12 más cercanos de la misma serie, y la familia entera queda a un clic, en el
catálogo. Que eso fuera lo que frenaba la indexación era una hipótesis, y a
las cuatro semanas no se sostiene: el 23-10-2026 Search Console tenía 98
páginas indexadas (eran 110) y 321 descubiertas sin visitar (eran 295).

**La portada enlaza los tres últimos artículos de la bitácora.** Ese mismo
23-10, de los seis artículos, cuatro estaban sin visitar y otro rastreado sin
indexar, y la portada, que es lo que Google más visita, no llevaba a ninguno.
La sección la rellena el montaje en el hueco `<!-- AQUI VA LO ULTIMO DE LA
BITACORA -->` de `index.html`, y se niega a montar si hay entradas y el hueco
ha desaparecido. Que esto haga que se indexen también es una hipótesis: se
mira el 20-11-2026.

El sitemap lleva **`lastmod` solo donde la fecha es cierta**: en las entradas
de la bitácora y en su índice. La de cada entrada es la más reciente entre su
`data-fecha` y sus marcas de «Corregida el…» o «Actualizada el…», porque las
hay que se tocaron un mes después de publicarse. Para el resto lo único que se
podría poner es la fecha en que se montó el sitio, que es la misma para todas
y no dice nada de si el contenido cambió. Una fecha que miente vale menos que
ninguna.

**El código de cada incidencia del informe enlaza su ficha**, desde el
25-10-2026, y se abre en otra pestaña: el informe se pinta en la página con el
fichero que se soltó, y saliendo de ella se pierde. El informe lo pinta el
navegador, así que la página tiene que saber qué códigos tienen ficha, y se lo
dice el montaje: escribe la lista de las fichas que acaba de escribir en el
`data-fichas=""` del `#informe` de `index.html`, y se niega a montar si hay
catálogo y el hueco no está una vez. Sin montar la lista está vacía y el
informe sale en texto, como antes. Son 4,8 KB más en la portada con los 408
códigos.

**Y cada artículo y cada ficha acaban en Sigue las novedades**, una línea con X
y el perfil de LinkedIn, que salen de `CUENTA_DE_LA_MARCA` y
`PERFIL_DEL_TITULAR`. El plan pide tres formas de seguir: el canal Atom
existe desde el mismo día (abajo), y la línea lo nombra solo cuando el sitio
monta las novedades; el boletín de LinkedIn todavía no, y una línea que manda
a un canal que no hay es un cartel. Va detrás del único `</article>` de la
página, y el montaje se niega, antes de escribir nada, si un artículo trae
otro o el armazón de las fichas trae uno suyo.

**Las novedades, en una página y en un canal Atom**, desde el 25-10-2026:
`novedades.html` y `novedades.xml`, con cada regla nueva o retirada, por
fecha. Nacieron con los artículos de la bitácora mezclados, y ese mismo día
se quitaron: cada artículo se contaba dos veces, en su índice y aquí. Los
artículos tienen su propio canal, `bitacora.xml`, que el montaje escribe de
las mismas entradas que el índice y solo si hay alguna. Las reglas se apuntan
a mano en `web/novedades.txt`, porque lo que mira un código nuevo y por qué
no está escrito en ningún sitio del que se pueda sacar. Y como lo que
se apunta a mano se queda atrás, **el montaje se niega** (`SinNovedades`, que
hereda de `NoSeMonta`) si el catálogo no cuadra con lo apuntado: un código
que no sale ni en la partida ni en ninguna novedad, uno que se da por
retirado y sigue, uno que se va sin decirlo, o uno que se retira sin haber
estado. Provocado: con BR-CO-09 quitado de la partida, `--sitio` sale con
`exit 2` y no deja carpeta.

La partida son los 390 códigos del 06-10-2026, el día que entró en vigor la
orden, medidos en `598f34c`, el último commit de ese día. La historia de
después se midió leyendo el catálogo de cada commit con el lector de hoy:
los códigos compuestos del IVA solo se resuelven con el `codigos.py` en su
carpeta, así que se copió el de hoy en cada commit antiguo. Salen 9
novedades, del 07-10 al 24-10, y hoy el catálogo tiene 408. Lo que esto
**no** vigila es el cambio de una regla que ya estaba: no se puede medir
desde fuera, y la página lo dice.

Los dos canales se sirven como `application/atom+xml`, su tipo (RFC 4287),
con una cabecera cada uno en `vercel.json`. Por eso la línea de seguir lleva
a la página y no al `.xml`: un navegador puede bajarlo como fichero en vez de
enseñarlo. En la página, **el botón Seguir las novedades** se despliega con
cada sitio donde recibirlas y lo que llega a cada uno: X, a diario; el canal
de las novedades, cada regla; el de la bitácora, cada artículo, este solo si
hay bitácora. Cada canal tiene un botón que copia su dirección entera, que es
lo que se pega en un lector; si el navegador no deja copiar, el botón se
cambia por la dirección a la vista. El boletín de LinkedIn entra el primero
el día que `BOLETIN_DE_LINKEDIN` tenga su dirección, y no antes. Correo
propio no hay a propósito: el plan del 22-10-2026 lo descartó (LSSI,
artículo 21, y guardar direcciones de terceros). La hora no se apunta en
ningún sitio y va la medianoche UTC del día. El id de cada entrada es el
ancla (`/novedades#id`) o la dirección del artículo, la misma que tenía
cuando los artículos iban en las novedades, y no cambia al corregir el
título, que es lo que hace que un lector no enseñe dos veces lo mismo. Quién
los lee no se mide.

### La prueba en directo de Google, y el arranque al primer gesto

Medido el 26-10-2026 en Search Console, con la sesión del titular: la prueba
en directo de la portada salía con "Se ha producido un error", y con ella
Solicitar indexación, que la hace primero. No era la cuota (esa dice "Cuota
superada"), ni el navegador (lo mismo en Chrome que en Brave), ni el sitemap
(leído ese día, 424 páginas), ni la dirección: `/?prueba=1` fallaba igual. El
rastreo normal sí funcionaba: la portada estaba indexada, rastreada el 23-10.
Lo que no funcionaba era pedirlo.

La primera lectura fue mala, y se queda escrita. Las dos que fallaban, la
portada y el banco, eran las dos que bajan el validador al abrirse, unos
10 MB, y se hizo que esperaran al primer gesto de una persona, contando mover
el ratón (4adc6e9). Publicado eso, seguían fallando.

Desde fuera no se ve qué hace el robot, así que se publicaron copias de las
dos, cada una con una sola cosa quitada, y se probaron una a una:

| Copia | Prueba en directo |
|---|---|
| el banco tal cual | error |
| el banco sin ningún script | bien |
| el banco solo con `glosa.js` | bien |
| el banco sin los oyentes del gesto | bien |
| la portada tal cual | error |
| la portada sin los oyentes del gesto | bien |

Y una página que no arrancaba nada y solo apuntaba en su HTML lo que le
llegaba, leída en el HTML probado: `pointerover`, `mouseover`, `pointermove` y
`mousemove` a los 121 ms, una vez cada uno, y dos `resize`. Ni clic, ni tecla,
ni dedo, ni rueda, ni arrastre. **El robot mueve el ratón**, y con
`pointermove` entre los gestos el validador arrancaba mientras él leía.

Con ese cambio el arranque esperaba un gesto, como un clic, una tecla
o arrastrar un fichero. Publicado eso (25928a6), la prueba en directo de la portada y la del banco
salieron bien el mismo día, a las 12:26 y a las 12:27, y la portada en
producción seguía arrancando con una tecla, lista en 13,2 s.

Desde la revisión del 03-12-2026, la portada arranca cuando recibe un archivo,
un texto pegado o una petición de ejemplo. En el banco arranca al pulsar
«Ejecutar las pruebas». Para comprobar ambos recorridos en el navegador se pulsan
sus controles. Una tecla suelta o la rueda durante la lectura ya no descargan
el motor. Los controles iniciales los vigila `tests/test_arranque_al_primer_gesto.py`.

Y el mismo día las cinco páginas sin fecha propia (portada, banco, Sobre
Glosa-e, aviso legal y catálogo) la llevan en el sitemap, de
`web/fechas.txt`. Cada fecha va con la huella de su página, sin comentarios,
y `tests/test_fechas_del_sitemap.py` se niega si la página cambia y la fecha
no. El catálogo lleva además la de la última novedad, si es más nueva.

El índice de guías toma la fecha más reciente entre la revisión de su
organización y los cambios de los artículos. La huella del índice incluye
la plantilla, la presentación, los grupos de lectura y los resúmenes propios.
Reordenar las guías no modifica las fechas de los artículos ni el canal Atom.

### El aviso a Bing, por IndexNow

Desde el 23-10-2026, al final de cada tanda, después de publicar y de
comprobar producción:

```
./.venv/Scripts/python.exe -m validador --avisar-indexnow
```

IndexNow es el protocolo con el que se le dice a Bing qué páginas cambiaron,
en vez de esperar a que pase por el sitemap. Ese día Bing tenía indexadas 138
páginas, más que Google, y su panel decía que Copilot había citado una ficha
siete veces el 13-10.
**Google no lo usa**: no está entre los buscadores de su FAQ, así que esto no
toca las 321 páginas descubiertas sin indexar de Google.

**La clave se publica, y no es un secreto.** El protocolo pide un fichero
`<clave>.txt` en la raíz que la lleve dentro, y el buscador lo lee de ahí
para creerse que el aviso es del dueño del dominio. Cualquiera la puede leer,
y solo sirve para avisar de direcciones de `www.glosa-e.com`. Está en
`paquete.CLAVE_DE_INDEXNOW` y el montaje escribe su fichero junto a
`robots.txt`. La regla de no manejar claves va por las que abren algo; esta
excepción la decidió el titular el 23-10-2026.

Tres decisiones, cada una con su negativa y su prueba rota a propósito:

- **Solo lo que cambió.** La FAQ de IndexNow dice que no está pensado para
  mandar el sitio entero, y que avisar de lo que no cambia gasta la cuota de
  rastreo. Se apunta lo avisado (en `glosa-indexnow.json`, dentro de la
  carpeta común de git, que no se versiona y comparten los worktrees) y se
  compara con lo montado. Lo que cuenta es el contenido: sin la huella `?v=`,
  los scripts, los estilos ni la política de contenido. Sin eso, tocar
  `glosa.css` cambiaba las 418 páginas a la vez. La primera vez solo apunta.
- **Que producción sirva ya lo que se avisa.** Se compara lo montado con las
  huellas de `dist/rueda.json` de producción, que lleva la de cada fichero
  publicado. Medido el 23-10-2026: coinciden las 419 páginas HTML, una vez
  igualados los saltos de línea de Windows. Pedir las 418 páginas una a una
  costaba 201 s y 23 cortes desde la conexión desde la que se publica; con
  `rueda.json` es una petición. Si no cuadra (el despliegue no ha terminado, o
  lo montado no es de `main`), no se manda nada.
- **Que la clave se sirva**, porque sin ella Bing contesta 403 y no indexa
  nada de lo avisado.

Cualquier negativa sale con código 2 y no apunta nada: lo que no se avisó hoy
se avisa la próxima vez, porque se compara con lo último avisado y no con el
último despliegue. Si el sitio se monta y se publica sin correr esto, no se
pierde nada; se queda esperando.

### La tarjeta social, una por página

Cuando alguien pega la dirección en LinkedIn, en un grupo de WhatsApp o en un
correo, lo que sale no es la página: es lo que digan las etiquetas `og:`. Sin
`og:image` sale un rectángulo gris, y un rectángulo gris al lado de un enlace
es lo que la gente no pulsa. Ninguna red social admite SVG ahí (ni X, ni
LinkedIn, ni WhatsApp, ni Facebook), así que tiene que ser un PNG de 1200×630.

**Desde el 19-11-2026 cada página lleva la suya**, y se pintan al montar, en
`validador/tarjetas.py`, de la página ya montada. Hasta ese día había una sola,
`web/marca/tarjeta.png`, versionada ya hecha: quien pegaba el enlace de la
ficha de BR-CO-15 o de un artículo del blog veía la portada, y la vista previa
no decía de qué iba lo que se compartía. De las 454 páginas con tarjeta, 453
se presentaban con la cara de la portada. La de error, `404.html`, no lleva: no se indexa ni se comparte.

Tres moldes, elegidos por el titular sobre maquetas el mismo día:

| Página | Lo que pinta | De dónde lo lee |
|---|---|---|
| la portada | el titular y el lema a un lado, y el folio con la glosa de BR-CO-15 al otro | su `<h1>` y la negrita de `p.lema` |
| cada ficha de código | gravedad, código, norma y la primera frase de la explicación, con el corchete del color de la gravedad | lo que escribe `pagina_incidencias._ficha` |
| cada artículo | Blog encima, el titular, la primera frase de la descripción si cabe entera, y la fecha | su `<h1>`, el `<time>` de justo delante y su descripción |
| las demás | el titular y la primera frase de la descripción | lo mismo |

Se leen **de la página** y no de una tabla escrita aparte por lo de siempre:
una tabla se queda atrás y entonces la tarjeta anuncia una página que ya no es
esa. Lo mismo vale para lo que dice a quien no ve la imagen: el
`og:image:alt` de cada página es el texto de su tarjeta, y no la frase fija
de antes. Una ficha de la casa no dice "De la casa", que suelto no dice de qué
casa, sino *Criterio de Glosa-e*.

**Por qué ahora al montar, y no versionada como antes.** El argumento de
entonces era no instalar Pillow en cada despliegue por un fichero que cambiaba
una vez cada seis meses. Con una por página son 454 ficheros que cambian con
lo que cambia cada página, y no se pueden versionar hechos sin que se queden
atrás. Pillow 12.3.0 pasa a ser de la construcción, fijada como lxml en
`vercel.json` y en `requisitos-pruebas.txt`, y `test_cadena_de_suministro.py`
vigila que digan lo mismo: otra Pillow trae otro FreeType, y otro FreeType
puede mover píxeles.

Medido el 19-11-2026 en el equipo del titular, sobre el sitio entero:

| | Tiempo | Peso |
|---|---|---|
| pintar las 454 | 5,4 s | |
| guardarlas con paleta de 256 colores | 8,3 s | 6,6 MB, 14 kB de media, 26 kB la mayor |
| guardarlas en RGB, para comparar | 17,5 s | 18,3 MB |

Van con paleta porque se aparta del original como mucho 13/255, en unos 180
píxeles del suavizado de los bordes, y pesan la tercera parte. En este equipo
el montaje entero tarda bastante más que eso, pero no por pintar: abrir cada
fichero cuesta unos 64 ms (medido con cProfile sobre 40 fichas: 2,5 de los
4,3 s eran `open`), que es lo que cobra el antivirus, y en la construcción del
alojamiento no está.

**La dirección lleva la huella de los píxeles, no la del PNG.** Desde el
25-09-2026 la dirección de la tarjeta lleva `?v=` con la huella de la imagen:
Telegram enseñó ese día la tarjeta de antes dos horas después de publicar la
nueva, porque quien pinta la vista previa de un enlace la guarda por dirección
y una dirección que no cambia no tiene por qué volver a pedirse. Ahora la
dirección es `tarjetas/<página>.png?v=<huella>`, y la huella es la del color
de cada píxel: ni la del PNG ni la de la paleta. Tiene que salir igual montando
aquí que en producción, porque va dentro de cada página y `--avisar-indexnow`
compara las páginas montadas aquí con las servidas; si no, se negaría siempre.
La primera versión miraba la paleta y sus índices, y GitHub la pilló en Linux
antes de publicar: mismos colores, otra huella, porque Pillow ordena la paleta
con el `qsort` del sistema y los empates salen en otro orden en cada uno (lo
medido, en HALLAZGOS). Ahora la paleta se guarda ordenada por color y el
montaje se niega si los colores de una tarjeta no caben en ella, que es el
único caso en que el orden cambiaría los píxeles. El PNG lo comprime el zlib
que traiga cada Pillow, y no da los mismos bytes en los dos sistemas (medido
el 20-11-2026: ninguna de las 454 tarjetas de producción coincide con la
montada aquí, y las 454 tienen los colores que dice su dirección); la huella
no depende de eso. Lo que la huella no arregla, y no se puede arreglar desde
aquí: Telegram guarda también la vista previa **de la página**, y hasta que
vuelva a leerla enseña la que tiene. Para eso está su @WebpageBot.

**Y con negativa, en dos tiempos**, por lo mismo que la letra: un `og:image`
que apunta a lo que no está no da error aquí, da error en la casa de otro.
Antes de escribir el primer byte, `SinTarjetas` si falta Pillow o si la letra
no se abre (se abre de verdad: un FreeType sin brotli no lee woff2, y eso no
se ve mirando si el fichero está). Y al final, con el sitio escrito, si una
página no dice lo que su molde necesita o su titular no cabe; entonces se
borra lo montado, porque una carpeta a medias con cara de sitio es lo que el
paso siguiente publica sin enterarse.

Lo que no ha cambiado de la tarjeta de antes:

- **La letra es la de la página**, `web/letra/literata.woff2`, con el eje
  óptico ya en 12 y los pesos de 400 a 600. Hasta el 24-09-2026 la tarjeta
  pedía bajar Literata de Google Fonts, y por eso, cuando la hoja cambió de
  gris el 23-09-2026, se quedó con el viejo.
- **La marca es la de la cabecera**: el signo en `--acento`, con sus tres
  líneas, y el nombre en Literata 600, y no el bloque del favicon, que es lo
  que pintaba hasta el 24-09-2026. `tests/test_tarjeta.py` lee las cifras de
  `.marca` en la hoja y las compara, y `tests/test_contraste.py` hace lo
  mismo con los colores.
- **La portada es la glosa al margen** desde el 25-09-2026: un trozo de
  factura de muestra con la glosa que le pondría la página (BR-CO-15, un total
  que no es la base más el IVA). La eligió el titular entre tres propuestas
  porque es la única que enseña lo que hace la herramienta en vez de decirlo.
  La frase sale del glosario, la cuenta la hace el código, y
  `tests/test_tarjeta.py` comprueba las dos cosas. Hasta ese día, abajo decía
  *forma, contenido y firma* y el porqué escrito aquí era que **la firma es la
  que no hace ningún otro validador gratuito**. No era verdad: el estudio de
  mercado del 24-09-2026 encontró a B2Brouter y a FacturaView verificándola
  gratis. La tarjeta no presume de nada que no enseñe.
- **Todo va en Literata**, también las cifras y los códigos, aunque la página
  los ponga en su mono: la mono de la página es la del sistema, y una tarjeta
  pintada con la letra de la máquina que la monta saldría distinta en cada una.

#### La tanda del 19-11-2026: cómo se presenta cada página fuera

Lo que se decidió con el titular ese día, por tandas, con un commit cada una:

1. **Una tarjeta por página, pintada al montar.** Lo de arriba. Era la mejora
   3 del repaso del 25-11-2026, adelantada. — *Hecha.*
2. **El título, la descripción, el titular y el lema de la portada.** Título
   "Validador de factura electrónica con cada código explicado · Glosa-e"
   (68 caracteres) desde el 20-11-2026. El del 19-11, "Validar factura
   electrónica, cada código explicado", lo vio el titular en la barra de su
   navegador y se leía como dos trozos pegados, una orden sin artículo y una
   etiqueta: ahora es un nombre, dice qué es la página y lleva "validador", la
   palabra con que se busca (la única consulta que trajo una impresión fue
   "validador facturae"). El montaje lo copia a `og:title`; la
   descripción nombra los cuatro formatos y que es gratis y sin subir el
   fichero; el titular dice cuántos códigos explica, con la cifra calculada al
   montar; y el lema pasa de *mirar* a *comprobar*, en todas sus copias a la
   vez. El titular es el doble de largo, y en la columna de 19rem salía en
   cinco líneas con "factura" sola en una; a 2rem sale en cuatro, las mismas
   que la tarjeta. La cifra va en `web/index.html` entre `<!--cifra-->` y
   `<!--/cifra-->`, y sin ellas, con catálogo, no se monta. — *Hecha.*
3. **Títulos y descripciones cortos en los artículos**, con negativa al montar
   si un `<title>` pasa de 70 caracteres con la marca o una descripción de 160.
   Los nueve pasaban de los dos topes: títulos de 71 a 112 con la marca y
   descripciones de 254 a 867. El titular y la entradilla se quedan, que son
   los de la página, el índice y el canal; para el buscador van
   `data-titulo-corto` y `data-descripcion`, y `bitacora.leer_entradas` se
   niega, antes de escribir nada, con el artículo que no quepa. — *Hecha.*

Fuera del repositorio: la imagen de cabecera de LinkedIn con el titular nuevo,
y el lema nuevo en los perfiles, que los cambia el titular.

### El guía, y lo único suyo que no se rehace solo

El asistente de la esquina (`validador/guia.py` y `web/guia.js`, desde el
17-11-2026) no es un modelo de lenguaje: busca en `guia.json`, que se arma en
cada montaje con lo que el sitio ya publica. Los códigos salen del catálogo,
las preguntas de la portada, los apartados de Sobre y los artículos del blog,
así que un artículo nuevo o una ficha corregida entran en el guía en la misma
publicación, y unas palabras que apunten a una ficha que ya no existe no
dejan montar (`GuiaQueNoCuadra`).

Lo único escrito a mano son los seis temas de la obligación y el
cuestionario de si me obliga, con su cita del BOE. Si la norma cambia, eso
no se entera. Por eso, desde el 20-11-2026, **la lectura caduca**:
`TEMAS_LEIDOS_EL` dice cuándo se leyeron las fuentes y, pasados
`TEMAS_VALEN_DIAS` (30), el montaje se niega con `GuiaQueNoCuadra` hasta que
se vuelvan a leer y se ponga la fecha nueva. Treinta días para que caiga en
el repaso de cada mes. También se niega si la fecha está en el futuro, que
es la errata que dejaría el plazo sin vencer nunca. Provocado: quitando la
llamada al freno de `armar`, dos pruebas en rojo; con la lectura llevada a
hace un año, `--sitio` se niega y no deja carpeta. La lectura de hoy, la del
16-11-2026, vale hasta el 16-12-2026.

### El buzón para quien encuentre un fallo

`/.well-known/security.txt`, que es el RFC 9116: el fichero donde mira quien
investiga **antes** de avisar a nadie. Si no encuentra a dónde escribir, lo
normal es que publique el fallo en vez de contarlo, y en una herramienta que
verifica firmas eso importa.

La dirección de `Contact` no está escrita ahí: sale del `TITULAR` de
`glosa.js`, que es donde vive la única copia buena. Si esa ficha se queda sin
correo —y puede, que es justo lo que mira `hayIdentificacion()`—, **el sitio no
se monta**: un `security.txt` que promete un buzón que no existe es peor que no
tenerlo.

El `Expires` es obligatorio y es una fecha, o sea de las que se pudren. Se
calcula al montar, un año por delante, y por eso no está escrito a mano: cada
despliegue la renueva, y si el sitio pasa un año sin desplegarse caduca — que
es exactamente lo que hay que decirle a quien pase por ahí.

### Los enlaces que se van del sitio

`target="_blank"` y `rel="noopener noreferrer"`, puestos al montar y no a mano
en cada página. A mano se escriben los de hoy y se olvidan los de mañana, y aquí
eso está garantizado: la bitácora **exige** un pie de fuentes con un enlace, así
que cada entrada nueva trae los suyos.

`noopener` no es comodidad. Sin él, la página que se abre recibe un puntero a
esta por `window.opener` y puede cambiarla de sitio desde su propia pestaña; con
`noreferrer`, además, no se le va contando a un tercero desde dónde se llega.
Lo que ya traía `rel` no se pierde: el `nofollow` de los dos validadores que se
citan en la portada está puesto a propósito, que una cosa es citarlos y otra
regalarles posición.

### La línea de autoría, y lo que no dice

En el pie de las siete páginas: **© 2026 Glosa-e**. Hasta el 24-09-2026
seguía «· Los textos, de su autor.», y el titular la dejó en eso: de quién es
cada cosa ya lo dice el aviso legal, con la licencia del código al lado.

No dice «todos los derechos reservados», que es lo que se estila, por dos
razones. La primera es que esa fórmula viene de un tratado americano de 1910 y
dejó de tener efecto en 2000, cuando el último país que faltaba entró en el
Convenio de Berna; hoy no reserva nada que no estuviera reservado igual. La
segunda es que **aquí sería falsa**: el validador se publica bajo AGPL-3.0-only
y su código entero viaja al navegador de quien abre la página. Decir que todos
los derechos están reservados contradiría la licencia que el propio sitio
publica en el aviso legal. Hay una prueba que lo comprueba.

Hasta el 15-09-2026 no la publicaba: el aviso legal decía que el código y los
textos «son de su autor», y la licencia solo salía en `security.txt`. Ahora el
apartado «De quién es cada cosa» dice AGPL-3.0-only, que el código viaja entero
en la rueda, y lo que es de otros y viaja con la página —Pyodide, MPL 2.0, con
el intérprete bajo la licencia de la PSF; lxml, BSD; Literata, OFL 1.1—.
`test_el_aviso_legal_dice_bajo_que_licencia_se_publica` compara esa sección
con la etiqueta de `pyproject.toml`.

Lo que sí está reservado son los textos, que es lo que la línea dice. Y quién es
dueño de cada cosa —los XSD de la AEAT, de OASIS y de UN/CEFACT; las anclas, del
Estado— ya lo desglosa el aviso legal, que dice más que un símbolo.

[Volver al índice técnico](../REFERENCIA.md)
