# Esquemas XML y diagnóstico de errores

[Índice técnico](../REFERENCIA.md) · [Portada](../README.md)

## Validación de forma: los esquemas XSD

Hay dos maneras de que rechacen una factura. Una es de **contenido**: el
documento está bien formado pero las cuentas no cuadran, y de eso se ocupan
`en16931` y `codigo_unico`. La otra es de **forma**: el documento no respeta el
esquema, y ahí el receptor ni siquiera llega a mirar los números.

La comprobación en sí la hace libxml2 y no hay nada que reinventar. **El
trabajo está en traducir el resultado.** Este es un caso real, el mismo
documento visto por los dos:

```
-- lo que dice libxml2 --
Element {urn:oasis:names:specification:ubl:schema:xsd:CommonBasic
Components-2}IssueDate: This element is not expected. Expected is (
{urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2}ID ).

-- lo que dice el validador --
[XSD-ORDEN] «IssueDate» y «ID» están cambiados de sitio. En XML el orden de
los elementos es parte del formato: «ID» tiene que ir antes.
  Campo: IssueDate (línea 3)
  Debería ser: «ID»
  Tiene: IssueDate
```

### Instalar los esquemas

No vienen dentro del repositorio: son de OASIS, de UN/CEFACT y del Ministerio,
pesan lo suyo y tienen sus propias licencias. Hay que descargarlos y dejarlos
en una carpeta:

| Formato | Fichero que se busca | De dónde sale |
|---|---|---|
| UBL 2.5 | `UBL-Invoice-2.5.xsd`, `UBL-CreditNote-2.5.xsd`, `UBL-ApplicationResponse-2.5.xsd` | `docs.oasis-open.org/ubl/os-UBL-2.5/` |
| UBL 2.1 | `UBL-Invoice-2.1.xsd`, `UBL-CreditNote-2.1.xsd` | paquete UBL 2.1 de OASIS |
| CII | `CrossIndustryInvoice_100pD16B.xsd` | paquete D16B de UN/CEFACT |
| Facturae | `Facturaev3_2_2.xsd` y equivalentes | sede de facturae.gob.es |

### Qué versión de UBL se le mide a cada documento

Hacen falta las dos, y por una razón que no es de coleccionista: **la solución
pública toma UBL 2.5 como referencia** y todo lo que circula hoy —Peppol,
FACeB2B, lo que sale de cualquier ERP— es UBL 2.1. Van a convivir años. La
solución pública admite también versiones anteriores, si la factura cumple el
contenido mínimo del anexo I y el formato de entrada (documento de validaciones
de la AEAT, versión 0.1.0 del 16-10-2026, apartado 4.1). Hasta el 29-10-2026
aquí ponía que solo admitía la 2.5.

La regla es que **se puede subir de versión y nunca bajar**. Primero se busca
el esquema de la versión que el documento declara en su `UBLVersionID`, que es
contra el que lo escribieron; si no está, valen los posteriores y ninguno
anterior.

**De la 2.0 no se sube.** Medido el 29-09-2026: `ExtensionContent`, el hueco de
UBL para lo que cada uno quiera meter, era opcional y admitía cualquier cosa en
la 2.0, y desde la 2.1 es obligatorio y solo admite contenido de otro
namespace. Una factura 2.0 con uno vacío es válida en su versión y la rechazan
la 2.1 y la 2.5. Un documento que declara la 2.0 se mide con
`UBL-Invoice-2.0.xsd` o con ninguno, y el aviso dice cuál falta. El coste es
que las facturas 2.0 se quedan sin comprobar la forma mientras ese esquema no
esté instalado; cuántas circulan no está medido.

Las dos mitades están medidas, porque de otro modo serían una suposición
—para las facturas, aquí; para las respuestas, en el apartado siguiente—:

- **Subir vale.** UBL no cambia de namespace entre versiones menores
  —`...:xsd:Invoice-2` es el mismo en la 2.0 y en la 2.5— y cada versión añade
  elementos opcionales sin quitar ni mover los de antes: la secuencia de
  `Invoice` pasa de 53 hijos a 62, no desaparece ninguno y los 53 siguen en el
  mismo orden. La prueba recorre las facturas UBL de `ejemplos/` y
  comprueba que pasan el esquema 2.5.
