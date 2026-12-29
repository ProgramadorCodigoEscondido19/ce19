import platform
import subprocess
import sys
import os
import shutil
import fnmatch
import hashlib
import io
import json
import re
import zipfile
import ast
import tempfile
import time
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image


APP_NOMBRE = "CODIGO ESCONDIDO 19"
PROJECT_NAME = "codigo_escondido_19"
BUNDLE_ID = "com.flet.app_ce_19"
ORG = "com.flet"
ROOT = Path(__file__).resolve().parents[1]


def leer_dependencias_proyecto():
    with (ROOT / "pyproject.toml").open("rb") as archivo:
        proyecto = tomllib.load(archivo).get("project", {})
    dependencias = proyecto.get("dependencies", [])
    if not dependencias:
        raise RuntimeError("pyproject.toml no declara dependencias para empaquetar.")
    return tuple(str(dependencia) for dependencia in dependencias)


def leer_constante_tema(nombre, predeterminado):
    tema = ROOT / "ui" / "tema.py"
    try:
        arbol = ast.parse(tema.read_text(encoding="utf-8"))
        for nodo in arbol.body:
            if (
                isinstance(nodo, ast.Assign)
                and any(getattr(objetivo, "id", None) == nombre for objetivo in nodo.targets)
                and isinstance(nodo.value, ast.Constant)
            ):
                return str(nodo.value.value)
    except Exception:
        pass
    return predeterminado


VERSION = leer_constante_tema("APP_VERSION", "1.9")
# Número de compilación separado de la versión pública. Segundos desde 2020 UTC.
# CE19_BUILD_NUMBER permite usar el mismo identificador para Windows y Android.
ULTIMA_COMPILACION_CONOCIDA = 220683693
EPOCA_COMPILACION = 1577836800
_build_number = int(os.environ.get("CE19_BUILD_NUMBER", max(int(time.time()) - EPOCA_COMPILACION, ULTIMA_COMPILACION_CONOCIDA + 1)))
if not ULTIMA_COMPILACION_CONOCIDA < _build_number <= 2_100_000_000:
    raise ValueError("CE19_BUILD_NUMBER debe superar la compilación conocida y respetar el límite de Android.")
BUILD_NUMBER = str(_build_number)
# Cada componente de la versión de un ejecutable de Windows ocupa 16 bits.
WINDOWS_BUILD_NUMBER = str(int(BUILD_NUMBER) % 65_536)
VERSION_NATIVA = VERSION if VERSION.count(".") >= 2 else f"{VERSION}.0"
EXCLUSIONES_PAQUETE = [
    ".agents",
    ".codex",
    ".git",
    ".github",
    ".venv",
    ".vscode",
    "env",
    "build",
    "dist",
    "dist_windows",
    "output",
    "release",
    "Para_compartir",
    "CODIGO-ESCONDIDO-19-*",
    "backups",
    "logs",
    "storage",
    "instalador",
    "ejecutador_paquetes",
    "tests",
    "tmp",
    "assets/investigacion.jpg",
    "__pycache__",
    "*.pyc",
    "README.md",
    ".gitignore",
    "CODIGO-ESCONDIDO-19-*.apk",
    "CODIGO-ESCONDIDO-19-*.zip",
    "datos/exportaciones",
    "datos/historial.json",
    "datos/guardados.json",
    "datos/carpetas.json",
    "datos/config_tiempo.json",
    "datos/config_app.json",
    "config_app.json",
    "datos_usuario",
    "datos/analisis_colores_historial.json",
    "datos/historial_referencias_biblia.json",
    "datos/favoritos_biblia.json",
    "datos/notas_biblia.json",
    "datos/resaltados_biblia.json",
    "datos/ultima_lectura_biblia.json",
]
RECURSOS_CONTENIDO_BIBLIA = [
    "assets/contenido_biblia.json",
    "assets/mapas_biblia/division-de-las-tribus-de-israel.jpg",
    "assets/mapas_biblia/division-de-los-reinos-de-israel-y-juda-654x1024.jpg",
    "assets/mapas_biblia/el-imperio-romano-1024x652.jpg",
    "assets/mapas_biblia/el-templo-en-tiempos-de-jesus-1024x628.jpg",
    "assets/mapas_biblia/jerusalen-antiguo-testamento-752x1024.jpg",
    "assets/mapas_biblia/jerusalen-tiempos-de-jesus.jpg",
    "assets/mapas_biblia/palestina-en-tiempos-de-jesus-1-751x1024.jpg",
    "assets/mapas_biblia/primer-viaje-misionero-de-pablo-2-1024x793.jpg",
    "assets/mapas_biblia/ruta-del-exodo-2-792x1024.jpg",
    "assets/mapas_biblia/segundo-viaje-misionero-de-pablo-1024x798.jpg",
    "assets/mapas_biblia/tercer-viaje-misionero-de-pablo-1024x798.jpg",
    "assets/mapas_biblia/viaje-de-pablo-a-roma-1024x714.jpg",
]
ARCHIVOS_REQUERIDOS_APP_ZIP = [
    "main.py",
    "core/__init__.py",
    "ui/__init__.py",
    "ui/tema.py",
    "vistas/analizador_colores.py",
    "vistas/circulo_biblico.py",
    "vistas/orbita_apophis.py",
    "logica/analizador_colores.py",
    "logica/circulo_biblico.py",
    "logica/orbitas_apophis.py",
    "logica/recursos/apophis_orbitas.bin.gz",
    "logica/calendarios_historicos.py",
    "services/circulo_biblico_service.py",
    "services/exportador_circulo_biblico.py",
    "services/contenido_biblia_service.py",
    "ui/leyenda_colores.py",
    "ui/selector_pdf_arcoiris.py",
    *RECURSOS_CONTENIDO_BIBLIA,
]
ARCHIVOS_REQUERIDOS_WINDOWS_APP_ZIP = [
    "datos/version_nativa.json",
    "services/actualizar_windows.ps1",
    "main.pyc",
    "core/__init__.pyc",
    "ui/__init__.pyc",
    "ui/tema.pyc",
    "vistas/analizador_colores.pyc",
    "vistas/circulo_biblico.pyc",
    "vistas/orbita_apophis.pyc",
    "logica/analizador_colores.pyc",
    "logica/circulo_biblico.pyc",
    "logica/orbitas_apophis.pyc",
    "logica/recursos/apophis_orbitas.bin.gz",
    "logica/calendarios_historicos.pyc",
    "services/circulo_biblico_service.pyc",
    "services/exportador_circulo_biblico.pyc",
    "services/contenido_biblia_service.pyc",
    "services/palabras_jesus_service.pyc",
    "ui/leyenda_colores.pyc",
    "ui/selector_pdf_arcoiris.pyc",
    "datos/biblia_rvr1960.json.gz",
    "datos/palabras_jesus.json.gz",
    "assets/icon.png",
    *RECURSOS_CONTENIDO_BIBLIA,
]
ARCHIVOS_REQUERIDOS_ANDROID_APP_ZIP = [
    "datos/version_nativa.json",
    "main.pyc",
    "core/__init__.pyc",
    "ui/__init__.pyc",
    "ui/tema.pyc",
    "vistas/analizador_colores.pyc",
    "vistas/circulo_biblico.pyc",
    "vistas/orbita_apophis.pyc",
    "logica/analizador_colores.pyc",
    "logica/circulo_biblico.pyc",
    "logica/orbitas_apophis.pyc",
    "logica/recursos/apophis_orbitas.bin.gz",
    "logica/calendarios_historicos.pyc",
    "services/circulo_biblico_service.pyc",
    "services/exportador_circulo_biblico.pyc",
    "services/contenido_biblia_service.pyc",
    "services/palabras_jesus_service.pyc",
    "services/alarma_anio_2000_service.pyc",
    "services/alarma_voz_duraciones.pyc",
    "services/alarma_voz_sprite.bin",
    "ui/leyenda_colores.pyc",
    "ui/intro.pyc",
    "ui/selector_pdf_arcoiris.pyc",
    "vistas/tiempo.pyc",
    "datos/biblia_rvr1960.json.gz",
    "datos/palabras_jesus.json.gz",
    "assets/alarma_anio_2000_campanas.wav",
    "assets/icon.png",
    "assets/reloj_tic_tac_loop.wav",
    "assets/santo_santo_intro_loop.mp3",
    *RECURSOS_CONTENIDO_BIBLIA,
]
MARCADORES_REQUERIDOS_APP_ZIP = {
    "logica/analizador_colores.py": [
        "valores_terciarios_colores",
    ],
}
EXCLUSIONES_APP_ZIP = [
    ".agents",
    ".codex",
    ".mypy_cache",
    ".pytest_cache",
    "CODIGO-ESCONDIDO-19-*.apk",
    "CODIGO-ESCONDIDO-19-*.zip",
    "*.log",
]

