# Versiones públicas de Glosa-e

La consola y el navegador comparten el número de `[project].version` en
[pyproject.toml](pyproject.toml). Consulta `factura-e --version` o
`python -m validador --version`. La distribución se llama `factura-e`.
Cada hito publicado lleva una etiqueta anotada `vX.Y.Z`, fecha y commit
en GitHub. Para identificar una copia de main entre hitos, usa su SHA.

## Cómo interpretar un cambio

Seguimos [SemVer](https://semver.org/lang/es/). En la serie 0.x aplicamos
el mayor incremento que corresponda al conjunto de cambios.

| Desde 0.2.0 | Motivo |
|---|---|
| 0.2.1 | Corrección compatible de funcionamiento o seguridad. |
| 0.3.0 | Nueva función o perfil, cambio deliberado de alcance o gravedad, o incompatibilidad durante 0.x. |
| Sin lanzamiento habitual | Edición de textos, revisión de fuentes sin cambios de reglas o renovación ordinaria de confianza. Registramos el commit y el manifiesto que corresponda. |

Un parche puede cambiar el resultado de una factura al corregir una regla.
El [historial](CHANGELOG.md) debe indicar primero a quién afecta, con un
ejemplo reproducible y el resultado antes y después. Ante dudas sobre el
impacto en integraciones, incrementamos la versión menor durante 0.x.

Protegemos los comandos y opciones documentados, los códigos de salida por
modo, los identificadores de comprobaciones y el significado de ERROR, AVISO
y NOTA. Si hay incompatibilidades, destacamos los pasos de migración y,
cuando sea viable, conservamos una alternativa durante al menos una versión
menor. Explicamos las excepciones urgentes de seguridad o de normativa.
La redacción, el HTML, las rutas con huella y los módulos internos pueden
cambiar. La API Python interna carece de garantía de estabilidad.

Mantenemos la última línea vigente, sin soporte prolongado ni plazos
garantizados. [Seguridad](SECURITY.md) también recibe avisos sobre versiones
anteriores. El paso a 1.0 requiere decisión expresa, pruebas del contrato
de compatibilidad y un ensayo de migración entre hitos. Desde 1.0 las
incompatibilidades incrementarán la versión mayor.

## Reproducir un diagnóstico

Anota SHA, entorno, fecha de evaluación, reglas ejecutadas y huellas de la
rueda y del [paquete](web/PAQUETE.json) utilizado. La edición de EN 16931,
los artefactos del CEN, SPFE y Pyodide tienen versiones propias.
`--version-reglas` se refiere a las reglas. El número del producto por sí
solo no acredita aceptación oficial, vigencia de anclas ni cobertura nacional.

## Publicar un hito

1. En un árbol limpio, construir una única rueda en dist. Verificar la suite,
   el montaje con `--exigir-paquete`, los ejemplos, el banco, el piloto,
   la privacidad y la vigencia de las fuentes. Revisar los cambios de resultado.
2. Con autorización, pasar la suite de GitHub en la rama de revisión y llevar
   ese mismo SHA a main. Verificar alojamiento, manifiesto, paquete y banco
   en producción. El aviso a IndexNow requiere autorización para la web.
3. Con autorización específica, crear la etiqueta anotada sobre ese SHA y
   enviarla sola. El gancho local requiere GitHub CLI y acceso a producción.
   Comprueba la versión, la suite de main, el despliegue, la rueda servida,
   el commit y la ausencia de la etiqueta remota. Si falla un control, parar.
4. Confirmar el destino remoto y la suite de la etiqueta antes de publicar
   las notas con fecha y SHA completo. GitHub ofrece el código fuente.
   No distribuimos instaladores ni publicamos en PyPI en esta fase.

Nunca mover ni reutilizar una etiqueta publicada. Si aparece un defecto,
advertirlo en el historial y preparar otra versión. El siguiente cambio de
la rueda tras un lanzamiento usará un número superior de desarrollo, por
ejemplo `0.2.1.dev0`. Una recuperación de producción pasa por los mismos
controles y exige revisar de nuevo la vigencia de las fuentes.