- **Bajar no.** Una factura 2.5 con un `DefaultLanguageCode` pasa el esquema
  2.5 y **falla** contra el 2.1. Si el validador se dejara caer a la versión de
  al lado, el informe se llenaría de `XSD-ORDEN` inventados contra una factura
  correcta, y quien lo leyera se pondría a arreglar lo que no está roto.

Cuando el esquema que toca no está, se dice cuál falta y no se comprueba la
forma. Es la diferencia entre no saber y equivocarse en voz alta.

Y hay un caso en que la versión se deduce: a un documento **sin**
`UBLVersionID` que declare en su `CustomizationID` un identificador de la
AEAT (`urn:aeat.es:`) se le supone UBL 2.5, porque es la referencia de la
solución pública y media docena de sus campos cuelgan de
`cac:CollectionInvoiceLine`, que en UBL 2.1 no existe. Suponerle 2.1 no era
redondear: era mandar a medirla con un esquema que la rechaza entera. Con
el CIUS de abril o el identificador del ejemplo, la suposición se apoya en
que la AEAT toma UBL 2.5 como referencia, y en que su ejemplo no lleva
versión; con otro de la AEAT que no se conoce, es solo una suposición. Hasta
el 05-10-2026 la deducción colgaba del nombre del CIUS de abril, y el ejemplo
de la propia AEAT, que declara otro identificador y no lleva versión, se
medía como 2.1.

**Y cuando declara una versión y usa otra, se dice eso.** Una factura que
declara UBL 2.1 se mide con el esquema 2.1, sea de quien sea: si no usa nada
de la 2.5, pasa limpia, y la AEAT dice que la admite. Si usa
`CollectionInvoiceLine`, el esquema 2.1 la rechaza con el «This element is not
expected» de siempre, y hasta el 29-10-2026 el informe decía que esa línea y
la `InvoiceLine` estaban «cambiadas de sitio»: quien lo leyera movería un
elemento que está bien puesto. Ahora, cuando falla contra su versión, se
prueba contra las posteriores que haya instaladas, y si alguna la admite sale
una sola incidencia, `XSD-VERSION`, en lugar de los `XSD-ORDEN`. Es ERROR con
cualquier especificación. Quien recibe UBL 2.1 la mide con la 2.1. Con una
de la AEAT fue AVISO hasta el 03-11-2026, porque su documento de validaciones
comprueba la forma con los esquemas de la 2.5, contra los que pasa. Desde ese
día es ERROR, con criterio de Glosa-e: lo que usa elementos de la 2.5 es de la
2.5. El mismo documento (0.1.0, apartado 4.1) admite versiones anteriores si
cumplen el contenido mínimo del anexo I, y una 2.1 no lo cumple cuando la
factura lleva retenciones, suplidos o minoraciones, que solo caben en la
línea de cobro. Por eso, con la AEAT, el mensaje no ofrece quitarlos, que
fuera de ella es una salida válida. Sin ningún
esquema posterior instalado, se queda lo de la versión declarada. Medido con
la factura de la orden: declarando 2.1, sale `XSD-VERSION` y nada más de
forma; sin la retención (lo único de la 2.5 que lleva), ni eso. Cuesta compilar
el esquema posterior una vez: medido en consola el 29-10-2026, la primera
factura UBL 2.1 que no pasa su esquema pasa de unos 70 ms a unos 155, y las
siguientes se quedan en 5 ms. En el navegador no está medido.

### Las respuestas: `ApplicationResponse`

Un `ApplicationResponse` de UBL es una respuesta a otro documento —aceptada,
rechazada, en trámite—, y lo es el **mensaje de anulación** que la solución
pública incorporará. Hasta el 29-09-2026 salía «No se ha podido validar»: igual
roto que bueno. Ahora se **reconoce, se le mide la forma contra
`UBL-ApplicationResponse-2.5.xsd` y, si la trae, la firma**. Nada más, y el
informe lo dice: la columna del contenido pone «Sin mirar» y la frase final
«No se comprueba [...] el contenido de las respuestas (ApplicationResponse)».