DESTINOS = {
    "1": {
        "nombre": "ANDROID",
        "destino": "apk",
        "sistemas": {"Windows", "Linux", "Darwin"},
        "nota": "APK instalable para celulares Android.",
    },
    "4": {
        "nombre": "WINDOWS",
        "destino": "windows",
        "sistemas": {"Windows"},
        "nota": "Requiere Visual Studio Build Tools con Desarrollo para el escritorio con C++.",
    },
}


def flet_ejecutable():
    base = ROOT / "env"

    if platform.system() == "Windows":
        return base / "Scripts" / "flet.exe"

    return base / "bin" / "flet"


def dart_ejecutable():
    dart = shutil.which("dart")
    if dart:
        return Path(dart)

    candidatos = []
    home = Path.home()
    flutter_base = home / "flutter"
    if flutter_base.exists():
        candidatos.extend(
            flutter_base.glob("*/bin/cache/dart-sdk/bin/dart.exe")
            if platform.system() == "Windows"
            else flutter_base.glob("*/bin/cache/dart-sdk/bin/dart")
        )

    for candidato in candidatos:
        if candidato.exists():
            return candidato

    raise RuntimeError(
        "No se encontro dart. Ejecute primero flet build para preparar Flutter, "
        "o agregue Dart al PATH."
    )


def flutter_ejecutable():
    flutter = shutil.which("flutter")
    if flutter:
        return Path(flutter)

    candidatos = []
    home = Path.home()
    flutter_base = home / "flutter"
    if flutter_base.exists():
        candidatos.extend(
            flutter_base.glob("*/bin/flutter.bat")
            if platform.system() == "Windows"
            else flutter_base.glob("*/bin/flutter")
        )

    for candidato in candidatos:
        if candidato.exists():
            return candidato

    raise RuntimeError(
        "No se encontro flutter. Ejecute primero flet build para preparar Flutter, "
        "o agregue Flutter al PATH."
    )


def aapt_ejecutable():
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    candidatos = sorted(
        (base / "Android" / "Sdk" / "build-tools").glob("*/aapt.exe"),
        reverse=True,
    )
    if candidatos:
        return candidatos[0]
    raise RuntimeError("No se encontro aapt para validar la version del APK.")


def normalizar_ruta_cmake(ruta):
    return str(ruta).replace("\\", "/")


