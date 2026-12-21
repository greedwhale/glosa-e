"""Ejecuta el recorrido de Glosa-e contra una carpeta ya montada."""

from __future__ import annotations

import argparse
import json
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit

from herramientas.comparar_alojamiento import CONFIGURACION, cache_esperada
from herramientas.servir_sitio import ComoVercel

ESPERA = 90_000
PANTALLA = {"viewport": {"width": 390, "height": 844}}
RECUENTO = ("2 archivos con errores · 1 archivo sin errores en las comprobaciones realizadas · "
            "1 archivo sin comprobar")
REGLAS_DE_CACHE = json.loads(CONFIGURACION.read_text(encoding="utf-8"))["headers"]


class ServidorDePrueba(ComoVercel):
    def _sirve_wasm(self):
        return urlsplit(self.path).path.endswith("/pyodide.asm.wasm")

    def send_response(self, codigo, mensaje=None):
        if self.command == "GET" and self._sirve_wasm():
            self.server.descargas_wasm.append(codigo)
        super().send_response(codigo, mensaje)

    def copyfile(self, origen, destino):
        super().copyfile(origen, destino)
        if self._sirve_wasm():
            self.server.bytes_wasm += origen.tell()

    def end_headers(self):
        politica = cache_esperada(urlsplit(self.path).path, REGLAS_DE_CACHE)
        if politica:
            self.send_header("Cache-Control", politica)
        super().end_headers()

    def log_message(self, formato, *argumentos):
        pass


def _es_motor(url: str) -> bool:
    ruta = urlsplit(url).path
    return ruta.startswith(("/pyodide/", "/dist/")) or ruta == "/paquete.zip"


def probar_reintento(navegador, pantalla, origen, expect):
    contexto = navegador.new_context(**pantalla)
    try:
        pagina = contexto.new_page()
        peticiones = []
        pagina.on("request", lambda peticion: peticiones.append(peticion.url))
        pagina.goto(origen)
        ejemplo = pagina.get_by_role("button", name="Probar con una factura de ejemplo")
        expect(ejemplo).to_be_visible()
        pagina.locator("h1").first.click()
        assert not any(_es_motor(url) for url in peticiones), "Se descargó el motor antes de validar"
        fallos = []

        def cortar(ruta):
            fallos.append(ruta.request.url)
            ruta.abort()

        pagina.route(re.compile(r"/pyodide\.js(?:\?|$)"), cortar, times=1)
        if pantalla.get("has_touch"):
            ejemplo.tap()
        else:
            ejemplo.press("Enter")
        expect(pagina.get_by_role("heading", name="No se ha podido validar")).to_be_visible(timeout=ESPERA)
        assert len(fallos) == 1, "No se provocó el fallo de descarga"
        reintentar = pagina.get_by_role("button", name="Reintentar", exact=True)
        expect(reintentar).to_be_focused()
        expect(reintentar).to_have_accessible_description("No se pudo preparar el validador")
        reintentar.press("Enter")
        expect(pagina.locator(".es-ejemplo")).to_be_visible(timeout=ESPERA)
        titulo = pagina.get_by_role("heading", name=re.compile(r"^2 errores"))
        expect(titulo).to_be_focused()
        pagina.keyboard.press("Tab")
        corregir = pagina.get_by_role("button", name="Ver qué corregir")
        expect(corregir).to_be_focused()
        corregir.press("Enter")
        expect(pagina.locator(":focus")).to_contain_text("BR-CO-10")
        print("La primera acción arranca el motor y se recupera tras interrumpir la descarga.")
    finally:
        contexto.close()


def _fichero(nombre: str, datos: bytes, tipo: str = "application/xml") -> dict:
    return {"name": nombre, "mimeType": tipo, "buffer": datos}


def _validar_ejemplo(pagina, expect):
    pagina.get_by_role("button", name="Probar con una factura de ejemplo").click()
    expect(pagina.locator(".es-ejemplo")).to_be_visible(timeout=ESPERA)
    expect(pagina.locator("#informe h3").first).to_have_text(re.compile(r"^2 errores"))


