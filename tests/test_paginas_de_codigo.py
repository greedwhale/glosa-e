# -*- coding: utf-8 -*-
"""Una página por código, que es lo que un buscador puede indexar.

Por qué existe esto
-------------------
El catálogo ya traía los 160 códigos, cada uno con su ancla. Pero un ancla no
es una página: `incidencias.html#BR-CO-10` es, para cualquier buscador, la
misma dirección que `incidencias.html`. Quien tiene el problema delante no
busca «validador de facturas» —busca el código que le acaba de escribir su
programa— y hasta ahora no había nada que contestara a esa búsqueda.

Lo que se comprueba aquí es lo que puede salir mal al partirlo en 160:

1. **Que salgan las 160 y sean las del catálogo**, no una lista aparte.
2. **Que cada una sea distinta de las otras.** Es el fallo que casi se cuela:
   de los 160 códigos sólo 15 tienen explicación propia, así que con la
   explicación a secas 145 páginas salían con la misma descripción. Medido
   antes de arreglarlo: 27 descripciones distintas para 160 páginas.
3. **Que no se traigan lo que es del catálogo**, ni el titular ni el buscador.
4. **Que las negativas funcionen**, porque las tres fallan en silencio: una
   plantilla sin hueco publica 160 páginas vacías, una sin la marca publica
   160 titulares equivocados, y un código que no quepa en un nombre de
   fichero se publicaría a medias.
"""

import html
import pathlib
import re
import subprocess

import pytest

from validador import codigos, glosario, pagina_incidencias

from validador import pagina_incidencias
from validador.codigos import codigos_del_paquete

PLANTILLA = pathlib.Path("web/incidencias.html")

RE_TITULO = re.compile(r"<title>(.*?)</title>", re.S)
RE_DESCRIPCION = re.compile(r'<meta name="description" content="([^"]*)">')


@pytest.fixture(scope="module")
def montadas(tmp_path_factory):
    """Las 160 páginas, montadas una vez para todas las comprobaciones."""
    destino = tmp_path_factory.mktemp("codigos")
    escritas = pagina_incidencias.montar_fichas(PLANTILLA, destino)
    return destino, escritas


@pytest.mark.parametrize("codigo,archivo,campos", [
    ("IVA-VATEX-ES", "caso-ubl-vatex-es.xml", ("VATEX-ES-IVA20", "TaxExemptionReasonCode")),
    ("IVA-PREFIJO-EL", "caso-ubl-prefijo-el.xml", ("EL000000000", "GR", "CompanyID", "IdentificationCode")),
])
def test_la_ficha_enlaza_el_ubl_que_describe(montadas, codigo, archivo, campos):
    destino, _ = montadas
    ficha = (destino / pagina_incidencias.nombre_de(codigo)).read_text(encoding="utf-8")
    assert f'href="./ejemplos/{archivo}" download' in ficha
    xml = (pathlib.Path("ejemplos") / archivo).read_text(encoding="utf-8")
    for campo in campos:
        assert campo in ficha and campo in xml


def test_enlaces_entre_el_prefijo_griego_y_la_regla(montadas):
    destino, _ = montadas
    for origen, fin in [("IVA-PREFIJO-EL", "BR-CO-09"), ("BR-CO-09", "IVA-PREFIJO-EL")]:
        ficha = (destino / pagina_incidencias.nombre_de(origen)).read_text(encoding="utf-8")
        assert f'href="./{pagina_incidencias.nombre_de(fin)}"' in ficha


@pytest.mark.parametrize("origen,caso,detalle", [
    ("FIRMA-FALTA", "FIRMA-VACIA", "SignedInfo"),
    ("FIRMA-NO-CUBRE", "FIRMA-VACIA", "Reference"),
    ("SPFE-RETENCION", "SPFE-GARANTIA", "AllowanceChargeReason"),
])
def test_enlace_explicativo_fuera_de_la_lista_de_familia(montadas, origen, caso, detalle):
    destino, _ = montadas
    ficha = (destino / pagina_incidencias.nombre_de(origen)).read_text(encoding="utf-8")
    nombre = pagina_incidencias.nombre_de(caso)
    assert f'<p><a href="./{nombre}">' in ficha
    assert detalle in (destino / nombre).read_text(encoding="utf-8")