def validar_icono_fuente():
    icono = ROOT / "assets" / "icon.png"
    if not icono.exists():
        raise RuntimeError("Falta assets/icon.png para generar los iconos de la aplicación.")

    with Image.open(icono) as imagen:
        if imagen.format != "PNG":
            raise RuntimeError("assets/icon.png debe ser una imagen PNG.")
        if imagen.size != (1024, 1024):
            raise RuntimeError(
                "assets/icon.png debe medir 1024 x 1024 px para conservar nitidez."
            )
        if "A" not in imagen.getbands():
            raise RuntimeError("assets/icon.png debe conservar transparencia RGBA.")

        limites = imagen.getchannel("A").getbbox()
        if limites is None:
            raise RuntimeError("assets/icon.png está completamente transparente.")
        izquierda, arriba, derecha, abajo = limites
        centro_x = (izquierda + derecha) / 2
        centro_y = (arriba + abajo) / 2
        if abs(centro_x - 512) > 2 or abs(centro_y - 512) > 2:
            raise RuntimeError("El emblema de assets/icon.png no está centrado.")


def comando_build(destino):
    comando = [
        str(flet_ejecutable()),
        "build",
        destino,
        "--project",
        PROJECT_NAME,
        "--artifact",
        APP_NOMBRE,
        "--product",
        APP_NOMBRE,
        "--description",
        "Aplicacion Codigo Escondido 19",
        "--company",
        APP_NOMBRE,
        "--org",
        ORG,
        "--bundle-id",
        BUNDLE_ID,
        "--android-adaptive-icon-background",
        "#71106F",
        "--splash-color",
        "#71106F",
        "--splash-dark-color",
        "#71106F",
        "--build-version",
        VERSION_NATIVA,
        "--build-number",
        WINDOWS_BUILD_NUMBER if destino == "windows" else BUILD_NUMBER,
        "--no-rich-output",
        "--yes",
        "--skip-flutter-doctor",
        "--cleanup-app",
        "--compile-app",
        "--exclude",
        *EXCLUSIONES_PAQUETE,
    ]

    return comando


def ruta_cmake_visual_studio(ruta_instalacion=""):
    if ruta_instalacion:
        candidato = (
            Path(ruta_instalacion)
            / "Common7"
            / "IDE"
            / "CommonExtensions"
            / "Microsoft"
            / "CMake"
            / "CMake"
            / "bin"
            / "cmake.exe"
        )
        if candidato.exists():
            return candidato

    base = os.environ.get("ProgramFiles(x86)") or "C:/Program Files (x86)"
    candidato = (
        Path(base)
        / "Microsoft Visual Studio"
        / "2022"
        / "BuildTools"
        / "Common7"
        / "IDE"
        / "CommonExtensions"
        / "Microsoft"
        / "CMake"
        / "CMake"
        / "bin"
        / "cmake.exe"
    )
    return candidato if candidato.exists() else None


def carpeta_redist_crt_x64():
    base = os.environ.get("ProgramFiles(x86)") or "C:/Program Files (x86)"
    redist = (
        Path(base)
        / "Microsoft Visual Studio"
        / "2022"
        / "BuildTools"
        / "VC"
        / "Redist"
        / "MSVC"
    )
    if not redist.exists():
        return None

    candidatos = [
        carpeta
        for carpeta in redist.glob("*/x64/Microsoft.VC143.CRT")
        if (carpeta / "vcruntime140_1.dll").exists()
    ]
    if not candidatos:
        return None

    candidatos.sort(key=lambda carpeta: carpeta.stat().st_mtime, reverse=True)
    return candidatos[0]


