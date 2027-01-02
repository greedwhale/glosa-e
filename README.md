<p align="center">
  <a href="https://www.glosa-e.com/"><img src="web/marca/glosa-e.svg" alt="Glosa-e" width="228"></a>
</p>

# Glosa-e · Validador de facturas electrónicas

**Español** · [English](README.en.md)

[Historial de cambios](CHANGELOG.md) · [Política de versiones](VERSIONES.md)

**Lo que dice tu factura, y lo que no se ha podido comprobar.**

Glosa-e lee facturas electrónicas en **UBL, CII, Facturae y EDIFACT**.
Explica los errores en castellano, muestra el valor encontrado y señala
qué regla se ha aplicado. Puedes usarlo en la consola o abrirlo en el
navegador, donde la factura se analiza en tu dispositivo.

**[Probar en el navegador](https://www.glosa-e.com/)** ·
[Ejemplos](ejemplos/) · [Referencia técnica](REFERENCIA.md) ·
[Banco de pruebas](https://www.glosa-e.com/banco)

[![Pruebas en main](https://github.com/greedwhale/glosa-e/actions/workflows/pruebas.yml/badge.svg?branch=main)](https://github.com/greedwhale/glosa-e/actions/workflows/pruebas.yml)
&nbsp; [Python ≥ 3.10](pyproject.toml) · [AGPL-3.0-only](LICENSE)

El [piloto en inglés](https://www.glosa-e.com/en) admite una factura UBL
por vez. Traduce tres hallazgos de [su ejemplo](ejemplos/f-0006.xml).
Los demás hallazgos y los informes de consola aparecen en castellano.
El idioma no cambia el país ni las comprobaciones.

## ¿Dónde está el céntimo?

Una factura UBL declara 100,00 € como suma de sus líneas. Tiene una sola
línea y su importe es 100,01 €. Glosa-e identifica la diferencia con la
regla [BR-CO-10 de EN 16931](https://www.glosa-e.com/codigo-BR-CO-10).

| Comprobación | [Original](ejemplos/caso-ubl-cuadre-error.xml) | [Corregida](ejemplos/caso-ubl-cuadre-corregido.xml) |
|---|---:|---:|
| Precio unitario de la única unidad | 100,01 € | 100,00 € |
| Importe de la línea | 100,01 € | 100,00 € |
| Suma declarada en la factura | 100,00 € | 100,00 € |
| Diferencia | **0,01 €** | **0,00 €** |
| Código de salida de la consola | `1` | `0` |

El segundo XML ajusta el precio y el importe de la línea a 100,00 €.
La diferencia por sí sola no indica qué dato hay que corregir. En una
factura real, contrasta el precio con el pedido antes de cambiarlo.

La [guía para desarrolladores](https://www.glosa-e.com/desarrolladores)
usa otro caso, `f-0006.xml`, con dos errores, BR-CO-10 y BR-S-08.

## Reproducir el ejemplo

Con Git y Python 3.10 o posterior, clona el repositorio y crea un entorno
virtual. En Windows puedes usar `py` y en Linux o macOS, `python3`.

```sh
git clone https://github.com/greedwhale/glosa-e.git
cd glosa-e
python -m venv .venv
```

Activa el entorno con `.\.venv\Scripts\Activate.ps1` en PowerShell o
`. .venv/bin/activate` en Linux y macOS. Instala el proyecto y ejecuta
cada caso por separado desde la raíz.

```sh
python -m pip install -e .
python -m validador ejemplos/caso-ubl-cuadre-error.xml
```

La primera orden de validación termina con código `1`. Busca `BR-CO-10`
en el informe. A continuación, comprueba la corrección.

```sh
python -m validador ejemplos/caso-ubl-cuadre-corregido.xml
```

El código `0` indica que los controles ejecutados terminaron sin errores.
Puede haber avisos o notas. El comando instalado `factura-e` equivale a
`python -m validador`. Consulta `python -m validador --help` para ver las opciones.

## Qué comprueba Glosa-e

El informe distingue las comprobaciones ejecutadas, las que no se pudieron
realizar y las que no se aplican al documento. Reconocer un formato o leer
el identificador de un perfil no acredita que se cumplan todas sus reglas.

| Documento | Ejemplos de comprobaciones | Implementación |
|---|---|---|
| UBL y CII | Campos obligatorios, sumas de líneas y desglose de IVA según reglas de EN 16931 | [Reglas](validador/en16931.py) · [IVA](validador/iva.py) |
| Facturae | Cuadre de importes, impuestos y totales del lote | [Facturae](validador/facturae.py) |
| EDIFACT | Estructura del mensaje, segmentos y recuentos | [EDIFACT](validador/edifact.py) |
| Facturae y su copia UBL | Diferencias entre los datos que se pueden comparar | [Comparador](validador/copia_fiel.py) |

**País y perfil.** Glosa-e separa las reglas europeas de los controles
nacionales. Para España incluye [comprobaciones seleccionadas de la solución
pública](validador/solucion_publica.py). El resultado no garantiza que el
destinatario o una plataforma acepten la factura.

**Esquemas y firma.** Una instalación desde Git puede disponer de recursos
distintos a los del navegador. Comprueba en el informe si se ejecutaron la
validación XSD, la verificación de la firma, la cadena de confianza y la
revocación. Consulta [cómo configurar la consola](REFERENCIA.md#cómo-se-usa).

## Del documento al informe

1. [Identificación](validador/formato.py) reconoce el documento y su versión.
2. [Validación](validador/factura.py) selecciona los controles aplicables.
3. [Informe](validador/incidencias.py) reúne errores, avisos y notas.

El navegador ejecuta el motor Python mediante Pyodide. Puedes revisar
[qué descarga la página y cómo se ha medido](web/LEEME.md).

## Pruebas y colaboración

Para reproducir el entorno de [integración continua](.github/workflows/pruebas.yml),
usa un entorno virtual limpio con Python 3.14.6 desde la raíz del proyecto.

```sh
python -m pip install --no-deps -r requisitos-pruebas.txt
python -m pip check
python -m pytest -q -rs
```

El resumen indica qué pruebas se omiten cuando faltan recursos locales.
Puedes consultar la [ejecución de referencia de 730a62a](https://github.com/greedwhale/glosa-e/actions/runs/52966506479/job/163991784339)
o revisar los [fallos documentados y sus correcciones](HALLAZGOS.md).

Si encuentras una discrepancia, indica el formato, la versión, la regla,
el resultado esperado y los pasos para reproducirla. Usa un ejemplo
sintético. **Evita publicar facturas reales, datos personales o bancarios,
certificados y claves** en las [incidencias públicas](https://github.com/greedwhale/glosa-e/issues).

[Cómo contribuir](CONTRIBUTING.md) · [Comunicar una vulnerabilidad](SECURITY.md) ·
[Código de conducta](CODE_OF_CONDUCT.md)

[Fuentes](REFERENCIA.md#fuentes) · [Licencia del código](LICENSE)
