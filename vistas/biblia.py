# Camino 2 - Biblia visual unificada
# Mantiene la logica del Camino 1 y solo mejora presentacion.

import asyncio
import copy
import json
import re
import unicodedata
import uuid
from pathlib import Path

import flet as ft

from logica.biblia import (
    BIBLIA_ARCHIVO,
    cargar_comentarios,
    cargar_resaltados,
    cargar_temas_notas,
    guardar_comentarios,
    guardar_resaltados,
    guardar_temas_notas,
    verso_id,
)
from services.biblia_service import BibliaService
from services.concordancia_service import ConcordanciaService
from services.contenido_biblia_service import ContenidoBibliaService
from services.archivo_local_service import ArchivoLocalService
from services.exportador_biblia_codificada import ExportadorBibliaCodificada
from services.imagen_versiculo_service import ImagenVersiculoService
from services.palabras_jesus_service import PalabrasJesusService
from ui.clipboard import copiar_al_portapapeles
from ui.compartir import compartir_archivo, descargar_archivo
from ui.qr_biblia import abrir_qr_biblia
from ui.desplazamiento import teclado_flotante
from ui.responsive import Responsive
from ui.voz_biblia import TOMA_CAPITULO, DialogoVozBiblia, servicio_voz_biblia, voz_biblia_disponible
from ui.selector_biblia import (
    GRUPOS_BIBLIA,
    SelectorBibliaCuadricula,
    clave_capitulo,
    clave_versiculo,
    compactar_seleccion_biblica,
    expandir_seleccion_biblica,
    resumen_seleccion_biblica,
)
from ui.tema import (
    PERLA_PANEL,
    SUPERFICIE_PERLADA,
    TEXTO_PRINCIPAL as TEMA_TEXTO_PRINCIPAL,
    TEXTO_SECUNDARIO as TEMA_TEXTO_SECUNDARIO,
    sombra_suave,
)
from ui.teclado import ocultar_teclado


COLOR_BLANCO_BORDE = "Blanco borde"
BORDER_MARRON = "#B97852"
MARRON_ACENTO = "#9A5D43"
MARRON_PERLA = "#F8EEE8"
MARRON_BORDE = "#E8D0C3"
DORADO = "#F4A820"

COLORES_RESALTADO = {
    "Negro": "#16181D",
    "Marron": "#965B3E",
    "Rojo": "#D61F3C",
    "Naranja": "#E86F16",
    "Amarillo": "#F5C400",
    "Verde": "#129447",
    "Azul": "#2457D6",
    "Purpura": "#7E22CE",
    "Gris": "#64748B",
    COLOR_BLANCO_BORDE: "#FFFFFF",
}
COLORES_TEXTO_RESALTADO = {
    "Negro": "#FFFFFF",
    "Marron": "#FFFFFF",
    "Rojo": "#FFFFFF",
    "Azul": "#FFFFFF",
    "Purpura": "#FFFFFF",
    "Gris": "#FFFFFF",
}
ALIAS_COLORES_RESALTADO = {
    "Blanco": COLOR_BLANCO_BORDE,
    "Violeta": "Purpura",
    "violeta": "Purpura",
    "VIOLETA": "Purpura",
    "Púrpura": "Purpura",
}
DIGITO_A_COLOR = {
    1: "Marron",
    2: "Rojo",
    3: "Naranja",
    4: "Amarillo",
    5: "Verde",
    6: "Azul",
    7: "Purpura",
    8: "Gris",
    9: COLOR_BLANCO_BORDE,
}


# ===== ESTILO MODERNO LIMPIO PARA BIBLIA =====
FONDO_BIBLIA_MODERNO = ft.Colors.TRANSPARENT
TARJETA_BLANCA = SUPERFICIE_PERLADA
FONDOS_LECTURA_BIBLIA = {
    "blanco": "#FFFFFF",
    "crema": "#FFF4CF",
    "gris": "#E4E4E4",
    "noche": "#151515",
}
BORDE_SUAVE = MARRON_BORDE
TEXTO_PRINCIPAL = TEMA_TEXTO_PRINCIPAL
TEXTO_SECUNDARIO = TEMA_TEXTO_SECUNDARIO
ROJO_ACCENTO = "#FF2D55"
NARANJA_ACCENTO = "#FF9500"
AZUL_ACCENTO = "#0A84FF"
PURPURA_ACCENTO = MARRON_ACENTO
VERDE_ACCENTO = "#34C759"
GRIS_SUAVE = "#F8F3FA"
CHOCOLATE_LECTURA = "#7B3F00"
SUBTITULO_LECTURA = ft.Colors.BLACK
FUENTE_LECTURA_BIBLIA = "Arial"
OPACIDAD_RESALTADO_LECTURA = 0.52
ESPERA_SELECTOR_COLOR_TEXTO = 1.35
ESPERA_SELECTOR_COLOR_OBJETIVO = 0.05
CARRIL_SCROLL_LECTURA = 16
ULTIMA_LECTURA_ARCHIVO = Path("datos/ultima_lectura_biblia.json")
COLOR_PALABRAS_CORDERO = "#C1121F"
COLOR_ANTIGUO_TESTAMENTO = "#20B455"
COLOR_NUEVO_TESTAMENTO = "#F4D900"
COLOR_BORDE_ARQUITECTURA = "#FF7A22"

ABREVIATURAS_LIBROS = (
    "GN", "EX", "LV", "NM", "DT", "JS", "JUE", "RT", "1S", "2S", "1R", "2R",
    "1CR", "2CR", "ESD", "NEH", "EST", "JOB", "SAL", "PR", "EC", "CNT", "IS",
    "JR", "LM", "EZ", "DN", "OS", "JL", "AM", "ABD", "JON", "MIQ", "NAH", "HAB",
    "SOF", "HAG", "ZAC", "MAL", "MT", "MC", "LC", "JN", "HCH", "RO", "1CO", "2CO",
    "GA", "EF", "FLP", "COL", "1TS", "2TS", "1TI", "2TI", "TIT", "FLM", "HE", "STG",
    "1P", "2P", "1JN", "2JN", "3JN", "JUD", "AP",
)

ABREVIATURAS_CONCORDANCIA = (
    "Gn", "Ex", "Lv", "Nm", "Dt", "Jos", "Jue", "Rt", "1 S", "2 S", "1 R", "2 R",
    "1 Cr", "2 Cr", "Esd", "Neh", "Est", "Job", "Sal", "Pr", "Ec", "Cnt", "Is",
    "Jer", "Lm", "Ez", "Dn", "Os", "Jl", "Am", "Abd", "Jon", "Miq", "Nah", "Hab",
    "Sof", "Hag", "Zac", "Mal", "Mt", "Mc", "Lc", "Jn", "Hch", "Ro", "1 Co", "2 Co",
    "Gl", "Ef", "Flp", "Col", "1 Ts", "2 Ts", "1 Ti", "2 Ti", "Tit", "Flm", "Heb", "Stg",
    "1 P", "2 P", "1 Jn", "2 Jn", "3 Jn", "Jud", "Ap",
)

