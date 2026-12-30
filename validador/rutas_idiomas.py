"""Registro del piloto. Las revisiones se anotan tras revisarlas, nunca al montar."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, fields, replace
from decimal import Decimal
from pathlib import Path

from validador import idiomas


@dataclass(frozen=True)
class Par:
    clave: str
    es: str
    en: str
    dependencias: tuple[str, ...]


PARES = (
    Par("portada", "index.html", "en.html", ("BR-CO-10.suma", "BR-S-08.suma", "FIRMA-POR-FUERA.ausente")),
    Par("desarrolladores", "desarrolladores.html", "en/developers.html", ("BR-CO-10.suma", "BR-S-08.suma")),
    Par("BR-CO-10", "codigo-BR-CO-10.html", "en/errors/BR-CO-10.html", ("BR-CO-10.suma",)),
)


def ruta(archivo: str) -> str:
    return "/" if archivo == "index.html" else "/" + archivo.removesuffix(".html")


def archivo(url: str) -> str:
    if url == "/":
        return "index.html"
    if not re.fullmatch(r"/[\w-]+(?:/[\w-]+)*", url) or url == "/index":
        raise ValueError(f"Ruta sin normalizar: {url}")
    return url[1:] + ".html"


def alternativas(nombre: str) -> dict[str, str]:
    for par in PARES:
        if nombre in (par.es, par.en):
            return {"es": ruta(par.es), "en": ruta(par.en)}
    return {}


@dataclass(frozen=True)
class Revision:
    clave: str
    idioma: str
    parametros: tuple[tuple[str, str], ...]
    huella: str
    estado: str


# Revisión del piloto UBL. No recalcular estas referencias durante el montaje.
_IMPORTES = (("calculado", "Decimal"), ("declarado", "Decimal"))
_XML = (("literal", "str | None"), ("moneda", "str | None"))
REVISIONES = (
    Revision("BR-CO-10.suma", "en", _IMPORTES + (("cantidad", "int"),) + _XML,
             "905eb8ba41c3c29228969e6bcf97481e15217dfafcc4dd86f31016102540749b", "revisada"),
    Revision("BR-S-08.suma", "en", _IMPORTES + (("tipo", "Decimal | None"),
             ("conceptos", "tuple[tuple[str, str], ...]")) + _XML,
             "e61d7f31b2396da3e2160f91994b401808a5a44f89d98690e9e6d89b90072817", "revisada"),
    Revision("FIRMA-POR-FUERA.ausente", "en", (),
             "d43aa30f1fc1c0c2e1c6d1224e03a0bf3f8f3c6c7afb35f66fef55399bed121f", "revisada"),
    Revision("portada", "en", (),
             "be7a8c914490bd7fc889f28a5bd58e15db5310398303183fd62d57fc3d89f9f0", "revisada"),
    Revision("desarrolladores", "en", (),
             "bdd78870fa9f4cfbb09c524c273bc1bfea0f1a593d473810c8612a4a31c42a2b", "revisada"),
    Revision("BR-CO-10", "en", (),
             "877f82e512b3a91740784e38b50b41b37f82e7d728c39b03725272aa48a83ed0", "revisada"),
)


def fuentes(web: Path) -> set[str]:
    nombres = [nombre for par in PARES for nombre in (par.es, par.en)]
    if len({nombre.casefold() for nombre in nombres}) != len(nombres):
        raise ValueError("Dos páginas comparten la misma ruta")
    if any(archivo(ruta(n)) != n for n in nombres):
        raise ValueError("El registro contiene rutas no canónicas")
    esperadas = {p.en for p in PARES} | {"desarrolladores.html"}
    presentes = {p.relative_to(web).as_posix() for p in web.rglob("*")
                 if p.is_file() and p.suffix.lower() == ".html"
                 and (p.relative_to(web).parts[0].lower() in ("en", "en.html", "desarrolladores.html"))}
    # Las plantillas mínimas sin piloto se montan también por separado.
    # El sitio completo exige siempre la pareja, incluso si desaparecen las cuatro fuentes.
    if not presentes and not (web / "revision-es.json").is_file() and (
            'id="selector-informe"' not in (web / "index.html").read_text("utf8")):
        return set()
    if presentes != esperadas:
        raise ValueError("Recorrido incompleto o desconocido: " + ", ".join(sorted(esperadas ^ presentes)))
    if not REVISIONES:
        raise ValueError("Faltan las revisiones del recorrido en inglés")
    return esperadas


def _huella(*datos) -> str:
    texto = json.dumps(datos, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(unicodedata.normalize("NFC", texto).encode()).hexdigest()


def unidades(web: Path, sitio: Path) -> dict[str, tuple[tuple, str]]:
    """Huellas actuales para cotejar con la revisión independiente de cada unidad."""
    resultado = {}
    # Contrato y textos de las variantes del ejemplo. Los importes de prueba
    # son públicos. Cambiar una ayuda también invalida sus páginas dependientes.
    for p in (idiomas.SumaLineas(Decimal("90"), Decimal("100"), 1, "100.00", "EUR"),
              idiomas.BaseGeneral(Decimal("90"), Decimal("100"), Decimal("21"),
                                  (("BT-126", "1"),), "100.00", "EUR"),
              idiomas.FirmaExterna()):
        contrato = tuple((f.name, str(f.type)) for f in fields(p))
        ayuda = idiomas._AYUDA.get(p.clave.partition(".")[0])
        if not ayuda or len(ayuda) != 2 or not all(ayuda):
            raise ValueError(f"Traducción incompleta de {p.clave}")
        casos = [p]
        if isinstance(p, idiomas.SumaLineas):
            casos.append(replace(p, cantidad=2))
        elif isinstance(p, idiomas.BaseGeneral):
            casos.append(replace(p, conceptos=(("BG-20", "1"), ("BG-21", "2"))))
        textos = []
        for caso in casos:
            ingles = idiomas._ingles(caso)
            if not ingles or ingles.idioma != "en" or not all(asdict(ingles).values()):
                raise ValueError(f"Traducción incompleta de {p.clave}")
            textos.append((asdict(idiomas._castellano(caso)), asdict(ingles)))
        if p.clave in resultado:
            raise ValueError(f"Clave duplicada: {p.clave}")
        resultado[p.clave] = contrato, _huella(p.clave, p.campo, contrato, textos, ayuda)
    for par in PARES:
        if par.clave in resultado or not set(par.dependencias) <= resultado.keys():
            raise ValueError(f"Clave repetida o dependencia ausente en {par.clave}")
        fuente = (web if par.clave != "BR-CO-10" else sitio) / par.es
        if not fuente.is_file():
            raise ValueError(f"Falta la referencia española {par.es}")
        original = fuente.read_text("utf8")
        if par.clave == "BR-CO-10":
            # Excluir el SHA y las líneas de implementación de la ficha generada.
            original = re.sub(r"<details><summary>Detalles técnicos</summary>.*?</details>", "", original, flags=re.S)
            original = re.sub(r"\?v=[0-9a-f]{8}\b", "", original)
        traduccion = (web / par.en).read_text("utf8")
        if not re.search(r'<html\b[^>]*\blang="en"', traduccion) or not re.search(
                r'<html\b[^>]*\blang="es"', original):
            raise ValueError(f"Idioma incorrecto en {par.clave}")
        controlador = ""
        if par.clave == "portada" and (web / "glosa.js").is_file():
            controlador = (web / "glosa.js").read_text("utf8").partition("const vistasLocales =")[2]
        resultado[par.clave] = (), _huella(asdict(par), original, traduccion, controlador,
                                          [resultado[k][1] for k in par.dependencias])
    return resultado


def pendientes(actuales: dict, revisiones: tuple[Revision, ...]) -> list[str]:
    por_clave = {}
    for r in revisiones:
        if r.clave in por_clave or r.idioma != "en" or r.clave not in actuales:
            raise ValueError(f"Revisión duplicada o desconocida: {r.clave}")
        por_clave[r.clave] = r
    return [k for k, datos in actuales.items() if k not in por_clave
            or por_clave[k].estado != "revisada"
            or (por_clave[k].parametros, por_clave[k].huella) != datos]
