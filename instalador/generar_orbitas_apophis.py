"""Genera el recurso orbital local usando vectores heliocentricos de JPL Horizons.

Este script solo se usa durante el desarrollo. La aplicacion consume el archivo
comprimido resultante y no necesita acceso a Internet.
"""

from __future__ import annotations

import array
import csv
from datetime import date
import gzip
from pathlib import Path
import struct
import sys
import urllib.parse
import urllib.request


INICIO = date(2004, 6, 19)
FIN = date(2029, 4, 13)
DESTINO = Path(__file__).resolve().parents[1] / "logica" / "recursos" / "apophis_orbitas.bin.gz"
API = "https://ssd.jpl.nasa.gov/api/horizons.api"

# Centros planetarios (no baricentros) y el asteroide numerado.
CUERPOS = (
    ("mercurio", "199"),
    ("venus", "299"),
    ("tierra", "399"),
    ("marte", "499"),
    ("jupiter", "599"),
    ("saturno", "699"),
    ("urano", "799"),
    ("neptuno", "899"),
    ("pluton", "999"),
    ("apophis", "99942;"),
)


def descargar_vector(codigo: str) -> list[tuple[float, float, float]]:
    parametros = {
        "format": "text",
        "COMMAND": f"'{codigo}'",
        "OBJ_DATA": "'NO'",
        "MAKE_EPHEM": "'YES'",
        "EPHEM_TYPE": "'VECTORS'",
        "CENTER": "'500@10'",
        "REF_PLANE": "'ECLIPTIC'",
        "REF_SYSTEM": "'ICRF'",
        "START_TIME": f"'{INICIO.isoformat()}'",
        "STOP_TIME": f"'{FIN.isoformat()}'",
        "STEP_SIZE": "'1d'",
        "OUT_UNITS": "'AU-D'",
        "VEC_TABLE": "'1'",
        "CSV_FORMAT": "'YES'",
        "CAL_TYPE": "'GREGORIAN'",
    }
    url = f"{API}?{urllib.parse.urlencode(parametros)}"
    with urllib.request.urlopen(url, timeout=180) as respuesta:
        texto = respuesta.read().decode("utf-8")
    if "$$SOE" not in texto or "$$EOE" not in texto:
        raise RuntimeError(f"Horizons no devolvio efemerides para {codigo}")
    bloque = texto.split("$$SOE", 1)[1].split("$$EOE", 1)[0]
    posiciones: list[tuple[float, float, float]] = []
    for fila in csv.reader(linea for linea in bloque.splitlines() if linea.strip()):
        posiciones.append((float(fila[2]), float(fila[3]), float(fila[4])))
    return posiciones


def generar() -> None:
    esperado = (FIN - INICIO).days + 1
    vectores: list[list[tuple[float, float, float]]] = []
    for nombre, codigo in CUERPOS:
        print(f"Descargando {nombre}...", flush=True)
        posiciones = descargar_vector(codigo)
        if len(posiciones) != esperado:
            raise RuntimeError(f"{nombre}: {len(posiciones)} dias; se esperaban {esperado}")
        vectores.append(posiciones)

    datos = array.array("f")
    for dia in range(esperado):
        for posiciones in vectores:
            datos.extend(posiciones[dia])
    if sys.byteorder != "little":
        datos.byteswap()

    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(filename=DESTINO, mode="wb", compresslevel=9, mtime=0) as salida:
        salida.write(struct.pack("<4sIHB", b"APO3", INICIO.toordinal(), esperado, len(CUERPOS)))
        salida.write(datos.tobytes())
    print(f"Creado: {DESTINO} ({DESTINO.stat().st_size:,} bytes)")


if __name__ == "__main__":
    generar()
