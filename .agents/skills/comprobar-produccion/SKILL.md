---
name: comprobar-produccion
description: Comprueba el sitio publicado de Glosa después de un despliegue — que arranca, que valida bien, que el banco pasa entero, que las cabeceras de caché están puestas y que no se habla con ningún dominio ajeno. Úsala tras cada push a main.
disable-model-invocation: true
---

# Comprobar el sitio publicado

Esto es el ritual de después de desplegar, escrito para no tener que acordarse
de las comprobaciones. **Se comprueba contra producción, no
contra local**, porque lo que se rompe al publicar es justo lo que en local no
se ve: las cabeceras que pone el alojamiento (Cloudflare desde el 15-11-2026), las rutas reales y lo que el navegador de
un desconocido pide de verdad.

Sitio: **<https://www.glosa-e.com>**, que es el dominio canónico desde el
31-08-2026 —el ápice redirige a él con un 308—. <https://glosa.greedwhale.workers.dev>
sirve el mismo despliegue, pero lo que hay que comprobar es lo que
visita la gente: las cabeceras y las redirecciones son del dominio, no del
despliegue.

## 1. Que el despliegue nuevo esté arriba

El manifiesto es lo único que se sirve siempre fresco, así que es lo que dice
si ya está lo de ahora:

```bash
curl -s https://www.glosa-e.com/dist/rueda.json | grep '"rueda":'
```

Con `grep` y no con `head`: el manifiesto se escribe con las claves ordenadas y
`huellas`, con más de cuatrocientas entradas, va antes que `rueda`. Medido el
29-09-2026: `head -5` ya no enseñaba la rueda.

Una ruta de rueda distinta identifica otra construcción. Para atribuirla al
commit aprobado, contrasta el SHA del despliegue con el de la revisión y
verifica los recursos contra el candidato montado desde ese mismo commit.
Comprueba las huellas del ZIP y del Guía, y compara el contenido y la licencia
de la rueda con las fuentes y `LICENSE`. La rueda puede variar entre montajes.
Documenta las diferencias y deja la correspondencia pendiente si faltan pruebas.

## 2. Las cabeceras de caché

Comprueba las reglas de caché de `vercel.json`, incluida la rueda que indica
el manifiesto. Desde la raíz del proyecto, en Bash, ejecuta también el
comparador completo. Un código de salida distinto de cero deja el control abierto.

```bash
u=https://www.glosa-e.com
./.venv/Scripts/python.exe -m herramientas.comparar_alojamiento || exit 1
set -o pipefail
rueda=$(curl -fsS "$u/dist/rueda.json" | ./.venv/Scripts/python.exe -c 'import json,sys; print(json.load(sys.stdin)["rueda"])') || exit 1
for f in "/dist/$rueda" /pyodide/314.0.6/pyodide.asm.wasm /paquete.zip /ejemplos/fe-0001.xml /glosa.js /glosa.css /letra/literata.woff2 /prueba.py /PAQUETE.json /dist/rueda.json /; do
  printf '  %-42s ' "$f"
  curl -fsSI "$u$f" | grep -i '^cache-control' | tr -d '\r' | sed 's/[Cc]ache-[Cc]ontrol: //' || exit 1
done
```

Exige HTTP 200 para la rueda y compara sus bytes mediante SHA-256 con la
entrada `dist/<rueda>` de `huellas` en el manifiesto publicado.
**Lo que tiene que salir:** `immutable, max-age=31536000` en todo menos en
`/dist/rueda.json` y `/`, que llevan `max-age=0, must-revalidate`. Si el
manifiesto o la portada salieran `immutable`, el sitio quedaría congelado para
quien ya lo haya visitado y no habría forma de avisarle.

## 3. Que arranque, valide y no hable con nadie

Con el panel del navegador, sobre la página publicada. Espera al arranque y
mide:

Pulsa **Probar con una factura de ejemplo** (`#ejemplo-principal`). El botón
prepara el validador y valida la muestra cuando está listo. Después recoge
las medidas. Espera también al informe de `f-0006.xml` (UBL). Contrasta con
`tests/test_ejemplos.py` los dos errores `BR-CO-10` y `BR-S-08`, la nota
`FIRMA-POR-FUERA` y la ausencia de avisos. El ejemplo firmado del paso 4
se valida por separado.

