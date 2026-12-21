"""Perfiles ejecutables. Una pista de la detección nunca autoriza excepciones."""
from dataclasses import asdict, dataclass
import hashlib
import json

from validador import cius_es, identificacion, normas
from validador.formato import CII, EDIFACT, UBL, MARCADORES_EN16931


@dataclass(frozen=True, slots=True)
class Excepcion:
    reglas: tuple[str, ...]
    medida: str
    fuente: str
    motivo: str


@dataclass(frozen=True, slots=True)
class Perfil:
    identificador: str
    edicion: str
    version: str
    base: str
    fuente: str
    familias: tuple[str, ...]
    cobertura: str
    ampliaciones: tuple[Excepcion, ...] = ()
    sustituciones: tuple[Excepcion, ...] = ()
    exclusiones: tuple[Excepcion, ...] = ()


# Los dos marcadores no implican dos implementaciones del CEN. La copia
# contrastada y su procedencia se vigilan en test_norma_oficial.py.
_BASE = normas.VERSION_DE_LA_EN16931
_COMUNES = tuple(
    Perfil(m, m.rsplit(":", 1)[1], _BASE, _BASE, normas.COMMIT_DE_LA_EN16931,
           (UBL, CII, EDIFACT), "reglas comunes implementadas")
    for m in MARCADORES_EN16931
)
BORRADOR = "urn:cen.eu:en16931:2026#compliant#urn:aeat.es:CIUS-ES-SPFE:1.0.0"
_ANEXO = Perfil(
    cius_es.ESPECIFICACION, "2026", "1.0.0", _BASE,
    f"Orden HAC/1028/2026, anexo I, BOE {normas.ANEXO_I_DEL_BOE}, "
    f"portal {normas.ANEXO_I_DEL_PORTAL}", (UBL,), "anexo I parcial",
    ampliaciones=(
        Excepcion(("BR-CL-17", "BR-CL-18"), "L4", "Anexo I, lista L4",
                  "La lista española admite categorías ausentes de la vinculación de 2017."),
        Excepcion(("BR-AE-02",), "BT-47", "Anexo I, BT-47",
                  "Contar también el registro fiscal del comprador con LOC y FC."),
    ),
    sustituciones=(
        Excepcion(("BR-CO-16",), "SPFE-TOTAL-A-PAGAR", "Anexo I, BT-115, BT-179 y BT-ES-17",
                  "Las líneas de cobro cambian el importe. Solo se sustituye el cuadre "
                  "cuando el anexo emite su resultado o explica que no puede calcularlo."),
    ),
)
# El borrador solo permite contrastar con la orden y señalar SPFE-ESPECIFICACION.
# No existe un segundo juego de reglas vigentes para él.
REGISTRO = (*_COMUNES, _ANEXO)

# La huella independiente detecta también un cambio en la declaración
# original antes de iniciar el intérprete que monta el sitio.
HUELLA_PROBADA = "457f9f3457e0fef6d972a63b9dbdcc215bc72e79cdf28b595f0b8b950f8bf4dc"


class RegistroInvalido(ValueError):
    """El catálogo se aparta de las combinaciones verificadas por el motor."""


def comprobar():
    """Lista cerrada hasta que haya pruebas para otra combinación ejecutable."""
    vistos = set()
    for perfil in REGISTRO:
        clave = perfil.identificador.strip()
        if not clave or clave in vistos:
            raise RegistroInvalido("Identificador de perfil vacío o ambiguo.")
        vistos.add(clave)
        if not perfil.version.strip() or perfil.base != normas.VERSION_DE_LA_EN16931:
            raise RegistroInvalido(f"Versión ausente o incompatible en {clave}.")
        if not perfil.fuente.strip():
            raise RegistroInvalido(f"Perfil sin fuente en {clave}.")
        for cambio in perfil.ampliaciones + perfil.sustituciones + perfil.exclusiones:
            if not cambio.fuente.strip() or not cambio.motivo.strip():
                raise RegistroInvalido(f"{cambio.medida} sin fuente o justificación.")
        destinos = {}
        for cambio in perfil.sustituciones:
            for regla in cambio.reglas:
                if regla in destinos:
                    raise RegistroInvalido(f"Sustitución ambigua de {regla}.")
                destinos[regla] = cambio.medida
        for origen in destinos:
            recorrido = set()
            while origen in destinos:
                if origen in recorrido:
                    raise RegistroInvalido(f"Sustitución circular de {origen}.")
                recorrido.add(origen)
                origen = destinos[origen]
    contrato = ([asdict(p) for p in REGISTRO], BORRADOR, normas.VERSIONES_UBL_DEL_ANEXO)
    if hashlib.sha256(json.dumps(contrato, sort_keys=True).encode()).hexdigest() != HUELLA_PROBADA:
        raise RegistroInvalido("La combinación de perfiles, reglas y cobertura carece de pruebas.")


@dataclass(frozen=True, slots=True)
class Seleccion:
    comun: Perfil | None = None
    anexo: Perfil | None = None
    declaracion: str = ""
    limite: str = ""

    def amplia(self, medida):
        return self.anexo is not None and any(
            a.medida == medida for a in self.anexo.ampliaciones)

    def sustituidas(self, presentes):
        if self.anexo is None:
            return frozenset()
        return frozenset(regla for s in self.anexo.sustituciones
                         if s.medida in presentes for regla in s.reglas)


def es_anexo(valor):
    return valor in (cius_es.ESPECIFICACION, BORRADOR)


def seleccionar(raiz, deteccion, hechos=None):
    if raiz is None or not deteccion or deteccion.familia not in (UBL, CII, EDIFACT):
        return Seleccion()
    if hechos is None:
        if deteccion.familia == UBL:
            hechos = identificacion.ubl(raiz)
        elif deteccion.familia == CII:
            hechos = identificacion.cii(raiz)
        else:
            hechos = identificacion.edifact_xml(raiz)[0]
    datos = hechos.especificaciones or ()
    # Un FTX puede traer componentes separados. No recomponerlos ni
    # confundirlos con la declaración de otro mensaje.
    if len(datos) > 1 and deteccion.familia != EDIFACT:
        return Seleccion(limite="Hay varios identificadores de especificación")
    valor = (datos[0].normalizado or "") if len(datos) == 1 else ""
    comun = next((p for p in REGISTRO if p.identificador == valor
                  and p in _COMUNES and deteccion.familia in p.familias), None)
    if (deteccion.familia in (UBL, CII) and valor.startswith(MARCADORES_EN16931)
            and not deteccion.conforme_en16931):
        return Seleccion(declaracion=valor, limite="El identificador solo coincide en el prefijo")
    if not es_anexo(valor):
        return Seleccion(comun, declaracion=valor)
    if deteccion.familia != UBL or raiz.xpath("local-name()") != "Invoice":
        return Seleccion(declaracion=valor)
    if len(hechos.versiones) > 1 or deteccion.version not in normas.VERSIONES_UBL_DEL_ANEXO:
        return Seleccion(declaracion=valor, limite="Versión UBL ambigua o incompatible con el anexo I")
    anexo = next((p for p in REGISTRO if p.identificador == cius_es.ESPECIFICACION
                  and deteccion.familia in p.familias and p.base == _BASE), None)
    return Seleccion(anexo=anexo, declaracion=valor)
