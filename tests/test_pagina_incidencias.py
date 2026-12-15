# -*- coding: utf-8 -*-
"""La página del catálogo, montada de verdad.

Por qué existe
--------------
`pagina_incidencias.py` genera `incidencias.html`, que es el catálogo público
de los códigos: la página a la que llega alguien que acaba de ver
`REVOCACION-OCSP-NO-VALE` en un informe y no sabe qué hacer con él.

Hasta el 6 de septiembre de 2026 **ninguna prueba la ejecutaba**. Lo único que
la tocaba comprobaba que la plantilla siguiera llevando su marca; el generador
en sí —el 70 % de sus líneas— se ejecutaba por primera vez **durante la
construcción en Vercel**, con el sitio ya a medio publicar. Un `KeyError` ahí
no es un test rojo: es un despliegue roto, o peor, una página publicada con la
mitad de la tabla.

Lo que se comprueba aquí es lo que hace la página útil o inútil, en este
orden: que cada código tenga su ancla —sin ella el enlace del informe no lleva
a ninguna parte—, que las cifras de arriba sean las de la tabla de abajo, y
que lo que no se sabe se diga en vez de rellenarse.
"""
from __future__ import annotations

import pathlib
import re

import pytest

from validador import iva, pagina_incidencias
from validador.codigos import Codigo, SinLeer, codigos_del_paquete, \
    sin_leer_del_paquete

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PLANTILLA = RAIZ / "web" / pagina_incidencias.NOMBRE


@pytest.fixture(scope="module")
def pagina(tmp_path_factory) -> str:
    """La página montada de verdad, con la plantilla y los códigos de hoy."""
    destino = tmp_path_factory.mktemp("sitio") / pagina_incidencias.NOMBRE
    cuantos = pagina_incidencias.montar_pagina(PLANTILLA, destino)
    assert cuantos == len(codigos_del_paquete()), (
        "montar_pagina dice haber metido otro número de códigos de los que hay")
    return destino.read_text(encoding="utf-8")


