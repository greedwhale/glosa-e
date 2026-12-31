"""Fechas para España y revisión semanal de fuentes. El montaje no consulta la red."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, timedelta
from html import escape
from pathlib import Path

from validador import guia

FICHERO = "revision-es.json"
DIAS = 7
# Sello del registro completo tras contrastar los apartados con las fuentes.
# Una nueva observación no renueva por sí sola el visto bueno editorial.
APROBADA = "748dd31621bf77e84ee6b4e8d33ddef9a88084e259d241a8c91fb8c590b534d9"


def huella(texto: str) -> str:
    """Texto visible del apartado indicado, sin diferencias de espacios o saltos."""
    if not texto.strip():
        raise ValueError("El apartado no tiene texto.")
    return hashlib.sha256(" ".join(texto.split()).encode()).hexdigest()


def sello(registro: dict) -> str:
    return hashlib.sha256(json.dumps(registro, sort_keys=True).encode()).hexdigest()


def comprobar(registro: dict, hoy: date, lecturas: dict[str, str] | None = None) -> date:
    if sello(registro) != APROBADA:
        raise guia.GuiaMal("Ha cambiado la revisión de España. Contrasta las fuentes antes de aprobarla.")
    leida = date.fromisoformat(registro["revision"])
    if not leida <= hoy <= leida + timedelta(days=DIAS):
        raise guia.GuiaMal(f"Estado de España fuera del plazo de siete días. Última revisión {leida}.")
    if lecturas is not None:
        for clave, dato in registro["fuentes"].items():
            if not lecturas.get(clave, "").strip() or huella(lecturas[clave]) != dato["sha256"]:
                raise guia.GuiaMal(f"Falta o cambió el texto de {clave} en {dato['url']}. Revisa el apartado.")
    return leida


def revisar(web: Path, hoy: date | None = None) -> dict | None:
    """Las plantillas de prueba mínimas carecen de la página y del registro."""
    ruta = web / FICHERO
    sobre = web / "sobre.html"
    if not ruta.exists() and not (sobre.exists() and "./espana.html" in sobre.read_text("utf-8")):
        return None
    try:
        registro = json.loads(ruta.read_text("utf-8"))
    except (OSError, ValueError) as error:
        raise guia.GuiaMal(f"Falta el registro válido de España en {ruta}.") from error
    comprobar(registro, hoy or date.today())
    return registro


def hitos():
    """Fecha del evento, clave estable, título, alcance, fuente."""
    return [
        (guia.FECHA_SOLUCION, "spfe", "Solución pública de la AEAT",
         "Fecha límite prevista para que esté disponible. Las pruebas técnicas son otra fase.", "orden"),
        (guia.FECHA_GRANDES, "tramo-1", "Primer tramo entre empresas",
         "Para quienes superaron los 8 millones de euros de volumen de operaciones en el año natural anterior.", "rd"),
        (guia.FECHA_GRANDES, "plataformas", "Plataformas privadas de intercambio",
         "Copia fiel, interconexión y requisitos para operar según la disposición final cuarta, apartado 2.", "rd"),
        (guia.FECHA_RESTO - timedelta(days=1), "sif", "Último día previo al plazo de los sistemas",
         f"Los usuarios del artículo 3.1 del RD 1007/2023 deben tener adaptados sus sistemas antes del {guia._en_letra(guia.FECHA_RESTO)}. Los productores y comercializadores tienen reglas propias.", "aeat"),
        (guia.FECHA_RESTO, "tramo-2", "Segundo tramo entre empresas",
         "Para el resto de empresarios y profesionales incluidos, también si alcanzaron exactamente 8 millones de euros.", "rd"),
        (guia.FECHA_ESTADOS, "estados", "Comunicación de estados en el régimen transitorio",
         "Para personas físicas y entidades en atribución de rentas en el IRPF que no superaron los 8 millones de euros en el año natural anterior. Solo se aplaza la comunicación de estados.", "rd"),
    ]


def _plegar(linea: str) -> list[str]:
    """RFC 5545. El espacio de continuación también ocupa un octeto."""
    partes = [""]
    for caracter in linea:
        if len((partes[-1] + caracter).encode()) > 75:
            partes.append(" ")
        partes[-1] += caracter
    return partes


def calendario(registro: dict) -> bytes:
    revision = date.fromisoformat(registro["revision"])
    limite = revision + timedelta(days=DIAS)
    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Glosa-e//Fechas ES//ES", "CALSCALE:GREGORIAN"]
    for dia, clave, titulo, alcance, fuente in hitos():
        texto = (f"España. {alcance} Referencia revisada el {revision}. "
                 f"Revisar de nuevo tras el {limite}. Confirma el ámbito y las excepciones en la fuente.")
        lineas.extend([
            "BEGIN:VEVENT", f"UID:es-{clave}@glosa-e.com",
            f"DTSTAMP:{revision:%Y%m%d}T000000Z", f"SEQUENCE:{revision:%Y%m%d}",
            f"DTSTART;VALUE=DATE:{dia:%Y%m%d}", f"DTEND;VALUE=DATE:{dia + timedelta(days=1):%Y%m%d}",
            "TRANSP:TRANSPARENT", f"SUMMARY:ES · {titulo}",
            "DESCRIPTION:" + texto.replace(",", r"\,").replace(";", r"\;"),
            "URL:" + registro["fuentes"][fuente]["url"], "END:VEVENT"])
    lineas.append("END:VCALENDAR")
    return ("\r\n".join(p for linea in lineas for p in _plegar(linea)) + "\r\n").encode()


def pagina(base: str, registro: dict) -> str:
    revision = date.fromisoformat(registro["revision"])
    limite = revision + timedelta(days=DIAS)

    def enlace(clave, texto):
        url = escape(registro["fuentes"][clave]["url"], quote=True)
        return f'<a href="{url}">{texto}</a>'

    filas = "".join(
        f'<li><time datetime="{dia}">{guia._en_letra(dia)}</time><div><b>{titulo}</b>'
        f'<p>{detalle} {enlace(fuente, "Ver fuente")}</p></div></li>'
        for dia, _, titulo, detalle, fuente in hitos())
    contenido = f"""<main>
  <div class="envoltorio agenda-es">
    <div class="portada">
      <p class="rotulo">España · Facturación entre empresas</p>
      <h1>Fechas de la factura electrónica</h1>
      <p class="entrada">Comprueba qué fecha corresponde a tu actividad. Adaptar el programa y empezar a emitir facturas electrónicas son obligaciones distintas.</p>
    </div>
    <aside class="corte" aria-label="Fecha de revisión">
      <b>Fuentes revisadas el {guia._en_letra(revision)}</b>
      <p>Próxima revisión a más tardar el {guia._en_letra(limite)}. <a href="#estado">Consultar las fuentes</a></p>
      <p id="aviso-es" role="status">Referencia fechada. Confirma los plazos en las fuentes oficiales.</p>
      <a id="descarga-es" hidden href="./fechas-espana.ics" download>Guardar las seis fechas en el calendario (.ics)</a>
    </aside>
    <article>
      <h2>Qué fecha te afecta</h2>
      <p>Estas fechas generales se aplican a operaciones incluidas en el Real Decreto 238/2026. Comprueba el ámbito y las excepciones en los artículos 3 y 4 antes de decidir.</p>
      <ol class="hitos">{filas}</ol>
      <h2 id="estado">Qué está publicado</h2>
      <p>La publicación de una norma, su entrada en vigor y el día en que empieza a exigirse una obligación pueden ser fechas distintas.</p>
      <h3>BOE · Factura entre empresas</h3>
      <p>El {enlace("rd","Real Decreto 238/2026")} se publicó el 31 de marzo de 2026 y entró en vigor el 20 de abril. Los plazos de 12 y 24 meses se cuentan desde la entrada en vigor de la {enlace("orden","Orden HAC/1028/2026")}, publicada el 5 de octubre de 2026 y vigente desde el {guia._en_letra(guia.ORDEN_EN_VIGOR)}.</p>
      <h3>BOE · Sistemas de facturación</h3>
      <p>El {enlace("sif","Real Decreto-ley 43/2026")} se publicó el 25 de noviembre de 2026 y entró en vigor el 26 de noviembre. La Diputación Permanente del Congreso lo convalidó el 22 de diciembre de 2026. El BOE publicó el {enlace("convalidacion","acuerdo de convalidación")} el 24 de diciembre.</p>
      <p>La convalidación mantiene el plazo de la disposición final primera. Según la {enlace("aeat","aclaración de la AEAT")}, los usuarios del artículo 3.1 del RD 1007/2023 deben tener sus sistemas adaptados antes del {guia._en_letra(guia.FECHA_RESTO)}.</p>
      <h3>AEAT · Pruebas de integración</h3>
      <p>El {enlace("spfe","catálogo de servicios web (PDF)")} consultado es la versión 0.1.7 del 30 de noviembre de 2026. El <a href="https://sede.agenciatributaria.gob.es/Sede/iva/factura-electronica/informacion-tecnica/descripcion-servicios-web.html">portal técnico</a> distingue las pruebas de la puesta en servicio. Confirma el entorno antes de enviar una factura.</p>
      <h3>CEN · Norma y reglas de validación</h3>
      <p>La Comisión Europea informó de la {enlace("cen","revisión EN 16931-1:2026")}. Glosa-e contrasta UBL y CII con los {enlace("reglas","artefactos 1.3.17")} de la edición anterior. La cobertura de la nueva edición queda por comprobar.</p>
      <p><a href="./sobre.html#cobertura">Ver qué comprueba el validador</a> · <a href="./#tab-preparar">Preparar una prueba</a></p>
    </article>
  </div>
  <script>
  (() => {{
    const aviso = document.getElementById("aviso-es");
    const enlace = document.getElementById("descarga-es");
    const inicio = Date.parse("{revision}T00:00:00Z");
    const fin = Date.parse("{limite + timedelta(days=1)}T00:00:00Z");
    let reloj;
    function revisar() {{
      clearTimeout(reloj);
      const ahora = Date.now();
      const valida = ahora >= inicio && ahora < fin;
      enlace.hidden = !valida;
      aviso.textContent = valida
        ? "El calendario es una copia. Los cambios posteriores no se añaden solos."
        : "Revisión pendiente. Consulta las fuentes antes de usar estas fechas.";
      if (valida) reloj = setTimeout(revisar, Math.min(86400000, fin - ahora));
    }}
    revisar();
    window.addEventListener("pageshow", revisar);
    document.addEventListener("visibilitychange", revisar);
  }})();
  </script>
