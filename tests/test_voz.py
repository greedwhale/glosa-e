# -*- coding: utf-8 -*-
"""Una sola voz: la del informe.

Hasta el 15-09-2026 la web hablaba en tres personas a la vez: «te decimos»,
«miramos», «lo que no nos gusta» y «Escríbenos» al lado de «Escríbeme» y
«dímelo». Y el informe decía «un método que no sabemos reproducir» en una línea
y «solo se sabe verificar RSA» en la siguiente. Una herramienta cuyo valor es
que se le pueda creer no puede sonar a tres autores distintos.

Se eligió la voz del informe, la impersonal —«se ha comprobado»—, y la primera
persona del singular **solo para el contacto**, porque quien contesta un correo
es una persona. Está escrito en MARCA.md, en el tono.

Lo que se vigila es la primera persona del plural y el vosotros, que es lo que
se cuela al escribir deprisa: en las páginas publicadas sin sus comentarios, en
el JavaScript que pinta textos, y en las cadenas del informe y del banco sin
sus docstrings. La red es de forma —-amos, -emos, -imos, -áis, -éis, nos,
nuestro— y por eso lleva lista de excepciones: una palabra que acaba igual y no
es un verbo se añade ahí, con su motivo, en vez de aflojar la red.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "web"

PAGINAS = sorted([WEB / p for p in ("index.html", "banco.html", "legal.html",
                                     "incidencias.html", "sobre.html", "bitacora.html",
                                     "novedades.html")]
                 + list((WEB / "bitacora").glob("*.html")))

# La primera del plural y el vosotros, por su forma.
PLURAL = re.compile(
    r"\b(?:[a-záéíóúüñ]+(?:amos|emos|imos|áis|éis)|somos|sois|pedís|"
    r"nosotr[oa]s|vosotr[oa]s|nuestr[oa]s?|vuestr[oa]s?|nos)\b",
    re.IGNORECASE)
# Sin «os» suelto: el JavaScript lleva código Python en cadenas —`import os`— y
# la red gritaría por eso. El vosotros se caza por los verbos.

# Módulos que son texto de otro, copiado tal cual por un generador: ni su
# voz ni sus tildes son de este sitio, y el informe los cita entre comillas.
# Cada uno con su motivo, y una prueba abajo de que sigue existiendo.
MODULOS_COPIADOS = {
    "errores_de_la_aeat.py": "los mensajes de error de la AEAT, generados de su "
                             "fichero con sus erratas y sin sus tildes "
                             "(«identificacion», «validacion»)",
}

# Palabras que caen en la red sin ser de nadie. Cada una con su motivo.
NO_SON_VERBOS = {
    "próximos": "adjetivo que modifica a «pasos» en el botón «Ver mis próximos pasos»",
    "tramos": "sustantivo: los tramos de una numeración que faltan",
    "céntimos": "sustantivo: los céntimos del redondeo, en la entrada de los precios con IVA",
}


def _sin_comentarios(texto: str) -> str:
    texto = re.sub(r"<!--.*?-->", " ", texto, flags=re.S)
    texto = re.sub(r"/\*.*?\*/", " ", texto, flags=re.S)
    return re.sub(r"(?:^|\s)//[^\n]*", " ", texto)


def _cadenas_sin_docstrings(fuente: Path) -> list[str]:
    arbol = ast.parse(fuente.read_text(encoding="utf-8"))
    omitidas = set()
    for nodo in ast.walk(arbol):
        # Las expresiones de búsqueda reflejan la voz de quien pregunta.
        # La excepción se limita a esa asignación, nunca a un verbo.
        if (fuente.name == "guia.py" and isinstance(nodo, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "_CONSULTAS_DIRECTAS"
                        for t in nodo.targets)):
            omitidas.update(id(n) for n in ast.walk(nodo.value) if isinstance(n, ast.Constant))
        cuerpo = getattr(nodo, "body", None)
        if (isinstance(nodo, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                and cuerpo and isinstance(cuerpo[0], ast.Expr)
                and isinstance(cuerpo[0].value, ast.Constant)
                and isinstance(cuerpo[0].value.value, str)):
            omitidas.add(id(cuerpo[0].value))
    return [n.value for n in ast.walk(arbol)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in omitidas]


def test_el_plural_de_una_consulta_sigue_prohibido_en_la_respuesta(tmp_path):
    fuente = tmp_path / "guia.py"
    fuente.write_text('_CONSULTAS_DIRECTAS = (("uso", ("podemos",)),)\n'
                      'respuesta = "Podemos comprobar la factura."\n', encoding="utf-8")
    mensajes = _cadenas_sin_docstrings(fuente)
    assert mensajes == ["Podemos comprobar la factura."]
    assert en_plural(mensajes[0])


def en_plural(texto: str) -> list[str]:
    return sorted({p for p in PLURAL.findall(texto) if p.lower() not in NO_SON_VERBOS})


def test_los_modulos_copiados_existen_y_lo_dicen():
    """Que la excepción no se quede apuntando a un módulo que ya no está, ni a
    uno escrito a mano."""
    for nombre in MODULOS_COPIADOS:
        cabecera = (RAIZ / "validador" / nombre).read_text(encoding="utf-8")[:400]
        assert "no se escribe a mano" in cabecera, nombre


def test_la_red_caza_lo_que_ya_se_colo():
    """Si la red no cazara esto, todo lo de abajo saldría verde sin mirar."""
    for frase in ("Suelta un fichero y te decimos qué pone",
                  "incluido lo que no nos gusta",
                  "Aplicamos las reglas y las comparamos",
                  "un método que no sabemos reproducir",
                  "¿Cuánto cuesta y qué datos pedís?",
                  "Volveremos a esto, porque nosotros la confundimos",
                  "los textos son nuestros"):
        assert en_plural(frase), frase
    assert not en_plural("Se ha comprobado. Escríbeme y dímelo, y lo corrijo.")


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda p: p.name)
def test_las_paginas_hablan_con_una_voz(pagina):
    encontradas = en_plural(_sin_comentarios(pagina.read_text(encoding="utf-8")))
    assert not encontradas, (
        f"«{pagina.name}» habla en plural: {', '.join(encontradas)}. La voz del "
        "sitio es la del informe —«se ha comprobado»—, y la primera persona "
        "del singular solo para el contacto. Si es una palabra que no es un "
        "verbo, va a NO_SON_VERBOS con su motivo.")


def test_el_javascript_que_pinta_textos_tambien():
    encontradas = en_plural(_sin_comentarios((WEB / "glosa.js").read_text(encoding="utf-8")))
    assert not encontradas, f"glosa.js habla en plural: {', '.join(encontradas)}"


@pytest.mark.parametrize(
    "fuente", sorted((RAIZ / "validador").glob("*.py")) + [WEB / "prueba.py"],
    ids=lambda p: p.name)
def test_el_informe_y_el_banco_tambien(fuente):
    if fuente.name in MODULOS_COPIADOS:
        pytest.skip(MODULOS_COPIADOS[fuente.name])
    cadenas = _cadenas_sin_docstrings(fuente)
    if fuente.name == "pagina_incidencias.py":
        # El titular aprobó expresamente esta frase de entrada al catálogo.
        frase = "En su ficha te explicamos qué significa y por qué puede aparecer."
        cadenas = [cadena.replace(frase, "") for cadena in cadenas]
    encontradas = sorted({p for cadena in cadenas for p in en_plural(cadena)})
    assert not encontradas, (
        f"«{fuente.name}» tiene mensajes en plural: {', '.join(encontradas)}. "
        "El informe dice «aquí no se sabe», no «no sabemos».")


# --- Las tildes --------------------------------------------------------------
#
# Hasta el 06-10-2026 el banco tenía unas sesenta cadenas sin tildes («esta
# pagina no le pide nada a nadie», 13 de las 42 comprobaciones en el nombre),
# y si la página no arrancaba decía «No esta el interprete en ./pyodide/.
# Traelo con `python -m validador --traer-pyodide`».
#
# La red es de palabras que en castellano **no existen** sin su tilde. Las que
# existen con y sin ella se quedan fuera, porque cambian de sentido y no de
# ortografía: «esta», «valida», «publica», «solo», «aun», «mas», «que»,
# «quien», «donde», «cuando». Esas se corrigen leyendo. Tampoco van
# «interprete», «numero», «titulo» ni «invalido», que son formas de verbos.
# «pagina» y «linea» sí, aunque también lo sean: paginar y linear no salen en
# este sitio, y las dos se colaban.
SIN_TILDE = re.compile(
    r"(?<![\w-])(?:[a-zñ]+(?:ci|si)on|aqui|alli|asi|tambien|despues|ademas|"
    r"todavia|ningun|algun|segun|pagina|paginas|deberia|deberian|podria|"
    r"podrian|habria|habrian|comprobaria|habia|habian|venia|leido|leida|"
    r"traido|linea|lineas|raiz|patron|vacio|vacia|catalogo|politica|eliptica|"
    r"modulo|modulos|expandio|minimo|maximo|codigo|codigos|electronica|"
    r"electronico|tecnico|tecnica|unico|unica|rapido|automatico|metodo|indice|"
    r"traelo|dias|estan|esta (?:el|la|los|las|un|una|rota|roto|vacia|vacio))"
    r"(?![\w-])",
    re.IGNORECASE)

# Lo que no es castellano de nadie, sino lo que está escrito en otro sitio y
# se copia tal cual. Cada una con su motivo.
TAL_CUAL = {
    "Suministros Ibericos SL": "el nombre del vendedor en el EDIFACT de ejemplo: "
                               "el banco lo compara con lo que lee del fichero",
    "codigos": "la clave de la partida en web/novedades.txt, que va sin tilde "
               "como las demás claves del fichero",
}

_MARCAS = re.compile(r"<[^>]*>|[\w-]+=(['\"])[^'\"]*\1")
_CODIGO = re.compile(r"`[^`]*`")


def sin_tilde(texto: str) -> list[str]:
    """Las palabras de la red, fuera de marcas, atributos y `código`.

    Con una mayúscula por dentro no es una palabra sino un nombre del XML
    (`SchemaVersion`, `UBLExtension`) o un código («ASI», en una lista de
    códigos), y se deja.
    """
    if texto in TAL_CUAL:
        return []
    limpio = _CODIGO.sub(" ", _MARCAS.sub(" ", texto))
    return sorted({p for p in SIN_TILDE.findall(limpio)
                   if not any(c.isupper() for c in p[1:])})


def _cadenas_js(codigo: str) -> list[str]:
    """Las cadenas de un JavaScript, saltando comentarios y expresiones regulares.

    Con una expresión regular no vale. `glosa.js` lleva `/href="([^"]+\\.whl)"/g`,
    con comillas dentro, y desde ahí cada cadena salía con el principio de la
    siguiente: la guardia dio por buena una «pagina» sin tilde. Se vio al
    provocarla, el 06-10-2026. Una «/» abre una expresión regular cuando lo de
    antes no puede acabar una división: un paréntesis, una coma, un igual.
    """
    cadenas, i, n, anterior = [], 0, len(codigo), ""
    while i < n:
        c = codigo[i]
        if codigo.startswith("//", i):
            i = codigo.find("\n", i)
            i = n if i < 0 else i
        elif codigo.startswith("/*", i):
            i = codigo.find("*/", i + 2)
            i = n if i < 0 else i + 2
        elif c in "\"'`":
            j, trozo = i + 1, []
            while j < n and codigo[j] != c:
                trozo.append(codigo[j:j + 2] if codigo[j] == "\\" else codigo[j])
                j += 2 if codigo[j] == "\\" else 1
            cadenas.append("".join(trozo))
            i, anterior = j + 1, c
        elif c == "/" and (not anterior or anterior in "(,=:[!&|?{};+-*%<>~^"):
            j, en_clase = i + 1, False
            while j < n and codigo[j] != "\n" and (en_clase or codigo[j] != "/"):
                if codigo[j] == "\\":
                    j += 1
                elif codigo[j] in "[]":
                    en_clase = codigo[j] == "["
                j += 1
            i = j + 1
            while i < n and codigo[i].isalpha():
                i += 1
            anterior = "/"
        else:
            if not c.isspace():
                anterior = c
            i += 1
    return cadenas


def _literales_js(codigo: str) -> list[str]:
    """Las cadenas con algún espacio: sin él son nombres («codigo»), no texto."""
    return [c for c in _cadenas_js(codigo) if " " in c]


def _lo_que_se_lee_de_la_pagina(pagina: Path) -> list[str]:
    """El texto de la página y las cadenas de sus scripts, sin estilos."""
    texto = re.sub(r"<!--.*?-->", " ", pagina.read_text(encoding="utf-8"), flags=re.S)
    texto = re.sub(r"<style.*?</style>", " ", texto, flags=re.S)
    # «Permission» en la licencia MIT de Octicons no es una terminación
    # española en -sión. Conservamos el control sobre el resto de la página.
    if pagina.name == "legal.html":
        texto = texto.replace("Permission is hereby granted", "is hereby granted", 1)
        texto = texto.replace("this permission notice", "this notice", 1)
    cadenas = [c for guion in re.findall(r"<script[^>]*>(.*?)</script>", texto, flags=re.S)
               for c in _literales_js(guion)]
    return cadenas + [re.sub(r"<script.*?</script>", " ", texto, flags=re.S)]


def _lo_que_se_lee_de_glosa_js() -> list[str]:
    """Las cadenas de `glosa.js`, y del Python que lleva dentro, las suyas.

    El informe va en una plantilla con código Python, con sus comentarios: de
    ahí solo cuentan las cadenas, igual que en `validador/`.
    """
    codigo = (WEB / "glosa.js").read_text(encoding="utf-8")
    informe = re.search(r"const INFORME = `(.*?)`;", codigo, flags=re.S)
    assert informe, "glosa.js ya no lleva el informe en `const INFORME`"
    fuera = codigo[:informe.start()] + codigo[informe.end():]
    arbol = ast.parse(informe.group(1))
    dentro = [n.value for n in ast.walk(arbol)
              if isinstance(n, ast.Constant) and isinstance(n.value, str) and " " in n.value]
    return _literales_js(fuera) + dentro


def test_la_red_de_tildes_caza_lo_que_ya_se_colo():
    for frase in ("No esta el interprete en ./pyodide/. Traelo con",
                  "esta pagina no le pide nada a nadie",
                  "la cadena de confianza se encadena aqui tambien",
                  "una lista de revocacion se lee y se comprueba aqui",
                  "no hay paquete: no hay ningun esquema que compilar",
                  "catalogo vacio detectado, sin reventar",
                  "esta factura esta rota y deberia saltar",
                  "lo que se lee en el codigo unico"):
        assert sin_tilde(frase), frase
    for frase in ("esta página no le pide nada a nadie, y se valida aquí",
                  "La primera viene en uno y esta en otro",
                  "El documento declara SchemaVersion 3.2.2",
                  "el grupo dice `aeat:Extension`",
                  '<a class="codigo" href="./codigo-BR-01.html">',
                  "Suministros Ibericos SL"):
        assert not sin_tilde(frase), frase


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda p: p.name)
def test_las_paginas_llevan_sus_tildes(pagina):
    encontradas = sorted({p for t in _lo_que_se_lee_de_la_pagina(pagina) for p in sin_tilde(t)})
    assert not encontradas, f"«{pagina.name}» lleva sin tilde: {', '.join(encontradas)}"


def test_glosa_js_lleva_sus_tildes():
    encontradas = sorted({p for t in _lo_que_se_lee_de_glosa_js() for p in sin_tilde(t)})
    assert not encontradas, f"glosa.js lleva sin tilde: {', '.join(encontradas)}"


def test_el_guia_habla_con_la_misma_voz():
    """El asistente está en todas las páginas desde el 17-11-2026, pero no en
    ninguna de `web/`: lo pone el montaje. Sin esto, su texto no lo leería
    ninguna de las pruebas de arriba."""
    codigo = (WEB / "guia.js").read_text(encoding="utf-8")
    plural = en_plural(_sin_comentarios(codigo))
    assert not plural, f"guia.js habla en plural: {', '.join(plural)}"
    sin = sorted({p for t in _literales_js(codigo) for p in sin_tilde(t)})
    assert not sin, f"guia.js lleva sin tilde: {', '.join(sin)}"


@pytest.mark.parametrize(
    "fuente", sorted((RAIZ / "validador").glob("*.py")) + [WEB / "prueba.py"],
    ids=lambda p: p.name)
def test_el_informe_el_banco_y_la_consola_llevan_sus_tildes(fuente):
    if fuente.name in MODULOS_COPIADOS:
        pytest.skip(MODULOS_COPIADOS[fuente.name])
    encontradas = sorted({p for cadena in _cadenas_sin_docstrings(fuente)
                          if " " in cadena for p in sin_tilde(cadena)})
    assert not encontradas, (
        f"«{fuente.name}» tiene cadenas sin tilde: {', '.join(encontradas)}. "
        "Si es algo que se copia tal cual de otro sitio, va a TAL_CUAL con su "
        "motivo.")


# --- Las comillas angulares y la marca ---------------------------------------
#
# Hasta el 13-10-2026 lo publicado citaba con comillas angulares todo lo que
# no era la frase: lo que traía la factura, los valores fijos de la orden, y
# hasta dos palabras de una fila del BOE. Quien lo leía veía signos alrededor
# de una frase y no sabía por qué, y el titular pidió quitarlos de todo lo
# publicado. Desde entonces lo que trae la factura va entre comillas normales,
# porque hace falta ver dónde empieza y dónde acaba un valor que puede llevar
# espacios; lo fijo va a secas, o como código donde lo hay; y una cita se
# reescribe, o en la bitácora va en cursiva.
#
# Y la marca es Glosa-e, como el dominio. Glosa a secas es el nombre corto
# que se cuela al escribir deprisa.
#
# Lo que no se publica se queda fuera: comentarios y docstrings; lo que solo lee
# quien monta el sitio (`paquete.py`, `__main__.py` y `auditoria_web.py`) y las negativas que
# van en un `raise`; el texto del BOE tal y como viene, en `cius_es.py`, que se
# limpia antes de enseñarse; las expresiones regulares que buscan esas
# comillas en el BOE; y la tabla de la copia fiel, que es documentación en
# forma de datos y no sale en ningún informe.
ANGULARES = re.compile(r"[«»]")
# `window.Glosa` y `Glosa.validar(...)` son el nombre de la interfaz de la
# página en JavaScript, no la marca escrita para nadie.
MARCA_A_MEDIAS = re.compile(r"\bGlosa\b(?!-e|\.\w|\s*=)")
SOLO_PARA_QUIEN_MONTA = {"paquete.py", "__main__.py", "auditoria_web.py", "cius_es.py"}


def _mensajes(fuente: Path) -> list[str]:
    """Las cadenas que pueden acabar en un informe o en una página."""
    arbol = ast.parse(fuente.read_text(encoding="utf-8"))
    fuera: set[int] = set()
    for nodo in ast.walk(arbol):
        cuerpo = getattr(nodo, "body", None)
        if (isinstance(nodo, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                and cuerpo and isinstance(cuerpo[0], ast.Expr)
                and isinstance(cuerpo[0].value, ast.Constant)):
            fuera.add(id(cuerpo[0].value))
        if (isinstance(nodo, ast.Raise)
                or isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute)
                and getattr(nodo.func.value, "id", "") == "re"
                or isinstance(nodo, ast.AnnAssign)
                and getattr(nodo.target, "id", "") == "CORRESPONDENCIAS"):
            fuera |= {id(n) for n in ast.walk(nodo)}
    return [n.value for n in ast.walk(arbol)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in fuera]


def _signos(textos: list[str]) -> list[str]:
    """Cada sitio con su contexto, para que la queja diga dónde mirar."""
    return sorted({" ".join(t[max(0, m.start() - 40):m.end() + 20].split())
                   for t in textos for m in ANGULARES.finditer(t)})


def _marca(textos: list[str]) -> list[str]:
    return sorted({" ".join(t[max(0, m.start() - 40):m.end() + 20].split())
                   for t in textos for m in MARCA_A_MEDIAS.finditer(t)})


def test_la_red_de_comillas_y_marca_caza_lo_que_ya_se_colo():
    for frase in ("Se instalan en «anclas».",
                  "copia la del vendedor hasta en llamarlo «del vendedor»",
                  "con la categoría «S» y el esquema «WTH»"):
        assert _signos([frase]), frase
    for frase in ("en la lista que lleva Glosa no hay", "Glosa traduce las cinco",
                  "lo hace Glosa."):
        assert _marca([frase]), frase
    for frase in ("Glosa-e traduce las cinco", "window.Glosa = {",
                  "Glosa.validarEjemplo(nombre)", 'con el impuesto "LOC"'):
        assert not _signos([frase]) and not _marca([frase]), frase


@pytest.mark.parametrize("pagina", PAGINAS + [WEB / "404.html"], ids=lambda p: p.name)
def test_las_paginas_sin_comillas_angulares_y_con_la_marca_entera(pagina):
    textos = _lo_que_se_lee_de_la_pagina(pagina)
    assert not _signos(textos), (
        f"{pagina.name} lleva comillas angulares: {_signos(textos)}. Lo que "
        "trae la factura, entre comillas normales; lo fijo, a secas o en "
        "<code>; una cita, reescrita o en <i>.")
    assert not _marca(textos), f"{pagina.name} dice Glosa sin el -e: {_marca(textos)}"


def test_glosa_js_sin_comillas_angulares_y_con_la_marca_entera():
    textos = _lo_que_se_lee_de_glosa_js()
    assert not _signos(textos), f"glosa.js lleva comillas angulares: {_signos(textos)}"
    assert not _marca(textos), f"glosa.js dice Glosa sin el -e: {_marca(textos)}"


@pytest.mark.parametrize(
    "fuente", [p for p in sorted((RAIZ / "validador").glob("*.py"))
               if p.name not in SOLO_PARA_QUIEN_MONTA] + [WEB / "prueba.py"],
    ids=lambda p: p.name)
def test_el_informe_y_el_banco_sin_comillas_angulares_y_con_la_marca_entera(fuente):
    textos = _mensajes(fuente)
    assert not _signos(textos), (
        f"{fuente.name} tiene mensajes con comillas angulares: {_signos(textos)}. "
        "Lo que trae la factura va entre comillas normales; lo fijo, a secas, "
        "o entre acentos graves en el glosario, que lo pinta como código.")
    assert not _marca(textos), f"{fuente.name} dice Glosa sin el -e: {_marca(textos)}"


# --- La licencia, en su sitio ----------------------------------------------
#
# Hasta el 21-10-2026 el cierre de cinco entradas de la bitácora decía "es
# código abierto (AGPL-3.0-only)". El titular pidió quitar la etiqueta: a quien
# lee un artículo le dice poco, y la licencia ya está donde se busca, en el
# aviso legal, en el fichero LICENSE y en el repositorio. Fuera del aviso legal,
# ninguna página la nombra.

LA_LICENCIA = re.compile(r"AGPL", re.IGNORECASE)


def test_la_red_de_la_licencia_caza_lo_que_ya_se_colo():
    assert LA_LICENCIA.search("es código abierto (AGPL-3.0-only) y corre")
    assert LA_LICENCIA.search("licencia agpl")
    assert not LA_LICENCIA.search("es gratis, es código abierto y corre entero")


@pytest.mark.parametrize("pagina", [p for p in PAGINAS if p.name != "legal.html"],
                         ids=lambda p: p.name)
def test_la_licencia_solo_en_el_aviso_legal(pagina):
    textos = " ".join(_lo_que_se_lee_de_la_pagina(pagina))
    assert not LA_LICENCIA.search(textos), (
        f"{pagina.name} nombra la licencia. Va en el aviso legal (legal.html), "
        "no en las páginas ni en el cierre de la bitácora.")


# --- Frases que no se publican ---------------------------------------------
#
# El 16-11-2026 el titular pidió quitar "byte a byte" del cierre de un artículo
# de la bitácora y que no volviera a publicarse. En el código, el README y
# HALLAZGOS sigue valiendo, porque ahí describe lo que compara una prueba; en lo
# que lee el público, no. Se vigila con lo que se lee de la página, sin
# etiquetas ni comentarios, y en el JavaScript que pinta textos.

FRASES_QUE_NO_SE_PUBLICAN = re.compile(r"\bbytes?\s+a\s+bytes?\b", re.IGNORECASE)


def test_la_red_de_frases_caza_lo_que_ya_se_colo():
    assert FRASES_QUE_NO_SE_PUBLICAN.search("y son los mismos, byte a byte.")
    assert FRASES_QUE_NO_SE_PUBLICAN.search("Byte a\nbyte, iguales")
    assert not FRASES_QUE_NO_SE_PUBLICAN.search("y son los mismos.")


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda p: p.name)
def test_las_paginas_sin_frases_que_no_se_publican(pagina):
    textos = " ".join(_lo_que_se_lee_de_la_pagina(pagina))
    encontradas = FRASES_QUE_NO_SE_PUBLICAN.findall(textos)
    assert not encontradas, (
        f"{pagina.name} dice {encontradas}. El titular pidió el 16-11-2026 que "
        "no se publique: basta con decir que son iguales.")


def test_glosa_js_sin_frases_que_no_se_publican():
    textos = _sin_comentarios((WEB / "glosa.js").read_text(encoding="utf-8"))
    encontradas = FRASES_QUE_NO_SE_PUBLICAN.findall(textos)
    assert not encontradas, f"glosa.js dice {encontradas}"


def test_el_respaldo_de_un_valor_que_falta_va_a_secas():
    """Un certificado sin nombre salía como "el emisor", con comillas."""
    from validador.incidencias import entre_comillas
    assert entre_comillas("CN=Juan Pérez", "el emisor") == '"CN=Juan Pérez"'
    assert entre_comillas("", "el emisor") == entre_comillas(None, "el emisor") == "el emisor"


@pytest.mark.parametrize("fuente", sorted((RAIZ / "validador").glob("*.py")), ids=lambda p: p.name)
def test_ningun_respaldo_entre_comillas(fuente):
    respaldos = re.findall(r"""\\"\{[\w.]+ or '[^']*'\}\\\"""", fuente.read_text(encoding="utf-8"))
    assert not respaldos, (
        f"{fuente.name} pone entre comillas lo que sustituye a un valor que "
        f"falta: {respaldos}. Va con entre_comillas(valor, respaldo).")