class TestLasQueSalen:
    def test_cada_ficha_tiene_una_accion_y_distingue_los_acuses(self, montadas):
        from validador.errores_de_la_aeat import REGLAS

        destino, _ = montadas
        for codigo in codigos_del_paquete():
            ruta = destino / pagina_incidencias.nombre_de(codigo.codigo)
            texto = ruta.read_text(encoding="utf-8")
            assert texto.count("<b>Qué revisar</b>") == 1, codigo.codigo
            assert "Fuentes y origen de la regla" in texto
            ancla = pagina_incidencias.ancla_de_rechazo(codigo.codigo)
            assert (f"incidencias.html#{ancla}" in texto) == (codigo.codigo in REGLAS)


    def test_las_rutas_por_formato_son_las_que_lee_el_validador(self, montadas):
        from validador.en16931 import campos_obligatorios_por_formato
        from validador.sintaxis import SIN_MAPA

        destino, _ = montadas
        for codigo, (campo, por_linea, rutas) in campos_obligatorios_por_formato().items():
            ficha = (destino / f"codigo-{codigo}.html").read_text(encoding="utf-8")
            detalle = ficha.split("Dónde está el dato según el formato</summary>", 1)[1]
            detalle = detalle.split("</details>", 1)[0]
            contexto = "desde cada línea" if por_linea else "desde el documento"
            assert f"{html.escape(campo)}. Ruta {contexto}." in detalle
            for formato, ruta in rutas.items():
                texto = "Sin campo equivalente." if ruta == SIN_MAPA else f"<code>{html.escape(ruta)}</code>"
                assert f"<dt>{formato}</dt><dd>{texto}" in detalle, (codigo, formato)
        ficha = (destino / "codigo-BR-01.html").read_text(encoding="utf-8")
        assert "./cbc:CustomizationID" in ficha
        assert "S_FTX" in ficha
        assert "<dt>Facturae</dt><dd>Sin campo equivalente.</dd>" in ficha

    def test_las_fichas_propias_identifican_su_procedencia_y_que_revisar(self, montadas):
        from validador import normas

        destino, _ = montadas
        for codigo in codigos_del_paquete():
            if normas.norma(codigo.codigo)[0] != normas.CASA:
                continue
            texto = (destino / f"codigo-{codigo.codigo}.html").read_text(encoding="utf-8")
            assert "<dt>De dónde viene</dt><dd>Código de Glosa-e." in texto, codigo.codigo
            assert "<b>Qué revisar</b>" in texto, codigo.codigo
            assert "Código de Glosa-e." in RE_DESCRIPCION.search(texto).group(1), codigo.codigo

    def test_cada_ficha_con_fuente_externa_la_enlaza(self, montadas):
        from validador import normas

        destino, _ = montadas
        for codigo in codigos_del_paquete():
            texto = (destino / pagina_incidencias.nombre_de(codigo.codigo)).read_text(encoding="utf-8")
            fuentes = re.findall(r'<a class="fuente-ficha" href="(https://[^"]+)"', texto)
            assert bool(fuentes) == (normas.norma(codigo.codigo)[0] != normas.CASA), codigo.codigo

    def test_la_nota_de_los_campos_obligatorios_solo_sale_si_hay_un_formato_sin_campo(self, montadas):
        destino, _ = montadas
        codigos = {c.codigo: c for c in codigos_del_paquete()}
        assert codigos["BR-02"].gravedades == ("error",)
        for codigo in ("BR-01", "BR-14", "BR-21"):
            assert codigos[codigo].gravedades == ("error", "nota")
            ficha = (destino / f"codigo-{codigo}.html").read_text(encoding="utf-8")
            assert "El campo carece de correspondencia en Facturae." in ficha
        ficha = (destino / "codigo-CU-04.html").read_text(encoding="utf-8")
        assert "Cuándo cambia la gravedad" in ficha
        assert "caracteres de control" in ficha and "caracteres fuera de ASCII" in ficha
        assert codigos["SPFE-IMPUESTO-O-TASA"].gravedades == ("error", "aviso", "nota")
        assert codigos["SPFE-MENSAJE-RECHAZO"].gravedades == ("error", "aviso")
        rechazo = (destino / "codigo-SPFE-MENSAJE-RECHAZO.html").read_text(encoding="utf-8")
        assert "anterior a la expedición" in rechazo and "envío efectivo" in rechazo
        assert "ReglasNegocio_AnexoDos.pdf" in rechazo
        serie = (destino / "codigo-SPFE-SERIE.html").read_text(encoding="utf-8")
        assert "ReglasNegocio_AnexoUno.pdf" in serie
        for codigo in codigos.values():
            if len(codigo.gravedades) < 2:
                continue
            ficha = (destino / f"codigo-{codigo.codigo}.html").read_text(encoding="utf-8")
            desglose = ficha.split("<h2>Cuándo cambia la gravedad</h2>", 1)[1].split("</dl>", 1)[0]
            assert [g.lower() for g in re.findall(r"<dt>(.*?)</dt>", desglose)] == list(codigo.gravedades)

    def test_enlaza_la_revision_solo_si_el_modulo_coincide(self, tmp_path, monkeypatch):
        # Un gancho de Git fija el repositorio en el entorno. El `git init`
        # de esta prueba tiene que crear otro, aunque se ejecute desde el gancho.
        variables = subprocess.check_output(["git", "rev-parse", "--local-env-vars"], text=True)
        for variable in variables.splitlines():
            monkeypatch.delenv(variable, raising=False)
        carpeta = tmp_path / "validador"
        carpeta.mkdir()
        modulo = carpeta / "reglas.py"
        modulo.write_bytes(b'Incidencia("PRUEBA-ENLACE", ERROR, "Ejemplo")\n')

        def git(*orden):
            return subprocess.check_output(["git", *orden], cwd=tmp_path, text=True).strip()

        git("init", "-q")
        git("add", "validador/reglas.py")
        git("-c", "user.name=Prueba", "-c", "user.email=prueba@example.org",
            "-c", "commit.gpgsign=false", "commit", "-qm", "Regla de prueba")
        revision = git("rev-parse", "HEAD")
        destino = tmp_path / "sitio"
        destino.mkdir()
        ficha = destino / "codigo-PRUEBA-ENLACE.html"
        modulo.write_bytes(modulo.read_bytes().replace(b"\n", b"\r\n"))
        pagina_incidencias.montar_fichas(PLANTILLA, destino, carpeta)
        assert f"/blob/{revision}/validador/reglas.py#L1" in ficha.read_text(encoding="utf-8")

        modulo.write_bytes(b"\n" + modulo.read_bytes())
        pagina_incidencias.montar_fichas(PLANTILLA, destino, carpeta)
        texto = ficha.read_text(encoding="utf-8")
        assert "validador/reglas.py:2" in texto
        assert "/blob/" not in texto


    def test_hay_una_por_cada_codigo_del_catalogo(self, montadas):
        _destino, escritas = montadas
        codigos = codigos_del_paquete()
        assert len(escritas) == len(codigos)
        assert set(escritas) == {
            pagina_incidencias.nombre_de(c.codigo) for c in codigos
        }

    def test_cada_codigo_es_el_titular_de_la_suya(self, montadas):
        destino, _ = montadas
        for uno in codigos_del_paquete()[:20]:
            texto = (destino / pagina_incidencias.nombre_de(uno.codigo)).read_text(
                encoding="utf-8"
            )
            assert f"<h1>{uno.codigo}</h1>" in texto

    def test_los_titulos_son_todos_distintos(self, montadas):
        destino, escritas = montadas
        titulos = [
            RE_TITULO.search((destino / n).read_text(encoding="utf-8")).group(1)
            for n in escritas
        ]
        assert len(set(titulos)) == len(titulos)

    def test_las_descripciones_son_todas_distintas(self, montadas):
        """El guardián del fallo que casi se publica.

        Ciento cuarenta y cinco de los 160 códigos no tienen explicación
        propia: llevan la de su familia. Poniendo esa explicación como
        descripción, 145 páginas salían en el buscador con la misma frase, y
        quien viera cuatro resultados idénticos no sabría cuál abrir. Medido
        entonces: 27 distintas de 160.
        """
        destino, escritas = montadas
        descripciones = [
            RE_DESCRIPCION.search(
                (destino / n).read_text(encoding="utf-8")
            ).group(1)
            for n in escritas
        ]
        assert len(set(descripciones)) == len(descripciones)

    def test_ninguna_pasa_de_lo_que_cabe_en_un_resultado(self, montadas):
        """Una descripción de 300 caracteres sale cortada con puntos suspensivos.

        No es un fallo, pero la frase que se corta es la que tenía que
        convencer a alguien de entrar.
        """
        destino, escritas = montadas
        for nombre in escritas:
            texto = (destino / nombre).read_text(encoding="utf-8")
            assert len(RE_DESCRIPCION.search(texto).group(1)) <= 165, nombre

    def test_y_se_mide_lo_que_ocupa_ya_escapado(self, monkeypatch):
        """El corte contaba caracteres del texto; la página guarda el escapado.

        Un `<` ocupa cuatro dentro del atributo `content`. La prueba de arriba
        mide la página montada, así que esto sólo lo caza cuando existe un
        código cuya explicación nombre una etiqueta XML en sus primeras
        líneas: el 21-09-2026 había **uno** de 381, y fue el que lo destapó.
        Ésta lo prueba sin depender de que ese código siga existiendo.
        """
        inventado = codigos.Codigo(
            codigo="XSD-INVENTADO",
            gravedades=("error",),
            modulo="esquema.py",
            linea=1,
        )
        monkeypatch.setitem(
            glosario.CODIGOS,
            inventado.codigo,
            "Un <cbc:ID> donde va un <cbc:UUID>, con el <cac:Party> al lado. "
            + "palabra " * 40,
        )
        salida = pagina_incidencias._resumen(inventado)
        assert len(html.escape(salida)) <= 165, (
            f"{len(html.escape(salida))} caracteres escapados: el "
            "presupuesto vuelve a contarse sobre el texto sin escapar"
        )

    def test_no_se_traen_el_titular_ni_el_buscador_del_catalogo(self, montadas):
        destino, escritas = montadas
        for nombre in escritas[:20]:
            texto = (destino / nombre).read_text(encoding="utf-8")
            assert 'id="filtro"' not in texto
            assert "filtrar();" not in texto
            # El titular del catálogo, no su enlace en el menú: ese sí va en
            # todas las páginas del sitio y tiene que seguir yendo.
            assert "<h1>Qué significa cada aviso</h1>" not in texto

    def test_cada_una_lleva_de_vuelta_al_catalogo_y_a_la_herramienta(self, montadas):
        destino, escritas = montadas
        for nombre in escritas[:20]:
            texto = (destino / nombre).read_text(encoding="utf-8")
            assert f'href="./{pagina_incidencias.NOMBRE}"' in texto
            assert 'href="./"' in texto

    def test_el_catalogo_enlaza_a_cada_una(self, tmp_path):
        """Si no, las 160 son huérfanas: no se llega a ellas desde ninguna parte.

        El sitemap ayuda, pero lo que de verdad las hace existir es que haya
        un enlace que lleve hasta ellas.
        """
        salida = tmp_path / "incidencias.html"
        pagina_incidencias.montar_pagina(PLANTILLA, salida)
        catalogo = salida.read_text(encoding="utf-8")
        for uno in codigos_del_paquete():
            assert f'href="./{pagina_incidencias.nombre_de(uno.codigo)}"' in catalogo

    def test_los_de_una_familia_se_enlazan_entre_si(self, montadas):
        destino, _ = montadas
        texto = (destino / "codigo-REVOCACION-SOLO-OCSP.html").read_text(
            encoding="utf-8"
        )
        assert 'href="./codigo-REVOCACION-SUSPENDIDO.html"' in texto
        # Y no se enlaza a sí mismo, que sería una fila muerta en la lista.
        assert texto.count('href="./codigo-REVOCACION-SOLO-OCSP.html"') == 0


