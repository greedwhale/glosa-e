# Glosa-e · Referencia técnica e historial

[Portada](README.md) · [Ejemplos](ejemplos/) · [Hallazgos](HALLAZGOS.md) · [Licencia](LICENSE)

## Cómo se usa

- **Ejecutar el validador.** Consulta la [instalación](docs/consola.md#instalación),
  las [opciones de consola](docs/consola.md#cómo-se-usa) y un [ejemplo de salida](docs/consola.md#ejemplo-de-salida).
- **Investigar una diferencia de importes.** Reproduce [el caso de un céntimo](README.md)
  y revisa [las reglas de línea y los campos de Facturae](docs/facturae.md).
- **Comparar dos documentos.** Consulta [qué se contrasta entre Facturae y su copia UBL](docs/copia.md).
- **Interpretar una firma.** Distingue la [integridad y el sello de tiempo](docs/firma.md)
  de la [cadena de confianza y la revocación](docs/confianza.md).

## Formatos, reglas y alcance

| Pregunta | Capítulo |
|---|---|
| ¿Qué controles se ejecutan y en qué orden? | [Arquitectura del motor](docs/arquitectura.md) |
| ¿Dónde falla la estructura del XML? | [Esquemas XSD](docs/esquemas.md) |
| ¿Cómo se comprueba el desglose de impuestos? | [IVA, reglas europeas y sintaxis](docs/reglas.md) |
| ¿Cómo se leen los mensajes y se cuentan los segmentos? | [EDIFACT](docs/edifact.md) |
| ¿Qué fechas y controles españoles se estudiaron? | [Plazos, código único y cuentas de cobro](docs/espana.md) |
| ¿Qué añade el perfil de la solución pública española? | [CIUS, anexos y estados de la SPFE](docs/spfe.md) |
| ¿Cómo se contrastaron las reglas con los casos europeos? | [Pruebas oficiales de EN 16931](docs/contraste.md) |

## Navegador y publicación

- [Pyodide, paquete de recursos y montaje](docs/navegador.md) · [Mediciones del navegador](web/LEEME.md)
- [Catálogo de incidencias, buscadores y tarjetas sociales](docs/visibilidad.md)
- [Accesibilidad y evolución de la portada](docs/presentacion.md) · [Identidad de Glosa-e](MARCA.md)
- [Licencia, alojamiento y comprobaciones del despliegue](docs/despliegue.md)

## Fuentes

Consulta las [referencias normativas y técnicas](docs/fuentes.md) y el
[origen de los casos oficiales](tests/en16931-oficial/PROCEDENCIA.md).

La documentación recoge decisiones desde los comienzos de Glosa-e como
Factura-e, validador de facturas españolas y de plazos de estados según el
RD 238/2026. Las mediciones, versiones y tablas de estado corresponden a la
etapa descrita en cada apartado. Para conocer el alcance de una ejecución
concreta, consulta las comprobaciones que figuran en su informe.

Los comandos y las rutas de código se interpretan desde la raíz del repositorio.
