"""Nombres públicos y destinos estables de la navegación y del guía."""

GUIAS = "Guías y casos"
CAMBIOS = "Cambios del validador"
DESCRIPCION_CAMBIOS = "Consulta qué comprobaciones se añadieron, cambiaron o retiraron y desde cuándo."
DESCRIPCION_GUIAS = "Aprende a interpretar un informe y a repetir las pruebas con ejemplos."
BOLETIN = "https://www.linkedin.com/newsletters/7526243401491726336/"
DESTINOS = {
    "bitacora": (GUIAS, "./bitacora", DESCRIPCION_GUIAS, ("blog", "artículos", "guías y casos prácticos")),
    "novedades": (CAMBIOS, "./novedades", DESCRIPCION_CAMBIOS, ("novedades", "cambios")),
    "preguntas": ("Preguntas frecuentes", "./#preguntas", "Consulta respuestas sobre archivos, privacidad e informes.", ("faq",)),
    "cobertura": ("Cobertura", "./sobre#cobertura", "Consulta los formatos y perfiles que comprueba el validador.", ("cobertura europea",)),
    "preparar": ("Prepararme", "./#tab-preparar", "Elige los países para ver las pruebas técnicas disponibles.", ("preparar una operación", "requisitos por país")),
    "contacto": ("Contacto", "./#contacto", "Elige correo, redes o boletín. Evita enviar facturas reales.", ("escribir por correo",)),
    "glosa": ("Qué es una glosa", "./sobre#glosa", "Una glosa es una explicación breve. Aquí explica el significado de un código.", ("por qué se llama así",)),
    "incidencias": ("Catálogo de códigos", "./incidencias", "Busca el código y comprueba el origen del mensaje.", ("catálogo",)),
    "banco": ("Banco de pruebas", "./banco", "Ejecuta las pruebas del validador en tu navegador.", ()),
}