class TestLosHermanos:
    """La lista de otros códigos al pie de cada ficha.

    Hasta el 25-09-2026 enlazaba la familia entera, y la europea tiene 219:
    cada una de sus fichas llevaba 218 enlaces, que eran 223 de sus 532
    palabras visibles —medido en BR-47—. Ahora, por encima del tope, los
    vecinos de la serie y la familia entera a un clic, en el catálogo.
    """

    RE_LISTA = re.compile(r'<section class="hermanos">.*?</section>', re.S)

    def _hermanos(self, montadas, codigo):
        destino, _ = montadas
        texto = (destino / pagina_incidencias.nombre_de(codigo)).read_text(encoding="utf-8")
        lista = self.RE_LISTA.search(texto).group(0)
        return lista, re.findall(r'href="\./codigo-([^"]+)\.html"', lista)

    def test_ninguna_ficha_pasa_del_tope(self, montadas):
        destino, escritas = montadas
        for nombre in escritas:
            texto = (destino / nombre).read_text(encoding="utf-8")
            lista = self.RE_LISTA.search(texto)
            if lista:
                enlaces = re.findall(r'href="\./codigo-', lista.group(0))
                assert len(enlaces) <= pagina_incidencias._TOPE_DE_HERMANOS, nombre

    def test_en_la_familia_grande_van_los_vecinos_de_la_serie(self, montadas):
        lista, enlazados = self._hermanos(montadas, "BR-47")
        assert "Cerca de BR-47" in lista
        assert len(enlazados) == pagina_incidencias._VECINOS
        assert {"BR-46", "BR-48"} <= set(enlazados)
        assert all(re.fullmatch(r"BR-\d+", c) for c in enlazados), enlazados
        assert "BR-47" not in enlazados

    def test_y_la_familia_entera_queda_a_un_clic(self, montadas):
        lista, _ = self._hermanos(montadas, "BR-CO-10")
        total = sum(1 for c in codigos_del_paquete() if c.familia == "BR")
        assert f'href="./{pagina_incidencias.NOMBRE}#familia-BR"' in lista
        assert f"Los {total} de BR, en el catálogo" in lista

    def test_en_los_bordes_de_la_serie_no_se_queda_corta(self, montadas):
        """El primero no tiene a nadie delante: los doce van detrás."""
        _, enlazados = self._hermanos(montadas, "BR-01")
        assert len(enlazados) == pagina_incidencias._VECINOS

    def test_las_familias_pequenas_siguen_enteras(self, montadas):
        _, enlazados = self._hermanos(montadas, "REVOCACION-SOLO-OCSP")
        otros = [c.codigo for c in codigos_del_paquete()
                 if c.familia == "REVOCACION" and c.codigo != "REVOCACION-SOLO-OCSP"]
        assert sorted(enlazados) == sorted(otros)


