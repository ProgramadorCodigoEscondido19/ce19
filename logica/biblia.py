import json
import gzip
import os

from core.rutas import ruta_datos, ruta_recurso

BIBLIA_ARCHIVO = ruta_recurso("datos/biblia_rvr1960.json.gz")
RESALTADOS_ARCHIVO = ruta_datos("resaltados_biblia.json")
COMENTARIOS_ARCHIVO = ruta_datos("comentarios_biblia.json")
TEMAS_NOTAS_ARCHIVO = ruta_datos("temas_notas_biblia.json")
def cargar_biblia(archivo=BIBLIA_ARCHIVO):
    if not os.path.exists(archivo):
        archivo_json = ruta_recurso("datos/biblia_rvr1960.json")
        if os.path.exists(archivo_json):
            archivo = archivo_json
        else:
            return []

    if str(archivo).lower().endswith(".gz"):
        with gzip.open(archivo, "rt", encoding="utf-8") as entrada:
            datos = json.load(entrada)
    else:
        with open(archivo, "r", encoding="utf-8") as entrada:
            datos = json.load(entrada)

    if isinstance(datos, dict):
        datos = datos.get("libros", [])

    libros = []

    for libro in datos:
        nombre = libro.get("nombre") or libro.get("book")
        capitulos_origen = libro.get("capitulos") or libro.get("chapters") or []
        # La RVR1960 importada ya esta normalizada. Reprocesar sus mas de
        # 31 mil versiculos en cada inicio retrasaba la apertura de Biblia.
        capitulos = capitulos_origen if isinstance(capitulos_origen, list) else []

        if nombre:
            libro_limpio = {
                "nombre": nombre,
                "capitulos": capitulos,
            }

            secciones = libro.get("secciones")
            parrafos = libro.get("parrafos")
            if isinstance(secciones, list):
                libro_limpio["secciones"] = secciones
            if isinstance(parrafos, list):
                libro_limpio["parrafos"] = parrafos

            libros.append(libro_limpio)

    return libros


def cargar_resaltados(archivo=RESALTADOS_ARCHIVO):
    from services.app_config_service import AppConfigService

    datos = AppConfigService.leer_json(archivo, {})
    return datos if isinstance(datos, dict) else {}


def guardar_resaltados(resaltados, archivo=RESALTADOS_ARCHIVO):
    from services.app_config_service import AppConfigService

    AppConfigService.guardar_json(archivo, resaltados)


def cargar_comentarios(archivo=COMENTARIOS_ARCHIVO):
    """Carga notas de lectura sin mezclarlas con los datos de resaltado."""
    from services.app_config_service import AppConfigService

    datos = AppConfigService.leer_json(archivo, {})
    return datos if isinstance(datos, dict) else {}


def guardar_comentarios(comentarios, archivo=COMENTARIOS_ARCHIVO):
    from services.app_config_service import AppConfigService

    AppConfigService.guardar_json(archivo, comentarios)


def cargar_temas_notas(archivo=TEMAS_NOTAS_ARCHIVO):
    """Carga el catálogo administrado de temas disponibles para las notas."""
    from services.app_config_service import AppConfigService

    datos = AppConfigService.leer_json(archivo, [])
    return datos if isinstance(datos, list) else []


def guardar_temas_notas(temas, archivo=TEMAS_NOTAS_ARCHIVO):
    from services.app_config_service import AppConfigService

    AppConfigService.guardar_json(archivo, temas)


def verso_id(libro, capitulo, versiculo):
    return f"{libro}|{capitulo}|{versiculo}"
