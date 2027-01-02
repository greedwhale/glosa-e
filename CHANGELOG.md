# Historial de Glosa-e

## 0.2.0 · En preparación

Primera referencia numerada prevista para la consola y la web. Esta entrega
conserva las reglas de validación. En el [caso UBL con descuadre](ejemplos/caso-ubl-cuadre-error.xml)
se espera BR-CO-10 y salida 1. En el [caso corregido](ejemplos/caso-ubl-cuadre-corregido.xml)
se espera salida 0. Los dos ejemplos y sus límites se explican en la
[portada](README.md).

- La consola muestra la versión del producto con `factura-e --version` o
  `python -m validador --version`. Se mantienen Python ≥ 3.10 y los comandos existentes.
- Para montar la web, conserva en dist solo la rueda actual. El montaje
  rechaza varias ruedas o una discrepancia entre proyecto, nombre y metadatos.
- La [referencia técnica](REFERENCIA.md) detalla la cobertura por formato.
  Los artefactos CEN 1.3.17, la documentación española SPFE 0.2 y el
  [paquete de confianza](web/PAQUETE.json) se identifican por separado.
  La validación local no garantiza aceptación por la administración.

[Política de versiones](VERSIONES.md) · [Pruebas](tests/) · [Seguridad](SECURITY.md)

### English summary

Glosa-e 0.2.0 is in preparation. This first planned milestone preserves
the existing validation rules and adds `--version` to the CLI. Site builds
require exactly one matching wheel. See the [English guide](README.en.md)
for the examples and the scope of the UBL pilot.