class TestLaPaginaQueSePublica:
    def test_todo_codigo_tiene_su_ancla(self, pagina):
        """Es para lo único que existe la página: `incidencias.html#EL-CODIGO`.

        Un código sin ancla no da error en ninguna parte. Deja a quien llega
        con el buscador en mitad de una tabla larga, buscando a ojo.
        """
        faltan = [c.codigo for c in codigos_del_paquete()
                  if f'id="{c.codigo}"' not in pagina]
        assert not faltan, (
            f"{len(faltan)} códigos salen en el catálogo sin ancla propia: "
            f"{', '.join(faltan[:8])}. El enlace del informe no llevaría a "
            "ellos.")

    def test_ninguna_ancla_se_repite(self, pagina):
        """Dos `id` iguales y el navegador se queda con el primero, en silencio."""
        anclas = re.findall(r'<article class="codigo-ficha" id="([^"]+)"', pagina)
        repetidas = sorted({a for a in anclas if anclas.count(a) > 1})
        assert not repetidas, f"anclas repetidas: {repetidas}"

    def test_la_cifra_de_arriba_es_la_de_la_tabla_de_abajo(self, pagina):
        """La cifra del titular la lee quien decide si fiarse."""
        dice = int(re.search(r"(\d+) códigos de Glosa-e en \d+ familias", pagina).group(1))
        hay = len(re.findall(r'<article class="codigo-ficha" id=', pagina))
        assert dice == hay == len(codigos_del_paquete())

    def test_no_anuncia_huecos_que_ya_no_tiene(self, pagina):
        """La página contaba los que no sabía leer, y ya no queda ninguno.

        Estuvo bien mientras fue verdad: seis patrones del IVA se componían al
        validar y la página los contaba a la vista en vez de fingir que el
        catálogo estaba entero. Hoy `iva.py` declara los sesenta y tres
        códigos que compone y el catálogo los trae, así que esa frase se ha
        ido con ellos.

        Esta prueba guarda las dos mitades: que no se anuncien huecos
        inexistentes, y que el día que vuelva a haberlos la página lo diga.
        """
        sin_leer = sin_leer_del_paquete()
        if sin_leer:
            assert f"<dd>{len(sin_leer)}</dd>" in pagina
            assert "se componen al validar" in pagina
        else:
            assert "se componen al validar" not in pagina, (
                "la página dice que hay códigos que se componen al validar y "
                "el lector no encuentra ninguno sin leer")

    def test_los_compuestos_tienen_su_ficha(self, pagina):
        """Los que se componen al validar salen como los demás, con su página.

        Es lo que faltaba: decenas de códigos que podían salirle a
        alguien en su informe y no tenían dónde mirar. Se comprueban contra lo
        que `iva.py` declara, no contra una lista escrita aquí, que envejece.
        """
        from validador.iva import CODIGOS_COMPUESTOS

        esperados = sorted({c for v in CODIGOS_COMPUESTOS.values() for c in v})
        assert esperados, "iva.py ya no declara ninguno y antes eran 54"
        faltan = [c for c in esperados if f'id="{c}"' not in pagina]
        assert not faltan, (
            f"{len(faltan)} códigos compuestos sin ficha en la página: "
            + ", ".join(faltan[:8]))

    def test_no_queda_ningun_hueco_de_plantilla(self, pagina):
        assert pagina_incidencias.HUECO not in pagina
        assert pagina_incidencias.HUECO_RECHAZOS not in pagina

    def test_los_rechazos_tienen_sus_anclas_y_su_fuente(self, pagina):
        from validador import errores_de_la_aeat

        anclas = re.findall(r'<dt id="rechazo-([^"]+)"', pagina)
        assert sorted(anclas) == sorted(errores_de_la_aeat.REGLAS)
        assert f'Lista de la AEAT del {errores_de_la_aeat.PUBLICADA}' in pagina
        assert f'href="{pagina_incidencias.FUENTE_RECHAZOS}"' in pagina
        assert 'id="BR-01"' in pagina and 'id="rechazo-BR-01"' in pagina
        assert 'id="rechazo-BR-ES-04"' in pagina and 'id="rechazo-BR-ES-4"' not in pagina

    def test_el_indice_muestra_los_rechazos_actualizados(self, pagina):
        from lxml import html
        from validador import errores_de_la_aeat

        documento = html.fromstring(pagina)
        for codigo in ("BR-ES-09", "SPFE-CORE-52"):
            ancla, = documento.xpath('//*[@id=$id]', id=f"rechazo-{codigo}")
            assert ancla.text_content() == codigo
            mensajes = ancla.xpath("following-sibling::*[1]/ul/li/text()")
            assert mensajes == list(errores_de_la_aeat.REGLAS[codigo])
        assert "si hay importes rectificados (BG-24) solo puede haber hasta tres" in mensajes[2]

    def test_la_pagina_se_puede_leer_como_html(self, pagina):
        """Que lo generado no rompa la plantilla que lo envuelve.

        Se monta pegando cadenas, así que una comilla mal puesta no falla: sale
        una página que el navegador lee a medias y una tabla que se corta por
        donde nadie sabe.
        """
        from lxml import html as lhtml

        arbol = lhtml.fromstring(pagina)
        fichas = arbol.xpath("//article[contains(@class,'codigo-ficha')]")
        assert len(fichas) == len(codigos_del_paquete())


