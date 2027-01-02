# Factura-e

Glosa-e es un validador y recurso explicativo de factura electrónica orientado
a Europa. Distingue las reglas europeas, nacionales y de cada perfil. Describe
solo la cobertura implementada y verificada para cada formato y país.
Funciona en consola y en el navegador mediante Pyodide.

El detalle está en cinco documentos y este fichero no los repite:

| Dónde | Qué hay |
|---|---|
| `README.md` | presentación, instalación y ejemplo reproducible |
| `REFERENCIA.md` | índice de reglas, fuentes y decisiones técnicas en `docs/` |
| `HALLAZGOS.md` | los fallos encontrados, cómo se reprodujeron y qué los cerró |
| `MARCA.md` | el nombre, qué promete y qué no puede prometer nunca |
| `web/LEEME.md` | el validador dentro del navegador, y lo medido |

---

## Lo que no se toca

- Limita el trabajo a este repositorio y a sus worktrees abiertos para la tarea.
  Respeta los proyectos vecinos y los archivos ajenos al encargo.
- Mantén fuera de Git `anclas/`, `anclas-*/`, `revocaciones/` y `listas/`
  (material de confianza que caduca), `muestras/`, `MuestrasFE/` y `Pfactura3/`
  (facturas de terceros), y `vendor/` y `sitio/` (ficheros generados).
- `informes/` contiene material privado y queda fuera de Git. Para propuestas
  comerciales, usa el contexto que el titular haya facilitado para la tarea.
- La excepción es `web/paquete.zip` y `web/PAQUETE.json`. Se versionan con su
  SHA-256 publicado para poder montar el sitio con los recursos empaquetados.
- La autenticación de GitHub, Vercel y Cloudflare corresponde al titular.
  Nunca pidas, copies ni manejes tokens, contraseñas o claves. La cadena de
  IndexNow en `paquete.CLAVE_DE_INDEXNOW` es pública por diseño del protocolo.

## Cómo se trabaja aquí

Usa el castellano como idioma principal en el código, la documentación y los
commits. Sigue las convenciones del módulo. Conserva los identificadores y
términos originales de estándares, formatos, protocolos y bibliotecas cuando
traducirlos reduzca la precisión o la interoperabilidad.

Comenta las decisiones, las excepciones normativas y lo que no resulte evidente
en el código. Enlaza la explicación completa si ya está documentada.

Respalda las afirmaciones técnicas con evidencia reproducible. Para rendimiento
y red, aporta mediciones. Para comportamiento, muestra una prueba o un resultado
observable. Indica qué quedó sin verificar.

Reproduce los fallos y añade una prueba de regresión cuando corresponda.
Si la reproducción depende de un recurso inaccesible, documenta el límite,
verifica lo que puedas y continúa con las tareas independientes. Mantén las
pruebas negativas obligatorias, como comprobar el rechazo del montaje sin
el `.wasm` o la detección de una rueda ausente.

**Negarse vale más que acordarse.** Cuando algo puede romperse en silencio, la
solución es que **no se pueda montar** sin enterarse: `SinRueda`, `SinPagina`,
`SinPyodide`, `RuedaVieja` —el `.whl` de `dist/` comparado con el paquete
byte a byte **y también por su licencia**, porque `--sitio` no lo construye—,
`PyodideQueNoCuadra` —lo que se baja contra las huellas fijadas en
`HUELLAS_DE_PYODIDE`— y la negativa cuando `glosa.js` y `paquete.py` declaran
versiones distintas de Pyodide. Es el patrón de este proyecto; úsalo antes que
un comentario que pida memoria.

Todas cuelgan de **`paquete.NoSeMonta`**, y `__main__` caza esa clase, no una
lista escrita a mano: la lista ya se quedó atrás una vez (en HALLAZGOS). Una
negativa nueva hereda de `NoSeMonta` y ya está cazada; hay prueba que recorre
el módulo y no deja ninguna suelta. Las de `--empaquetar` (`SinManifiesto`,
`SinRenovar` y `EsquemaQueNoCompila`, que compila todos los esquemas de
entrada) cuelgan de la otra raíz, **`paquete.NoSeEmpaqueta`**, por lo mismo.

**El código es AGPL-3.0-only.** Desde el 01-09-2026; antes era MIT. El motor
entero viaja al navegador de quien abre la página, en claro, dentro del `.whl`:
con MIT eso era regalar el producto con permiso para cerrarlo. La AGPL no
impide llevárselo, impide cerrarlo —artículo 13, el caso del servicio web—. Va
en tres sitios que tienen que decir lo mismo, y hay guardián para cada salto:
`pyproject.toml`, el fichero `LICENSE`, y el `dist-info` de la rueda. El porqué
entero está en [Licencia y alojamiento](docs/despliegue.md).

**Las versiones se fijan y no se siguen a `latest`.** Lo que se prueba es una
combinación concreta; si se mueve sola, el día que algo se rompa no se sabrá
qué cambió. Son dos juegos distintos y conviene no confundirlos:

