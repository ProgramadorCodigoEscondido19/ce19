import threading
import unicodedata

from logica.biblia import cargar_biblia

class BibliaService:
    """Servicio de Biblia: carga y búsqueda.

    Mantiene cache en memoria para evitar releer el JSON de Biblia en cada refresco.
    No depende de Flet, por eso se puede probar aparte.
    """

    _cache_libros = None
    _cache_libros_por_nombre = None
    _bloqueo_cache = threading.RLock()

    @classmethod
    def normalizar(cls, texto):
        limpio = unicodedata.normalize("NFD", str(texto or ""))
        limpio = "".join(c for c in limpio if unicodedata.category(c) != "Mn")
        return limpio.strip().lower()

    @classmethod
    def libros(cls, refrescar=False):
        with cls._bloqueo_cache:
            if refrescar or cls._cache_libros is None:
                cls._cache_libros = cargar_biblia() or []
                cls._cache_libros_por_nombre = None
            return cls._cache_libros

    @classmethod
    def _libros_por_nombre(cls):
        with cls._bloqueo_cache:
            if cls._cache_libros_por_nombre is None:
                cls._cache_libros_por_nombre = {
                    cls.normalizar(libro.get("nombre")): libro
                    for libro in cls.libros()
                    if libro.get("nombre")
                }
            return cls._cache_libros_por_nombre

    @classmethod
    def libro_por_nombre(cls, nombre):
        return cls._libros_por_nombre().get(cls.normalizar(nombre))

    @classmethod
    def nombres_libros(cls):
        return [libro.get("nombre", "") for libro in cls.libros()]

    @classmethod
    def cantidad_capitulos(cls, libro_nombre):
        libro = cls.libro_por_nombre(libro_nombre)
        if not libro:
            return 0
        return len(libro.get("capitulos", []))

    @classmethod
    def obtener_capitulo(cls, libro_nombre, capitulo):
        libro = cls.libro_por_nombre(libro_nombre)
        if not libro:
            return []
        try:
            if int(capitulo) < 1:
                return []
            return libro.get("capitulos", [])[int(capitulo) - 1]
        except (ValueError, TypeError, IndexError):
            return []

    @classmethod
    def obtener_parrafos(cls, libro_nombre, capitulo):
        libro = cls.libro_por_nombre(libro_nombre)
        if not libro:
            return []
        try:
            if int(capitulo) < 1:
                return []
            parrafos = libro.get("parrafos", [])[int(capitulo) - 1]
            return parrafos if isinstance(parrafos, list) else []
        except (ValueError, TypeError, IndexError):
            return []

    @classmethod
    def obtener_versiculo(cls, libro_nombre, capitulo, versiculo):
        cap = cls.obtener_capitulo(libro_nombre, capitulo)
        try:
            if int(versiculo) < 1:
                return ""
            return cap[int(versiculo) - 1]
        except (ValueError, TypeError, IndexError):
            return ""
