# Cómo contribuir a Glosa-e

[Portada](README.md) · [Referencia técnica](REFERENCIA.md) · [Código de conducta](CODE_OF_CONDUCT.md)

**English.** You can report an issue in English. Use synthetic data only.
Include the version, rule, expected result and steps to reproduce it.
For a vulnerability or an accidental disclosure, follow the
[security guide](SECURITY.md) before posting anything publicly.

## Elegir el canal

Si el fallo puede exponer información, comprometer el equipo o alterar la
seguridad de una comprobación, consulta primero [Seguridad](SECURITY.md).
Para problemas de trato, usa el canal del [código de conducta](CODE_OF_CONDUCT.md).

Para el resto, busca la regla o el mensaje en las [incidencias existentes](https://github.com/greedwhale/glosa-e/issues).
Si ya hay una incidencia, aporta el dato nuevo allí. Si la abres, elige el
formulario que mejor describa lo que has observado.

| Qué ocurre | Formulario |
|---|---|
| La consola se detiene, la página falla o el informe se contradice | Error de funcionamiento |
| Se señala un incumplimiento y crees que el documento cumple la regla | Falso positivo |
| Falta una incidencia que esperabas ver | Falso negativo |
| Hay una nueva versión, corrección o fecha oficial | Cambio normativo o técnico |
| Un ejemplo, una traducción o un enlace necesitan una corrección | Documentación |

## Preparar un caso que otra persona pueda repetir

Parte de un [ejemplo público](ejemplos/) o escribe uno ficticio desde cero.
Usa el título para identificar la regla y el síntoma. Evita nombres, números
de factura y rutas de tu equipo. Revisa también el texto del informe, las
capturas, los archivos añadidos y el historial de tu rama. Cambiar solo el
nombre del emisor deja otros datos identificativos en el documento.

Por ejemplo, para BR-CO-10 puedes indicar que ejecutaste
`python -m validador ejemplos/caso-ubl-cuadre-error.xml`. La línea suma
100,01 € y el total declarado es 100,00 €. El informe señala BR-CO-10.
Con [el caso corregido](ejemplos/caso-ubl-cuadre-corregido.xml) esa incidencia
desaparece. Incluye el código que encabeza la incidencia. Una regla citada
dentro de una explicación puede no haberse incumplido.

Si la discrepancia afecta a una regla, indica formato, versión, perfil,
países de la operación y controles que el informe marca como ejecutados u
omitidos. Para una fuente oficial, enlaza la edición y el apartado precisos.
Distingue una propuesta de un texto definitivo, y la fecha de publicación
de la entrada en vigor y la aplicación. Evita copiar correspondencia,
documentos de pago o contenido que no tengas permiso para compartir.

## Probar un cambio

Trabaja en una rama de tu propia copia del repositorio. Desde la raíz, crea
un entorno virtual con Python 3.14.6 y actívalo como indica la [portada](README.md).
Para reproducir el entorno de pruebas ejecuta lo siguiente.

```sh
python -m pip install --no-deps -r requisitos-pruebas.txt
python -m pip check
python -m pytest -q -rs
```

Configura el gancho del proyecto en tu clon con
`git config core.hooksPath .githooks`. Revisa antes la configuración si
ya usas otros ganchos. El gancho ejecuta la suite y exige un árbol limpio.
En Windows usa la carpeta `.venv` de la copia principal.

Para una corrección, reproduce primero el problema y añade una prueba que
falle antes del cambio. Incluye un caso similar que deba seguir pasando.
Conserva los controles negativos. Si falta un recurso local, indica qué
prueba quedó pendiente y por qué. Mantén fuera del repositorio las muestras
privadas, las credenciales, los recursos temporales de confianza y los
montajes generados.

Si cambias el motor, la portada española o los metadatos del paquete,
reconstruye la rueda. Para cambios que afecten al navegador, sigue las
[instrucciones del banco y del montaje obligatorio](web/LEEME.md#cómo-ejecutarla).
Comprueba el resultado en consola y navegador cuando corresponda.

## Proponer la revisión

Abre una pull request hacia `main` con un cambio acotado. Describe el
resultado anterior, el nuevo, las pruebas y los límites que quedan. Para
cambios de cobertura, actualiza la [documentación técnica](REFERENCIA.md).
Mantén los ejemplos y las instrucciones de las [dos portadas](README.en.md)
en consonancia. Usa castellano en el proyecto y conserva los nombres
originales de reglas, campos y protocolos.

Revisa el diff completo antes de compartirlo. El código se distribuye
bajo [AGPL-3.0-only](LICENSE). Indica la procedencia y licencia de cualquier
material de terceros. La revisión y la publicación son pasos separados.