class BibliaView:
    def __init__(self, page, router):
        self.page = page
        self.router = router
        self.responsive = Responsive(page)

        self.libros = BibliaService.libros()
        self.palabras_jesus_service = PalabrasJesusService()
        self.resaltados = cargar_resaltados()
        self.comentarios = self._normalizar_comentarios_cargados(cargar_comentarios())
        self.temas_notas = self._normalizar_temas_nota(cargar_temas_notas())
        for datos_nota in self.comentarios.values():
            if isinstance(datos_nota, dict):
                self.temas_notas = self._normalizar_temas_nota(
                    self.temas_notas + self._normalizar_temas_nota(datos_nota.get("temas"))
                )
        ultima_lectura = self._cargar_ultima_lectura()
        self.libro_actual = ultima_lectura.get("libro") or (self.libros[0]["nombre"] if self.libros else None)
        self.capitulo_actual = int(ultima_lectura.get("capitulo") or 1)
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self.modo_compartir_multiple = False
        self.versos_compartir = set()
        self.color_actual = "Amarillo"
        self.tamano_fuente_lectura = self._normalizar_tamano_fuente(
            ultima_lectura.get("tamano_fuente")
        )
        self.fondo_lectura = self._normalizar_fondo_lectura(
            ultima_lectura.get("fondo_lectura")
        )
        self.aviso_aceptado = False
        self.modo_vista = "Portada"
        self.testamento_actual = None
        self.grupo_actual = None
        self.concordancia_consulta = ""
        self.concordancia_letra = "A"
        self.objetivo_color = None
        self.objetivo_color_control = None
        self.objetivos_color = set()
        self.seleccion_texto_resaltado = None
        self._firma_seleccion_resaltado = None
        self._version_seleccion_resaltado = 0
        self._version_guardado_resaltados = 0
        self._dialog_color_contextual = None
        self._cache_primer_resaltado = {}
        self._cache_partes_resaltado_palabras = {}
        # Referencias a los textos ya montados: permiten repintar solamente el
        # parrafo afectado, sin reconstruir todo el capitulo o el libro.
        self._controles_texto_lectura = {}
        self._controles_tamano_lectura = {}
        self._rangos_seleccion_lectura = {}
        self._perfil_tamano_biblia = None
        self._version_redimension_biblia = 0
        self._barra_ruta_control = None
        self._riel_lectura_control = None
        self._dialogo_voz_biblia = None
        self._boton_escuchar_capitulo = None
        self._desplazamiento_horizontal_lectura = 0.0
        self._espaciador_final_lectura = ft.Container(height=0)
        self.exportador_biblia_codificada = ExportadorBibliaCodificada()
        # Se inicializa al abrir el creador; evita I/O durante la lectura normal.
        self.imagen_versiculo_service = None
        # Solo se muestra un capítulo por vez. Una Column desplazable mide el
        # contenido completo antes de mover el thumb y evita las estimaciones
        # progresivas de altura de ListView con párrafos variables.
        self.panel_lectura = ft.Column(
            expand=True,
            auto_scroll=False,
            spacing=6,
            scroll_interval=250,
            on_scroll=None,
            scroll=ft.Scrollbar(
                thumb_visibility=True,
                track_visibility=True,
                thickness=9,
                radius=5,
                interactive=True,
                orientation=ft.ScrollbarOrientation.RIGHT,
            ),
        )
        self._controles_versiculos = {}
        self.dropdown_libro = ft.Dropdown(
            label="Libro",
            options=self._opciones_libros(),
            value=self.libro_actual,
            on_select=self.cambiar_libro,
        )
        self.dropdown_capitulo = ft.Dropdown(
            label="Capitulo",
            options=self._opciones_capitulos(),
            value=str(self.capitulo_actual) if self.libro_actual else None,
            on_select=self.cambiar_capitulo,
        )
        self.dropdown_modo = ft.Dropdown(
            label="Vista",
            options=[
                ft.dropdown.Option("Portada"),
                ft.dropdown.Option("Grupos"),
                ft.dropdown.Option("Libros"),
                ft.dropdown.Option("Capitulos"),
                ft.dropdown.Option("Versiculos"),
            ],
            value=self.modo_vista,
            on_select=self.cambiar_modo,
        )
        self._normalizar_ultima_lectura()

    def _solo_lectura(self):
        return False

    def _puede(self, capacidad):
        comprobar = getattr(self.router, "tiene_capacidad", None)
        return bool(comprobar(capacidad)) if callable(comprobar) else True

    def _normalizar_tamano_fuente(self, valor):
        try:
            valor = 16 if valor is None or valor == "" else valor
            return min(44, max(7, int(round(float(valor)))))
        except (TypeError, ValueError):
            return 16

    def _normalizar_fondo_lectura(self, valor):
        clave = str(valor or "crema").strip().lower()
        return clave if clave in FONDOS_LECTURA_BIBLIA else "crema"

    def _fondo_lectura_hex(self):
        if self._es_fondo_nocturno():
            return FONDOS_LECTURA_BIBLIA["noche"]
        return FONDOS_LECTURA_BIBLIA[self._normalizar_fondo_lectura(self.fondo_lectura)]

    def _es_fondo_nocturno(self):
        apariencia = getattr(getattr(self, "router", None), "apariencia", None)
        return getattr(apariencia, "noche", False) or (
            self._normalizar_fondo_lectura(getattr(self, "fondo_lectura", "crema")) == "noche"
        )

    def _color_palabras_cordero_lectura(self):
        return "#FF7B83" if self._es_fondo_nocturno() else COLOR_PALABRAS_CORDERO

    def _fondo_tarjeta_biblia(self, seleccionado=False):
        if self._es_fondo_nocturno():
            return "#44302D" if seleccionado else "#28242A"
        return MARRON_PERLA if seleccionado else ft.Colors.WHITE

    def _color_texto_lectura_base(self):
        return ft.Colors.WHITE if self._es_fondo_nocturno() else ft.Colors.BLACK

    def _color_numero_lectura(self):
        return "#F3C17D" if self._es_fondo_nocturno() else CHOCOLATE_LECTURA

    def establecer_tamano_fuente_lectura(self, valor, guardar=True):
        nuevo_tamano = self._normalizar_tamano_fuente(valor)
        if nuevo_tamano == self.tamano_fuente_lectura:
            return
        self.tamano_fuente_lectura = nuevo_tamano
        if guardar:
            self._guardar_ultima_lectura()
        if self._actualizar_tamano_lectura_visible():
            return
        self._refrescar_lectura_actual()

    def cambiar_tamano_fuente_lectura(self, delta):
        self.establecer_tamano_fuente_lectura(self.tamano_fuente_lectura + delta)

    def _tamano_numero_lectura(self):
        return max(7, int(round(self.tamano_fuente_lectura * 0.85)))

    def _tamano_subtitulo_lectura(self):
        return max(13, self.tamano_fuente_lectura - 2)

    def _alto_linea_lectura(self):
        return 1.58 if self.tamano_fuente_lectura >= 19 else 1.65

    def _refrescar_lectura_actual(self):
        try:
            self._render_lectura()
            self.page.update(
                self.panel_lectura,
                self.dropdown_libro,
                self.dropdown_capitulo,
                self.dropdown_modo,
            )
        except (RuntimeError, AssertionError, AttributeError):
            self.router.refrescar()

    def _refrescar_estructura(self):
        """Reconstruye barra de ruta y contenido solo al cambiar de pantalla."""
        self.router.refrescar()

    def _abrir_dialogo_biblia(self, dialogo):
        """Monta solo el dialogo, sin reenviar toda la pantalla de lectura."""
        try:
            self.page.show_dialog(dialogo)
            return
        except (AttributeError, RuntimeError, AssertionError):
            pass
        self.page.overlay.append(dialogo)
        dialogo.open = True
        self.page.update()

    def _cerrar_dialogo_biblia(self, dialogo):
        dialogo.open = False
        try:
            dialogo.update()
        except (RuntimeError, AssertionError):
            self.page.update()

    def _registrar_control_tamano_lectura(self, control, actualizar):
        self._controles_tamano_lectura[id(control)] = (control, actualizar)

    def _actualizar_tamano_lectura_visible(self):
        """Cambia tipografia en lote sin volver a construir la lectura."""
        if not self._controles_tamano_lectura:
            return False

        controles = []
        try:
            for control, actualizar in self._controles_tamano_lectura.values():
                actualizar()
                controles.append(control)
            self.page.update(*controles)
            return True
        except (RuntimeError, AssertionError, AttributeError):
            return False

    def _cargar_ultima_lectura(self):
        try:
            if ULTIMA_LECTURA_ARCHIVO.exists():
                datos = json.loads(ULTIMA_LECTURA_ARCHIVO.read_text(encoding="utf-8"))
                return datos if isinstance(datos, dict) else {}
        except Exception:
            pass
        return {}

    def _guardar_ultima_lectura(self):
        try:
            ULTIMA_LECTURA_ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
            ULTIMA_LECTURA_ARCHIVO.write_text(
                json.dumps(
                    {
                        "libro": self.libro_actual,
                        "capitulo": self.capitulo_actual,
                        "modo": self.modo_vista,
                        "tamano_fuente": self.tamano_fuente_lectura,
                        "fondo_lectura": getattr(self, "fondo_lectura", "crema"),
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
        except Exception:
            pass

    def _normalizar_ultima_lectura(self):
        if not self.libros:
            return

        nombres = [libro.get("nombre") for libro in self.libros]
        if self.libro_actual not in nombres:
            self.libro_actual = nombres[0]

        libro = self._libro_actual()
        cantidad_capitulos = len(libro.get("capitulos", [])) if libro else 1
        if self.capitulo_actual < 1 or self.capitulo_actual > cantidad_capitulos:
            self.capitulo_actual = 1

        if self.modo_vista not in (
            "Portada", "Grupos", "Libros", "Capitulos", "Versiculos",
            "Concordancia", "Mapas", "Contenido",
        ):
            self.modo_vista = "Portada"

        if hasattr(self, "dropdown_libro"):
            self.dropdown_libro.value = self.libro_actual
        if hasattr(self, "dropdown_capitulo"):
            self.dropdown_capitulo.options = self._opciones_capitulos()
            self.dropdown_capitulo.value = str(self.capitulo_actual)
        if hasattr(self, "dropdown_modo"):
            self.dropdown_modo.value = self.modo_vista

    def _normalizar_texto(self, texto):
        texto = str(texto or "").strip().lower().replace(".", " ")
        texto = unicodedata.normalize("NFD", texto)
        texto = "".join(
            caracter for caracter in texto
            if unicodedata.category(caracter) != "Mn"
        )
        return re.sub(r"\s+", " ", texto).strip()

    def _clave_subtitulo(self, libro, capitulo, indice_bloque):
        return f"SUB|{libro}|{capitulo}|{indice_bloque}"

    def _texto_subtitulo_comentario(self, libro, capitulo, indice_bloque):
        try:
            parrafos = BibliaService.obtener_parrafos(libro, int(capitulo))
            bloque = parrafos[int(indice_bloque)]
            texto = str(bloque.get("texto") or "").strip()
            return texto or "Subtitulo"
        except (IndexError, TypeError, ValueError, AttributeError):
            return "Subtitulo"

    def _referencia_comentario(self, clave):
        if str(clave).startswith("LIBRO|"):
            partes = str(clave).split("|", 1)
            return partes[1] if len(partes) == 2 else "Libro"

        if str(clave).startswith("CAP|"):
            partes = str(clave).split("|", 2)
            return f"{partes[1]} {partes[2]}" if len(partes) == 3 else "Capitulo"

        if str(clave).startswith("SUB|"):
            partes = str(clave).split("|", 3)
            if len(partes) == 4:
                texto = self._texto_subtitulo_comentario(partes[1], partes[2], partes[3])
                return f"{partes[1]} {partes[2]}: {texto}"
            return "Subtitulo"

        libro, capitulo, versiculo = self._desarmar_clave_verso(clave)
        if libro and capitulo and versiculo:
            return f"{libro} {capitulo}:{versiculo}"
        return "Comentario biblico"

    def _guardar_comentarios_biblia(self):
        try:
            guardar_comentarios(self.comentarios)
        except OSError:
            self._snack("No se pudo guardar el comentario.")

    def _guardar_temas_notas(self):
        try:
            self.temas_notas = sorted(
                self._normalizar_temas_nota(self.temas_notas), key=str.casefold
            )
            guardar_temas_notas(self.temas_notas)
        except OSError:
            self._snack("No se pudo guardar la lista de temas.")

    def _refrescar_comentario_visible(self, clave):
        if str(clave).startswith(("LIBRO|", "CAP|", "SUB|")):
            self._refrescar_lectura_actual()
            return
        self._refrescar_lectura_colores({clave})

    def _normalizar_temas_nota(self, temas):
        if isinstance(temas, str):
            temas = temas.split(",")
        temas = temas if isinstance(temas, (list, tuple, set)) else []
        resultado = []
        vistos = set()
        for tema in temas:
            tema = " ".join(str(tema or "").strip().split())
            identificador = tema.casefold()
            if not tema or identificador in vistos:
                continue
            vistos.add(identificador)
            resultado.append(tema)
        return resultado

    def _normalizar_objetivos_nota(self, objetivos):
        objetivos = objetivos if isinstance(objetivos, (list, tuple, set)) else []
        resultado = []
        vistos = set()
        for objetivo in objetivos:
            objetivo = str(objetivo or "").strip()
            if objetivo and objetivo not in vistos:
                vistos.add(objetivo)
                resultado.append(objetivo)
        return resultado

    def _normalizar_comentarios_cargados(self, comentarios):
        """Migra notas antiguas de una referencia a notas con varios destinos."""
        if not isinstance(comentarios, dict):
            return {}
        normalizados = {}
        for clave, datos in comentarios.items():
            if not isinstance(datos, dict):
                continue
            texto = str(datos.get("texto") or "").strip()
            if not texto:
                continue
            objetivos = self._normalizar_objetivos_nota(datos.get("objetivos"))
            if not objetivos and not str(clave).startswith("NOTA|"):
                objetivos = [str(clave)]
            nota_id = str(clave)
            if not nota_id.startswith("NOTA|"):
                nota_id = "NOTA|" + uuid.uuid5(uuid.NAMESPACE_URL, nota_id).hex
            registro = {"texto": texto, "objetivos": objetivos}
            temas = self._normalizar_temas_nota(datos.get("temas"))
            if temas:
                registro["temas"] = temas
            normalizados[nota_id] = registro
        return normalizados

    def _notas_para_objetivo(self, objetivo):
        libro, capitulo, versiculo = self._desarmar_clave_verso(objetivo)
        equivalentes = {str(objetivo)}
        if libro and capitulo and versiculo:
            equivalentes.update({f"LIBRO|{libro}", f"CAP|{libro}|{capitulo}"})
        return [
            (nota_id, datos)
            for nota_id, datos in self.comentarios.items()
            if isinstance(datos, dict)
            and equivalentes.intersection(
                self._normalizar_objetivos_nota(datos.get("objetivos"))
            )
        ]

    def _resumen_objetivos_nota(self, objetivos, limite=3):
        objetivos = self._normalizar_objetivos_nota(objetivos)
        referencias = [self._referencia_comentario(clave) for clave in objetivos[:limite]]
        if len(objetivos) > limite:
            referencias.append(f"+{len(objetivos) - limite} más")
        return ", ".join(referencias) if referencias else "Sin pasajes seleccionados"

    def _guardar_datos_comentario(self, clave, texto, temas=None, objetivos=None):
        texto = str(texto or "").strip()

        if not texto:
            self.comentarios.pop(clave, None)
            return

        anteriores = self.comentarios.get(clave, {})
        anteriores = anteriores if isinstance(anteriores, dict) else {}
        temas_normalizados = self._normalizar_temas_nota(
            anteriores.get("temas") if temas is None else temas
        )
        datos = {"texto": texto}
        if temas_normalizados:
            datos["temas"] = temas_normalizados
        if objetivos is not None:
            datos["objetivos"] = self._normalizar_objetivos_nota(objetivos)
        self.comentarios[clave] = datos

    def dialog_administrar_temas_notas(self, al_cerrar=None):
        """Crea, renombra y elimina los temas usados por las notas."""
        campo_nuevo = ft.TextField(
            label="Nuevo tema",
            hint_text="Ejemplo: Ángeles",
            expand=True,
            on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
        )
        lista = ft.ListView(height=300, spacing=6, padding=2)

        def cerrar(e=None):
            self._cerrar_dialogo_biblia(dialog)
            if callable(al_cerrar):
                al_cerrar()

        def clave_tema(valor):
            return " ".join(str(valor or "").strip().split()).casefold()

        def persistir_comentarios():
            self._guardar_temas_notas()
            self._guardar_comentarios_biblia()

        def renombrar(tema):
            campo = ft.TextField(
                label="Nombre del tema",
                value=tema,
                autofocus=True,
                on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
            )

            def cancelar(e=None):
                self._cerrar_dialogo_biblia(editor)

            def guardar_nombre(e=None):
                nuevo = " ".join(str(campo.value or "").strip().split())
                if not nuevo:
                    self._snack("Escriba un nombre para el tema.")
                    return
                repetido = any(
                    clave_tema(actual) == clave_tema(nuevo) and clave_tema(actual) != clave_tema(tema)
                    for actual in self.temas_notas
                )
                if repetido:
                    self._snack("Ese tema ya existe.")
                    return
                self.temas_notas = [nuevo if actual == tema else actual for actual in self.temas_notas]
                for datos in self.comentarios.values():
                    if not isinstance(datos, dict):
                        continue
                    datos["temas"] = [
                        nuevo if clave_tema(actual) == clave_tema(tema) else actual
                        for actual in self._normalizar_temas_nota(datos.get("temas"))
                    ]
                persistir_comentarios()
                self._cerrar_dialogo_biblia(editor)
                renderizar()

            editor = ft.AlertDialog(
                title=ft.Text("Renombrar tema"),
                content=campo,
                actions=[
                    ft.TextButton("Cancelar", on_click=cancelar),
                    ft.ElevatedButton("Guardar", on_click=guardar_nombre),
                ],
            )
            self._abrir_dialogo_biblia(editor)

        def eliminar(tema):
            self.temas_notas = [
                actual for actual in self.temas_notas
                if clave_tema(actual) != clave_tema(tema)
            ]
            for datos in self.comentarios.values():
                if not isinstance(datos, dict):
                    continue
                restantes = [
                    actual for actual in self._normalizar_temas_nota(datos.get("temas"))
                    if clave_tema(actual) != clave_tema(tema)
                ]
                if restantes:
                    datos["temas"] = restantes
                else:
                    datos.pop("temas", None)
            persistir_comentarios()
            renderizar()

        def renderizar():
            lista.controls.clear()
            if not self.temas_notas:
                lista.controls.append(
                    ft.Container(
                        padding=20,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text(
                            "Todavía no hay temas. Cree el primero arriba.",
                            color=TEXTO_SECUNDARIO,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    )
                )
            for tema in sorted(self.temas_notas, key=str.casefold):
                lista.controls.append(
                    ft.Container(
                        padding=ft.Padding(left=12, top=4, right=4, bottom=4),
                        border=ft.Border.all(1, BORDE_SUAVE),
                        border_radius=10,
                        content=ft.Row(
                            controls=[
                                ft.Text(tema, expand=True, weight=ft.FontWeight.W_500),
                                ft.IconButton(
                                    icon=ft.Icons.EDIT_OUTLINED,
                                    tooltip="Renombrar tema",
                                    on_click=lambda ev, actual=tema: renombrar(actual),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    tooltip="Eliminar tema",
                                    icon_color=ROJO_ACCENTO,
                                    on_click=lambda ev, actual=tema: eliminar(actual),
                                ),
                            ]
                        ),
                    )
                )
            try:
                lista.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass

        def agregar(e=None):
            nuevo = " ".join(str(campo_nuevo.value or "").strip().split())
            if not nuevo:
                self._snack("Escriba el nombre del tema.")
                return
            if any(clave_tema(actual) == clave_tema(nuevo) for actual in self.temas_notas):
                self._snack("Ese tema ya existe.")
                return
            self.temas_notas.append(nuevo)
            self._guardar_temas_notas()
            campo_nuevo.value = ""
            renderizar()
            self.page.update()

        campo_nuevo.on_submit = agregar
        dialog = ft.AlertDialog(
            modal=False,
            title=self._titulo_seccion("Temas de notas", ft.Icons.LABEL_OUTLINE, MARRON_ACENTO),
            content=ft.Container(
                width=360 if self.responsive.is_mobile() else 520,
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    controls=[
                        ft.Row(
                            controls=[
                                campo_nuevo,
                                ft.IconButton(
                                    icon=ft.Icons.ADD,
                                    tooltip="Agregar tema",
                                    on_click=agregar,
                                ),
                            ]
                        ),
                        lista,
                    ],
                ),
            ),
            actions=[ft.TextButton("Cerrar", on_click=cerrar)],
        )
        renderizar()
        self._abrir_dialogo_biblia(dialog)

    def dialog_comentario_biblia(self, clave=None, nota_id=None, objetivos=None):
        objetivos = self._normalizar_objetivos_nota(objetivos)
        if nota_id is None and str(clave or "").startswith("NOTA|"):
            nota_id = str(clave)
        if nota_id is None and not objetivos and clave:
            coincidencias = self._notas_para_objetivo(clave)
            if len(coincidencias) > 1:
                self._dialog_elegir_nota_objetivo(clave, coincidencias)
                return
            if coincidencias:
                nota_id = coincidencias[0][0]
            else:
                objetivos = [clave]
        comentario = self.comentarios.get(nota_id, {}) if nota_id else {}
        comentario = comentario if isinstance(comentario, dict) else {}
        objetivos = self._normalizar_objetivos_nota(
            comentario.get("objetivos") if nota_id else objetivos
        )
        nota_id = nota_id or f"NOTA|{uuid.uuid4().hex}"
        puede_editar = not self._solo_lectura() and self._puede("biblia_marcas")
        ancho_dialogo = 360 if self.responsive.is_mobile() else 500

        campo_texto = ft.TextField(
            label="Comentario",
            value=str(comentario.get("texto") or ""),
            multiline=True,
            min_lines=3,
            max_lines=6,
            read_only=not puede_editar,
            on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
        )
        temas_seleccionados = self._normalizar_temas_nota(comentario.get("temas"))
        selector_tema = ft.Dropdown(
            label="Agregar un tema existente",
            expand=True,
            disabled=not puede_editar or not self.temas_notas,
        )
        temas_visibles = ft.Row(wrap=True, spacing=6, run_spacing=6)

        def refrescar_temas(actualizar=False):
            disponibles = [
                tema for tema in sorted(self.temas_notas, key=str.casefold)
                if tema.casefold() not in {actual.casefold() for actual in temas_seleccionados}
            ]
            selector_tema.options = [ft.dropdown.Option(tema) for tema in disponibles]
            selector_tema.value = None
            selector_tema.disabled = not puede_editar or not disponibles
            temas_visibles.controls = []
            if not temas_seleccionados:
                temas_visibles.controls.append(
                    ft.Text("Sin temas asignados", size=12, color=TEXTO_SECUNDARIO)
                )
            for tema in temas_seleccionados:
                temas_visibles.controls.append(
                    ft.Chip(
                        label=tema,
                        bgcolor=MARRON_PERLA,
                        delete_icon=(ft.Icon(ft.Icons.CLOSE, size=16) if puede_editar else None),
                        delete_icon_tooltip="Quitar tema",
                        on_delete=(
                            lambda ev, actual=tema: quitar_tema(actual)
                            if puede_editar else None
                        ),
                    )
                )
            if actualizar:
                try:
                    selector_tema.update()
                    temas_visibles.update()
                except (RuntimeError, AssertionError, AttributeError):
                    pass

        def agregar_tema(e=None):
            tema = selector_tema.value
            if tema and tema not in temas_seleccionados:
                temas_seleccionados.append(tema)
            refrescar_temas(actualizar=True)

        def quitar_tema(tema):
            temas_seleccionados[:] = [actual for actual in temas_seleccionados if actual != tema]
            refrescar_temas(actualizar=True)

        selector_tema.on_select = agregar_tema
        refrescar_temas()
        def cerrar(e=None):
            self._cerrar_dialogo_biblia(dialog)

        def guardar(e=None):
            texto = str(campo_texto.value or "").strip()
            if not texto:
                self._snack("Escriba el contenido de la nota.")
                return
            self._guardar_datos_comentario(
                nota_id, texto, temas_seleccionados, objetivos=objetivos
            )
            self._guardar_comentarios_biblia()
            cerrar()

        acciones = [ft.TextButton("Cerrar" if not puede_editar else "Cancelar", on_click=cerrar)]
        if puede_editar:
            acciones.append(
                ft.ElevatedButton("Guardar", icon=ft.Icons.SAVE, on_click=guardar)
            )

        dialog = ft.AlertDialog(
            modal=False,
            title=self._titulo_seccion(
                self._resumen_objetivos_nota(objetivos),
                ft.Icons.CHAT_BUBBLE_OUTLINE,
                NARANJA_ACCENTO,
            ),
            content=ft.Container(
                width=ancho_dialogo,
                content=ft.Column(
                    tight=True,
                    spacing=12,
                    controls=[
                        campo_texto,
                        ft.Row(
                            controls=[
                                selector_tema,
                                ft.IconButton(
                                    icon=ft.Icons.SETTINGS_OUTLINED,
                                    tooltip="Administrar temas",
                                    visible=puede_editar,
                                    on_click=lambda ev: (
                                        cerrar(),
                                        self.dialog_administrar_temas_notas(
                                            al_cerrar=lambda: self.dialog_comentario_biblia(
                                                nota_id=nota_id
                                            )
                                        ),
                                    ),
                                ),
                            ]
                        ),
                        temas_visibles,
                    ],
                ),
            ),
            actions=acciones,
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self._abrir_dialogo_biblia(dialog)

    def _dialog_elegir_nota_objetivo(self, objetivo, coincidencias):
        lista = ft.Column(tight=True, spacing=8)
        dialog = None

        def cerrar(e=None):
            self._cerrar_dialogo_biblia(dialog)

        def abrir(nota_id):
            cerrar()
            self.dialog_comentario_biblia(nota_id=nota_id)

        for nota_id, datos in coincidencias:
            lista.controls.append(
                ft.GestureDetector(
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_tap=lambda e, destino=nota_id: abrir(destino),
                    content=ft.Container(
                        padding=10,
                        border=ft.Border.all(1, BORDE_SUAVE),
                        border_radius=10,
                        content=ft.Text(
                            str(datos.get("texto") or ""),
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ),
                )
            )
        dialog = ft.AlertDialog(
            title=ft.Text(self._referencia_comentario(objetivo)),
            content=ft.Container(width=460, content=lista),
            actions=[
                ft.TextButton("Cerrar", on_click=cerrar),
                ft.ElevatedButton(
                    "Nueva nota",
                    icon=ft.Icons.ADD,
                    on_click=lambda e: (
                        cerrar(),
                        self.dialog_comentario_biblia(objetivos=[objetivo]),
                    ),
                ),
            ],
        )
        self._abrir_dialogo_biblia(dialog)

    def _libro_desde_clave_comentario(self, clave):
        partes = str(clave or "").split("|")
        if partes and partes[0] in {"LIBRO", "CAP", "SUB"}:
            return partes[1] if len(partes) > 1 else "Sin libro"
        return partes[0] if len(partes) >= 3 else "Sin libro"

    def dialog_notas_biblia(self, e=None):
        """Lista, organiza y administra todas las notas guardadas."""
        lista = ft.ListView(expand=True, spacing=8, padding=2)
        selector_organizacion = ft.Dropdown(
            label="Organizar notas",
            value="todas",
            width=210,
            options=[
                ft.dropdown.Option("todas", "Todas"),
                ft.dropdown.Option("libros", "Por libro"),
                ft.dropdown.Option("temas", "Por tema"),
            ],
        )

        notas = [
            (clave, datos)
            for clave, datos in self.comentarios.items()
            if isinstance(datos, dict) and str(datos.get("texto") or "").strip()
        ]
        notas.sort(
            key=lambda elemento: self._resumen_objetivos_nota(
                elemento[1].get("objetivos")
            )
        )

        def cerrar(evento=None):
            self._cerrar_dialogo_biblia(dialog)

        def editar(nota_id):
            cerrar()
            self.dialog_comentario_biblia(nota_id=nota_id)

        def ir_al_pasaje(nota_id):
            datos = self.comentarios.get(nota_id, {})
            objetivos = self._normalizar_objetivos_nota(datos.get("objetivos"))
            clave = None
            for objetivo in objetivos:
                if objetivo.startswith("LIBRO|"):
                    clave = f"{objetivo.split('|', 1)[1]}|1|1"
                elif objetivo.startswith("CAP|"):
                    partes = objetivo.split("|", 2)
                    clave = f"{partes[1]}|{partes[2]}|1" if len(partes) == 3 else None
                elif all(self._desarmar_clave_verso(objetivo)):
                    clave = objetivo
                if clave:
                    break
            libro, capitulo, versiculo = self._desarmar_clave_verso(clave)
            if not libro or not capitulo or not versiculo:
                self._snack("Esta nota no corresponde a un versículo exacto.")
                return
            cerrar()
            self.ir_a_verso_clave(clave)

        def solicitar_eliminacion(nota_id):
            datos = self.comentarios.get(nota_id, {})
            objetivos = self._normalizar_objetivos_nota(datos.get("objetivos"))
            cerrar()

            def volver(evento=None):
                self._cerrar_dialogo_biblia(confirmacion)
                self.dialog_notas_biblia()

            def eliminar(evento=None):
                self.comentarios.pop(nota_id, None)
                self._guardar_comentarios_biblia()
                self._cerrar_dialogo_biblia(confirmacion)
                self.dialog_notas_biblia()
                self._snack("Nota eliminada.")

            confirmacion = ft.AlertDialog(
                title=self._titulo_seccion(
                    "Eliminar nota",
                    ft.Icons.DELETE_OUTLINE,
                    ROJO_ACCENTO,
                ),
                content=ft.Text(
                    "¿Eliminar definitivamente esta nota compartida?"
                ),
                actions=[
                    ft.TextButton("Cancelar", on_click=volver),
                    ft.ElevatedButton(
                        "Eliminar",
                        icon=ft.Icons.DELETE_OUTLINE,
                        bgcolor=ROJO_ACCENTO,
                        color=ft.Colors.WHITE,
                        on_click=eliminar,
                    ),
                ],
            )
            self._abrir_dialogo_biblia(confirmacion)

        def tarjeta_nota(nota_id, datos):
            texto = str(datos.get("texto") or "").strip()
            temas = self._normalizar_temas_nota(datos.get("temas"))
            objetivos = self._normalizar_objetivos_nota(datos.get("objetivos"))
            es_versiculo = any(
                clave.startswith(("LIBRO|", "CAP|"))
                or all(self._desarmar_clave_verso(clave))
                for clave in objetivos
            )
            detalles = [
                ft.Text(
                    self._resumen_objetivos_nota(objetivos),
                    weight=ft.FontWeight.BOLD,
                    color=TEXTO_PRINCIPAL,
                ),
                ft.Text(
                    texto,
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    color=TEXTO_SECUNDARIO,
                ),
            ]
            if temas:
                detalles.append(
                    ft.Text(
                        "Temas: " + ", ".join(temas),
                        size=11,
                        color=MARRON_ACENTO,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    )
                )

            # Orden fijo: lectura, edición y borrado. El borrado siempre ocupa
            # la tercera posición de izquierda a derecha.
            acciones = [
                ft.IconButton(
                    icon=ft.Icons.MENU_BOOK_OUTLINED,
                    tooltip="Ir al pasaje" if es_versiculo else "Sin pasaje exacto",
                    disabled=not es_versiculo,
                    on_click=(
                        (lambda ev, destino=nota_id: ir_al_pasaje(destino))
                        if es_versiculo
                        else None
                    ),
                ),
                ft.IconButton(
                    icon=ft.Icons.EDIT_OUTLINED,
                    tooltip="Editar nota",
                    on_click=lambda ev, destino=nota_id: editar(destino),
                ),
                ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    tooltip="Eliminar nota",
                    icon_color=ROJO_ACCENTO,
                    on_click=lambda ev, destino=nota_id: solicitar_eliminacion(destino),
                ),
            ]
            return ft.Container(
                padding=12,
                bgcolor=self._fondo_lectura_hex(),
                border=ft.Border.all(1, BORDE_SUAVE),
                border_radius=12,
                content=ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(expand=True, spacing=4, controls=detalles),
                        ft.Row(tight=True, spacing=0, controls=acciones),
                    ],
                ),
            )

        def encabezado_grupo(texto):
            return ft.Container(
                padding=ft.Padding(left=4, top=10, right=4, bottom=2),
                content=ft.Text(
                    texto,
                    weight=ft.FontWeight.BOLD,
                    color=MARRON_ACENTO,
                ),
            )

        def actualizar_lista(evento=None):
            lista.controls.clear()
            modo = selector_organizacion.value or "todas"
            if not notas:
                lista.controls.append(
                    ft.Container(
                        padding=24,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text(
                            "Todavía no hay notas guardadas.",
                            color=TEXTO_SECUNDARIO,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    )
                )
            elif modo == "todas":
                lista.controls.extend(tarjeta_nota(nota_id, datos) for nota_id, datos in notas)
            else:
                grupos = {}
                for nota_id, datos in notas:
                    if modo == "libros":
                        nombres = sorted(
                            {
                                self._libro_desde_clave_comentario(objetivo)
                                for objetivo in self._normalizar_objetivos_nota(
                                    datos.get("objetivos")
                                )
                            },
                            key=str.casefold,
                        ) or ["Sin libro"]
                    else:
                        nombres = self._normalizar_temas_nota(datos.get("temas")) or ["Sin tema"]
                    for nombre in nombres:
                        grupos.setdefault(nombre, []).append((nota_id, datos))
                for nombre in sorted(grupos, key=str.casefold):
                    lista.controls.append(encabezado_grupo(nombre))
                    lista.controls.extend(
                        tarjeta_nota(nota_id, datos)
                        for nota_id, datos in grupos[nombre]
                    )
            try:
                lista.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass

        selector_organizacion.on_select = actualizar_lista
        actualizar_lista()

        dialog = ft.AlertDialog(
            modal=False,
            title=self._titulo_seccion("Notas de la Biblia", ft.Icons.NOTE_ALT_OUTLINED, MARRON_ACENTO),
            content=ft.Container(
                width=370 if self.responsive.is_mobile() else 650,
                height=430 if self.responsive.is_mobile() else 520,
                content=ft.Column(
                    expand=True,
                    spacing=8,
                    controls=[selector_organizacion, ft.Divider(height=1), lista],
                ),
            ),
            actions=[
                ft.TextButton("Cerrar", on_click=cerrar),
                ft.OutlinedButton(
                    "Temas",
                    icon=ft.Icons.LABEL_OUTLINE,
                    on_click=lambda ev: (
                        cerrar(),
                        self.dialog_administrar_temas_notas(
                            al_cerrar=self.dialog_notas_biblia
                        ),
                    ),
                ),
                ft.ElevatedButton(
                    "Nueva nota",
                    icon=ft.Icons.ADD,
                    on_click=lambda ev: (cerrar(), self.dialog_nueva_nota_biblia()),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self._abrir_dialogo_biblia(dialog)

    def dialog_nueva_nota_biblia(self):
        """Selecciona varios destinos independientes antes de escribir la nota."""
        def continuar(seleccion):
            objetivos = compactar_seleccion_biblica(seleccion)
            if not objetivos:
                self._snack("Seleccione al menos un contenido bíblico.")
                return
            self.dialog_comentario_biblia(objetivos=objetivos)

        SelectorBibliaCuadricula(
            self.page,
            self.libros,
            continuar,
            titulo="Destinos de la nueva nota",
        ).abrir()

    def on_enter(self):
        self.aviso_aceptado = False
        self._limpiar_seleccion_transitoria()

    def on_leave(self):
        self._limpiar_seleccion_transitoria()

    def teclado_capitulos(self, tecla):
        if self.aviso_aceptado and not self.responsive.is_mobile() and self.modo_vista == "Versiculos":
            self.cambiar_capitulo_con_flecha(-1 if tecla in {"arrowleft", "left"} else 1)

    def _limpiar_seleccion_transitoria(self):
        """Descarta marcas pendientes antes de abandonar una lectura."""
        self._version_seleccion_resaltado += 1
        self.seleccion_texto_resaltado = None
        self._firma_seleccion_resaltado = None
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self.objetivo_color = None
        self.objetivo_color_control = None
        self.objetivos_color.clear()
        self.versos_compartir.clear()
        self.modo_compartir_multiple = False

    def _perfil_responsivo_biblia(self):
        ancho = self.responsive.width()
        if ancho < 700:
            return "movil"
        if ancho < 820:
            return "compacto"
        return "amplio"

    def _on_resize(self, e):
        perfil = self._perfil_responsivo_biblia()
        if perfil == self._perfil_tamano_biblia:
            actualizar_barra = getattr(self.router, "_actualizar_barra_inferior", None)
            if callable(actualizar_barra):
                actualizar_barra()
            return

        # Durante el arrastre de la ventana se reciben muchos eventos. Solo la
        # ultima medida que se estabiliza reconstruye el marco responsivo.
        self._perfil_tamano_biblia = perfil
        self._version_redimension_biblia += 1
        version = self._version_redimension_biblia
        try:
            self.page.run_task(self._refrescar_despues_de_redimensionar, version)
        except (RuntimeError, AssertionError, AttributeError):
            self.router.refrescar()

    async def _refrescar_despues_de_redimensionar(self, version):
        await asyncio.sleep(0.18)
        if version != self._version_redimension_biblia:
            return
        self.router.refrescar()

    def obtener_vista(self):
        self.page.on_resize = self._on_resize
        self._perfil_tamano_biblia = self._perfil_responsivo_biblia()
        self._preparar_snack_biblia()

        if not self.aviso_aceptado:
            return self._aviso_inicial()

        self._render_lectura()

        contenido = ft.Column(
            expand=True,
            spacing=6,
            controls=[self._contenido()],
        )
        return ft.Container(
            expand=True,
            padding=self._padding(),
            bgcolor=self._fondo_lectura_hex(),
            content=contenido,
        )

    def _aviso_inicial(self):
        return ft.Container(
            expand=True,
            padding=self._padding(),
            bgcolor=FONDO_BIBLIA_MODERNO,
            alignment=ft.Alignment(0, 0),
            content=self._tarjeta_moderna(
                width=560,
                padding=28,
                content=ft.Column(
                    tight=True,
                    spacing=18,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=72,
                            height=72,
                            border_radius=24,
                            bgcolor=ft.Colors.with_opacity(0.10, DORADO),
                            alignment=ft.Alignment(0, 0),
                            content=ft.Stack(
                                width=48,
                                height=48,
                                alignment=ft.Alignment(0, 0),
                                controls=[
                                    ft.Icon(ft.Icons.BOOK, size=46, color=MARRON_ACENTO),
                                    ft.Container(
                                        left=16,
                                        top=15,
                                        width=18,
                                        alignment=ft.Alignment(0, 0),
                                        content=ft.Text(
                                            "19",
                                            size=11,
                                            weight=ft.FontWeight.BOLD,
                                            color=DORADO,
                                            text_align=ft.TextAlign.CENTER,
                                        ),
                                    ),
                                ],
                            ),
                        ),
                        ft.Text(
                            "Antes de entrar a la Biblia pida permiso y entendimiento a Nuestro Señor Todopoderoso",
                            size=20 if not self.responsive.is_mobile() else 17,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                            color=TEXTO_PRINCIPAL,
                        ),
                        ft.ElevatedButton(
                            "Aceptar",
                            icon=ft.Icons.CHECK,
                            height=44,
                            bgcolor=PURPURA_ACCENTO,
                            color=ft.Colors.WHITE,
                            on_click=self.aceptar_aviso,
                        ),
                    ],
                ),
            ),
        )

    def aceptar_aviso(self, e=None):
        self.aviso_aceptado = True
        self.modo_vista = "Portada"
        self.testamento_actual = None
        self.grupo_actual = None
        self.router.refrescar()

    def _padding(self):
        if self.responsive.is_mobile():
            return 4
        if self.responsive.is_tablet():
            return 6
        return 6

    def _tarjeta_moderna(
        self,
        content,
        padding=20,
        expand=False,
        height=None,
        width=None,
        bgcolor=None,
    ):
        return ft.Container(
            expand=expand,
            height=height,
            width=width,
            padding=padding,
            bgcolor=bgcolor or TARJETA_BLANCA,
            border=ft.Border.all(1, BORDE_SUAVE),
            border_radius=18,
            shadow=sombra_suave(0.055, 18, 0, 6),
            content=content,
        )

    def _titulo_seccion(self, texto, icono=None, color=ROJO_ACCENTO):
        controles = []
        if icono:
            controles.append(
                ft.Container(
                    width=34,
                    height=34,
                    border_radius=10,
                    bgcolor=ft.Colors.with_opacity(0.10, color),
                    alignment=ft.Alignment(0, 0),
                    content=ft.Icon(icono, size=18, color=color),
                )
            )
        controles.append(
            ft.Text(texto, size=18, weight=ft.FontWeight.BOLD, color=TEXTO_PRINCIPAL)
        )
        return ft.Row(
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=controles,
        )


    def _color_testamento(self, testamento=None):
        return COLOR_ANTIGUO_TESTAMENTO if (testamento or self.testamento_actual) == "antiguo" else COLOR_NUEVO_TESTAMENTO

    def _icono_testamento(self, testamento, on_click, compacto=False):
        lado = 40 if compacto else 46
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=on_click,
            content=ft.Container(
                width=lado,
                height=lado,
                padding=4,
                border_radius=10,
                bgcolor=self._fondo_tarjeta_biblia(True),
                content=ft.Image(
                    src="icono_tora.png" if testamento == "antiguo" else "icono_biblia.png",
                    fit=ft.BoxFit.CONTAIN,
                ),
            ),
        )

    def _boton_ruta(self, texto, on_click, activo=False, color=None):
        color = color or self._color_testamento()
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=on_click,
            content=ft.Container(
                width=max(46, min(92, len(str(texto)) * 9 + 24)),
                height=32,
                padding=ft.Padding(left=11, top=0, right=11, bottom=0),
                alignment=ft.Alignment(0, 0),
                bgcolor=ft.Colors.with_opacity(0.28, color) if activo else self._fondo_tarjeta_biblia(),
                border=ft.Border.all(2 if activo else 1, color),
                border_radius=6,
                content=ft.Text(texto, size=11, weight=ft.FontWeight.BOLD, color=self._color_texto_lectura_base()),
            ),
        )

    def _boton_ruta_movil(self, texto, on_click, activo=False):
        color = self._color_testamento()
        texto = str(texto)
        # El ancho acotado mantiene visibles las flechas del capítulo aun si
        # se agregan abreviaturas más largas en el futuro.
        ancho = max(30, min(42, len(texto) * 7 + 12))
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=on_click,
            content=ft.Container(
                width=ancho,
                height=34,
                padding=ft.Padding(left=5, top=0, right=5, bottom=0),
                alignment=ft.Alignment(0, 0),
                bgcolor=self._fondo_tarjeta_biblia(True) if activo else self._fondo_lectura_hex(),
                border=ft.Border.all(2 if activo else 1, color),
                border_radius=6,
                content=ft.Text(
                    texto,
                    size=10,
                    weight=ft.FontWeight.BOLD,
                    color=self._color_texto_lectura_base(),
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    text_align=ft.TextAlign.CENTER,
                ),
            ),
        )

    def _boton_inicio_barra_biblia(self, padding_derecho=0):
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            tooltip="Ir al inicio de Santa Biblia",
            on_tap=lambda e: self.ir_inicio_biblia(),
            content=ft.Container(
                width=34 + padding_derecho,
                height=42,
                padding=ft.Padding(left=0, top=0, right=padding_derecho, bottom=0),
                alignment=ft.Alignment(0, 0),
                content=ft.Icon(
                    ft.Icons.HOME_OUTLINED,
                    size=23,
                    color=COLOR_BORDE_ARQUITECTURA,
                ),
            ),
        )

    def _boton_descarga_texto_literal(self, compacto=False):
        lado = 34 if compacto else 40
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            tooltip="Descargar texto literal de la Biblia",
            on_tap=self.dialog_descargar_texto_literal,
            content=ft.Container(
                width=lado,
                height=lado,
                border_radius=lado / 2,
                alignment=ft.Alignment(0, 0),
                bgcolor=ft.Colors.with_opacity(0.14, MARRON_ACENTO),
                border=ft.Border.all(1, MARRON_ACENTO),
                content=ft.Icon(
                    ft.Icons.DOWNLOAD_ROUNDED,
                    size=20 if compacto else 23,
                    color=MARRON_ACENTO,
                ),
            ),
        )

    def _barra_funcion_biblia(self):
        """Barra común de Inicio, Concordancia, Mapas y Contenido."""
        nombres = {
            "Portada": "SANTA BIBLIA",
            "Concordancia": "CONCORDANCIA",
            "Mapas": "MAPAS",
            "Contenido": "CONTENIDO",
        }
        nombre = nombres.get(self.modo_vista, "SANTA BIBLIA")
        volver_inicio = self._boton_inicio_barra_biblia()
        return ft.Container(
            padding=ft.Padding(left=5, top=4, right=5, bottom=4),
            bgcolor=self._fondo_lectura_hex(),
            border=ft.Border.all(2, COLOR_BORDE_ARQUITECTURA),
            border_radius=10,
            content=ft.Row(
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    *(
                        [self._boton_descarga_texto_literal(compacto=True)]
                        if self.modo_vista == "Portada"
                        else []
                    ),
                    volver_inicio,
                    ft.Container(
                        expand=True,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text(
                            nombre,
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=MARRON_ACENTO,
                            text_align=ft.TextAlign.CENTER,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ),
                    self._icono_testamento(
                        "antiguo",
                        lambda e: self.seleccionar_testamento("antiguo"),
                    ),
                    self._icono_testamento(
                        "nuevo",
                        lambda e: self.seleccionar_testamento("nuevo"),
                    ),
                ],
            ),
        )

    def _barra_ruta_movil(self):
        """Ruta fija y compacta inspirada en el croquis móvil."""
        if self.modo_vista in {"Portada", "Concordancia", "Mapas", "Contenido"}:
            return self._barra_funcion_biblia()
        if not self.testamento_actual:
            return self._barra_funcion_biblia()

        es_antiguo = self.testamento_actual == "antiguo"
        testamento_actual = "antiguo" if es_antiguo else "nuevo"
        testamento_alternativo = "nuevo" if es_antiguo else "antiguo"
        icono_actual = self._icono_testamento(
            testamento_actual,
            lambda e: self.seleccionar_testamento(testamento_actual),
            compacto=True,
        )
        icono_alternativo = self._icono_testamento(
            testamento_alternativo,
            lambda e: self.seleccionar_testamento(testamento_alternativo),
            compacto=True,
        )

        if self.modo_vista == "Grupos":
            volver_inicio = self._boton_inicio_barra_biblia(padding_derecho=8)
            contenido_barra = ft.Row(
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(expand=True, content=volver_inicio),
                    icono_actual,
                    icono_alternativo,
                ],
            )
            return ft.Container(
                padding=ft.Padding(left=5, top=4, right=5, bottom=4),
                bgcolor=self._fondo_lectura_hex(),
                border=ft.Border.all(2, COLOR_BORDE_ARQUITECTURA),
                border_radius=10,
                content=contenido_barra,
            )

        ruta_central = []
        if self.grupo_actual:
            ruta_central.append(
                self._boton_ruta_movil(
                    self.grupo_actual,
                    lambda e, grupo=self.grupo_actual: self.seleccionar_grupo(grupo),
                    activo=self.modo_vista == "Libros",
                )
            )
        if self.libro_actual and self.modo_vista in ("Capitulos", "Versiculos"):
            ruta_central.append(
                self._boton_ruta_movil(
                    self._abreviatura_libro(),
                    lambda e: self.volver_a_capitulos(),
                    activo=self.modo_vista == "Capitulos",
                )
            )
        if self.modo_vista == "Versiculos":
            ruta_central.extend(
                [
                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_LEFT,
                        icon_size=20,
                        tooltip="Capítulo anterior",
                        width=24,
                        height=34,
                        padding=0,
                        disabled=self.capitulo_actual <= 1,
                        on_click=lambda e: self.cambiar_capitulo_con_flecha(-1),
                    ),
                    self._boton_ruta_movil(
                        f"C{self.capitulo_actual}",
                        lambda e: None,
                        activo=True,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_RIGHT,
                        icon_size=20,
                        tooltip="Capítulo siguiente",
                        width=24,
                        height=34,
                        padding=0,
                        disabled=self.capitulo_actual >= self._cantidad_capitulos_actual(),
                        on_click=lambda e: self.cambiar_capitulo_con_flecha(1),
                    ),
                ]
            )
        return ft.Container(
            padding=ft.Padding(left=3, top=4, right=3, bottom=4),
            bgcolor=self._fondo_lectura_hex(),
            border=ft.Border.all(2, COLOR_BORDE_ARQUITECTURA),
            border_radius=10,
            content=ft.Row(
                spacing=3,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self._boton_inicio_barra_biblia(padding_derecho=2),
                    icono_actual,
                    ft.Container(
                        expand=True,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Row(
                            tight=True,
                            spacing=2,
                            alignment=ft.MainAxisAlignment.CENTER,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=ruta_central,
                        ),
                    ),
                    icono_alternativo,
                ],
            ),
        )

    def _abreviatura_libro(self, nombre=None):
        nombre = nombre or self.libro_actual
        for indice, libro in enumerate(self.libros):
            if libro.get("nombre") == nombre and indice < len(ABREVIATURAS_LIBROS):
                return ABREVIATURAS_LIBROS[indice]
        return str(nombre or "")[:3].upper()

    def _ubicar_libro_en_arquitectura(self, nombre):
        indice_libro = next(
            (indice for indice, libro in enumerate(self.libros) if libro.get("nombre") == nombre),
            None,
        )
        if indice_libro is None:
            return
        for testamento, grupos in GRUPOS_BIBLIA.items():
            for codigo, _titulo, _subtitulo, indices in grupos:
                if indice_libro in indices:
                    self.testamento_actual = testamento
                    self.grupo_actual = codigo
                    return

    def _barra_ruta(self):
        if self.modo_vista in {"Portada", "Concordancia", "Mapas", "Contenido"}:
            return self._barra_funcion_biblia()
        if not self.testamento_actual:
            return self._barra_funcion_biblia()

        es_antiguo = self.testamento_actual == "antiguo"
        titulo = "ANTIGUO TESTAMENTO" if es_antiguo else "NUEVO TESTAMENTO"
        grupos = GRUPOS_BIBLIA[self.testamento_actual]

        grupo_identidad = ft.Row(
            tight=True,
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                self._icono_testamento(
                    "antiguo" if es_antiguo else "nuevo",
                    lambda e: self.seleccionar_testamento(
                        "antiguo" if es_antiguo else "nuevo"
                    ),
                ),
                ft.Text(
                    titulo,
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=self._color_testamento(),
                    max_lines=1,
                ),
            ],
        )
        grupo_secciones = ft.Row(
            tight=True,
            spacing=5,
            controls=[
                self._boton_ruta(
                    codigo,
                    lambda e, c=codigo: self.seleccionar_grupo(c),
                    activo=codigo == self.grupo_actual,
                )
                for codigo, _titulo, _subtitulo, _indices in grupos
            ],
        )

        niveles = [grupo_identidad, grupo_secciones]
        if self.responsive.width() >= 820:
            niveles.insert(
                0,
                self._boton_ruta(
                    "‹ INICIO",
                    lambda e: self.ir_inicio_biblia(),
                    color=COLOR_BORDE_ARQUITECTURA,
                ),
            )
        if self.modo_vista in ("Capitulos", "Versiculos") and self.libro_actual:
            niveles.append(
                ft.Row(
                    tight=True,
                    controls=[
                        self._boton_ruta(
                            self._abreviatura_libro(),
                            lambda e: self.volver_a_capitulos(),
                            activo=self.modo_vista == "Capitulos",
                        )
                    ],
                )
            )

        if self.modo_vista == "Versiculos":
            niveles.append(
                ft.Row(
                    tight=True,
                    spacing=3,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.CHEVRON_LEFT,
                            tooltip="Capítulo anterior",
                            width=34,
                            height=34,
                            disabled=self.capitulo_actual <= 1,
                            on_click=lambda e: self.cambiar_capitulo_con_flecha(-1),
                        ),
                        self._boton_ruta(
                            f"C{self.capitulo_actual}",
                            lambda e: None,
                            activo=True,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.CHEVRON_RIGHT,
                            tooltip="Capítulo siguiente",
                            width=34,
                            height=34,
                            disabled=self.capitulo_actual >= self._cantidad_capitulos_actual(),
                            on_click=lambda e: self.cambiar_capitulo_con_flecha(1),
                        ),
                    ],
                )
            )

        ruta_adaptable = ft.Row(
            expand=True,
            wrap=True,
            spacing=20,
            run_spacing=5,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=niveles,
        )
        icono_alternativo = self._icono_testamento(
            "nuevo" if es_antiguo else "antiguo",
            lambda e: self.seleccionar_testamento(
                "nuevo" if es_antiguo else "antiguo"
            ),
        )
        if self.responsive.width() < 820:
            # En móvil cada icono de testamento tiene una zona propia. Las
            # rutas se colocan debajo y nunca pueden crecer bajo el icono.
            identidad_movil = ft.Row(
                expand=True,
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self._icono_testamento(
                        "antiguo" if es_antiguo else "nuevo",
                        lambda e: self.seleccionar_testamento(
                            "antiguo" if es_antiguo else "nuevo"
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        content=ft.Text(
                            titulo,
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=self._color_testamento(),
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ),
                ],
            )
            return ft.Container(
                padding=ft.Padding(left=8, top=6, right=8, bottom=6),
                bgcolor=self._fondo_lectura_hex(),
                border=ft.Border.all(2, COLOR_BORDE_ARQUITECTURA),
                border_radius=10,
                content=ft.Column(
                    tight=True,
                    spacing=7,
                    controls=[
                        ft.Row(
                            spacing=8,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                identidad_movil,
                                ft.Container(width=46, content=icono_alternativo),
                            ],
                        ),
                        ft.Row(
                            wrap=True,
                            spacing=12,
                            run_spacing=5,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=niveles[1:],
                        ),
                    ],
                ),
            )
        return ft.Container(
            padding=ft.Padding(
                left=8,
                top=6,
                right=8,
                bottom=6,
            ),
            bgcolor=self._fondo_lectura_hex(),
            border=ft.Border.all(2, COLOR_BORDE_ARQUITECTURA),
            border_radius=10,
            content=ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ruta_adaptable,
                    icono_alternativo,
                ],
            ),
        )


    def _contenido(self):
        lectura = self._panel_lectura()

        try:
            self.panel_lectura.controls.remove(self._espaciador_final_lectura)
        except ValueError:
            pass
        if self.responsive.width() < 820:
            # Herramientas solo acompaña la lectura del capítulo. En las demás
            # vistas se reserva únicamente el alto del menú lateral.
            self._espaciador_final_lectura.height = (
                132 if self.modo_vista == "Versiculos" and not getattr(
                    self.router, "usa_barra_superior", False
                ) else 74
            )
            if self._espaciador_final_lectura.height:
                self.panel_lectura.controls.append(self._espaciador_final_lectura)

        if self.modo_vista == "Portada":
            self.panel_lectura.on_scroll = None
            self._barra_ruta_control = (
                self._barra_ruta_movil()
                if self.responsive.width() < 820
                else self._barra_ruta()
            )
            area_portada = ft.Container(expand=True, content=lectura)
            if self.responsive.width() < 820:
                area_portada = self._area_lectura_movil(lectura)
            return ft.Column(
                expand=True,
                spacing=6,
                controls=[
                    self._barra_ruta_control,
                    area_portada,
                ],
            )

        if self.responsive.width() < 820:
            self.panel_lectura.on_scroll = None
            self._barra_ruta_control = self._barra_ruta_movil()
            area_lectura = self._area_lectura_movil(lectura)
            return ft.Column(
                expand=True,
                spacing=6,
                controls=[self._barra_ruta_control, area_lectura],
            )

        self.panel_lectura.on_scroll = None
        controles_escritorio = [ft.Container(expand=True, content=lectura)]
        if self.modo_vista == "Versiculos":
            controles_escritorio.append(self._riel_lateral_resaltado())
        return ft.Column(
            expand=True,
            spacing=8,
            controls=[
                self._barra_ruta(),
                ft.Row(
                    expand=True,
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=controles_escritorio,
                ),
            ],
        )

    def _area_lectura_movil(self, lectura):
        area_lectura = ft.Container(expand=True, content=lectura)
        if self.responsive.is_mobile() and self.modo_vista == "Versiculos":
            area_lectura = ft.GestureDetector(
                expand=True,
                drag_interval=16,
                on_horizontal_drag_start=self._iniciar_deslizamiento_capitulo,
                on_horizontal_drag_update=self._actualizar_deslizamiento_capitulo,
                on_horizontal_drag_end=self._finalizar_deslizamiento_capitulo,
                on_horizontal_drag_cancel=self._cancelar_deslizamiento_capitulo,
                content=area_lectura,
            )
        self._riel_lectura_control = ft.Container(
            left=0,
            bottom=8,
            width=54,
            visible=True,
            padding=ft.Padding(left=1, top=0, right=1, bottom=0),
            content=self._barra_compacta_lectura(),
        )
        return ft.Stack(
            expand=True,
            controls=[
                area_lectura,
                self._riel_lectura_control,
            ],
        )

    def _iniciar_deslizamiento_capitulo(self, e=None):
        self._desplazamiento_horizontal_lectura = 0.0

    def _actualizar_deslizamiento_capitulo(self, e):
        delta = getattr(e, "primary_delta", None)
        if delta is None:
            delta_local = getattr(e, "local_delta", None)
            delta = getattr(delta_local, "x", 0) if delta_local is not None else 0
        self._desplazamiento_horizontal_lectura += float(delta or 0)

    def _cancelar_deslizamiento_capitulo(self, e=None):
        self._desplazamiento_horizontal_lectura = 0.0

    def _finalizar_deslizamiento_capitulo(self, e):
        desplazamiento = self._desplazamiento_horizontal_lectura
        velocidad = float(getattr(e, "primary_velocity", 0) or 0)
        self._desplazamiento_horizontal_lectura = 0.0
        if self.modo_vista != "Versiculos":
            return
        if abs(desplazamiento) < 70 and abs(velocidad) < 500:
            return
        direccion = desplazamiento if abs(desplazamiento) >= 70 else velocidad
        self.cambiar_capitulo_con_flecha(1 if direccion < 0 else -1)

    def _barra_compacta_lectura(self):
        botones = [] if getattr(self.router, "usa_barra_superior", False) else [
            self._boton_lateral(
                ft.Icons.MENU,
                "Abrir menú lateral",
                lambda e: self.router.alternar_menu_lateral(e),
            ),
        ]
        if self.modo_vista == "Versiculos":
            botones.insert(0, self._menu_herramientas_biblia())
        if self.responsive.width() < 820:
            return ft.Column(
                tight=True,
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=52,
                        height=52,
                        alignment=ft.Alignment(0, 0),
                        bgcolor=self._fondo_tarjeta_biblia(),
                        border=ft.Border.all(1, BORDE_SUAVE),
                        border_radius=10,
                        content=boton,
                    )
                    for boton in botones
                ],
            )
        return ft.Container(
            padding=ft.Padding(left=6, top=4, right=6, bottom=4),
            bgcolor=ft.Colors.with_opacity(0.82, self._fondo_tarjeta_biblia()),
            border=ft.Border.all(1, BORDE_SUAVE),
            border_radius=12,
            content=ft.Row(wrap=True, spacing=2, run_spacing=2, controls=botones),
        )

    def dialog_tamano_fuente_lectura(self, e=None):
        valor_actual = ft.Text(
            str(self.tamano_fuente_lectura),
            size=20,
            weight=ft.FontWeight.BOLD,
            color=MARRON_ACENTO,
            text_align=ft.TextAlign.CENTER,
        )
        muestra = ft.Text(
            "Texto de lectura",
            size=self.tamano_fuente_lectura,
            font_family=FUENTE_LECTURA_BIBLIA,
            color=self._color_texto_lectura_base(),
            text_align=ft.TextAlign.CENTER,
        )
        muestra_fondo = ft.Container(
            height=150,
            padding=14,
            alignment=ft.Alignment(0, 0),
            bgcolor=self._fondo_lectura_hex(),
            border_radius=12,
            content=muestra,
        )
        muestras_fondo = {}

        def actualizar_muestras_fondo():
            for clave, control in muestras_fondo.items():
                seleccionado = clave == self.fondo_lectura
                control.border = ft.Border.all(
                    3 if seleccionado else 1,
                    MARRON_ACENTO if seleccionado else BORDE_SUAVE,
                )
                icono = (
                    ft.Icons.CHECK
                    if seleccionado
                    else ft.Icons.DARK_MODE_OUTLINED
                    if clave == "noche"
                    else None
                )
                control.content = (
                    ft.Icon(
                        icono,
                        color=ft.Colors.WHITE if clave == "noche" else MARRON_ACENTO,
                        size=25,
                    )
                    if icono
                    else None
                )

        def seleccionar_fondo(clave):
            def seleccionar(evento=None):
                self.fondo_lectura = self._normalizar_fondo_lectura(clave)
                muestra_fondo.bgcolor = self._fondo_lectura_hex()
                muestra.color = self._color_texto_lectura_base()
                actualizar_muestras_fondo()
                self._guardar_ultima_lectura()
                try:
                    self.page.update(muestra_fondo, *muestras_fondo.values())
                except (RuntimeError, AssertionError, AttributeError):
                    pass
            return seleccionar

        for clave, color in FONDOS_LECTURA_BIBLIA.items():
            muestras_fondo[clave] = ft.Container(
                expand=True,
                height=58,
                alignment=ft.Alignment(0, 0),
                bgcolor=color,
                border_radius=24,
                ink=True,
                on_click=seleccionar_fondo(clave),
            )
        actualizar_muestras_fondo()

        def cambiar(evento):
            valor = self._normalizar_tamano_fuente(evento.control.value)
            self.establecer_tamano_fuente_lectura(valor, guardar=False)
            valor_actual.value = str(valor)
            muestra.size = valor
            try:
                self.page.update(valor_actual, muestra)
            except (RuntimeError, AssertionError, AttributeError):
                pass

        def guardar(evento=None):
            self._guardar_ultima_lectura()

        def cerrar(evento=None):
            guardar()
            self._cerrar_dialogo_biblia(dialog)
            self.router.refrescar()

        barra = ft.Slider(
            min=7,
            max=44,
            divisions=37,
            value=self.tamano_fuente_lectura,
            label="{value}",
            active_color=MARRON_ACENTO,
            thumb_color=DORADO,
            mouse_cursor=ft.MouseCursor.CLICK,
            on_change=cambiar,
            on_change_end=guardar,
        )
        dialog = ft.AlertDialog(
            modal=False,
            title=self._titulo_seccion(
                "Tamaño de letra",
                ft.Icons.TEXT_FIELDS,
                MARRON_ACENTO,
            ),
            content=ft.Container(
                width=340 if self.responsive.is_mobile() else 470,
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        muestra_fondo,
                        ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text("Aa⁻", size=20, color=TEXTO_SECUNDARIO),
                                ft.Container(expand=True, content=barra),
                                ft.Text("Aa⁺", size=20, color=TEXTO_SECUNDARIO),
                            ],
                        ),
                        valor_actual,
                        ft.Divider(height=1, color=BORDE_SUAVE),
                        ft.Row(
                            spacing=10,
                            controls=list(muestras_fondo.values()),
                        ),
                    ],
                ),
            ),
            actions=[ft.TextButton("Cerrar", on_click=cerrar)],
        )
        self._abrir_dialogo_biblia(dialog)

    async def _abrir_voz_biblia(self, e=None, verso=None):
        if not voz_biblia_disponible(self.page) or (not verso and self.modo_vista != "Versiculos"):
            return
        if self._dialogo_voz_biblia and self._dialogo_voz_biblia.dialogo in self.page.overlay:
            return
        if verso:
            libro, capitulo, inicial = self._desarmar_clave_verso(verso)
        else:
            libro, capitulo, inicial = self.libro_actual, self.capitulo_actual, None
        numero_libro = next((i for i, item in enumerate(self.libros, 1) if item["nombre"] == libro), None)
        versos = BibliaService.obtener_capitulo(libro, capitulo) if numero_libro and capitulo else []
        if not versos:
            return
        try:
            servicio = servicio_voz_biblia(self.page)
            self._dialogo_voz_biblia = DialogoVozBiblia(
                self.page, servicio, numero_libro, libro, capitulo, versos, inicial,
                al_cambiar_toma_capitulo=lambda disponible: self._actualizar_audio_capitulo(
                    libro, capitulo, disponible, cambio=True,
                ),
            )
            await self._dialogo_voz_biblia.abrir()
        except Exception as error:
            self._snack(f"No se pudo abrir Mi voz: {error}")

    async def _reproducir_toma_lectura(self, libro, numero_libro, capitulo, toma):
        try:
            await servicio_voz_biblia(self.page).ejecutar(
                "reproducir", libro=numero_libro, capitulo=capitulo,
                versiculos=[toma], referencia=f"{libro} {capitulo}",
            )
        except Exception as error:
            self._snack(f"No se pudo reproducir el audio: {error}")

    def _actualizar_audio_capitulo(self, libro, capitulo, disponible, *, cambio=False):
        boton = self._boton_escuchar_capitulo
        if boton is None or boton.data["ubicacion"] != (libro, capitulo):
            return
        boton.data["cambio"] = boton.data["cambio"] or cambio
        boton.disabled = not disponible
        boton.tooltip = "Escuchar capítulo completo" if disponible else "Capítulo sin grabar"
        try:
            boton.update()
        except RuntimeError:
            # Si aún no se montó, el estado se enviará con el primer dibujo.
            pass

    def _crear_boton_escuchar_capitulo(self, libro, capitulo):
        numero_libro = next((i for i, item in enumerate(self.libros, 1) if item["nombre"] == libro), None)

        async def escuchar(e):
            if not boton.disabled:
                await self._reproducir_toma_lectura(libro, numero_libro, capitulo, TOMA_CAPITULO)

        async def consultar():
            try:
                tomas = await asyncio.wait_for(servicio_voz_biblia(self.page).ejecutar(
                    "listar", libro=numero_libro, capitulo=capitulo,
                ), timeout=8)
            except Exception:
                return
            if self._boton_escuchar_capitulo is boton and not boton.data["cambio"]:
                self._actualizar_audio_capitulo(libro, capitulo, TOMA_CAPITULO in (tomas or ()))

        boton = self._boton_lateral(ft.Icons.PLAY_ARROW, "Capítulo sin grabar", escuchar)
        boton.disabled = True
        boton.data = {"ubicacion": (libro, capitulo), "cambio": False}
        self._boton_escuchar_capitulo = boton
        if numero_libro:
            self.page.run_task(consultar)
        return boton

    async def _detener_voz_lectura(self, e):
        try:
            await servicio_voz_biblia(self.page).ejecutar("detener")
        except Exception as error:
            self._snack(f"No se pudo detener el audio: {error}")

    def _menu_herramientas_biblia(self):
        opciones = [
            ft.PopupMenuItem(
                "Vistas", icon=ft.Icons.VISIBILITY_OUTLINED,
                on_click=lambda e: self.router.abrir_vistas(e),
            ),
            ft.PopupMenuItem(
                f"Tamaño y fondo ({self.tamano_fuente_lectura})",
                icon=ft.Icons.TEXT_FIELDS,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_click=self.dialog_tamano_fuente_lectura,
            ),
            ft.PopupMenuItem(
                "QR", icon=ft.Icons.QR_CODE,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_click=lambda e: abrir_qr_biblia(self),
            ),
            ft.PopupMenuItem(
                "Codificar secciones en números",
                icon=ft.Icons.PIN,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_click=lambda e: self.dialog_exportar_biblia_codificada(),
            ),
        ]
        if self.modo_vista == "Versiculos" and voz_biblia_disponible(self.page):
            opciones[0:0] = [
                ft.PopupMenuItem("Grabar", icon=ft.Icons.MIC, on_click=self._abrir_voz_biblia),
                ft.PopupMenuItem("Detener audio", icon=ft.Icons.STOP, on_click=self._detener_voz_lectura),
            ]
        if self._puede("biblia_cordero"):
            opciones.append(
                ft.PopupMenuItem(
                    "Palabras del Cordero",
                    icon=ft.Icons.RECORD_VOICE_OVER,
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_click=lambda e: self.dialog_palabras_cordero(),
                )
            )
        if self._puede("biblia_marcas"):
            opciones.append(
                ft.PopupMenuItem(
                    "Ver resaltados",
                    icon=ft.Icons.FILTER_ALT,
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_click=lambda e: self.dialog_versiculos_por_color(),
                )
            )
        return ft.PopupMenuButton(
            icon=ft.Icons.HANDYMAN_OUTLINED,
            tooltip="Herramientas de la Biblia",
            icon_color=MARRON_ACENTO,
            width=42,
            height=42,
            items=opciones,
        )

    def _boton_lateral(self, icono, ayuda, on_click, color=TEXTO_SECUNDARIO, activo=False):
        return ft.IconButton(
            icon=icono,
            tooltip=ayuda,
            width=42,
            height=42,
            icon_color=NARANJA_ACCENTO if activo else color,
            bgcolor=MARRON_PERLA if activo else None,
            on_click=on_click,
        )

    def _riel_lateral_resaltado(self):
        self._boton_seleccion_multiple_control = None
        botones = [self._menu_herramientas_biblia()]
        return ft.Container(
            width=48,
            padding=ft.Padding(left=3, top=4, right=3, bottom=4),
            bgcolor=ft.Colors.with_opacity(0.70, self._fondo_tarjeta_biblia()),
            border=ft.Border.all(1, BORDE_SUAVE),
            border_radius=14,
            content=ft.Column(
                tight=True,
                spacing=4,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=botones,
            ),
        )

    def _desarmar_clave_verso(self, clave):
        partes = str(clave or "").split("|")
        if len(partes) < 3:
            return None, None, None

        libro = partes[0]
        try:
            capitulo = int(partes[1])
            versiculo = int(partes[2])
        except Exception:
            return libro, None, None

        return libro, capitulo, versiculo

    def _referencia_desde_clave_verso(self, clave):
        libro, capitulo, versiculo = self._desarmar_clave_verso(clave)
        if not libro or not capitulo or not versiculo:
            return "Seleccione un versículo"
        return f"{libro} {capitulo}:{versiculo}"

    def _texto_desde_clave_verso(self, clave):
        libro, capitulo, versiculo = self._desarmar_clave_verso(clave)
        if not libro or not capitulo or not versiculo:
            return ""
        try:
            return self._texto_versiculo(libro, capitulo, versiculo)
        except Exception:
            return ""

    def _panel_lectura(self):
        if not self.libros:
            return self._tarjeta_moderna(
                expand=True,
                padding=18,
                content=ft.Column(
                    controls=[
                        ft.Text("No hay texto biblico cargado.", weight=ft.FontWeight.BOLD),
                        ft.Text(f"Coloque el archivo en {BIBLIA_ARCHIVO} y pulse recargar."),
                    ],
                ),
            )

        controles_lectura = [
            ft.Container(
                expand=True,
                # Reserva el carril del scrollbar sin depender de padding del
                # control desplazable.
                padding=ft.Padding(left=0, top=4, right=12, bottom=4),
                content=self.panel_lectura,
            ),
        ]

        return self._tarjeta_moderna(
            expand=True,
            padding=2 if self.responsive.is_mobile() else 22,
            bgcolor=self._fondo_lectura_hex(),
            content=ft.Column(
                expand=True,
                spacing=0,
                controls=controles_lectura,
            ),
        )

    def _texto_literal_para_descarga(self, claves):
        versos = self._versos_ordenados_para_compartir(claves)
        if not versos:
            return ""

        lineas = ["SANTA BIBLIA — TEXTO LITERAL", ""]
        libro_anterior = None
        capitulo_anterior = None
        for verso in versos:
            libro = verso["libro"]
            capitulo = verso["capitulo"]
            if libro != libro_anterior:
                if libro_anterior is not None:
                    lineas.append("")
                lineas.extend([libro.upper(), ""])
                libro_anterior = libro
                capitulo_anterior = None
            if capitulo != capitulo_anterior:
                if capitulo_anterior is not None:
                    lineas.append("")
                lineas.append(f"Capítulo {capitulo}")
                capitulo_anterior = capitulo
            lineas.append(f"{verso['versiculo']} {verso['texto']}")
        return "\n".join(lineas).rstrip() + "\n"

    def dialog_descargar_texto_literal(self, e=None):
        def descargar(seleccion):
            claves = expandir_seleccion_biblica(self.libros, seleccion)
            texto = self._texto_literal_para_descarga(claves)
            if not texto:
                self._snack("Seleccione al menos un libro, capítulo o versículo.")
                return

            total_versiculos = sum(
                len(capitulo)
                for libro in self.libros
                for capitulo in libro.get("capitulos", [])
            )
            nombre = (
                "Santa Biblia - texto literal"
                if len(claves) == total_versiculos
                else "Biblia - textos literales seleccionados"
            )
            ArchivoLocalService.guardar_texto(
                self.page,
                texto,
                nombre,
                titulo="Descargar textos literales de la Biblia",
            )

        SelectorBibliaCuadricula(
            self.page,
            self.libros,
            descargar,
            titulo="Descargar textos literales",
            permitir_todo=True,
        ).abrir()

    def dialog_palabras_cordero(self, e=None):
        if not self._puede("biblia_cordero"):
            self._snack("Las palabras del Cordero requieren el Nivel 3.")
            return

        indice_fuente = self.palabras_jesus_service.indice_referencias()
        indice = {}
        for libro in self.libros or []:
            nombre = libro.get("nombre", "")
            clave = self.palabras_jesus_service._normalizar_libro(nombre)
            if clave in indice_fuente:
                indice[nombre] = indice_fuente[clave]
        total_referencias = sum(
            len(versiculos)
            for capitulos in indice.values()
            for versiculos in capitulos.values()
        )

        estado = {"nivel": "libros", "libro": None, "capitulo": None}
        es_movil = self.responsive.is_mobile()
        ancho_pagina = getattr(self.page, "width", None) or 820
        alto_pagina = getattr(self.page, "height", None)
        if alto_pagina is None and hasattr(self.page, "window"):
            alto_pagina = getattr(self.page.window, "height", None)
        ancho = max(290, min(760, int(ancho_pagina) - (24 if es_movil else 80)))
        margen_vertical = 180 if es_movil else 150
        alto = max(360, min(650, int((alto_pagina or 760) - margen_vertical)))

        ruta = ft.Row(wrap=True, spacing=6, run_spacing=6)
        contador = ft.Text(size=12, color=TEXTO_SECUNDARIO)
        contenido = ft.ListView(
            expand=True,
            spacing=8,
            padding=ft.Padding(left=0, top=2, right=8, bottom=4),
        )

        def cerrar(ev=None):
            self._cerrar_dialogo_biblia(dialog)

        def referencias_capitulo():
            libro = estado["libro"]
            capitulo = estado["capitulo"]
            referencias = []
            for versiculo in indice.get(libro, {}).get(capitulo, ()):
                try:
                    texto = self._texto_versiculo(libro, capitulo, versiculo)
                except (IndexError, KeyError, TypeError, ValueError):
                    continue
                referencias.append({
                    "id": verso_id(libro, capitulo, versiculo),
                    "libro": libro,
                    "capitulo": capitulo,
                    "versiculo": versiculo,
                    "referencia": f"{libro} {capitulo}:{versiculo}",
                    "texto": texto,
                })
            return referencias

        def actualizar_contador(cantidad):
            contador.value = f"{cantidad} en esta vista · {total_referencias} referencias"

        def ir_libros(ev=None):
            estado.update(nivel="libros", libro=None, capitulo=None)
            renderizar()

        def ir_capitulos(libro):
            estado.update(nivel="capitulos", libro=libro, capitulo=None)
            renderizar()

        def ir_versiculos(libro, capitulo):
            estado.update(nivel="versiculos", libro=libro, capitulo=int(capitulo))
            renderizar()

        def cambiar_capitulo(delta):
            capitulos = list(indice.get(estado["libro"], {}))
            posicion = capitulos.index(estado["capitulo"]) + delta
            if 0 <= posicion < len(capitulos):
                estado["capitulo"] = capitulos[posicion]
                renderizar()

        def guardar_descarga(libros_seleccionados):
            lineas = ["PALABRAS DEL CORDERO", ""]
            cantidad = 0
            for libro, capitulos in indice.items():
                if libro not in libros_seleccionados:
                    continue
                lineas.extend([libro.upper(), ""])
                for capitulo, versiculos in capitulos.items():
                    for versiculo in versiculos:
                        texto = self._texto_versiculo(libro, capitulo, versiculo)
                        rangos = self.palabras_jesus_service.rangos(
                            libro, capitulo, versiculo, texto
                        )
                        palabras = " … ".join(
                            texto[inicio:fin].strip()
                            for inicio, fin in rangos
                            if texto[inicio:fin].strip()
                        )
                        lineas.append(f"{libro} {capitulo}:{versiculo} — {palabras}")
                        cantidad += 1
                lineas.append("")
            lineas.insert(1, f"{cantidad} referencias")
            nombre = (
                "palabras_del_cordero_todos"
                if len(libros_seleccionados) == len(indice)
                else "palabras_del_cordero_seleccion"
            )
            ArchivoLocalService.guardar_texto(
                self.page,
                "\n".join(lineas).strip() + "\n",
                nombre,
                "Descargar Palabras del Cordero",
            )

        def abrir_descarga(ev=None):
            seleccionados = set()
            cuadricula = ft.Row(wrap=True, spacing=8, run_spacing=8)
            aviso = ft.Text(
                "Seleccione todos, uno o varios libros.",
                size=12,
                color=TEXTO_SECUNDARIO,
            )

            def cerrar_descarga(evento=None):
                self._cerrar_dialogo_biblia(dialogo_descarga)

            def confirmar(evento=None):
                if not seleccionados:
                    self._snack("Seleccione uno o más libros.")
                    return
                cerrar_descarga()
                guardar_descarga(seleccionados)

            def alternar(libro=None):
                if libro is None:
                    if len(seleccionados) == len(indice):
                        seleccionados.clear()
                    else:
                        seleccionados.update(indice)
                elif libro in seleccionados:
                    seleccionados.remove(libro)
                else:
                    seleccionados.add(libro)
                renderizar_cuadricula()

            def caja(libro=None):
                es_todos = libro is None
                activo = (
                    len(seleccionados) == len(indice)
                    if es_todos else libro in seleccionados
                )
                capitulos = indice.get(libro, {})
                cantidad = total_referencias if es_todos else sum(
                    len(versiculos) for versiculos in capitulos.values()
                )
                return ft.GestureDetector(
                    mouse_cursor=ft.MouseCursor.CLICK,
                    on_tap=lambda evento, l=libro: alternar(l),
                    content=ft.Container(
                        width=(82 if es_movil else 96) if es_todos else (104 if es_movil else 124),
                        height=72 if es_todos else 92,
                        padding=6,
                        bgcolor="#FFF7D6" if activo else ft.Colors.WHITE,
                        border=ft.Border.all(
                            2 if activo else 1,
                            COLOR_PALABRAS_CORDERO if activo else BORDE_SUAVE,
                        ),
                        border_radius=12,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Column(
                            alignment=ft.MainAxisAlignment.CENTER,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=3,
                            controls=[
                                ft.Icon(
                                    ft.Icons.CHECK_CIRCLE if activo else ft.Icons.MENU_BOOK_OUTLINED,
                                    size=18,
                                    color=(
                                        COLOR_PALABRAS_CORDERO
                                        if activo else TEXTO_SECUNDARIO
                                    ),
                                ),
                                ft.Text(
                                    "TODOS" if es_todos else libro,
                                    size=11 if es_movil else 12,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXTO_PRINCIPAL,
                                    text_align=ft.TextAlign.CENTER,
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Text(
                                    f"{cantidad} referencias",
                                    size=9 if es_movil else 10,
                                    color=TEXTO_SECUNDARIO,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                            ],
                        ),
                    ),
                )

            def renderizar_cuadricula():
                cuadricula.controls = [caja()] + [caja(libro) for libro in indice]
                boton_confirmar.disabled = not bool(seleccionados)
                try:
                    self.page.update(cuadricula, boton_confirmar)
                except (RuntimeError, AssertionError, AttributeError):
                    pass

            boton_confirmar = ft.ElevatedButton(
                "Descargar TXT",
                icon=ft.Icons.DOWNLOAD,
                disabled=True,
                on_click=confirmar,
            )
            dialogo_descarga = ft.AlertDialog(
                title=ft.Text("Descargar Palabras del Cordero"),
                content=ft.Container(
                    width=max(280, min(620, ancho - 30)),
                    height=360 if es_movil else 420,
                    content=ft.ListView(
                        spacing=12,
                        controls=[aviso, cuadricula],
                    ),
                ),
                actions=[
                    boton_confirmar,
                    ft.TextButton("Cancelar", on_click=cerrar_descarga),
                ],
                inset_padding=(
                    ft.Padding(8, 8, 8, 8)
                    if es_movil else ft.Padding(24, 24, 24, 24)
                ),
            )
            renderizar_cuadricula()
            self._abrir_dialogo_biblia(dialogo_descarga)

        def abrir(vid):
            cerrar()
            self.ir_a_verso_clave(vid)

        def tarjeta(nombre, detalle, accion, capitulo=False):
            return ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=accion,
                content=ft.Container(
                    width=104 if es_movil else 124,
                    height=78,
                    padding=6,
                    bgcolor=MARRON_PERLA if capitulo else ft.Colors.WHITE,
                    border=ft.Border.all(1, BORDE_SUAVE),
                    border_radius=12,
                    alignment=ft.Alignment(0, 0),
                    content=ft.Text(
                        f"{nombre}\n{detalle}",
                        size=11 if es_movil else 12,
                        weight=ft.FontWeight.BOLD,
                        color=TEXTO_PRINCIPAL,
                        text_align=ft.TextAlign.CENTER,
                        max_lines=3,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ),
            )

        def actualizar_ruta():
            controles = [self._boton_ruta(
                "LIBROS", ir_libros,
                activo=estado["nivel"] == "libros",
                color=COLOR_PALABRAS_CORDERO,
            )]
            libro = estado["libro"]
            if libro:
                controles.append(self._boton_ruta(
                    self._abreviatura_libro(libro),
                    lambda ev, l=libro: ir_capitulos(l),
                    activo=estado["nivel"] == "capitulos",
                    color=COLOR_PALABRAS_CORDERO,
                ))
            if estado["nivel"] == "versiculos":
                capitulos = list(indice[libro])
                posicion = capitulos.index(estado["capitulo"])
                controles.extend([
                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_LEFT,
                        tooltip="Capítulo anterior con referencias",
                        width=34, height=34,
                        disabled=posicion == 0,
                        on_click=lambda ev: cambiar_capitulo(-1),
                    ),
                    self._boton_ruta(
                        f"C{estado['capitulo']}", lambda ev: None,
                        activo=True, color=COLOR_PALABRAS_CORDERO,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_RIGHT,
                        tooltip="Capítulo siguiente con referencias",
                        width=34, height=34,
                        disabled=posicion >= len(capitulos) - 1,
                        on_click=lambda ev: cambiar_capitulo(1),
                    ),
                ])
            ruta.controls = controles

        def renderizar_libros():
            tarjetas = []
            for nombre, capitulos in indice.items():
                cantidad = sum(len(versiculos) for versiculos in capitulos.values())
                tarjetas.append(tarjeta(
                    nombre,
                    f"{cantidad} referencias",
                    lambda evento, l=nombre: ir_capitulos(l),
                ))
            contenido.controls = [
                ft.Text(
                    "Seleccione un libro",
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Row(wrap=True, spacing=8, run_spacing=8, controls=tarjetas),
            ]
            actualizar_contador(len(indice))

        def renderizar_capitulos():
            libro = estado["libro"]
            capitulos = indice.get(libro, {})
            contenido.controls = [
                ft.Text(f"{libro}: seleccione un capítulo", weight=ft.FontWeight.BOLD),
                ft.Row(
                    wrap=True, spacing=10, run_spacing=10,
                    controls=[
                        tarjeta(
                            f"C {capitulo}",
                            f"{len(versiculos)} referencias",
                            lambda ev, l=libro, c=capitulo: ir_versiculos(l, c),
                            capitulo=True,
                        )
                        for capitulo, versiculos in capitulos.items()
                    ],
                ),
            ]
            actualizar_contador(len(capitulos))

        def renderizar_versiculos():
            resultados = referencias_capitulo()
            controles = []
            for resultado in resultados:
                vid = resultado["id"]
                controles.append(ft.Container(
                    padding=8 if es_movil else 10,
                    border_radius=14,
                    bgcolor=ft.Colors.WHITE,
                    border=ft.Border.all(1, BORDE_SUAVE),
                    content=ft.Row(
                        spacing=6 if es_movil else 8,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        controls=[
                            ft.Container(
                                expand=True,
                                content=ft.Column(tight=True, spacing=4, controls=[
                                    ft.Text(
                                        resultado["referencia"],
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color=COLOR_PALABRAS_CORDERO,
                                    ),
                                    self._texto_versiculo_visual(
                                        resultado["libro"], resultado["capitulo"],
                                        resultado["versiculo"], resultado["texto"],
                                        TEXTO_PRINCIPAL, expand=False,
                                    ),
                                ]),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.OPEN_IN_NEW,
                                tooltip="Abrir versículo",
                                icon_color=TEXTO_SECUNDARIO,
                                on_click=lambda ev, v=vid: abrir(v),
                            ),
                        ],
                    ),
                ))
            contenido.controls = controles or [ft.Text(
                "No hay referencias en este capítulo.", color=TEXTO_SECUNDARIO
            )]
            actualizar_contador(len(resultados))
            try:
                self.page.update(contenido, contador, acciones)
            except (RuntimeError, AssertionError, AttributeError):
                pass

        def renderizar():
            actualizar_ruta()
            if estado["nivel"] == "libros":
                renderizar_libros()
            elif estado["nivel"] == "capitulos":
                renderizar_capitulos()
            else:
                renderizar_versiculos()
            try:
                self.page.update(ruta, contenido, contador, acciones)
            except (RuntimeError, AssertionError, AttributeError):
                pass

        boton_descargar = ft.ElevatedButton(
            "Descargar",
            icon=ft.Icons.DOWNLOAD,
            on_click=abrir_descarga,
        )
        acciones = ft.Container(
            padding=ft.Padding(left=4, top=8, right=4, bottom=8),
            bgcolor=ft.Colors.TRANSPARENT,
            alignment=ft.Alignment(1, 0),
            content=ft.Row(
                tight=True,
                wrap=True, spacing=6, run_spacing=6,
                alignment=ft.MainAxisAlignment.END,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    boton_descargar,
                    ft.TextButton("Cerrar", on_click=cerrar),
                ],
            ),
        )
        dialog = ft.AlertDialog(
            title=ft.Text("Palabras del Cordero"),
            content=ft.Container(
                width=ancho,
                height=alto,
                content=ft.Column(expand=True, spacing=10, controls=[
                    ruta,
                    contador,
                    ft.Container(expand=True, content=contenido),
                    acciones,
                ]),
            ),
            inset_padding=(
                ft.Padding(8, 8, 8, 8)
                if es_movil else ft.Padding(24, 24, 24, 24)
            ),
        )
        renderizar()
        self.page.overlay.append(dialog)
        dialog.open = True
        self.page.update()

    def _programar_selector_color_contextual(self, objetivos=None, espera=None, firma=None):
        if self._solo_lectura() or not self._puede("biblia_color"):
            return

        self._version_seleccion_resaltado += 1
        version = self._version_seleccion_resaltado
        objetivos_programados = None if objetivos is None else set(objetivos)
        espera = (
            ESPERA_SELECTOR_COLOR_OBJETIVO
            if espera is None and objetivos_programados is not None
            else ESPERA_SELECTOR_COLOR_TEXTO
            if espera is None
            else espera
        )
        try:
            self.page.run_task(
                self._mostrar_selector_color_contextual_diferido,
                version,
                objetivos_programados,
                espera,
                firma,
            )
        except (RuntimeError, AssertionError, AttributeError):
            if objetivos_programados is not None:
                self._mostrar_selector_color_contextual(objetivos_programados)

    async def _mostrar_selector_color_contextual_diferido(self, version, objetivos, espera, firma):
        await asyncio.sleep(espera)
        if version != self._version_seleccion_resaltado:
            return
        if firma is not None and firma != self._firma_seleccion_resaltado:
            return
        self._mostrar_selector_color_contextual(objetivos)

    def _mostrar_selector_color_contextual(self, objetivos=None):
        if self._solo_lectura() or not self._puede("biblia_color"):
            return

        hay_texto = objetivos is None and isinstance(self.seleccion_texto_resaltado, dict)
        objetivos = (
            set()
            if hay_texto
            else set(objetivos or self._objetivos_color_activos())
        )
        if not hay_texto and not objetivos:
            return

        if objetivos:
            self.objetivos_color = set(objetivos)
            self.objetivo_color = next(iter(objetivos), None)

        self._cerrar_selector_color_contextual()
        estado_selector = {"finalizado": False}

        def limpiar_seleccion_pendiente():
            if estado_selector["finalizado"]:
                return
            estado_selector["finalizado"] = True
            if hay_texto:
                self.seleccion_texto_resaltado = None
                self._firma_seleccion_resaltado = None
                self.verso_seleccionado = None
                return
            objetivos_pendientes = set(objetivos or self._objetivos_color_activos())
            self._limpiar_objetivos_color()
            if objetivos_pendientes:
                self._refrescar_lectura_colores(objetivos_pendientes)

        def cerrar(e=None):
            self._cerrar_selector_color_contextual()
            limpiar_seleccion_pendiente()

        def aplicar(nombre):
            def _aplicar(e=None):
                self.color_actual = self._normalizar_color(nombre)
                estado_selector["finalizado"] = True
                self._cerrar_selector_color_contextual()
                if hay_texto:
                    self._resaltar_seleccion_texto_actual()
                else:
                    self.seleccionar_color(self.color_actual)
            return _aplicar

        def despintar(e=None):
            estado_selector["finalizado"] = True
            self._cerrar_selector_color_contextual()
            if hay_texto:
                self._quitar_resaltado_seleccion_texto_actual()
            else:
                self._quitar_colores_seleccionados(objetivos)

        muestras = [
            ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=aplicar(nombre),
                content=ft.Container(
                    width=42,
                    height=42,
                    border_radius=21,
                    bgcolor=color,
                    tooltip=nombre,
                    border=ft.Border.all(
                        2 if nombre == self.color_actual else 1,
                        BORDER_MARRON if self._es_blanco_borde(nombre) else TEXTO_PRINCIPAL,
                    ),
                ),
            )
            for nombre, color in COLORES_RESALTADO.items()
        ]

        def copiar_texto(e=None):
            seleccion = self.seleccion_texto_resaltado
            estado_selector["finalizado"] = True
            self._cerrar_selector_color_contextual()
            if hay_texto and isinstance(seleccion, dict):
                texto_copia = str(seleccion.get("texto") or "").strip()
                if texto_copia:
                    copiar_al_portapapeles(self.page, texto_copia)
            self.seleccion_texto_resaltado = None
            self._firma_seleccion_resaltado = None
            self.verso_seleccionado = None

        titulo_dialog = "Subrayar texto" if hay_texto else "Color del texto"

        botones_accion = [
            ft.OutlinedButton("Despintar", icon=ft.Icons.FORMAT_COLOR_RESET, on_click=despintar),
        ]
        if hay_texto:
            botones_accion.insert(0, ft.OutlinedButton("Copiar", icon=ft.Icons.COPY, on_click=copiar_texto))

        bs = ft.BottomSheet(
            open=True,
            on_dismiss=lambda e: limpiar_seleccion_pendiente(),
            content=ft.Container(
                padding=ft.Padding(left=20, top=16, right=20, bottom=24),
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(titulo_dialog, size=16, weight=ft.FontWeight.BOLD, color=TEXTO_PRINCIPAL),
                                ft.IconButton(icon=ft.Icons.CLOSE, icon_size=20, on_click=cerrar),
                            ],
                        ),
                        ft.Row(wrap=True, spacing=10, run_spacing=10, controls=muestras),
                        ft.Divider(height=1, color=BORDE_SUAVE),
                        ft.Row(spacing=8, wrap=True, controls=botones_accion),
                    ],
                ),
            ),
        )
        self._dialog_color_contextual = bs
        self.page.overlay.append(bs)
        self.page.update()

    def _cerrar_selector_color_contextual(self):
        dialog = self._dialog_color_contextual
        self._dialog_color_contextual = None
        if dialog is None:
            return
        try:
            if hasattr(self.page, "close"):
                self.page.close(dialog)
            else:
                self._cerrar_dialogo_biblia(dialog)
        except Exception:
            self._cerrar_dialogo_biblia(dialog)
        try:
            while dialog in self.page.overlay:
                self.page.overlay.remove(dialog)
        except Exception:
            pass

    def _resaltar_seleccion_texto_actual(self):
        seleccion = self.seleccion_texto_resaltado
        if not isinstance(seleccion, dict):
            return False

        verso = seleccion.get("verso")
        texto = str(seleccion.get("texto") or "").strip()
        if not verso or not texto:
            return False

        clave = self._clave_resaltado_palabras(verso)
        actuales = [
            item
            for item in self._resaltados_palabras_verso(verso)
            if self._normalizar_texto(item.get("texto")) != self._normalizar_texto(texto)
        ]
        actuales.append({"texto": texto, "color": self.color_actual})
        self.resaltados[clave] = actuales
        self._programar_guardado_resaltados()
        self.seleccion_texto_resaltado = None
        self._firma_seleccion_resaltado = None
        self.verso_seleccionado = None
        self._refrescar_lectura_colores({verso})
        return True

    def _quitar_resaltado_seleccion_texto_actual(self):
        seleccion = self.seleccion_texto_resaltado
        if not isinstance(seleccion, dict):
            return False

        verso = seleccion.get("verso")
        texto = str(seleccion.get("texto") or "").strip()
        if not verso or not texto:
            return False

        texto_normalizado = self._normalizar_texto(texto)
        texto_versiculo = self._normalizar_texto(
            self._texto_desde_clave_verso(verso)
        )
        clave = self._clave_resaltado_palabras(verso)
        anteriores = self._resaltados_palabras_verso(verso)
        if not texto_normalizado or not texto_versiculo:
            return False

        # Una seleccion que cubre el versiculo entero borra todas sus capas:
        # color general y marcas de palabras. No deja restos de resaltado.
        if texto_normalizado == texto_versiculo:
            self.resaltados.pop(verso, None)
            self.resaltados.pop(clave, None)
        else:
            # No usamos coincidencias parciales: seleccionar una letra dentro
            # de una franja nunca debe borrar una palabra o frase distinta.
            candidatos = [
                (len(marca), indice)
                for indice, item in enumerate(anteriores)
                for marca in [self._normalizar_texto(item.get("texto"))]
                if marca and (marca == texto_normalizado or marca in texto_normalizado)
            ]
            if not candidatos:
                return False

            _tamano, indice = max(candidatos, key=lambda item: item[0])
            actuales = [
                item for posicion, item in enumerate(anteriores) if posicion != indice
            ]
            if actuales:
                self.resaltados[clave] = actuales
            else:
                self.resaltados.pop(clave, None)
        self._programar_guardado_resaltados()
        self.seleccion_texto_resaltado = None
        self._firma_seleccion_resaltado = None
        self.verso_seleccionado = None
        self._refrescar_lectura_colores({verso})
        return True

    def _clave_resaltado_palabras(self, verso):
        return f"PAL|{verso}"

    def _resaltados_palabras_verso(self, verso):
        datos = self.resaltados.get(self._clave_resaltado_palabras(verso), [])
        if not isinstance(datos, list):
            return []
        return [
            item
            for item in datos
            if isinstance(item, dict) and str(item.get("texto") or "").strip()
        ]

    def _normalizado_con_mapa(self, texto):
        normalizado = []
        mapa = []
        for indice, caracter in enumerate(str(texto or "")):
            base = " " if caracter == "." else unicodedata.normalize("NFD", caracter.lower())
            for pieza in base:
                if unicodedata.category(pieza) == "Mn":
                    continue
                normalizado.append(pieza)
                mapa.append(indice)
        return "".join(normalizado), mapa

    def _partes_resaltado_palabras(self, texto, verso):
        if not verso or self._clave_resaltado_palabras(verso) not in self.resaltados:
            return [(texto, None)]

        marcas_guardadas = self._resaltados_palabras_verso(verso)
        firma = tuple(
            (
                str(item.get("texto") or ""),
                self._normalizar_color(item.get("color") or self.color_actual),
            )
            for item in marcas_guardadas
        )
        clave_cache = (verso, str(texto or ""), firma)
        partes_cacheadas = self._cache_partes_resaltado_palabras.get(clave_cache)
        if partes_cacheadas is not None:
            return partes_cacheadas

        marcas = []
        for item in marcas_guardadas:
            texto_marca = str(item.get("texto") or "").strip()
            color = self._normalizar_color(item.get("color") or self.color_actual)
            normalizado, _mapa = self._normalizado_con_mapa(texto_marca)
            normalizado = normalizado.strip()
            if normalizado and self._hex_color(color):
                marcas.append((normalizado, color))

        if not marcas:
            return [(texto, None)]

        normalizado_texto, mapa = self._normalizado_con_mapa(texto)
        if not normalizado_texto or not mapa:
            return [(texto, None)]

        marcas.sort(key=lambda item: len(item[0]), reverse=True)
        partes = []
        cursor_texto = 0
        cursor_normalizado = 0
        largo_texto = len(texto)

        while cursor_normalizado < len(normalizado_texto):
            encontrada = None
            for marca, color in marcas:
                indice = normalizado_texto.find(marca, cursor_normalizado)
                if indice < 0:
                    continue
                candidata = (indice, len(marca), color)
                if encontrada is None or indice < encontrada[0] or (
                    indice == encontrada[0] and len(marca) > encontrada[1]
                ):
                    encontrada = candidata

            if encontrada is None:
                break

            inicio_norm, largo_marca, color = encontrada
            fin_norm = inicio_norm + largo_marca - 1
            if fin_norm >= len(mapa):
                break

            inicio = mapa[inicio_norm]
            fin = min(largo_texto, mapa[fin_norm] + 1)
            if inicio < cursor_texto or fin <= inicio:
                cursor_normalizado = inicio_norm + max(1, largo_marca)
                continue

            if cursor_texto < inicio:
                partes.append((texto[cursor_texto:inicio], None))
            partes.append((texto[inicio:fin], color))
            cursor_texto = fin
            cursor_normalizado = inicio_norm + max(1, largo_marca)

        if cursor_texto < largo_texto:
            partes.append((texto[cursor_texto:], None))

        resultado = partes or [(texto, None)]
        self._cache_partes_resaltado_palabras[clave_cache] = resultado
        return resultado

    def _opciones_libros(self):
        return [
            ft.dropdown.Option(libro["nombre"])
            for libro in self.libros
        ]

    def _opciones_capitulos(self):
        libro = self._libro_actual()

        if not libro:
            return []

        return [
            ft.dropdown.Option(str(indice))
            for indice in range(1, len(libro["capitulos"]) + 1)
        ]

    def _normalizar_color(self, color):
        if isinstance(color, dict):
            return self._normalizar_color(
                next(
                    (
                        item
                        for item in color.get("digitos", [])
                        if item
                    ),
                    None,
                )
            )

        return ALIAS_COLORES_RESALTADO.get(color, color)

    def _hex_color(self, color, default=None):
        color = self._normalizar_color(color)
        return COLORES_RESALTADO.get(color, default)

    def _fondo_resaltado_lectura(self, color):
        color_hex = self._hex_color(color)
        if not color_hex:
            return None
        return ft.Colors.with_opacity(OPACIDAD_RESALTADO_LECTURA, color_hex)

    def _texto_color(self, color, default=None):
        color = self._normalizar_color(color)
        if color:
            return COLORES_TEXTO_RESALTADO.get(
                color,
                default or self._color_texto_lectura_base(),
            )
        if self._es_fondo_nocturno():
            return ft.Colors.WHITE
        return default or ft.Colors.BLACK

    def _es_blanco_borde(self, color):
        return self._normalizar_color(color) == COLOR_BLANCO_BORDE

    def _borde_por_color(self, color, default=ft.Colors.GREY_300, ancho=1):
        color = self._normalizar_color(color)

        if color == COLOR_BLANCO_BORDE:
            return ft.Border.all(max(ancho, 2), BORDER_MARRON)

        if color:
            return ft.Border.all(ancho, default)

        return ft.Border.all(ancho, default)



    def _objetivo_base(self):
        if not isinstance(self.objetivo_color, str):
            return None

        for separador in ("|DIG|",):
            if separador in self.objetivo_color:
                return self.objetivo_color.split(separador, 1)[0]

        return self.objetivo_color

    def _objetivos_color_activos(self):
        objetivos = set(self.objetivos_color)

        if self.objetivo_color:
            objetivos.add(self.objetivo_color)

        if self.verso_seleccionado:
            objetivos.add(self.verso_seleccionado)

        if self.modo_compartir_multiple:
            objetivos.update(self.versos_compartir)

        return objetivos

    def _esta_marcado_para_color(self, clave):
        if self._objetivo_base() == clave:
            return True

        for objetivo in self._objetivos_color_activos():
            if objetivo == clave or objetivo.split("|DIG|", 1)[0] == clave:
                return True

        return False

    def _limpiar_objetivos_color(self):
        self.objetivos_color.clear()
        self.objetivo_color = None
        self.objetivo_color_control = None
        self.verso_seleccionado = None
        self.versos_compartir.clear()
        self.modo_compartir_multiple = False

    def _refrescar_lectura_colores(self, objetivos=None):
        """Repinta primero los textos visibles y reconstruye solo si es necesario."""
        objetivos = set(objetivos or [])

        if objetivos and self._actualizar_textos_lectura_resaltados(objetivos):
            return

        son_versiculos_visibles = bool(objetivos) and all(
            objetivo in self._controles_versiculos
            and "|DIG|" not in objetivo
            for objetivo in objetivos
        )

        if son_versiculos_visibles:
            try:
                if all(self._actualizar_versiculo_seleccionado(verso) for verso in objetivos):
                    return
            except (RuntimeError, AssertionError, AttributeError):
                pass

        self._refrescar_lectura_actual()

    def _registrar_control_texto_lectura(self, control, versos, actualizar):
        for verso in set(versos):
            if not verso:
                continue
            controles = self._controles_texto_lectura.setdefault(verso, {})
            controles[id(control)] = actualizar

    def _registrar_rangos_seleccion_lectura(self, control, rangos):
        self._rangos_seleccion_lectura[id(control)] = tuple(rangos)

    def _rangos_versiculos_parrafo(self, segmentos, libro_nombre, capitulo_numero):
        """Replica el texto plano del parrafo para ubicar su seleccion final."""
        posicion = 0
        rangos = []
        for segmento in segmentos:
            texto = str(segmento.get("texto") or "").strip()
            if not texto:
                continue

            numero_visible = segmento.get("versiculo")
            numero = numero_visible or segmento.get("versiculo_origen")
            try:
                numero = int(numero)
                verso = verso_id(libro_nombre, capitulo_numero, numero)
            except (TypeError, ValueError):
                verso = None

            if verso and numero_visible:
                posicion += len(f"{numero} ")

            inicio = posicion
            posicion += len(texto)
            if verso:
                rangos.append(
                    {
                        "verso": verso,
                        "inicio": inicio,
                        "fin": posicion,
                        "texto": texto,
                    }
                )
            posicion += 1
        return rangos

    def _actualizar_textos_lectura_resaltados(self, versos):
        actualizadores = {}
        for verso in versos:
            for identificador, actualizar in self._controles_texto_lectura.get(verso, {}).items():
                actualizadores[identificador] = actualizar

        if not actualizadores:
            return False

        try:
            for actualizar in actualizadores.values():
                actualizar()
            return True
        except (RuntimeError, AssertionError, AttributeError):
            return False

    def _alternar_objetivo_color(self, clave, mensaje=None):
        if clave in self.objetivos_color:
            self.objetivos_color.remove(clave)
            if self.objetivo_color == clave:
                self.objetivo_color = next(iter(self.objetivos_color), None)
        else:
            self.objetivos_color.add(clave)
            self.objetivo_color = clave

        self.objetivo_color_control = None
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None

        if mensaje:
            self._snack(mensaje)

    def _icono_marcado(self, visible=True, size=18):
        return ft.Icon(
            ft.Icons.BOOKMARK_ADDED,
            size=size,
            color=MARRON_ACENTO,
            visible=visible,
        )


    def _numero_desde_clave_identificador(self, clave):
        partes = clave.split("|")

        if not partes:
            return ""

        return partes[-1]

    def _dato_identificador(self, clave):
        valor = self.resaltados.get(clave)

        if isinstance(valor, dict):
            return valor

        numero = self._numero_desde_clave_identificador(clave)
        return {
            "tipo": "digitos",
            "digitos": [None for _ in str(numero)],
        }

    def _aplicar_color_identificador(self, clave, parte, indice, color):
        color = self._normalizar_color(color)

        if parte == "completo":
            self.resaltados[clave] = color
            return

        dato = self._dato_identificador(clave)
        numero = self._numero_desde_clave_identificador(clave)
        digitos = list(dato.get("digitos", []))

        while len(digitos) < len(str(numero)):
            digitos.append(None)

        if parte == "digito":
            if 0 <= indice < len(digitos):
                digitos[indice] = color
        dato["digitos"] = digitos
        self.resaltados[clave] = dato


    def _control_identificador(
        self,
        numero,
        resaltado,
        seleccionado=False,
        ancho=None,
        alto=34,
        sufijo="",
    ):
        texto_numero = str(numero)

        if isinstance(resaltado, dict):
            digitos = list(resaltado.get("digitos", []))
            borde = (
                ft.Border.all(2, MARRON_ACENTO)
                if seleccionado
                else ft.Border.all(1, ft.Colors.GREY_400)
            )
            controles = []

            if seleccionado:
                controles.append(self._icono_marcado(size=15))

            for indice, digito in enumerate(texto_numero):
                color = self._normalizar_color(
                    digitos[indice] if indice < len(digitos) else None
                )
                controles.append(
                    ft.Container(
                        expand=1,
                        height=alto,
                        alignment=ft.Alignment(0, 0),
                        bgcolor=self._hex_color(color, ft.Colors.TRANSPARENT),
                        border=(
                            ft.Border.all(1, BORDER_MARRON)
                            if self._es_blanco_borde(color)
                            else None
                        ),
                        content=ft.Text(
                            digito,
                            color=self._texto_color(color),
                            weight=ft.FontWeight.BOLD,
                        ),
                    )
                )

            if sufijo:
                controles.append(
                    ft.Container(
                        width=7,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text(
                            sufijo,
                            color=ft.Colors.BLACK,
                            weight=ft.FontWeight.BOLD,
                        ),
                    )
                )

            return ft.Container(
                width=ancho or max(34, len(texto_numero) * 18 + 14),
                height=alto,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                border=borde,
                border_radius=6,
                bgcolor=ft.Colors.WHITE,
                content=ft.Row(
                    spacing=0,
                    controls=controles,
                ),
            )

        color = self._normalizar_color(resaltado)
        return ft.Container(
            width=ancho,
            height=alto,
            alignment=ft.Alignment(0, 0),
            padding=ft.Padding(left=7, top=2, right=7, bottom=2),
            border_radius=6,
            bgcolor=(
                self._hex_color(color)
                if color
                else MARRON_PERLA
                if seleccionado
                else ft.Colors.TRANSPARENT
            ),
            border=(
                ft.Border.all(2, MARRON_ACENTO)
                if seleccionado
                else self._borde_por_color(color, default=ft.Colors.GREY_400)
                if color
                else None
            ),
            content=ft.Row(
                tight=True,
                spacing=3,
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self._icono_marcado(visible=seleccionado, size=15),
                    ft.Text(
                        f"{texto_numero}{sufijo}",
                        color=self._texto_color(color),
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
            ),
        )

    def _libro_actual(self):
        for libro in self.libros:
            if libro["nombre"] == self.libro_actual:
                return libro

        return None

    def _capitulo_actual(self):
        libro = self._libro_actual()

        if not libro:
            return []

        indice = self.capitulo_actual - 1

        if indice < 0 or indice >= len(libro["capitulos"]):
            return []

        return libro["capitulos"][indice]

    def _render_lectura(self):
        self._boton_escuchar_capitulo = None
        self._cache_primer_resaltado = {}
        self._cache_partes_resaltado_palabras.clear()
        self._controles_versiculos.clear()
        self._controles_texto_lectura.clear()
        self._controles_tamano_lectura.clear()
        self._rangos_seleccion_lectura.clear()
        self.panel_lectura.controls.clear()
        self.panel_lectura.on_scroll = None

        if not self.libros:
            return

        if not self.modo_vista or self.modo_vista == "Portada":
            self.modo_vista = "Portada"
            self._render_portada_testamentos()
            return

        if self.modo_vista == "Concordancia":
            self._render_concordancia()
            return

        if self.modo_vista == "Mapas":
            self._render_mapas_biblia()
            return

        if self.modo_vista == "Contenido":
            self._render_contenido_biblia()
            return

        if self.modo_vista == "Grupos":
            self._render_grupos_testamento()
            return

        if self.modo_vista == "Libros":
            self._render_libros()
            return

        if self.modo_vista == "Capitulos":
            self._render_capitulos()
            return

        self._render_versiculos()

    def _tarjeta_entrada_testamento(self, testamento):
        antiguo = testamento == "antiguo"
        color = self._color_testamento(testamento)
        movil = self.responsive.is_mobile()
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=lambda e, t=testamento: self.seleccionar_testamento(t),
            content=ft.Container(
                width=320 if not movil else 270,
                height=280 if not movil else 250,
                padding=22 if not movil else 18,
                bgcolor=ft.Colors.with_opacity(0.18, color),
                border=ft.Border.all(2, color),
                border_radius=14,
                content=ft.Column(
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                    controls=[
                        ft.Text(
                            "ANTIGUO TESTAMENTO" if antiguo else "NUEVO TESTAMENTO",
                            weight=ft.FontWeight.BOLD,
                            color=color if antiguo else "#9B7D00",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Text(
                            "LEY · TORÁ · TANAJ" if antiguo else "EVANGELIOS · HISTORIA · EPÍSTOLAS · PROFECÍA",
                            size=11,
                            color=TEXTO_SECUNDARIO,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Image(
                            src="icono_tora.png" if antiguo else "icono_biblia.png",
                            width=160 if not movil else 140,
                            height=160 if not movil else 140,
                            fit=ft.BoxFit.CONTAIN,
                        ),
                    ],
                ),
            ),
        )

    def _render_portada_testamentos(self):
        alturas = [
            valor
            for valor in (
                getattr(self.page, "height", None),
                getattr(getattr(self.page, "window", None), "height", None),
            )
            if isinstance(valor, (int, float)) and valor > 0
        ]
        alto_portada = None
        if not self.responsive.is_mobile():
            alto_portada = max(480, min(alturas) - 150) if alturas else 580
        self.panel_lectura.controls.append(
            ft.Container(
                expand=True,
                height=alto_portada,
                alignment=ft.Alignment(0, 0),
                content=ft.Column(
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=22,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            wrap=True,
                            spacing=36,
                            run_spacing=18,
                            controls=[
                                self._tarjeta_entrada_testamento("antiguo"),
                                self._tarjeta_entrada_testamento("nuevo"),
                            ],
                        ),
                        ft.Row(
                            wrap=True,
                            spacing=10,
                            run_spacing=10,
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=[
                                self._boton_recurso_portada(
                                    "CONCORDANCIA", ft.Icons.MANAGE_SEARCH,
                                    self.abrir_concordancia,
                                ),
                                self._boton_recurso_portada(
                                    "MAPAS", ft.Icons.MAP_OUTLINED,
                                    self.abrir_mapas_biblia,
                                ),
                                self._boton_recurso_portada(
                                    "IMÁGENES", ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED,
                                    self.abrir_biblioteca_imagenes,
                                ),
                                self._boton_recurso_portada(
                                    "CONTENIDO", ft.Icons.MENU_BOOK,
                                    self.abrir_contenido_biblia,
                                ),
                            ],
                        ),
                        ft.Container(
                            margin=ft.Margin(top=8),
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.CENTER,
                                controls=[
                                    self._boton_recurso_portada(
                                        "NOTAS",
                                        ft.Icons.NOTE_ALT_OUTLINED,
                                        self.dialog_notas_biblia,
                                    ),
                                ],
                            ),
                        ),
                    ],
                ),
            )
        )

    def _boton_recurso_portada(self, texto, icono, accion):
        return ft.GestureDetector(
            tooltip=f"Abrir {texto.lower()}",
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=accion,
            content=ft.Container(
                padding=ft.Padding(left=16, top=10, right=16, bottom=10),
                bgcolor=ft.Colors.WHITE,
                border=ft.Border.all(1, MARRON_BORDE),
                border_radius=24,
                content=ft.Row(
                    tight=True,
                    spacing=7,
                    controls=[
                        ft.Icon(icono, color=MARRON_ACENTO),
                        ft.Text(
                            texto,
                            weight=ft.FontWeight.BOLD,
                            color=MARRON_ACENTO,
                        ),
                    ],
                ),
            ),
        )

    def abrir_concordancia(self, e=None):
        self._limpiar_seleccion_transitoria()
        self.modo_vista = "Concordancia"
        self.testamento_actual = None
        self.grupo_actual = None
        self._refrescar_estructura()

    def abrir_mapas_biblia(self, e=None):
        self._limpiar_seleccion_transitoria()
        self.modo_vista = "Mapas"
        self.testamento_actual = None
        self.grupo_actual = None
        self._refrescar_estructura()

    def abrir_contenido_biblia(self, e=None):
        self._limpiar_seleccion_transitoria()
        self.modo_vista = "Contenido"
        self.testamento_actual = None
        self.grupo_actual = None
        self._refrescar_estructura()

    def abrir_biblioteca_imagenes(self, e=None):
        self._limpiar_seleccion_transitoria()
        if self.imagen_versiculo_service is None:
            self.imagen_versiculo_service = ImagenVersiculoService()
        servicio = self.imagen_versiculo_service
        predeterminada = servicio.cargar_predeterminada()
        dialogo = None

        def cerrar_y_abrir(accion):
            self._cerrar_flotante_biblia(dialogo)
            accion()

        contenido = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=18,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text(
                    "Elija cómo desea crear la lámina bíblica.",
                    color=TEXTO_SECUNDARIO,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.OutlinedButton(
                    "Agregar y ver imágenes",
                    icon=ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED,
                    on_click=lambda e: self._abrir_gestor_biblioteca_laminas(),
                ),
                ft.ElevatedButton(
                    "Detallado",
                    icon=ft.Icons.TUNE,
                    on_click=lambda e: cerrar_y_abrir(
                        lambda: self.abrir_creador_imagen_versiculo(
                            modo="detallado"
                        )
                    ),
                ),
                ft.ElevatedButton(
                    "Predeterminado",
                    icon=ft.Icons.AUTO_AWESOME,
                    disabled=predeterminada is None,
                    on_click=lambda e: cerrar_y_abrir(
                        lambda: self.abrir_creador_imagen_versiculo(
                            modo="predeterminado"
                        )
                    ),
                ),
                ft.Container(
                    padding=12,
                    border=ft.Border.all(1, MARRON_BORDE),
                    border_radius=12,
                    content=ft.Row(
                        controls=[
                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE_OUTLINE
                                if predeterminada
                                else ft.Icons.WARNING_AMBER_ROUNDED,
                                color=MARRON_ACENTO,
                            ),
                            ft.Text(
                                "Configuración predeterminada lista."
                                if predeterminada
                                else "Configure una imagen y el estilo antes de usar el modo predeterminado.",
                                expand=True,
                                color=TEXTO_SECUNDARIO,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.SETTINGS,
                                tooltip="Configurar valores predeterminados",
                                on_click=lambda e: cerrar_y_abrir(
                                    lambda: self.abrir_creador_imagen_versiculo(
                                        modo="configuracion"
                                    )
                                ),
                            ),
                        ],
                    ),
                ),
            ],
        )
        dialogo = self._crear_flotante_biblia(
            "Diseño de lámina bíblica",
            contenido,
            [ft.TextButton("Cerrar", on_click=lambda e: self._cerrar_flotante_biblia(dialogo))],
            ancho=520,
            alto=620,
        )
        self._abrir_flotante_biblia(dialogo)

    def _cargar_imagen_biblioteca_laminas(self, al_cargar=None):
        if self.imagen_versiculo_service is None:
            self.imagen_versiculo_service = ImagenVersiculoService()
        servicio = self.imagen_versiculo_service

        async def cargar():
            picker = ArchivoLocalService._picker(self.page)
            try:
                archivos = await picker.pick_files(
                    dialog_title="Agregar imagen a la biblioteca",
                    file_type=ft.FilePickerFileType.IMAGE,
                    allow_multiple=False,
                    with_data=True,
                )
                if not archivos:
                    return
                archivo = archivos[0]
                if archivo.path:
                    destino = servicio.importar(archivo.path)
                elif getattr(archivo, "bytes", None):
                    destino = servicio.importar_datos(archivo.bytes, archivo.name)
                else:
                    raise ValueError("No se pudo leer la imagen seleccionada.")
                self._snack("Imagen agregada correctamente.")
                if callable(al_cargar):
                    al_cargar(destino)
            except (OSError, ValueError) as error:
                self._snack(str(error))

        try:
            self.page.run_task(cargar)
        except (RuntimeError, AssertionError, AttributeError):
            self._snack("No se pudo abrir el selector de imágenes.")

    def _abrir_gestor_biblioteca_laminas(self):
        if self.imagen_versiculo_service is None:
            self.imagen_versiculo_service = ImagenVersiculoService()
        servicio = self.imagen_versiculo_service
        biblioteca = ft.Row(wrap=True, spacing=8, run_spacing=8)

        def eliminar(ruta):
            try:
                era_predeterminada = servicio.cargar_predeterminada()
                era_predeterminada = bool(
                    era_predeterminada
                    and Path(era_predeterminada["fondo"]) == Path(ruta)
                )
                servicio.eliminar(ruta)
                renderizar()
                self._snack(
                    "Imagen eliminada. Configure otra imagen predeterminada."
                    if era_predeterminada
                    else "Imagen eliminada."
                )
            except (OSError, ValueError) as error:
                self._snack(str(error))

        def renderizar(nueva=None):
            predeterminada = servicio.cargar_predeterminada()
            ruta_predeterminada = (
                Path(predeterminada["fondo"]) if predeterminada else None
            )
            biblioteca.controls.clear()
            for ruta in servicio.listar():
                es_predeterminada = ruta_predeterminada == Path(ruta)
                biblioteca.controls.append(
                    ft.Container(
                        width=152,
                        padding=5,
                        border_radius=10,
                        border=ft.Border.all(
                            3 if es_predeterminada else 1,
                            MARRON_ACENTO if es_predeterminada else MARRON_BORDE,
                        ),
                        content=ft.Column(
                            tight=True,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Container(
                                    width=140,
                                    height=220,
                                    alignment=ft.Alignment(0, 0),
                                    bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.BLACK),
                                    border_radius=8,
                                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                                    content=ft.Image(
                                        src=ruta.read_bytes() if self.page.web else str(ruta),
                                        width=140,
                                        height=220,
                                        fit=ft.BoxFit.CONTAIN,
                                    ),
                                ),
                                ft.Text(
                                    "PREDETERMINADA" if es_predeterminada else ruta.name,
                                    size=10,
                                    weight=(
                                        ft.FontWeight.BOLD
                                        if es_predeterminada
                                        else ft.FontWeight.NORMAL
                                    ),
                                    color=MARRON_ACENTO,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_size=18,
                                    tooltip="Eliminar de la biblioteca",
                                    visible=not servicio.es_plantilla_incluida(ruta),
                                    on_click=lambda e, valor=ruta: eliminar(valor),
                                ),
                            ],
                        ),
                    )
                )
            if not biblioteca.controls:
                biblioteca.controls.append(
                    ft.Text("Todavía no hay imágenes guardadas.", color=TEXTO_SECUNDARIO)
                )
            try:
                biblioteca.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass

        contenido = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=12,
            controls=[
                ft.OutlinedButton(
                    "Subir nueva imagen",
                    icon=ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED,
                    on_click=lambda e: self._cargar_imagen_biblioteca_laminas(renderizar),
                ),
                ft.Text(
                    "Aquí puede revisar todas las imágenes guardadas.",
                    color=TEXTO_SECUNDARIO,
                ),
                biblioteca,
            ],
        )
        dialogo = self._crear_flotante_biblia(
            "Biblioteca de imágenes",
            contenido,
            [ft.TextButton("Cerrar", on_click=lambda e: self._cerrar_flotante_biblia(dialogo))],
            ancho=680,
            alto=720,
        )
        renderizar()
        self._abrir_flotante_biblia(dialogo)

    def _abrir_mapa_biblia(self, mapa):
        es_movil = self.responsive.width() < 700
        ancho = max(260, min(1050, self.responsive.width() - (28 if es_movil else 120)))
        alto_pantalla = getattr(self.page, "height", None) or 760
        alto = max(320, min(760, alto_pantalla - (100 if es_movil else 150)))

        def cerrar(e=None):
            self._cerrar_dialogo_biblia(dialog)

        imagen_mapa = ft.Image(
            src=mapa["archivo"],
            fit=ft.BoxFit.CONTAIN,
        )

        def descargar(e=None):
            descargar_archivo(
                self.page,
                mapa["ruta"],
                f"Guardar {mapa['titulo']}",
            )

        def abrir_zoom(e=None):
            dialogo_zoom = ft.AlertDialog(
                modal=False,
                title=ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.ZOOM_IN, color=MARRON_ACENTO),
                        ft.Text("Ampliar o achicar mapa", expand=True),
                    ]
                ),
                content=ft.Container(
                    width=ancho,
                    height=alto,
                    bgcolor="#F5F2EC",
                    border_radius=12,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    content=ft.InteractiveViewer(
                        min_scale=0.8,
                        max_scale=4,
                        pan_enabled=True,
                        scale_enabled=True,
                        constrained=True,
                        boundary_margin=80,
                        content=ft.Image(
                            src=mapa["archivo"],
                            fit=ft.BoxFit.CONTAIN,
                        ),
                    ),
                ),
                actions=[
                    ft.TextButton(
                        "Cerrar",
                        on_click=lambda ev: self._cerrar_dialogo_biblia(dialogo_zoom),
                    )
                ],
                inset_padding=ft.Padding(8, 8, 8, 8) if es_movil else ft.Padding(28, 28, 28, 28),
            )
            self._abrir_dialogo_biblia(dialogo_zoom)

        dialog = ft.AlertDialog(
            modal=False,
            title=ft.Row(
                controls=[
                    ft.Text(mapa["titulo"], expand=True, weight=ft.FontWeight.BOLD),
                    ft.PopupMenuButton(
                        icon=ft.Icons.HANDYMAN_OUTLINED,
                        tooltip="Herramientas del mapa",
                        items=[
                            ft.PopupMenuItem(
                                "Ampliar o achicar",
                                icon=ft.Icons.ZOOM_IN,
                                on_click=abrir_zoom,
                            ),
                            ft.PopupMenuItem(
                                "Descargar",
                                icon=ft.Icons.DOWNLOAD,
                                on_click=descargar,
                            ),
                        ],
                    ),
                ],
            ),
            content=ft.Container(
                width=ancho,
                height=alto,
                bgcolor="#F5F2EC",
                border_radius=12,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                content=ft.InteractiveViewer(
                    min_scale=0.8,
                    max_scale=4,
                    content=imagen_mapa,
                ),
            ),
            actions=[
                ft.TextButton("Descargar", icon=ft.Icons.DOWNLOAD, on_click=descargar),
                ft.TextButton("Cerrar", on_click=cerrar),
            ],
            inset_padding=ft.Padding(8, 8, 8, 8) if es_movil else ft.Padding(28, 28, 28, 28),
        )
        self._abrir_dialogo_biblia(dialog)

    def _render_mapas_biblia(self):
        mapas = ContenidoBibliaService.mapas()
        self.panel_lectura.controls.append(
            ft.Text("Mapas bíblicos", size=24, weight=ft.FontWeight.BOLD, color=MARRON_ACENTO)
        )
        if not mapas:
            self.panel_lectura.controls.append(ft.Text("No hay mapas disponibles."))
            return
        movil = self.responsive.is_mobile()

        def tarjeta_mapa(mapa):
            abrir = ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                tooltip=f"Ampliar {mapa['titulo']}",
                on_tap=lambda e, item=mapa: self._abrir_mapa_biblia(item),
                content=ft.Column(
                    expand=True,
                    spacing=8,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            expand=True,
                            content=ft.Image(
                                src=mapa["archivo"],
                                fit=ft.BoxFit.CONTAIN,
                            ),
                        ),
                        ft.Text(
                            mapa["titulo"],
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
            )
            return ft.Container(
                width=280 if movil else 320,
                height=280 if movil else 310,
                padding=10,
                bgcolor=ft.Colors.WHITE,
                border=ft.Border.all(1, MARRON_BORDE),
                border_radius=14,
                content=ft.Column(
                    spacing=5,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        abrir,
                        ft.IconButton(
                            icon=ft.Icons.DOWNLOAD,
                            tooltip="Descargar mapa",
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_click=lambda e, item=mapa: descargar_archivo(
                                self.page,
                                item["ruta"],
                                f"Guardar {item['titulo']}",
                            ),
                        ),
                    ],
                ),
            )

        self.panel_lectura.controls.append(
            ft.Row(
                wrap=True,
                spacing=12,
                run_spacing=12,
                alignment=ft.MainAxisAlignment.CENTER,
                controls=[
                    tarjeta_mapa(mapa)
                    for mapa in mapas
                ],
            )
        )

    def _render_contenido_biblia(self):
        for bloque in ContenidoBibliaService.bloques():
            tipo = bloque.get("type")
            if tipo == "title":
                self.panel_lectura.controls.append(
                    ft.Text(bloque.get("title", ""), size=26, weight=ft.FontWeight.BOLD, color=MARRON_ACENTO)
                )
            elif tipo == "testament":
                self.panel_lectura.controls.append(
                    ft.Container(
                        margin=ft.Margin(top=12, bottom=2),
                        content=ft.Text(bloque.get("title", ""), size=22, weight=ft.FontWeight.BOLD, color=MARRON_ACENTO),
                    )
                )
            elif tipo == "section":
                self.panel_lectura.controls.append(
                    ft.Text(bloque.get("title", ""), size=18, weight=ft.FontWeight.BOLD, color=TEXTO_PRINCIPAL)
                )
            elif tipo == "book":
                self.panel_lectura.controls.append(
                    ft.Container(
                        padding=12,
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, MARRON_BORDE),
                        border_radius=12,
                        content=ft.Column(
                            tight=True,
                            spacing=6,
                            controls=[
                                ft.Text(bloque.get("title", ""), weight=ft.FontWeight.BOLD, color=MARRON_ACENTO),
                                ft.Text(bloque.get("text", ""), selectable=True, color=TEXTO_PRINCIPAL),
                            ],
                        ),
                    )
                )
            elif bloque.get("text"):
                self.panel_lectura.controls.append(
                    ft.Text(bloque.get("text", ""), selectable=True, color=TEXTO_PRINCIPAL)
                )

    def _normalizar_abreviatura_concordancia(self, texto):
        texto = unicodedata.normalize("NFD", str(texto or "").lower())
        texto = "".join(
            caracter for caracter in texto
            if unicodedata.category(caracter) != "Mn"
        )
        return re.sub(r"[^a-z0-9]", "", texto)

    def _libro_desde_abreviatura_concordancia(self, abreviatura):
        buscada = self._normalizar_abreviatura_concordancia(abreviatura)
        for indice, abreviatura_conocida in enumerate(ABREVIATURAS_CONCORDANCIA):
            if self._normalizar_abreviatura_concordancia(abreviatura_conocida) == buscada:
                if indice < len(self.libros):
                    return self.libros[indice].get("nombre")
        return None

    def _abrir_referencia_concordancia(self, abreviatura, referencia):
        libro = self._libro_desde_abreviatura_concordancia(abreviatura)
        coincidencia = re.search(r"(\d+)\s*[\.:]\s*(\d+)", str(referencia or ""))
        if not libro or not coincidencia:
            self._snack("No se pudo ubicar esta referencia en la Biblia.")
            return
        capitulo = int(coincidencia.group(1))
        versiculo = int(coincidencia.group(2))
        self.ir_a_verso_clave(verso_id(libro, capitulo, versiculo))

    def _dialog_entrada_concordancia(self, entrada):
        palabra = str(entrada.get("palabra") or "Entrada")
        lista = ft.ListView(spacing=8, padding=2, expand=True)
        dialog_ref = {"control": None}

        def abrir_referencia(abreviatura, referencia):
            dialogo = dialog_ref["control"]
            if dialogo is not None:
                self._cerrar_dialogo_biblia(dialogo)
            self._abrir_referencia_concordancia(abreviatura, referencia)

        for bloque in entrada.get("contenido", []):
            texto = str(bloque.get("texto_original") or "").replace("**", "")
            referencias = bloque.get("referencias", []) if isinstance(bloque, dict) else []
            controles = [
                ft.Text(
                    texto,
                    selectable=True,
                    color=TEXTO_PRINCIPAL,
                    font_family=FUENTE_LECTURA_BIBLIA,
                )
            ]
            if referencias:
                controles.append(
                    ft.Row(
                        wrap=True,
                        spacing=4,
                        run_spacing=4,
                        controls=[
                            ft.TextButton(
                                f"{referencia.get('libro', '')} {referencia.get('referencia', '')}",
                                icon=ft.Icons.MENU_BOOK_OUTLINED,
                                on_click=lambda e, libro=referencia.get("libro"), ref=referencia.get("referencia"):
                                    abrir_referencia(libro, ref),
                            )
                            for referencia in referencias
                        ],
                    )
                )
            lista.controls.append(
                ft.Container(
                    padding=10,
                    bgcolor=ft.Colors.WHITE,
                    border=ft.Border.all(1, BORDE_SUAVE),
                    border_radius=10,
                    content=ft.Column(tight=True, spacing=6, controls=controles),
                )
            )

        def cerrar(e=None):
            self._cerrar_dialogo_biblia(dialog)

        dialog = ft.AlertDialog(
            modal=False,
            title=self._titulo_seccion(palabra, ft.Icons.MANAGE_SEARCH, MARRON_ACENTO),
            content=ft.Container(
                width=370 if self.responsive.is_mobile() else 720,
                height=440 if self.responsive.is_mobile() else 560,
                content=lista,
            ),
            actions=[ft.TextButton("Cerrar", on_click=cerrar)],
        )
        dialog_ref["control"] = dialog
        self._abrir_dialogo_biblia(dialog)

    def _render_concordancia(self):
        letras = [chr(codigo) for codigo in range(ord("A"), ord("Z") + 1)]
        resultados = ft.Column(spacing=7)
        contador = ft.Text(size=11, color=TEXTO_SECUNDARIO)

        campo_busqueda = ft.TextField(
            label="Buscar palabra en la concordancia",
            value=self.concordancia_consulta,
            prefix_icon=ft.Icons.SEARCH,
            dense=True,
            on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
        )
        selector_letra = ft.Dropdown(
            label="Letra",
            value=self.concordancia_letra or "Todas",
            width=110,
            dense=True,
            options=[ft.dropdown.Option("Todas")] + [ft.dropdown.Option(letra) for letra in letras],
        )

        def actualizar(e=None):
            self.concordancia_consulta = str(campo_busqueda.value or "").strip()
            self.concordancia_letra = "" if selector_letra.value == "Todas" else str(selector_letra.value or "")
            resultados.controls.clear()
            encontrados = ConcordanciaService.buscar(
                self.concordancia_consulta,
                None if self.concordancia_consulta else self.concordancia_letra,
                limite=100,
            )
            contador.value = f"{len(encontrados)} resultados visibles"
            if not encontrados:
                resultados.controls.append(
                    ft.Text("No se encontraron entradas.", color=TEXTO_SECUNDARIO)
                )
            for entrada in encontrados:
                palabra = str(entrada.get("palabra") or "")
                resultados.controls.append(
                    ft.GestureDetector(
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap=lambda ev, item=entrada: self._dialog_entrada_concordancia(item),
                        content=ft.Container(
                            padding=ft.Padding(left=12, top=8, right=8, bottom=8),
                            bgcolor=ft.Colors.WHITE,
                            border=ft.Border.all(1, BORDE_SUAVE),
                            border_radius=10,
                            content=ft.Row(
                                controls=[
                                    ft.Text(palabra, expand=True, weight=ft.FontWeight.BOLD, color=TEXTO_PRINCIPAL),
                                    ft.Icon(ft.Icons.CHEVRON_RIGHT, color=TEXTO_SECUNDARIO),
                                ],
                            ),
                        ),
                    )
                )
            if e is not None:
                try:
                    resultados.update()
                    contador.update()
                except (RuntimeError, AssertionError, AttributeError):
                    pass

        campo_busqueda.on_change = actualizar
        selector_letra.on_select = actualizar
        actualizar()

        self.panel_lectura.controls.extend(
            [
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(ft.Icons.MANAGE_SEARCH, size=32, color=MARRON_ACENTO),
                        ft.Column(
                            expand=True,
                            spacing=2,
                            controls=[
                                ft.Text("Concordancia bíblica", size=22, weight=ft.FontWeight.BOLD),
                                ft.Text("Reina-Valera 1960", size=11, color=TEXTO_SECUNDARIO),
                            ],
                        ),
                    ],
                ),
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[ft.Container(expand=True, content=campo_busqueda), selector_letra],
                ),
                contador,
                resultados,
            ]
        )

    def _render_grupos_testamento(self):
        grupos = GRUPOS_BIBLIA.get(self.testamento_actual, ())
        tarjetas = [self._tarjeta_grupo(*grupo) for grupo in grupos]
        if self.testamento_actual == "nuevo" and self._puede("biblia_cordero"):
            tarjetas.append(self._tarjeta_acceso_palabras_cordero())
        self.panel_lectura.controls.append(
            ft.Text("Seleccione una sección", size=18, weight=ft.FontWeight.BOLD, color=self._color_testamento())
        )
        self.panel_lectura.controls.append(
            ft.Row(
                wrap=True,
                spacing=16,
                run_spacing=16,
                controls=tarjetas,
            )
        )

    def _tarjeta_acceso_palabras_cordero(self):
        color = COLOR_NUEVO_TESTAMENTO
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=lambda e: self.dialog_palabras_cordero(),
            content=ft.Container(
                width=160 if not self.responsive.is_mobile() else 122,
                height=112,
                padding=9,
                alignment=ft.Alignment(0, 0),
                bgcolor=ft.Colors.with_opacity(0.22, color),
                border=ft.Border.all(2, color),
                border_radius=10,
                content=ft.Column(
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4,
                    controls=[
                        ft.Icon(
                            ft.Icons.RECORD_VOICE_OVER,
                            size=22,
                            color=COLOR_PALABRAS_CORDERO,
                        ),
                        ft.Text(
                            "PALABRAS DEL CORDERO",
                            size=11 if self.responsive.is_mobile() else 12,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                            color=TEXTO_PRINCIPAL,
                        ),
                        ft.Text(
                            "Acceso a las palabras en rojo",
                            size=9,
                            text_align=ft.TextAlign.CENTER,
                            color=TEXTO_SECUNDARIO,
                        ),
                        ft.Text(
                            "2032 referencias",
                            size=9,
                            color=TEXTO_SECUNDARIO,
                        ),
                    ],
                ),
            ),
        )

    def _tarjeta_grupo(self, codigo, titulo, subtitulo, indices):
        color = self._color_testamento()
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=lambda e, c=codigo: self.seleccionar_grupo(c),
            content=ft.Container(
                width=205 if not self.responsive.is_mobile() else 150,
                height=150,
                padding=14,
                alignment=ft.Alignment(0, 0),
                bgcolor=ft.Colors.with_opacity(0.22, color),
                border=ft.Border.all(2, color),
                border_radius=10,
                content=ft.Column(
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=7,
                    controls=[
                        ft.Text(codigo, size=18, weight=ft.FontWeight.BOLD, color=TEXTO_PRINCIPAL),
                        ft.Text(titulo, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER, color=TEXTO_PRINCIPAL),
                        ft.Text(subtitulo, size=11, text_align=ft.TextAlign.CENTER, color=TEXTO_SECUNDARIO),
                        ft.Text(f"{len(indices)} libros", size=10, color=TEXTO_SECUNDARIO),
                    ],
                ),
            ),
        )

    def _libros_grupo_actual(self):
        for codigo, _titulo, _subtitulo, indices in GRUPOS_BIBLIA.get(self.testamento_actual, ()):
            if codigo == self.grupo_actual:
                return [self.libros[i] for i in indices if i < len(self.libros)]
        return []

    def _render_libros(self):
        self.panel_lectura.controls.append(
            ft.Text(
                "Seleccione un libro",
                weight=ft.FontWeight.BOLD,
            )
        )

        self.panel_lectura.controls.append(
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                controls=[
                    self._tarjeta_libro(libro)
                    for libro in self._libros_grupo_actual()
                ],
            )
        )

    def _tooltip_detalle_libro(self, nombre):
        if self.responsive.is_mobile():
            return None
        detalle = ContenidoBibliaService.detalle_libro(nombre)
        if not detalle:
            return None
        return ft.Tooltip(
            message=f"{nombre}\n\n{detalle}",
            wait_duration=650,
            show_duration=120000,
            exit_duration=180,
            prefer_below=True,
            padding=14,
            bgcolor="#FFF8EA",
            text_style=ft.TextStyle(size=13, color=TEXTO_PRINCIPAL),
            size_constraints=ft.BoxConstraints(max_width=430),
            mouse_cursor=ft.MouseCursor.CLICK,
        )

    def _tarjeta_libro(self, libro):
        nombre = libro["nombre"]
        movil = self.responsive.is_mobile()
        clave = self._clave_libro(nombre)
        color = self._color_libro_resaltado(nombre)
        fondo = self._hex_color(color, self._fondo_tarjeta_biblia())
        texto_color = self._texto_color(color)
        seleccionado = self._esta_marcado_para_color(clave)

        borde = (
            ft.Border.all(2, MARRON_ACENTO)
            if seleccionado
            else self._borde_por_color(
                color,
                default=ft.Colors.GREY_300,
                ancho=1,
            )
        )

        def doble_click_libro(e, libro_nombre=nombre):
            self.codificar_libro_biblia(libro_nombre)

        def tocar_libro(e, libro_nombre=nombre):
            self.ir_a_libro(libro_nombre)

        def abrir_paleta_libro(e, libro_nombre=nombre):
            self.seleccionar_libro_para_color(libro_nombre)

        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            tooltip=self._tooltip_detalle_libro(nombre),
            on_tap=tocar_libro,
            on_double_tap=doble_click_libro,
            on_long_press=abrir_paleta_libro,
            content=ft.Container(
                width=104 if movil else 124,
                height=78,
                bgcolor=fondo,
                border=borde,
                border_radius=12,
                padding=6,
                alignment=ft.Alignment(0, 0),
                content=ft.Text(
                    f"{nombre}\n{len(libro['capitulos'])} capítulos",
                    color=texto_color,
                    weight=ft.FontWeight.BOLD,
                    size=11 if movil else 12,
                    text_align=ft.TextAlign.CENTER,
                    max_lines=3,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ),
        )

    def _render_capitulos(self):
        libro = self._libro_actual()

        if not libro:
            return

        self.panel_lectura.controls.append(self._encabezado_libro_capitulos(libro))

        self.panel_lectura.controls.append(
            ft.Row(
                wrap=True,
                spacing=10,
                run_spacing=10,
                controls=[
                    self._tarjeta_capitulo_lista(
                        libro["nombre"],
                        indice,
                    )
                    for indice in range(1, len(libro["capitulos"]) + 1)
                ],
            )
        )

    def _encabezado_libro_capitulos(self, libro):
        nombre = libro["nombre"]
        clave = self._clave_libro(nombre)
        color = self.resaltados.get(clave)
        seleccionado = self._esta_marcado_para_color(clave)

        def tocar_libro(e=None):
            self.seleccionar_libro_para_color(nombre)

        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            tooltip=self._tooltip_detalle_libro(nombre),
            on_tap=tocar_libro,
            on_long_press=tocar_libro,
            content=ft.Container(
                padding=ft.Padding(left=12, top=10, right=10, bottom=10),
                border_radius=12,
                bgcolor=self._hex_color(color, self._fondo_tarjeta_biblia(seleccionado)),
                border=(
                    ft.Border.all(2, MARRON_ACENTO)
                    if seleccionado
                    else self._borde_por_color(color, default=BORDE_SUAVE, ancho=1)
                ),
                content=ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        self._icono_marcado(visible=seleccionado, size=16),
                        ft.Text(
                            f"{nombre}: capítulos",
                            expand=True,
                            weight=ft.FontWeight.BOLD,
                            color=self._texto_color(color),
                            font_family=FUENTE_LECTURA_BIBLIA,
                        ),
                    ],
                ),
            ),
        )

    def _tarjeta_capitulo_lista(self, libro, capitulo):
        clave = self._clave_capitulo(libro, capitulo)
        color = self._color_capitulo_directo(libro, capitulo)
        color_resuelto = color
        seleccionado = self._esta_marcado_para_color(clave)

        def tocar_capitulo(e=None):
            self.ir_a_capitulo(capitulo)

        def marcar_capitulo(e=None):
            self.marcar_para_colorear(clave, "Titulo del capitulo seleccionado.")

        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=tocar_capitulo,
            on_double_tap=lambda e, l=libro, c=capitulo:
                self.codificar_capitulo_biblia(l, c),
            on_long_press=marcar_capitulo,
            content=ft.Container(
                width=104 if self.responsive.is_mobile() else 124,
                height=78,
                padding=6,
                border_radius=12,
                bgcolor=self._hex_color(color_resuelto, self._fondo_tarjeta_biblia(seleccionado)),
                border=(
                    ft.Border.all(2, MARRON_ACENTO)
                    if seleccionado
                    else self._borde_por_color(color_resuelto, default=BORDE_SUAVE, ancho=1)
                ),
                alignment=ft.Alignment(0, 0),
                content=ft.Text(
                    f"C {capitulo}",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    color=self._texto_color(color_resuelto),
                    text_align=ft.TextAlign.CENTER,
                ),
            ),
        )


    def _texto_versiculo_visual(
        self,
        libro,
        capitulo,
        versiculo,
        texto,
        color_base,
        expand=True,
    ):
        texto = str(texto or "")
        rangos = self._rangos_palabras_cordero(
            libro,
            capitulo,
            versiculo,
            texto,
        )
        if not rangos:
            return ft.Text(
                texto,
                color=color_base,
                expand=expand,
            )

        return ft.Text(
            spans=[
                ft.TextSpan(
                    fragmento,
                    style=ft.TextStyle(
                        color=(COLOR_PALABRAS_CORDERO if es_cordero else color_base),
                        weight=ft.FontWeight.W_600 if es_cordero else None,
                    ),
                )
                for fragmento, es_cordero in self.palabras_jesus_service.fragmentar(
                    texto,
                    rangos,
                )
            ],
            expand=expand,
        )

    def _rangos_palabras_cordero(self, libro, capitulo, versiculo, texto):
        if not capitulo or not versiculo:
            return []
        texto = str(texto or "")
        try:
            texto_completo = self._texto_versiculo(libro, capitulo, versiculo)
        except (IndexError, KeyError, TypeError, ValueError):
            texto_completo = texto
        rangos = self.palabras_jesus_service.rangos(
            libro,
            capitulo,
            versiculo,
            texto_completo,
        )
        if texto == texto_completo:
            return rangos
        inicio_fragmento = texto_completo.find(texto)
        if inicio_fragmento < 0:
            return []
        fin_fragmento = inicio_fragmento + len(texto)
        return [
            (
                max(inicio, inicio_fragmento) - inicio_fragmento,
                min(fin, fin_fragmento) - inicio_fragmento,
            )
            for inicio, fin in rangos
            if inicio < fin_fragmento and fin > inicio_fragmento
        ]

    def _es_versiculo_palabras_cordero(
        self,
        libro,
        capitulo,
        versiculo,
        texto,
    ):
        return bool(
            self._rangos_palabras_cordero(
                libro,
                capitulo,
                versiculo,
                texto,
            )
        )

    def _versiculos_palabras_cordero(self):
        resultados = []

        for libro in self.libros or []:
            nombre_libro = libro.get("nombre", "")
            capitulos = libro.get("capitulos", [])

            for numero_capitulo, capitulo in enumerate(capitulos, start=1):
                for numero_versiculo, texto in enumerate(capitulo, start=1):
                    if not self._es_versiculo_palabras_cordero(
                        nombre_libro,
                        numero_capitulo,
                        numero_versiculo,
                        texto,
                    ):
                        continue

                    clave = verso_id(nombre_libro, numero_capitulo, numero_versiculo)
                    resultados.append(
                        {
                            "id": clave,
                            "libro": nombre_libro,
                            "capitulo": numero_capitulo,
                            "versiculo": numero_versiculo,
                            "referencia": f"{nombre_libro} {numero_capitulo}:{numero_versiculo}",
                            "texto": texto,
                        }
                    )

        return resultados

    def _versos_ordenados_para_compartir(self, ids=None):
        ids = set(ids or self.versos_compartir)
        resultados = []

        if not ids:
            return resultados

        for libro in self.libros or []:
            nombre_libro = libro.get("nombre", "")

            for numero_capitulo, capitulo in enumerate(libro.get("capitulos", []), start=1):
                for numero_versiculo, texto in enumerate(capitulo, start=1):
                    clave = verso_id(nombre_libro, numero_capitulo, numero_versiculo)

                    if clave in ids:
                        resultados.append(
                            {
                                "id": clave,
                                "libro": nombre_libro,
                                "capitulo": numero_capitulo,
                                "versiculo": numero_versiculo,
                                "referencia": f"{nombre_libro} {numero_capitulo}:{numero_versiculo}",
                                "texto": texto,
                            }
                        )

        return resultados








    def _actualizar_control_verso_multiple(self, evento, verso):
        try:
            contenedor = evento.control.content
            resaltado = self.resaltados.get(verso)
            seleccionado = self.verso_seleccionado == verso
            seleccionado_multiple = verso in self.versos_compartir
            verso_marcado = self._esta_marcado_para_color(verso)
            color_fondo = self._hex_color(resaltado)

            contenedor.bgcolor = (
                color_fondo
                if resaltado
                else "#FFF7D6"
                if seleccionado_multiple
                else MARRON_PERLA
                if seleccionado or verso_marcado
                else ft.Colors.WHITE
            )
            contenedor.border = ft.Border.all(
                2 if seleccionado or verso_marcado or seleccionado_multiple else 1,
                NARANJA_ACCENTO
                if seleccionado_multiple
                else MARRON_ACENTO
                if seleccionado or verso_marcado
                else BORDER_MARRON
                if self._es_blanco_borde(resaltado)
                else ft.Colors.GREY_300,
            )

            fila = contenedor.content
            if getattr(fila, "controls", None):
                fila.controls[0].visible = seleccionado_multiple

            contenedor.update()
        except Exception:
            self._refrescar_lectura_colores({verso})

    def tocar_versiculo(self, verso, evento=None):
        if self.modo_compartir_multiple:
            self.toggle_verso_compartir(verso, refrescar=False)

            if evento is not None:
                self._actualizar_control_verso_multiple(evento, verso)

            return

        self.dialog_acciones_numero_versiculo(verso, evento)

    def _boton_herramienta_verso(self, label, icon, on_click):
        return ft.Column(
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=4,
            controls=[
                ft.IconButton(icon=icon, icon_size=26, on_click=on_click,
                              style=ft.ButtonStyle(padding=ft.Padding(8, 8, 8, 8))),
                ft.Text(label, size=11, color=TEXTO_SECUNDARIO, text_align=ft.TextAlign.CENTER),
            ],
        )

    def dialog_acciones_numero_versiculo(self, verso, evento=None):
        if not verso:
            return

        if self.modo_compartir_multiple:
            self.tocar_versiculo(verso, evento)
            return

        self.verso_seleccionado = verso
        self.ultimo_verso_accionado = verso
        self.objetivos_color = {verso}
        self.objetivo_color = verso
        self._refrescar_lectura_colores({verso})
        self._limpiar_flotantes_biblia()

        bs_ref = {"control": None}
        guardado = {"ok": False}

        # Color original antes de cualquier cambio (para revertir si no se guarda)
        color_original = self.resaltados.get(verso)

        def _cerrar_hoja(e=None):
            bs = bs_ref["control"]
            if bs in self.page.overlay:
                self.page.overlay.remove(bs)
            self.verso_seleccionado = None
            self.objetivos_color.clear()
            self.objetivo_color = None
            self._refrescar_lectura_colores({verso})
            try:
                self.page.update()
            except Exception:
                pass

        def cerrar(e=None):
            # Si se cierra sin guardar, revertir el resaltado visual
            if not guardado["ok"]:
                if color_original is None:
                    self.resaltados.pop(verso, None)
                else:
                    self.resaltados[verso] = color_original
            _cerrar_hoja()

        async def cerrar_con_escape(e):
            cerrar(e)

        def comentar(e=None):
            _cerrar_hoja()
            guardado["ok"] = True  # no revertir al comentar
            self.verso_seleccionado = verso
            self.ultimo_verso_accionado = verso
            self.dialog_comentario_biblia(verso)

        def copiar_verso(e=None):
            texto_verso = self._texto_desde_clave_verso(verso)
            referencia = self._referencia_desde_clave_verso(verso)
            if texto_verso:
                guardado["ok"] = True
                _cerrar_hoja()
                copiar_al_portapapeles(self.page, f"{referencia} {texto_verso}")

        # Color seleccionado en el selector (previsualización, aún no persistido)
        color_seleccionado = {"valor": (
            self._normalizar_color(self.resaltados.get(verso))
            if self.resaltados.get(verso) and isinstance(self.resaltados.get(verso), str)
            else self.color_actual
        )}
        muestras_ref = {}

        def _actualizar_bordes_colores():
            for _n, _c in muestras_ref.items():
                _c.border = ft.Border.all(
                    2.5 if _n == color_seleccionado["valor"] else 1,
                    BORDER_MARRON if self._es_blanco_borde(_n) else TEXTO_PRINCIPAL,
                )
            try:
                for _c in muestras_ref.values():
                    _c.update()
            except Exception:
                pass

        def aplicar_color_verso(nombre_color):
            def _aplicar(e=None):
                nombre = self._normalizar_color(nombre_color)
                color_seleccionado["valor"] = nombre
                guardado["ok"] = True
                self.color_actual = nombre
                self.resaltados[verso] = nombre
                self._programar_guardado_resaltados()
                self._refrescar_lectura_colores({verso})
                _cerrar_hoja()
            return _aplicar

        def despintar_verso(e=None):
            guardado["ok"] = True
            _cerrar_hoja()
            self.quitar_resaltado_verso(verso)

        def _hacer_muestra_verso(nombre, color_hex):
            cont = ft.Container(
                width=36,
                height=36,
                border_radius=18,
                bgcolor=color_hex,
                tooltip=nombre,
                border=ft.Border.all(
                    2.5 if nombre == color_seleccionado["valor"] else 1,
                    BORDER_MARRON if self._es_blanco_borde(nombre) else TEXTO_PRINCIPAL,
                ),
            )
            muestras_ref[nombre] = cont
            return ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=aplicar_color_verso(nombre),
                content=cont,
            )

        muestras_verso = [
            _hacer_muestra_verso(nombre, color_hex)
            for nombre, color_hex in COLORES_RESALTADO.items()
        ]

        async def abrir_voz(e):
            cerrar()
            await self._abrir_voz_biblia(verso=verso)

        async def escuchar_verso(e):
            cerrar()
            await self._reproducir_toma_lectura(libro, numero_libro, capitulo, numero_verso)

        async def mostrar_escucha_disponible():
            try:
                tomas = await servicio_voz_biblia(self.page).ejecutar("listar", libro=numero_libro, capitulo=capitulo)
            except Exception:
                return
            if bs in self.page.overlay and numero_verso in (tomas or ()):
                acciones.controls.append(self._boton_herramienta_verso("Escuchar", ft.Icons.PLAY_ARROW, escuchar_verso))
                acciones.update()

        voz_disponible = voz_biblia_disponible(self.page)
        acciones = ft.Row(
            wrap=True, spacing=5, alignment=ft.MainAxisAlignment.SPACE_AROUND,
            controls=[
                self._boton_herramienta_verso("Copiar", ft.Icons.COPY_OUTLINED, copiar_verso),
                self._boton_herramienta_verso("QR", ft.Icons.QR_CODE, lambda e: (cerrar(), abrir_qr_biblia(self, verso))),
                self._boton_herramienta_verso("Crear imagen", ft.Icons.IMAGE_OUTLINED, lambda e: (cerrar(), self.abrir_creador_imagen_versiculo(verso))),
                self._boton_herramienta_verso("Despintar", ft.Icons.FORMAT_COLOR_RESET, despintar_verso),
            ],
        )
        if voz_disponible:
            libro, capitulo, numero_verso = self._desarmar_clave_verso(verso)
            numero_libro = next((i for i, item in enumerate(self.libros, 1) if item["nombre"] == libro), None)
            acciones.controls.append(self._boton_herramienta_verso("Mi voz", ft.Icons.MIC, abrir_voz))

        bs = ft.Container(
            data="biblia_flotante",
            left=0, right=0, top=0, bottom=0,
            alignment=ft.Alignment.BOTTOM_CENTER,
            bgcolor=ft.Colors.BLACK54,
            on_click=cerrar,
            content=ft.Container(
                width=min(640, self.responsive.width()),
                padding=ft.Padding(left=20, top=16, right=20, bottom=24),
                border_radius=ft.BorderRadius.only(top_left=24, top_right=24),
                bgcolor=ft.Colors.SURFACE,
                on_click=lambda e: None,
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(
                                    self._referencia_desde_clave_verso(verso),
                                    size=16,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXTO_PRINCIPAL,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.CLOSE,
                                    icon_size=20,
                                    on_click=cerrar,
                                ),
                            ],
                        ),
                        ft.Row(
                            wrap=True,
                            spacing=10,
                            run_spacing=10,
                            controls=muestras_verso,
                        ),
                        ft.Divider(height=1, color=BORDE_SUAVE),
                        acciones,
                    ],
                ),
            ),
        )
        bs._cerrar_al_presionar_esc = cerrar_con_escape
        bs_ref["control"] = bs
        self.page.overlay.append(bs)
        self.page.update()
        if voz_disponible and numero_libro and capitulo and numero_verso:
            self.page.run_task(mostrar_escucha_disponible)

    def _rango_versiculos_valido(self, claves):
        """Acepta un versículo o un tramo continuo dentro del mismo libro."""
        versos = self._versos_ordenados_para_compartir(claves)
        if not versos:
            return False
        if len({item["libro"] for item in versos}) != 1:
            return False
        libro = versos[0]["libro"]
        todos = []
        datos_libro = next(
            (item for item in self.libros if item.get("nombre") == libro), {}
        )
        for capitulo, textos in enumerate(datos_libro.get("capitulos") or [], start=1):
            for versiculo, _texto in enumerate(textos, start=1):
                todos.append(verso_id(libro, capitulo, versiculo))
        elegidos = [item["id"] for item in versos]
        try:
            inicio = todos.index(elegidos[0])
        except ValueError:
            return False
        return todos[inicio:inicio + len(elegidos)] == elegidos

    @staticmethod
    def _referencia_rango_imagen(versos):
        if not versos:
            return ""
        primero, ultimo = versos[0], versos[-1]
        if len(versos) == 1:
            return primero["referencia"]
        if primero["capitulo"] == ultimo["capitulo"]:
            return (
                f"{primero['libro']} {primero['capitulo']}:"
                f"{primero['versiculo']}-{ultimo['versiculo']}"
            )
        return (
            f"{primero['libro']} {primero['capitulo']}:{primero['versiculo']}-"
            f"{ultimo['capitulo']}:{ultimo['versiculo']}"
        )

    def abrir_creador_imagen_versiculo(self, verso_inicial=None, modo="predeterminado"):
        if self.imagen_versiculo_service is None:
            self.imagen_versiculo_service = ImagenVersiculoService()
        servicio_imagen = self.imagen_versiculo_service
        modo = str(modo or "predeterminado").lower()
        predeterminada = servicio_imagen.cargar_predeterminada()
        if modo == "predeterminado" and predeterminada is None:
            self._snack(
                "Primero configure una imagen y un estilo predeterminados desde el botón IMÁGENES."
            )
            return None
        valores_iniciales = predeterminada or {
            "fondo": None,
            "fuente": "lora",
            "color": "blanco",
            "tamano_texto": 52,
            "tamano_cita": 30,
            "incluir_sello": True,
        }
        seleccion = {
            "libros": [],
            "capitulos": [],
            "versiculos": [verso_inicial] if verso_inicial else [],
        }
        estado = {
            "fondo": valores_iniciales.get("fondo") if modo in {"predeterminado", "configuracion"} else None,
            "salida": None,
            "paso": 4 if modo == "predeterminado" and verso_inicial else (2 if modo == "configuracion" else 1),
            "retorno_final": False,
        }
        resumen = ft.Text(size=12, color=TEXTO_SECUNDARIO)
        estado_visible = ft.Text(
            (
                "Seleccione la imagen predeterminada."
                if modo == "configuracion"
                else "Seleccione el versículo o rango para continuar."
            ),
            size=12,
            color=TEXTO_SECUNDARIO,
            weight=ft.FontWeight.BOLD,
        )
        biblioteca = ft.Row(wrap=True, spacing=8, run_spacing=8)
        galeria_ref = {"control": None}
        visor_ref = {"control": None}
        vista_previa = ft.Container(
            height=330 if modo == "configuracion" else 250,
            border=ft.Border.all(
                3 if modo == "configuracion" and estado.get("fondo") else 1,
                MARRON_ACENTO
                if modo == "configuracion" and estado.get("fondo")
                else MARRON_BORDE,
            ),
            border_radius=12,
            alignment=ft.Alignment(0, 0),
            content=ft.Text("La vista previa aparecerá aquí", color=TEXTO_SECUNDARIO),
        )
        color = ft.Dropdown(
            label="Color del texto",
            value=valores_iniciales["color"],
            options=[
                ft.dropdown.Option("blanco", "Blanco"),
                ft.dropdown.Option("negro", "Negro"),
                ft.dropdown.Option("dorado", "Dorado"),
                ft.dropdown.Option("marron", "Marrón"),
            ],
            width=180,
        )
        fuente = ft.Dropdown(
            label="Fuente",
            value=valores_iniciales["fuente"],
            options=[
                ft.DropdownOption(
                    key="lora",
                    content=ft.Text("Lora · elegante", font_family="Lora CE19", size=17),
                ),
                ft.DropdownOption(
                    key="montserrat",
                    content=ft.Text("Montserrat · moderna", font_family="Montserrat CE19", size=16),
                ),
                ft.DropdownOption(
                    key="cormorant",
                    content=ft.Text(
                        "Cormorant Garamond · clásica",
                        font_family="Cormorant Garamond CE19",
                        size=19,
                    ),
                ),
            ],
            width=260,
        )
        tamano = ft.Slider(
            min=30,
            max=86,
            divisions=14,
            value=valores_iniciales["tamano_texto"],
            label="{value}",
        )
        tamano_cita = ft.Slider(
            min=20,
            max=60,
            divisions=20,
            value=valores_iniciales["tamano_cita"],
            label="{value}",
        )
        incluir_sello = ft.Checkbox(
            label="Incluir sello Código Escondido 19",
            value=bool(valores_iniciales.get("incluir_sello", True)),
        )
        dialogo = None

        def mostrar_estado(mensaje, error=False):
            estado_visible.value = mensaje
            estado_visible.color = ft.Colors.RED_700 if error else MARRON_ACENTO
            try:
                estado_visible.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass

        def actualizar_resumen():
            versos = self._versos_ordenados_para_compartir(seleccion["versiculos"])
            referencia = self._referencia_rango_imagen(versos)
            resumen.value = (
                f"{referencia} · {len(versos)} versículo(s)"
                if versos else "Seleccione uno o varios versículos continuos"
            )
            try:
                resumen.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass

        def descartar_salida_actual():
            servicio_imagen.descartar_salida(estado.get("salida"))
            estado["salida"] = None

        def elegir_fondo(ruta):
            descartar_salida_actual()
            estado["fondo"] = Path(ruta)
            try:
                preparar_vista_fondo()
                mostrar_estado("Fondo seleccionado. Cree la imagen para aplicar el versículo.")
                try:
                    self.page.update()
                except (RuntimeError, AssertionError, AttributeError):
                    pass
            except OSError:
                mostrar_estado("No se pudo mostrar el fondo seleccionado.", error=True)
            renderizar_biblioteca()

        def eliminar_fondo(ruta):
            try:
                servicio_imagen.eliminar(ruta)
                if estado["fondo"] == Path(ruta):
                    estado["fondo"] = None
                    descartar_salida_actual()
                renderizar_biblioteca()
            except (OSError, ValueError, RuntimeError) as error:
                self._snack(str(error))

        def seleccionar_desde_galeria(ruta):
            elegir_fondo(ruta)
            self._cerrar_flotante_biblia(galeria_ref["control"])
            galeria_ref["control"] = None

        def renderizar_biblioteca():
            biblioteca.controls.clear()
            for ruta in servicio_imagen.listar():
                fondo_actual = estado.get("fondo")
                seleccionado = bool(
                    fondo_actual
                    and Path(ruta).resolve() == Path(fondo_actual).resolve()
                )
                biblioteca.controls.append(
                    ft.Container(
                        width=152,
                        padding=5,
                        border_radius=10,
                        border=ft.Border.all(3 if seleccionado else 1, MARRON_ACENTO if seleccionado else MARRON_BORDE),
                        content=ft.Column(
                            tight=True,
                            spacing=3,
                            controls=[
                                ft.GestureDetector(
                                    on_tap=lambda e, valor=ruta: seleccionar_desde_galeria(valor),
                                    content=ft.Stack(
                                        width=140,
                                        height=220,
                                        controls=[
                                            ft.Container(
                                                width=140,
                                                height=220,
                                                alignment=ft.Alignment(0, 0),
                                                bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.BLACK),
                                                border_radius=8,
                                                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                                                content=ft.Image(
                                                    src=ruta.read_bytes() if self.page.web else str(ruta),
                                                    width=140,
                                                    height=220,
                                                    fit=ft.BoxFit.CONTAIN,
                                                    gapless_playback=True,
                                                ),
                                            ),
                                            ft.Container(
                                                right=6,
                                                top=6,
                                                width=34,
                                                height=34,
                                                visible=seleccionado,
                                                border_radius=17,
                                                bgcolor=MARRON_ACENTO,
                                                alignment=ft.Alignment(0, 0),
                                                content=ft.Icon(
                                                    ft.Icons.CHECK,
                                                    color=ft.Colors.WHITE,
                                                    size=23,
                                                ),
                                            ),
                                        ],
                                    ),
                                ),
                                ft.Text(
                                    "PREDETERMINADA ACTUAL" if seleccionado and modo == "configuracion" else "SELECCIONADA" if seleccionado else ruta.name,
                                    size=10,
                                    weight=(
                                        ft.FontWeight.BOLD
                                        if seleccionado
                                        else ft.FontWeight.NORMAL
                                    ),
                                    color=MARRON_ACENTO,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_size=18,
                                    tooltip="Eliminar de la biblioteca",
                                    visible=not servicio_imagen.es_plantilla_incluida(ruta),
                                    on_click=lambda e, valor=ruta: eliminar_fondo(valor),
                                ),
                            ],
                        ),
                    )
                )
            if not biblioteca.controls:
                biblioteca.controls.append(
                    ft.Text("Cargue una imagen para comenzar.", size=12, color=TEXTO_SECUNDARIO)
                )
            try:
                biblioteca.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass

        def abrir_biblioteca(e=None):
            renderizar_biblioteca()
            galeria = self._crear_flotante_biblia(
                "Mis imágenes",
                ft.Column(
                    expand=True,
                    scroll=ft.ScrollMode.AUTO,
                    spacing=12,
                    controls=[
                        ft.Text(
                            "Toque una imagen para usarla como fondo.",
                            color=TEXTO_SECUNDARIO,
                        ),
                        biblioteca,
                    ],
                ),
                [],
                ancho=680,
                alto=690,
            )
            galeria_ref["control"] = galeria
            self._abrir_flotante_biblia(galeria)

        async def cargar_imagen_async():
            picker = ArchivoLocalService._picker(self.page)
            try:
                archivos = await picker.pick_files(
                    dialog_title="Cargar imagen de fondo",
                    file_type=ft.FilePickerFileType.IMAGE,
                    allow_multiple=False,
                    with_data=True,
                )
                if not archivos:
                    return
                archivo = archivos[0]
                if archivo.path:
                    destino = servicio_imagen.importar(archivo.path)
                elif getattr(archivo, "bytes", None):
                    destino = servicio_imagen.importar_datos(
                        archivo.bytes, archivo.name
                    )
                else:
                    raise ValueError("No se pudo leer la imagen seleccionada.")
                elegir_fondo(destino)
            except (OSError, ValueError) as error:
                self._snack(str(error))

        def cargar_imagen(e=None):
            try:
                self.page.run_task(cargar_imagen_async)
            except (RuntimeError, AssertionError, AttributeError):
                self._snack("No se pudo abrir el selector de imágenes.")

        def aplicar_seleccion(nueva):
            claves = expandir_seleccion_biblica(self.libros, nueva)
            if not self._rango_versiculos_valido(claves):
                self._snack("Seleccione un rango continuo dentro de un solo libro.")
                return
            seleccion["libros"] = []
            seleccion["capitulos"] = []
            seleccion["versiculos"] = list(claves)
            descartar_salida_actual()
            actualizar_resumen()
            mostrar_estado(
                "Versículos seleccionados. Pulse siguiente para crear la imagen predeterminada."
                if modo == "predeterminado"
                else "Versículos seleccionados. Pulse siguiente para elegir el fondo."
            )

        def abrir_selector(e=None):
            SelectorBibliaCuadricula(
                self.page,
                self.libros,
                aplicar_seleccion,
                titulo="Versículo o rango para la imagen",
                seleccion_inicial=seleccion,
                alcances=("versiculos",),
            ).abrir()

        def abrir_vista_completa(e=None):
            salida = estado.get("salida")
            if not salida or not Path(salida).exists():
                self._snack("Primero cree la imagen con el versículo.")
                return
            try:
                datos = Path(salida).read_bytes()
            except OSError:
                self._snack("No se pudo abrir la imagen completa.")
                return
            referencia = self._referencia_rango_imagen(
                self._versos_ordenados_para_compartir(seleccion["versiculos"])
            )
            visor = self._crear_flotante_biblia(
                referencia or "Vista completa",
                ft.Image(
                    src=datos,
                    fit=ft.BoxFit.CONTAIN,
                    gapless_playback=True,
                    expand=True,
                ),
                [],
                ancho=max(320, (getattr(self.page, "width", None) or 760) - 24),
                alto=max(420, (getattr(self.page, "height", None) or 720) - 24),
            )
            visor_ref["control"] = visor
            self._abrir_flotante_biblia(visor)

        def crear(e=None):
            versos = self._versos_ordenados_para_compartir(seleccion["versiculos"])
            if not self._rango_versiculos_valido(seleccion["versiculos"]):
                mostrar_estado("Falta seleccionar un rango continuo de versículos.", error=True)
                self._snack("Seleccione un rango continuo dentro de un solo libro.")
                return None
            if estado["fondo"] is None:
                mostrar_estado("Falta seleccionar una imagen de fondo.", error=True)
                self._snack("Seleccione o cargue una imagen de fondo.")
                return None
            texto = " ".join(
                f"{item['versiculo']} {item['texto']}" for item in versos
            )
            referencia = self._referencia_rango_imagen(versos)
            try:
                descartar_salida_actual()
                estado["salida"] = servicio_imagen.componer(
                    estado["fondo"],
                    texto,
                    referencia,
                    color=color.value,
                    fuente=fuente.value,
                    tamano=tamano.value,
                    tamano_cita=tamano_cita.value,
                    posicion="centro",
                    incluir_sello=bool(incluir_sello.value),
                )
            except (OSError, ValueError, RuntimeError) as error:
                mostrar_estado(f"No se pudo crear la imagen: {error}", error=True)
                self._snack(f"No se pudo crear la imagen: {error}")
                return None
            try:
                datos_salida = Path(estado["salida"]).read_bytes()
            except OSError as error:
                mostrar_estado(
                    f"La imagen se creó, pero no pudo leerse: {error}",
                    error=True,
                )
                return estado["salida"]
            vista_previa.content = ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                tooltip="Toque para ver la imagen completa",
                on_tap=abrir_vista_completa,
                content=ft.Image(
                    src=datos_salida,
                    fit=ft.BoxFit.CONTAIN,
                    border_radius=10,
                    gapless_playback=True,
                ),
            )
            mostrar_estado(
                "Imagen creada correctamente. Tóquela para verla completa antes de compartir."
            )
            try:
                self.page.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass
            return estado["salida"]

        def compartir(e=None):
            salida = crear() or estado["salida"]
            if salida:
                compartir_archivo(
                    self.page,
                    salida,
                    "Compartir versículo",
                    self._referencia_rango_imagen(
                        self._versos_ordenados_para_compartir(seleccion["versiculos"])
                    ),
                )

        def descargar(e=None):
            salida = crear() or estado["salida"]
            if salida:
                ArchivoLocalService.guardar_archivo(
                    self.page,
                    salida,
                    "Descargar imagen con versículo",
                )

        def limpiar_borrador():
            self._cerrar_flotante_biblia(visor_ref["control"])
            self._cerrar_flotante_biblia(galeria_ref["control"])
            visor_ref["control"] = None
            galeria_ref["control"] = None
            descartar_salida_actual()
            estado["fondo"] = None
            seleccion["libros"] = []
            seleccion["capitulos"] = []
            seleccion["versiculos"] = []

        def cerrar(e=None):
            limpiar_borrador()
            self._cerrar_flotante_biblia(dialogo)

        contenido = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=12,
            controls=[],
        )
        boton_compartir = ft.ElevatedButton(
            "Compartir imagen",
            icon=ft.Icons.SHARE,
            on_click=compartir,
            visible=False,
        )
        boton_descargar = ft.OutlinedButton(
            "Descargar JPG",
            icon=ft.Icons.DOWNLOAD,
            on_click=descargar,
            visible=False,
        )

        def navegacion(mostrar_atras=True, texto_siguiente="Siguiente"):
            return ft.Row(
                alignment=ft.MainAxisAlignment.END,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        icon_size=30,
                        tooltip="Anterior",
                        visible=mostrar_atras,
                        on_click=paso_anterior,
                    ),
                    ft.Container(expand=True),
                    ft.Container(
                        width=64,
                        height=56,
                        border_radius=28,
                        bgcolor=MARRON_ACENTO,
                        alignment=ft.Alignment(0, 0),
                        content=ft.IconButton(
                            icon=(
                                ft.Icons.CHECK
                                if texto_siguiente == "Guardar"
                                else ft.Icons.ARROW_FORWARD
                            ),
                            icon_size=36,
                            icon_color=ft.Colors.WHITE,
                            tooltip=texto_siguiente,
                            on_click=paso_siguiente,
                        ),
                    ),
                ],
            )

        def preparar_vista_fondo():
            fondo = estado.get("fondo")
            if fondo and Path(fondo).is_file():
                try:
                    ruta_fondo = Path(fondo).resolve()
                    vista_previa.content = ft.Column(
                        tight=True,
                        spacing=4,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Image(
                                src=ruta_fondo.read_bytes() if self.page.web else str(ruta_fondo),
                                height=280 if modo == "configuracion" else 215,
                                fit=ft.BoxFit.CONTAIN,
                                border_radius=10,
                                gapless_playback=True,
                                error_content=ft.Text(
                                    "No se pudo mostrar la imagen seleccionada.",
                                    color=ft.Colors.RED_700,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                            ),
                            ft.Text(
                                f"Imagen seleccionada: {ruta_fondo.name}",
                                size=11,
                                weight=ft.FontWeight.BOLD,
                                color=MARRON_ACENTO,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ],
                    )
                    return
                except OSError:
                    pass
            vista_previa.content = ft.Text(
                "Seleccione una imagen de la biblioteca.",
                color=TEXTO_SECUNDARIO,
            )

        def abrir_edicion_temporal(e=None):
            editor = None

            def ir_a(paso):
                estado["retorno_final"] = True
                estado["paso"] = paso
                self._cerrar_flotante_biblia(editor)
                renderizar_paso()

            editor = self._crear_flotante_biblia(
                "Modificar solo esta imagen",
                ft.Column(
                    tight=True,
                    spacing=14,
                    controls=[
                        ft.Text(
                            "Estos cambios no modificarán la configuración predeterminada.",
                            color=TEXTO_SECUNDARIO,
                        ),
                        ft.ElevatedButton(
                            "Cambiar imagen",
                            icon=ft.Icons.IMAGE_OUTLINED,
                            on_click=lambda ev: ir_a(2),
                        ),
                        ft.ElevatedButton(
                            "Cambiar propiedades de la letra",
                            icon=ft.Icons.TEXT_FIELDS,
                            on_click=lambda ev: ir_a(3),
                        ),
                    ],
                ),
                [],
                ancho=480,
                alto=390,
            )
            self._abrir_flotante_biblia(editor)

        def renderizar_paso():
            paso = estado["paso"]
            controles = []
            if paso == 1:
                controles.extend(
                    [
                        ft.Text("PASO 1 · Seleccionar versículo", weight=ft.FontWeight.BOLD),
                        ft.ElevatedButton(
                            "Seleccionar versículo o rango",
                            icon=ft.Icons.GRID_VIEW,
                            on_click=abrir_selector,
                        ),
                        resumen,
                        estado_visible,
                        navegacion(mostrar_atras=False),
                    ]
                )
            elif paso == 2:
                preparar_vista_fondo()
                botones_imagen = []
                if modo == "configuracion":
                    botones_imagen.append(
                        ft.OutlinedButton(
                            "Agregar imagen",
                            icon=ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED,
                            on_click=cargar_imagen,
                        )
                    )
                botones_imagen.append(
                    ft.ElevatedButton(
                        "Seleccionar de mis imágenes",
                        icon=ft.Icons.PHOTO_LIBRARY_OUTLINED,
                        on_click=abrir_biblioteca,
                    )
                )
                controles.extend(
                    [
                        ft.Text("PASO 2 · Seleccionar imagen", weight=ft.FontWeight.BOLD),
                        ft.Row(
                            wrap=True,
                            spacing=10,
                            controls=botones_imagen,
                        ),
                        ft.Text(
                            "Imagen predeterminada actual"
                            if modo == "configuracion" and estado.get("fondo")
                            else "Imagen seleccionada",
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=MARRON_ACENTO,
                        ),
                        vista_previa,
                        estado_visible,
                        navegacion(
                            mostrar_atras=modo != "configuracion" or estado["retorno_final"],
                        ),
                    ]
                )
            elif paso == 3:
                controles.extend(
                    [
                        ft.Text("PASO 3 · Propiedades del texto", weight=ft.FontWeight.BOLD),
                        ft.Text("El texto siempre quedará centrado.", color=TEXTO_SECUNDARIO),
                        ft.Row(wrap=True, spacing=10, controls=[fuente, color]),
                        ft.Text("Tamaño del versículo", size=12),
                        tamano,
                        ft.Text("Tamaño de la cita bíblica", size=12),
                        tamano_cita,
                        incluir_sello,
                        estado_visible,
                        navegacion(
                            mostrar_atras=True,
                            texto_siguiente="Guardar" if modo == "configuracion" else "Siguiente",
                        ),
                    ]
                )
            else:
                controles.extend(
                    [
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("PASO 4 · Lámina creada", weight=ft.FontWeight.BOLD),
                                ft.IconButton(
                                    icon=ft.Icons.EDIT,
                                    tooltip="Modificar solo esta imagen",
                                    on_click=abrir_edicion_temporal,
                                ),
                            ],
                        ),
                        vista_previa,
                        estado_visible,
                    ]
                )
            contenido.controls = controles
            final = paso == 4
            boton_compartir.visible = final
            boton_descargar.visible = final
            try:
                contenido.update()
                boton_compartir.update()
                boton_descargar.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass

        def paso_anterior(e=None):
            paso = estado["paso"]
            if estado["retorno_final"] and paso in {2, 3}:
                estado["retorno_final"] = False
                estado["paso"] = 4
            elif modo == "configuracion" and paso == 3:
                estado["paso"] = 2
            else:
                estado["paso"] = max(1, paso - 1)
            renderizar_paso()

        def paso_siguiente(e=None):
            paso = estado["paso"]
            if paso == 1:
                if not self._rango_versiculos_valido(seleccion["versiculos"]):
                    mostrar_estado("Seleccione un versículo o rango continuo.", error=True)
                    return
                if modo == "predeterminado":
                    if crear() is None:
                        return
                    estado["paso"] = 4
                else:
                    estado["paso"] = 2
            elif paso == 2:
                if not estado.get("fondo"):
                    mostrar_estado("Seleccione una imagen.", error=True)
                    return
                if estado["retorno_final"]:
                    if crear() is None:
                        return
                    estado["retorno_final"] = False
                    estado["paso"] = 4
                else:
                    estado["paso"] = 3
            elif paso == 3:
                if modo == "configuracion":
                    try:
                        servicio_imagen.guardar_predeterminada(
                            estado["fondo"],
                            fuente.value,
                            color.value,
                            tamano.value,
                            tamano_cita.value,
                            bool(incluir_sello.value),
                        )
                    except (OSError, ValueError, TypeError) as error:
                        mostrar_estado(str(error), error=True)
                        return
                    cerrar()
                    self._snack("Se ha editado correctamente.")
                    return
                if crear() is None:
                    return
                estado["retorno_final"] = False
                estado["paso"] = 4
            renderizar_paso()

        dialogo = self._crear_flotante_biblia(
            "Diseño de lámina bíblica",
            contenido,
            [
                boton_compartir,
                boton_descargar,
                ft.TextButton("Cerrar", on_click=cerrar),
            ],
            ancho=700,
            alto=760,
            al_cerrar=limpiar_borrador,
        )
        actualizar_resumen()
        renderizar_biblioteca()
        renderizar_paso()
        self._abrir_flotante_biblia(dialogo)
        if estado["paso"] == 4:
            if crear() is None:
                cerrar()
                return None
            renderizar_paso()
        return dialogo

    def toggle_verso_compartir(self, verso, refrescar=True):
        if verso in self.versos_compartir:
            self.versos_compartir.remove(verso)
        else:
            self.versos_compartir.add(verso)

        self.ultimo_verso_accionado = verso

        if refrescar:
            self._refrescar_lectura_colores({verso})

    def ir_a_verso_clave(self, clave):
        libro, capitulo, versiculo = self._desarmar_clave_verso(clave)

        if not libro or not capitulo or not versiculo:
            return

        self._limpiar_seleccion_transitoria()
        self.libro_actual = libro
        self._ubicar_libro_en_arquitectura(libro)
        self.capitulo_actual = capitulo
        self.dropdown_libro.value = libro
        self.dropdown_capitulo.options = self._opciones_capitulos()
        self.dropdown_capitulo.value = str(capitulo)
        self.modo_vista = "Versiculos"
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = clave
        self.ultimo_verso_accionado = clave
        self._guardar_ultima_lectura()
        self._refrescar_estructura()

    def _render_versiculos(self):
        self._render_versiculos_lectura()

    def _render_versiculos_lectura(self):
        capitulo = self._capitulo_actual()
        parrafos = BibliaService.obtener_parrafos(self.libro_actual, self.capitulo_actual)

        if not parrafos:
            parrafos = [
                {
                    "tipo": "parrafo",
                    "segmentos": [
                        {"versiculo": indice, "texto": texto}
                        for indice, texto in enumerate(capitulo, start=1)
                    ],
                }
            ]

        ultimo_versiculo = None
        parrafos_normalizados = []
        for bloque in parrafos:
            bloque_normalizado = dict(bloque)
            segmentos_normalizados = []
            for segmento in bloque.get("segmentos") or []:
                segmento_normalizado = dict(segmento)
                if segmento_normalizado.get("versiculo"):
                    ultimo_versiculo = segmento_normalizado["versiculo"]
                elif ultimo_versiculo:
                    segmento_normalizado["versiculo_origen"] = ultimo_versiculo
                segmentos_normalizados.append(segmento_normalizado)
            if "segmentos" in bloque:
                bloque_normalizado["segmentos"] = segmentos_normalizados
            parrafos_normalizados.append(bloque_normalizado)
        parrafos = parrafos_normalizados

        movil = self.responsive.is_mobile()
        bloques = [
            self._control_bloque_lectura(
                bloque,
                indice_bloque=indice_bloque,
                libro_nombre=self.libro_actual,
                capitulo_numero=self.capitulo_actual,
            )
            for indice_bloque, bloque in enumerate(parrafos)
        ]
        bloques = [bloque for bloque in bloques if bloque is not None]

        titulo_libro = ft.Text(
            self.libro_actual or "",
            size=self.tamano_fuente_lectura + (6 if movil else 8),
            weight=ft.FontWeight.BOLD,
            color=self._texto_color(
                self.resaltados.get(self._clave_libro(self.libro_actual)),
                self._color_texto_lectura_base(),
            ),
            font_family=FUENTE_LECTURA_BIBLIA,
        )
        self._registrar_control_tamano_lectura(
            titulo_libro,
            lambda control=titulo_libro, extra=6 if movil else 8: setattr(
                control, "size", self.tamano_fuente_lectura + extra
            ),
        )
        encabezado = ft.Container(
            padding=ft.Padding(left=0, top=0, right=0, bottom=10),
            border=ft.Border(
                bottom=ft.BorderSide(
                    1,
                    "#484848" if self._es_fondo_nocturno() else "#E8E8EA",
                )
            ),
            content=ft.Column(
                tight=True,
                spacing=2,
                controls=[
                    self._encabezado_libro_lectura(
                        self.libro_actual,
                        titulo_libro,
                    ),
                    self._titulo_capitulo_lectura(
                        self.libro_actual,
                        self.capitulo_actual,
                        self.tamano_fuente_lectura + (4 if movil else 6),
                    ),
                ],
            ),
        )

        # El scrollbar se pinta dentro del control desplazable. Este carril
        # interior evita que texto, subtitulos y encabezados queden debajo de
        # la barra tanto en Windows como en el ancho movil.
        self.panel_lectura.controls.append(
            ft.Container(
                padding=ft.Padding(
                    left=0,
                    top=0,
                    right=CARRIL_SCROLL_LECTURA,
                    bottom=0,
                ),
                content=ft.Column(
                    tight=True,
                    spacing=self.panel_lectura.spacing,
                    controls=[encabezado, *bloques],
                ),
            )
        )

    def _encabezado_libro_lectura(self, libro_nombre, titulo_control):
        clave = self._clave_libro(libro_nombre)
        color = self.resaltados.get(clave)
        seleccionado = self._esta_marcado_para_color(clave)

        def tocar_titulo(e=None):
            self.marcar_para_colorear(clave, "Titulo del libro seleccionado.")

        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            tooltip=self._tooltip_detalle_libro(libro_nombre),
            on_tap=tocar_titulo,
            on_long_press=tocar_titulo,
            content=ft.Container(
                padding=ft.Padding(
                    left=6 if color or seleccionado else 0,
                    top=3 if color or seleccionado else 0,
                    right=6 if color or seleccionado else 0,
                    bottom=3 if color or seleccionado else 0,
                ),
                border_radius=8,
                bgcolor=(
                    self._fondo_resaltado_lectura(color)
                    if color
                    else MARRON_PERLA
                    if seleccionado
                    else None
                ),
                border=ft.Border.all(2, MARRON_ACENTO) if seleccionado else None,
                content=ft.Row(
                    tight=True,
                    spacing=2,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        self._icono_marcado(visible=seleccionado, size=16),
                        titulo_control,
                    ],
                ),
            ),
        )

    def _titulo_capitulo_lectura(self, libro, capitulo, tamano):
        color = self._color_capitulo_directo(libro, capitulo)
        clave_comentario = self._clave_capitulo(libro, capitulo)
        seleccionado = self._esta_marcado_para_color(clave_comentario)
        titulo = ft.Text(
            f"Capítulo {capitulo}",
            size=tamano,
            weight=ft.FontWeight.BOLD,
            color=self._texto_color(color, self._color_texto_lectura_base()),
            font_family=FUENTE_LECTURA_BIBLIA,
        )
        diferencia_tamano = tamano - self.tamano_fuente_lectura
        self._registrar_control_tamano_lectura(
            titulo,
            lambda control=titulo, extra=diferencia_tamano: setattr(
                control, "size", self.tamano_fuente_lectura + extra
            ),
        )

        def tocar_titulo(e):
            self.marcar_para_colorear(
                clave_comentario,
                "Titulo del capitulo seleccionado.",
            )

        encabezado = ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=tocar_titulo,
            on_long_press=tocar_titulo,
            content=ft.Container(
                padding=ft.Padding(
                    left=6 if color or seleccionado else 0,
                    top=3 if color or seleccionado else 0,
                    right=6 if color or seleccionado else 0,
                    bottom=3 if color or seleccionado else 0,
                ),
                border_radius=8,
                bgcolor=(
                    self._fondo_resaltado_lectura(color)
                    if color
                    else MARRON_PERLA
                    if seleccionado
                    else None
                ),
                border=ft.Border.all(2, MARRON_ACENTO) if seleccionado else None,
                content=ft.Row(
                    tight=True,
                    spacing=2,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        self._icono_marcado(visible=seleccionado, size=16),
                        titulo,
                    ],
                ),
            ),
        )
        if not voz_biblia_disponible(self.page):
            return encabezado
        encabezado.expand = True
        encabezado.expand_loose = True
        return ft.Row(
            spacing=6,
            controls=[encabezado, self._crear_boton_escuchar_capitulo(libro, capitulo)],
        )

    def _estilo_texto_lectura(self, libro, capitulo, bloques):
        tiene_resaltado_amplio = bool(self._color_capitulo_directo(libro, capitulo))
        if not tiene_resaltado_amplio:
            for bloque in bloques:
                for segmento in bloque.get("segmentos", []) if isinstance(bloque, dict) else []:
                    numero = segmento.get("versiculo") if isinstance(segmento, dict) else None
                    if numero:
                        try:
                            tiene_resaltado_amplio = bool(
                                self.resaltados.get(verso_id(libro, capitulo, int(numero)))
                            )
                        except (TypeError, ValueError):
                            continue
                        if tiene_resaltado_amplio:
                            break
                if tiene_resaltado_amplio:
                    break

        return ft.TextStyle(
            height=self._alto_linea_lectura() + (0.12 if tiene_resaltado_amplio else 0),
            font_family=FUENTE_LECTURA_BIBLIA,
        )

    def _parrafos_capitulo_libro(self, libro, numero_capitulo, versiculos):
        try:
            parrafos = libro.get("parrafos", [])[numero_capitulo - 1]
            if isinstance(parrafos, list) and parrafos:
                return parrafos
        except (TypeError, IndexError):
            pass

        return [
            {
                "tipo": "parrafo",
                "segmentos": [
                    {"versiculo": indice, "texto": texto}
                    for indice, texto in enumerate(versiculos, start=1)
                ],
            }
        ]

    def _spans_capitulo_libro_completo(self, parrafos, libro_nombre, numero_capitulo):
        spans = []
        peso = 0
        posicion = 0
        rangos_seleccion = []
        for indice_bloque, bloque in enumerate(parrafos):
            tipo = bloque.get("tipo")
            if tipo == "titulo":
                texto = str(bloque.get("texto") or "").strip()
                if texto:
                    if spans:
                        spans.append(ft.TextSpan("\n"))
                        posicion += 1
                    clave_subtitulo = self._clave_subtitulo(
                        libro_nombre,
                        numero_capitulo,
                        indice_bloque,
                    )
                    color_subtitulo = self.resaltados.get(clave_subtitulo)
                    spans.append(
                        ft.TextSpan(
                            texto,
                            style=ft.TextStyle(
                                color=self._texto_color(color_subtitulo, SUBTITULO_LECTURA),
                                bgcolor=self._fondo_resaltado_lectura(color_subtitulo),
                                weight=ft.FontWeight.BOLD,
                            ),
                            on_click=lambda e, clave=clave_subtitulo:
                                self.marcar_para_colorear(
                                    clave,
                                    "Subtitulo seleccionado.",
                                ),
                        )
                    )
                    posicion += len(texto)
                    spans.append(ft.TextSpan("\n"))
                    posicion += 1
                    peso += max(1, len(texto) // 120)
                continue

            segmentos = bloque.get("segmentos") if isinstance(bloque, dict) else None
            if not segmentos:
                continue

            for segmento in segmentos:
                texto = str(segmento.get("texto") or "").strip()
                if not texto:
                    continue
                numero = segmento.get("versiculo")
                vid = None
                resaltado = None
                seleccionado = False
                seleccionado_multiple = False
                if numero:
                    try:
                        numero = int(numero)
                        vid = verso_id(libro_nombre, numero_capitulo, numero)
                        resaltado = self.resaltados.get(vid)
                        seleccionado = self.verso_seleccionado == vid or self._esta_marcado_para_color(vid)
                        seleccionado_multiple = vid in self.versos_compartir
                    except (TypeError, ValueError):
                        vid = None

                    spans.append(
                        ft.TextSpan(
                            f"{numero} ",
                            style=ft.TextStyle(
                                size=self._tamano_numero_lectura(),
                                color=self._color_numero_lectura(),
                                weight=ft.FontWeight.BOLD,
                                decoration=ft.TextDecoration.UNDERLINE if seleccionado else None,
                                decoration_style=ft.TextDecorationStyle.DOTTED if seleccionado else None,
                                decoration_color=MARRON_ACENTO if seleccionado else None,
                            ),
                            on_click=lambda e, v=vid: self.dialog_acciones_numero_versiculo(v, e) if v else None,
                        )
                    )
                    posicion += len(f"{numero} ")
                color_texto = self._texto_color(
                    resaltado,
                    self._color_texto_lectura_base(),
                )
                fondo = self._fondo_resaltado_lectura(resaltado)
                if seleccionado_multiple:
                    fondo = "#FFF7D6"
                    color_texto = ft.Colors.BLACK

                inicio_texto = posicion
                spans.extend(
                    self._spans_texto_lectura(
                        texto,
                        vid,
                        color_texto,
                        fondo,
                        interactivo=False,
                        libro_nombre=libro_nombre,
                        verso_seleccionado=seleccionado,
                    )
                )
                posicion += len(texto)
                if vid:
                    rangos_seleccion.append(
                        {
                            "verso": vid,
                            "inicio": inicio_texto,
                            "fin": posicion,
                            "texto": texto,
                        }
                    )
                spans.append(ft.TextSpan(" "))
                posicion += 1
                peso += max(1, len(texto) // 160)
            spans.append(ft.TextSpan("\n\n"))
            posicion += 2

        return spans, max(1, peso), rangos_seleccion

    def _control_bloque_lectura(
        self,
        bloque,
        indice_bloque=None,
        libro_nombre=None,
        capitulo_numero=None,
    ):
        tipo = bloque.get("tipo")

        if tipo == "titulo":
            texto = str(bloque.get("texto") or "").strip()
            if not texto:
                return None
            clave_subtitulo = None
            if (
                indice_bloque is not None
                and libro_nombre
                and capitulo_numero is not None
            ):
                clave_subtitulo = self._clave_subtitulo(
                    libro_nombre,
                    capitulo_numero,
                    indice_bloque,
                )
            color = self.resaltados.get(clave_subtitulo) if clave_subtitulo else None
            seleccionado = bool(
                clave_subtitulo and self._esta_marcado_para_color(clave_subtitulo)
            )
            subtitulo = ft.Text(
                texto,
                expand=True,
                size=self._tamano_subtitulo_lectura(),
                weight=ft.FontWeight.BOLD,
                color=self._texto_color(color, SUBTITULO_LECTURA),
                font_family=FUENTE_LECTURA_BIBLIA,
                max_lines=None,
            )
            self._registrar_control_tamano_lectura(
                subtitulo,
                lambda control=subtitulo: setattr(
                    control, "size", self._tamano_subtitulo_lectura()
                ),
            )
            contenido = ft.Container(
                padding=ft.Padding(
                    left=6 if color or seleccionado else 0,
                    top=3,
                    right=6 if color or seleccionado else 0,
                    bottom=3,
                ),
                border_radius=8,
                bgcolor=(
                    self._fondo_resaltado_lectura(color)
                    if color
                    else MARRON_PERLA
                    if seleccionado
                    else None
                ),
                border=ft.Border.all(2, MARRON_ACENTO) if seleccionado else None,
                content=ft.Row(
                    tight=False,
                    spacing=2,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        self._icono_marcado(visible=seleccionado, size=16),
                        subtitulo,
                    ],
                ),
            )
            if not clave_subtitulo:
                return contenido
            return ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=lambda e, clave=clave_subtitulo: self.marcar_para_colorear(
                    clave,
                    "Subtitulo seleccionado.",
                ),
                on_long_press=lambda e, clave=clave_subtitulo: self.marcar_para_colorear(
                    clave,
                    "Subtitulo seleccionado.",
                ),
                content=contenido,
            )

        segmentos = bloque.get("segmentos") if isinstance(bloque, dict) else None
        if not segmentos:
            return None

        control = ft.Text(
            spans=self._spans_parrafo_lectura(segmentos),
            size=self.tamano_fuente_lectura,
            color=self._color_texto_lectura_base(),
            font_family=FUENTE_LECTURA_BIBLIA,
            text_align=ft.TextAlign.JUSTIFY,
            style=self._estilo_texto_lectura(
                self.libro_actual,
                self.capitulo_actual,
                [bloque],
            ),
        )

        versos = [
            verso_id(self.libro_actual, self.capitulo_actual, int(segmento["versiculo"]))
            for segmento in segmentos
            if isinstance(segmento, dict) and str(segmento.get("versiculo") or "").isdigit()
        ]
        self._registrar_rangos_seleccion_lectura(
            control,
            self._rangos_versiculos_parrafo(
                segmentos,
                self.libro_actual,
                self.capitulo_actual,
            ),
        )

        def actualizar_texto_parrafo(
            texto_control=control,
            segmentos_parrafo=segmentos,
            nombre_libro=self.libro_actual,
            capitulo=self.capitulo_actual,
        ):
            texto_control.spans = self._spans_parrafo_lectura(
                segmentos_parrafo,
                nombre_libro,
                capitulo,
            )
            texto_control.style = self._estilo_texto_lectura(
                nombre_libro,
                capitulo,
                [{"segmentos": segmentos_parrafo}],
            )
            self._registrar_rangos_seleccion_lectura(
                texto_control,
                self._rangos_versiculos_parrafo(
                    segmentos_parrafo,
                    nombre_libro,
                    capitulo,
                ),
            )
            texto_control.update()

        self._registrar_control_texto_lectura(
            control,
            versos,
            actualizar_texto_parrafo,
        )
        self._registrar_control_tamano_lectura(
            control,
            lambda texto_control=control, segmentos_parrafo=segmentos,
            nombre_libro=self.libro_actual, capitulo=self.capitulo_actual: (
                setattr(texto_control, "size", self.tamano_fuente_lectura),
                setattr(
                    texto_control,
                    "spans",
                    self._spans_parrafo_lectura(
                        segmentos_parrafo,
                        nombre_libro,
                        capitulo,
                    ),
                ),
                setattr(
                    texto_control,
                    "style",
                    self._estilo_texto_lectura(
                        nombre_libro,
                        capitulo,
                        [{"segmentos": segmentos_parrafo}],
                    ),
                ),
            ),
        )
        return control

    def _spans_parrafo_lectura(
        self,
        segmentos,
        libro_nombre=None,
        capitulo_numero=None,
    ):
        libro_nombre = libro_nombre or self.libro_actual
        capitulo_numero = capitulo_numero or self.capitulo_actual
        spans = []
        segmentos = [
            segmento
            for segmento in segmentos
            if str(segmento.get("texto") or "").strip()
        ]
        for indice_segmento, segmento in enumerate(segmentos):
            texto = str(segmento.get("texto") or "").strip()
            if not texto:
                continue

            numero_visible = segmento.get("versiculo")
            numero = numero_visible or segmento.get("versiculo_origen")
            vid = None
            resaltado = None
            seleccionado = False
            seleccionado_multiple = False
            if numero:
                try:
                    numero = int(numero)
                    vid = verso_id(libro_nombre, capitulo_numero, numero)
                    resaltado = self.resaltados.get(vid)
                    seleccionado = self.verso_seleccionado == vid or self._esta_marcado_para_color(vid)
                    seleccionado_multiple = vid in self.versos_compartir
                except (TypeError, ValueError):
                    vid = None

            if vid and numero_visible:
                spans.append(
                    ft.TextSpan(
                        f"{numero} ",
                        style=ft.TextStyle(
                            size=self._tamano_numero_lectura(),
                            color=self._color_numero_lectura(),
                            weight=ft.FontWeight.BOLD,
                            decoration=ft.TextDecoration.UNDERLINE if seleccionado else None,
                            decoration_style=ft.TextDecorationStyle.DOTTED if seleccionado else None,
                            decoration_color=MARRON_ACENTO if seleccionado else None,
                        ),
                        on_click=lambda e, v=vid: self.dialog_acciones_numero_versiculo(v, e),
                    )
                )

            color_texto = self._texto_color(
                resaltado,
                self._color_texto_lectura_base(),
            )
            fondo = self._fondo_resaltado_lectura(resaltado)
            if seleccionado_multiple:
                fondo = "#FFF7D6"
                color_texto = ft.Colors.BLACK

            spans.extend(
                self._spans_texto_lectura(
                    texto,
                    vid,
                    color_texto,
                    fondo,
                    interactivo=False,
                    libro_nombre=libro_nombre,
                    verso_seleccionado=seleccionado,
                )
            )
            if indice_segmento < len(segmentos) - 1:
                spans.append(ft.TextSpan("\n"))

        return spans

    def _spans_texto_lectura(
        self,
        texto,
        vid,
        color_base,
        fondo,
        interactivo=True,
        libro_nombre=None,
        verso_seleccionado=False,
    ):
        libro_rango, capitulo_rango, versiculo_rango = self._desarmar_clave_verso(vid)
        libro_rango = libro_rango or libro_nombre or self.libro_actual
        capitulo_rango = capitulo_rango or self.capitulo_actual
        rangos_rojos = self._rangos_palabras_cordero(
            libro_rango,
            capitulo_rango,
            versiculo_rango,
            texto,
        )
        spans = []
        fragmentos = self.palabras_jesus_service.fragmentar(
            texto,
            rangos_rojos,
        )

        for fragmento, es_palabra_cordero in fragmentos:
            color_fragmento = self._color_palabras_cordero_lectura() if es_palabra_cordero else color_base
            for parte, color_palabra in self._partes_resaltado_palabras(fragmento, vid):
                hex_color_palabra = self._hex_color(color_palabra) if color_palabra else None
                deco = ft.TextDecoration.UNDERLINE if (color_palabra or verso_seleccionado) else None
                deco_style = ft.TextDecorationStyle.DOTTED if (verso_seleccionado and not color_palabra) else None
                deco_color = hex_color_palabra if color_palabra else (MARRON_ACENTO if verso_seleccionado else None)
                deco_thickness = 2.0 if color_palabra else (1.5 if verso_seleccionado else None)
                estilo = ft.TextStyle(
                    color=(
                        self._texto_color(color_palabra, color_fragmento)
                        if color_palabra
                        else color_fragmento
                    ),
                    bgcolor=hex_color_palabra if color_palabra else fondo,
                    weight=ft.FontWeight.W_600 if es_palabra_cordero else None,
                    decoration=deco,
                    decoration_style=deco_style,
                    decoration_color=deco_color,
                    decoration_thickness=deco_thickness,
                )

                spans.append(
                    ft.TextSpan(
                        parte,
                        style=estilo,
                        on_click=(
                            (lambda e, v=vid: self.tocar_versiculo(v, e))
                            if vid
                            else None
                        ),
                    )
                )

        return spans

    def cambiar_modo(self, e):
        self.cambiar_modo_valor(e.control.value)

    def cambiar_modo_valor(self, valor):
        self._limpiar_seleccion_transitoria()
        self.modo_vista = valor
        self.dropdown_modo.value = valor
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_estructura()


    def deseleccionar_actual(self, e=None):
        hay_seleccion = any(
            [
                self.verso_seleccionado,
                self.objetivo_color,
                self.objetivo_color_control,
                self.versos_compartir,
            ]
        )

        if not hay_seleccion:
            return

        self.verso_seleccionado = None
        self.objetivo_color = None
        self.objetivo_color_control = None
        self.versos_compartir.clear()

        self._refrescar_lectura_actual()

    def volver_lectura(self):
        if self.modo_vista in (
            "Concordancia", "Mapas", "Contenido"
        ):
            self.modo_vista = "Portada"
            self.testamento_actual = None
            self.grupo_actual = None
        elif self.modo_vista == "Versiculos":
            self.modo_vista = "Capitulos"
        elif self.modo_vista == "Capitulos":
            self.modo_vista = "Libros"
        elif self.modo_vista == "Libros":
            self.modo_vista = "Grupos"
            self.grupo_actual = None
        elif self.modo_vista == "Grupos":
            self.modo_vista = "Portada"
            self.testamento_actual = None
            self.grupo_actual = None
        else:
            return

        self._limpiar_seleccion_transitoria()
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_estructura()

    def ir_inicio_biblia(self):
        """Regresa directamente a la portada principal de Biblia."""
        self._limpiar_seleccion_transitoria()
        self.modo_vista = "Portada"
        self.testamento_actual = None
        self.grupo_actual = None
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_estructura()

    def seleccionar_testamento(self, testamento):
        if testamento not in GRUPOS_BIBLIA:
            return
        self._limpiar_seleccion_transitoria()
        self.testamento_actual = testamento
        self.grupo_actual = None
        self.modo_vista = "Grupos"
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._refrescar_estructura()

    def seleccionar_grupo(self, codigo):
        codigos = {grupo[0] for grupo in GRUPOS_BIBLIA.get(self.testamento_actual, ())}
        if codigo not in codigos:
            return
        self._limpiar_seleccion_transitoria()
        self.grupo_actual = codigo
        self.modo_vista = "Libros"
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._refrescar_estructura()

    def volver_a_capitulos(self):
        if not self.libro_actual:
            return
        self.modo_vista = "Capitulos"
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._refrescar_estructura()

    def _cantidad_capitulos_actual(self):
        libro = self._libro_actual()
        return len(libro.get("capitulos", [])) if libro else 0

    def cambiar_capitulo_con_flecha(self, delta):
        destino = self.capitulo_actual + int(delta)
        if 1 <= destino <= self._cantidad_capitulos_actual():
            self.ir_a_capitulo(destino)

    def cambiar_libro(self, e):
        self.cambiar_libro_valor(e.control.value)

    def cambiar_libro_valor(self, valor):
        self._limpiar_seleccion_transitoria()
        self.libro_actual = valor
        self._ubicar_libro_en_arquitectura(valor)
        self.capitulo_actual = 1
        self.dropdown_capitulo.options = self._opciones_capitulos()
        self.dropdown_capitulo.value = "1"
        self.dropdown_libro.value = valor
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_estructura()

    def cambiar_capitulo(self, e):
        self.cambiar_capitulo_valor(int(e.control.value))

    def cambiar_capitulo_valor(self, valor):
        self._limpiar_seleccion_transitoria()
        self.capitulo_actual = valor
        self.dropdown_capitulo.value = str(valor)
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_estructura()

    def ir_a_libro(self, nombre):
        self._limpiar_seleccion_transitoria()
        self.libro_actual = nombre
        self._ubicar_libro_en_arquitectura(nombre)
        self.capitulo_actual = 1
        self.dropdown_libro.value = nombre
        self.dropdown_capitulo.options = self._opciones_capitulos()
        self.dropdown_capitulo.value = "1"
        self.modo_vista = "Capitulos"
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_estructura()

    def ir_a_capitulo(self, capitulo):
        self._limpiar_seleccion_transitoria()
        self.capitulo_actual = capitulo
        self.dropdown_capitulo.value = str(capitulo)
        self.modo_vista = "Versiculos"
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_estructura()


    def marcar_para_colorear(self, clave, mensaje="Seleccione un resaltado."):
        self.seleccion_texto_resaltado = None
        self._firma_seleccion_resaltado = None
        self._alternar_objetivo_color(clave, mensaje)
        self.objetivos_color = {clave}
        self.objetivo_color = clave
        self._refrescar_lectura_colores({clave})
        self._programar_selector_color_contextual({clave})

    def seleccionar_color(self, nombre):
        if self._solo_lectura() or not self._puede("biblia_color"):
            return
        nombre = self._normalizar_color(nombre)
        self.color_actual = nombre
        objetivos = set(self._objetivos_color_activos())

        if objetivos:
            for objetivo in objetivos:
                clave, parte, indice = self._parsear_objetivo_color(objetivo)
                self._aplicar_color_identificador(clave, parte, indice, nombre)
            self._programar_guardado_resaltados()
            self._limpiar_objetivos_color()
            self._refrescar_lectura_colores(objetivos)
            return


    def _parsear_objetivo_color(self, objetivo):
        if "|DIG|" not in objetivo:
            return objetivo, "completo", None

        clave, indice = objetivo.rsplit("|DIG|", 1)
        try:
            return clave, "digito", int(indice)
        except ValueError:
            return clave, "digito", 0

    def _quitar_colores_seleccionados(self, objetivos):
        if self._solo_lectura() or not self._puede("biblia_color"):
            return
        objetivos = set(objetivos)
        for objetivo in objetivos:
            clave, parte, indice = self._parsear_objetivo_color(objetivo)

            if parte == "digito":
                dato = self.resaltados.get(clave)
                if isinstance(dato, dict):
                    digitos = list(dato.get("digitos", []))
                    if 0 <= indice < len(digitos):
                        digitos[indice] = None
                    if any(digitos):
                        dato["digitos"] = digitos
                        self.resaltados[clave] = dato
                    else:
                        self.resaltados.pop(clave, None)
                continue

            self.resaltados.pop(clave, None)
            libro, capitulo, versiculo = self._desarmar_clave_verso(clave)
            if libro and capitulo and versiculo:
                # Tocar un versiculo en modo quitar elimina todo lo que se ve
                # en ese versiculo, incluidas las palabras resaltadas.
                self.resaltados.pop(self._clave_resaltado_palabras(clave), None)

        self._programar_guardado_resaltados()
        self._limpiar_objetivos_color()
        self._snack("Resaltado quitado.")
        self._refrescar_lectura_colores(objetivos)

    def _actualizar_versiculo_seleccionado(self, verso):
        """Cambia el borde del versiculo tocado sin reconstruir el capitulo."""
        control = self._controles_versiculos.get(verso)
        if control is None:
            return False

        resaltado = self.resaltados.get(verso)
        seleccionado = self.verso_seleccionado == verso
        seleccionado_multiple = verso in self.versos_compartir
        marcado = self._esta_marcado_para_color(verso)

        control.bgcolor = (
            self._hex_color(resaltado)
            if resaltado
            else "#FFF7D6"
            if seleccionado_multiple
            else MARRON_PERLA if seleccionado or marcado else ft.Colors.WHITE
        )
        control.border = ft.Border.all(
            2 if seleccionado or marcado or seleccionado_multiple else 1,
            NARANJA_ACCENTO
            if seleccionado_multiple
            else MARRON_ACENTO
            if seleccionado or marcado
            else BORDER_MARRON
            if self._es_blanco_borde(resaltado)
            else ft.Colors.GREY_300,
        )

        try:
            fila = control.content
            fila.controls[0].visible = seleccionado_multiple
            fila.controls[1].visible = marcado
            texto_control = fila.controls[-1]
            color_texto = self._texto_color(resaltado)
            if getattr(texto_control, "spans", None):
                for span in texto_control.spans:
                    estilo = getattr(span, "style", None)
                    if estilo and estilo.color != self._color_palabras_cordero_lectura():
                        estilo.color = color_texto
            else:
                texto_control.color = color_texto
            control.update()
        except (AttributeError, RuntimeError, AssertionError):
            return False

        return True





    def _clave_capitulo(self, libro, capitulo):
        return f"CAP|{libro}|{capitulo}"

    def _clave_libro(self, libro):
        return f"LIBRO|{libro}"


    def _color_capitulo_directo(self, libro, capitulo):
        return self.resaltados.get(self._clave_capitulo(libro, capitulo))












    def _color_libro_resaltado(self, libro):
        return self.resaltados.get(self._clave_libro(libro))



    def seleccionar_libro_para_color(self, libro):
        clave = self._clave_libro(libro)
        self.marcar_para_colorear(
            clave,
            "Libro marcado. Selecciona un resaltado.",
        )



    def quitar_resaltado_verso(self, verso):
        if verso not in self.resaltados:
            return

        self.resaltados.pop(verso, None)
        self._programar_guardado_resaltados()

        if self.verso_seleccionado == verso:
            self.verso_seleccionado = None

        self.objetivo_color = None
        self.objetivo_color_control = None
        self.ultimo_verso_accionado = verso
        self._refrescar_lectura_colores({verso})
        self._snack("Resaltado quitado.")

    def dialog_versiculos_por_color(self):
        if not self._puede("biblia_marcas"):
            self._snack("Los resaltados requieren el Nivel 3.")
            return
        color_inicial = self.color_actual if self.color_actual in COLORES_RESALTADO else "Amarillo"
        selector = ft.Dropdown(
            label="Resaltado",
            value=color_inicial,
            options=[
                ft.dropdown.Option(color)
                for color in COLORES_RESALTADO
            ],
        )
        resumen = ft.Text("", size=12, color=ft.Colors.GREY_700)
        lista = ft.ListView(
            height=380 if not self.responsive.is_mobile() else 320,
            spacing=6,
            auto_scroll=False,
        )

        def cerrar(e=None):
            dialog.open = False
            self.page.update()

        def abrir_resultado(resultado):
            cerrar()
            self.ir_a_resultado(resultado)


        def resultados_color_actual():
            return self._versiculos_marcados_por_color(selector.value)


        def guardar_color(e=None):
            resultados = resultados_color_actual()

            if not resultados:
                self._snack("No hay versiculos para guardar.")
                return

            cerrar()
            self._guardar_resultados_filtrados(
                resultados,
                f"Versiculos resaltados en {selector.value}",
            )


        def guardar_todos(e=None):
            resultados = self._versiculos_marcados_todos_colores()

            if not resultados:
                self._snack("No hay versiculos resaltados para guardar.")
                return

            cerrar()
            self._guardar_resultados_filtrados(
                resultados,
                "Todos los versiculos resaltados",
                incluir_color=True,
            )

        libros_expandidos = {}
        pagina_actual = {"valor": 0}
        LIBROS_POR_PAGINA = 5

        def renderizar(e=None):
            pagina_actual["valor"] = 0
            libros_expandidos.clear()
            _renderizar_pagina()

        def _renderizar_pagina(e=None):
            color = selector.value
            resultados = self._versiculos_marcados_por_color(color)
            lista.controls.clear()
            resumen.value = f"{len(resultados)} versiculo(s) resaltados en {color}."
            fondo = self._hex_color(color, ft.Colors.WHITE)
            texto_color = self._texto_color(color)
            borde = (
                BORDER_MARRON
                if self._es_blanco_borde(color)
                else ft.Colors.GREY_300
            )

            if not resultados:
                lista.controls.append(
                    ft.Container(
                        padding=10,
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, ft.Colors.GREY_300),
                        border_radius=6,
                        content=ft.Text("No hay versiculos con ese resaltado."),
                    )
                )
            else:
                # Agrupar por libro manteniendo el orden bíblico
                grupos = {}
                orden_libros = []
                for r in resultados:
                    libro = r["libro"]
                    if libro not in grupos:
                        grupos[libro] = []
                        orden_libros.append(libro)
                    grupos[libro].append(r)

                def _construir_grupo(libro, versiculos_libro):
                    expandido = libros_expandidos.setdefault(libro, False)
                    total = len(versiculos_libro)
                    filas_ref = {"ctrl": None}
                    icono_ref = {"ctrl": None}

                    def _toggle(e, _libro=libro):
                        libros_expandidos[_libro] = not libros_expandidos[_libro]
                        filas_ref["ctrl"].visible = libros_expandidos[_libro]
                        icono_ref["ctrl"].icon = (
                            ft.Icons.KEYBOARD_ARROW_UP
                            if libros_expandidos[_libro]
                            else ft.Icons.KEYBOARD_ARROW_DOWN
                        )
                        try:
                            filas_ref["ctrl"].update()
                            icono_ref["ctrl"].update()
                        except Exception:
                            pass

                    icono = ft.Icon(
                        ft.Icons.KEYBOARD_ARROW_UP if expandido else ft.Icons.KEYBOARD_ARROW_DOWN,
                        color=texto_color,
                        size=20,
                    )
                    icono_ref["ctrl"] = icono

                    encabezado = ft.GestureDetector(
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap=_toggle,
                        content=ft.Container(
                            padding=ft.Padding(left=10, top=6, right=10, bottom=6),
                            bgcolor=fondo,
                            border=ft.Border.all(1, borde),
                            border_radius=ft.BorderRadius(6, 6, 0 if expandido else 6, 0 if expandido else 6),
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(
                                        f"{libro}  ({total})",
                                        weight=ft.FontWeight.BOLD,
                                        color=texto_color,
                                        size=13,
                                    ),
                                    icono,
                                ],
                            ),
                        ),
                    )

                    filas_versiculos = ft.Column(
                        tight=True,
                        spacing=1,
                        visible=expandido,
                        controls=[
                            ft.GestureDetector(
                                mouse_cursor=ft.MouseCursor.CLICK,
                                on_tap=lambda e, r=v: abrir_resultado(r),
                                content=ft.Container(
                                    padding=ft.Padding(left=12, top=8, right=12, bottom=8),
                                    bgcolor=fondo,
                                    border=ft.Border(
                                        left=ft.BorderSide(1, borde),
                                        right=ft.BorderSide(1, borde),
                                        bottom=ft.BorderSide(1, borde),
                                    ),
                                    border_radius=ft.BorderRadius(0, 0, 6 if idx == len(versiculos_libro) - 1 else 0, 6 if idx == len(versiculos_libro) - 1 else 0),
                                    content=ft.Column(
                                        tight=True,
                                        spacing=3,
                                        controls=[
                                        ft.Text(
                                            f"{v['libro']} {v['capitulo']}:{v['versiculo']}",
                                            weight=ft.FontWeight.W_600,
                                            color=texto_color,
                                            size=13,
                                        ),
                                        ft.Text(
                                            v["texto"],
                                            color=texto_color,
                                            size=13,
                                        ),
                                        ],
                                    ),
                                ),
                            )
                            for idx, v in enumerate(versiculos_libro)
                        ],
                    )
                    filas_ref["ctrl"] = filas_versiculos

                    return ft.Column(tight=True, spacing=0, controls=[encabezado, filas_versiculos])

                # Paginación por libros
                total_paginas = max(1, -(-len(orden_libros) // LIBROS_POR_PAGINA))
                pagina = min(pagina_actual["valor"], total_paginas - 1)
                pagina_actual["valor"] = pagina
                inicio = pagina * LIBROS_POR_PAGINA
                libros_pagina = orden_libros[inicio: inicio + LIBROS_POR_PAGINA]

                for libro in libros_pagina:
                    lista.controls.append(_construir_grupo(libro, grupos[libro]))

                # Botones de página
                if total_paginas > 1:
                    def _ir_pagina(p):
                        def _go(e=None):
                            pagina_actual["valor"] = p
                            _renderizar_pagina()
                        return _go

                    botones_pag = [
                        ft.GestureDetector(
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=_ir_pagina(p),
                            content=ft.Container(
                                width=32,
                                height=32,
                                border_radius=4,
                                border=ft.Border.all(1.5, fondo if p == pagina else ft.Colors.GREY_400),
                                bgcolor=fondo if p == pagina else ft.Colors.TRANSPARENT,
                                content=ft.Text(
                                    str(p + 1),
                                    size=13,
                                    weight=ft.FontWeight.BOLD if p == pagina else ft.FontWeight.NORMAL,
                                    color=texto_color if p == pagina else TEXTO_PRINCIPAL,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                alignment=ft.alignment.center,
                            ),
                        )
                        for p in range(total_paginas)
                    ]
                    lista.controls.append(
                        ft.Container(
                            padding=ft.Padding(left=0, top=10, right=0, bottom=0),
                            content=ft.Row(
                                wrap=True,
                                spacing=6,
                                run_spacing=6,
                                controls=botones_pag,
                            ),
                        )
                    )

            try:
                resumen.update()
                lista.update()
            except (RuntimeError, AssertionError):
                pass

        selector.on_select = renderizar
        acciones_filtro = ft.Container(
            padding=ft.Padding(left=0, top=8, right=0, bottom=8),
            border=ft.Border(
                top=ft.BorderSide(1, BORDE_SUAVE),
                bottom=ft.BorderSide(1, BORDE_SUAVE),
            ),
            content=ft.Column(
                tight=True,
                spacing=8,
                controls=[
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        controls=[
                            ft.OutlinedButton(
                                "Guardar resaltado",
                                icon=ft.Icons.SAVE_ALT,
                                on_click=guardar_color,
                            ),
                        ],
                    ),
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        controls=[
                            ft.ElevatedButton(
                                "Guardar todo",
                                icon=ft.Icons.SAVE_ALT,
                                on_click=guardar_todos,
                            ),
                        ],
                    ),
                ],
            ),
        )
        dialog = ft.AlertDialog(
            title=ft.Text("Versiculos resaltados"),
            content=ft.Container(
                width=620 if not self.responsive.is_mobile() else 360,
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    controls=[
                        selector,
                        resumen,
                        acciones_filtro,
                        lista,
                    ],
                ),
            ),
            actions=[
                ft.TextButton("Cerrar", on_click=cerrar),
            ],
        )

        self.page.overlay.append(dialog)
        renderizar()
        dialog.open = True
        self.page.update()

    def _versiculos_marcados_por_color(self, color):
        resultados = []

        for libro in self.libros:
            for capitulo_indice, capitulo in enumerate(libro["capitulos"], start=1):
                for versiculo_indice, texto in enumerate(capitulo, start=1):
                    clave = verso_id(
                        libro["nombre"],
                        capitulo_indice,
                        versiculo_indice,
                    )

                    if self._normalizar_color(self.resaltados.get(clave)) != color:
                        continue

                    resultados.append(
                        {
                            "libro": libro["nombre"],
                            "capitulo": capitulo_indice,
                            "versiculo": versiculo_indice,
                            "texto": texto,
                        }
                    )

        return resultados

    def _versiculos_marcados_todos_colores(self):
        resultados = []

        for color in COLORES_RESALTADO:
            for resultado in self._versiculos_marcados_por_color(color):
                item = resultado.copy()
                item["color"] = color
                resultados.append(item)

        return resultados

    def _texto_resultados_filtrados(self, resultados, titulo, incluir_color=False):
        lineas = [titulo, ""]

        color_actual = None
        for resultado in resultados:
            color = resultado.get("color")

            if incluir_color and color and color != color_actual:
                if color_actual is not None:
                    lineas.append("")
                lineas.append(f"[{color}]")
                color_actual = color

            lineas.append(
                (
                    f"{resultado['libro']} "
                    f"{resultado['capitulo']}:{resultado['versiculo']} "
                    f"{resultado['texto']}"
                )
            )

        return "\n".join(lineas).strip()


    def _guardar_resultados_filtrados(self, resultados, titulo, incluir_color=False):
        texto = self._texto_resultados_filtrados(resultados, titulo, incluir_color)
        ArchivoLocalService.guardar_texto(
            self.page,
            texto,
            titulo,
            "Guardar filtro biblico en el dispositivo",
        )


    def _libro_por_nombre(self, nombre):
        for libro in self.libros:
            if libro.get("nombre") == nombre:
                return libro
        return None



    def codificar_libro_biblia(self, libro_nombre):
        self.dialog_exportar_biblia_codificada(
            alcance_preseleccionado="libro",
            libro_preseleccionado=libro_nombre,
        )

    def codificar_capitulo_biblia(self, libro_nombre, capitulo_numero):
        self.dialog_exportar_biblia_codificada(
            alcance_preseleccionado="capitulos",
            libro_preseleccionado=libro_nombre,
            capitulo_preseleccionado=capitulo_numero,
        )



    def _versos_rango_capitulos_para_exportar(self, libro_nombre, desde, hasta=None):
        libro = self._libro_por_nombre(libro_nombre)

        if not libro:
            return []

        capitulos = libro.get("capitulos", [])
        inicio = max(1, int(desde or 1))
        final = min(len(capitulos), int(hasta or inicio))

        if final < inicio:
            inicio, final = final, inicio

        resultados = []

        for numero_capitulo in range(inicio, final + 1):
            capitulo = capitulos[numero_capitulo - 1]
            resultados.extend(
                {
                    "libro": libro_nombre,
                    "capitulo": numero_capitulo,
                    "versiculo": numero_versiculo,
                    "texto": texto,
                }
                for numero_versiculo, texto in enumerate(capitulo, start=1)
            )

        return resultados

    def _versos_rango_versiculos_para_exportar(self, libro_nombre, capitulo, desde, hasta=None):
        libro = self._libro_por_nombre(libro_nombre)

        if not libro:
            return []

        capitulos = libro.get("capitulos", [])
        numero_capitulo = int(capitulo or 1)

        if numero_capitulo < 1 or numero_capitulo > len(capitulos):
            return []

        versiculos = capitulos[numero_capitulo - 1]
        inicio = max(1, int(desde or 1))
        final = min(len(versiculos), int(hasta or inicio))

        if final < inicio:
            inicio, final = final, inicio

        return [
            {
                "libro": libro_nombre,
                "capitulo": numero_capitulo,
                "versiculo": numero_versiculo,
                "texto": versiculos[numero_versiculo - 1],
            }
            for numero_versiculo in range(inicio, final + 1)
        ]

    def _versos_libro_para_exportar(self, libro_nombre):
        libro = self._libro_por_nombre(libro_nombre)
        total_capitulos = len(libro.get("capitulos", [])) if libro else 0
        return self._versos_rango_capitulos_para_exportar(libro_nombre, 1, total_capitulos)

    def _versos_rango_libros_para_exportar(self, desde, hasta=None):
        nombres = [libro.get("nombre", "") for libro in self.libros]

        try:
            inicio = nombres.index(desde)
        except ValueError:
            return []

        try:
            final = nombres.index(hasta or desde)
        except ValueError:
            final = inicio

        if final < inicio:
            inicio, final = final, inicio

        resultados = []
        for nombre in nombres[inicio : final + 1]:
            resultados.extend(self._versos_libro_para_exportar(nombre))
        return resultados

    def _versos_biblia_completa_para_exportar(self):
        resultados = []

        for libro in self.libros:
            resultados.extend(self._versos_libro_para_exportar(libro.get("nombre", "")))

        return resultados

    def _opciones_exportacion_codificada(self):
        opciones = []
        seleccion = self._versos_ordenados_para_compartir()

        if seleccion:
            etiqueta = (
                "Versiculo seleccionado"
                if len(seleccion) == 1
                else f"{len(seleccion)} versiculos seleccionados"
            )
            opciones.append(("seleccion", etiqueta))

        opciones.extend(
            [
                ("versiculos", "Versiculos por rango"),
                ("capitulos", "Capitulos por rango"),
                ("libros", "Libros por rango"),
                ("libro", "Libro completo"),
                ("biblia_completa", "Biblia completa"),
            ]
        )

        return opciones

    def _versos_para_exportacion_codificada(
        self,
        alcance,
        libro_nombre=None,
        libro_hasta=None,
        capitulo_desde=None,
        capitulo_hasta=None,
        versiculo_desde=None,
        versiculo_hasta=None,
    ):
        if alcance == "seleccion":
            return self._versos_ordenados_para_compartir()

        if alcance == "versiculos":
            return self._versos_rango_versiculos_para_exportar(
                libro_nombre,
                capitulo_desde,
                versiculo_desde,
                versiculo_hasta,
            )

        if alcance == "capitulos":
            return self._versos_rango_capitulos_para_exportar(
                libro_nombre,
                capitulo_desde,
                capitulo_hasta,
            )

        if alcance == "libro":
            return self._versos_libro_para_exportar(libro_nombre)

        if alcance == "libros":
            return self._versos_rango_libros_para_exportar(libro_nombre, libro_hasta)

        if alcance == "biblia_completa":
            return self._versos_biblia_completa_para_exportar()

        return []

    def dialog_exportar_biblia_codificada(
        self,
        e=None,
        alcance_preseleccionado=None,
        libro_preseleccionado=None,
        capitulo_preseleccionado=None,
        versiculo_preseleccionado=None,
    ):
        if self._solo_lectura():
            self._snack("El Nivel 1 permite solo lectura.")
            return
        return self._dialog_exportar_biblia_codificada_cuadricula(
            alcance_preseleccionado=alcance_preseleccionado,
            libro_preseleccionado=libro_preseleccionado,
            capitulo_preseleccionado=capitulo_preseleccionado,
            versiculo_preseleccionado=versiculo_preseleccionado,
        )
        opciones_alcance = self._opciones_exportacion_codificada()

        if not opciones_alcance:
            self._snack("Seleccione un versiculo, capitulo o libro para exportar.")
            return

        self._limpiar_flotantes_biblia()
        dialog_ref = {"control": None}
        libro_inicial = (
            libro_preseleccionado
            if self._libro_por_nombre(libro_preseleccionado)
            else self.libro_actual
            if self._libro_por_nombre(self.libro_actual)
            else self.libros[0]["nombre"]
        )
        capitulo_inicial = int(capitulo_preseleccionado or self.capitulo_actual or 1)
        versiculo_inicial = int(versiculo_preseleccionado or 1)
        ancho_page = getattr(self.page, "width", None) or 760
        ancho_selector = int(min(480, max(260, ancho_page - 96)))
        alcances_validos = {clave for clave, _etiqueta in opciones_alcance}
        alcance_actual = {
            "valor": (
                alcance_preseleccionado
                if alcance_preseleccionado in alcances_validos
                else opciones_alcance[0][0]
            )
        }
        botones_alcance = {}
        libro_hasta_personalizado = {"valor": False}
        selector_libro = ft.Dropdown(
            label="Libro",
            options=[ft.dropdown.Option(libro["nombre"]) for libro in self.libros],
            value=libro_inicial,
            width=ancho_selector,
            height=52,
            dense=True,
            menu_height=240,
            menu_width=ancho_selector,
            expand=False,
        )
        selector_libro_hasta = ft.Dropdown(
            label="Hasta libro",
            options=[ft.dropdown.Option(libro["nombre"]) for libro in self.libros],
            value=libro_inicial,
            width=ancho_selector,
            height=52,
            dense=True,
            menu_height=240,
            menu_width=ancho_selector,
            expand=False,
        )
        selector_capitulo_desde = ft.TextField(
            label="Desde capitulo",
            value=str(capitulo_inicial),
            width=ancho_selector,
            height=52,
            dense=True,
        )
        selector_capitulo_hasta = ft.TextField(
            label="Hasta capitulo",
            value=str(capitulo_inicial),
            width=ancho_selector,
            height=52,
            dense=True,
        )
        selector_versiculo_desde = ft.TextField(
            label="Desde versiculo",
            value=str(versiculo_inicial),
            width=ancho_selector,
            height=52,
            dense=True,
        )
        selector_versiculo_hasta = ft.TextField(
            label="Hasta versiculo",
            value=str(versiculo_inicial),
            width=ancho_selector,
            height=52,
            dense=True,
        )
        selector_formato = ft.Dropdown(
            label="Formato",
            options=[
                ft.dropdown.Option("txt", text="TXT"),
                ft.dropdown.Option("pdf", text="PDF"),
            ],
            value="txt",
            width=150,
            height=52,
            dense=True,
            menu_height=120,
            expand=False,
        )
        bloque_capitulos = ft.Column(
            tight=True,
            spacing=8,
            controls=[selector_capitulo_desde, selector_capitulo_hasta],
        )
        bloque_versiculos = ft.Column(
            tight=True,
            spacing=8,
            controls=[selector_versiculo_desde, selector_versiculo_hasta],
        )
        fila_libros = ft.Column(
            tight=True,
            spacing=10,
            controls=[selector_libro, selector_libro_hasta],
        )
        contenido = ft.ListView(
            expand=True,
            spacing=12,
            padding=0,
        )
        descripcion_alcance = ft.Text(size=12, color=TEXTO_SECUNDARIO)

        def numero_valido(valor, maximo, predeterminado=1):
            try:
                numero = int(str(valor).strip())
            except (TypeError, ValueError):
                numero = predeterminado
            return max(1, min(maximo, numero))

        def actualizar_versiculos(reiniciar=False):
            libro = self._libro_por_nombre(selector_libro.value)
            capitulos = libro.get("capitulos", []) if libro else []
            numero_capitulo = numero_valido(
                selector_capitulo_desde.value,
                max(1, len(capitulos)),
            )
            selector_capitulo_desde.value = str(numero_capitulo)
            if reiniciar:
                selector_capitulo_hasta.value = str(numero_capitulo)
            versiculos = capitulos[numero_capitulo - 1] if 0 < numero_capitulo <= len(capitulos) else []
            maximo = max(1, len(versiculos))
            if reiniciar:
                selector_versiculo_desde.value = "1"
                selector_versiculo_hasta.value = str(maximo)
            else:
                selector_versiculo_desde.value = str(numero_valido(selector_versiculo_desde.value, maximo))
                selector_versiculo_hasta.value = str(numero_valido(selector_versiculo_hasta.value, maximo))

        def actualizar_capitulos(reiniciar=False):
            libro = self._libro_por_nombre(selector_libro.value)
            total = len(libro.get("capitulos", [])) if libro else 0
            actual = self.capitulo_actual if selector_libro.value == self.libro_actual else 1
            selector_capitulo_desde.value = str(numero_valido(selector_capitulo_desde.value, max(1, total), actual))
            if reiniciar:
                selector_capitulo_hasta.value = selector_capitulo_desde.value
            else:
                selector_capitulo_hasta.value = str(
                    numero_valido(selector_capitulo_hasta.value, max(1, total), selector_capitulo_desde.value)
                )
            actualizar_versiculos(reiniciar=reiniciar and versiculo_preseleccionado is None)

        def actualizar_visibilidad(ev=None):
            alcance = alcance_actual["valor"]
            usa_libro = alcance in {"versiculos", "capitulos", "libro", "libros"}
            fila_libros.visible = usa_libro
            selector_libro_hasta.visible = alcance == "libros"
            bloque_capitulos.visible = alcance in {"versiculos", "capitulos"}
            selector_capitulo_hasta.visible = alcance == "capitulos"
            bloque_versiculos.visible = alcance == "versiculos"

            descripciones = {
                "seleccion": "Se exportaran los versiculos seleccionados en la lectura.",
                "versiculos": "Elija un libro, un capitulo y el rango de versiculos.",
                "capitulos": "Elija un libro y el rango de capitulos.",
                "libros": "Elija desde que libro hasta que libro desea exportar.",
                "libro": "Elija el libro completo que desea exportar.",
                "biblia_completa": "Se exportara toda la Biblia; no hace falta elegir rangos.",
            }
            descripcion_alcance.value = descripciones.get(alcance, "")
            for clave, boton in botones_alcance.items():
                activo = clave == alcance
                boton.style = ft.ButtonStyle(
                    color=ft.Colors.WHITE if activo else PURPURA_ACCENTO,
                    bgcolor=PURPURA_ACCENTO if activo else ft.Colors.with_opacity(0.5, ft.Colors.WHITE),
                    side=ft.BorderSide(1, PURPURA_ACCENTO),
                    shape=ft.RoundedRectangleBorder(radius=12),
                )
            if hasattr(contenido, "update"):
                try:
                    contenido.update()
                except Exception:
                    pass
            try:
                self.page.update()
            except Exception:
                pass

        def al_cambiar_libro(ev=None):
            actualizar_capitulos(reiniciar=True)
            if not libro_hasta_personalizado["valor"]:
                selector_libro_hasta.value = selector_libro.value
            actualizar_visibilidad()

        def al_cambiar_libro_hasta(ev=None):
            libro_hasta_personalizado["valor"] = True
            actualizar_visibilidad()

        def seleccionar_alcance(clave):
            alcance_actual["valor"] = clave
            actualizar_visibilidad()

        for clave, etiqueta in opciones_alcance:
            botones_alcance[clave] = ft.OutlinedButton(
                etiqueta,
                on_click=lambda ev, valor=clave: seleccionar_alcance(valor),
            )

        selector_libro.on_select = al_cambiar_libro
        selector_libro_hasta.on_select = al_cambiar_libro_hasta
        actualizar_capitulos(reiniciar=True)
        actualizar_visibilidad()

        def cerrar(ev=None):
            self._cerrar_flotante_biblia(dialog_ref["control"])

        def descargar(ev=None):
            libro = self._libro_por_nombre(selector_libro.value)
            capitulos = libro.get("capitulos", []) if libro else []
            capitulo_desde = numero_valido(selector_capitulo_desde.value, max(1, len(capitulos)))
            capitulo_hasta = numero_valido(selector_capitulo_hasta.value, max(1, len(capitulos)))
            versiculos_capitulo = (
                capitulos[capitulo_desde - 1]
                if 0 < capitulo_desde <= len(capitulos)
                else []
            )
            versiculo_desde = numero_valido(selector_versiculo_desde.value, max(1, len(versiculos_capitulo)))
            versiculo_hasta = numero_valido(selector_versiculo_hasta.value, max(1, len(versiculos_capitulo)))
            versos = self._versos_para_exportacion_codificada(
                alcance_actual["valor"],
                libro_nombre=selector_libro.value,
                libro_hasta=selector_libro_hasta.value,
                capitulo_desde=capitulo_desde,
                capitulo_hasta=capitulo_hasta,
                versiculo_desde=versiculo_desde,
                versiculo_hasta=versiculo_hasta,
            )

            if not versos:
                self._snack("No hay versiculos validos para exportar.")
                return

            try:
                ruta = self.exportador_biblia_codificada.exportar(
                    versos,
                    formato=selector_formato.value,
                    incluir_suma=False,
                    incluir_texto=False,
                )
            except Exception as error:
                self._snack(f"No se pudo preparar la exportacion: {error}")
                return

            cerrar()
            descargar_archivo(
                self.page,
                ruta,
                f"Descargar Biblia codificada ({str(selector_formato.value).upper()})",
            )

        contenido.controls = [
            ft.Text(
                "Elija versiculo, versiculos, capitulo, capitulos, libro o Biblia completa. "
                "Se descarga solo codigo numerico: _ entre letras y __ entre palabras.",
                size=12,
                color=TEXTO_SECUNDARIO,
            ),
            ft.Text("Seccion a exportar", size=13, weight=ft.FontWeight.BOLD),
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                controls=list(botones_alcance.values()),
            ),
            descripcion_alcance,
            fila_libros,
            bloque_capitulos,
            bloque_versiculos,
            selector_formato,
        ]
        dialog = self._crear_flotante_biblia(
            "Codificar Biblia en numeros",
            contenido,
            [
                ft.ElevatedButton("Descargar", icon=ft.Icons.DOWNLOAD, on_click=descargar),
                ft.TextButton("Cancelar", on_click=cerrar),
            ],
            ancho=560,
            alto=620,
        )
        dialog_ref["control"] = dialog
        self.page.overlay.append(dialog)
        self.page.update()

    def _dialog_exportar_biblia_codificada_cuadricula(
        self,
        alcance_preseleccionado=None,
        libro_preseleccionado=None,
        capitulo_preseleccionado=None,
        versiculo_preseleccionado=None,
    ):
        seleccion = {"libros": [], "capitulos": [], "versiculos": []}
        if alcance_preseleccionado == "seleccion" and self.versos_compartir:
            seleccion["versiculos"] = sorted(self.versos_compartir)
        elif libro_preseleccionado and alcance_preseleccionado == "libro":
            seleccion["libros"] = [libro_preseleccionado]
        elif libro_preseleccionado and alcance_preseleccionado == "capitulos":
            seleccion["capitulos"] = [
                clave_capitulo(libro_preseleccionado, capitulo_preseleccionado or 1)
            ]
        elif libro_preseleccionado and versiculo_preseleccionado:
            seleccion["versiculos"] = [
                clave_versiculo(
                    libro_preseleccionado,
                    capitulo_preseleccionado or 1,
                    versiculo_preseleccionado,
                )
            ]

        resumen = ft.Text(
            resumen_seleccion_biblica(seleccion), size=12, color=TEXTO_SECUNDARIO
        )
        selector_formato = ft.Dropdown(
            label="Formato",
            options=[
                ft.dropdown.Option("txt", text="TXT"),
                ft.dropdown.Option("pdf", text="PDF"),
            ],
            value="txt",
            width=160,
        )
        dialog = None

        def cerrar(e=None):
            self._cerrar_dialogo_biblia(dialog)

        def aplicar(nueva_seleccion):
            seleccion.clear()
            seleccion.update(nueva_seleccion)
            resumen.value = resumen_seleccion_biblica(seleccion)
            try:
                resumen.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass

        def abrir_selector(e=None):
            SelectorBibliaCuadricula(
                self.page,
                self.libros,
                aplicar,
                titulo="Contenido para codificar",
                seleccion_inicial=seleccion,
            ).abrir()

        def descargar(e=None):
            claves = expandir_seleccion_biblica(self.libros, seleccion)
            versos = self._versos_ordenados_para_compartir(claves)
            if not versos:
                self._snack("Seleccione al menos un contenido bíblico.")
                return
            try:
                ruta = self.exportador_biblia_codificada.exportar(
                    versos,
                    formato=selector_formato.value,
                    incluir_suma=False,
                    incluir_texto=False,
                )
            except Exception as error:
                self._snack(f"No se pudo preparar la exportación: {error}")
                return
            cerrar()
            descargar_archivo(
                self.page,
                ruta,
                f"Descargar Biblia codificada ({str(selector_formato.value).upper()})",
            )

        dialog = ft.AlertDialog(
            title=ft.Text("Codificar Biblia en números", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=470,
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    controls=[
                        ft.Text(
                            "Marque libros, capítulos o versículos independientes. "
                            "Todo se combinará en una sola descarga.",
                            size=12,
                            color=TEXTO_SECUNDARIO,
                        ),
                        ft.ElevatedButton(
                            "Seleccionar contenido",
                            icon=ft.Icons.GRID_VIEW,
                            on_click=abrir_selector,
                        ),
                        resumen,
                        selector_formato,
                    ],
                ),
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=cerrar),
                ft.ElevatedButton(
                    "Descargar", icon=ft.Icons.DOWNLOAD, on_click=descargar
                ),
            ],
        )
        self._abrir_dialogo_biblia(dialog)

    def _cerrar_flotante_biblia(self, control):
        if control is None:
            return

        try:
            control.open = False
        except Exception:
            pass

        try:
            if hasattr(self.page, "close"):
                self.page.close(control)
        except Exception:
            pass

        try:
            while control in self.page.overlay:
                self.page.overlay.remove(control)
        except Exception:
            pass

        try:
            self.page.update()
        except Exception:
            pass

    def _abrir_flotante_biblia(self, control):
        if control is None:
            return
        try:
            if control not in self.page.overlay:
                self.page.overlay.append(control)
            self.page.update()
        except Exception:
            pass

    def _programar_guardado_resaltados(self):
        """Agrupa cambios seguidos y evita bloquear el gesto de resaltado."""
        self._cache_primer_resaltado = {}
        self._version_guardado_resaltados += 1
        version = self._version_guardado_resaltados
        try:
            self.page.run_task(self._guardar_resaltados_diferido, version)
        except (RuntimeError, AssertionError, AttributeError):
            guardar_resaltados(self.resaltados)

    async def _guardar_resaltados_diferido(self, version):
        await asyncio.sleep(0.2)
        if version != self._version_guardado_resaltados:
            return

        datos = copy.deepcopy(self.resaltados)
        try:
            await asyncio.to_thread(guardar_resaltados, datos)
        except Exception:
            # La vista ya se actualizo; un fallo de disco no debe romper la lectura.
            return

    def _limpiar_flotantes_biblia(self):
        titulos_biblia = {
            "Guardar",
            "Compartir",
            "Guardar tarjeta",
            "Tarjeta del versiculo",
            "Tarjeta del versículo",
            "Guardado correctamente",
            "Pintar o despintar",
        }

        for control in list(getattr(self.page, "overlay", [])):
            titulo = ""

            try:
                title = getattr(control, "title", None)
                titulo = getattr(title, "value", "") or getattr(title, "text", "") or ""
            except Exception:
                titulo = ""

            if getattr(control, "data", None) == "biblia_flotante" or titulo in titulos_biblia:
                self._cerrar_flotante_biblia(control)

    def _crear_flotante_biblia(
        self,
        titulo,
        contenido,
        acciones,
        ancho=None,
        alto=None,
        al_cerrar=None,
    ):
        ancho_page = getattr(self.page, "width", None) or 760
        alto_page = getattr(self.page, "height", None) or 720
        es_movil = self.responsive.is_mobile()
        ancho_modal = min(ancho or 620, max(300, ancho_page - 32))
        alto_preferido = alto or (alto_page - 80)

        # En celular una fila de acciones se sale del modal. Las apilamos y
        # reservamos espacio para que cada opcion conserve su ancho legible.
        if es_movil and len(acciones) > 1:
            alto_preferido = max(alto_preferido, 220 + len(acciones) * 58)

        alto_modal = min(alto_preferido, max(320, alto_page - 40))
        acciones_control = (
            ft.Column(
                tight=True,
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.END,
                controls=acciones,
            )
            if es_movil
            else ft.Row(
                alignment=ft.MainAxisAlignment.END,
                spacing=10,
                controls=acciones,
            )
        )

        flotante_ref = {"control": None}

        def cerrar_superior(e=None):
            if callable(al_cerrar):
                al_cerrar()
            self._cerrar_flotante_biblia(flotante_ref["control"])

        flotante = ft.Container(
            data="biblia_flotante",
            width=ancho_page,
            height=alto_page,
            bgcolor=ft.Colors.with_opacity(0.62, ft.Colors.BLACK),
            alignment=ft.Alignment(0, 0),
            on_click=cerrar_superior,
            content=ft.Container(
                width=ancho_modal,
                height=alto_modal,
                padding=ft.Padding(24, 22, 24, 18),
                border_radius=26,
                bgcolor=PERLA_PANEL,
                shadow=sombra_suave(),
                on_click=lambda e: None,
                content=ft.Column(
                    spacing=14,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(
                                    titulo,
                                    expand=True,
                                    size=24,
                                    weight=ft.FontWeight.W_500,
                                    color=TEXTO_PRINCIPAL,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.CLOSE,
                                    tooltip="Cerrar",
                                    on_click=cerrar_superior,
                                ),
                            ],
                        ),
                        ft.Container(
                            expand=True,
                            alignment=ft.Alignment(0, 0),
                            content=teclado_flotante(contenido),
                        ),
                        acciones_control,
                    ],
                ),
            ),
        )
        flotante_ref["control"] = flotante
        return flotante






    def _texto_versiculo(self, libro_nombre, capitulo, versiculo):
        for libro in self.libros:
            if libro["nombre"] != libro_nombre:
                continue

            return libro["capitulos"][capitulo - 1][versiculo - 1]

        return ""

    def recargar(self):
        self._limpiar_seleccion_transitoria()
        self._version_guardado_resaltados += 1
        self.libros = BibliaService.libros()
        self.resaltados = cargar_resaltados()
        self.comentarios = cargar_comentarios()
        self._rangos_seleccion_lectura.clear()
        self.libro_actual = self.libros[0]["nombre"] if self.libros else None
        self.capitulo_actual = 1
        self.dropdown_libro.options = self._opciones_libros()
        self.dropdown_libro.value = self.libro_actual
        self.dropdown_capitulo.options = self._opciones_capitulos()
        self.dropdown_capitulo.value = "1" if self.libros else None
        self.modo_vista = "Portada"
        self.testamento_actual = None
        self.grupo_actual = None
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._refrescar_estructura()

    def _snack(self, mensaje):
        barra = getattr(self, "_snack_bar_biblia", None)
        if barra is None:
            barra = self._preparar_snack_biblia()

        contenido = getattr(barra, "content", None)
        if isinstance(contenido, ft.Text):
            contenido.value = mensaje
        barra.open = True
        try:
            self.page.update(barra)
        except (RuntimeError, AssertionError, AttributeError):
            self.page.snack_bar = barra
            self.page.update()

    def _preparar_snack_biblia(self):
        barra = getattr(self, "_snack_bar_biblia", None)
        if barra is None:
            barra = ft.SnackBar(content=ft.Text(""), open=False)
            self._snack_bar_biblia = barra
            self.page.snack_bar = barra
        return barra
