# España · Plazos, código único y cuentas de cobro

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

- [Lo que la norma exige (verificado)](#lo-que-la-norma-exige-verificado)
- [El código único de factura](#el-código-único-de-factura)
- [Las cuentas de cobro: el mismo emisor, otra cuenta](#las-cuentas-de-cobro-el-mismo-emisor-otra-cuenta)

## Lo que la norma exige (verificado)

Del RD 238/2026, de 25 de marzo:

- **Formatos estructurados admitidos**: Facturae, UBL, EDIFACT o CII.
- **Formato de referencia**: la norma europea **EN 16931**.
- **Sintaxis de referencia de la solución pública**: **UBL**.
- **Código único por factura**: combina NIF del emisor, número y serie, y fecha
  de expedición.
- **Estados de factura**: el destinatario debe comunicar al emisor, en un
  máximo de **4 días hábiles** (excluidos sábados, domingos y festivos
  nacionales): la aceptación o el rechazo comercial, y el pago efectivo
  completo con su fecha.
- **El silencio equivale a aceptación**: la ausencia de rechazo expreso se
  entiende como aceptación de la factura.
- **Estados opcionales**: pago parcial, cesión a terceros, aceptación o rechazo
  parcial. No afectan al cómputo del plazo legal de pago.
- **Prórroga para informar estados** (disposición transitoria tercera): son las
  **personas físicas y las entidades en régimen de atribución de rentas** en el
  IRPF cuyo volumen de operaciones no haya excedido de 8 millones las que
  tienen doce meses adicionales para los artículos 10 y 12. Hasta esa fecha
  informar estados es voluntario. El umbral de ocho millones **solo** aparece
  en las disposiciones transitorias segunda y tercera: no gradúa el acceso a la
  solución pública, que no tiene umbral.
- **Solución pública gratuita**: la desarrolla y gestiona la AEAT (art. 11.1) y
  **no está limitada por volumen de facturación**: el artículo 11 no pone
  ningún umbral. Lo que sí impone es la **sintaxis**: quien la use «deberá
  emplear la sintaxis UBL» (art. 11.2). Es decir que la vía gratuita **no
  admite Facturae ni EDIFACT**, y quien emita en esos formatos tiene que
  transformar antes.
- **Transformar entre las cuatro sintaxis es obligación legal de las
  plataformas privadas** (art. 7.2): «deberán tener capacidad de transformar el
  mensaje de factura entre todos los formatos admitidos garantizando la
  preservación de la autenticidad de su origen y la integridad de su
  contenido». Y cuando el emisor y el destinatario usan plataformas distintas,
  la transformación **recae en la del emisor y ocurre antes de la firma**
  (art. 7.4).
- **El PDF de acompañamiento, el primer año** (disposición transitoria
  segunda): quien supere los 8 millones deberá acompañar cada factura
  electrónica de un PDF legible durante los doce meses siguientes a que el
  decreto le sea aplicable, salvo que el destinatario acepte expresamente
  recibirla en su formato original. Ese PDF **no** se remite a la solución
  pública.

## ⚠️ Corrección importante sobre las fechas

**Desde el 06-10-2026 las fechas están fijadas, y el plazo ya corre.** Hasta
ese día no lo estaban. Al contrastar fuentes salían versiones incompatibles
—unas decían 1 de enero de 2027 para empresas y 1 de julio de 2027 para
autónomos; otras, octubre de 2027 y octubre de 2028; otras incluso enero de
2026—, y lo único sólido era que los plazos empezaban a contar desde la
entrada en vigor de una orden ministerial que no había salido.

Salió. La **Orden HAC/1028/2026** se publicó en el BOE del **05-10-2026**
(BOE-A-2026-20587) y entró en vigor el **06-10-2026**: su disposición final
única dice «el día siguiente al de su publicación», y con ella empieza el
cómputo. Lo que el RD 238/2026 cuenta desde ahí, en su disposición final
cuarta, contado de fecha a fecha:

| Quién o qué | Lo que dice el decreto | Desde |
|---|---|---|
| Quien superó los 8 millones de euros de volumen de operaciones en el año natural inmediato anterior | apartado 1, a): «Doce meses después» | **06-10-2027** |
| El resto | apartado 1, b): «Veinticuatro meses después» | **06-10-2028** |
| La copia fiel, la interconexión y los requisitos de las plataformas privadas | apartado 2: «transcurridos doce meses desde la entrada en vigor de la referida orden» | **06-10-2027** |

La [solución pública](https://www.boe.es/buscar/act.php?id=BOE-A-2026-20587#da-2)
debe estar disponible a más tardar el **06-08-2027**. El aplazamiento al
**06-10-2029** de la [transitoria tercera](https://www.boe.es/buscar/act.php?id=BOE-A-2026-7295#dt-3)
solo afecta a la comunicación de estados para las personas físicas y entidades
en atribución de rentas del IRPF incluidas en ese supuesto.

**Adaptación del programa.** El [RDL 43/2026](https://www.boe.es/eli/es/rdl/2026/11/24/43)
se publicó el 25-11-2026 y entró en vigor el 26-11. La Diputación Permanente lo
[convalidó el 22-12](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-27040)
con publicación del acuerdo el 24-12. Se mantiene la adaptación de los sistemas
de los usuarios del artículo 3.1 del RD 1007/2023 **antes del 06-10-2028**.
El 05-10 del calendario es un recordatorio calculado.

Contraste de fechas del 26-12-2026. Cómo se llegó aquí, y lo que
se escribió antes, está en «El binding EN 16931 de Facturae, que no existía»,
en [Facturae](facturae.md#el-binding-en-16931-de-facturae-que-no-existía).

Consecuencias prácticas para este proyecto:

1. **La fecha límite es real y está fijada.** Hasta el 06-10-2026 este punto
   pedía no prometer ninguna; ahora se pueden dar las de arriba, con su cita al
   lado.
2. **El anexo I es definitivo; las especificaciones técnicas viven en otro
   sitio.** La orden fija el contenido de la factura en su anexo I y deja «las
   especificaciones técnicas y volumetría» a lo que conste en la Sede
   electrónica de la AEAT (artículo 3.1), que no es el BOE: lo que se mida
   contra ellas hay que vigilarlo como una fuente que se mueve. Lo que el
   validador mide del anexo se está poniendo al texto publicado por tandas (ver
   «La orden en el BOE, y la primera tanda»).
3. **Lo que sí es seguro construir ahora** es justo lo que hay hecho: reglas que
   no dependen de esa orden. Los dígitos de control del NIF llevan décadas sin
   cambiar; el cómputo de días hábiles tampoco va a cambiar; y las reglas
   Schematron de EN 16931 son estables y de código abierto.

## El código único de factura

Es la primera regla del proyecto que **no** está en EN 16931. Ningún validador
europeo la comprueba, porque es española: sale del artículo 6 del Reglamento de
Facturación —numeración correlativa dentro de cada serie— y del sistema de
facturación del RD 238/2026.

Una factura queda identificada de forma inequívoca por tres datos: **NIF del
emisor**, **serie y número**, y **fecha de expedición**. `codigo_unico.py` los
extrae de UBL, Facturae o CII, y comprueba dos cosas distintas.

**Un código suelto:**

| Código | Qué mira | Gravedad |
|---|---|---|
| CU-01 | El NIF del emisor es válido (reutiliza `nif.py`) | Error |
| CU-02 | Hay número de factura | Error |
| CU-03 | El número cabe en 60 caracteres | Error |
| CU-04 | El número no lleva caracteres de control; si lleva no-ASCII, avisa | Error / Aviso |
| CU-05 | El número no tiene espacios sobrantes | Aviso |
| CU-06 | La fecha de expedición no es futura | Error |
| CU-07 | La fecha no es anterior a la prescripción | Aviso |

**Un lote de facturas**, que es donde está el valor real, porque un duplicado
entre trescientas facturas no se ve a ojo:

| Código | Qué mira | Gravedad |
|---|---|---|
| CU-10 | La misma factura dos veces | Error |
| CU-11 | Mismo número con otra fecha: numeración reutilizada | Error |
| CU-12 | Dos facturas que solo se distinguen por mayúsculas o espacios | Error |
| CU-13 | Huecos en la numeración de una serie | Aviso |
| CU-14 | La fecha retrocede al avanzar el número | Aviso |
| CU-15 | El mismo ordinal con distinto relleno de ceros | Aviso |
| CU-16 | Dos facturas distintas que dan el mismo código único | Error |

Los huecos y los retrocesos van como aviso a propósito: un hueco puede ser una
factura anulada, y un lote parcial no tiene por qué estar completo. Marcarlos
como error daría falsos positivos constantes.

**CU-16 es la consecuencia de cómo se forma el código.** Serie y número se
pegan sin nada en medio, que es como los trata Verifactu, así que la serie «A»
con el número «12» y la serie «A1» con el número «2» dan las dos `A12`. No es
un duplicado —son dos facturas y quien las emitió no ha hecho nada raro— pero
para cualquier registro que las indexe por su código único son la misma: la
segunda tapa a la primera. Hasta el 22-09-2026 esto salía como CU-10, «es la
misma factura dos veces», que manda a buscar una copia que no existe.

Sólo puede salir cuando la serie viaja en un campo suyo, y de las tres
sintaxis eso sólo pasa en **Facturae**: UBL y CII llevan el número entero en
uno solo —`cbc:ID`, `ram:ID`—, así que dos UBL con el mismo número son un
duplicado de verdad y siguen saliendo como CU-10. Comprobado en el navegador
con las dos parejas. El caso más feo es el mixto —una Facturae con serie `A` y
número `12` contra un UBL cuyo `cbc:ID` es `A12`—, porque ahí cada fichero cree
tener su propio número y ninguno de los dos está mal escrito.

**Los NIF que empiezan por K, L o M son de persona física**, y hasta el
20-09-2026 CU-01 los daba por inválidos todos. Son las claves que asigna la
AEAT a quien no tiene DNI ni NIE: K para menores de catorce años residentes en
España, L para españoles que viven fuera y M para extranjeros sin NIE. Estaban
en la tabla de tipos de entidad, así que se les medía el control del CIF
—letra de la J a la I, o dígito—, y el suyo es el del DNI: el resto de dividir
entre 23. Un `M1234567L` correcto ni siquiera llegaba a comprobarse, porque la
forma del CIF no admite una L de control: salía «el formato no corresponde a un
NIF, NIE ni CIF español» y con ello un error sobre una factura buena. La AEAT
publica la composición —letra, siete caracteres y un carácter de verificación—
pero no el algoritmo, así que se aceptan solo con siete **dígitos**: con letras
en medio no hay nada que dividir entre 23, y lo que no se sabe comprobar no se
da por bueno.

```
[CU-13] La serie tiene huecos: falta(n) 3 número(s) entre el primero y el
último. Si son facturas anuladas, no pasa nada; si no, la numeración no es
correlativa.
  Campo: Serie F-2026-*
  Debería ser: del 0001 al 0007 sin saltos
  Tiene: falta(n) 0003 al 0005
```

### Decisiones concretas de este módulo

**La huella se calcula con las longitudes por delante.** `huella()` devuelve un
SHA-256 del código único, para poder indexar sin guardar los datos. Se cifra
`9:B12345674` + `10:F-2026-001` + `10:2026-09-07`, no la concatenación a pelo:
sin la longitud, un emisor vacío con número `B12345674X` y el emisor
`B12345674` con número `X` producirían la misma cadena y compartirían huella.

**Repetir no es lo mismo que reutilizar, ni que escribir distinto.** Son tres
problemas con tres consecuencias diferentes, y por eso hay tres códigos en vez
de un «duplicado» genérico. CU-10 es un reenvío. CU-11 es una infracción de la
numeración correlativa. CU-12 es el peor de los tres, porque cada sistema cree
tener una factura distinta y ninguno detecta nada.

**El tope de 60 caracteres está tomado de Verifactu.** La orden del RD 238/2026,
la HAC/1028/2026, salió en el BOE el 05-10-2026 y no fija ninguno: su anexo I
describe `BT-1` como «Serie y número que identifican la factura emitida», sin
longitud, y deja las especificaciones técnicas a lo que conste en la Sede
electrónica de la AEAT (artículo 3.1). Si el tope sale de ahí, puede ser otro.
Es una constante justo para poder cambiarla en una línea.

**La búsqueda del NIF es relativa al vendedor, no absoluta.** Con `//` en lugar
de `./`, la consulta arranca de la raíz del documento aunque se lance desde el
nodo del vendedor: en una factura donde el vendedor solo trae
`PartyLegalEntity` y el comprador sí trae `PartyTaxScheme`, el código único
acababa llevando **el NIF del comprador**. Hay un test que lo fija.

## Las cuentas de cobro: el mismo emisor, otra cuenta

El fraude más caro que llega con una factura no tiene nada mal escrito. Es una
factura correcta, de un proveedor de verdad, que pide el pago en otra cuenta:
alguien ha entrado en el correo del proveedor, o se hace pasar por él, y lo
único que cambia es el IBAN. INCIBE lo describe en su página sobre el fraude
del correo comprometido y aconseja comprobar la cuenta "mediante un canal de
comunicación ajeno al correo electrónico".

Ninguna regla de forma ni de contenido puede verlo, porque mirada sola cada
factura está bien. Se ve poniendo juntas las de un mismo emisor, que es lo que
hace un lote: `validador/cuentas_de_cobro.py` junta, por el NIF de quien emite,
las cuentas de cobro (BT-84) de sus facturas, y **`CUENTA-DISTINTA`** avisa
cuando no son las mismas. Dice cuáles, en cuántas facturas sale cada una y en
qué ficheros, con la que sale en menos al final.

Las decisiones:

- **Aviso, y de la casa.** Cobrar en dos cuentas es legal y corriente. El
  aviso no dice que haya fraude: dice que la cuenta cambia, para que quien va
  a pagar lo confirme antes. Ninguna norma de facturación lo pide.
- **El emisor es el NIF del código único**, leído por el mismo camino, para
  que una factura no pueda ser de un emisor para el código y de otro para las
  cuentas. Pero entran todas las facturas, también las extranjeras: el código
  único solo compara las españolas porque las numeraciones de otros países no
  tienen nada que ver entre sí, y una cuenta nueva es la misma señal venga de
  donde venga.
- **Se compara el juego de cuentas de cada factura**, no cada cuenta suelta:
  dos facturas que ofrecen las mismas dos cuentas no han cambiado nada. La
  cuenta se compara sin espacios y en mayúsculas, porque el IBAN se escribe en
  grupos de cuatro en papel y de corrido en el fichero.
- **Dentro de un fichero también**, porque un Facturae trae varias facturas. Y
  lo que ya dijo un Facturae de sí mismo no se repite entre ficheros: lo que se
  compara para no repetirlo no lleva nombres de fichero, que el informe de un
  fichero solo no conoce.
- **EDIFACT no entra**: su instrucción de pago no tiene mapa. Tampoco las
  facturas sin cuenta, que no han cambiado de cuenta, sino que no dan ninguna.

Medido sobre los 101 ficheros de muestra y de ejemplo: 76 facturas leídas, 61
con cuenta de cobro, de 26 emisores, 12 de ellos con más de una factura. Salen
**tres avisos, los tres entre ficheros de prueba**: dos en las suites europeas
y uno en las facturas de prueba del cliente @firma, que reutilizan el mismo
vendedor en ejemplos distintos con cuentas distintas. Es justo lo que tiene que
decir: mismo NIF, otra cuenta.

Y lo que cuesta: en un lote de 1.000 facturas UBL, 3,05 s con la lectura de
las cuentas y 2,93 s sin ella, el mejor de tres en esta máquina el 25-10-2026.
Dentro de un fichero solo se mira en Facturae: un UBL o un CII es una sola
factura y no puede no cuadrar consigo mismo.

[Volver al índice técnico](../REFERENCIA.md)
