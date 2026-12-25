"""Conecta el worker Python de Flet con las APIs de grabación del navegador."""

import shutil
import sys
from pathlib import Path


def integrar(destino):
    destino = Path(destino)
    origen = Path(__file__).resolve().parents[1] / "web_resources"
    cambios = {
        "index.html": ('<script src="python.js"></script>', '<script src="voz_biblia.js"></script>'),
        "python.js": ("app.worker.onmessage = (event) => {", "if (window.ce19ProcesarVoz(event.data, app.worker)) return;"),
        "python-worker.js": (None, 'importScripts("voz_biblia_worker.js");'),
    }
    for archivo, (ancla, linea) in cambios.items():
        ruta = destino / archivo
        texto = ruta.read_text(encoding="utf-8")
        if linea in texto:
            continue
        if ancla is None:
            texto = linea + "\n" + texto
        elif ancla not in texto:
            raise RuntimeError(f"Flet cambió el punto de integración en {archivo}")
        elif archivo == "index.html":
            texto = texto.replace(ancla, linea + "\n" + ancla, 1)
        else:
            texto = texto.replace(ancla, ancla + "\n        " + linea, 1)
        ruta.write_text(texto, encoding="utf-8")
    for nombre in ("voz_biblia.js", "voz_biblia_worker.js"):
        shutil.copy2(origen / nombre, destino / nombre)


if __name__ == "__main__":
    integrar(sys.argv[1] if len(sys.argv) > 1 else "build/web")
