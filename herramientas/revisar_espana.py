"""Contrasta el texto de los apartados oficiales antes de aprobar otra revisión.

Desde la raíz, python -m herramientas.revisar_espana carpeta
La carpeta local contiene un .txt UTF-8 por clave de web/revision-es.json.
Copiar el texto visible de cada apartado indicado, en orden, sin menús,
superíndices de enlace ni cabeceras añadidas por el lector. La comparación
normaliza solo el espacio en blanco. Nunca envía datos ni modifica el registro.
"""
import argparse
import json
from pathlib import Path

from validador import estado_es


def contrastar(registro, carpeta):
    cambios = []
    for clave, fuente in registro["fuentes"].items():
        try:
            nueva = estado_es.huella((carpeta / (clave + ".txt")).read_text("utf-8-sig"))
        except (ValueError, OSError):
            nueva = "lectura ausente o inválida"
        if nueva != fuente["sha256"]:
            cambios.append(f"{clave} · {fuente['url']} · {nueva}")
    return cambios


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("carpeta", type=Path)
    args = parser.parse_args()
    ruta = Path(__file__).resolve().parents[1] / "web" / estado_es.FICHERO
    registro = json.loads(ruta.read_text("utf-8"))
    cambios = contrastar(registro, args.carpeta)
    if cambios:
        raise SystemExit("No publicar. Revisar las siguientes fuentes.\n" + "\n".join(cambios))
    print("Los apartados coinciden. Comprueba también las nuevas disposiciones y versiones.")
    print("Huella del registro revisado", estado_es.sello(registro))


if __name__ == "__main__":
    main()
