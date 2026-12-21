"""Evidencia mínima del recorrido de un archivo, previa a la presentación."""

from validador import normas, revocacion
from validador.formato import EDIFACT, FACTURAE, FIRMA_SIN_COMPROBAR, RESPUESTAS
from validador.incidencias import AVISO, ERROR, Comprobacion


def registrar(incidencias, version=None, *, limite=""):
    gravedades = {i.gravedad for i in incidencias}
    resultado = ("con errores" if ERROR in gravedades else
                 "con avisos" if AVISO in gravedades else "sin errores")
    return Comprobacion("parcial" if limite else "ejecutada", limite, version,
                        resultado, tuple(dict.fromkeys(i.codigo for i in incidencias)))


def esquema(deteccion, aplicados, incidencias, lectura):
    if deteccion.familia == EDIFACT:
        return Comprobacion("no aplica", "EDIFACT sin XSD")
    if any(i.codigo == "XSD-ESQUEMA-ROTO" for i in incidencias):
        return Comprobacion("fallo técnico", "XSD-ESQUEMA-ROTO")
    if any(i.codigo == "XML-ENTIDADES" for i in lectura):
        return Comprobacion("omitida", "XML-ENTIDADES")
    if not aplicados:
        return Comprobacion("omitida", "XSD-SIN-ESQUEMA")
    return registrar(incidencias, aplicados[0][0])


def contenido(deteccion, incidencias, hay_facturas):
    if deteccion.familia in RESPUESTAS:
        if not any(i.codigo in ("SPFE-MENSAJE-ALCANCE", "SPFE-PETICION-ALCANCE",
                                "SPFE-ACUSE-ALCANCE") for i in incidencias):
            return Comprobacion("omitida", "Respuesta sin reglas de contenido aplicables")
        return registrar(incidencias, "HAC/1028/2026", limite="Controles de respuesta implementados")
    if not hay_facturas:
        return registrar(incidencias, limite="Solo lote Facturae, sin facturas para comprobar")
    version = None if deteccion.familia == FACTURAE else normas.VERSION_DE_LA_EN16931
    return registrar(incidencias, version)


def perfil(deteccion, seleccion, comunes, propias):
    notas = [i for i in comunes if i.codigo.startswith("PERFIL-")]
    if seleccion.anexo:
        return registrar(propias, seleccion.anexo.version, limite=seleccion.anexo.cobertura)
    if seleccion.comun:
        return Comprobacion("no aplica", "Solo reglas comunes", seleccion.comun.version)
    if deteccion.familia in RESPUESTAS or deteccion.familia == FACTURAE:
        return Comprobacion("no aplica", "Sin perfil de factura europea")
    if not (deteccion.perfil or seleccion.limite or notas or propias):
        return Comprobacion("no aplica", "Sin perfil declarado")
    return Comprobacion("omitida", seleccion.limite or "Perfil sin reglas específicas aplicadas",
                        codigos=tuple(i.codigo for i in notas + propias))


def sustituciones(seleccion, comunes, propias):
    if not seleccion.anexo:
        return ()
    origenes = {i.codigo for i in comunes}
    return tuple((regla, cambio.medida, i.gravedad)
                 for cambio in seleccion.anexo.sustituciones
                 for regla in cambio.reglas if regla in origenes
                 for i in propias if i.codigo == cambio.medida)


def nacionales(ambito, incidencias):
    if not ambito.familia:
        return Comprobacion("no aplica", "Sin factura")
    if not ambito.espana:
        return Comprobacion("omitida", ambito.limite() or "Controles españoles no seleccionados")
    version = "RD 238/2026" if ambito.codigo_unico else None
    return registrar(incidencias, version, limite=ambito.limite())


def confianza(estado, verificadas, total, firmas, cadenas, estados):
    """Solo la cadena del firmante. La de un sello nunca acredita al firmante."""
    if not total:
        ausente = Comprobacion("no aplica", "Sin firma incorporada")
        return ausente, ausente, ausente
    incompleta = estado == FIRMA_SIN_COMPROBAR or any(
        i.codigo == "FIRMA-SIN-COMPROBAR" for i in firmas)
    limite = "Firma sin comprobar" if incompleta else ""
    firma = registrar(firmas, limite=limite)
    if not verificadas:
        sin = Comprobacion("omitida", "Ninguna firma verificada")
        return firma, sin, sin
    rev, resto = [], []
    for i in cadenas:
        if i.codigo.startswith("REVOC") or i.codigo == "CONFIANZA-REVOCACION":
            rev.append(i)
        else:
            resto.append(i)
    llegan = sum(i.codigo == "CONFIANZA-ANCLA" for i in resto)
    if any(i.codigo == "CADENA-SIN-ANCLAS" for i in resto):
        sin = Comprobacion("omitida", "CADENA-SIN-ANCLAS")
        return firma, sin, sin
    parcial = "Hay firmas sin verificar" if verificadas < total else ""
    cadena = registrar(resto, limite=parcial)
    if not estados:
        if llegan == total:
            return firma, cadena, Comprobacion("no aplica", "El firmante es el ancla")
        return firma, cadena, Comprobacion("omitida", "Sin cadena comprobable hasta un ancla")
    limite = "Hay firmas sin cadena hasta un ancla" if llegan < total else ""
    if (any(e not in ("vigente", "anulado") for e in estados)
            or any(i.codigo in revocacion.SIN_CONTESTAR for i in rev)):
        limite = "Falta prueba vigente de revocación para algún certificado"
    return firma, cadena, registrar(rev, limite=limite)
