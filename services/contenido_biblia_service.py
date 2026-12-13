import json
import unicodedata
from functools import lru_cache

from services.app_paths import AppPaths


CONTENIDO_ARCHIVO = AppPaths.ASSETS / "contenido_biblia.json"

MAPAS_BIBLIA = (
    ("División de las tribus de Israel", "division-de-las-tribus-de-israel.jpg"),
    ("División de los reinos de Israel y Judá", "division-de-los-reinos-de-israel-y-juda-654x1024.jpg"),
    ("El Imperio Romano", "el-imperio-romano-1024x652.jpg"),
    ("El Templo de Jerusalén en tiempos de Jesús", "el-templo-en-tiempos-de-jesus-1024x628.jpg"),
    ("Jerusalén en el Antiguo Testamento", "jerusalen-antiguo-testamento-752x1024.jpg"),
    ("Jerusalén en tiempos de Jesús", "jerusalen-tiempos-de-jesus.jpg"),
    ("Palestina en tiempos de Jesús", "palestina-en-tiempos-de-jesus-1-751x1024.jpg"),
    ("Primer viaje misionero de Pablo", "primer-viaje-misionero-de-pablo-2-1024x793.jpg"),
    ("La ruta del Éxodo", "ruta-del-exodo-2-792x1024.jpg"),
    ("Segundo viaje misionero de Pablo", "segundo-viaje-misionero-de-pablo-1024x798.jpg"),
    ("Tercer viaje misionero de Pablo", "tercer-viaje-misionero-de-pablo-1024x798.jpg"),
    ("Viaje de Pablo a Roma", "viaje-de-pablo-a-roma-1024x714.jpg"),
)


def _normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto or "").casefold())
    return "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    ).strip()


class ContenidoBibliaService:
    @staticmethod
    @lru_cache(maxsize=1)
    def datos():
        if not CONTENIDO_ARCHIVO.exists():
            return {"title": "El contenido de la Biblia", "blocks": [], "books": {}}
        try:
            datos = json.loads(CONTENIDO_ARCHIVO.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            return {"title": "El contenido de la Biblia", "blocks": [], "books": {}}
        return datos if isinstance(datos, dict) else {"blocks": [], "books": {}}

    @classmethod
    def bloques(cls):
        bloques = cls.datos().get("blocks", [])
        return bloques if isinstance(bloques, list) else []

    @classmethod
    def detalle_libro(cls, nombre):
        buscado = _normalizar(nombre)
        for libro, detalle in cls.datos().get("books", {}).items():
            if _normalizar(libro) == buscado:
                return str(detalle or "").strip()
        return ""

    @staticmethod
    def mapas():
        carpeta = AppPaths.ASSETS / "mapas_biblia"
        return [
            {
                "titulo": titulo,
                "archivo": f"mapas_biblia/{archivo}",
                "ruta": str(carpeta / archivo),
            }
            for titulo, archivo in MAPAS_BIBLIA
            if (carpeta / archivo).exists()
        ]