```js
const t0=performance.now();
while(!document.getElementById('arranque').classList.contains('listo') && performance.now()-t0<180000){
  await new Promise(r=>setTimeout(r,200));
}
if (!document.getElementById('arranque').classList.contains('listo')) {
  throw new Error(document.getElementById('arranque-nota').textContent);
}
const r=performance.getEntriesByType('resource');
({total: document.getElementById('arranque-titulo').textContent,
  fases: [...document.querySelectorAll('#fases .hecha')].map(e=>e.textContent),
  kb: Math.round(r.reduce((a,x)=>a+(x.transferSize||0),0)/1024),
  desde_cache: r.filter(x=>x.transferSize===0).length,
  peticiones: r.length,
  // Los `data:` y `blob:` se descuentan a proposito: no son de nadie -no
  // salen del navegador- y `new URL('data:…').origin` devuelve la cadena
  // "null", que aqui se leia como un dominio ajeno.
  ajenos: [...new Set(r.map(x=>new URL(x.name).origin))]
            .filter(o=>o!==location.origin && o!=='null')})
```

**`ajenos` tiene que ser `[]`.** No es cosmética: la política de privacidad
publica una tabla medida que dice «0 dominios de terceros», y `pyodide.js`
lleva dentro la dirección del CDN como respaldo. Es exactamente lo que hay que
mirar y no suponer.

El banco trae «esta página no le pide nada a nadie», que mide lo mismo desde
dentro y en cada visita, y la suite trae `tests/test_sin_terceros.py`, que lo
mira antes de publicar. Lo de aquí sigue haciendo falta, porque es la única
medida que se hace sobre la página real con un navegador de verdad y con la
caché en el estado en que esté.

El filtro del `"null"` hace falta: una comprobación de privacidad que da la
alarma cuando no pasa nada se deja de leer, y entonces no avisa el día que
pase. Si alguna vez sale algo aquí, mira `r.filter(...)` con la URL entera
antes de dar nada por bueno **o por malo**.

Referencia medida (30 ago 2026): en frío 23 peticiones y ~9.175 KB; en caliente
1 KB con 21 de 22 de caché y «Listo en 5,31 s». Vuelto a medir en frío el
**21-09-2026**: 24 peticiones, 9.681 KB, `ajenos: []` y «Listo en 66,52 s». El
tiempo no se compara con los 5,31 s, que son de caliente: para el frío no hay
referencia de tiempo, y por eso lo que se mira aquí son las peticiones, los
bytes y los ajenos. El **22-09-2026**, con los artefactos grandes ya en caché:
24 peticiones, 1.782 KB, `ajenos: []` y «Listo en 54,42 s».

Si aparece `SinDescarga`, identifica el recurso afectado y mide su respuesta
HTTP, tamaño y tiempo. Contrasta el resultado en otra conexión o navegador
cuando sea posible. Distingue alojamiento, conexión y entorno de ejecución.
Si faltan pruebas, deja la causa sin determinar. Ejemplo para lxml

```bash
curl -sS -o /dev/null -w "%{http_code} | %{size_download} bytes | %{time_total} s | %{speed_download} B/s\n" \
  https://www.glosa-e.com/pyodide/314.0.6/lxml-6.0.2-cp314-cp314-pyemscripten_2026_0_wasm32.whl
```

Con un enlace lento pero vivo ya saltó una vez, y **era del vigilante, no del
enlace**: con la pestaña de fondo, Chrome le aprieta los tics hasta uno por
minuto. Está arreglado, y el porqué entero está en `HALLAZGOS.md`, en «El
vigilante dormido».

Si la descarga funciona, reproduce el fallo antes de atribuirlo al vigilante
o de corregirlo. El banco descrito en `HALLAZGOS.md` simula un enlace lento.

Y si lo que hace falta es seguir con el ritual sin esperar diez minutos, se
calienta la caché a mano —el wheel es `immutable`, así que una vez bajado el
arranque lo coge de ahí— y se recarga:

```js
window.__c = fetch("/pyodide/314.0.6/lxml-6.0.2-cp314-cp314-pyemscripten_2026_0_wasm32.whl")
  .then(r => r.arrayBuffer()).then(b => window.__calentado = b.byteLength);
```

## 4. Que el veredicto siga siendo el mismo

```js
const b = await (await fetch("/ejemplos/fe-0001.xml")).blob();
const d = await window.Glosa.validar([new File([b], "fe-0001.xml")]);
const inc = d.documentos.flatMap(x => x.incidencias || []);
const p = window.Glosa.paquete;
({conforme: d.conforme, alcance: !!d.alcance,
  incidencias: inc.map(i => i.codigo + " · " + i.gravedad),
  esquemas: p.esquemas, anclas: p.anclas, sellos: p.anclas_de_sellos, publicada: p.publicada})
```

Para la factura firmada `fe-0001.xml`, exige `conforme: true`, cero errores,
dos avisos y nueve notas. Compara `esquemas`, `anclas`, `anclas_de_sellos` y
`publicada` con `web/PAQUETE.json` del commit aprobado. Registra cualquier
diferencia. Contrasta los once códigos y sus gravedades con esta lista.