class TestLoQueSeDiceDeCadaCodigo:
    def test_cada_uno_dice_de_que_norma_sale(self, pagina):
        for codigo in codigos_del_paquete():
            etiqueta, _ = pagina_incidencias._norma(codigo.codigo)
            assert etiqueta, f"{codigo.codigo} sin norma"

    def test_la_pagina_y_el_informe_dicen_la_misma_norma(self):
        """Los dos caminos, código a código, sobre el catálogo entero.

        Eran dos tablas escritas por separado, y el 15-09-2026 no decían lo
        mismo en 16 de los 371 códigos: los doce `IVA-*` salían aquí como «Ley
        del IVA» —o sea, exigidos por una ley— y en el informe como criterio
        propio, que es lo que son; `ANCLAS-SIN-RENOVAR` salía aquí como firma y
        allí como «Formato»; y tres más caían allí en un cajón que se leía
        «Formato» sin serlo.

        Que hoy salga verde no es mérito de esta prueba: la tabla ya es una
        sola, en `normas.py`. Lo que esta prueba impide es que vuelva a haber
        dos, que es lo que pasó.
        """
        from validador import factura
        from validador.incidencias import ERROR, Incidencia

        distintos = []
        for codigo in codigos_del_paquete():
            en_la_pagina = pagina_incidencias._norma(codigo.codigo)[0]
            en_el_informe = factura.origen(Incidencia(codigo.codigo, ERROR, ""))
            if en_la_pagina != en_el_informe:
                distintos.append(
                    f"{codigo.codigo}: página «{en_la_pagina}», informe "
                    f"«{en_el_informe}»")
        assert not distintos, (
            "La misma queja cambia de norma según dónde se lea:\n  "
            + "\n  ".join(distintos))

    def test_lo_que_no_sale_de_ninguna_norma_lo_dice(self):
        """El cajón de por defecto es «De la casa», no «Formato».

        Un código nuestro que nadie haya clasificado tiene que salir como lo
        que es —una opinión de este validador— y no como un problema del
        formato del documento, que es lo que decía el informe de
        `SIN-SOPORTE`, `PERFIL-SIN-EN16931` y `VALIDADOR-SE-ATRAGANTA`.
        """
        assert pagina_incidencias._norma("CHORRADA-SIN-NORMA")[0] == "De la casa"
        for codigo in ("SIN-SOPORTE", "PERFIL-SIN-EN16931", "VALIDADOR-SE-ATRAGANTA"):
            assert pagina_incidencias._norma(codigo)[0] == "De la casa", codigo

    def test_el_revocado_no_es_un_problema_de_la_lista(self):
        """El fallo que ya se cazó una vez, escrito para que no vuelva.

        `REVOCADO` es el resultado de haber leído la lista bien, no un
        problema de formato. Sale de `REVOCA` sin guion, y clasificarlo por
        familia lo mandaba a «De la casa».
        """
        assert pagina_incidencias._norma("REVOCADO")[0] == "Firma electrónica"
        assert pagina_incidencias._norma("REVOCACION-OCSP-NO-VALE")[0] == \
            "Firma electrónica"

    def test_lo_que_no_tiene_explicacion_se_dice(self, tmp_path):
        """Un catálogo con huecos a la vista sirve; uno que parafrasea, no."""
        huerfano = Codigo(codigo="CHORRADA-SIN-GLOSA", gravedades=("error",),
                          modulo="inventado.py", linea=1)
        salida = pagina_incidencias._cuerpo([huerfano], [])
        assert "Sin explicación escrita todavía" in salida
        assert "<dt>Sin explicar</dt><dd>1</dd>" in salida

    def test_una_gravedad_variable_se_explica_en_vez_de_disimularse(self):
        doble = Codigo(codigo="BR-01", gravedades=("error", "aviso"),
                       modulo="en16931.py", linea=1)
        salida = pagina_incidencias._cuerpo([doble], [])
        assert "más de una gravedad" in salida

    def test_sin_codigos_sin_leer_no_se_inventa_la_fila(self):
        salida = pagina_incidencias._cuerpo(
            [Codigo("BR-01", ("error",), "en16931.py", 1)], [])
        assert "Compuestos al validar" not in salida
        assert "se componen al validar" not in salida

    def test_los_que_no_se_leen_se_cuentan_con_su_patron(self):
        salida = pagina_incidencias._cuerpo(
            [Codigo("BR-01", ("error",), "en16931.py", 1)],
            [SinLeer(modulo="iva.py", linea=42, patron="BR-{}-8")])
        assert "Compuestos al validar" in salida
        assert "<dd>1</dd>" in salida


