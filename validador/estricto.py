"""Contrato optativo de consola. Solo consulta evidencia previa a los filtros."""
from collections import Counter
from dataclasses import dataclass

from validador import normas
from validador.formato import CII, EDIFACT, UBL
from validador.incidencias import Informe

CAPAS = ("contenido", "perfil", "esquema", "nacionales", "firma", "cadena", "revocacion")
# Solo se ha contrastado el conjunto común con esta edición. Compartir los
# artefactos entre dos marcadores no acredita la edición posterior.
_BASE = "urn:cen.eu:en16931:2017"
_FALLO = "VALIDADOR-SE-ATRAGANTA"


@dataclass(frozen=True, slots=True)
class Requisitos:
    perfil: str | None = None
    version: str | None = None
    capas: tuple[str, ...] = ()

    def __post_init__(self):
        if any(c not in CAPAS for c in self.capas):
            raise ValueError("Capa desconocida.")
        if any(v is not None and not v.strip() for v in (self.perfil, self.version)):
            raise ValueError("El perfil y la versión deben tener un valor.")

    def pendientes(self, informe: Informe) -> tuple[str, ...]:
        c = informe.cobertura
        if any(i.codigo == _FALLO for i in informe.incidencias):
            return ("fallo técnico del validador",)
        if c is None or not informe.validado:
            return ("archivo sin comprobar",)
        faltas = []
        for nombre in CAPAS:
            capa = getattr(c, nombre)
            if capa.estado == "fallo técnico":
                faltas.append(f"fallo técnico en {nombre}")
            elif nombre == "perfil":
                # La base común se ejecuta en contenido. No es una capa
                # específica y por eso su perfil figura como «no aplica».
                if (informe.deteccion.familia in (UBL, CII, EDIFACT)
                        or self.perfil is not None or nombre in self.capas):
                    if (c.perfil_comun != _BASE or c.perfil.estado != "no aplica"
                            or c.contenido.version != normas.VERSION_DE_LA_EN16931
                            or (self.perfil is not None and self.perfil != c.perfil_comun)):
                        faltas.append("perfil sin cobertura suficiente o distinto del exigido")
            elif nombre == "contenido" or nombre in self.capas:
                if capa.estado != "ejecutada":
                    faltas.append(f"cobertura insuficiente de {nombre}")
                elif nombre == "cadena" and c.firmas_con_ancla < informe.firmas_verificadas:
                    faltas.append("cadena sin ancla de confianza")
        if self.version is not None and self.version != c.contenido.version:
            faltas.append("versión de reglas distinta de la exigida o sin acreditar")
        return tuple(faltas)


@dataclass(frozen=True, slots=True)
class Resultado:
    codigo: int
    pendientes: tuple[tuple[str, ...], ...]
    fallo_lote: bool

    def texto(self, recuento: bool) -> str:
        # No interpolar identificadores, versiones pedidas ni valores del documento.
        estado = ("sin errores en las comprobaciones exigidas",
                  "errores con cobertura exigida completa",
                  "cobertura insuficiente o fallo técnico")[self.codigo]
        lineas = [f"Modo estricto · salida {self.codigo} · {estado}."]
        if self.fallo_lote:
            lineas.append("No se completaron las comprobaciones del lote.")
        if recuento:
            cantidades = Counter(m for motivos in self.pendientes for m in motivos)
            for motivo, n in sorted(cantidades.items()):
                lineas.append(f"  {motivo} · {n} archivo" + ("s" if n != 1 else ""))
        else:
            for numero, motivos in enumerate(self.pendientes, 1):
                if motivos:
                    lineas.append(f"  Archivo {numero} · " + " · ".join(motivos))
        return "\n".join(lineas)


def evaluar(lote, requisitos: Requisitos) -> Resultado:
    pendientes = tuple(requisitos.pendientes(i) for _, i in lote.informes)
    fallo = not pendientes or any(i.codigo == _FALLO for i in lote.cruzadas)
    codigo = 2 if fallo or any(pendientes) else int(bool(lote.errores))
    return Resultado(codigo, pendientes, fallo)