def medir_cache(motor, ajustes, pantalla, nombre, origen, servidor, expect):
    def medir(contexto, etapa):
        antes = len(servidor.descargas_wasm)
        bytes_antes = servidor.bytes_wasm
        pagina = contexto.new_page()
        pagina.goto(origen)
        _validar_ejemplo(pagina, expect)
        codigos = [int(codigo) for codigo in servidor.descargas_wasm[antes:]]
        transferidos = servidor.bytes_wasm - bytes_antes
        print(f"{etapa}: {transferidos} bytes de WebAssembly, respuestas HTTP {codigos}")
        return codigos, transferidos

    ajustes = {**ajustes, **pantalla}
    with TemporaryDirectory(prefix="glosa-navegador-") as perfil:
        contexto = motor.launch_persistent_context(perfil, **ajustes)
        try:
            print(f"Navegador: {nombre} con perfil persistente temporal.")
            codigos, transferidos = medir(contexto, "Perfil nuevo")
            assert codigos == [200] and transferidos > 0, "Falta la descarga de control en frío"
            medir(contexto, "Segunda pestaña")
        finally:
            contexto.close()

        contexto = motor.launch_persistent_context(perfil, **ajustes)
        try:
            medir(contexto, "Tras cerrar y volver a abrir el navegador")
        finally:
            contexto.close()


def probar_limites(pagina, entrada, sitio, expect, portapapeles):
    """El perfil y los archivos sin comprobar se ven aun con las fichas cerradas."""
    base = (sitio / "ejemplos/caso-ubl-cuadre-corregido.xml").read_bytes()
    marca = b"urn:cen.eu:en16931:2017"
    peppol = base.replace(marca, marca + b"#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0", 1)
    assert peppol != base
    entrada.set_input_files([
        _fichero("perfil-privado.xml", peppol),
        _fichero("ilegible-privado.xml", b"<Invoice"),
        *[_fichero(f"base-privada-{n}.xml", base) for n in range(49)],
    ])
    cajas = pagina.locator("#documentos > details.documento")
    expect(cajas).to_have_count(51, timeout=ESPERA)
    expect(pagina.locator("#documentos > details[open]")).to_have_count(0)
    expect(cajas.nth(0).locator("summary")).to_contain_text("PERFIL-NO-MEDIDO")
    expect(cajas.nth(1).locator("summary")).to_contain_text("Archivo sin comprobar")
    expect(cajas.nth(2).locator("summary")).not_to_contain_text("PERFIL-NO-MEDIDO")
    cajas.first.locator("summary").click()
    expect(cajas.first.locator("details.alcance-factura li")).to_have_count(7)
    pagina.locator(".filtros-recuento [data-filtro=error]").click()
    limite = "Reglas del perfil sin comprobar (PERFIL-NO-MEDIDO) en 1 archivo."
    expect(pagina.locator("#recuento-lote .aclaracion-perfil")).to_have_text(limite)
    texto = pagina.locator("#recuento-texto").text_content()
    assert texto.startswith("Recuento de Glosa-e") and texto.count(limite) == 1
    assert "privad" not in texto and "urn:fdc" not in texto
    copia = pagina.locator("#copia-texto").text_content()
    grupos = ("Códigos que van siempre juntos (", "Combinaciones (")
    assert all(grupo in texto and grupo not in copia for grupo in grupos)
    assert copia == "\n\n".join(
        bloque for bloque in texto.split("\n\n") if not bloque.startswith(grupos)
    )
    assert copia.count(limite) == 1 and "privad" not in copia and "urn:fdc" not in copia
    if portapapeles:
        pagina.locator("#copiar-recuento").click()
        expect(pagina.locator("#recuento-copiado")).to_contain_text("Copiado")
        assert pagina.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n") == copia
    pagina.evaluate("""() => Object.defineProperty(navigator, "clipboard", {
        configurable: true, value: {writeText: () => Promise.reject(new Error("Denegado"))}
    })""")
    pagina.locator("#copiar-recuento").click()
    expect(pagina.locator("#recuento-copiado")).to_contain_text("El texto está seleccionado")
    assert pagina.evaluate("window.getSelection().toString()") == copia
    pagina.evaluate("delete navigator.clipboard")
    print("51 fichas cerradas, perfil parcial y archivo ilegible identificados, filtro y recuento verificados.")