class TestLoQueTieneQueFallar:
    def test_sin_la_marca_no_se_publica_una_pagina_vacia(self, tmp_path):
        """Provocado: es el fallo que no daría error por su cuenta.

        Sin la marca, `replace` no sustituye nada y sale una página perfecta,
        con su cabecera y su pie, y sin un solo código dentro.
        """
        plantilla = tmp_path / "sin-marca.html"
        plantilla.write_text("<html><body>nada</body></html>", encoding="utf-8")
        with pytest.raises(ValueError) as fallo:
            pagina_incidencias.montar_pagina(plantilla, tmp_path / "sale.html")
        assert pagina_incidencias.HUECO in str(fallo.value)
        assert not (tmp_path / "sale.html").exists(), (
            "ha escrito el fichero antes de fallar: quedaría publicada la "
            "página vacía y encima con el error dado")

    def test_lo_que_viene_de_fuera_va_escapado(self):
        """Los códigos salen del fuente, pero el glosario lo escribe alguien."""
        salida = pagina_incidencias._cuerpo(
            [Codigo('X"><script>', ("error",), "inventado.py", 1)], [])
        assert "<script>" not in salida
        assert "&lt;script&gt;" in salida


class TestLasDireccionesViejas:
    """Lo que se publicó con un nombre sigue llevando a su ficha.

    Del 11 al 13 de septiembre de 2026 las fichas del IVA salieron como
    `codigo-BR-S-8`, y la norma las llama `BR-S-08`. Se corrigió el nombre, y
    eso deja las direcciones viejas —ya en el sitemap que leyeron Google y
    Bing— apuntando a nada. Una redirección permanente las lleva a la buena.

    Se comprueba contra el catálogo y no contra una lista: cualquier código
    que la norma escriba con un cero delante tiene que tener su alias sin él,
    se haya publicado así o no —`BR-CL-01` nunca salió como `BR-CL-1`—,
    porque sin el cero es como lo teclea de memoria quien lo busca.
    """

    VERCEL = RAIZ / "vercel.json"

    def _redirecciones(self) -> dict[str, dict]:
        import json

        datos = json.loads(self.VERCEL.read_text(encoding="utf-8"))
        return {r["source"]: r for r in datos.get("redirects", [])}

    def test_cada_nombre_sin_el_cero_lleva_a_su_ficha(self):
        redirecciones = self._redirecciones()
        faltan = []
        for codigo in sorted(c.codigo for c in codigos_del_paquete()):
            corto = re.sub(r"^(BR-[A-Z]+-)0(\d)$", r"\1\2", codigo)
            if corto == codigo:
                continue
            viejo = "/" + pagina_incidencias.FICHA.format(corto).removesuffix(".html")
            nuevo = "/" + pagina_incidencias.FICHA.format(codigo).removesuffix(".html")
            r = redirecciones.get(viejo)
            if not r or r.get("destination") != nuevo or r.get("permanent") is not True:
                faltan.append(viejo)
        assert not faltan, (
            f"{len(faltan)} direcciones viejas sin redirección permanente: "
            + ", ".join(faltan[:6]))

    # Los códigos que tienen o tuvieron ficha publicada, versionados: el
    # sitemap se construye y no se puede mirar desde aquí.
    PUBLICADAS = RAIZ / "tests" / "fichas_publicadas.txt"

    # Los tres que se retiraron el 11-10-2026, al poner las reglas del anexo
    # al texto de la orden, con la ficha que los sustituye: la nota del
    # borrador pasó a ser la del alcance, y las dos líneas de cobro de abril,
    # que la orden ya no tiene, dan ahora SPFE-LINEA-DE-COBRO.
    SUSTITUTOS = {
        "SPFE-BORRADOR": "SPFE-ALCANCE",
        "SPFE-RECARGO-DE-EQUIVALENCIA": "SPFE-LINEA-DE-COBRO",
        "SPFE-GRUPO-DE-ENTIDADES": "SPFE-LINEA-DE-COBRO",
        # Y la del 07-10-2026, que se apuntó tarde (en fichas_publicadas.txt).
        # Decía que la cuota de la copia va sin el recargo de equivalencia; con
        # la orden el recargo va en el desglose del IVA, y lo que queda de
        # aquello lo explica COPIA-TOTAL, que salía con ella.
        "COPIA-CUOTA": "COPIA-TOTAL",
    }

    def _publicadas(self) -> set[str]:
        lineas = self.PUBLICADAS.read_text(encoding="utf-8").splitlines()
        return {l.strip() for l in lineas if l.strip() and not l.startswith("#")}

    def test_cada_codigo_del_glosario_esta_apuntado_como_publicado(self):
        """Para que el día que se retire se sepa que tenía ficha."""
        faltan = sorted({c.codigo for c in codigos_del_paquete()} - self._publicadas())
        assert not faltan, (
            f"{len(faltan)} códigos sin apuntar en tests/fichas_publicadas.txt: "
            + ", ".join(faltan[:6]) + ". Al publicarse tendrán ficha: apúntalos.")

    def test_un_codigo_retirado_lleva_a_otra_ficha(self):
        """Ni un 404 donde los buscadores ya tienen la dirección.

        Medido el 11-10-2026: `/codigo-SPFE-BORRADOR` contestaba 200 en
        producción y estaba en el sitemap. Con el código fuera del glosario,
        el sitio se monta sin su ficha y la dirección se queda en nada. Que
        la redirección lleve a una ficha que existe lo mira la prueba de
        abajo.
        """
        retirados = self._publicadas() - {c.codigo for c in codigos_del_paquete()}
        redirecciones = self._redirecciones()
        sin_redireccion = [
            codigo for codigo in sorted(retirados)
            if not (r := redirecciones.get(
                "/" + pagina_incidencias.FICHA.format(codigo).removesuffix(".html")))
            or r.get("permanent") is not True
        ]
        assert not sin_redireccion, (
            "códigos retirados cuya ficha publicada se queda sin dirección: "
            + ", ".join(sin_redireccion))

    def test_los_retirados_del_11_10_llevan_a_la_ficha_que_los_sustituye(self):
        redirecciones = self._redirecciones()
        for viejo, nuevo in self.SUSTITUTOS.items():
            origen = "/" + pagina_incidencias.FICHA.format(viejo).removesuffix(".html")
            destino = "/" + pagina_incidencias.FICHA.format(nuevo).removesuffix(".html")
            assert redirecciones[origen]["destination"] == destino, origen

    def test_las_del_igic_y_del_ipsi_llevan_a_su_categoria(self):
        """BR-AF a BR-IG y BR-AG a BR-IP, número a número, y no al revés.

        Las fichas del IGIC y del IPSI se publicaron como `BR-AF-*` y
        `BR-AG-*` hasta el 24-10-2026, cuando la copia fijada pasó a la 1.3.17
        y aquí se llamaron otra vez `BR-IG-*` y `BR-IP-*`. Que las dos
        familias se crucen no lo vería nadie: la ficha de destino existe. Y en
        CII la 1.3.17 sí las cruzó, así que la tentación está ahí.
        """
        redirecciones = self._redirecciones()
        for viejo, nuevo, categoria in (("AF", "IG", "L"), ("AG", "IP", "M")):
            assert iva.REGLAS[categoria].codigo == nuevo
            for n in range(1, 11):
                origen = f"/codigo-BR-{viejo}-{n:02d}"
                assert redirecciones[origen]["destination"] == f"/codigo-BR-{nuevo}-{n:02d}", origen
                if n < 10:
                    corto = f"/codigo-BR-{viejo}-{n}"
                    assert redirecciones[corto]["destination"] == f"/codigo-BR-{nuevo}-{n:02d}", corto

    def test_cada_ficha_redirigida_esta_apuntada(self):
        """Lo que se redirige es una ficha que existió o el alias sin cero de
        una (de hoy o retirada: `BR-AF-2` nunca fue ficha, pero así teclea
        `BR-AF-02` quien lo busca de memoria). Una ficha que existió tiene que
        estar en la lista: si se quitara de ella, la prueba de los retirados
        dejaría de mirarla."""
        publicadas = self._publicadas()
        alias = {re.sub(r"^(BR-[A-Z]+-)0(\d)$", r"\1\2", c) for c in publicadas}
        sueltas = sorted(
            origen for origen in self._redirecciones()
            if origen.startswith("/codigo-")
            and (codigo := origen.removeprefix("/codigo-")) not in alias
            and codigo not in publicadas)
        assert not sueltas, (
            "se redirigen y no están en tests/fichas_publicadas.txt: "
            + ", ".join(sueltas))

    @staticmethod
    def _con_historia(*commits):
        """Se salta donde no hay historia: GitHub saca la copia sin ella."""
        import subprocess
        try:
            superficial = subprocess.run(
                ["git", "rev-parse", "--is-shallow-repository"], cwd=RAIZ,
                capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            pytest.skip("no hay git, o esto no es una copia del repositorio")
        if superficial == "true":
            pytest.skip("la copia no trae la historia")
        for commit in commits:
            if subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"],
                              cwd=RAIZ, capture_output=True).returncode:
                pytest.skip(f"la copia no trae {commit}")

    def test_la_lista_de_publicadas_solo_crece(self):
        """Una ficha que tuvo dirección la sigue teniendo: lo que estuvo en la
        lista en cualquier commit sigue en ella. Es lo que impide quitar a la
        vez una línea y su redirección, que juntas no las ve otra prueba."""
        import subprocess
        self._con_historia("HEAD")
        ruta = "tests/fichas_publicadas.txt"
        versiones = subprocess.run(
            ["git", "log", "--format=%h", "--", ruta], cwd=RAIZ,
            capture_output=True, text=True, check=True).stdout.split()
        assert versiones, "la lista no tiene historia"
        hoy = self._publicadas()
        for commit in versiones:
            antes = subprocess.run(["git", "show", f"{commit}:{ruta}"], cwd=RAIZ,
                                   capture_output=True, text=True,
                                   encoding="utf-8").stdout.splitlines()
            perdidas = {l.strip() for l in antes
                        if l.strip() and not l.startswith("#")} - hoy
            assert not perdidas, (
                f"{', '.join(sorted(perdidas))} estaban en la lista en {commit} "
                "y ya no: su ficha tuvo dirección y dejaría de vigilarse")

    def test_el_recorrido_de_la_historia_ve_lo_que_se_retiro(self):
        """La herramienta que mide la historia entera no va en la suite (diez
        minutos), pero se le prueba lo que tiene que saber hacer, sobre tres
        commits: ver irse COPIA-CUOTA el 07-10-2026, con el lector de hoy, y
        leer uno de septiembre con el suyo, donde las fichas del IVA se
        llamaban sin cero."""
        from herramientas import fichas_que_existieron as recorrido
        self._con_historia("9a33561", "c7ba6e5")
        antes, despues = recorrido.codigos_de("9a33561^"), recorrido.codigos_de("9a33561")
        assert "COPIA-CUOTA" in antes and "COPIA-CUOTA" not in despues
        septiembre = recorrido.codigos_de("c7ba6e5")
        assert {"BR-S-8", "BR-AE-1"} <= septiembre
        # Y lo que vio está apuntado: es la razón de ser de la lista.
        assert (antes | despues | septiembre) <= self._publicadas()

    def test_ninguna_redireccion_lleva_a_otra_redireccion(self):
        """Una cadena cuesta un salto más, y los buscadores no siguen muchos."""
        redirecciones = self._redirecciones()
        encadenadas = [o for o, r in redirecciones.items() if r["destination"] in redirecciones]
        assert not encadenadas, ", ".join(encadenadas)

    def test_ninguna_redireccion_tapa_una_ficha_ni_lleva_a_ninguna_parte(self):
        """Una redirección mal puesta es peor que un 404: se lleva la buena."""
        hay = {"/" + pagina_incidencias.FICHA.format(c.codigo).removesuffix(".html")
               for c in codigos_del_paquete()}
        for origen, r in self._redirecciones().items():
            if not origen.startswith("/codigo-"):
                continue
            assert origen not in hay, f"{origen} es una ficha y se redirige"
            assert r["destination"] in hay, (
                f"{origen} lleva a {r['destination']}, que no existe")