Lo que no se hace es tan importante como lo que sí:

- **No pasa por las reglas de factura.** Tiene familia propia en `formato.py`,
  no `UBL`. Medido con una respuesta que valida contra su esquema: como `UBL`
  recibía 16 errores que no le tocan —`XSD-RAIZ`, 13 reglas `BR-*` y dos
  `CU-*`—, y con el CIUS declarado, `SPFE-TIPO-DE-FACTURA` («es un abono») en
  lugar de `BR-01`. Con una familia propia, todo `if familia == X` contesta
  «no me toca».
- **Los mensajes de la orden sí se miden, desde el 12-10-2026.** El de
  anulación (`cbc:ResponseCode` «CANCELINVOICE», en el anexo I) y los ocho del
  anexo II se reconocen por su código y se miden con su tabla, además de la
  forma y la firma (ver «Los mensajes de la orden: la anulación y los ocho
  estados»). A una respuesta con otro código se le sigue mirando solo lo de
  aquí.
- **Sin esquema, no es «correcta».** La forma es lo que se le comprueba a una
  respuesta, así que sin un `UBL-ApplicationResponse-*.xsd` que compile sale
  **SIN COMPROBAR** con código de salida 1, no «correcto» con 0, aunque traiga
  una firma en pie: que nadie la haya tocado no dice que esté bien escrita.
  **Salvo que se le haya encontrado un error por otro lado** —la firma tocada,
  una entidad en el XML—: entonces sale «con errores», porque eso ya es un
  veredicto. Con una factura sin esquemas todavía se le miden las cuentas, y
  eso no cambia.
- **De la 2.0 no se sube**, como con las facturas (ver arriba), y de la 2.1 a la
  2.4 sí. Medido sobre todos los tipos alcanzables desde `ApplicationResponse`
  —38, 41, 45 y 45—: 0 violaciones al subir a la 2.5, y 400 documentos
  generados desde cada esquema viejo pasan los 400 en el 2.5. Los esquemas
  viejos son copias de `phax/ph-ubl`, no de OASIS, y el de la 2.1 es la CS1: es
  lo que había al alcance. Está en `HALLAZGOS.md`.
- **Subir no vale al revés, y el informe no lo dice.** Lo que es válido en la
  2.1 lo es en la 2.5; lo que es válido en la 2.5 no tiene por qué serlo en la
  2.1. Como solo viaja el esquema de la 2.5, una respuesta que declara la 2.1
  —lo corriente en Peppol— y trae algo que solo existe desde después, como un
  `ext:UBLExtensions` dentro de `cac:DocumentResponse`, sale aquí «sin
  errores», y un receptor que la mire con la 2.1 la rechaza (medido con los dos
  esquemas). La línea del informe dice «v2.1» y no dice con qué esquema se
  midió. Con las facturas pasa lo mismo de la 2.2 a la 2.4; con las respuestas
  es el caso de todos los días.
- **Aunque declare el CIUS de la solución pública**, no recibe `SPFE-ALCANCE`
  ni ninguna otra nota: el anexo I no se le pasa, y lo dice la columna del
  contenido. A una factura que lo declara sí se le pone, porque a ella sí se le
  mide.
- **Un cambio visible.** Antes, una respuesta salía siempre «sin comprobar» y el
  código de salida era 1; una respuesta que valida sale ahora con 0. Quien
  encadene el validador en un guion con una carpeta de respuestas lo notará.

Lo que **no está medido**: el navegador (Pyodide trae libxml2 2.9.10 y el
esquema de `ApplicationResponse` no se ha compilado allí; el banco de
`web/prueba.py` tampoco lleva ninguna respuesta), y ninguna respuesta real de
terceros —no hay ninguna en el repositorio; las de las pruebas son nuestras—.