| Dónde | Qué | Escrito en |
|---|---|---|
| en el navegador | Pyodide 314.0.6 y su lxml 6.0.2 | `paquete.py` y `glosa.js`, que tienen que decir lo mismo |
| en lo que construye | lxml 6.1.2, Pillow 12.3.0 (pinta las tarjetas sociales), setuptools 84.0.0 | `vercel.json`, `requisitos-pruebas.txt` y `[build-system]` |
| en Cloudflare, desde el 15-11-2026 | wrangler 4.155.0, Python 3.14.6 | `package.json`; el Python lo exige `herramientas/construir.py` contra el del flujo de GitHub |

setuptools va en `pyproject.toml` y no en la orden de Vercel porque `pip wheel`
construye en un entorno aislado y se trae el que diga `requires`. Y los seis
ficheros de Pyodide llevan su SHA-256 fijado en `HUELLAS_DE_PYODIDE`:
`HUELLAS.txt` no valía para esto —se calcula de lo que se baja y vive en
`vendor/`, que no se versiona—.

**No prometer de más.** Es la tesis del producto y la razón del nombre —una
glosa explica, no certifica—. Ni el informe, ni la página, ni la política de
privacidad afirman nada que no se haya comprobado. Las tres gravedades son
`ERROR`, `AVISO` y `NOTA`, y NOTA existe para decir *qué se aceptó y con qué
base*.

## El fallo que se repite

Consulta en `HALLAZGOS.md` los antecedentes de caché al modificar recursos web.
Las tarjetas sociales se identifican por la huella de sus píxeles para que
`?v=` coincida entre montajes y `--avisar-indexnow` detecte los cambios reales.

Ante cualquier cosa que se sirva al navegador, la pregunta es *cómo se entera
de que cambió*. La respuesta de este repositorio es la huella del contenido:
`?v=<sha256[:8]>` para lo normal, y **en la ruta** cuando quien la consume no
admite query (`dist/<huella>/x.whl`, porque `loadPackage` rechaza cualquier cosa
detrás del `.whl`).

## Ganchos de Git y de Codex

### Gancho de Git y CI

El repositorio incluye `.githooks/pre-push` y `.githooks/antes-de-empujar.py`.
Activa el gancho en cada clon con `git config core.hooksPath .githooks`.
Cuando un push va a actualizar una rama, el gancho exige que se empuje `HEAD`
desde un árbol limpio. Cancela el push si la suite falla, si su ejecución
no arranca o si supera el plazo. La misma comprobación se aplica en un
`git push --dry-run` que actualizaría una rama.

En Windows, el gancho ejecuta la suite con la `.venv` de la copia principal.
Usa `git rev-parse --git-common-dir` para localizarla en un worktree y ejecuta
las pruebas desde el checkout que se empuja.

[El flujo de GitHub Actions](.github/workflows/pruebas.yml) ejecuta `suite` en
Linux para cada push y pull request. `tests/test_pruebas_en_github.py` vigila
que ejecute la suite completa con el Python y las dependencias del flujo.

### Hooks locales de Codex

En la configuración local del titular se registran tres scripts personales
en `$CODEX_HOME/hooks.json`. En Windows, la ruta por defecto es
`%USERPROFILE%\.codex\hooks.json`. Los scripts viven en la subcarpeta `hooks`
de ese directorio. Codex pide revisar las entradas y marcarlas como confiables
en **Ajustes → Hooks** o con `/hooks` en la terminal.

| Script | Evento | Qué hace en la configuración actual |
|---|---|---|
| `guardian-de-rutas.py` | `PreToolUse` para `apply_patch`, `Write`, `Edit` y `NotebookEdit` | Resuelve las rutas de cada edición. Solo admite la copia principal y los worktrees de Factura-e reconocidos por Git. Bloquea las ediciones directas de material de confianza, muestras, `vendor/` y `sitio/`. |
| `antes-de-empujar.py` | `PreToolUse` para `Bash` y `PowerShell` | En las órdenes de Git que reconoce para Factura-e, bloquea los intentos de omitir el `pre-push`, desactivar su configuración o empujar sin el gancho configurado. Reconoce los worktrees por el directorio común de Git. |
| `guardian-de-memoria.py` | `PreToolUse` para `Write`, `Edit` y `apply_patch`, y `Stop` | Avisa antes de editar las notas de memoria seleccionadas o `informes/LEEME.md`. Al terminar un turno en la copia principal, recuerda anotar decisiones y pendientes. Sus avisos son informativos. |

Para admitir un worktree externo, el guardián de rutas comprueba que esté
registrado en Git y que comparta el directorio común con la copia principal.
Aplica las mismas exclusiones a la ruta solicitada y a su destino resuelto.
El sandbox de Codex controla las escrituras de shell.