def probar_recorrido(navegador, pantalla, origen, sitio, expect, portapapeles, descargas_wasm):
    contexto = navegador.new_context(**pantalla, color_scheme="light")
    if portapapeles:
        contexto.grant_permissions(["clipboard-read", "clipboard-write"], origin=origen)
    try:
        pagina = contexto.new_page()
        peticiones = []
        contexto.on("request", lambda peticion: peticiones.append((peticion.method, peticion.url)))
        pagina.goto(origen)
        descargas_antes = len(descargas_wasm)
        _validar_ejemplo(pagina, expect)
        assert descargas_wasm[descargas_antes:] == [200], "El arranque frío no descargó el WebAssembly"
        descargas_antes = len(descargas_wasm)
        segunda_pestana = contexto.new_page()
        segunda_pestana.goto(origen)
        _validar_ejemplo(segunda_pestana, expect)
        segunda_pestana.close()
        # Algunas cargas del motor no aparecen entre los recursos de la página.
        nuevas_descargas = descargas_wasm[descargas_antes:]
        print(f"WebAssembly: 1 descarga completa en frío y "
              f"{nuevas_descargas.count(200)} al validar en la segunda pestaña "
              f"({nuevas_descargas.count(304)} revalidaciones HTTP 304).")
        xml = (sitio / "ejemplos/f-0006.xml").read_bytes()
        edifact = (sitio / "ejemplos/edi-0001.edi").read_bytes()
        antes = len(peticiones)
        entrada = pagina.locator("#fichero")
        entrada.set_input_files([
            _fichero("factura-prueba.xml", xml),
            _fichero("duplicado-prueba.xml", xml),
            _fichero("ilegible-prueba.xml", b"<Invoice>"),
            _fichero("edi-prueba.edi", edifact, "text/plain"),
        ])
        expect(pagina.get_by_text("ilegible-prueba.xml", exact=True)).to_be_visible(timeout=ESPERA)
        expect(pagina.locator(".recuento-total")).to_have_text(RECUENTO)
        if portapapeles:
            pagina.get_by_role("button", name="Copiar el recuento").click()
            expect(pagina.locator("#recuento-copiado")).to_contain_text("Copiado")
            texto = pagina.evaluate("navigator.clipboard.readText()")
            assert RECUENTO in texto and "CU-10" in texto and "-prueba." not in texto
        pagina.evaluate("""() => Object.defineProperty(navigator, "clipboard", {
            configurable: true, value: {writeText: () => Promise.reject(new Error("Denegado"))}
        })""")
        pagina.get_by_role("button", name="Copiar diagnóstico", exact=True).click()
        expect(pagina.locator("#diagnostico-copiado")).to_contain_text("El texto está seleccionado")
        seleccionado = pagina.evaluate("window.getSelection().toString()")
        assert "Diagnóstico de Glosa-e" in seleccionado and "CU-10" in seleccionado
        assert "-prueba." not in seleccionado
        pagina.evaluate("delete navigator.clipboard")
        probar_limites(pagina, entrada, sitio, expect, portapapeles)
        # Si la segunda lectura falla, la primera factura ya está en el disco
        # virtual. El error debe llegar intacto y la siguiente entrada ir limpia.
        assert pagina.evaluate("""async () => {
            const primero = new File(["testigo"], "primero.xml");
            const segundo = new File([], "segundo.xml");
            segundo.arrayBuffer = async () => { throw Error("lectura interrumpida"); };
            try {
                await Glosa.validar([primero, segundo]);
            } catch (error) {
                return error.message === "lectura interrumpida" &&
                    pyodide.FS.readdir("/entrada").every(n => n === "." || n === "..");
            }
            return false;
        }"""), "La lectura interrumpida dejó archivos o perdió el error original"
        assert peticiones[antes:] == [], "El lote o sus botones hicieron peticiones durante la lectura"

        # Se elige un archivo de disco como en el selector del navegador.
        with TemporaryDirectory(prefix="glosa-sin-red-") as carpeta:
            fichero_sin_red = Path(carpeta) / "sin-red.xml"
            fichero_sin_red.write_bytes(xml)
            webkit = navegador.browser_type.name == "webkit"
            http = re.compile(r"^https?://")
            # En WebKit para Windows, set_offline bloquea hasta la lectura de un
            # Blob local en una página vacía. Cortamos solo el tráfico HTTP(S).
            if webkit:
                contexto.route(http, lambda ruta: ruta.abort())
            else:
                contexto.set_offline(True)
            assert pagina.evaluate("fetch('./?control-sin-red', {cache: 'no-store'})"
                                   ".then(() => false, () => true)"), "La petición de control llegó al servidor"
            antes = len(peticiones)
            entrada.set_input_files(fichero_sin_red)
            expect(pagina.locator("#informe .de")).to_have_text("sin-red.xml", timeout=ESPERA)
            expect(pagina.locator("#informe h3").first).to_have_text(re.compile(r"^2 errores"))
            assert peticiones[antes:] == [], "La validación sin red intentó hacer peticiones"
            if webkit:
                contexto.unroute(http)
            else:
                contexto.set_offline(False)

        pagina.get_by_role("button", name="Tema oscuro").click()
        expect(pagina.locator("html")).to_have_attribute("data-tema", "oscuro")
        pagina.reload()
        expect(pagina.locator("html")).to_have_attribute("data-tema", "oscuro")
        assert {urlsplit(url).netloc for _, url in peticiones} == {urlsplit(origen).netloc}
        modo = "copia real y alternativa manual" if portapapeles else "alternativa manual"
        red = "tráfico HTTP(S) bloqueado" if webkit else "conexión desactivada"
        print(f"Lote mixto con el motor cargado, validación con {red}, {modo} y tema comprobados.")
    finally:
        contexto.close()