El catálogo **busca por nombre de fichero en toda la carpeta**, no por una ruta
fija. Cada paquete oficial se descomprime con su propio arbolito y no tiene
sentido obligar a nadie a recolocarlo a mano: se descomprime donde sea, dentro
de `esquemas/`, y ya está. La carpeta se cambia con `--esquemas` o con la
variable de entorno `FACTURAE_ESQUEMAS`.

Si no hay ninguno instalado, **no se comprueba la forma y se dice**, una vez al
final y no una por factura. Callar y aparentar que todo está bien sería lo peor
que podría hacer un validador.

### Los acuses de la solución pública: `DocumentStatus`

A todos sus servicios menos a las dos descargas, la solución pública contesta
con un `DocumentStatus` de UBL: lo dicen el documento de formatos de entrada y
salida de la AEAT (versión 0.1.2, del 20-10-2026, apartado 5.1.1) y su
catálogo de servicios (versión 0.1.5, del 10-11-2026). **Hasta el 26-10-2026 no se
reconocía**: el acuse del ejemplo oficial de remisión (`SendInvoicesSOAP.zip`,
del 15-10-2026) salía SIN COMPROBAR y con salida 1, como un fichero que no se
sabe qué es.

Desde ese día se reconoce, se le pasa el esquema de OASIS
(`UBL-DocumentStatus-2.5.xsd`, que va en el paquete de la página) y se lee lo
poco que está publicado, que es el apartado 5.2.2 del documento de formatos y
el ejemplo:

- **La cabecera**, `cac:DocumentResponse/cac:Response/cbc:ResponseCode`: 200
  si se aceptó todo lo que se pedía, 406 si solo una parte y 400 si nada.
  Sale en una NOTA, `SPFE-ACUSE-RESULTADO`, con la cuenta de facturas. Si falta
  o es otro, un AVISO, `SPFE-ACUSE-CABECERA`.
- **Cada factura**, un `cac:DocumentReference`. Con `cbc:DocumentStatusCode`
  200, que es el de los ejemplos, una NOTA: se le aceptó lo que se pedía. Con
  su localizador, si lo trae, que es con lo que se descarga después (el
  catálogo recomienda la descarga por localizador frente a la descarga por
  identificador). Con otro estado, o sin ninguno, un AVISO: no consta que se
  aceptara.
- **Que digan lo mismo**: un 200 con alguna factura que no lo es, un 400 con
  alguna que sí o un 406 con todas iguales salen con `SPFE-ACUSE-NO-CUADRA`.

Lo que se decidió en cada una:

- **Los códigos de error de una factura no se inventan.** El único estado de
  aceptación que se ha visto es el 200 de los ejemplos, y el aviso trae el
  código y la descripción tal cual vienen. Desde el 03-11-2026, una regla del
  esquematrón europeo que tiene ficha, como `BR-CO-16`, se explica con la
  primera frase de la ficha y el enlace; y los errores de esquema no se
  reconocen, porque no se sabe cómo se escriben. Nada publicado dice en qué
  campo va el código: se busca en el estado y, si no, en la descripción.