def estado_visual_studio_cpp():
    estado = {
        "instalado": False,
        "cpp_ok": False,
        "ruta": "",
        "workload_cpp": False,
        "msvc": False,
        "sdk": False,
        "cmake": False,
    }

    if platform.system() != "Windows":
        estado["cpp_ok"] = True
        return estado

    posibles_vswhere = []
    program_files_x86 = os.environ.get("ProgramFiles(x86)")
    if program_files_x86:
        posibles_vswhere.append(
            Path(program_files_x86)
            / "Microsoft Visual Studio"
            / "Installer"
            / "vswhere.exe"
        )
    posibles_vswhere.append(
        Path("C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe")
    )

    for vswhere in posibles_vswhere:
        if not vswhere.exists():
            continue

        try:
            resultado = subprocess.run(
                [
                    str(vswhere),
                    "-products",
                    "*",
                    "-format",
                    "json",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
        except OSError:
            continue

        try:
            import json

            instalaciones = json.loads(resultado.stdout or "[]")
        except ValueError:
            instalaciones = []

        for instalacion in instalaciones:
            ruta = instalacion.get("installationPath", "")
            paquetes = instalacion.get("packages") or []
            ids = {paquete.get("id", "") for paquete in paquetes}

            estado["instalado"] = True
            estado["ruta"] = ruta
            estado["workload_cpp"] = (
                estado["workload_cpp"]
                or "Microsoft.VisualStudio.Workload.NativeDesktop" in ids
            )
            estado["msvc"] = (
                estado["msvc"]
                or "Microsoft.VisualStudio.Component.VC.Tools.x86.x64" in ids
            )
            estado["sdk"] = estado["sdk"] or any(
                componente in paquete
                for paquete in ids
                for componente in (
                    "Microsoft.VisualStudio.Component.Windows10SDK",
                    "Microsoft.VisualStudio.Component.Windows11SDK",
                )
            )
            estado["cmake"] = (
                estado["cmake"]
                or "Microsoft.VisualStudio.Component.VC.CMake.Project" in ids
            )

            ruta_msvc = Path(ruta) / "VC" / "Tools" / "MSVC"
            if ruta_msvc.exists():
                estado["msvc"] = True

            ruta_cmake = (
                Path(ruta)
                / "Common7"
                / "IDE"
                / "CommonExtensions"
                / "Microsoft"
                / "CMake"
                / "CMake"
                / "bin"
                / "cmake.exe"
            )
            if ruta_cmake.exists():
                estado["cmake"] = True

            sdk_base = Path("C:/Program Files (x86)/Windows Kits/10/bin")
            if sdk_base.exists() and any(sdk_base.iterdir()):
                estado["sdk"] = True

    estado["cpp_ok"] = (
        estado["workload_cpp"] or (estado["msvc"] and estado["sdk"] and estado["cmake"])
    )
    return estado


def completar_windows_si_falla():
    build_dir = ROOT / "build" / "flutter" / "build" / "windows" / "x64"
    cmake_install = build_dir / "cmake_install.cmake"
    release_dir = build_dir / "runner" / "Release"
    exe = release_dir / f"{APP_NOMBRE}.exe"
    redist = carpeta_redist_crt_x64()
    estado = estado_visual_studio_cpp()
    cmake = ruta_cmake_visual_studio(estado["ruta"])

    if not cmake_install.exists() or not exe.exists() or redist is None or cmake is None:
        return False

    reemplazos = {
        "C:/WINDOWS/System32/msvcp140.dll": normalizar_ruta_cmake(
            redist / "msvcp140.dll"
        ),
        "C:/WINDOWS/System32/vcruntime140.dll": normalizar_ruta_cmake(
            redist / "vcruntime140.dll"
        ),
        "C:/WINDOWS/System32/vcruntime140_1.dll": normalizar_ruta_cmake(
            redist / "vcruntime140_1.dll"
        ),
    }

    texto = cmake_install.read_text(encoding="utf-8")
    for origen, destino in reemplazos.items():
        texto = texto.replace(origen, destino)
    cmake_install.write_text(texto, encoding="utf-8")

    resultado = subprocess.run(
        [str(cmake), "-DBUILD_TYPE=Release", "-P", "cmake_install.cmake"],
        cwd=build_dir,
    )
    return resultado.returncode == 0


def reconstruir_windows_con_icono_multiresolucion():
    flutter_dir = ROOT / "build" / "flutter"
    icono_generado = (
        flutter_dir / "windows" / "runner" / "resources" / "app_icon.ico"
    )
    if (
        not (flutter_dir / "pubspec.yaml").exists()
        or not icono_generado.parent.exists()
    ):
        return 1

    tamanos = [
        (16, 16),
        (20, 20),
        (24, 24),
        (32, 32),
        (40, 40),
        (48, 48),
        (64, 64),
        (128, 128),
        (256, 256),
    ]
    with Image.open(ROOT / "assets" / "icon.png") as imagen:
        imagen.convert("RGBA").save(icono_generado, format="ICO", sizes=tamanos)

    with Image.open(icono_generado) as icono:
        generados = set(icono.ico.sizes())
    if not set(tamanos).issubset(generados):
        raise RuntimeError("No se pudieron generar todas las escalas del icono Windows.")

    integrar_voz_biblia_windows(flutter_dir)

    comando = [
        str(flutter_ejecutable()),
        "build",
        "windows",
        "--release",
        "--build-name",
        VERSION_NATIVA,
        "--build-number",
        WINDOWS_BUILD_NUMBER,
    ]
    return subprocess.run(comando, cwd=flutter_dir).returncode


def copiar_salida_windows():
    origen = ROOT / "build" / "flutter" / "build" / "windows" / "x64" / "runner" / "Release"
    exe = origen / f"{APP_NOMBRE}.exe"
    if not exe.exists():
        return None, None

    archivo_app = origen / "data" / "flutter_assets" / "app" / "app.zip"
    try:
        validar_app_zip_windows(archivo_app)
    except (OSError, RuntimeError, zipfile.BadZipFile):
        recrear_app_zip_windows(origen)

    raiz = ROOT / "dist_windows"
    destino = raiz / APP_NOMBRE
    destino.mkdir(parents=True, exist_ok=True)

    for elemento in origen.iterdir():
        if elemento.name == "flet.exe":
            continue
        salida = destino / elemento.name
        if elemento.is_dir():
            if salida.exists():
                shutil.rmtree(salida)
            shutil.copytree(elemento, salida)
        else:
            shutil.copy2(elemento, salida)

    (ROOT / "Para_compartir").mkdir(exist_ok=True)
    zip_base = ROOT / "Para_compartir" / f"CODIGO-ESCONDIDO-19-Windows-v{VERSION}_nc.{BUILD_NUMBER}"
    zip_path = Path(str(zip_base) + ".zip")
    if zip_path.exists():
        zip_path.unlink()
    shutil.make_archive(str(zip_base), "zip", root_dir=raiz, base_dir=APP_NOMBRE)
    validar_zip_windows(zip_path)
    escribir_version_nativa(zip_path.parent / "CE19-Windows-actualizacion.json", "windows")
    return destino, zip_path


def _ruta_excluida_app_zip(rel):
    rel = rel.replace("\\", "/")
    nombre = rel.rsplit("/", 1)[-1]
    partes = rel.split("/")

    for patron in [*EXCLUSIONES_PAQUETE, *EXCLUSIONES_APP_ZIP]:
        patron = patron.replace("\\", "/")
        if rel == patron or rel.startswith(patron.rstrip("/") + "/"):
            return True
        if fnmatch.fnmatch(rel, patron) or fnmatch.fnmatch(nombre, patron):
            return True
        if "/" not in patron and patron in partes:
            return True

    return False




def copiar_fuente_limpia(destino):
    destino.mkdir(parents=True, exist_ok=True)

    for carpeta, subcarpetas, archivos in os.walk(ROOT):
        carpeta_path = Path(carpeta)
        rel_carpeta = carpeta_path.relative_to(ROOT).as_posix()
        if rel_carpeta == ".":
            rel_carpeta = ""

        subcarpetas[:] = [
            subcarpeta
            for subcarpeta in subcarpetas
            if not _ruta_excluida_app_zip(f"{rel_carpeta}/{subcarpeta}".strip("/"))
        ]

        for archivo in archivos:
            ruta = carpeta_path / archivo
            rel = ruta.relative_to(ROOT).as_posix()
            if _ruta_excluida_app_zip(rel):
                continue

            salida = destino / rel
            salida.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ruta, salida)


def escribir_version_nativa(ruta, plataforma):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({
        "version": VERSION, "compilacion": int(BUILD_NUMBER), "plataforma": plataforma,
    }) + "\n", encoding="utf-8")