```
FIRMA-DEBIL · aviso
CADENA-DESCONOCIDA · aviso
BR-01 · nota
BR-14 · nota
BR-21 · nota
COPIA-SERIE · nota
COPIA-LINEA-UNIDAD · nota
COPIA-MONEDA-DEL-IVA · nota
COPIA-PAGO-MEDIO · nota
COPIA-SIN-SITIO · nota
SELLO-FALTA · nota
```

La cifra de esquemas sale de `web/PAQUETE.json` y la lista de códigos de
`tests/test_ejemplos.py`, con una diferencia que es a propósito: allí, sin las
anclas del paquete, la cadena sale `CADENA-SIN-ANCLAS`, y aquí
`CADENA-DESCONOCIDA`. Fuera de esa, **si no cuadran, la que manda es la del
repositorio**, y lo que hay que mirar es cuál de las dos se quedó atrás.

El código va al lado de la gravedad **a propósito**: con la gravedad sola, un
cambio de orden no se distingue de una incidencia que ha desaparecido. Con el
código delante, un cambio se lee de un vistazo.

**Ninguna de las nueve notas es un defecto de la factura**, y conviene saber
de dónde viene cada una, porque son tres grupos distintos:

- `BR-01`, `BR-14` y `BR-21` son **del binding de Facturae**, que entró el
  06-09-2026: los sitios donde esa sintaxis no tiene dónde escribir lo que la
  norma pide —`BT-24`, el identificador de especificación; el `BT-14`; y
  `BT-126`, el identificador de línea, que no existe, así que la regla no se
  puede comprobar y se dice—.
- Las cinco `COPIA-*` son **de la tabla de la copia fiel** (del 20 al
  22-09-2026), y son cinco cosas distintas que le pasarían a este ejemplo al
  copiarse: la **serie** —«FE» y «0001», que en la copia son un solo campo—, el
  **idioma**, que no tiene dónde ir (`COPIA-SIN-SITIO`), la **unidad** de su
  línea —el `01` de Facturae, que en la copia es `C62`—, su **medio de pago**
  —el `04`, que en la lista europea no es una transferencia sino la reversión
  de un adeudo— y la **moneda del IVA**, que el esquema obliga a escribir y la
  copia no debería llevar porque repite la de la factura.
- `SELLO-FALTA` es de siempre.

Salen como NOTA porque NOTA es la gravedad que existe aquí para decir qué se
aceptó y con qué base.

Si el número de anclas ha cambiado sin que nadie haya montado el paquete, algo
va mal.

## 5. El banco, en producción

En `/banco`, pulsa **Ejecutar las pruebas** (`#ejecutar-banco`). El botón
prepara el validador y ejecuta el banco. Espera a que vuelva a habilitarse
y comprueba el veredicto y las filas que muestra la página.

```js
const boton = document.getElementById('ejecutar-banco');
const t0 = performance.now();
while (boton.disabled && performance.now() - t0 < 180000) {
  await new Promise(r => setTimeout(r, 300));
}
if (boton.disabled) throw new Error('El banco sigue ejecutándose');
const filas = [...document.querySelectorAll('#tabla tr')];
({comprobaciones: filas.length,
  fallan: filas.filter(f => f.classList.contains('no')).length,
  veredicto: document.getElementById('veredicto').textContent})
```

Obtén el total esperado contando los decoradores `@comprobar` de
`web/prueba.py` del commit aprobado. Exige el mismo número de filas, cero
fallos y un veredicto favorable. Si el banco no termina, queda pendiente.

Si una fila falla, consulta el detalle que aparece debajo de su nombre.

**El banco corre también en la suite**, en `tests/test_banco.py`, con CPython
y los ejemplos del repositorio, así que un ejemplo roto se cae en `pytest` y no
llega hasta aquí. Eso no sustituye a esto: allí el lxml es el del sistema y
aquí es una compilación de libxml2 para WebAssembly, y medio banco existe justo
para comprobar que esa compilación trae lo que hace falta.

## 6. Comprobar la identidad y el contacto

En `/legal`, comprobar la ficha y la identificación del responsable en la
política de privacidad. Ambas deben mostrar el mismo nombre y correo.

```js
({identificacion: window.Glosa.hayIdentificacion(),
  campos: Object.keys(window.Glosa.titular).sort(),
  correo: window.Glosa.titular.correo})
```

Se espera `true`, los campos `correo`, `marca` y `nombre`, y la dirección
pública de contacto. Sin JavaScript deben seguir disponibles el nombre y el
correo. Comprobar que la portada permita validar una factura de ejemplo.

## Al terminar

Di qué salió y qué no, con los números. Si algo no cuadra, **no lo arregles sin
reproducirlo antes**: es la regla de la casa y esta comprobación existe
precisamente para que los fallos se vean, no para que se tapen.