- **Un código propio de la solución pública se busca en la lista de la AEAT**,
  desde el 23-11-2026, con la fecha que el fichero tiene en su Portal de
  Desarrolladores («Listado de códigos de error», `errores_negocio.properties`;
  el 10-11 no estaba, y entre medias no se miró). Hasta ese día
  se nombraba y no se traducía. La lista no explica cada código: es el
  fichero de mensajes de su programa. El [índice de rechazos del catálogo](https://www.glosa-e.com/incidencias#rechazos-aeat)
  muestra la fecha de la edición y los mensajes de cada código. En el
  apartado de mensajes comunes hay claves con el nombre de una
  regla (`BR-X-09-TAXRATEMISSING`) que no tienen la forma de las de regla. El aviso dice qué mensajes da la lista a la
  regla y si la descripción es uno de ellos, y si no lo es, si es un mensaje
  general. No elige entre los dos: en el ejemplo de la propia AEAT,
  `SPFE-IDEN-02` llega con «El NIF tiene un formato erróneo», que es de las
  validaciones generales,
  y la lista da para esa regla «Nif del Emisor no permitido». Un código con la
  forma de los de la AEAT que no está en la lista se nombra y no se traduce.
  La tabla, `validador/errores_de_la_aeat.py`, **no se escribe a mano**: la
  genera `herramientas/errores_de_la_aeat.py` del fichero, que se deja en
  `anexos/` (no se versiona, como el XML del BOE), con su huella SHA-256 y
  la fecha en que la AEAT lo publicó, que el fichero no dice. Se niega a
  generar nada si una línea no se leería igual que la lee Java (una que
  sigue en la siguiente, una clave con dos puntos o espacios, una línea sin
  `=`). Los errores técnicos (`errores_tecnicos.properties`, 4xxx, 5xxx y
  8xxx) no se leen: son fallos del servicio, no el estado de una factura.
  Ningún acuse con un rechazo de verdad se ha visto: lo de las pruebas es
  nuestro.
- **El acuse del ejemplo tiene un error de forma, y sale con él.** Le falta
  `cbc:IssueDate`, que `DocumentStatus` exige una vez. Medido el 26-10-2026
  con lxml contra el esquema de OASIS: es su único fallo, y con la fecha
  puesta valida. Lo decidió el titular ese día: un fallo de forma es un error
  venga de quien venga. Lo que contesta el esquema es `XSD-ORDEN` sobre
  `cac:DocumentResponse` («no puede ir en este sitio»), que no deja ver que lo
  que falta es la fecha, y por eso va con una NOTA, `SPFE-ACUSE-FECHA`, que lo
  dice.
- **Sin versión es de la 2.5**, no de la 2.1 como lo demás: quien contesta con
  `DocumentStatus` es la solución pública, cuya referencia es UBL 2.5, y el
  acuse del ejemplo no trae ni versión ni especificación.
- **No se adivina a qué contesta.** Con el mismo `DocumentStatus` contesta la
  solución pública a la remisión, a la anulación y a las comunicaciones de
  estado, y lo que dice cuál es va en el `Action` del sobre ebXML. Hasta el
  11-11-2026 todo acuse con 200 se leía como de una remisión, y de una
  factura anulada se decía que "consta como dada de alta"; se vio con los
  ejemplos de la AEAT del 10-11-2026 (está en HALLAZGOS). Ahora de cada
  factura se dice que se le aceptó lo que se pedía, sin decir qué. La
  descripción no sirve para saberlo: es texto libre, y el acuse de pago del
  ejemplo dice "Factura SETTLEMENT Ok", que es el código del cobro. Y sin
  localizador no se da por un fallo: lo trae el acuse de una remisión, y en los
  de anulación, pago y cobro de los ejemplos viene vacío.
- **No se mira el sobre ebXML**, que es el que dice a qué servicio contesta el
  acuse y a qué envío, ni que las facturas existan o que el localizador valga.
  Lo dice la nota que va siempre, `SPFE-ACUSE-ALCANCE`, y también que el acuse
  no dice de quién es.
- **La respuesta a una consulta tiene otra cabecera.** Desde el 11-11-2026 se
  reconoce: en vez de `cbc:ResponseCode` trae `cac:Status`, con
  `cbc:StatusReasonCode`, y las facturas encontradas van en
  `cac:AdditionalDocumentResponse`, cada una con su estado. Así vienen las dos
  de los ejemplos de la AEAT del 10-11-2026, y hasta ese día salían con un
  `SPFE-ACUSE-CABECERA` falso, que decía que faltaba el código. Ahora llevan
  una NOTA, `SPFE-ACUSE-CONSULTA`, con el código, la cuenta de facturas por
  estado (tal cual, porque los códigos no están publicados) y, si no trae
  `cac:DocumentReference`, que ese es el error de forma que sale con ella: UBL
  2.5 lo exige y los ejemplos no lo traen. No se habla de cada factura una por
  una, porque una consulta por filtro trae hasta 1.000.
- **El acuse del validador previo viene en un sobre SOAP.** El catálogo
  (apartado 6.10) dice que ese servicio, que solo existe en pruebas, devuelve
  "Directamente XML (DocumentStatus)", y su WSDL del 29-10-2026 lo precisa: es
  SOAP 1.2 document/literal, sin mensajería ebXML, y el `Body` de la respuesta
  es el `DocumentStatus`. Así viene en su ejemplo del 10-11-2026, y hasta el
  11-11-2026 salía SIN COMPROBAR por la raíz. Ahora `formato.sacar_del_sobre` lo saca antes de detectar, en
  `validar` y en el lote, y una NOTA, `SPFE-ACUSE-SOBRE`, lo dice. Solo se abre
  un sobre (1.1 o 1.2) cuyo `Body` trae un único `DocumentStatus`: una factura
  firmada dentro de un sobre ya no es la misma fuera de él, y con cualquier
  otra cosa el motivo dice qué trae. Lo sacado conserva sus líneas, para que
  "línea 9" en un error del esquema sea la del fichero. Medido con la forma del
  ejemplo: le falta `cbc:IssueDate` y no pasa el esquema (la errata 6 del
  informe del 10-11), con su `SPFE-ACUSE-FECHA`.
- **Los demás sobres dicen qué son.** Los otros ocho servicios, según sus WSDL
  del 29-10-2026, son mensajería ebMS 3.0 sobre SOAP 1.2: el `Body` va vacío,
  la cabecera `eb3:Messaging` dice la acción, y los documentos UBL viajan como
  adjuntos MIME, fuera del XML. De los 17 sobres de ejemplo Glosa-e decía que
  no traían nada en su `Body`, que era cierto y no ayudaba. Ahora el motivo
  dice la acción, cuántos adjuntos cita, que los adjuntos no se leen y que
  cada documento se valida por separado; y si el sobre es SOAP 1.1, que los
  WSDL piden 1.2 (tres de las peticiones de ejemplo lo son). Un SOAP Fault,
  que es como esos WSDL devuelven los errores del servicio, dice su texto y su
  código, y que es un error del servicio y no de la factura. Un sobre con una
  factura dentro, que es la petición al validador previo, dice que la factura
  se valida fuera del sobre. Ninguno de estos sobres se abre.
- **Una factura repetida se cuenta una vez.** La misma respuesta trae la misma
  factura una vez por cada código que le da, cuatro en el ejemplo, y la cuenta
  decía "4 facturas". Ahora una factura es su NIF, su número y su fecha, y la
  nota dice "4 referencias de 1 factura". Y todo `SPFE-` con familia y número
  (`SPFE-IDEN-02`, `SPFE-REPR-01`) se reconoce como código de la AEAT, no solo
  `SPFE-CORE` y `SPFE-LIST`: los de Glosa-e no llevan números.
- **La norma de las fichas es «Servicios web de la AEAT»** y no la orden: la
  orden no define estos acuses, dice que sus servicios se ajustarán a lo que
  la AEAT publique en su Sede.

### Las peticiones de consulta y de descarga

La consulta por identificador, la descarga por identificador y la descarga
por localizador se piden con un `ApplicationResponse`, como los mensajes de la
orden, con los códigos `QUERYBYID`, `DOWNLOADBYID` y `DOWNLOADBYLOC` (catálogo
de servicios 0.1.5, apartados 6.4, 6.6 y 6.7). La orden no les da tabla, y
**hasta el 11-11-2026 pasaban en silencio**: "sin errores" y ni una nota. Lo
mide `validador/peticiones.py`, solo con lo que dice el catálogo:

- **qué es**, en una NOTA que va siempre, `SPFE-PETICION-ALCANCE`, con lo que
  no se mide: el sobre ebXML, el rol con que se actúa (el catálogo lo pide y no
  dice dónde va), que las facturas existan y la forma del localizador, que no
  está publicada;
- **cuántas facturas pide**: 1.000 como mucho en la consulta (6.4.3) y 100 en
  la descarga (6.6.3). La descarga por localizador no tiene máximo propio, y
  se le aplica el de la otra porque el catálogo dice que solo cambia cómo se
  identifica la factura. Si pasa, un AVISO, `SPFE-PETICION-LIMITE`;
- **que cada factura venga identificada**: por el NIF del emisor, el número y
  la fecha de expedición, o por su localizador. Si falta uno, o no pide
  ninguna, un AVISO, `SPFE-PETICION-FACTURA`. Dónde va cada dato sale de los
  ejemplos, que es lo único publicado.

La consulta por filtro de fechas no tiene documento: sus filtros van en el
sobre ebXML. Las pruebas están en `tests/test_peticiones.py`; cada
comprobación se ha roto una vez y salta.

**Y una respuesta con cualquier otro código.** Un `ApplicationResponse` cuyo
código no es de estos tres ni de los nueve mensajes de la orden lleva, desde
el 12-11-2026, la NOTA de la casa `RESPUESTA-NO-MEDIDA`: una por documento,
con sus códigos, y diciendo que de su contenido no se mira nada. Hasta ese
día solo lo decía la línea final del informe, y el ejemplo de consulta de la
AEAT con `BORRARTODO`, o con `querybyid`, salía "sin errores" sin una nota. Si
un código coincide con uno conocido salvo en las mayúsculas, la nota lo dice:
aquí se comparan tal cual, y la orden y el catálogo los escriben en
mayúsculas. No es `SPFE-` porque la respuesta puede ser de otra red, como
las de Peppol.

Las pruebas están en `tests/test_acuses.py`, y cada comprobación se ha roto a
propósito una vez para verla en rojo: sin la detección, sin el esquema, sin las
reglas, sin la nota de la fecha, con todo cuadrando, con el 406 sin mirar, con
otro estado de alta, con el localizador callado, sin contar los
`cac:AdditionalDocumentResponse` y sin la frase del lote. Las diez saltan.

**Medido en el navegador** el 26-10-2026, con el sitio montado en local: un
acuse con la forma del del ejemplo sale con el `XSD-ORDEN` y sus cuatro notas,
igual que en consola, en 16,5 s desde la página recién abierta, con el
arranque de Pyodide dentro. Lo que **no está medido**: ningún acuse real, solo
el ejemplo de la AEAT y los de las pruebas, que son nuestros.

### Lo que traduce

| Código | Qué ha pasado |
|---|---|
| `XSD-ORDEN` | Un elemento no cabe ahí: está cambiado de sitio, repetido, o no existe |
| `XSD-VERSION` | Declara una versión de UBL y usa elementos de una posterior, con la que sí pasa |
| `XSD-FALTA` | A un elemento le falta un hijo obligatorio |
| `XSD-VALOR` | El valor no está en la lista cerrada que admite el esquema |
| `XSD-TIPO` | El valor no tiene la pinta de su tipo (fecha, importe, número...) |
| `XSD-LONGITUD` | Demasiado largo o demasiado corto |
| `XSD-PATRON` | No encaja con la expresión que exige el esquema |
| `XSD-ATRIBUTO` | Falta un atributo obligatorio, o sobra uno |
| `XSD-TEXTO` | Texto suelto donde solo caben elementos |
| `XSD-RAIZ` | El documento no empieza por donde el esquema espera |
| `XSD-OTRO` | Algo que no se sabe redactar mejor; se pasa tal cual |
| `XSD-ESQUEMA-ROTO` | El esquema está instalado pero no se puede leer |

`XSD-OTRO` no es pereza: **nunca se pierde un incumplimiento por no saber
traducirlo**. Si aparece un mensaje que las reglas no reconocen, sale igual con
el texto original —eso sí, sin los namespaces, que era lo único que ese camino
seguía enseñando en crudo—.

`XSD-ESQUEMA-ROTO` salió de un experimento que no iba de eso. Al medir el
catálogo con una carpeta de esquemas falsos, la excepción de lxml subió sin que
nadie la parase y **se llevó por delante el lote entero**: una descarga a
medias en la carpeta de esquemas y trescientas facturas sin validar, con un
traceback en vez de una frase. Ahora el esquema que no compila se anota, se
dice, y las demás facturas siguen su camino.

Los dos que más se ganan al traducirlos son los tópicos españoles:

```
[XSD-TIPO] «02/03/2026» no vale como contenido de «IssueDate».
Una fecha se escribe AAAA-MM-DD: 2026-03-02.

[XSD-TIPO] «1.234,56» no vale como contenido de «PayableAmount». Un importe
lleva punto decimal, sin símbolo de moneda ni separador de miles: 1234.56,
no 1.234,56 EUR.
```

### Una medición que salió al revés

El catálogo miraba el disco en cada consulta: dos o tres veces por factura,
una para saber si había esquemas y las demás probando nombres. Escrito así
parece caro, y en la revisión lo di por caro. Al medirlo, no lo era:

```
        ficheros    esquema   una búsqueda
             500  enterrado        0.3 ms
            2000  enterrado        0.4 ms
            8000  enterrado        0.5 ms
```

`next(ruta.rglob(nombre), None)` es perezoso —corta en cuanto encuentra— y
`pathlib` con un nombre literal baja por directorios sin enumerar los ficheros
de cada uno. De ahí que el coste apenas suba de 500 a 8.000 ficheros. En un
lote de trescientas facturas se ahorran décimas de segundo, no minutos.

El índice se queda igualmente: hacer el recorrido una vez es más simple de
razonar y no depende de dónde caiga el fichero dentro del árbol. Pero la razón
es esa y no el rendimiento, y conviene que quede escrito, porque **una
optimización justificada con una cifra inventada es la que nadie se atreve a
quitar después.**

### Decisiones y sorpresas

**«No esperado» significa tres cosas distintas.** libxml2 dice lo mismo si un
elemento está cambiado de orden, si está repetido o si no existe en el esquema.
Para quien tiene que arreglar la factura son tres problemas diferentes, así que
se mira el documento: si lo que se esperaba aparece más adelante entre los
hermanos, están al revés; si el nombre sale dos veces, sobra uno. **El repetido
se comprueba antes que el desordenado**, porque con `<ID/><ID/><Fecha/>` lo
esperado también aparece más adelante y diría «cambiados de sitio» cuando lo
que pasa es que uno sobra.

**El `path` de libxml2 lleva los prefijos del documento.** Viene como
`/*/cbc:IssueDate`, y evaluarlo sin más revienta con «Undefined namespace
prefix». Hay que pasarle los prefijos recogidos de todo el árbol, no solo de la
raíz. Como reserva se busca por número de línea, aunque eso no sirve en un XML
escrito todo seguido, que es justo como los genera media industria.

**El esquema se compila una vez por lote.** Compilar UBL 2.1 no es barato y en
trescientos ficheros se notaría; el `Catalogo` los cachea.

**A un árbol con entidades sin expandir no se le pasa el esquema.** libxml2 no
se queja de esquema: levanta `XMLSchemaValidateError: Internal error in XML
Schema validation`, y eso salía por el informe como `VALIDADOR-SE-ATRAGANTA`
—una línea, en inglés, y ninguna otra comprobación del fichero—. Aquí las
entidades no se expanden a propósito, así que lo que se hace es no darle a
libxml2 un árbol que no sabe validar, y decir lo que pasa con `XML-ENTIDADES`,
que es error: el campo que llevaba la entidad se lee vacío, y quien reciba esa
factura puede expandirla y leer otra cosa.

**Se cortan a veinte.** Un documento roto de verdad da cientos de
incumplimientos, casi todos consecuencia del primero. Pasado el tope se dice
cuántos quedan y que se arreglen los de arriba primero.

**libxml2 se para en el primer error de estructura.** Los errores de tipo se
acumulan, pero en cuanto el modelo de contenido se tuerce, abandona ese
elemento. Así que puede hacer falta más de una pasada: se arregla el orden, se
vuelve a pasar, y entonces aparecen los valores mal escritos.

[Volver al índice técnico](../REFERENCIA.md)
