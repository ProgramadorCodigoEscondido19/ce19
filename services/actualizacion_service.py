"""Consulta y descarga paquetes oficiales de CE19 desde GitHub."""

import hashlib
import json
import re
import ssl
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

from services.app_config_service import AppConfigService
from services.app_paths import AppPaths


REPOSITORIO = "ProgramadorCodigoEscondido19/ce19"
URL_RELEASES = f"https://api.github.com/repos/{REPOSITORIO}/releases"
NOMBRES = {"windows": "Windows", "android": "Android"}
EXTENSIONES = {"windows": "zip", "android": "apk"}
BLOQUE = 1024 * 1024
MAXIMO = 1024 * BLOQUE


@dataclass(frozen=True)
class Paquete:
    compilacion: int
    version: str
    url: str
    sha256: str
    bytes: int


def version_instalada():
    return AppConfigService.leer_json(AppPaths.ROOT / "datos" / "version_nativa.json", {})


def _abrir(url):
    import certifi

    solicitud = Request(url, headers={"User-Agent": "CE19-Actualizador"})
    return urlopen(solicitud, timeout=15, context=ssl.create_default_context(cafile=certifi.where()))


def _leer_json(url, limite):
    with _abrir(url) as respuesta:
        datos = respuesta.read(limite + 1)
    if len(datos) > limite:
        raise ValueError("La información de la actualización supera el tamaño permitido.")
    return json.loads(datos)


def _url_archivo(release, nombre):
    etiqueta = quote(release["tag_name"], safe="")
    return f"https://github.com/{REPOSITORIO}/releases/download/{etiqueta}/{quote(nombre, safe='')}"


def buscar_paquete(plataforma, compilacion_instalada):
    nombre_manifest = f"CE19-{NOMBRES[plataforma]}-actualizacion.json"
    releases = _leer_json(f"{URL_RELEASES}?per_page=20", 3 * BLOQUE)
    candidato = None
    for release in releases:
        if release.get("draft") or release.get("prerelease"):
            continue
        archivos = {archivo["name"]: archivo for archivo in release["assets"] if archivo["state"] == "uploaded"}
        if nombre_manifest not in archivos:
            continue
        manifiesto = _leer_json(_url_archivo(release, nombre_manifest), 8192)
        version = manifiesto["version"]
        compilacion = manifiesto["compilacion"]
        if (
            manifiesto["plataforma"] != plataforma
            or type(compilacion) is not int
            or not 0 < compilacion <= 2_100_000_000
            or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", version)
        ):
            raise ValueError("La información del paquete publicado no es válida.")
        if compilacion <= compilacion_instalada or (candidato is not None and compilacion <= candidato.compilacion):
            continue
        prefijo = f"CODIGO-ESCONDIDO-19-{NOMBRES[plataforma]}-v{version}"
        extension = EXTENSIONES[plataforma]
        nombre = f"{prefijo}_nc.{compilacion}.{extension}"
        if nombre not in archivos:
            # Compatibilidad con publicaciones antiguas.
            nombre = f"{prefijo}.{extension}"
        archivo = archivos.get(nombre)
        if archivo is None:
            raise ValueError("La publicación todavía no incluye el paquete de la app.")
        huella = str(archivo.get("digest") or "")
        tamano = archivo["size"]
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", huella) or not 0 < tamano <= MAXIMO:
            raise ValueError("GitHub no proporciona una verificación válida para el paquete.")
        candidato = Paquete(compilacion, version, _url_archivo(release, nombre), huella[7:], tamano)
    return candidato


def descargar_paquete(paquete, destino):
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.is_file() and destino.stat().st_size == paquete.bytes:
        with destino.open("rb") as archivo:
            if hashlib.file_digest(archivo, "sha256").hexdigest() == paquete.sha256:
                return destino
    from tempfile import NamedTemporaryFile

    temporal = None
    try:
        huella = hashlib.sha256()
        with _abrir(paquete.url) as respuesta, NamedTemporaryFile(
            dir=destino.parent, suffix=".part", delete=False,
        ) as archivo:
            temporal = Path(archivo.name)
            tamano = 0
            while bloque := respuesta.read(BLOQUE):
                tamano += len(bloque)
                if tamano > paquete.bytes:
                    raise ValueError("El tamaño de la descarga es incorrecto.")
                huella.update(bloque)
                archivo.write(bloque)
        if tamano != paquete.bytes or huella.hexdigest() != paquete.sha256:
            raise ValueError("La descarga no coincide con el paquete publicado.")
        temporal.replace(destino)
        return destino
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)
