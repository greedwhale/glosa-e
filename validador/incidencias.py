"""Tipos comunes para contar lo que está mal en una factura.

Estaban dentro de `en16931`, pero las reglas españolas del RD 238/2026 —el
código único, por ejemplo— también necesitan devolver incidencias, y no tiene
sentido que un módulo de reglas nacionales dependa del de la norma europea.
Viven aquí para que ambos puedan usarlos sin importarse el uno al otro.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from validador.formato import Deteccion

if TYPE_CHECKING:
    from validador.idiomas import Parametros
    from validador.acuses import ResumenDelAcuse

ERROR = "error"
AVISO = "aviso"

# Ni un fallo ni un riesgo: **algo que se ha dado por bueno, y con qué**.
#
# Hacía falta un tercer nivel porque hasta ahora este informe solo sabía
# hablar de lo que está mal, y el silencio hacía de «correcto». Con las anclas
# de confianza eso deja de valer: que una firma llegue a una autoridad no es la
# ausencia de un problema, es **una decisión que hemos tomado por quien lee**
# —creerle a esa autoridad— y una decisión tomada por otro solo es aceptable si
# se declara. Lo mismo con la lista de revocación que se haya consultado.
#
# Sirve además para lo que pide una inspección: una validación solo es
# reproducible si consta en qué se confió al hacerla.
NOTA = "nota"


def familia_de(codigo: str) -> str:
    """El prefijo que agrupa: BR, CU, XSD, FIRMA…

    Los que no llevan guion son su propia familia: `REVOCADO` no es de
    `REVOCACION-` aunque lo parezca, y meterlo ahí sería decir que es un
    problema de la lista cuando es el resultado de haberla leído.

    Vive aquí y no en `codigos.py` porque ahora la usan dos: la página de
    códigos, que ordena por familia, y el informe, que cuenta por familia
    cuánto ha salido de la forma, del contenido y de la firma.
    """
    return codigo.split("-")[0] if "-" in codigo else codigo


def entre_comillas(valor: str | None, si_falta: str) -> str:
    """Lo que trae el fichero, entre comillas; si no trae nada, el respaldo a secas.

    Las comillas dicen que eso se ha leído del fichero, tal cual. Alrededor de
    un respaldo, como el emisor cuando el certificado no lleva nombre, decían
    que había un certificado que se llamaba así.
    """
    return f"\"{valor}\"" if valor else si_falta


@dataclass(frozen=True)
class Incidencia:
    """Un incumplimiento concreto, explicado para quien tiene que arreglarlo."""

    codigo: str
    gravedad: str
    mensaje: str
    campo: str | None = None
    esperado: str | None = None
    encontrado: str | None = None
    # Qué ficheros hacen falta para que esta queja exista. Vacío en casi todas,
    # porque casi todas salen de mirar un documento solo. Las de conjunto —dos
    # ficheros con la misma factura— no son de ninguno de los dos por separado,
    # y sin esta lista el resumen los contaba a los dos entre los correctos:
    # cada uno se imprimía «sin errores» y el error aparecía al final, huérfano.
    ficheros: tuple[str, ...] = ()
    # Metadatos del piloto. Los argumentos posicionales y la igualdad no cambian.
    parametros: Parametros | None = field(default=None, kw_only=True, compare=False, repr=False)

    def texto(self, norma: str | None = None) -> str:
        """La queja escrita, con la norma de la que sale si se sabe.

        Saber si una queja la firma EN 16931 o la firmamos nosotros cambia lo
        que hay que hacer con ella: la primera te la rechaza el receptor, la
        segunda es una opinión. Quién lo decide no es asunto de este módulo
        —aquí no se sabe qué reglamentos existen—, así que la etiqueta llega
        de fuera ya resuelta.
        """
        etiqueta = self.codigo if not norma else f"{self.codigo} · {norma}"
        partes = [f"[{etiqueta}] {self.mensaje}"]
        if self.campo:
            partes.append(f"  Campo: {self.campo}")
        if self.esperado is not None:
            partes.append(f"  Debería ser: {self.esperado}")
        if self.encontrado is not None:
            partes.append(f"  Tiene: {self.encontrado}")
        return "\n".join(partes)

    def __str__(self) -> str:
        return self.texto()


@dataclass(frozen=True, slots=True)
class Comprobacion:
    """Resultado de una capa. El estado y la gravedad son independientes."""

    estado: str  # ejecutada, parcial, omitida, no aplica o fallo técnico
    motivo: str = ""
    version: str | None = None
    resultado: str | None = None
    codigos: tuple[str, ...] = ()

    @property
    def ejecutada(self) -> bool:
        return self.estado in ("ejecutada", "parcial")


@dataclass(frozen=True, slots=True)
class Cobertura:
    """Solo datos de ejecución. Sin árboles, certificados, rutas ni valores de campos."""

    esquema: Comprobacion
    contenido: Comprobacion
    perfil: Comprobacion
    nacionales: Comprobacion
    firma: Comprobacion
    cadena: Comprobacion
    revocacion: Comprobacion
    # Regla retirada, regla que la sustituye y gravedad de su resultado.
    sustituciones: tuple[tuple[str, str, str], ...] = ()
    # Nombre del XSD y resultado. Primero el principal, luego los de diagnóstico.
    esquemas_aplicados: tuple[tuple[str, bool], ...] = ()
    firmas_con_ancla: int = 0
    # Solo el identificador registrado y seleccionado, nunca el valor XML libre.
    perfil_comun: str | None = None

    def capas(self):
        return (("Esquema", self.esquema), ("Contenido", self.contenido),
                ("Perfil", self.perfil), ("Controles nacionales", self.nacionales),
                ("Firma integrada", self.firma), ("Cadena", self.cadena),
                ("Revocación", self.revocacion))

    def detalle(self) -> list[str]:
        """Texto local de consola y navegador. Nunca se copia al recuento."""
        filas = []
        for nombre, capa in self.capas():
            # Sin catálogo, el recordatorio va una sola vez por lote. Si
            # falta un XSD concreto lo explica la incidencia de ese archivo.
            motivo = "" if capa.motivo == "XSD-SIN-ESQUEMA" else capa.motivo
            datos = (capa.estado, capa.version, capa.resultado, motivo)
            filas.append(nombre + " · " + " · ".join(d for d in datos if d))
        for origen, destino, gravedad in self.sustituciones:
            filas.append(f"{origen} sustituida por {destino} ({gravedad})")
        return filas

    @property
    def limite_perfil(self) -> str:
        """Solo rótulos fijos. El identificador declarado puede contener datos privados."""
        if self.perfil.estado == "parcial":
            return "Comprobación parcial del anexo I (SPFE-ALCANCE)"
        if self.perfil.estado != "omitida" or not self.contenido.ejecutada:
            return ""
        texto = "Reglas del perfil sin comprobar"
        if "PERFIL-NO-MEDIDO" in self.perfil.codigos:
            texto += " (PERFIL-NO-MEDIDO)"
        return texto

    @classmethod
    def sin_documento(cls, motivo: str, *, fallo=False) -> Cobertura:
        capa = Comprobacion("fallo técnico" if fallo else "omitida", motivo)
        return cls(capa, capa, capa, capa, capa, capa, capa)


@dataclass
class Informe:
    """Resultado de validar un documento."""

    deteccion: Deteccion | None = None
    incidencias: list[Incidencia] = field(default_factory=list)
    # En qué quedó la firma al comprobarla: `FIRMA_EN_PIE`, `FIRMA_ROTA`,
    # `FIRMA_SIN_COMPROBAR`, o `None` si no trae firma o nadie la ha mirado.
    # Va en el informe y no en la detección a propósito: la detección es lo que
    # se ve sin validar, y esto es el resultado de validar.
    firma: str | None = None
    # Cuántas firmas del documento se sostienen. Son las únicas cuya cadena se
    # mira, así que la frase del final necesita el número para saber si todas
    # las que se miraron llegaron a un ancla.
    firmas_verificadas: int = 0
    # Si se le ha podido pasar su comprobación principal. Casi siempre sí; no,
    # en un documento cuya comprobación principal es la forma —una respuesta— y
    # no había un esquema que se pudiera usar. La firma y las entidades sí se le
    # miran, así que no es «no se ha mirado nada». Ver `validado`.
    mirado: bool = True
    # Si a una respuesta se le ha medido el contenido de todo lo que trae: que
    # todos sus `cac:DocumentResponse` sean mensajes de la orden. Lo necesita la
    # frase del lote para no dar por mirado lo que no se miró. En una factura
    # no se usa. Ver `mensajes.medido_entero`.
    contenido_medido: bool = False
    # Una factura identificada puede quedarse sin árbol. El alcance por
    # fichero necesita saber si llegó a ejecutar las reglas de contenido.
    contenido_factura_medido: bool = False
    acuse: ResumenDelAcuse | None = None
    # También se registra cuando la comprobación no produce incidencias.
    codigo_unico_comprobado: bool = False
    limite_territorial: str = ""
    controles_solicitados: bool = False
    # Las entradas de factura rellenan el registro. Una regla aislada no
    # puede hablar en nombre de las otras capas.
    cobertura: Cobertura | None = None

    @property
    def errores(self) -> list[Incidencia]:
        return [i for i in self.incidencias if i.gravedad == ERROR]

    @property
    def avisos(self) -> list[Incidencia]:
        return [i for i in self.incidencias if i.gravedad == AVISO]

    @property
    def notas(self) -> list[Incidencia]:
        """Lo que se ha dado por bueno y con qué. Ver `NOTA`."""
        return [i for i in self.incidencias if i.gravedad == NOTA]

    @property
    def conforme(self) -> bool:
        return not self.errores

    @property
    def validado(self) -> bool:
        """Se ha podido identificar el documento y aplicarle reglas.

        Falso cuando el fichero no existe, no se puede leer, o no se reconoce
        su formato. Un documento así **no es correcto ni incorrecto: es que no
        se ha mirado**, y hay que contarlo aparte.

        Sin esta distinción, `conforme` decía que sí —no hay errores porque no
        hay nada— y un fichero inexistente aparecía en el resumen entre los
        buenos. Dar por bueno lo que no se ha visto es lo peor que puede hacer
        un validador: quien se equivoca al escribir una ruta se queda tan
        tranquilo creyendo que ha revisado un lote que nadie ha abierto.

        Lo mismo con un documento que se ha reconocido pero al que no se le ha
        podido pasar su comprobación principal (`mirado`): una respuesta a la
        que le falta su esquema. Reconocerla no es comprobarla.

        **Salvo que se le haya encontrado un error por otro lado**, como la
        firma tocada después de firmar: entonces sí hay veredicto, y es que
        está mal. Sin esa salvedad, medido con una respuesta 2.0 firmada y
        tocada, el lote decía «0 con errores · 1 SIN COMPROBAR» encima del
        propio `FIRMA-ALTERADA`, y la página ponía de titular «no se han podido
        mirar» en vez del error. Un error no puede hacer correcto a nadie, así
        que por aquí no se absuelve nada.
        """
        if self.deteccion is None or not self.deteccion:
            return False
        return self.mirado or bool(self.errores)

    def __bool__(self) -> bool:
        return self.conforme

    def resumen(self) -> str:
        # Ojo: `Deteccion` define __bool__, así que hay que preguntar por None
        # explícitamente. Escrito como `self.deteccion and not self.deteccion`
        # la condición es siempre falsa y el mensaje no salía nunca.
        if self.deteccion is not None and not self.deteccion:
            return f"No se ha podido validar. {self.deteccion.motivo}"
        cabecera = (
            self.deteccion.resumen(self.firma) if self.deteccion else "Documento"
        )
        # «Un esquema que se pueda usar» y no «no hay esquema»: también se llega
        # aquí con el esquema instalado y roto, y la línea de estado no puede
        # decir que no está justo encima del `XSD-ESQUEMA-ROTO` que dice que sí.
        sin_forma = "no hay un esquema que se pueda usar para mirar su forma"
        errores = "1 error" if len(self.errores) == 1 else f"{len(self.errores)} errores"
        avisos = "1 aviso" if len(self.avisos) == 1 else f"{len(self.avisos)} avisos"
        if not self.mirado and not self.errores:
            return f"{cabecera}: no se ha podido comprobar, porque {sin_forma}."
        if not self.mirado:
            return (
                f"{cabecera}: {errores}"
                f"{f', {avisos}' if self.avisos else ''}; "
                f"la forma no se ha podido comprobar, porque {sin_forma}."
            )
        if self.conforme:
            cola = "sin errores"
            if self.avisos:
                cola += f", {avisos}"
            return f"{cabecera}: {cola}."
        return (
            f"{cabecera}: {errores}"
            f"{f', {avisos}' if self.avisos else ''}."
        )

    @property
    def limite_perfil(self) -> str:
        return self.cobertura.limite_perfil if self.cobertura else ""

    def lineas_de_alcance(self) -> list[str]:
        lineas = []
        if not self.validado:
            lineas.append("Archivo sin comprobar.")
        if self.limite_perfil:
            lineas.append(self.limite_perfil + ".")
        if self.controles_solicitados:
            lineas.append("Controles españoles por petición expresa.")
        if self.limite_territorial:
            lineas.append(f"Sin comprobar: {self.limite_territorial}.")
        if self.cobertura and self.deteccion:
            lineas.extend(self.cobertura.detalle())
        return lineas

    def detalle(self, norma=None) -> str:
        """El informe entero. `norma` dice de qué reglamento sale cada queja.

        Es una función `Incidencia -> str`; quien orquesta pasa la suya
        (`factura.origen`). Sin ella el informe sale como siempre.
        """
        # Las notas van primero: dicen sobre qué base se ha juzgado, y eso se
        # lee antes que el juicio. Enterradas debajo de cuatro errores nadie
        # las vería, y son justo lo que hay que ver para saber si el resultado
        # significa algo.
        lineas = [self.resumen(), *self.lineas_de_alcance()]
        for incidencia in self.notas + self.errores + self.avisos:
            lineas.append("")
            lineas.append(incidencia.texto(norma(incidencia) if norma else None))
        return "\n".join(lineas)