def recrear_app_zip_compilado(app_dir, plataforma, incluir_dependencias=False):
    flutter_dir = ROOT / "build" / "flutter"
    if not (flutter_dir / "pubspec.yaml").exists():
        raise RuntimeError(
            "Falta build/flutter/pubspec.yaml. Cree primero el build con Flet."
        )

    app_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"ce19_{plataforma.lower()}_app_") as temp:
        fuente = Path(temp) / "app"
        copiar_fuente_limpia(fuente)
        escribir_version_nativa(fuente / "datos" / "version_nativa.json", plataforma.lower())

        comando = [
            str(dart_ejecutable()),
            "run",
            "serious_python:main",
            "package",
            str(fuente),
            "-p",
            plataforma,
            "--asset",
            "app/app.zip",
            "--compile-app",
            "--cleanup-app",
        ]
        if incluir_dependencias:
            for dependencia in leer_dependencias_proyecto():
                comando.extend(["--requirements", dependencia])
            comando.extend(["--compile-packages", "--cleanup-packages"])
        else:
            comando.append("--skip-site-packages")
        entorno = os.environ.copy()
        entorno["SERIOUS_PYTHON_SITE_PACKAGES"] = str(
            ROOT / "build" / "site-packages"
        )
        resultado = subprocess.run(comando, cwd=flutter_dir, env=entorno)
        if resultado.returncode != 0:
            raise RuntimeError(f"No se pudo recrear app.zip compilado para {plataforma}.")

    generado = flutter_dir / "app" / "app.zip"
    generado_hash = flutter_dir / "app" / "app.zip.hash"
    zip_path = app_dir / "app.zip"
    hash_path = app_dir / "app.zip.hash"
    if generado.resolve() != zip_path.resolve():
        shutil.copy2(generado, zip_path)
    if generado_hash.resolve() != hash_path.resolve():
        shutil.copy2(generado_hash, hash_path)
    return zip_path


def recrear_app_zip_windows_compilado(app_dir):
    zip_path = recrear_app_zip_compilado(app_dir, "Windows")
    validar_app_zip_windows(zip_path)
    return zip_path


def recrear_app_zip_android_compilado(app_dir):
    zip_path = recrear_app_zip_compilado(
        app_dir,
        "Android",
        incluir_dependencias=True,
    )
    validar_app_zip_android(zip_path)
    return zip_path


def validar_app_zip_bytes(datos, origen, plataforma=None):
    errores = []
    with zipfile.ZipFile(io.BytesIO(datos)) as paquete:
        nombres = set(paquete.namelist())
        plataforma = plataforma or "source"

        if plataforma == "windows":
            requeridos = ARCHIVOS_REQUERIDOS_WINDOWS_APP_ZIP
        elif plataforma == "android":
            requeridos = ARCHIVOS_REQUERIDOS_ANDROID_APP_ZIP
        else:
            requeridos = ARCHIVOS_REQUERIDOS_APP_ZIP
        for requerido in requeridos:
            if requerido not in nombres:
                errores.append(f"Falta {requerido} en {origen}")
        if plataforma in {"windows", "android"} and "datos/version_nativa.json" in nombres:
            version_empaquetada = json.loads(paquete.read("datos/version_nativa.json"))
            if version_empaquetada != {
                "version": VERSION, "compilacion": int(BUILD_NUMBER), "plataforma": plataforma,
            }:
                errores.append(f"La versión empaquetada no corresponde a esta compilación de {plataforma}.")

        if plataforma in {"windows", "android"}:
            for requerido in ("services/permisos_service.pyc",):
                if requerido not in nombres:
                    errores.append(f"Falta {requerido} en {origen}")
        if "datos/config_app.json" in nombres:
            errores.append("El paquete incluye configuracion privada y accesos del equipo de desarrollo.")

        if plataforma == "source":
            for archivo, marcadores in MARCADORES_REQUERIDOS_APP_ZIP.items():
                if archivo not in nombres:
                    continue
                contenido = paquete.read(archivo).decode("utf-8", errors="ignore")
                for marcador in marcadores:
                    if marcador not in contenido:
                        errores.append(f"Falta marcador {marcador} en {archivo} de {origen}")

        prohibidos = [
            nombre
            for nombre in nombres
            if nombre.startswith((".git/", ".codex/", ".agents/", ".vscode/", "env/", "build/"))
            or fnmatch.fnmatch(nombre.rsplit("/", 1)[-1], "CODIGO-ESCONDIDO-19-*.apk")
            or fnmatch.fnmatch(nombre.rsplit("/", 1)[-1], "CODIGO-ESCONDIDO-19-*.zip")
        ]
        if prohibidos:
            errores.append(f"El paquete incluye rutas excluidas: {prohibidos[:3]}")

    if errores:
        raise RuntimeError("\n".join(errores))




def validar_app_zip_windows(ruta):
    validar_app_zip_bytes(Path(ruta).read_bytes(), str(ruta), plataforma="windows")


def validar_app_zip_android(ruta):
    validar_app_zip_bytes(Path(ruta).read_bytes(), str(ruta), plataforma="android")


def validar_zip_windows(zip_path):
    app_zip = f"{APP_NOMBRE}/data/flutter_assets/app/app.zip"
    with zipfile.ZipFile(zip_path) as paquete:
        nombres = set(paquete.namelist())
        requeridos = [
            f"{APP_NOMBRE}/{APP_NOMBRE}.exe",
            f"{APP_NOMBRE}/flutter_windows.dll",
            app_zip,
        ]
        faltantes = [nombre for nombre in requeridos if nombre not in nombres]
        if faltantes:
            raise RuntimeError("Faltan archivos en Windows ZIP: " + ", ".join(faltantes))
        validar_app_zip_bytes(paquete.read(app_zip), app_zip, plataforma="windows")


