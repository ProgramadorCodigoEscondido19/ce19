"""Biblioteca y composición de imágenes con versículos bíblicos."""

import shutil
import tempfile
import time
from pathlib import Path

from services.app_config_service import AppConfigService
from services.app_paths import AppPaths


class ImagenVersiculoService:
    CLAVE_PREDETERMINADA = "imagen_versiculo_predeterminada"
    PLANTILLAS = AppPaths.ROOT / "datos" / "plantillas_biblicas"
    EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    FUENTES = {
        "lora": AppPaths.ASSETS / "fonts" / "Lora.ttf",
        "montserrat": AppPaths.ASSETS / "fonts" / "Montserrat.ttf",
        "cormorant": AppPaths.ASSETS / "fonts" / "CormorantGaramond.ttf",
    }
    COLORES_TEXTO = {
        "blanco": "#FFFFFF",
        "negro": "#111111",
        "dorado": "#F4A820",
        "marron": "#7B3F00",
    }

    @staticmethod
    def _pil():
        """Carga Pillow solamente cuando se procesa una imagen.

        Así un entorno incompleto no impide abrir el resto de la aplicación.
        """
        try:
            from PIL import Image, ImageDraw, ImageFont, ImageOps
        except ModuleNotFoundError as error:
            raise RuntimeError(
                "El creador de imágenes todavía no está disponible en este entorno. "
                "Falta instalar Pillow."
            ) from error
        return Image, ImageDraw, ImageFont, ImageOps

    def __init__(self, carpeta=None):
        self.carpeta = Path(carpeta or (AppPaths.DATOS / "fondos_versiculos"))
        self.salidas = self.carpeta / "creadas"
        try:
            self.carpeta.mkdir(parents=True, exist_ok=True)
            self.salidas.mkdir(parents=True, exist_ok=True)
        except OSError:
            # En entornos restringidos el directorio de perfil puede existir
            # pero no admitir nuevas subcarpetas. Conservamos la función en una
            # ruta local escribible; las instalaciones normales usan DATOS.
            self.carpeta = AppPaths.ROOT / "datos_usuario" / "fondos_versiculos"
            self.salidas = self.carpeta / "creadas"
            self.carpeta.mkdir(parents=True, exist_ok=True)
            self.salidas.mkdir(parents=True, exist_ok=True)

    def listar(self):
        locales = tuple(
            ruta
            for ruta in sorted(self.carpeta.iterdir(), key=lambda item: item.stat().st_mtime, reverse=True)
            if ruta.is_file() and ruta.suffix.lower() in self.EXTENSIONES
        )
        plantillas = tuple(sorted(self.PLANTILLAS.glob("*.webp")))
        return locales + plantillas

    def es_plantilla_incluida(self, ruta):
        return Path(ruta).resolve().parent == self.PLANTILLAS.resolve()

    def importar(self, origen):
        origen = Path(origen)
        if not origen.is_file() or origen.suffix.lower() not in self.EXTENSIONES:
            raise ValueError("Seleccione una imagen JPG, PNG, WEBP o BMP.")
        nombre = f"fondo_{int(time.time() * 1000)}{origen.suffix.lower()}"
        destino = self.carpeta / nombre
        shutil.copy2(origen, destino)
        return destino

    def importar_datos(self, datos, nombre="imagen.png"):
        Image, _ImageDraw, _ImageFont, _ImageOps = self._pil()
        extension = Path(nombre).suffix.lower()
        if extension not in self.EXTENSIONES:
            extension = ".png"
        destino = self.carpeta / f"fondo_{int(time.time() * 1000)}{extension}"
        destino.write_bytes(bytes(datos))
        try:
            with Image.open(destino) as imagen:
                imagen.verify()
        except Exception as error:
            destino.unlink(missing_ok=True)
            raise ValueError("El archivo seleccionado no es una imagen válida.") from error
        return destino

    def eliminar(self, ruta):
        ruta = Path(ruta).resolve()
        carpeta = self.carpeta.resolve()
        if ruta.parent != carpeta:
            raise ValueError("La imagen no pertenece a la biblioteca.")
        if ruta.exists():
            ruta.unlink()
        return not ruta.exists()

    def cargar_predeterminada(self):
        datos_app = AppConfigService.leer_json(AppPaths.CONFIG_APP, {}) or {}
        local = self._leer_estilo(datos_app.get(self.CLAVE_PREDETERMINADA))
        if local is not None:
            return local
        base = AppConfigService.leer_json(self.PLANTILLAS / "estilo.json", {})
        return self._leer_estilo(base)

    def _leer_estilo(self, datos):
        if not isinstance(datos, dict):
            return None
        nombre = Path(str(datos.get("fondo") or "")).name
        fondo = self.carpeta / nombre
        if not fondo.is_file():
            fondo = self.PLANTILLAS / nombre
        fuente = str(datos.get("fuente") or "")
        color = str(datos.get("color") or "")
        try:
            tamano_texto = int(datos.get("tamano_texto"))
            tamano_cita = int(datos.get("tamano_cita"))
        except (TypeError, ValueError):
            return None
        if (
            not fondo.is_file()
            or fuente not in self.FUENTES
            or color not in self.COLORES_TEXTO
            or not 30 <= tamano_texto <= 86
            or not 20 <= tamano_cita <= 60
        ):
            return None
        return {
            "fondo": fondo,
            "fuente": fuente,
            "color": color,
            "tamano_texto": tamano_texto,
            "tamano_cita": tamano_cita,
            "incluir_sello": bool(datos.get("incluir_sello", True)),
        }

    def guardar_predeterminada(
        self,
        fondo,
        fuente,
        color,
        tamano_texto,
        tamano_cita,
        incluir_sello=True,
    ):
        fondo = Path(fondo).resolve()
        if (
            fondo.parent != self.carpeta.resolve() and not self.es_plantilla_incluida(fondo)
        ) or not fondo.is_file() or fondo.suffix.lower() not in self.EXTENSIONES:
            raise ValueError("Seleccione una imagen guardada en la biblioteca.")
        fuente = str(fuente or "").lower()
        color = str(color or "").lower()
        tamano_texto = int(tamano_texto)
        tamano_cita = int(tamano_cita)
        if fuente not in self.FUENTES or color not in self.COLORES_TEXTO:
            raise ValueError("Seleccione una fuente y un color válidos.")
        if not 30 <= tamano_texto <= 86 or not 20 <= tamano_cita <= 60:
            raise ValueError("Revise los tamaños del texto y de la cita.")
        datos_app = AppConfigService.leer_json(AppPaths.CONFIG_APP, {}) or {}
        datos_app[self.CLAVE_PREDETERMINADA] = {
            "fondo": fondo.name,
            "fuente": fuente,
            "color": color,
            "tamano_texto": tamano_texto,
            "tamano_cita": tamano_cita,
            "incluir_sello": bool(incluir_sello),
        }
        AppConfigService.guardar_json(AppPaths.CONFIG_APP, datos_app)
        return self.cargar_predeterminada()

    @classmethod
    def _fuente(cls, tamano, nombre="lora"):
        try:
            from PIL import ImageFont
        except ModuleNotFoundError as error:
            raise RuntimeError(
                "El creador de imágenes todavía no está disponible en este entorno. "
                "Falta instalar Pillow."
            ) from error
        elegida = cls.FUENTES.get(str(nombre or "lora").lower(), cls.FUENTES["lora"])
        candidatos = (
            elegida,
            Path("C:/Windows/Fonts/arialbd.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        )
        for ruta in candidatos:
            if ruta.exists():
                fuente = ImageFont.truetype(str(ruta), tamano)
                variacion = {
                    "lora": "Medium",
                    "montserrat": "Medium",
                    "cormorant": "SemiBold",
                }.get(str(nombre or "lora").lower())
                if ruta == elegida and variacion:
                    try:
                        fuente.set_variation_by_name(variacion)
                    except (OSError, ValueError):
                        pass
                return fuente
        return ImageFont.load_default()

    @staticmethod
    def _envolver(draw, texto, fuente, ancho_maximo):
        palabras = str(texto).split()
        lineas, actual = [], ""
        for palabra in palabras:
            prueba = f"{actual} {palabra}".strip()
            if actual and draw.textbbox((0, 0), prueba, font=fuente)[2] > ancho_maximo:
                lineas.append(actual)
                actual = palabra
            else:
                actual = prueba
        if actual:
            lineas.append(actual)
        return lineas or [""]

    def componer(
        self,
        fondo,
        texto,
        referencia,
        color="blanco",
        fuente="lora",
        tamano=52,
        tamano_cita=None,
        posicion="centro",
        incluir_sello=True,
    ):
        Image, ImageDraw, _ImageFont, ImageOps = self._pil()
        fondo = Path(fondo)
        if not fondo.is_file():
            raise ValueError("Seleccione una imagen de fondo.")
        with Image.open(fondo) as original:
            imagen = ImageOps.exif_transpose(original).convert("RGB")
            imagen = ImageOps.fit(imagen, (1080, 1920), method=Image.Resampling.LANCZOS)

        sello_ruta = AppPaths.ASSETS / "icon.png"
        if incluir_sello and sello_ruta.exists():
            with Image.open(sello_ruta) as sello_original:
                sello = ImageOps.contain(
                    sello_original.convert("RGBA"),
                    (132, 132),
                    method=Image.Resampling.LANCZOS,
                )
            lienzo = imagen.convert("RGBA")
            lienzo.alpha_composite(sello, (36, 36))
            imagen = lienzo.convert("RGB")

        draw = ImageDraw.Draw(imagen)
        tamano = max(30, min(86, int(tamano)))
        fuente_texto = self._fuente(tamano, fuente)
        tamano_cita = max(20, min(60, int(tamano_cita or max(25, int(tamano * 0.58)))))
        fuente_ref = self._fuente(tamano_cita, fuente)
        lineas = self._envolver(draw, texto, fuente_texto, 900)
        alto_linea = int(tamano * 1.28)
        alto_texto = len(lineas) * alto_linea
        alto_ref = int(tamano_cita * 1.25)
        alto_bloque = alto_texto + alto_ref + 24
        posiciones = {
            "arriba": 210,
            "centro": max(90, (1920 - alto_bloque) // 2),
            "abajo": max(90, 1920 - alto_bloque - 90),
        }
        y = posiciones.get(str(posicion).lower(), posiciones["centro"])
        relleno = self.COLORES_TEXTO.get(str(color).lower(), self.COLORES_TEXTO["blanco"])
        borde = "#111111" if str(color).lower() in {"blanco", "dorado"} else "#FFFFFF"
        for linea in lineas:
            caja = draw.textbbox((0, 0), linea, font=fuente_texto, stroke_width=2)
            x = (1080 - (caja[2] - caja[0])) // 2
            draw.text((x, y), linea, font=fuente_texto, fill=relleno, stroke_width=2, stroke_fill=borde)
            y += alto_linea
        caja_ref = draw.textbbox((0, 0), referencia, font=fuente_ref, stroke_width=1)
        x_ref = (1080 - (caja_ref[2] - caja_ref[0])) // 2
        draw.text((x_ref, y + 14), referencia, font=fuente_ref, fill=relleno, stroke_width=1, stroke_fill=borde)

        salida = self.salidas / f"versiculo_{int(time.time() * 1000)}.jpg"
        try:
            salida.parent.mkdir(parents=True, exist_ok=True)
            imagen.save(salida, format="JPEG", quality=94, optimize=True)
        except OSError:
            carpeta_temporal = Path(tempfile.gettempdir()) / "codigo_escondido_19"
            carpeta_temporal.mkdir(parents=True, exist_ok=True)
            salida = carpeta_temporal / f"versiculo_{int(time.time() * 1000)}.jpg"
            imagen.save(salida, format="JPEG", quality=94, optimize=True)
        return salida

    def descartar_salida(self, ruta):
        if not ruta:
            return False
        ruta = Path(ruta).resolve()
        permitidas = {
            self.salidas.resolve(),
            (Path(tempfile.gettempdir()) / "codigo_escondido_19").resolve(),
        }
        if ruta.parent not in permitidas:
            return False
        try:
            ruta.unlink(missing_ok=True)
            return True
        except OSError:
            return False