Los scripts personales y su registro se instalan por usuario. El formato
del registro y la revisión de confianza se explican en la
[documentación de hooks de Codex](https://learn.chatgpt.com/docs/hooks).

### Cómo comprobar los ganchos

Usa un repositorio desnudo temporal como remoto y una rama de prueba. El
`pre-push` de Git debe rechazar un árbol con cambios sin commit, ejecutar la
suite desde un worktree limpio y dejar en el remoto el SHA probado. Desde
Codex, comprueba el rechazo de `--no-verify` contra ese mismo remoto y prueba
los avisos de memoria con una nota desechable.

### Publicación

Un push a `main` despliega a producción. La política de publicación exige
que `suite` de GitHub Actions pase para ese SHA y excluye los pushes forzados
y el borrado de `main`. Primero empuja `HEAD` a una rama con
`git push origin HEAD:refs/heads/<rama>`. Tras pasar `suite`, publica ese mismo
commit con `git push origin HEAD:main`.

## Detalles operativos

- **Trabaja desde la raíz del checkout.** Usa rutas relativas al repositorio
  en los enlaces de Markdown, por ejemplo `web/legal.html`.
- **Usa el entorno virtual del proyecto.** Desde la copia principal en Windows
  puedes ejecutar la suite o acotar la comprobación al módulo que estés tocando.

  ```powershell
  ./.venv/Scripts/python.exe -m pytest -q
  ./.venv/Scripts/python.exe -m pytest -q tests/test_ganchos.py
  ```

  En un worktree, usa la ruta al Python de la copia principal y ejecuta pytest
  desde el worktree para comprobar su código.
  Ejecuta las comprobaciones locales pertinentes dentro del alcance autorizado.
  Si una queda bloqueada, completa las independientes e indica qué resultado
  sigue pendiente y por qué.
- **Si vas a ejecutar un parche como script, guárdalo en un fichero del
  checkout.** Así puedes revisar su contenido y conservar saltos de línea y
  barras. Para editar directamente con Codex, usa `apply_patch`.
- **Vincula los servidores de desarrollo a `127.0.0.1`.** Los dos de
  `.claude/launch.json` ya usan esa dirección. Al lanzar un servidor HTTP a
  mano, indica `--bind 127.0.0.1` y sirve solo el directorio que necesites.
- **El sitio se monta, no se sube el repositorio**:
  ```
  ./.venv/Scripts/python.exe -m validador --traer-pyodide   # una vez
  ./.venv/Scripts/python.exe -m validador --sitio sitio
  ```
  En local se monta **sin** el paquete de esquemas y anclas si no está: se
  avisa por pantalla y se sale con 0, que es lo que hace falta para probar sin
  armar las anclas. **El despliegue pasa `--exigir-paquete`** y entonces se
  niega: el alojamiento solo mira el código de salida, así que un aviso perfecto y un
  `return 0` publicaban igual un validador que no comprueba ni la forma ni de
  quién es la firma.
- **La bitácora se escribe en `web/bitacora/`**, un fichero por artículo y
  solo el artículo: el armazón se lo pone `bitacora.html` al montar. Sin
  `data-fecha`, `data-titulo`, `data-entradilla` y un pie de fuentes con un
  enlace, **el sitio no se monta**. Lo que se publique ahí no lleva datos de
  terceros ni nada que perjudique el negocio: recuentos agregados, nunca un
  nombre, un NIF ni un GLN.
- **Producción se sirve en `www.glosa-e.com`.** Cloudflare construye el sitio
  con `herramientas/construir.py`. [Licencia y alojamiento](docs/despliegue.md) recoge el procedimiento de
  despliegue y las comprobaciones del alojamiento.
- **Las reglas del alojamiento se escriben solo en `vercel.json`**: `--sitio`
  las traduce a `_headers` y `_redirects` y se niega si no sabe. Ningún
  alojamiento se da por bueno sin `herramientas/comparar_alojamiento.py`
  limpio contra él. Lo medido en la mudanza, y la única diferencia aceptada
  (307 y no 308 para las variantes `.html`), en [la mudanza a Cloudflare](docs/despliegue.md#la-mudanza-a-cloudflare).
- **Después de publicar, se avisa a Bing** con
  `./.venv/Scripts/python.exe -m validador --avisar-indexnow`, con `sitio/`
  montado desde el commit de `main`. Solo manda las páginas que cambiaron
  desde el último aviso, y se niega con código 2 si producción no sirve lo
  montado. No va en la construcción del alojamiento porque esa corre antes de que el
  despliegue esté en el aire. Registra fecha, commit, número de URL notificadas
  y resultado (envío aceptado, sin cambios, pendiente o error). Si se desconoce
  el recuento, indícalo. Un envío aceptado no acredita la indexación.
- **El repositorio público es `greedwhale/glosa-e`.** Usa tu identidad de Git
  para tus contribuciones. Para los commits por encargo del titular, conserva
  la identidad Git que este haya autorizado y omite las líneas de coautoría.

## Ficha pública del titular

La ficha `TITULAR` de `web/glosa.js` contiene únicamente el nombre de la
persona responsable, la marca y el correo. `hayIdentificacion()` comprueba
el nombre y el correo. El aviso legal y la política de privacidad usan
el mismo contacto. Comprueba también que sea accesible sin JavaScript.
Las pruebas de esta ficha están en `tests/test_documentacion.py`.
