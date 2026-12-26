import base64
import json
import os
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from services.app_paths import AppPaths


CARPETA_PAQUETE = "CODIGO ESCONDIDO 19"
EJECUTABLE = f"{CARPETA_PAQUETE}.exe"
RECURSOS = "data/flutter_assets/app/app.zip"


def preparar_reemplazo(paquete, descarga, ejecutable, pid):
    actual = Path(ejecutable).resolve()
    if actual.name != EJECUTABLE or not (actual.parent / RECURSOS).is_file():
        raise ValueError("La app debe ejecutarse desde el paquete de Windows para poder reemplazarlo.")
    if not actual.is_file() or not isinstance(pid, int) or pid <= 0:
        raise ValueError("No se pudo identificar el proceso de la app.")

    trabajo = Path(tempfile.mkdtemp(prefix="ce19-actualizacion-", dir=actual.parent.parent))
    try:
        _extraer(descarga, trabajo, paquete.compilacion)
        datos = {
            "actual": str(actual.parent),
            "nuevo": str(trabajo / CARPETA_PAQUETE),
            "respaldo": str(trabajo / "respaldo"),
            "ejecutable": EJECUTABLE,
            "pid": pid,
            "estado": str(AppPaths.DATOS / "updates" / "estado-windows.json"),
        }
        argumentos = base64.b64encode(json.dumps(datos).encode("utf-8")).decode("ascii")
        codigo = Path(__file__).with_name("actualizar_windows.ps1").read_text(encoding="utf-8")
        codigo = f"$config64 = '{argumentos}'\n" + codigo
        comando = base64.b64encode(codigo.encode("utf-16-le")).decode("ascii")
        powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        subprocess.Popen(
            [str(powershell), "-NoProfile", "-NonInteractive", "-EncodedCommand", comando],
            cwd=trabajo,
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        shutil.rmtree(trabajo)
        raise


def _extraer(descarga, trabajo, compilacion):
    with zipfile.ZipFile(descarga) as archivo:
        entradas = archivo.infolist()
        if sum(entrada.file_size for entrada in entradas) > 2 * 1024**3:
            raise ValueError("El paquete de Windows supera el tamaño permitido.")
        nombres = set()
        for entrada in entradas:
            ruta = PurePosixPath(entrada.filename)
            partes = entrada.filename.rstrip("/").split("/")
            nombre = entrada.filename.rstrip("/").casefold()
            if (
                not ruta.parts or ruta.parts[0] != CARPETA_PAQUETE
                or any(parte in {"", ".", ".."} or parte.endswith((".", " ")) for parte in partes)
                or any(signo in entrada.filename for signo in '\\:*?"<>|')
                or any(PurePosixPath(parte).is_reserved() for parte in partes)
                or stat.S_ISLNK(entrada.external_attr >> 16)
                or nombre in nombres
            ):
                raise ValueError("El ZIP contiene una ruta de instalación inválida.")
            nombres.add(nombre)
        raiz = f"{CARPETA_PAQUETE}/"
        if any(not archivo.getinfo(raiz + ruta).file_size for ruta in (EJECUTABLE, "flutter_windows.dll", RECURSOS)):
            raise ValueError("El paquete de Windows está incompleto.")
        archivo.extractall(trabajo)
    with zipfile.ZipFile(trabajo / CARPETA_PAQUETE / RECURSOS) as aplicacion:
        version = json.loads(aplicacion.read("datos/version_nativa.json"))
    if version["compilacion"] != compilacion or version["plataforma"] != "windows":
        raise ValueError("El ZIP no corresponde a la actualización anunciada.")
