# -*- coding: utf-8 -*-
"""El guía: lo que contesta, de dónde lo saca y a dónde manda.

Las consultas territoriales tienen resultados fijados antes de buscar.
Se prueban en Python y, si hay Node.js, también con el buscador de la web.
En el navegador, #comprobar-guia repite las comprobaciones de guia.json.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from validador import bitacora, guia, pagina_incidencias
from validador.codigos import codigos_del_paquete

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "web"
ASISTENTE = WEB / guia.CODIGO


def _armar(correo: str = "alguien@example.org") -> dict:
    return guia.armar(
        WEB, codigos_del_paquete(), bitacora.leer_entradas(WEB / bitacora.CARPETA),
        pagina_incidencias.nombre_de, pagina_incidencias.NOMBRE, correo)


@pytest.fixture(scope="module")
def datos() -> dict:
    return _armar()


def _ids(datos: dict, consulta: str) -> list[str]:
    return [datos["fichas"][n]["id"] for n in guia.buscar(datos, consulta)]


# --- Lo que contesta -------------------------------------------------------------


# Esta lista es independiente del patrón del buscador. Si se pierde un país
# en el índice, su prueba debe seguir ejecutándose.
PAISES_UE = (
    "Alemania", "Austria", "Bélgica", "Bulgaria", "Chequia", "Chipre", "Croacia",
    "Dinamarca", "Eslovaquia", "Eslovenia", "España", "Estonia", "Finlandia",
    "Francia", "Grecia", "Hungría", "Irlanda", "Italia", "Letonia", "Lituania",
    "Luxemburgo", "Malta", "Países Bajos", "Polonia", "Portugal", "Rumanía", "Suecia",
)
CONSULTAS_UE = [
    (pregunta.format(pais), [destino] if pais == "España" else [])
    for pregunta, destino in (
        ("¿Cuándo es obligatoria la factura electrónica en {}?", "tema-fechas"),
        ("¿Cómo recibir facturas en {}?", "pagina-preparar"),
        ("¿Cuándo tengo que emitir facturas electrónicas en {}?", "tema-fechas"),
    )
    for pais in PAISES_UE
]
CASOS_DE_CONTEXTO = [
    ("¿Cuándo es obligatoria la factura electrónica?", ["tema-fechas"]),
    ("¿Cómo recibir facturas?", ["pagina-preparar"]),
    ("¿Cómo podemos recibir facturas?", ["pagina-preparar"]),
    ("¿Cómo podemos recibir facturas en Alemania?", []),
    ("¿Cuándo tengo que emitir facturas electrónicas?", ["tema-fechas"]),
    ("¿Cuándo es obligatoria en ES?", ["tema-fechas"]),
    ("¿Cuándo es obligatoria en España y Portugal?", []),
    ("¿Cómo recibir facturas de Francia en España?", []),
    ("¿Cuándo tengo que emitir facturas electrónicas en España y DE?", []),
    ("¿Cómo recibir facturas en Deutschland?", []),
    ("¿Cuándo es obligatoria en Belgique?", []),
    ("¿Cómo recibir facturas en Nederland?", []),
    ("¿Cuándo es obligatoria en DE?", []),
    ("¿Cómo recibir facturas en FR?", []),
    ("¿Cuándo tengo que emitir facturas electrónicas en PT?", []),
    ("¿Cuándo es obligatoria en República Checa?", []),
    ("¿Cuándo es obligatoria la factura de mi empresa?", ["tema-fechas"]),
    ("¿Qué significa BR-CO-10 en DE?", ["BR-CO-10"]),
    ("BR-CO-9999 en España", []),
    ("BR-CO-9999 y BR-CO-10 en Alemania", ["BR-CO-10"]),
]


class TestConsultasTerritoriales:
    def test_cubre_las_tres_preguntas_en_los_27_paises(self):
        assert len(set(PAISES_UE)) == 27
        assert len(dict(CONSULTAS_UE)) == 81

    @pytest.mark.parametrize("consulta, esperadas", CONSULTAS_UE + CASOS_DE_CONTEXTO)
    def test_destino_y_alcance(self, datos, consulta, esperadas):
        assert _ids(datos, consulta) == esperadas, consulta
        if not esperadas:
            # Un territorio sin cobertura debe activar la explicación de
            # límites. Un código desconocido tiene su propio aviso.
            if "BR-CO-9999" not in consulta:
                assert re.search(datos["otros_territorios"], guia._sin_acentos(consulta))
            return
        ficha = datos["fichas"][guia.buscar(datos, consulta)[0]]
        if esperadas == ["tema-fechas"]:
            # Incluso sin país escrito, la web debe pedir confirmación
            # antes de mostrar cualquier plazo.
            assert ficha["ambito"] == "ES"
            assert ficha["vence"] == datos["vence_es"]
            assert dt.date.fromisoformat(ficha["vence"]) >= dt.date.today()
            assert {guia.RD[1], guia.ORDEN[1]} <= {url for _, url in ficha["fuentes"]}
        elif esperadas == ["pagina-preparar"]:
            assert ficha["url"] == "./#tab-preparar"
            assert not ficha.get("ambito")
            assert 'value="recibir"' in (WEB / "index.html").read_text(encoding="utf-8")

    def test_buscador_de_la_web(self, datos):
        node = shutil.which("node")
        if not node:
            pytest.skip("Hace falta Node.js para probar el buscador del Guía")
        # Cargar las funciones reales sin crear la interfaz ni acceder a la red.
        js = ASISTENTE.read_text(encoding="utf-8")
        buscador = js[js.index("function tiene("):js.index("const raizDelGuia =")]
        programa = """
        const [datos, preguntas] = JSON.parse(require("fs").readFileSync(0, "utf8"));
        datos.lasVacias = new Set(datos.vacias);
        datos.lasPropias = new Set(datos.propias);
        """ + buscador + """
        const resultados = preguntas.map(p => buscar(p).map(n => datos.fichas[n].id));
        process.stdout.write(JSON.stringify(resultados));
        """
        casos = CONSULTAS_UE + CASOS_DE_CONTEXTO
        ejecucion = subprocess.run(
            [node, "-e", programa], input=json.dumps([datos, [p for p, _ in casos]]),
            capture_output=True, encoding="utf-8", timeout=30, check=True)
        for (pregunta, esperado), resultado in zip(casos, json.loads(ejecucion.stdout), strict=True):
            assert resultado == esperado, pregunta


class TestLoQueContesta:
    def test_un_codigo_nombrado_gana_a_todo_lo_demas(self, datos):
        assert _ids(datos, "qué significa br-co-10") == ["BR-CO-10"]
        assert _ids(datos, "¿Cuándo es obligatoria en España?") == ["tema-fechas"]
        # Un país descarta un plazo español, pero no una consulta técnica exacta.
        for pais in ("Alemania", "Portugal y España", "Suiza", "Reino Unido", "Francia"):
            assert not _ids(datos, "¿Cuándo es obligatoria la factura electrónica en " + pais + "?"), pais
            assert _ids(datos, "Qué significa BR-CO-10 en " + pais) == ["BR-CO-10"], pais

    def test_varios_codigos_salen_en_el_orden_en_que_se_nombran(self, datos):
        assert _ids(datos, "tengo FIRMA-CADUCADA y luego BR-CO-10, y otra vez "
                           "firma-caducada") == ["FIRMA-CADUCADA", "BR-CO-10"]

    @pytest.mark.parametrize("consulta, primera", [
        ("¿desde cuándo es obligatoria?", "tema-fechas"),
        ("me rechazan la factura por el IVA", "uso-rechazo-iva"),
        ("¿esto certifica que mi factura es válida?", "pregunta-certifica"),
        ("mis datos se suben a algun sitio", "pregunta-sube"),
        ("como te contacto", "pagina-legal"),
        ("certificado revocado", "REVOCADO"),
        ("que es una glosa", "pagina-glosa"),
        ("¿sirve para VeriFactu?", "sobre-no-hace"),
    ])
    def test_la_primera_respuesta_es_la_que_toca(self, datos, consulta, primera):
        assert _ids(datos, consulta)[0] == primera

    @pytest.mark.parametrize("consulta", [
        "", "   ", "hola", "receta de paella valenciana",
        "que pasa si no cumplo",
    ])
    def test_cuando_no_sabe_no_contesta(self, datos, consulta):
        """Es la mitad de la promesa de la página: si no encuentra, lo dice."""
        assert guia.buscar(datos, consulta) == []

    def test_nunca_da_mas_que_la_respuesta_y_sus_alternativas(self, datos):
        for consulta in ("iva", "firma", "nif", "factura electronica obligatoria"):
            assert len(guia.buscar(datos, consulta)) <= 1 + guia.OTRAS

    def test_facturae_no_se_confunde_con_factura(self):
        assert guia.trocear("Facturae") == ["facturae"]
        assert guia.trocear("facturas") != guia.trocear("Facturae")

    def test_los_acentos_y_las_mayusculas_no_cambian_la_pregunta(self):
        assert guia.trocear("¿Cuándo OBLIGA?") == guia.trocear("cuando obliga")

    def test_un_codigo_se_lee_entero_aunque_lleve_guiones(self):
        assert guia.trocear("BR-CO-10") == ["brco10"]

    def test_la_primera_respuesta_distingue_codigo_plazo_y_ayuda(self, datos):
        casos = {
            "Como saber lo que significa cada código que sale después de validar mi factura?":
                ["pagina-incidencias"],
            "¿Dónde veo el significado de los avisos?": ["pagina-incidencias"],
            "Tengo unos códigos en el resultado, ¿cómo los interpreto?": ["pagina-incidencias"],
            "qué significa BR CO 10": ["BR-CO-10"],
            "qué significa BR‑CO‑10": ["BR-CO-10"],
            "Me sale SPFE-IDEN-02": ["SPFE-IDEN-02"],
            "SPFE-ACUSE-RECHAZADA y SPFE IDEN 02": ["SPFE-ACUSE-RECHAZADA", "SPFE-IDEN-02"],
            "qué significa BR-CO-9999": [],
            "hasta cuándo puedo rechazar una factura": ["tema-plazo-rechazo"],
            "rechazo de factura": [],
            "no me abre el PDF": [],
            "¿Qué significa el error 4028?": ["pregunta-spfe-4028"],
            "La solicitud de descarga es demasiado reciente.": ["pregunta-spfe-4028"],
            "4028=La solicitud de descarga es demasiado reciente.": ["pregunta-spfe-4028"],
            "¿Qué significa 4028?": ["pregunta-spfe-4028"],
            "4028,00 EUR": [],
            "4028.00 EUR": [],
            "¿Por qué la factura todavía no está disponible para su descarga?": ["pregunta-spfe-4028"],
            "¿Un SOAP Fault significa que la AEAT rechazó mi factura?": ["pregunta-spfe-soap"],
            "¿Qué hago si recibo env:Sender?": ["pregunta-spfe-soap"],
            "¿Qué significa env:Receiver?": ["pregunta-spfe-soap"],
            "¿Qué hago con un error técnico 5XXX de la AEAT?": ["pregunta-spfe-soap"],
            "¿Por qué dos validadores dan resultados distintos con el mismo XML?":
                ["pregunta-validadores-distintos"],
            "Otro validador me da errores diferentes para la misma factura":
                ["pregunta-validadores-distintos"],
            "¿Por qué Phorm y Glosa-e no coinciden al validar mi factura?":
                ["pregunta-validadores-distintos"],
            "¿Por qué sale PERFIL-NO-MEDIDO en Peppol?": ["PERFIL-NO-MEDIDO"],
            "como saber si mi factura cumple con hacienda?": ["uso-validar"],
            "¿Cómo compruebo si mi factura cumple con la AEAT?": ["uso-validar"],
            "validar factura": ["uso-validar"],
            "verificar una factura electrónica": ["uso-validar"],
            "cómo verificar el XML": ["uso-validar"],
            "revisar si una factura está bien": ["uso-validar"],
            "¿cumple con la EN 16931?": ["uso-validar"],
            "la factura es deducible": ["uso-validar"],
            "guardáis mis facturas": ["pregunta-sube"],
            "no quiero enviar mi factura": ["pregunta-sube"],
            "cómo sé si la firma es válida": ["pregunta-firma"],
            "mi programa rechaza la factura por el IVA": ["uso-rechazo-iva"],
            "estoy obligado a facturar electrónicamente": ["tema-ambito"],
            "¿desde cuándo es obligatoria la factura electrónica?": ["tema-fechas"],
            "puedo subir un PDF": ["pregunta-formatos"],
            "quiero una pizza con IVA": [],
        }
        for consulta, fichas in casos.items():
            assert _ids(datos, consulta) == fichas, consulta
        assert "pagina-incidencias" not in _ids(datos, "qué significa el código QR")
        assert "pagina-incidencias" not in _ids(datos, "dónde veo el código postal")

    def test_un_codigo_de_la_aeat_conserva_los_mensajes_y_la_fuente(self, datos):
        from validador import errores_de_la_aeat

        codigo = "SPFE-CORE-18"
        ficha = datos["fichas"][datos["referencias"][codigo]]
        assert ficha["mensajes"] == list(errores_de_la_aeat.REGLAS[codigo])
        assert ficha["fuentes"][0][1].endswith("/errores_negocio.properties")
        assert ficha["url"] == "./incidencias#rechazo-SPFE-CORE-18"
        compartido = datos["fichas"][datos["referencias"]["BR-01"]]
        assert compartido["tipo"] == "codigo"
        assert compartido["rechazo_aeat"] == "./incidencias#rechazo-BR-01"
        assert guia._referencias(datos, "BR-CO-9999, BR CO 10 y BR-CO-10") == [
            "BR-CO-9999", "BR-CO-10"]


# --- De dónde lo saca ------------------------------------------------------------


class TestDeDondeLoSaca:
    def test_cada_codigo_del_catalogo_tiene_su_ficha(self, datos):
        codigos = {c.codigo for c in codigos_del_paquete()}
        assert set(datos["codigos"]) == codigos
        for codigo, n in datos["codigos"].items():
            assert datos["fichas"][n]["id"] == codigo
        ficha = datos["fichas"][datos["codigos"]["BR-01"]]
        assert ficha["rechazo_aeat"] and ficha["mensajes_aeat"]

    def test_ninguna_ficha_sale_vacia(self, datos):
        cojas = [f["id"] for f in datos["fichas"]
                 if not (f["titulo"] and f["texto"] and f["pie"])]
        assert not cojas, f"fichas a las que les falta algo que enseñar: {cojas}"

    def test_cada_ficha_lleva_a_su_pagina_o_cita_su_fuente(self, datos):
        """Los temas no tienen página en el sitio: su salida es el BOE. Todo lo
        demás se lee entero en la página de la que sale."""
        for ficha in datos["fichas"]:
            if ficha["tipo"] == "tema":
                assert ficha["fuentes"] and not ficha.get("url"), ficha["id"]
            else:
                assert ficha["url"] and ficha["enlace"], ficha["id"]

    def test_lo_que_solo_sirve_para_indexar_no_viaja(self, datos):
        de_mas = {k for f in datos["fichas"] for k in f if k.startswith("_")}
        assert not de_mas

    def test_cada_tema_cita_el_boe(self, datos):
        assert datos["lectura_es"] == guia.TEMAS_LEIDOS_EL.isoformat()
        assert dt.date.fromisoformat(datos["vence_es"]) == (
            guia.TEMAS_LEIDOS_EL + dt.timedelta(days=guia.TEMAS_VALEN_DIAS))
        temas = [f for f in datos["fichas"] if f["tipo"] == "tema"]
        assert len(temas) >= 6
        for tema in temas:
            assert tema["ambito"] == "ES" and tema["vence"] == datos["vence_es"]
            assert tema["fuentes"], tema["id"]
            for _, url in tema["fuentes"]:
                assert url.startswith("https://www.boe.es/"), (tema["id"], url)
            assert tema["aviso"] == guia._NO_CERTIFICA

    def test_un_tema_sin_fuente_oficial_no_se_monta(self, monkeypatch):
        """Provocado: el tema que cita un blog en vez del BOE tumba el montaje."""
        de_verdad = guia._temas()
        trucado = [dict(de_verdad[0], fuentes=[("Un blog", "https://example.org/")])]
        monkeypatch.setattr(guia, "_temas", lambda: trucado + de_verdad[1:])
        with pytest.raises(guia.GuiaMal, match="tema-"):
            _armar()

    def test_un_tema_sin_ninguna_fuente_tampoco(self, monkeypatch):
        de_verdad = guia._temas()
        monkeypatch.setattr(guia, "_temas",
                            lambda: [dict(de_verdad[0], fuentes=[])] + de_verdad[1:])
        with pytest.raises(guia.GuiaMal):
            _armar()


class TestLaLecturaDeLosTemas:
    """Los temas son lo único del guía que no se rehace solo al montar, así
    que su lectura del BOE caduca. Las fechas se pasan a mano: una prueba que
    dependiera del día en que corre fallaría sola un día cualquiera."""

    def test_el_ultimo_dia_del_plazo_todavia_vale(self):
        vence = guia.TEMAS_LEIDOS_EL + dt.timedelta(days=guia.TEMAS_VALEN_DIAS)
        guia.revisar_la_lectura(guia.TEMAS_LEIDOS_EL)
        guia.revisar_la_lectura(vence)

    def test_el_dia_despues_no_se_monta(self):
        """Provocado: un día después del plazo, el guía no se arma."""
        despues = guia.TEMAS_LEIDOS_EL + dt.timedelta(days=guia.TEMAS_VALEN_DIAS + 1)
        with pytest.raises(guia.GuiaMal, match="TEMAS_LEIDOS_EL"):
            guia.revisar_la_lectura(despues)

    def test_armar_pasa_por_el_freno(self):
        """Provocado por el camino de verdad: `armar` con un hoy pasado el
        plazo. Si alguien quitara la llamada, esta es la que se pondría roja."""
        despues = guia.TEMAS_LEIDOS_EL + dt.timedelta(days=guia.TEMAS_VALEN_DIAS + 1)
        with pytest.raises(guia.GuiaMal, match="se leyeron en el BOE"):
            guia.armar(
                WEB, codigos_del_paquete(), bitacora.leer_entradas(WEB / bitacora.CARPETA),
                pagina_incidencias.nombre_de, pagina_incidencias.NOMBRE,
                "alguien@example.org", hoy=despues)

    def test_una_lectura_en_el_futuro_tampoco(self):
        """Provocado: la errata de poner un año de más al cambiar la fecha
        dejaría el plazo sin vencer nunca."""
        antes = guia.TEMAS_LEIDOS_EL - dt.timedelta(days=1)
        with pytest.raises(guia.GuiaMal, match="no ha pasado"):
            guia.revisar_la_lectura(antes)

    def test_el_plazo_es_de_treinta_dias(self):
        """Decidido el 20-11-2026: cabe en el repaso de cada mes. Si se cambia,
        que sea a propósito y con su porqué al lado de la constante."""
        assert guia.TEMAS_VALEN_DIAS == 30

    def test_cada_respuesta_del_cuestionario_cita_el_boe(self, datos):
        todo = datos["cuestionario"]
        assert todo["aviso"] == guia._NO_CERTIFICA
        for nombre, respuesta in todo["respuestas"].items():
            assert respuesta["fuentes"], nombre
            for _, url in respuesta["fuentes"]:
                assert url.startswith("https://www.boe.es/"), (nombre, url)

    def test_el_cuestionario_no_tiene_callejones(self, datos):
        """Toda salida lleva a otro paso o a una respuesta, y todo se alcanza."""
        todo = datos["cuestionario"]
        vistos, por_ver = set(), [todo["inicio"]]
        while por_ver:
            nombre = por_ver.pop()
            if nombre in vistos:
                continue
            vistos.add(nombre)
            if nombre in todo["respuestas"]:
                continue
            assert nombre in todo["pasos"], f"«{nombre}» no es paso ni respuesta"
            por_ver += [destino for _, destino in todo["pasos"][nombre]["salidas"]]
        assert vistos == set(todo["pasos"]) | set(todo["respuestas"])

    def test_las_fechas_salen_de_la_entrada_en_vigor_de_la_orden(self):
        """La orden entró en vigor el 06-10-2026 y el RD cuenta desde ahí:
        doce meses, veinticuatro, treinta y seis, y la solución pública diez."""
        assert guia.ORDEN_EN_VIGOR == dt.date(2026, 10, 6)
        assert guia.FECHA_GRANDES == dt.date(2027, 10, 6)
        assert guia.FECHA_RESTO == dt.date(2028, 10, 6)
        assert guia.FECHA_ESTADOS == dt.date(2029, 10, 6)
        assert guia.FECHA_SOLUCION == dt.date(2027, 8, 6)

    def test_palabras_para_una_ficha_que_ya_no_existe_no_se_montan(self, monkeypatch):
        """Provocado: si se renombra un apartado, sus palabras no se quedan
        colgando de nadie sin que se sepa."""
        monkeypatch.setitem(guia.PALABRAS_DE_MAS, "sobre-que-ya-no-esta", "algo")
        with pytest.raises(guia.GuiaMal, match="sobre-que-ya-no-esta"):
            _armar()

    def test_lo_escrito_a_mano_no_lleva_rayas_ni_comillas_angulares(self):
        escrito = repr(guia._temas()) + repr(guia._cuestionario())
        for signo in ("—", "«", "»"):
            assert signo not in escrito


# --- A dónde manda ---------------------------------------------------------------


def _anclas_de(nombre: str) -> set[str]:
    return set(re.findall(r'\bid="([^"]+)"', (WEB / nombre).read_text(encoding="utf-8")))


class TestADondeManda:
    def test_cada_enlace_lleva_a_algo_que_existe(self, datos, tmp_path):
        """Un guía que manda a una página que no está es peor que uno que
        calla. Cada dirección se resuelve contra lo que el sitio monta."""
        fichas_de_codigo = {pagina_incidencias.nombre_de(c.codigo)
                            for c in codigos_del_paquete()}
        del_blog = {e.nombre for e in bitacora.leer_entradas(WEB / bitacora.CARPETA)}
        # Tanto las familias como los rechazos reciben sus anclas al montar.
        catalogo = tmp_path / pagina_incidencias.NOMBRE
        pagina_incidencias.montar_pagina(WEB / pagina_incidencias.NOMBRE, catalogo)
        del_catalogo = set(re.findall(r'\bid="([^"]+)"', catalogo.read_text(encoding="utf-8")))
        rotos = []
        enlaces = [(ficha, ficha[clave]) for ficha in datos["fichas"]
                   for clave in ("url", "rechazo_aeat") if ficha.get(clave)]
        for ficha, url in enlaces:
            assert url.startswith("./"), (ficha["id"], url)
            camino, _, ancla = url[2:].partition("#")
            nombre = (camino or "index") + ".html"
            if nombre in fichas_de_codigo or nombre in del_blog:
                continue
            if not (WEB / nombre).is_file():
                rotos.append(f"{ficha['id']}: {url} (no hay {nombre})")
            elif nombre == pagina_incidencias.NOMBRE and ancla in del_catalogo:
                continue
            elif ancla and ancla not in _anclas_de(nombre):
                rotos.append(f"{ficha['id']}: {url} (no hay id=\"{ancla}\")")
        assert not rotos, "; ".join(rotos)

    def test_nada_de_lo_que_sabe_nombra_otro_subdominio(self, datos, tmp_path):
        guia.montar(WEB, tmp_path, codigos_del_paquete(),
                    bitacora.leer_entradas(WEB / bitacora.CARPETA),
                    pagina_incidencias.nombre_de, pagina_incidencias.NOMBRE,
                    "alguien@example.org")
        guia.revisar_los_subdominios(tmp_path)

    def test_un_subdominio_que_no_existe_no_se_monta(self, tmp_path):
        """Provocado, en una página y en los datos."""
        (tmp_path / "una.html").write_text(
            '<a href="https://www.glosa-e.com/">bien</a>', encoding="utf-8")
        guia.revisar_los_subdominios(tmp_path)
        (tmp_path / "otra.html").write_text(
            '<a href="https://tienda.glosa-e.com/">mal</a>', encoding="utf-8")
        with pytest.raises(guia.GuiaMal, match="otra.html.*tienda"):
            guia.revisar_los_subdominios(tmp_path)
        (tmp_path / "otra.html").unlink()
        (tmp_path / guia.DATOS).write_text(
            '{"url":"https://Tienda.Glosa-e.com/"}', encoding="utf-8")
        with pytest.raises(guia.GuiaMal, match="tienda"):
            guia.revisar_los_subdominios(tmp_path)

    def test_el_correo_es_el_que_se_le_da_y_no_uno_escrito_aqui(self):
        assert _armar("otro@example.org")["correo"] == "otro@example.org"


# --- La huella y las comprobaciones ----------------------------------------------


class TestLoQueViaja:
    def test_la_huella_es_la_del_fichero_escrito(self, tmp_path):
        import hashlib
        huella, cuantas = guia.montar(
            WEB, tmp_path, codigos_del_paquete(),
            bitacora.leer_entradas(WEB / bitacora.CARPETA),
            pagina_incidencias.nombre_de, pagina_incidencias.NOMBRE, "a@example.org")
        escrito = (tmp_path / guia.DATOS).read_bytes()
        assert huella == hashlib.sha256(escrito).hexdigest()[:8]
        assert cuantas > 400
        assert b"\r" not in escrito

    def test_dos_montajes_de_lo_mismo_dan_el_mismo_fichero(self, tmp_path):
        """Si no, la dirección cambiaría en cada despliegue sin haber cambiado
        nada, y el navegador volvería a bajarse el índice entero."""
        huellas = []
        for nombre in ("uno", "dos"):
            (tmp_path / nombre).mkdir()
            huellas.append(guia.montar(
                WEB, tmp_path / nombre, codigos_del_paquete(),
                bitacora.leer_entradas(WEB / bitacora.CARPETA),
                pagina_incidencias.nombre_de, pagina_incidencias.NOMBRE,
                "a@example.org")[0])
        assert huellas[0] == huellas[1]

    def test_las_comprobaciones_dicen_lo_que_contesta_esta_implementacion(self, datos):
        casos = datos["comprobaciones"]
        assert len(casos) >= 12
        for consulta, esperado in casos:
            assert _ids(datos, consulta) == esperado
        # Tienen que probar las tres salidas: un código, una búsqueda y nada.
        assert any(e == [] for _, e in casos)
        assert any(len(e) == 1 and e[0] in datos["codigos"] for _, e in casos)
        assert any(e and e[0] not in datos["codigos"] for _, e in casos)


# --- El asistente ---------------------------------------------------------------


class TestMensajesEnPortada:
    def test_el_plazo_del_4028_se_limita_a_pre(self, datos):
        texto = next(f["texto"] for f in datos["fichas"] if f["id"] == "pregunta-spfe-4028")
        assert "preproducción (PRE)" in texto and "diez minutos desde la remisión" in texto
        assert "plazo de producción sigue sin definir" in texto

    def test_los_pasos_y_los_mensajes_salen_del_catalogo(self, datos):
        for clave, indice in datos["codigos"].items():
            ficha = datos["fichas"][indice]
            assert ficha["revision"] == pagina_incidencias.que_revisar(clave)
            assert ficha["revision"], clave
        assert datos["lista_aeat"][1] == pagina_incidencias.FUENTE_RECHAZOS
        assert "90,00" in datos["fichas"][datos["codigos"]["BR-CO-10"]]["revision"]

    def test_el_buscador_real_separa_origenes_y_no_inventa_un_diagnostico(self, datos):
        node = shutil.which("node")
        if not node:
            pytest.skip("Hace falta Node.js para comprobar la búsqueda de la portada")
        js = ASISTENTE.read_text(encoding="utf-8")
        # Las funciones que ejecuta la portada, con el índice que distribuye el montaje.
        programa = """
        const datos = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
        const assert = require("node:assert/strict");
        """ + js[js.index("function tiene("):js.index("const raizDelGuia =")] + js[
            js.index("function normalizarMensaje("):js.index("function mostrarMensaje(")] + """
        const fila = id => datos.fichas[datos.referencias[id]];
        const ids = (q, tipo="") => buscarMensaje(q, tipo).resultados.map(r=>r.tipo+":"+r.ficha.id);
        const dos = ["codigo:BR-CO-10", "aeat:BR-CO-10"];
        assert.deepEqual(ids("br co 10"), dos);
        assert.deepEqual(ids("BR‑CO‑10","aeat"), dos.slice(1));
        assert.deepEqual(ids("BR-CO-10","codigo"), dos.slice(0,1));
        const regla = fila("BR-CO-10");
        assert.deepEqual(ids(regla.mensajes_glosa[0]), dos.slice(0,1));
        // Los mensajes pueden citar otras reglas. La ficha es la del emisor.
        for (const id of ["COPIA-MONEDA-DEL-IVA", "EDI-IVA-FUERA-DEL-DESGLOSE", "IVA-PREFIJO-EL"]) {
            for (const m of fila(id).mensajes_glosa) {
                assert.ok(ids(m.replaceAll("%s", "12345")).includes("codigo:"+id), id);
            }
        }
        assert.deepEqual(ids("la factura debe declarar a qué especificación se ajusta."), ["codigo:BR-01"]);
        assert.equal(ids("SUMA REAL DE SUS LINEAS.")[0], "codigo:BR-CO-10");
        const mensaje = regla.mensajes_aeat[0].replaceAll("%s","10,50");
        assert.deepEqual(ids(mensaje), dos.slice(1));
        assert.deepEqual(ids("importe neto a nivel de línea de factura (BT-131)", "aeat").includes("aeat:BR-CO-10"),true);
        assert.equal(ids("importe", "aeat").length > 1, true);
        assert.deepEqual(ids("BR-CO-9999 suma real de sus líneas"), []);
        assert.deepEqual(buscarMensaje("BR-CO-10, BR-CO-9999","").faltan, ["BR-CO-9999"]);
        assert.deepEqual(ids("SPFE-CORE-18","codigo"), []);
        assert.ok(ids("SPFE-CORE-18","aeat").includes("aeat:SPFE-CORE-18"));
        assert.deepEqual(ids("???"), []);
        assert.deepEqual(ids("mensaje no catalogado zxqzz"), []);
        const consulta = (q, origen="") => buscarMensaje(q, origen).pregunta?.id;
        for (const q of ["4028", "error 4028", "4028=La solicitud de descarga es demasiado reciente.",
                         "La solicitud de descarga es demasiado reciente. Debe esperar 10 minutos desde la remisión de la factura.",
                         "La factura todavía no está disponible para su descarga."]) {
            assert.equal(consulta(q), "pregunta-spfe-4028");
            assert.equal(consulta(q, "aeat"), "pregunta-spfe-4028");
            assert.equal(consulta(q, "codigo"), undefined);
        }
        for (const q of ["env:Sender", "env:Receiver", "SOAP Fault"]) {
            assert.equal(consulta(q, "aeat"), "pregunta-spfe-soap");
            assert.equal(consulta(q, "codigo"), undefined);
        }
        for (const q of ["total de 4028 euros", "4028.00 EUR", "4028,00 EUR", "14028",
                         "BR-CO-9999 error 4028", "descarga reciente"]) {
            assert.equal(consulta(q), undefined);
        }
        // Una palabra de cada una de dos alternativas nunca forma un mensaje.
        const ficticia = {id:"PRUEBA",tipo:"aeat",mensajes:["primera opción", "segunda alternativa"]};
        datos.fichas.push(ficticia);
        assert.deepEqual(ids("primera alternativa"), []);
        """
        subprocess.run([node, "-e", programa], check=True, timeout=40, encoding="utf-8",
                       input=json.dumps(datos))


class TestElAsistente:
    """Controles de la interfaz que también se ejecutan sin Node.js."""

    @pytest.fixture
    def texto(self) -> str:
        return ASISTENTE.read_text(encoding="utf-8")

    def test_dice_donde_estan_los_datos_una_sola_vez(self, texto):
        assert texto.count(guia.LLAMADA_A_LOS_DATOS) == 1

    def test_no_conserva_una_respuesta_caducada(self, texto):
        node = shutil.which("node")
        if not node:
            pytest.skip("Hace falta Node.js para simular el reloj de la pestaña")
        # Cruzar la medianoche sin esperar ni cambiar la hora del equipo.
        fin = texto.index('document.addEventListener("visibilitychange"')
        reloj = texto[texto.index("let respuestaNacional ="):fin]
        programa = """
        const assert = require("node:assert/strict");
        const datos = {lectura_es:"2026-12-13", vence_es:"2027-01-12"};
        let ahora = Date.parse("2027-01-12T23:59:59Z"), revisar, demora;
        Date.now = () => ahora;
        function setInterval(fn, ms) { revisar = fn; demora = ms; return 1; }
        function clearInterval() { revisar = null; }
        const nodo = (tipo, clase, texto) => texto;
        const enlace = (texto, url) => url;
        let salida;
        const respuesta = {replaceChildren(...hijos) { salida = hijos; }};
        """ + reloj + """
        respuestaNacional = respuesta;
        assert.equal(revisarVigencia(), true);
        assert.equal(demora, 1000);
        ahora += demora;
        revisar();
        assert.match(salida[0], /pendiente de una nueva revisión/);
        assert.equal(salida[1], "./#tab-preparar");
        assert.equal(revisar, null);
        assert.equal(respuestaNacional, null);
        ahora = Date.parse("2026-12-12T23:59:59Z");
        respuestaNacional = respuesta;
        assert.equal(revisarVigencia(), false);
        ahora = Date.parse("2027-01-01T12:00:00Z");
        for (const fecha of [undefined, "", "2027-02-30", "sin fecha"]) {
          datos.vence_es = fecha;
          respuestaNacional = respuesta;
          assert.equal(revisarVigencia(), false);
        }
        """
        subprocess.run([node, "-e", programa], check=True, timeout=15)

    def test_trocea_con_la_misma_expresion(self, texto):
        assert "/" + guia._RE_PIEZA.pattern + "/g" in texto

    def test_pide_los_mismos_aciertos(self, texto):
        assert "Math.floor((2 * piezas.length + 2) / 3)" in texto
        assert "datos.umbral" in texto and "datos.cerca" in texto and "datos.otras" in texto

    def test_no_lleva_escritas_las_cifras_que_viajan_en_los_datos(self, texto):
        """El umbral y las palabras vacías se leen de `guia.json`. Escritos
        también aquí serían una segunda copia que se queda atrás."""
        assert f">= {guia.UMBRAL}" not in texto
        assert "new Set([" not in texto

    def test_lo_que_escribe_el_visitante_no_entra_como_html(self, texto):
        for peligro in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
            assert peligro not in texto

    def test_no_guarda_nada_en_el_navegador(self, texto):
        """La ayuda mantiene las preguntas solo en memoria."""
        for guardar in ("localStorage", "sessionStorage", "document.cookie", "indexedDB"):
            assert guardar not in texto

    def test_no_pide_los_datos_al_abrir_ni_con_el_raton(self, texto):
        # El área visible cambia al salir el teclado. Estos dos eventos solo
        # ajustan la altura y la posición del panel.
        interfaz = re.sub(r'window\.visualViewport\.addEventListener\("(?:resize|scroll)", '
                          r'ajustarVentana\);', '', texto)
        ajuste = texto.split("function ajustarVentana()", 1)[1].split("\n  }", 1)[0]
        assert "cargar(" not in ajuste and "fetch(" not in ajuste
        for gesto in ("mousemove", "mouseover", "pointermove", "pointerover",
                      "DOMContentLoaded", '"load"', '"scroll"', '"resize"'):
            assert gesto not in interfaz
        # Los datos se piden en un solo sitio, y a ese sitio se llega al abrir
        # el panel o al preguntar: nunca desde el aviso del minuto.
        assert texto.count("fetch(") == 1
        assert "preguntarSiHayDudas" not in texto
        # La única carga sin gesto es la de la comprobación, que se pide a mano.
        assert texto.count("conDatos(comprobar)") == 1

    def test_el_guia_solo_se_abre_a_peticion_del_visitante(self, texto):
        assert "AL_MINUTO" not in texto and "setTimeout(" not in texto
        assert 'lanzador.addEventListener("click"' in texto
        assert 'Borrar consulta' in texto

    def test_no_pide_nada_fuera_del_sitio(self, texto):
        sin_el_espacio_de_nombres = texto.replace('"http://www.w3.org/2000/svg"', "")
        assert "http://" not in sin_el_espacio_de_nombres
        assert "https://" not in sin_el_espacio_de_nombres
        assert 'fetch(desdeLaRaiz ? "/" + DATOS_EN.slice(2) : DATOS_EN)' in texto

    def test_dice_lo_que_es_y_lo_que_no(self, texto):
        for promesa in ("No es una inteligencia artificial", "No sale de tu navegador",
                        "Cuando no sabe, lo dice", "No certifica", "No estudia tu caso"):
            assert promesa in texto

    def test_ni_rayas_ni_comillas_angulares(self, texto):
        for signo in ("\u2014", "\u00ab", "\u00bb"):
            assert signo not in texto

    def test_cada_enlace_de_ayuda_lleva_a_una_pagina_que_existe(self, texto):
        for camino in re.findall(r'\["[^"]+", "\./([^"#]*)(?:#[^"]*)?"\]', texto):
            assert (WEB / ((camino or "index") + ".html")).is_file(), camino


@pytest.mark.parametrize("consulta, destino", [
    ("¿Guías y casos?", "./bitacora"), ("blog", "./bitacora"),
    ("CAMBIOS DEL VALIDADOR", "./novedades"), ("novedades", "./novedades"),
    ("Preguntas frecuentes", "./#preguntas"), ("FAQ", "./#preguntas"),
    ("Requisitos por país", "./#tab-preparar"), ("Contacto", "./#contacto"),
    ("Cobertura", "./sobre#cobertura"), ("qué es una glosa", "./sobre#glosa"),
])
def test_el_nombre_de_la_seccion_abre_su_destino(datos, consulta, destino):
    resultados = guia.buscar(datos, consulta)
    assert resultados
    assert datos["fichas"][resultados[0]]["url"] == destino