class TestLasNegativas:
    """Las tres fallan calladas, que es por lo que hay que provocarlas."""

    def _plantilla(self, tmp_path, texto: str) -> pathlib.Path:
        copia = tmp_path / "incidencias.html"
        copia.write_text(texto, encoding="utf-8")
        return copia

    def test_sin_el_hueco_no_se_publican_160_paginas_vacias(self, tmp_path):
        original = PLANTILLA.read_text(encoding="utf-8")
        copia = self._plantilla(
            tmp_path, original.replace(pagina_incidencias.HUECO, "")
        )
        with pytest.raises(ValueError) as motivo:
            pagina_incidencias.montar_fichas(copia, tmp_path)
        assert "vacías" in str(motivo.value)

    def test_sin_la_marca_no_se_publican_160_titulares_equivocados(self, tmp_path):
        original = PLANTILLA.read_text(encoding="utf-8")
        copia = self._plantilla(
            tmp_path, original.replace("<!-- SOLO EL CATALOGO -->", "")
        )
        with pytest.raises(ValueError) as motivo:
            pagina_incidencias.montar_fichas(copia, tmp_path)
        assert "buscador" in str(motivo.value)

    def test_un_codigo_que_no_cabe_en_un_nombre_de_fichero_se_dice(
        self, tmp_path, monkeypatch
    ):
        """Hoy los 160 caben. El catálogo se lee del fuente y mañana no se sabe."""
        from validador.codigos import Codigo

        raro = Codigo("BR-{X}-8", ("error",), "iva.py", 1)
        monkeypatch.setattr(
            pagina_incidencias, "codigos_del_paquete", lambda *a, **k: [raro]
        )
        with pytest.raises(ValueError) as motivo:
            pagina_incidencias.montar_fichas(PLANTILLA, tmp_path)
        assert "BR-{X}-8" in str(motivo.value)