</main>"""
    estilo = """
.agenda-es { max-width: 52rem; padding-bottom: 3rem; }
.agenda-es .corte { border-left: .22rem solid var(--acento); padding: 1rem 1.3rem; background: var(--panel-2); }
.agenda-es .corte p { margin: .4rem 0; color: var(--tinta-2); }
.agenda-es .hitos { padding: 0; list-style: none; }
.agenda-es .hitos li { display: grid; grid-template-columns: 12rem 1fr; gap: 1.2rem; padding: 1rem 0; border-bottom: 1px solid var(--borde); }
.agenda-es time { color: var(--acento); font-weight: 600; }
.agenda-es li p { margin: .4rem 0 0; }
.agenda-es #estado { scroll-margin-top: 7rem; }
@media (max-width: 42rem) { .agenda-es .hitos li { grid-template-columns: 1fr; gap: .4rem; } }
"""
    if base.count("<main>") != 1 or base.count("</main>") != 1:
        raise guia.GuiaMal("Falta el marco de la página española.")
    base = base[:base.index("<main>")] + contenido + base[base.index("</main>")+7:]
    base = re.sub(r"<title>.*?</title>", "<title>España · Fechas y normativa de factura electrónica · Glosa-e</title>", base)
    base = re.sub(r'<meta name="description" content="[^"]*">',
                  '<meta name="description" content="Calendario español de factura electrónica entre empresas y sistemas de facturación. Fuentes del BOE, la AEAT y la Comisión Europea.">', base)
    return base.replace("</head>", "<style>" + estilo + "</style>\n</head>")
