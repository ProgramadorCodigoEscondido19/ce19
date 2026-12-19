import gzip
import json
import threading
import unicodedata
from pathlib import Path


class PalabrasJesusService:
    """Índice offline de los fragmentos atribuidos a Jesucristo."""

    RUTA_DATOS = (
        Path(__file__).resolve().parent.parent
        / "datos"
        / "palabras_jesus.json.gz"
    )
    _cache = None
    _bloqueo = threading.RLock()

    @staticmethod
    def _normalizar_libro(libro):
        texto = unicodedata.normalize("NFD", str(libro or "").strip().lower())
        return "".join(
            caracter
            for caracter in texto
            if unicodedata.category(caracter) != "Mn"
        )

    @classmethod
    def _cargar(cls):
        with cls._bloqueo:
            if cls._cache is None:
                try:
                    with gzip.open(cls.RUTA_DATOS, "rt", encoding="utf-8") as archivo:
                        datos = json.load(archivo)
                    cls._cache = datos.get("versiculos", {})
                except (OSError, ValueError, TypeError):
                    cls._cache = {}
            return cls._cache

    @classmethod
    def rangos(cls, libro, capitulo, versiculo, texto):
        clave = f"{cls._normalizar_libro(libro)}.{int(capitulo)}.{int(versiculo)}"
        largo = len(str(texto or ""))
        resultado = []
        for inicio, fin in cls._cargar().get(clave, []):
            inicio = max(0, min(largo, int(inicio)))
            fin = max(inicio, min(largo, int(fin)))
            if fin > inicio:
                resultado.append((inicio, fin))
        return resultado

    @classmethod
    def contiene(cls, libro, capitulo, versiculo):
        clave = f"{cls._normalizar_libro(libro)}.{int(capitulo)}.{int(versiculo)}"
        return clave in cls._cargar()

    @classmethod
    def indice_referencias(cls):
        """Agrupa el índice por libro y capítulo sin cargar texto bíblico."""
        indice = {}
        for clave in cls._cargar():
            try:
                libro, capitulo, versiculo = clave.rsplit(".", 2)
                capitulo = int(capitulo)
                versiculo = int(versiculo)
            except (AttributeError, TypeError, ValueError):
                continue
            indice.setdefault(libro, {}).setdefault(capitulo, []).append(versiculo)
        return {
            libro: {
                capitulo: tuple(sorted(set(versiculos)))
                for capitulo, versiculos in sorted(capitulos.items())
            }
            for libro, capitulos in indice.items()
        }

    @staticmethod
    def fragmentar(texto, rangos):
        texto = str(texto or "")
        fragmentos = []
        cursor = 0
        for inicio, fin in sorted(rangos):
            if inicio > cursor:
                fragmentos.append((texto[cursor:inicio], False))
            fragmentos.append((texto[inicio:fin], True))
            cursor = max(cursor, fin)
        if cursor < len(texto):
            fragmentos.append((texto[cursor:], False))
        return fragmentos or [(texto, False)]
