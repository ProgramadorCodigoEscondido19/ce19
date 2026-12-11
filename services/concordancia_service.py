import gzip
import json
import unicodedata
from functools import lru_cache

from services.app_paths import AppPaths


CONCORDANCIA_ARCHIVO = AppPaths.ASSETS / "concordancia_rvr1960_negritas.json.gz"


def _normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(caracter for caracter in texto if unicodedata.category(caracter) != "Mn")


class ConcordanciaService:
    """Carga y consulta la concordancia RVR1960 incluida con la aplicación."""

    @staticmethod
    @lru_cache(maxsize=1)
    def datos():
        if not CONCORDANCIA_ARCHIVO.exists():
            return {"titulo": "Concordancia", "indice": {}, "entradas": []}
        with gzip.open(CONCORDANCIA_ARCHIVO, "rt", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        return datos if isinstance(datos, dict) else {"indice": {}, "entradas": []}

    @classmethod
    def entradas(cls):
        entradas = cls.datos().get("entradas", [])
        return entradas if isinstance(entradas, list) else []

    @classmethod
    def buscar(cls, consulta="", letra=None, limite=80):
        consulta_normalizada = _normalizar(consulta).strip()
        letra_normalizada = _normalizar(letra).strip() if letra else ""
        resultados = []

        for entrada in cls.entradas():
            palabra = str(entrada.get("palabra") or "")
            palabra_normalizada = _normalizar(palabra)
            if consulta_normalizada and consulta_normalizada not in palabra_normalizada:
                continue
            if letra_normalizada and not palabra_normalizada.startswith(letra_normalizada):
                continue
            resultados.append(entrada)
            if len(resultados) >= limite:
                break
        return resultados

