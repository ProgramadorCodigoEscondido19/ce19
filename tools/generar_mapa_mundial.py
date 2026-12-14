"""Genera el mapa local de disponibilidad a partir de world.geojson."""

import json
from pathlib import Path

from PIL import Image, ImageDraw


RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO_ENTRADA = RAIZ / "assets" / "world.geojson"
ARCHIVO_SALIDA = RAIZ / "assets" / "mapa_mundo_hispano.png"
ARCHIVO_SALIDA_SVG = RAIZ / "assets" / "mapa_mundo_hispano.svg"

# None significa que el mapa global pinta toda la tierra en violeta. Las vistas
# regionales conservan sus conjuntos particulares.
PAISES_DESTACADOS = None

COLOR_FONDO = "#FAF7FF"
COLOR_CUADRICULA = "#E8E0EC"
COLOR_PAIS = "#E3DCE7"
COLOR_BORDE = "#B7A9BE"
COLOR_DESTACADO = "#7E22CE"
COLOR_BORDE_DESTACADO = "#5B1695"

ANCHO, ALTO = 1600, 800
LON_MIN, LON_MAX = -180, 180
LAT_MIN, LAT_MAX = -60, 85

VISTAS_CONTINENTE = {
    "america": {
        "salida": RAIZ / "assets" / "mapa_america.png",
        # Incluye Alaska, Canada y toda Sudamerica, sin mostrar otros continentes.
        "limites": (-170, -25, -60, 75),
        "tamano": (1200, 1000),
        "destacados": {
            "Argentina", "Bolivia", "Chile", "Colombia", "Costa Rica", "Cuba",
            "Dominican Republic", "Ecuador", "El Salvador", "Guatemala", "Honduras",
            "Mexico", "Nicaragua", "Panama", "Paraguay", "Peru", "Uruguay", "Venezuela",
        },
    },
    "europa": {
        "salida": RAIZ / "assets" / "mapa_europa.png",
        "limites": (-25, 45, 30, 75),
        "tamano": (1200, 780),
        "destacados": {"Spain"},
    },
    "africa": {
        "salida": RAIZ / "assets" / "mapa_africa.png",
        "limites": (-30, 65, -38, 38),
        "tamano": (1200, 960),
        "destacados": {"Equatorial Guinea"},
    },
}


def proyectar(lon, lat, limites, ancho, alto):
    lon_min, lon_max, lat_min, lat_max = limites
    x = (lon - lon_min) / (lon_max - lon_min) * ancho
    y = (lat_max - lat) / (lat_max - lat_min) * alto
    return round(x), round(y)


def anillos(geometria):
    if geometria["type"] == "Polygon":
        return geometria["coordinates"]
    if geometria["type"] == "MultiPolygon":
        return [anillo for poligono in geometria["coordinates"] for anillo in poligono]
    return []


def generar_mapa(datos, salida, limites, destacados, tamano=(ANCHO, ALTO)):
    ancho, alto = tamano
    imagen = Image.new("RGB", (ancho, alto), COLOR_FONDO)
    dibujo = ImageDraw.Draw(imagen)

    for x in range(0, ancho, max(1, ancho // 10)):
        dibujo.line((x, 0, x, alto), fill=COLOR_CUADRICULA, width=1)
    for y in range(0, alto, max(1, alto // 8)):
        dibujo.line((0, y, ancho, y), fill=COLOR_CUADRICULA, width=1)

    for caracteristica in datos["features"]:
        nombre = caracteristica["properties"]["name"]
        for anillo in anillos(caracteristica["geometry"]):
            if not any(
                limites[0] <= lon <= limites[1] and limites[2] <= lat <= limites[3]
                for lon, lat in anillo
            ):
                continue
            destacado = destacados is None or nombre in destacados
            relleno = COLOR_DESTACADO if destacado else COLOR_PAIS
            borde = COLOR_BORDE_DESTACADO if destacado else COLOR_BORDE
            puntos = [proyectar(lon, lat, limites, ancho, alto) for lon, lat in anillo]
            if len(puntos) > 2:
                dibujo.polygon(puntos, fill=relleno)
                dibujo.line(puntos + [puntos[0]], fill=borde, width=2)

    salida.parent.mkdir(parents=True, exist_ok=True)
    imagen.save(salida, "PNG", optimize=True)


def generar_svg(datos, salida, limites, destacados, tamano=(1000, 500)):
    ancho, alto = tamano
    elementos = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}">',
        f'<rect width="{ancho}" height="{alto}" fill="{COLOR_FONDO}"/>',
    ]
    for x in range(0, ancho, max(1, ancho // 10)):
        elementos.append(
            f'<line x1="{x}" y1="0" x2="{x}" y2="{alto}" stroke="{COLOR_CUADRICULA}" stroke-width="1"/>'
        )
    for y in range(0, alto, max(1, alto // 8)):
        elementos.append(
            f'<line x1="0" y1="{y}" x2="{ancho}" y2="{y}" stroke="{COLOR_CUADRICULA}" stroke-width="1"/>'
        )

    for caracteristica in datos["features"]:
        nombre = caracteristica["properties"]["name"]
        destacado = destacados is None or nombre in destacados
        relleno = COLOR_DESTACADO if destacado else COLOR_PAIS
        borde = COLOR_BORDE_DESTACADO if destacado else COLOR_BORDE
        for anillo in anillos(caracteristica["geometry"]):
            if not any(
                limites[0] <= lon <= limites[1] and limites[2] <= lat <= limites[3]
                for lon, lat in anillo
            ):
                continue
            puntos = [proyectar(lon, lat, limites, ancho, alto) for lon, lat in anillo]
            if len(puntos) <= 2:
                continue
            trazado = " ".join(
                ("M" if indice == 0 else "L") + f" {x} {y}"
                for indice, (x, y) in enumerate(puntos)
            )
            elementos.append(
                f'<path d="{trazado} Z" fill="{relleno}" stroke="{borde}" stroke-width="0.8"/>'
            )
    elementos.append("</svg>")
    salida.write_text("\n".join(elementos), encoding="utf-8")


def main():
    datos = json.loads(ARCHIVO_ENTRADA.read_text(encoding="utf-8"))
    limites = (LON_MIN, LON_MAX, LAT_MIN, LAT_MAX)
    generar_mapa(datos, ARCHIVO_SALIDA, limites, PAISES_DESTACADOS)
    generar_svg(datos, ARCHIVO_SALIDA_SVG, limites, PAISES_DESTACADOS)


if __name__ == "__main__":
    main()
