# Licencia y alojamiento

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [La licencia](#la-licencia)
- [La mudanza a Cloudflare](#la-mudanza-a-cloudflare)

## La licencia

**AGPL-3.0-only**, desde el 1 de septiembre de 2026. El texto entero está en
[`LICENSE`](../LICENSE) y viaja **dentro de la propia rueda**, en
`factura_e-0.1.0.dist-info/licenses/LICENSE`.

**Antes era MIT, y MIT no encajaba con lo que esto es.** Aquí no hay un
servidor que guarde el motor: la página se lo baja al navegador de quien la
abre, y lo que se baja es un `.whl` con los veinticuatro módulos **en claro**.
Es decir que el código fuente completo se entrega, sin excepción, a todo el que
visita la página. Eso no es un descuido —es la arquitectura, y es lo que hace
que la factura no salga del ordenador—, pero con MIT significaba regalar el
producto con permiso para cerrarlo.

**La AGPL no impide llevárselo. Impide llevárselo y cerrarlo.** Cualquiera
puede seguir bajando la rueda, leerla, estudiarla, modificarla y usarla; lo que
tiene que hacer si la distribuye es entregar su fuente bajo la misma licencia.
El artículo 13 añade el caso de la red, pero empieza diciendo «if you modify the
Program»: solo alcanza a las versiones modificadas que se ofrecen por red. Quien
monte un servicio web con la rueda sin tocarla no debe nada, y el uso interno no
dispara la licencia en ningún caso. Es menos de lo que suele contarse de la
AGPL, y se escribe así porque dar por cerrado lo que no lo está es justo el
fallo que este repositorio persigue.

**`only` y no `or-later`, a propósito.** Es la misma regla que con Pyodide y
lxml: las versiones se fijan y no se siguen a `latest`. Lo que se cede tiene
que estar escrito y no moverse solo, y si algún día hay licencia comercial —el
otro lado de una copyleft— los términos que se dispensan han de ser unos
concretos y conocidos.

**Lo que la AGPL no arregla, y conviene no confundir.** No hace privado nada:
el repositorio puede seguir cerrado, pero quien recibe la rueda recibe con ella
el derecho a redistribuirla. Tampoco convierte en infracción competir; solo
obliga a que quien la distribuya juegue con las mismas cartas.

Glosa y Glosa-e son marcas del titular; la licencia AGPL cubre el código, no el
nombre.

## La mudanza a Cloudflare

**Hecha el 15-11-2026**: desde ese día `www.glosa-e.com` lo sirve Cloudflare.
Vercel sigue construyendo cada push a `main` hasta el paso 8, y sirve lo mismo
a quien aún tenga en caché sus servidores de nombres.

**Medido ese día, después del paso 6:**

- `https://glosa.greedwhale.workers.dev` contra Vercel: 486 de los 487
  ficheros del manifiesto, idénticos byte a byte. El otro es la rueda, que
  lleva dentro lo mismo y solo cambia la fecha que guarda el zip al
  construirse (los wheels no son reproducibles, y por eso viajan bajo su
  huella).
- `https://www.glosa-e.com`, ya servido por Cloudflare: la comparación,
  limpia. El ápice redirige a `www` con un 308 y conserva la ruta y la
  consulta. Sin cookies y sin scripts de Cloudflare en las páginas.
- El correo de Zoho (los tres MX, SPF, DKIM y DMARC) y la verificación de
  Google, en los servidores de Cloudflare.
- Una diferencia, aceptada por el titular: la variante `.html` o con barra
  final de una página lleva a la dirección limpia con un **307** y no con el
  308 de Vercel. Lo hace `html_handling` y su documentación no deja cambiar el
  código. Pesa poco porque las canónicas, el sitemap y los enlaces internos ya
  usan la dirección limpia: solo lo nota quien llegue con un enlace viejo.
  Igualarlo pediría reglas en `_redirects`, y la documentación no dice si se
  aplican antes que `html_handling`: habría que medirlo.
- Durante la propagación, la primera comparación se cortó con `getaddrinfo
  failed`: el DNS de este equipo dejó de resolver el dominio un momento. La
  segunda salió limpia.

**Lo que se escapó, visto el 19-11-2026.** Search Console avisó de páginas
nuevas en 404 y duplicadas sin canónica. Medido contra Vercel, que sigue
sirviendo lo mismo: la forma `.html` y la de barra final de una dirección
antigua con redirección (`/tesis.html`, `/codigo-BR-AE-1/`) llevaban en Vercel
a la página nueva y en Cloudflare daban 404 (las 141, con `.html` y con barra), y
`http://` servía cada página con un 200 en vez de llevar a `https://`. La
comparación salió limpia el 15-11 porque no miraba ninguna de las dos cosas.
Desde el 19-11 `_redirects` lleva las tres formas de cada redirección, y la
comparación sigue las cadenas de las tres y prueba `http://`. Lo de `http://`
no se arregla con ficheros: es "Usar siempre HTTPS" en SSL/TLS de la zona, un
clic del titular. El detalle, en HALLAZGOS.

**Por qué.** El plan gratuito de Vercel es solo para uso personal y no
comercial. Las condiciones de Cloudflare (Self-Serve Subscription Agreement,
releídas ese día) no ponen esa condición; solo prohíben recoger datos de
tarjeta en una propiedad gratuita. Va a Workers con ficheros estáticos y no a
Pages porque la documentación de Pages dice, ese mismo día, que los proyectos
nuevos empiecen en Workers.

**Lo que se comprobó antes, en la documentación de Cloudflare del 15-11-2026:**

| Qué | Plan gratuito | El sitio, medido |
|---|---|---|
| Ficheros por versión | 20.000 | 488 |
| Tamaño por fichero | 25 MiB | el mayor, `pyodide.asm.wasm`, 9,6 MB |
| Reglas de cabeceras | 100 | 13 |
| Redirecciones fijas | 2.000 | 141 (423 líneas desde el 19-11, con sus formas `.html` y con barra) |
| Peticiones a ficheros | gratis y sin límite | sin script, todas lo son |
| Construcción | Python a elegir con `PYTHON_VERSION` | el de la suite, 3.14.6 |

**Cómo está hecho, y por qué así.** Las reglas del alojamiento se siguen
escribiendo una vez, en `vercel.json`. `--sitio` las traduce a `_headers` y
`_redirects`, que es lo que lee Cloudflare, y se niega a montar
(`AlojamientoQueNoSeTraduce`) si una no se sabe traducir. Cloudflare construye
con `herramientas/construir.py`, que corre la orden de `vercel.json` y se niega
si el Python no es el de la suite. `wrangler.jsonc` dice qué carpeta se publica
y cómo se tratan las direcciones; `package.json` solo fija la versión de
wrangler. Lo que no es traducción literal, y por qué, está en
`validador/alojamiento.py`: el `no-transform`, que impide que Cloudflare
reescriba los correos de las páginas.

**La prueba que vale** es `herramientas/comparar_alojamiento.py`: baja los 488
ficheros y los compara con las huellas de `rueda.json`, y mira la caché de cada
regla, las cabeceras de seguridad, las 141 redirecciones (desde el 19-11, con sus formas `.html` y con barra, y `http://`), las direcciones
limpias, el 404, las mayúsculas, las cookies y los scripts ajenos. Contra
producción en Vercel, el 15-11-2026: limpio, en 3 min 50 s.

**Los pasos, en orden.** Los marcados *(titular)* son clics en paneles con su
sesión; ninguno pide pasar una clave a nadie.

1. *(titular)* Crear la cuenta de Cloudflare, plan gratuito.
2. *(titular)* En **Workers & Pages → Create → Import a repository**, conectar
   GitHub y elegir `greedwhale/glosa-e`, rama `main`. Nombre del Worker:
   **`glosa`** (si no, el despliegue se niega). Orden de construcción:
   `python3 herramientas/construir.py`. Orden de despliegue: la que trae,
   `npx wrangler deploy`. Variable de construcción: `PYTHON_VERSION` =
   `3.14.6`.
3. Cuando la primera construcción acabe, comparar la dirección de prueba que da
   (`https://glosa.<cuenta>.workers.dev`):
   `./.venv/Scripts/python.exe -m herramientas.comparar_alojamiento https://glosa.<cuenta>.workers.dev`.
   **Si no sale limpio, no se sigue.**
4. *(titular)* **Add a site** con `glosa-e.com`, plan gratuito. Antes de
   aceptar, comprobar que la lista de registros que encuentra lleva los del
   correo, o el correo deja de llegar el día del paso 6: los tres MX de Zoho
   (`mx.zoho.com` 10, `mx2.zoho.com` 20, `mx3.zoho.com` 50), el TXT de SPF
   (`v=spf1 include:zohomail.com ~all`), el DKIM de `zmail._domainkey`, el de
   `_dmarc`, y el TXT de verificación de Google. Leídos del DNS el 15-11-2026.
5. *(titular)* En el Worker, **Settings → Domains & Routes → Add → Custom
   domain**: `www.glosa-e.com`. Para el ápice, una **Redirect Rule** de la
   plantilla *Redirect from root to WWW* con código **308** y la ruta y la
   consulta conservadas, que es lo que hace hoy Vercel. En **Security**, dejar
   apagado *Bot Fight Mode*: pone la cookie `__cf_bm`, y la política de
   privacidad dice que no hay cookies.
6. *(titular)* En Vercel, **Domains → glosa-e.com → Nameservers**, poner los dos
   que da Cloudflare. Desde aquí, lo que se sirva lo sirve Cloudflare.
7. Comparar otra vez, ahora contra `https://www.glosa-e.com`. Y el mismo día:
   cambiar el proveedor de alojamiento en `web/legal.html` (hoy dice Vercel
   Inc.), y en esta referencia, CLAUDE.md y la habilidad `comprobar-produccion`.
8. Unos días después, con todo limpio, quitar el proyecto de Vercel. El dominio
   sigue registrado allí: solo cambian sus servidores de nombres.

[Volver al índice técnico](../REFERENCIA.md)