class TestQueSigaSiendoUnaConsulta:
    """No arrastra el intérprete, que son catorce megas para leer una tabla."""

    def test_no_carga_pyodide_ni_el_validador(self, montadas):
        destino, escritas = montadas
        texto = (destino / escritas[0]).read_text(encoding="utf-8")
        assert "pyodide" not in texto.lower()
        assert "glosa.js" not in texto


# --- Los SPFE- de Glosa-e no son los de la AEAT ----------------------------------
#
# Desde el 10-11-2026 la AEAT publica códigos de rechazo con el mismo prefijo:
# SPFE-CORE-18, SPFE-IDEN-02, SPFE-IDEN-05 y SPFE-REPR-01, en la respuesta de
# ejemplo de su validador. Los de Glosa-e se quedan como están (lo decidió el
# titular el 11-11-2026), y lo que los separa es que los oficiales acaban en un
# número y los de Glosa-e no llevan ninguno. Eso es lo que se guarda aquí, y
# que la ficha de cada uno lo diga.

_FORMA_DE_LA_AEAT = re.compile(r"^SPFE-.*\d")


class TestLosSpfeDeGlosaE:

    def test_ningun_codigo_de_glosa_e_tiene_la_forma_de_los_oficiales(self):
        propios = {c.codigo for c in codigos_del_paquete()} | set(glosario.CODIGOS)
        con_numero = sorted(c for c in propios if _FORMA_DE_LA_AEAT.match(c))
        assert not con_numero, (
            f"{con_numero}: un código de Glosa-e que empieza por SPFE- y lleva "
            "un número se confunde con los de rechazo de la AEAT, como "
            "SPFE-CORE-18. Ponle un nombre sin números.")

    def test_la_forma_distingue_los_oficiales(self):
        for oficial in ("SPFE-CORE-18", "SPFE-IDEN-02", "SPFE-IDEN-05", "SPFE-REPR-01"):
            assert _FORMA_DE_LA_AEAT.match(oficial)
        assert not _FORMA_DE_LA_AEAT.match("SPFE-QR-URL")

    def test_la_ficha_de_cada_spfe_dice_que_es_de_glosa_e(self, montadas):
        destino, escritas = montadas
        spfe = [n for n in escritas if n.startswith("codigo-SPFE-")]
        assert spfe
        for nombre in spfe:
            texto = (destino / nombre).read_text(encoding="utf-8")
            assert "es de Glosa-e, no de la AEAT" in texto, nombre
            assert "SPFE-CORE-18" in texto, nombre

    def test_y_la_de_los_demas_no(self, montadas):
        destino, escritas = montadas
        otra = next(n for n in escritas if n.startswith("codigo-BR-"))
        assert "no de la AEAT" not in (destino / otra).read_text(encoding="utf-8")