class TestElFiltro:
    """El buscador de arriba, «Filtrar por código o por texto».

    Estuvo roto sin que nada lo dijera. El guion marcaba bien —el contador
    decía «2 códigos de 390»— y se seguían viendo las 390 fichas: el
    `display: grid` de `.codigo-ficha` le ganaba al `display: none` con el que
    el navegador cumple `hidden`, que es la regla que menos manda. Medido en
    producción el 24-09-2026. Lo arregla una regla de `glosa.css`, y esto
    vigila que siga ahí, que siga mandando y que el filtro siga contando con
    ella.
    """

    ESTILO = RAIZ / "web" / "glosa.css"

    def _reglas_de_primer_nivel(self) -> list[tuple[str, str]]:
        """(selector, cuerpo) de cada regla que no va dentro de otra.

        Dentro de un `@media` no vale: esconder tiene que funcionar en todas
        las pantallas, no en las que cumplan una condición.
        """
        css = re.sub(r"/\*.*?\*/", "", self.ESTILO.read_text(encoding="utf-8"),
                     flags=re.S)
        reglas, nivel, inicio, cuerpo, selector = [], 0, 0, 0, ""
        for i, letra in enumerate(css):
            if letra == "{":
                if nivel == 0:
                    selector, cuerpo = css[inicio:i].strip(), i + 1
                nivel += 1
            elif letra == "}":
                nivel -= 1
                if nivel == 0:
                    reglas.append((selector, css[cuerpo:i].strip()))
                    inicio = i + 1
        return reglas

    def test_hidden_esconde_aunque_la_pagina_diga_otro_display(self):
        """`!important`, porque sin él manda el orden y `glosa.css` va antes.

        Las dos reglas pesan lo mismo —una clase contra un atributo—, así que
        gana la última, y la de cada página va en su `<style>`, detrás de la
        hoja compartida. Sin `!important`, `.codigo-ficha` volvía a ganar.
        """
        cuerpos = [c for s, c in self._reglas_de_primer_nivel() if s == "[hidden]"]
        assert any(re.fullmatch(r"display:\s*none\s*!important;?", c)
                   for c in cuerpos), (
            "glosa.css tiene que decir `[hidden] { display: none !important; }` "
            "fuera de cualquier @media. Sin eso, el filtro del catálogo marca "
            "las fichas como escondidas y se siguen viendo todas. Tiene: "
            f"{cuerpos or 'ninguna regla [hidden] de primer nivel'}")

    def test_el_catalogo_esconde_con_hidden_y_carga_esa_hoja(self, pagina):
        """Si el filtro deja de usar `hidden`, la prueba de arriba no vigila nada."""
        assert '<link rel="stylesheet" href="./glosa.css">' in pagina
        assert 'd.ficha.hidden = q !== "" && !vistas.has(d);' in pagina, (
            "El filtro ya no esconde las fichas con `hidden`. Comprueba en el "
            "navegador que las esconde de verdad y cambia esta prueba para que "
            "vigile lo que use ahora.")


