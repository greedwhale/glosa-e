# Navegador, recursos y montaje

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [Sin servidor: el validador dentro del navegador](#sin-servidor-el-validador-dentro-del-navegador)
- [Lo que la página se lleva puesto](#lo-que-la-página-se-lleva-puesto)
- [La bitácora, y por qué se genera](#la-bitácora-y-por-qué-se-genera)

## Sin servidor: el validador dentro del navegador

Las primeras pruebas del banco de `web/` explican la elección de Pyodide.
Pyodide compila Python a WebAssembly y lxml está entre los paquetes portados,
así que el validador entero corre dentro del navegador de quien mira la
factura. **El fichero no se sube a ningún sitio**, lo que ahorra a la vez un
servidor que mantener y la custodia de datos fiscales ajenos.

La duda real no era si arrancaba Python, sino si esa compilación de lxml traía
soporte de esquemas XSD: libxml2 se puede compilar sin él, y `esquema.py`
entero depende de `etree.XMLSchema`. Lo trae.

En aquella medición, las treinta y siete comprobaciones de `web/prueba.py` dieron el mismo resultado
que en Python nativo —mismos códigos, mismos importes— pese a que ahí libxml2
es 2.9.10 y en local 2.11.9. Veintisiete son críticas: dos de curva elíptica, tres
de la lista de confianza y tres de sellos de tiempo: que se verifique y se monte allí, y que una lista manipulada no
monte nada. Esa parte depende de la canonicalización, que es lo más frágil de
esa compilación. Medido: 42 s el primer arranque, 4,8 s con la caché caliente,
10 ms por factura, y un lote de 200 en 2 segundos. Con facturas de la
solución pública, medido el 20-10-2026 de principio a fin con el informe
pintado: 200 en 2,7 s, 1.000 en 10,7 s y 3.000 en 31,4 s, con la página
contestando mientras tanto (el detalle, en `web/LEEME.md`).

Para reproducir la prueba, sigue las [instrucciones del banco](../web/LEEME.md#cómo-ejecutarla).
El servidor local debe exponer únicamente el sitio montado.

## Lo que la página se lleva puesto

El validador comprueba tres cosas —la forma, el contenido y la firma— pero dos
de las tres necesitan ficheros que no están en el código: los esquemas XSD, que
son de sus organismos, y las anclas de confianza, que salen de la lista del
Estado. Quien usa la consola se los instala. **Quien entra en una página no se
instala nada**, así que o viajan con la página o esa página comprueba una de
las tres y tiene que decirlo.

Ahora viajan. `python -m validador --empaquetar` arma un ZIP con las tres
carpetas dentro y un resumen al lado; el navegador lo baja de una vez y lo
descomprime en su disco virtual, y el validador las encuentra por las mismas
variables de entorno que usa fuera. Son **1,19 MB** —8,26 MB de ficheros, que
comprimen bien— al lado de los 14,7 MB de Pyodide.

Creció 0,25 MB el 11-09-2026, al entrar los 18 esquemas de UBL 2.5. Es lo que
cuesta poder comprobar la forma del único formato que la solución pública
admite, y se paga una vez por visita.

```
Escrito web/paquete.zip (1.19 MB)
  SHA-256  858f36e257e4b922831e59a5771e0dd99244d70c7014a68a36adfccc58af4050

  esquemas XSD          43
  anclas de firma       268
  anclas de sellado     121

  de la lista de confianza de ES, publicada por MINISTERIO DE ASUNTOS
  ECONOMICOS Y TRANSFORMACION DIGITAL el 06-08-2026
  montadas el 27-08-2026, la lista se renueva el 02-02-2027
```

Las carpetas de las que sale no se versionan; el zip sí, desde que la página se
publica. Estuvo fuera mientras se servía en local, donde cada uno armaba el
suyo. Al publicarla dejó de tener sentido: el sitio se construye desde este
repositorio, y sin el zip comprobaría el contenido y nada más.

La razón de no versionar anclas —**quien controle ese fichero controla en quién
cree el validador**— no se va por dejarlo fuera del repositorio: publicar la
página las reparte igual, a más gente y sin que nadie las mire. Lo que hace
falta es poder contrastarlas, y para eso está el SHA-256 de arriba, que va en
`PAQUETE.json` dentro del zip y fuera, y sale en la página.

**Y esa huella tiene que poder rehacerla otro**, o dice bastante menos de lo
que aquí estaba escrito: sin reproducibilidad solo prueba que la descarga
llegó entera, no que el paquete sea el de estas carpetas. No la daba. Armar
dos veces las mismas carpetas producía dos ficheros distintos, y la diferencia
está medida hasta el fondo: de las 436 entradas del zip, las 436 con el
contenido idéntico byte a byte y **una sola** con la fecha cambiada, la del
`PAQUETE.json` de dentro, a la que `writestr` le ponía la hora del reloj. Hoy
lleva la fecha del día en que se arma —que ya es un dato del propio paquete— y
dos vueltas dan el mismo fichero. La prueba mueve el reloj una hora entre las
dos, porque sin moverlo pasaba con el fallo dentro.

Hay que rehacerlo cada vez que se renueve la lista de confianza, unos seis
meses. Si se olvida, lo dice el propio validador: `ANCLAS-SIN-RENOVAR` sale en
cada informe y en el recuadro de la página.

### Y lo demás que viaja, que hasta el 20-09-2026 no lo miraba nadie

El zip se contrasta con su SHA-256 desde el 06-09-2026. Lo que viaja al lado
—el intérprete, la rueda del validador, las diez facturas de ejemplo y el
fichero de comprobaciones del banco— no se contrastaba con nada, y son bastante
más de 15 MB corriendo dentro del navegador de un desconocido.

**El intérprete.** `--traer-pyodide` dejaba un `HUELLAS.txt` al lado de lo
bajado. Parecía lo mismo y no lo es: se calcula de lo que llega, vive dentro de
`vendor/`, que no se versiona, y por lo tanto no viaja. Era un recibo —«esto
llegó»— haciéndose pasar por un contrato —«esto tenía que llegar»—. La
diferencia se ve en lo que permite: un día que el CDN sirviera otra cosa, la
construcción la bajaría, la apuntaría como buena y la publicaría. Y como
reutilizaba lo que ya estuviera en la carpeta sin mirarlo, una descarga cortada
de ayer se apuntaba hoy como buena.

Ahora las seis huellas están escritas en `validador/paquete.py`, versionadas, y
lo que no cuadra no se baja, no se monta y no se publica. Contrastadas dos
veces contra el CDN, con tres semanas de diferencia —30-08-2026 y
20-09-2026—, byte a byte iguales las seis. Subir de versión pasa a ser lo que
es: cambiar el intérprete que corre en el ordenador de otro, y se hace a mano.

**Lo que se baja al abrir la página.** `rueda.json` lleva la huella de cada
fichero desde que existe, y solo servía para que el navegador no sirviera una
copia vieja: iban detrás de la dirección, en el `?v=`, y **no las miraba
nadie**. Medido: con un byte de más en la rueda, la página arrancaba y ponía
«Listo». Ahora se comparan, y provocado sale así:

```
El validador (factura_e-0.1.0-py3-none-any.whl) no es lo que la pagina dice
traer: rueda.json publica e05dcb664e11... y lo que ha llegado resume
9419bf446c0a... . No se usa.
```

Lo mismo con un ejemplo cambiado y con `prueba.py`, que es el que más importa:
un fichero de comprobaciones servido de una caché vieja corre las pruebas de
ayer contra el código de hoy y sale todo verde. Ya pasó.

Esto **no es una frontera de seguridad** y no se va a decir que lo sea: el
manifiesto y los ficheros salen del mismo sitio, y quien pudiera cambiar uno
cambiaría el otro. Lo que caza es el fallo de esta casa —algo servido de una
caché haciéndose pasar por lo de hoy— y su pariente, la descarga a medias, que
no da ningún error: deja el fichero corto y sigue.

Queda una grieta, y se dice porque está medida: la rueda se baja dos veces. Lo
ideal sería bajarla una y darle los bytes a `loadPackage`, pero solo acepta una
dirección y la pide él. `emfs:`, que sirve para instalar desde el disco virtual
del navegador, lo bloquea la propia política de contenido de la página
—`connect-src 'self'` no admite ese esquema— y **no falla**: `loadPackage`
escribe un aviso en la consola y devuelve tan contento; lo cazó el `pyimport`
que ya estaba puesto detrás por esto mismo. Así que se mira la copia que se
baja y se instala la que pide él, que en el sitio publicado sale de la caché.

### Dos cosas que el paquete se niega a hacer

No empaqueta anclas **sin manifiesto**, porque un conjunto que no dice de dónde
viene es justo lo que habíamos quedado en no repartir: quien lo recibe estaría
creyendo a unas autoridades que nadie le ha dicho cuáles son.

Y no empaqueta anclas **cuya lista debía haberse renovado**. Esta es la que
importa y la que no era evidente.

### Un conjunto de anclas no caduca; la lista de la que salió, sí

Los certificados de dentro valen veinte o treinta años. Lo que vale seis meses
es la lista de **quién sigue estando autorizado**, que es otra cosa. A una
autoridad a la que el Estado le retire la cualificación en enero se le sigue
creyendo en un conjunto montado en agosto: su certificado está en vigor, la
cadena llega, y no hay nada en el documento que lo delate.

Que la lista estuviera vencida se comprobaba **solo al montarla**. Después no
se volvía a mirar nunca. Mientras las anclas se las instala quien valida eso
casi se nota, porque las montó él; en cuanto un conjunto viaja con una
herramienta, quien la usa no eligió nada y no tiene forma de enterarse.

Así que ahora se mira en tres sitios, y los tres hacen falta:

- Al **empaquetar**, negándose, porque quien arma el paquete es quien puede
  arreglarlo con una orden.
- En **cada informe**, como aviso —no como error: la firma es la que dice ser,
  lo que no se puede afirmar es que la autoridad siga cualificada hoy—.
- En **la página**, en un recuadro que dice qué trae, de qué lista sale, de
  cuándo es y cuándo toca renovarla.

Y cuando el paquete no está, el recuadro dice lo que deja de mirarse:

```
Esquemas XSD              no están
Anclas de confianza       no están
Entonces no se comprueba  la forma ni de quién es el certificado
Para arreglarlo           python -m validador --empaquetar
```

El informe de cada factura dice además que las anclas **vienen con la página**.
Que salgan de la lista del Estado es verdad y no es suficiente: lo que quien
valida aquí no puede saber es que no las ha elegido él.

### Y el agujero que apareció al no tener red

Con el paquete puesto, la primera factura Facturae que pasó por el navegador
contestó esto:

```
[XSD-ESQUEMA-ROTO] No se ha comprobado la forma: el esquema que le toca a este
documento está ahí pero no se puede leer. Suele ser una descarga a medias;
vuelve a bajarlo.
```

El fichero estaba entero. Lo que pasa es que los cinco XSD de Facturae importan
la firma XMLDSig **por dirección web**, en su tercera línea:

```xml
<xs:import namespace="http://www.w3.org/2000/09/xmldsig#"
  schemaLocation="http://www.w3.org/TR/xmldsig-core/xmldsig-core-schema.xsd"/>
```

El parser de `formato.py` lleva `no_network=True` desde el principio, con un
comentario que dice que un fichero de fuera no debe poder hacer peticiones
salientes. Eso vale para **leer el documento**. Compilar un esquema lo hace
libxml2 por su cuenta y se saltaba el parser: comprobar la forma de una factura
del formato nacional se bajaba un fichero de w3.org **cada vez**, y eso no
estaba escrito en ninguna parte.

No se veía porque funcionaba. Se ve donde no hay red. Confirmado aquí fuera
apuntando el proxy a un puerto muerto:

```
con proxy muerto -> FALLA: The QName value 'Signature' does not resolve
                    to a(n) element declaration., line 35
```

Los cinco de Facturae fallan; UBL y CII no, porque sus importaciones son
relativas. Ahora se resuelve con la copia de XMLDSig que trae el paquete de UBL
—mismo `targetNamespace`, mismo `Signature`—, sin bajar nada nuevo, y el
resolvedor **se niega** a ir a buscar cualquier otra dirección de fuera en vez
de dejar que libxml2 la baje. Cuando no hay copia local se dice la causa de
verdad, en vez de mandar a rebajar un fichero que está perfectamente.

La comprobación que lo prueba solo puede hacerse en el navegador, que es el
único sitio donde «sin red» no es una opción sino un hecho.

## La bitácora, y por qué se genera

`www.glosa-e.com/bitacora.html`. Es donde se publica lo que este proyecto mide
—hallazgos sobre facturas y normas reales— para quien no va a abrir un
repositorio de GitHub a leer `HALLAZGOS.md`.

Se escribe **solo el artículo**, en `web/bitacora/<nombre>.html`, y el armazón
—cabecera, menú, pie, aviso legal— se lo pone `bitacora.html`, que es la
plantilla. La razón es la de siempre en esta casa: el menú es el mismo letra
por letra en las seis páginas y hay una prueba que se niega a dejarlo
diverger. Si cada entrada fuera una página entera, publicar la sexta sería
copiar el menú por sexta vez y el día que cambie el aviso legal habría que
acordarse de siete sitios. Aquí no hay nada que recordar: las entradas lo
llevan por construcción.

Cada artículo se monta al lado de la plantilla, como `bitacora-<nombre>.html`
y no dentro de una carpeta. Es más feo en la barra de direcciones y es a
propósito: la cabecera compartida enlaza `./glosa.css` y el sello de la huella
busca esa línea letra por letra, así que una entrada un nivel más abajo
obligaría a reescribir rutas a `../`. Esa reescritura **no da error cuando se
hace mal** —la página sale, y sale sin estilo—, y este repositorio ya ha tenido
cuatro veces el mismo fallo con otro disfraz.

### El guardián: fecha y fuente

`SinEntrada`, y no se monta el sitio. Una entrada tiene que declarar
`data-fecha` en forma ISO, `data-titulo`, `data-entradilla` y un
`<footer class="fuentes">` con al menos un enlace.

Las dos que importan son la primera y la última, y las dos por el mismo
motivo: **no se notan en la página publicada**. Sale bien, se lee bien, y no
hay forma de saber de cuándo es la medida ni de dónde salió. Una entrada sin
fecha no es una medida, es una opinión con tipografía; una sin fuente le pide
al lector que se fíe, que es justo lo que esta herramienta dice no hacer.

Las siete negativas están provocadas en `tests/test_bitacora.py`, cada una
rompiendo una entrada por un sitio distinto, y ninguna escribe sobre `web/`.

[Volver al índice técnico](../REFERENCIA.md)