def main() -> int:
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("sitio", type=Path)
    analizador.add_argument("--navegador", choices=("edge", "chromium", "firefox", "webkit"),
                            default="edge")
    analizador.add_argument("--medir-cache", action="store_true",
                            help="mide el WebAssembly con un perfil persistente temporal")
    analizador.add_argument("--iphone", action="store_true",
                            help="emula un iPhone 13 con WebKit")
    opciones = analizador.parse_args()
    if opciones.iphone and opciones.navegador != "webkit":
        analizador.error("--iphone requiere --navegador webkit")
    sitio = opciones.sitio.resolve()
    if not (sitio / "dist/rueda.json").is_file():
        analizador.error("la carpeta debe contener un sitio montado con --exigir-paquete")
    try:
        from playwright.sync_api import expect, sync_playwright
    except ModuleNotFoundError:
        analizador.error("instala playwright==1.62.0 para ejecutar este recorrido")

    manejador = partial(ServidorDePrueba, directory=str(sitio))
    with ThreadingHTTPServer(("127.0.0.1", 0), manejador) as servidor:
        servidor.descargas_wasm = []
        servidor.bytes_wasm = 0
        hilo = Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        origen = f"http://127.0.0.1:{servidor.server_port}"
        try:
            with sync_playwright() as playwright:
                familia = "chromium" if opciones.navegador == "edge" else opciones.navegador
                ajustes = {"channel": "msedge"} if opciones.navegador == "edge" else {}
                motor = getattr(playwright, familia)
                pantalla = PANTALLA
                if opciones.iphone:
                    pantalla = playwright.devices["iPhone 13"].copy()
                    pantalla.pop("default_browser_type")
                    ancho = pantalla["viewport"]["width"]
                    alto = pantalla["viewport"]["height"]
                    print(f"iPhone 13 emulado: {ancho} × {alto} px y entrada táctil.")
                if opciones.medir_cache:
                    medir_cache(motor, ajustes, pantalla, opciones.navegador, origen, servidor, expect)
                    return 0
                navegador = motor.launch(**ajustes)
                try:
                    print(f"Navegador: {opciones.navegador} {navegador.version}")
                    probar_reintento(navegador, pantalla, origen, expect)
                    servidor.descargas_wasm.clear()
                    probar_recorrido(navegador, pantalla, origen, sitio, expect, familia == "chromium",
                                     servidor.descargas_wasm)
                finally:
                    navegador.close()
        finally:
            servidor.shutdown()
            hilo.join()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