def validar_apk_android(apk_path, build_number_esperado=None):
    app_zip = "assets/flutter_assets/app/app.zip"
    with zipfile.ZipFile(apk_path) as paquete:
        nombres = set(paquete.namelist())
        if app_zip not in nombres:
            raise RuntimeError(f"Falta {app_zip} dentro del APK")
        validar_app_zip_bytes(paquete.read(app_zip), app_zip, plataforma="android")
        modulos_requeridos = (
            "certifi", "flet", "flet_audio", "flet_notifications", "httpx", "PIL"
        )
        for arquitectura in ("arm64-v8a", "armeabi-v7a", "x86_64"):
            bundle = f"lib/{arquitectura}/libpythonsitepackages.so"
            if bundle not in nombres:
                raise RuntimeError(f"Falta {bundle} dentro del APK")
            with zipfile.ZipFile(io.BytesIO(paquete.read(bundle))) as python_bundle:
                incluidos = set(python_bundle.namelist())
                for modulo in modulos_requeridos:
                    prefijo = f"{modulo}/"
                    if not any(nombre.startswith(prefijo) for nombre in incluidos):
                        raise RuntimeError(
                            f"Falta {modulo} en el paquete Python para {arquitectura}."
                        )

    resultado = subprocess.run(
        [str(aapt_ejecutable()), "dump", "badging", str(apk_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    manifiesto = resultado.stdout or ""
    if resultado.returncode != 0:
        raise RuntimeError("No se pudo leer el manifiesto de version del APK.")
    coincidencia_build = re.search(r"versionCode='(\d+)'", manifiesto)
    if not coincidencia_build:
        raise RuntimeError("El APK no declara un versionCode válido.")
    build_number = coincidencia_build.group(1)
    if build_number_esperado is not None and build_number != str(build_number_esperado):
        raise RuntimeError(f"El APK no usa versionCode {build_number_esperado}.")
    if f"versionName='{VERSION_NATIVA}'" not in manifiesto:
        raise RuntimeError(f"El APK no usa versionName {VERSION_NATIVA}.")


def recrear_app_zip_windows(carpeta_release):
    app_dir = carpeta_release / "data" / "flutter_assets" / "app"
    zip_path = recrear_app_zip_windows_compilado(app_dir)
    return zip_path


def recrear_app_zip_android():
    app_dir = ROOT / "build" / "flutter" / "app"
    return recrear_app_zip_android_compilado(app_dir)


def reconstruir_apk_android_con_app_zip_actualizado():
    flutter_dir = ROOT / "build" / "flutter"
    if not (flutter_dir / "pubspec.yaml").exists():
        raise RuntimeError(
            "Falta build/flutter/pubspec.yaml. Cree primero el build Android con Flet."
        )

    comando = [
        str(flutter_ejecutable()),
        "build",
        "apk",
        "--release",
        "--build-name",
        VERSION_NATIVA,
        "--build-number",
        BUILD_NUMBER,
        "--no-tree-shake-icons",
    ]
    entorno = os.environ.copy()
    entorno["SERIOUS_PYTHON_SITE_PACKAGES"] = str(ROOT / "build" / "site-packages")
    java_android = Path(r"C:\Program Files\Android\Android Studio\jbr")
    if java_android.is_dir():
        entorno["JAVA_HOME"] = str(java_android)
        entorno["PATH"] = str(java_android / "bin") + os.pathsep + entorno.get("PATH", "")
    gradle = flutter_dir / "android" / "gradlew.bat"
    if gradle.exists():
        subprocess.run(
            [str(gradle), "--stop"],
            cwd=gradle.parent,
            env=entorno,
            check=False,
        )
    limpieza = subprocess.run(
        [str(flutter_ejecutable()), "clean"],
        cwd=flutter_dir,
        env=entorno,
    )
    if limpieza.returncode != 0:
        raise RuntimeError("No se pudo limpiar el build Android anterior.")
    resultado = subprocess.run(comando, cwd=flutter_dir, env=entorno)
    if resultado.returncode != 0:
        raise RuntimeError("No se pudo reconstruir el APK Android con el app.zip corregido.")


def integrar_voz_biblia_flutter(flutter_dir, origen):
    lib = flutter_dir / "lib"
    shutil.copy2(origen / "voz_biblia_extension.dart", lib / "voz_biblia_extension.dart")
    principal = lib / "main.dart"
    texto = principal.read_text(encoding="utf-8")
    importacion = "import 'voz_biblia_extension.dart';"
    registro = "  VozBibliaExtension(),"
    if importacion not in texto:
        texto = importacion + "\n" + texto
    if registro not in texto:
        punto = "List<FletExtension> extensions = ["
        if punto not in texto:
            raise RuntimeError("No se encontró dónde registrar la grabadora de voz de Biblia.")
        texto = texto.replace(punto, punto + "\n" + registro, 1)
    principal.write_text(texto, encoding="utf-8")


def integrar_voz_biblia_windows(flutter_dir):
    integrar_voz_biblia_flutter(flutter_dir, ROOT / "windows_resources")
    pubspec = flutter_dir / "pubspec.yaml"
    texto = pubspec.read_text(encoding="utf-8")
    # El programador de alarmas de CE19 usa esta extensión únicamente en Android.
    # Windows reproduce la alarma mediante flet-audio y no necesita este plugin.
    texto = re.sub(r"(?m)^  flet_notifications:[^\n]*\n(?:^    .*\n)*", "", texto)
    principal = flutter_dir / "lib" / "main.dart"
    contenido = principal.read_text(encoding="utf-8")
    contenido = re.sub(r"(?m)^import .*package:flet_notifications/[^\n]*\n", "", contenido)
    contenido = re.sub(r"(?m)^\s*flet_notifications\.Extension\(\),[ \t]*\n", "\n", contenido)
    principal.write_text(contenido, encoding="utf-8")
    dependencias = "dependencies:\n"
    if not texto.startswith(dependencias) and "\n" + dependencias not in texto:
        raise RuntimeError("No se encontró la sección de dependencias de Flutter.")
    adicionales = ""
    for nombre, version in (("record", "6.2.0"), ("audioplayers", "6.7.1")):
        if not re.search(rf"(?m)^  {nombre}:", texto):
            adicionales += f"  {nombre}: {version}\n"
    if adicionales:
        texto = re.sub(r"(?m)^dependencies:\n", dependencias + adicionales, texto, count=1)
    pubspec.write_text(texto, encoding="utf-8")


def integrar_voz_biblia_android(flutter_dir):
    origen = ROOT / "android_resources" / "voz_biblia"
    android = flutter_dir / "android" / "app" / "src" / "main"
    actividad = android / "kotlin" / "com" / "flet" / "app_ce_19"
    for nombre in ("MainActivity.kt", "VozBibliaPlayback.kt"):
        shutil.copy2(origen / nombre, actividad / nombre)
    integrar_voz_biblia_flutter(flutter_dir, origen)

    manifest = android / "AndroidManifest.xml"
    espacio = "http://schemas.android.com/apk/res/android"
    ET.register_namespace("android", espacio)
    nombre_attr = f"{{{espacio}}}name"
    arbol = ET.parse(manifest)
    raiz = arbol.getroot()
    for permiso in ("RECORD_AUDIO", "FOREGROUND_SERVICE", "FOREGROUND_SERVICE_MEDIA_PLAYBACK",
                    "WAKE_LOCK", "REQUEST_INSTALL_PACKAGES"):
        nombre = "android.permission." + permiso
        if not any(x.get(nombre_attr) == nombre for x in raiz.findall("uses-permission")):
            raiz.insert(0, ET.Element("uses-permission", {nombre_attr: nombre}))
    aplicacion = raiz.find("application")
    if aplicacion is None:
        raise RuntimeError("El manifiesto Android no tiene una aplicación.")
    autoridad = f"{BUNDLE_ID}.actualizaciones"
    if not any(x.get(f"{{{espacio}}}authorities") == autoridad for x in aplicacion.findall("provider")):
        proveedor = ET.SubElement(aplicacion, "provider", {
            nombre_attr: "androidx.core.content.FileProvider",
            f"{{{espacio}}}authorities": autoridad,
            f"{{{espacio}}}exported": "false",
            f"{{{espacio}}}grantUriPermissions": "true",
        })
        ET.SubElement(proveedor, "meta-data", {
            nombre_attr: "android.support.FILE_PROVIDER_PATHS",
            f"{{{espacio}}}resource": "@xml/ce19_actualizacion",
        })
    rutas = android / "res" / "xml"
    rutas.mkdir(parents=True, exist_ok=True)
    (rutas / "ce19_actualizacion.xml").write_text(
        '<paths><cache-path name="actualizacion" path="ce19_update/" /></paths>\n',
        encoding="utf-8",
    )
    nombre_servicio = ".VozBibliaPlayback"
    if not any(x.get(nombre_attr) == nombre_servicio for x in aplicacion.findall("service")):
        ET.SubElement(aplicacion, "service", {
            nombre_attr: nombre_servicio,
            f"{{{espacio}}}exported": "false",
            f"{{{espacio}}}foregroundServiceType": "mediaPlayback",
        })
    arbol.write(manifest, encoding="utf-8", xml_declaration=True)


def finalizar_android_con_audio_y_alarma():
    flutter_dir = ROOT / "build" / "flutter"
    android_dir = flutter_dir / "android"
    gradle = android_dir / "gradlew.bat"
    parche = ROOT / "env" / "Scripts" / "flet-notifications-patch.exe"
    if not gradle.exists() or not parche.exists():
        raise RuntimeError("Faltan las herramientas para completar la alarma Android.")
    java_android = Path(r"C:\Program Files\Android\Android Studio\jbr")
    entorno = os.environ.copy()
    entorno["SERIOUS_PYTHON_SITE_PACKAGES"] = str(ROOT / "build" / "site-packages")
    if java_android.is_dir():
        entorno["JAVA_HOME"] = str(java_android)
        entorno["PATH"] = str(java_android / "bin") + os.pathsep + entorno.get("PATH", "")

    resultado = subprocess.run(
        [str(parche), "--project-root", str(flutter_dir)],
        cwd=ROOT,
        env=entorno,
    )
    if resultado.returncode != 0:
        raise RuntimeError("No se pudo integrar la alarma nativa de Android.")

    recursos = android_dir / "app" / "src" / "main" / "res" / "raw"
    recursos.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        ROOT / "android_resources" / "raw" / "alarma_anio_2000.wav",
        recursos / "alarma_anio_2000.wav",
    )
    shutil.copy2(
        ROOT / "android_resources" / "raw" / "keep.xml",
        recursos / "keep.xml",
    )
    integrar_voz_biblia_android(flutter_dir)

    resultado = subprocess.run(
        [str(gradle), "assembleRelease"],
        cwd=android_dir,
        env=entorno,
    )
    if resultado.returncode != 0:
        raise RuntimeError("No se pudo compilar Android con los sonidos integrados.")


def copiar_salida_android():
    try:
        validar_app_zip_android(ROOT / "build" / "flutter" / "app" / "app.zip")
    except (OSError, RuntimeError, zipfile.BadZipFile):
        recrear_app_zip_android()
        reconstruir_apk_android_con_app_zip_actualizado()

    origen = ROOT / "build" / "flutter" / "build" / "app" / "outputs" / "flutter-apk" / "app-release.apk"
    if not origen.exists():
        origen = ROOT / "build" / "apk" / f"{APP_NOMBRE}.apk"
    if not origen.exists():
        return None

    validar_apk_android(origen, BUILD_NUMBER)

    salida_flet = ROOT / "build" / "apk" / f"{APP_NOMBRE}.apk"
    salida_flet.parent.mkdir(parents=True, exist_ok=True)
    if origen.resolve() != salida_flet.resolve():
        shutil.copy2(origen, salida_flet)

    (ROOT / "Para_compartir").mkdir(exist_ok=True)
    destino = ROOT / "Para_compartir" / f"CODIGO-ESCONDIDO-19-Android-v{VERSION}_nc.{BUILD_NUMBER}.apk"
    if destino.exists():
        destino.unlink()
    shutil.copy2(origen, destino)
    escribir_version_nativa(destino.parent / "CE19-Android-actualizacion.json", "android")
    return destino




def mostrar_requisito_windows(estado=None):
    estado = estado or estado_visual_studio_cpp()
    print("\nNo se puede crear el instalador de WINDOWS todavia.")
    if estado["instalado"]:
        print("Visual Studio Build Tools esta instalado, pero faltan componentes C++.")
        print(f"Instalacion detectada: {estado['ruta']}")
    else:
        print("Falta instalar la herramienta de compilacion de Visual Studio.")
    print()
    print("Importante: no es Visual Studio Code.")
    print("Abri Visual Studio Installer y entra en MODIFICAR.")
    print("Marca esta opcion:")
    print("- Desarrollo para el escritorio con C++")
    print()
    print("Debe quedar incluido:")
    print("- MSVC C++ x64/x86")
    print("- Windows 10 SDK o Windows 11 SDK")
    print("- Herramientas C++ CMake para Windows")
    print()
    print("Despues de instalarlo, cerra esta ventana, abri de nuevo")
    print("CREAR_WINDOWS.bat otra vez.")


def main(opcion=None):
    print("\n=== CODIGO ESCONDIDO 19 - Crear instalador ===\n", flush=True)
    sistema_actual = platform.system()
    print(f"Sistema actual: {nombre_sistema(sistema_actual)}\n", flush=True)
    print("Seleccione el sistema operativo destino:\n", flush=True)

    for clave, datos in DESTINOS.items():
        disponible = sistema_actual in datos["sistemas"]
        estado = "disponible" if disponible else "no disponible en este equipo"
        print(f"{clave}. {datos['nombre']} - {estado}", flush=True)

    opcion = (opcion or (sys.argv[1] if len(sys.argv) > 1 else "")).strip()
    if opcion:
        print(f"\nOpcion: {opcion}")
    else:
        opcion = input("\nOpcion: ").strip()

    if opcion not in DESTINOS:
        print("Opcion no valida.")
        return 1

    datos = DESTINOS[opcion]
    nombre = datos["nombre"]
    destino = datos["destino"]
    sistemas = datos["sistemas"]

    if sistema_actual not in sistemas:
        print("\nNo se puede crear ese instalador desde este equipo.")
        print(f"Elegiste: {nombre}")
        print(f"Motivo: {datos['nota']}")
        print(
            "Debe ejecutarse este mismo proyecto desde: "
            + ", ".join(nombre_sistema(s) for s in sorted(sistemas))
        )
        print("\nEn esta PC podes crear ANDROID y WINDOWS.")
        return 0

    estado_cpp = estado_visual_studio_cpp() if destino == "windows" else None
    if destino == "windows" and not estado_cpp["cpp_ok"]:
        mostrar_requisito_windows(estado_cpp)
        return 0

    validar_icono_fuente()
    comando = comando_build(destino)
    print(
        "\nEjecutando:\n" + " ".join(f'"{c}"' if " " in c else c for c in comando),
        flush=True,
    )
    print("Esto puede tardar bastante la primera vez. No cierres la ventana.", flush=True)
    print(flush=True)
    entorno = os.environ.copy()
    entorno["PYTHONIOENCODING"] = "utf-8:replace"
    entorno["PYTHONUTF8"] = "1"
    entorno["PYTHONLEGACYWINDOWSSTDIO"] = "0"
    entorno["FLET_CLI_NO_RICH_OUTPUT"] = "1"
    entorno["NO_COLOR"] = "1"
    entorno["TERM"] = "dumb"
    resultado = subprocess.run(comando, env=entorno, cwd=ROOT)
    codigo = resultado.returncode
    android_finalizado = False

    if destino == "apk" and codigo != 0:
        print("\nCompletando la configuración nativa de audio y alarma Android...")
        try:
            finalizar_android_con_audio_y_alarma()
            codigo = 0
            android_finalizado = True
        except RuntimeError as error:
            print(f"\nNo se pudo completar Android: {error}")

    if destino == "windows":
        print("\nGenerando y compilando el icono Windows multirresolución...")
        codigo = reconstruir_windows_con_icono_multiresolucion()

    if destino == "windows" and codigo != 0:
        print("\nIntentando completar el paquete Windows con el runtime local...")
        if completar_windows_si_falla():
            codigo = 0

    if codigo == 0:
        if destino == "windows":
            carpeta, zip_path = copiar_salida_windows()
            if carpeta and zip_path:
                print(f"\nListo. Carpeta Windows: {carpeta}")
                print(f"Archivo ZIP: {zip_path}")
            else:
                print(f"\nListo. Revise la carpeta build/{destino}.")
        elif destino == "apk":
            if not android_finalizado:
                finalizar_android_con_audio_y_alarma()
            apk_path = copiar_salida_android()
            if apk_path:
                print(f"\nListo. APK: {apk_path}")
            else:
                print(f"\nListo. Revise la carpeta build/{destino}.")
        else:
            print(f"\nListo. Revise la carpeta build/{destino}.")
    else:
        print("\nNo se pudo crear el instalador. Revise el mensaje anterior.")

    return codigo


def nombre_sistema(sistema):
    nombres = {
        "Windows": "Windows",
        "Linux": "Linux",
    }
    return nombres.get(sistema, sistema)


if __name__ == "__main__":
    raise SystemExit(main())