@pytest.fixture(scope="module")
def datos(pagina):
    """Cada ficha como la ve el guion del filtro: su id y su texto, sin tildes."""
    from lxml import html as lhtml

    arbol = lhtml.fromstring(pagina)
    fichas = arbol.xpath('//*[contains(concat(" ", @class, " "), " codigo-ficha ")]')
    assert len(fichas) == len(codigos_del_paquete())
    return [{"id": f.get("id"),
             "codigo": TestLoQueEnseniaElFiltro._compacto(f.get("id")),
             "texto": TestLoQueEnseniaElFiltro._plano(f.text_content())}
            for f in fichas]


class TestLoQueEnseniaElFiltro:
    """Qué fichas salen al filtrar, y en qué orden se le dicen a quien busca.

    Arreglado el `hidden`, el titular probó «sello» y seguía sin filtrar bien:
    salían 19 fichas, y las tres primeras eran CADENA-CADUCADA, FIRMA-CADUCADA
    y REVOCACION-POSTERIOR, que solo nombran el sello de tiempo en su
    explicación y van antes en la página. La familia SELLO empezaba 2300 px
    más abajo, debajo de un resumen que no se movía y de títulos que seguían
    diciendo «6 códigos» encima de una sola ficha. Medido el 24-09-2026.

    Aquí no hay navegador que ejecute el guion, así que se hace lo de
    `test_pegar.py`: la función que elige va copiada tal cual, y si la de la
    página cambia, esta prueba se niega hasta que se copie la nueva. Con eso,
    lo que se comprueba abajo contra los 390 códigos de verdad es lo que hace
    la página y no una imitación suya.
    """

    PLANO = r"""function plano(texto) {
  return texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}"""
    COMPACTO = """function compacto(texto) {
  return plano(texto).replace(/[^a-z0-9]/g, "");
}"""
    QUE_ENSENIAR = """function elegir(q, datos, conTexto) {
  const qc = compacto(q);
  const porCodigo = datos.filter((d) => qc !== "" && d.codigo.includes(qc));
  const yaEstan = new Set(porCodigo);
  const porTexto = datos.filter((d) => !yaEstan.has(d) && d.texto.includes(q));
  const vistas = porCodigo.length && !conTexto ? porCodigo : porCodigo.concat(porTexto);
  return { porCodigo, porTexto, vistas: new Set(vistas) };
}"""

    @staticmethod
    def _plano(texto: str) -> str:
        import unicodedata

        sin = unicodedata.normalize("NFD", texto)
        return re.sub("[\u0300-\u036f]", "", sin).lower()

    @classmethod
    def _compacto(cls, texto: str) -> str:
        return re.sub(r"[^a-z0-9]", "", cls._plano(texto))

    def _elegir(self, q, datos, con_texto=False):
        """El mismo algoritmo que `elegir()` de la página, línea a línea."""
        q = self._plano(q.strip())
        qc = self._compacto(q)
        por_codigo = [d for d in datos if qc != "" and qc in d["codigo"]]
        ya = {d["id"] for d in por_codigo}
        por_texto = [d for d in datos if d["id"] not in ya and q in d["texto"]]
        vistas = por_codigo if por_codigo and not con_texto else por_codigo + por_texto
        return ([d["id"] for d in por_codigo], [d["id"] for d in por_texto],
                [d["id"] for d in vistas])

    def test_la_pagina_elige_como_esta_prueba(self, pagina):
        for trozo in (self.PLANO, self.COMPACTO, self.QUE_ENSENIAR):
            assert trozo in pagina, (
                "La página ya no elige como la copia de esta prueba. Si el "
                "cambio es a propósito, cópialo aquí y en `_elegir`, y mira en "
                "el navegador lo que enseña con «sello». Falta:\n" + trozo)

    def test_sello_trae_la_familia_sello_y_nada_mas(self, datos):
        por_codigo, por_texto, vistas = self._elegir("sello", datos)
        sello = sorted(c.codigo for c in codigos_del_paquete() if c.familia == "SELLO")
        assert sorted(vistas) == sello, (
            f"Con «sello» se ven {len(vistas)} fichas y la familia SELLO tiene "
            f"{len(sello)}: {sorted(set(vistas) ^ set(sello))[:6]}")
        # Las que solo lo nombran siguen ahí, contadas, para quien las pida.
        assert por_texto and not any(i.startswith("SELLO-") for i in por_texto)
        _, _, todas = self._elegir("sello", datos, con_texto=True)
        assert sorted(todas) == sorted(por_codigo + por_texto)

    def test_sin_tildes_ni_guiones(self, datos):
        assert self._elegir("revocacion", datos) == self._elegir("revocación", datos)
        assert self._elegir("revocacion", datos)[0], "REVOCACION-* no sale sin tilde"
        assert self._elegir("sello tiempo", datos)[2] == ["SELLO-TIEMPO"]
        assert self._elegir("br01", datos)[2] == ["BR-01"]

    def test_lo_que_no_es_nombre_de_nada_se_busca_en_el_texto(self, datos):
        # «Plazo» sale en tres fichas y en el nombre de ningún código. Hasta el
        # 11-10-2026 era «fecha», y ese día pasó a ser parte de un nombre,
        # SPFE-FECHA-DE-PAGO: la prueba se puso en rojo, que es lo que tenía
        # que hacer.
        por_codigo, por_texto, vistas = self._elegir("plazo", datos)
        assert not por_codigo and por_texto and vistas == por_texto

    def test_mientras_se_filtra_el_resumen_se_aparta_y_los_titulos_cuentan(self, pagina):
        assert 'resumen.hidden = q !== "";' in pagina, (
            "El resumen del catálogo vuelve a quedarse entre el buscador y el "
            "primer resultado.")
        assert 'q ? aqui + " de " + titulos.get(s) : titulos.get(s);' in pagina, (
            "Los títulos de familia vuelven a decir el total con una sola "
            "ficha a la vista.")
