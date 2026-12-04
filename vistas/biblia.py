# Camino 2 - Biblia visual unificada
# Mantiene la logica del Camino 1 y solo mejora presentacion.

import asyncio
import copy
import json
import re
import unicodedata
from pathlib import Path

import flet as ft

from logica.biblia import (
    BIBLIA_ARCHIVO,
    buscar_texto,
    cargar_comentarios,
    cargar_resaltados,
    guardar_comentarios,
    guardar_resaltados,
    verso_id,
)
from logica.diccionario_hebreo import (
    entradas_diccionario,
    fragmentos_con_diccionario,
)
from services.biblia_service import BibliaService
from services.archivo_local_service import ArchivoLocalService
from services.exportador_biblia_codificada import ExportadorBibliaCodificada
from ui.clipboard import copiar_al_portapapeles
from ui.compartir import compartir_texto, descargar_archivo
from ui.responsive import Responsive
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
FUENTE_LECTURA_BIBLIA = "Georgia"
OPACIDAD_RESALTADO_LECTURA = 0.52
ESPERA_SELECTOR_COLOR_TEXTO = 1.35
ESPERA_SELECTOR_COLOR_OBJETIVO = 0.05
MARCADOR_COMENTARIO = " \u270E "
ULTIMA_LECTURA_ARCHIVO = Path("datos/ultima_lectura_biblia.json")
LIBROS_PALABRAS_CORDERO = {"mateo", "marcos", "lucas", "juan", "apocalipsis"}
COLOR_PALABRAS_CORDERO = "#C1121F"
class BibliaView:
    def __init__(self, page, router):
        self.page = page
        self.router = router
        self.responsive = Responsive(page)

        self.libros = BibliaService.libros()
        self.resaltados = cargar_resaltados()
        self.comentarios = cargar_comentarios()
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
        self.aviso_aceptado = False
        self.modo_vista = ultima_lectura.get("modo") or "Libros"
        self.objetivo_color = None
        self.objetivo_color_control = None
        self.objetivos_color = set()
        self.seleccion_texto_resaltado = None
        self._firma_seleccion_resaltado = None
        self._version_seleccion_resaltado = 0
        self._version_guardado_resaltados = 0
        self._indice_busqueda_programado = False
        self._dialog_color_contextual = None
        self._cache_primer_resaltado = {}
        self._cache_partes_resaltado_palabras = {}
        # Referencias a los textos ya montados: permiten repintar solamente el
        # parrafo afectado, sin reconstruir todo el capitulo o el libro.
        self._controles_texto_lectura = {}
        self._controles_tamano_lectura = {}
        self._rangos_seleccion_lectura = {}
        self._libro_completo_cargado = None
        self._siguiente_capitulo_libro = 1
        self._cargando_tramo_libro = False
        self._contenido_libro_completo = None
        self._perfil_tamano_biblia = None
        self._version_redimension_biblia = 0
        self._lista_barra_libros = None
        self._libro_barra_pendiente = None
        self.exportador_biblia_codificada = ExportadorBibliaCodificada()
        self.ultimos_resultados_busqueda = []
        self.ultima_busqueda_texto = ""
        self.panel_lectura = ft.ListView(
            expand=True,
            auto_scroll=False,
            spacing=6,
            # El carril derecho evita que el scrollbar superpuesto cubra texto seleccionable.
            padding=ft.Padding(left=0, top=0, right=34, bottom=0),
            build_controls_on_demand=True,
            cache_extent=120,
            # Evita enviar un evento Python por cada pixel desplazado.
            scroll_interval=180,
            on_scroll=self._al_desplazar_libro_completo,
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
                ft.dropdown.Option("Completa"),
                ft.dropdown.Option("Libros"),
                ft.dropdown.Option("Capitulos"),
                ft.dropdown.Option("Libro"),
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
            return min(24, max(13, int(valor or 16)))
        except (TypeError, ValueError):
            return 16

    def cambiar_tamano_fuente_lectura(self, delta):
        nuevo_tamano = self._normalizar_tamano_fuente(
            self.tamano_fuente_lectura + delta
        )
        if nuevo_tamano == self.tamano_fuente_lectura:
            return
        self.tamano_fuente_lectura = nuevo_tamano
        self._guardar_ultima_lectura()
        if self._actualizar_tamano_lectura_visible():
            return
        self._refrescar_lectura_actual()

    def _tamano_numero_lectura(self):
        return max(9, self.tamano_fuente_lectura - 5)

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
            self._programar_desplazamiento_barra_libros()
        except (RuntimeError, AssertionError, AttributeError):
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

        if self.modo_vista not in ("Libros", "Capitulos", "Libro", "Versiculos"):
            self.modo_vista = "Libros"

        if hasattr(self, "dropdown_libro"):
            self.dropdown_libro.value = self.libro_actual
        if hasattr(self, "dropdown_capitulo"):
            self.dropdown_capitulo.options = self._opciones_capitulos()
            self.dropdown_capitulo.value = str(self.capitulo_actual)
        if hasattr(self, "dropdown_modo"):
            self.dropdown_modo.value = self.modo_vista

    def _normalizar_texto_busqueda(self, texto):
        texto = str(texto or "").strip().lower().replace(".", " ")
        texto = unicodedata.normalize("NFD", texto)
        texto = "".join(
            caracter
            for caracter in texto
            if unicodedata.category(caracter) != "Mn"
        )
        texto = re.sub(r"\s+", " ", texto)
        return texto.strip()

    def _tiene_comentario(self, clave):
        comentario = self.comentarios.get(clave)
        return isinstance(comentario, dict) and bool(
            str(comentario.get("texto") or "").strip()
        )

    def _boton_comentario_titulo(self, clave, tooltip):
        """Abre el mismo comentario para titulos, capitulos y subtitulos."""
        tiene_comentario = self._tiene_comentario(clave)
        return ft.IconButton(
            icon=(
                ft.Icons.CHAT_BUBBLE
                if tiene_comentario
                else ft.Icons.CHAT_BUBBLE_OUTLINE
            ),
            tooltip=tooltip,
            icon_size=16,
            icon_color=NARANJA_ACCENTO if tiene_comentario else "#8C8279",
            width=28,
            height=28,
            on_click=lambda e, destino=clave: self.dialog_comentario_biblia(destino),
        )

    def _span_boton_comentario_titulo(self, clave):
        tiene_comentario = self._tiene_comentario(clave)
        return ft.TextSpan(
            MARCADOR_COMENTARIO,
            tooltip=(
                "Ver comentario"
                if tiene_comentario
                else "Agregar comentario"
            ),
            style=ft.TextStyle(
                size=self._tamano_numero_lectura(),
                color=NARANJA_ACCENTO if tiene_comentario else "#8C8279",
                weight=ft.FontWeight.BOLD if tiene_comentario else None,
            ),
            on_click=lambda e, destino=clave: self.dialog_comentario_biblia(destino),
        )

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

    def _refrescar_comentario_visible(self, clave):
        if str(clave).startswith(("LIBRO|", "CAP|", "SUB|")):
            self._refrescar_lectura_actual()
            return
        self._refrescar_lectura_colores({clave})

    def _guardar_datos_comentario(self, clave, texto):
        texto = str(texto or "").strip()

        if not texto:
            self.comentarios.pop(clave, None)
            return

        self.comentarios[clave] = {"texto": texto}

    def dialog_comentario_biblia(self, clave):
        comentario = self.comentarios.get(clave, {})
        comentario = comentario if isinstance(comentario, dict) else {}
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
        def cerrar(e=None):
            self._cerrar_dialogo_biblia(dialog)

        def borrar_texto(e=None):
            campo_texto.value = ""
            try:
                campo_texto.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass
            self._guardar_datos_comentario(clave, "")
            self._guardar_comentarios_biblia()
            self._refrescar_comentario_visible(clave)

        def guardar(e=None):
            texto = str(campo_texto.value or "").strip()
            self._guardar_datos_comentario(clave, texto)
            self._guardar_comentarios_biblia()
            cerrar()
            self._refrescar_comentario_visible(clave)

        acciones = [ft.TextButton("Cerrar" if not puede_editar else "Cancelar", on_click=cerrar)]
        if puede_editar and str(campo_texto.value or "").strip():
            acciones.append(
                ft.TextButton(
                    "Borrar texto",
                    icon=ft.Icons.DELETE_OUTLINE,
                    on_click=borrar_texto,
                )
            )
        if puede_editar:
            acciones.append(
                ft.ElevatedButton("Guardar", icon=ft.Icons.SAVE, on_click=guardar)
            )

        dialog = ft.AlertDialog(
            modal=False,
            title=self._titulo_seccion(
                self._referencia_comentario(clave),
                ft.Icons.CHAT_BUBBLE_OUTLINE,
                NARANJA_ACCENTO,
            ),
            content=ft.Container(
                width=ancho_dialogo,
                content=campo_texto,
            ),
            actions=acciones,
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self._abrir_dialogo_biblia(dialog)

    def on_enter(self):
        self.aviso_aceptado = False
        self._limpiar_seleccion_transitoria()

    def _precalentar_indice_busqueda(self):
        if self._indice_busqueda_programado:
            return
        self._indice_busqueda_programado = True
        try:
            self.page.run_task(self._construir_indice_busqueda_en_segundo_plano)
        except (RuntimeError, AssertionError, AttributeError):
            pass

    async def _construir_indice_busqueda_en_segundo_plano(self):
        try:
            await asyncio.to_thread(BibliaService.indice_busqueda)
        except Exception:
            self._indice_busqueda_programado = False

    def on_leave(self):
        self._limpiar_seleccion_transitoria()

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
        self._precalentar_indice_busqueda()

        if not self.aviso_aceptado:
            return self._aviso_inicial()

        self._render_lectura()

        return ft.Container(
            expand=True,
            padding=self._padding(),
            bgcolor=FONDO_BIBLIA_MODERNO,
            content=ft.Column(
                expand=True,
                spacing=6,
                controls=[
                    self._contenido(),
                ],
            ),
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
                            width=68,
                            height=68,
                            border_radius=24,
                            bgcolor=ft.Colors.with_opacity(0.10, PURPURA_ACCENTO),
                            alignment=ft.Alignment(0, 0),
                            content=ft.Icon(ft.Icons.BOOK, size=38, color=PURPURA_ACCENTO),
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
        self.router.refrescar()

    def _padding(self):
        if self.responsive.is_mobile():
            return 4
        if self.responsive.is_tablet():
            return 6
        return 6

    def _tarjeta_moderna(self, content, padding=20, expand=False, height=None, width=None):
        return ft.Container(
            expand=expand,
            height=height,
            width=width,
            padding=padding,
            bgcolor=TARJETA_BLANCA,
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


    def _barra_superior(self):
        return self._tarjeta_moderna(
            padding=18,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=14,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=56,
                                height=56,
                                border_radius=18,
                                bgcolor=ft.Colors.with_opacity(0.10, PURPURA_ACCENTO),
                                alignment=ft.Alignment(0, 0),
                                content=ft.Icon(ft.Icons.MENU_BOOK, color=PURPURA_ACCENTO, size=30),
                            ),
                            ft.Column(
                                tight=True,
                                spacing=2,
                                controls=[
                                    ft.Text(
                                        "Biblia",
                                        size=26 if self.responsive.is_mobile() else 34,
                                        weight=ft.FontWeight.BOLD,
                                        color=TEXTO_PRINCIPAL,
                                    ),
                                    ft.Text(
                                        "Lectura, búsqueda, resaltado y codificación bíblica.",
                                        size=13 if self.responsive.is_mobile() else 15,
                                        color=TEXTO_SECUNDARIO,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Container(
                        padding=ft.Padding(left=12, top=8, right=12, bottom=8),
                        border_radius=14,
                        bgcolor=GRIS_SUAVE,
                        border=ft.Border.all(1, BORDE_SUAVE),
                        on_click=lambda e: self.recargar(),
                        content=ft.Row(
                            tight=True,
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.REFRESH, size=18, color=TEXTO_SECUNDARIO),
                                ft.Text("Recargar", size=13, color=TEXTO_SECUNDARIO, weight=ft.FontWeight.BOLD),
                            ],
                        ),
                    ),
                ],
            ),
        )

    def _contenido(self):
        lectura = self._panel_lectura()
        puede_buscar = self._puede("biblia_buscar")

        if self.responsive.width() < 820:
            return ft.Column(
                expand=True,
                spacing=8,
                controls=[
                    self._barra_compacta_lectura(puede_buscar),
                    ft.Container(expand=True, content=lectura),
                ],
            )

        return ft.Row(
            expand=True,
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                self._riel_lateral_navegacion(puede_buscar),
                ft.Container(expand=True, content=lectura),
                self._riel_lateral_resaltado(),
            ],
        )

    def _barra_compacta_lectura(self, puede_buscar):
        botones = [
            self._boton_lateral(ft.Icons.ARROW_BACK, "Volver", lambda e: self.volver_lectura()),
        ]
        if puede_buscar:
            botones.append(self._boton_lateral(ft.Icons.SEARCH, "Buscar", self.dialog_busqueda))
        botones.extend(
            [
                self._boton_lateral(ft.Icons.ZOOM_IN, "Aumentar letra", lambda e: self.cambiar_tamano_fuente_lectura(1)),
                self._boton_lateral(ft.Icons.ZOOM_OUT, "Achicar letra", lambda e: self.cambiar_tamano_fuente_lectura(-1)),
                self._boton_lateral(ft.Icons.PIN, "Codificar secciones en numeros", lambda e: self.dialog_exportar_biblia_codificada(), color=PURPURA_ACCENTO),
            ]
        )
        return ft.Container(
            padding=ft.Padding(left=6, top=4, right=6, bottom=4),
            bgcolor=ft.Colors.with_opacity(0.82, ft.Colors.WHITE),
            border=ft.Border.all(1, BORDE_SUAVE),
            border_radius=12,
            content=ft.Row(wrap=True, spacing=2, run_spacing=2, controls=botones),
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

    def _riel_lateral_navegacion(self, puede_buscar):
        botones = [
            self._boton_lateral(
                ft.Icons.ARROW_BACK,
                "Volver",
                lambda e: self.volver_lectura(),
                activo=self.modo_vista in ("Capitulos", "Libro", "Versiculos"),
            ),
        ]

        if puede_buscar:
            botones.append(
                self._boton_lateral(ft.Icons.SEARCH, "Buscar", self.dialog_busqueda)
            )

        if self.libro_actual and self.modo_vista == "Capitulos":
            botones.append(
                self._boton_lateral(
                    ft.Icons.ARTICLE,
                    "Leer libro completo",
                    lambda e: self.ir_a_libro_completo(self.libro_actual),
                )
            )

        return ft.Container(
            width=48,
            padding=ft.Padding(left=3, top=4, right=3, bottom=4),
            bgcolor=ft.Colors.with_opacity(0.70, ft.Colors.WHITE),
            border=ft.Border.all(1, BORDE_SUAVE),
            border_radius=14,
            content=ft.Column(
                tight=True,
                spacing=4,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=botones,
            ),
        )

    def _riel_lateral_resaltado(self):
        puede_color = self._puede("biblia_color") and not self._solo_lectura()
        puede_marcas = self._puede("biblia_marcas")
        puede_cordero = self._puede("biblia_cordero")
        puede_diccionario = self._puede("biblia_diccionario_hebreo")

        botones = [
            self._boton_lateral(ft.Icons.ZOOM_IN, "Aumentar letra", lambda e: self.cambiar_tamano_fuente_lectura(1)),
            self._boton_lateral(ft.Icons.ZOOM_OUT, "Achicar letra", lambda e: self.cambiar_tamano_fuente_lectura(-1)),
        ]

        self._boton_seleccion_multiple_control = None
        botones.append(
            self._boton_lateral(
                ft.Icons.PIN,
                "Codificar secciones en numeros",
                lambda e: self.dialog_exportar_biblia_codificada(),
                color=PURPURA_ACCENTO,
            )
        )
        if puede_diccionario:
            botones.append(self._boton_lateral(ft.Icons.MENU_BOOK, "Diccionario hebreo", lambda e: self.dialog_diccionario_hebreo(), color=PURPURA_ACCENTO))
        if puede_cordero:
            botones.append(self._boton_lateral(ft.Icons.RECORD_VOICE_OVER, "Palabras del Cordero", lambda e: self.dialog_palabras_cordero(), color=COLOR_PALABRAS_CORDERO))
        if puede_marcas:
            botones.append(self._boton_lateral(ft.Icons.FILTER_ALT, "Ver resaltados", lambda e: self.dialog_versiculos_por_color(), color=VERDE_ACCENTO))

        return ft.Container(
            width=48,
            padding=ft.Padding(left=3, top=4, right=3, bottom=4),
            bgcolor=ft.Colors.with_opacity(0.70, ft.Colors.WHITE),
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
                padding=ft.Padding(left=4, top=4, right=4, bottom=4),
                content=self.panel_lectura,
            ),
        ]

        return self._tarjeta_moderna(
            expand=True,
            padding=12 if self.responsive.is_mobile() else 22,
            content=ft.Column(
                expand=True,
                spacing=0,
                controls=controles_lectura,
            ),
        )

    def _barra_navegacion_rapida(self, controles):
        return ft.Container(
            height=58,
            margin=ft.Margin(left=0, top=10, right=0, bottom=2),
            padding=ft.Padding(left=4, top=4, right=4, bottom=8),
            bgcolor=GRIS_SUAVE,
            border=ft.Border.all(1, BORDE_SUAVE),
            border_radius=8,
            content=ft.ListView(
                expand=True,
                horizontal=True,
                spacing=6,
                # El espacio inferior es exclusivo para el scrollbar y evita
                # que se superponga con los chips de navegacion.
                padding=ft.Padding(left=2, top=0, right=2, bottom=8),
                build_controls_on_demand=True,
                cache_extent=120,
                scroll=ft.Scrollbar(
                    thickness=5,
                    radius=3,
                    interactive=True,
                    orientation=ft.ScrollbarOrientation.BOTTOM,
                ),
                controls=controles,
            ),
        )

    def _chip_navegacion_rapida(
        self,
        texto,
        seleccionado,
        on_tap,
        ancho=None,
        clave_desplazamiento=None,
    ):
        return ft.GestureDetector(
            key=clave_desplazamiento,
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=on_tap,
            content=ft.Container(
                width=ancho,
                height=34,
                alignment=ft.Alignment(0, 0),
                padding=ft.Padding(left=12, top=0, right=12, bottom=0),
                bgcolor=MARRON_PERLA if seleccionado else ft.Colors.WHITE,
                border=ft.Border.all(
                    2 if seleccionado else 1,
                    MARRON_ACENTO if seleccionado else BORDE_SUAVE,
                ),
                border_radius=8,
                content=ft.Text(
                    texto,
                    size=12,
                    weight=ft.FontWeight.BOLD if seleccionado else ft.FontWeight.W_500,
                    color=TEXTO_PRINCIPAL,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ),
        )

    def _barra_rapida_libros(self):
        barra = self._barra_navegacion_rapida(
            [
                self._chip_navegacion_rapida(
                    libro["nombre"],
                    libro["nombre"] == self.libro_actual,
                    lambda e, nombre=libro["nombre"]: self._ir_a_libro_desde_barra(nombre),
                    ancho=min(148, max(82, len(libro["nombre"]) * 8 + 28)),
                    clave_desplazamiento=self._clave_desplazamiento_libro(libro["nombre"]),
                )
                for libro in self.libros
            ]
        )
        self._lista_barra_libros = barra.content
        return barra

    def _clave_desplazamiento_libro(self, nombre):
        return f"barra-libro-{self._normalizar_texto_busqueda(nombre).replace(' ', '-')}"

    def _ir_a_libro_desde_barra(self, nombre):
        if nombre == self.libro_actual and self.modo_vista == "Libro":
            return
        self._libro_barra_pendiente = nombre
        self.ir_a_libro_completo(nombre)

    def _programar_desplazamiento_barra_libros(self):
        nombre = self._libro_barra_pendiente
        if not nombre:
            return
        self._libro_barra_pendiente = None
        try:
            self.page.run_task(self._desplazar_barra_libros_a_seleccion, nombre)
        except (RuntimeError, AssertionError, AttributeError):
            pass

    async def _desplazar_barra_libros_a_seleccion(self, nombre):
        # La barra se crea durante el refresco; cedemos un ciclo para que Flet la monte.
        await asyncio.sleep(0.03)
        lista = self._lista_barra_libros
        if lista is None:
            return
        try:
            await lista.scroll_to(
                scroll_key=self._clave_desplazamiento_libro(nombre),
                duration=180,
            )
        except (RuntimeError, AssertionError, AttributeError):
            return

    def _barra_rapida_capitulos(self):
        libro = self._libro_actual()
        if not libro:
            return ft.Container(visible=False, height=0)

        return self._barra_navegacion_rapida(
            [
                self._chip_navegacion_rapida(
                    str(numero),
                    numero == self.capitulo_actual,
                    lambda e, capitulo=numero: self._ir_a_capitulo_desde_barra(capitulo),
                    ancho=42 if numero < 10 else 50,
                )
                for numero in range(1, len(libro.get("capitulos", [])) + 1)
            ]
        )

    def _ir_a_capitulo_desde_barra(self, capitulo):
        if capitulo == self.capitulo_actual:
            return
        self.cambiar_capitulo_valor(capitulo)



    def dialog_busqueda(self, e=None):
        """Abre un cuadro compacto; los resultados se crean en otro dialogo.

        Evitar mutar controles dentro de un AlertDialog abierto previene que Flet
        conserve una superficie vacia de ListView antes de una busqueda.
        """
        if not self._puede("biblia_buscar"):
            self._snack("La busqueda requiere el Nivel 2.")
            return
        ancho = 350 if self.responsive.is_mobile() else 560
        campo = ft.TextField(
            label="Buscar en toda la Biblia",
            prefix_icon=ft.Icons.SEARCH,
            autofocus=True,
            expand=True,
            always_call_on_tap=True,
            on_click=lambda ev: campo.focus(),
            on_tap_outside=lambda ev: ocultar_teclado(self.page, ev.control),
        )
        modo = ft.Dropdown(
            label="Vista de resultados",
            value="Por libros",
            width=180,
            options=[
                ft.dropdown.Option("Por libros"),
                ft.dropdown.Option("Todos juntos"),
            ],
        )

        def crear_flotante_busqueda(titulo, contenido, ancho_modal, al_cerrar):
            """Flotante con fondo clickeable y cuadro central independiente."""
            ancho_pagina = getattr(self.page, "width", None) or 760
            alto_pagina = getattr(self.page, "height", None) or 720
            fondo = ft.GestureDetector(
                on_tap=lambda ev: al_cerrar(),
                content=ft.Container(
                    width=ancho_pagina,
                    height=alto_pagina,
                    bgcolor=ft.Colors.with_opacity(0.62, ft.Colors.BLACK),
                ),
            )
            cuadro = ft.Container(
                width=min(ancho_modal, max(300, ancho_pagina - 32)),
                padding=ft.Padding(24, 22, 24, 20),
                border_radius=24,
                bgcolor=PERLA_PANEL,
                shadow=sombra_suave(),
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    controls=[
                        ft.Text(
                            titulo,
                            size=24,
                            weight=ft.FontWeight.W_500,
                            color=TEXTO_PRINCIPAL,
                        ),
                        contenido,
                    ],
                ),
            )
            return ft.Stack(
                data="biblia_flotante",
                width=ancho_pagina,
                height=alto_pagina,
                alignment=ft.Alignment(0, 0),
                controls=[fondo, cuadro],
            )

        def cerrar_dialogo(dialogo):
            self._cerrar_flotante_biblia(dialogo)

        def abrir_resultados(resultados, vista):
            alto_pagina = getattr(self.page, "height", None)
            if alto_pagina is None and hasattr(self.page, "window"):
                alto_pagina = getattr(self.page.window, "height", None)
            if self.responsive.is_mobile():
                alto_lista = max(220, min(330, int((alto_pagina or 720) - 330)))
            else:
                alto_lista = max(260, min(510, int((alto_pagina or 760) - 265)))
            lista = ft.ListView(
                height=alto_lista,
                spacing=7,
                padding=ft.Padding(left=0, top=0, right=8, bottom=0),
            )
            estado_resultados = {
                "limite": 30,
                "libros_abiertos": {},
            }
            conteo_libros = {}
            for resultado in resultados:
                libro = resultado.get("libro", "")
                if libro:
                    conteo_libros[libro] = conteo_libros.get(libro, 0) + 1
            libros_encontrados = ", ".join(
                f"{libro} ({cantidad})"
                for libro, cantidad in conteo_libros.items()
            )

            dialogo_resultados_ref = {"control": None}

            def cerrar_resultados(ev=None):
                cerrar_dialogo(dialogo_resultados_ref["control"])

            def abrir_resultado(resultado):
                cerrar_resultados()
                self.ir_a_resultado(resultado)

            resumen_resultados = ft.Text(
                size=12,
                color=TEXTO_SECUNDARIO,
            )

            def renderizar_resultados():
                """Muestra resultados por tramos para no sobrecargar la ventana."""
                limite = min(estado_resultados["limite"], len(resultados))
                visibles = resultados[:limite]
                lista.controls.clear()

                if vista == "Por libros":
                    for titulo, grupo in self._grupos_resultados_busqueda(visibles):
                        clave_grupo = titulo.rsplit(" (", 1)[0]
                        abierto = estado_resultados["libros_abiertos"].setdefault(clave_grupo, True)
                        cuerpo = ft.Container(
                            visible=abierto,
                            padding=ft.Padding(left=4, top=2, right=0, bottom=6),
                            content=ft.Column(
                                spacing=7,
                                controls=[
                                    self._control_resultado_busqueda(
                                        resultado,
                                        al_abrir=lambda r=resultado: abrir_resultado(r),
                                    )
                                    for resultado in grupo
                                ],
                            ),
                        )
                        icono = ft.Icon(
                            ft.Icons.KEYBOARD_ARROW_DOWN if abierto else ft.Icons.KEYBOARD_ARROW_RIGHT,
                            color=PURPURA_ACCENTO,
                            size=20,
                        )

                        def alternar_grupo(ev, clave=clave_grupo, contenido=cuerpo, indicador=icono):
                            nuevo_estado = not estado_resultados["libros_abiertos"].get(clave, True)
                            estado_resultados["libros_abiertos"][clave] = nuevo_estado
                            contenido.visible = nuevo_estado
                            indicador.name = (
                                ft.Icons.KEYBOARD_ARROW_DOWN
                                if nuevo_estado
                                else ft.Icons.KEYBOARD_ARROW_RIGHT
                            )
                            lista.update()

                        lista.controls.extend([
                            ft.GestureDetector(
                                on_tap=alternar_grupo,
                                content=ft.Container(
                                    padding=ft.Padding(left=8, top=8, right=8, bottom=8),
                                    border_radius=8,
                                    bgcolor="#F7F0FA",
                                    content=ft.Row(
                                        spacing=6,
                                        controls=[
                                            icono,
                                            ft.Text(
                                                titulo,
                                                size=12,
                                                weight=ft.FontWeight.BOLD,
                                                color=PURPURA_ACCENTO,
                                            ),
                                        ],
                                    ),
                                ),
                            ),
                            cuerpo,
                        ])
                else:
                    lista.controls.extend(
                        self._control_resultado_busqueda(
                            resultado,
                            al_abrir=lambda r=resultado: abrir_resultado(r),
                        )
                        for resultado in visibles
                    )

                resumen_resultados.value = (
                    f"Mostrando {limite} de {len(resultados)} resultados."
                )
                if limite < len(resultados):
                    lista.controls.append(
                        ft.Container(
                            alignment=ft.Alignment(0, 0),
                            padding=ft.Padding(top=6, bottom=4),
                            content=ft.OutlinedButton(
                                "Ver 30 mas",
                                icon=ft.Icons.ADD,
                                on_click=lambda ev: cargar_mas(),
                            ),
                        )
                    )
                if lista.page:
                    lista.update()

            def cargar_mas():
                estado_resultados["limite"] += 30
                renderizar_resultados()

            contenido = ft.Column(
                width=ancho,
                tight=True,
                spacing=10,
                controls=[
                    resumen_resultados,
                    ft.Text(
                        f"Libros: {libros_encontrados}",
                        size=11,
                        color=PURPURA_ACCENTO,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        spacing=8,
                        controls=[
                            ft.ElevatedButton(
                                "Guardar",
                                icon=ft.Icons.SAVE_ALT,
                                on_click=self.guardar_busqueda,
                            ),
                            ft.TextButton("Cerrar", on_click=cerrar_resultados),
                        ],
                    ),
                    ft.Container(
                        height=alto_lista + 16,
                        padding=8,
                        border=ft.Border.all(1, BORDE_SUAVE),
                        border_radius=12,
                        bgcolor="#FFFFFF",
                        content=lista,
                    ),
                ],
            )
            dialogo_resultados = crear_flotante_busqueda(
                "Resultados de la busqueda", contenido, ancho + 48, cerrar_resultados
            )
            dialogo_resultados_ref["control"] = dialogo_resultados
            self.page.overlay.append(dialogo_resultados)
            self.page.update()
            # La lista debe pertenecer primero al flotante y a la pagina. En
            # Flet Web, actualizarla antes de este punto provoca el error
            # "Control must be added to the page first".
            renderizar_resultados()

        def ejecutar_busqueda(ev=None):
            termino = (campo.value or "").strip()
            if not termino:
                self._snack("Escriba una palabra para buscar.")
                return

            try:
                resultados = buscar_texto(
                    self.libros or [],
                    termino,
                    indice=BibliaService.indice_busqueda(),
                )
            except Exception:
                self._snack("No se pudo realizar la busqueda. Intente nuevamente.")
                return

            ocultar_teclado(self.page, campo)
            self.ultima_busqueda_texto = termino
            self.ultimos_resultados_busqueda = resultados
            cerrar_busqueda()
            if not self.ultimos_resultados_busqueda:
                self._snack("No se encontraron resultados para esta busqueda.")
                return
            abrir_resultados(
                self.ultimos_resultados_busqueda,
                modo.value or "Por libros",
            )

        campo.on_submit = ejecutar_busqueda
        contenido_busqueda = ft.Column(
            width=ancho,
            tight=True,
            spacing=10,
            controls=[
                campo,
                ft.Row(
                    wrap=True,
                    spacing=8,
                    run_spacing=8,
                    controls=[
                        modo,
                        ft.ElevatedButton(
                            "Buscar",
                            icon=ft.Icons.SEARCH,
                            on_click=ejecutar_busqueda,
                        ),
                        ft.TextButton(
                            "Cancelar",
                            on_click=lambda ev: cerrar_busqueda(),
                        ),
                    ],
                ),
            ],
        )
        dialogo_busqueda_ref = {"control": None}

        def cerrar_busqueda(ev=None):
            self._cerrar_flotante_biblia(dialogo_busqueda_ref["control"])

        dialogo_busqueda = crear_flotante_busqueda(
            "Buscar", contenido_busqueda, ancho + 48, cerrar_busqueda
        )
        dialogo_busqueda_ref["control"] = dialogo_busqueda
        self.page.overlay.append(dialogo_busqueda)
        self.page.update()

    def dialog_palabras_cordero(self, e=None):
        if not self._puede("biblia_cordero"):
            self._snack("Las palabras del Cordero requieren el Nivel 3.")
            return
        resultados = self._versiculos_palabras_cordero()
        libros_disponibles = []

        for resultado in resultados:
            libro = resultado.get("libro", "")
            if libro and libro not in libros_disponibles:
                libros_disponibles.append(libro)

        selector_libro = ft.Dropdown(
            label="Filtrar por libro",
            value="Todos",
            options=[ft.dropdown.Option("Todos")] + [
                ft.dropdown.Option(libro)
                for libro in libros_disponibles
            ],
        )
        alto_pagina = getattr(self.page, "height", None)
        if alto_pagina is None and hasattr(self.page, "window"):
            alto_pagina = getattr(self.page.window, "height", None)
        alto_dialogo = max(430, min(620, int((alto_pagina or 760) - 150)))
        lista = ft.ListView(
            expand=True,
            spacing=8,
            padding=ft.Padding(left=0, top=0, right=8, bottom=0),
        )
        contador = ft.Text(size=12, color=TEXTO_SECUNDARIO)

        def resultados_visibles():
            libro = selector_libro.value or "Todos"

            if libro == "Todos":
                return resultados

            return [
                resultado
                for resultado in resultados
                if resultado.get("libro") == libro
            ]

        def cerrar(ev=None):
            self._cerrar_dialogo_biblia(dialog)

        def actualizar_contador():
            total = len(self.versos_compartir)
            visibles = len(resultados_visibles())
            contador.value = (
                f"{visibles} visibles | {total} seleccionado"
                if total == 1
                else f"{visibles} visibles | {total} seleccionados"
            )
            try:
                contador.update()
            except (RuntimeError, AssertionError):
                pass

        def alternar(vid):
            self.toggle_verso_compartir(vid, refrescar=False)
            renderizar_lista()
            actualizar_contador()

        def seleccionar_todos(ev=None):
            for resultado in resultados_visibles():
                self.versos_compartir.add(resultado["id"])
            self.modo_compartir_multiple = True
            renderizar_lista()
            actualizar_contador()

        def deseleccionar_todos(ev=None):
            self.versos_compartir.clear()
            renderizar_lista()
            actualizar_contador()

        def abrir(vid):
            cerrar()
            self.ir_a_verso_clave(vid)

        def compartir(ev=None):
            if not self.versos_compartir:
                self._snack("Seleccione al menos un versiculo.")
                return
            cerrar()
            self.compartir_seleccion()

        def renderizar_lista():
            lista.controls.clear()
            visibles = resultados_visibles()

            if not visibles:
                lista.controls.append(
                    ft.Text(
                        "No se detectaron palabras en rojo con la regla actual.",
                        color=TEXTO_SECUNDARIO,
                    )
                )
            else:
                for resultado in visibles:
                    vid = resultado["id"]
                    seleccionado = vid in self.versos_compartir
                    lista.controls.append(
                        ft.Container(
                            padding=10,
                            border_radius=14,
            bgcolor="#FFF7D6" if seleccionado else ft.Colors.WHITE,
                            border=ft.Border.all(
                                2 if seleccionado else 1,
                                NARANJA_ACCENTO if seleccionado else BORDE_SUAVE,
                            ),
                            content=ft.Row(
                                spacing=8,
                                vertical_alignment=ft.CrossAxisAlignment.START,
                                controls=[
                                    ft.Checkbox(
                                        value=seleccionado,
                                        tooltip=(
                                            "Quitar de la seleccion"
                                            if seleccionado
                                            else "Agregar a la seleccion"
                                        ),
                                        on_change=lambda ev, v=vid: alternar(v),
                                    ),
                                    ft.Container(
                                        expand=True,
                                        on_click=lambda ev, v=vid: alternar(v),
                                        content=ft.Column(
                                            tight=True,
                                            spacing=4,
                                            controls=[
                                                ft.Text(
                                                    resultado["referencia"],
                                                    size=13,
                                                    weight=ft.FontWeight.BOLD,
                                                    color=COLOR_PALABRAS_CORDERO,
                                                ),
                                                self._texto_versiculo_visual(
                                                    resultado["libro"],
                                                    resultado["texto"],
                                                    TEXTO_PRINCIPAL,
                                                    expand=False,
                                                ),
                                            ],
                                        ),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.OPEN_IN_NEW,
                                        tooltip="Abrir versiculo",
                                        icon_color=TEXTO_SECUNDARIO,
                                        on_click=lambda ev, v=vid: abrir(v),
                                    ),
                                ],
                            ),
                        )
                    )

            try:
                lista.update()
            except (RuntimeError, AssertionError):
                pass

        def cambiar_filtro(ev=None):
            renderizar_lista()
            actualizar_contador()

        selector_libro.on_select = cambiar_filtro
        renderizar_lista()
        actualizar_contador()

        acciones_inferiores = ft.Container(
            padding=ft.Padding(left=0, top=10, right=0, bottom=0),
            border=ft.Border(
                top=ft.BorderSide(1, BORDE_SUAVE),
            ),
            bgcolor=ft.Colors.WHITE,
            content=ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                alignment=ft.MainAxisAlignment.END,
                controls=[
                    ft.TextButton("Seleccionar todo", on_click=seleccionar_todos),
                    ft.TextButton("Deseleccionar todo", on_click=deseleccionar_todos),
                    ft.TextButton("Cerrar", on_click=cerrar),
                ],
            ),
        )

        dialog = ft.AlertDialog(
            title=ft.Text("Palabras del Cordero"),
            content=ft.Container(
                width=760,
                height=alto_dialogo,
                content=ft.Column(
                    expand=True,
                    spacing=12,
                    controls=[
                        ft.Text(
                            "Versiculos donde la app detecta las palabras en rojo.",
                            size=12,
                            color=TEXTO_SECUNDARIO,
                        ),
                        selector_libro,
                        contador,
                        ft.Container(
                            expand=True,
                            content=lista,
                        ),
                        acciones_inferiores,
                    ],
                ),
            ),
        )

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

        def cerrar(e=None):
            self._cerrar_selector_color_contextual()

        def aplicar(nombre):
            def _aplicar(e=None):
                self.color_actual = self._normalizar_color(nombre)
                cerrar()
                if hay_texto:
                    self._resaltar_seleccion_texto_actual()
                else:
                    self.seleccionar_color(self.color_actual)
            return _aplicar

        def despintar(e=None):
            cerrar()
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
            cerrar()
            if hay_texto and isinstance(self.seleccion_texto_resaltado, dict):
                texto_copia = str(self.seleccion_texto_resaltado.get("texto") or "").strip()
                if texto_copia:
                    copiar_al_portapapeles(self.page, texto_copia)
                    self._snack("Texto copiado al portapapeles.")

        titulo_dialog = "Subrayar texto" if hay_texto else "Color del texto"

        botones_accion = [
            ft.OutlinedButton("Despintar", icon=ft.Icons.FORMAT_COLOR_RESET, on_click=despintar),
        ]
        if hay_texto:
            botones_accion.insert(0, ft.OutlinedButton("Copiar", icon=ft.Icons.COPY, on_click=copiar_texto))

        bs = ft.BottomSheet(
            open=True,
            on_dismiss=lambda e: None,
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
            if self._normalizar_texto_busqueda(item.get("texto")) != self._normalizar_texto_busqueda(texto)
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

        texto_normalizado = self._normalizar_texto_busqueda(texto)
        texto_versiculo = self._normalizar_texto_busqueda(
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
                for marca in [self._normalizar_texto_busqueda(item.get("texto"))]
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

    def _texto_color(self, color, default=ft.Colors.BLACK):
        color = self._normalizar_color(color)
        return COLORES_TEXTO_RESALTADO.get(color, default)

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

            numero = segmento.get("versiculo")
            try:
                numero = int(numero)
                verso = verso_id(libro_nombre, capitulo_numero, numero)
            except (TypeError, ValueError):
                verso = None

            if verso:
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
        self._cache_primer_resaltado = {}
        self._cache_partes_resaltado_palabras.clear()
        self._controles_versiculos.clear()
        self._controles_texto_lectura.clear()
        self._controles_tamano_lectura.clear()
        self._rangos_seleccion_lectura.clear()
        self.panel_lectura.controls.clear()
        # El callback solo es necesario mientras se lee un libro completo.
        self.panel_lectura.on_scroll = (
            self._al_desplazar_libro_completo
            if self.modo_vista == "Libro"
            else None
        )

        if not self.libros:
            return

        if not self.modo_vista or self.modo_vista == "Completa":
            self.modo_vista = "Libros"
            self._render_libros()
            return

        if self.modo_vista == "Libros":
            self._render_libros()
            return

        if self.modo_vista == "Capitulos":
            self._render_capitulos()
            return

        if self.modo_vista == "Libro":
            self._render_libro_completo_lectura()
            return

        self._render_versiculos()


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
                    for libro in self.libros
                ],
            )
        )

    def _tarjeta_libro(self, libro):
        nombre = libro["nombre"]
        movil = self.responsive.is_mobile()
        clave = self._clave_libro(nombre)
        color = self._color_libro_resaltado(nombre)
        fondo = self._hex_color(color, ft.Colors.WHITE)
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

        # Color del círculo indicador: color actual del libro o gris neutro
        color_circulo = self._hex_color(color, "#BDBDBD")

        texto_libro = ft.GestureDetector(
            expand=True,
            on_tap=tocar_libro,
            on_double_tap=doble_click_libro,
            content=ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=ft.Text(
                    f"{nombre}\n({len(libro['capitulos'])})",
                    color=texto_color,
                    weight=ft.FontWeight.BOLD,
                    size=13 if movil else 14,
                    text_align=ft.TextAlign.CENTER,
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ),
        )

        circulo_color = ft.GestureDetector(
            on_tap=abrir_paleta_libro,
            content=ft.Container(
                width=16,
                height=16,
                bgcolor=color_circulo,
                border_radius=8,
                border=ft.Border.all(1.5, "#FFFFFF"),
                tooltip="Cambiar color del libro",
            ),
        )

        return ft.Container(
            width=132 if movil else 152,
            height=68,
            bgcolor=fondo,
            border=borde,
            border_radius=8,
            padding=ft.Padding(left=6, top=4, right=6, bottom=4),
            content=ft.Stack(
                width=132 if movil else 152,
                height=68,
                controls=[
                    ft.Container(
                        left=0, top=0, right=0, bottom=0,
                        content=texto_libro,
                    ),
                    ft.Container(
                        right=4,
                        top=4,
                        content=circulo_color,
                    ),
                ],
            ),
        )

    def _render_capitulos(self):
        libro = self._libro_actual()

        if not libro:
            return

        self.panel_lectura.controls.append(self._encabezado_libro_capitulos(libro))

        self.panel_lectura.controls.append(
            ft.ElevatedButton(
                "Leer libro completo",
                icon=ft.Icons.ARTICLE,
                on_click=lambda e: self.ir_a_libro_completo(libro["nombre"]),
            )
        )

        self.panel_lectura.controls.append(
            ft.Column(
                tight=True,
                spacing=8,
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
            on_tap=tocar_libro,
            on_long_press=tocar_libro,
            content=ft.Container(
                padding=ft.Padding(left=12, top=10, right=10, bottom=10),
                border_radius=12,
                bgcolor=self._hex_color(color, MARRON_PERLA if seleccionado else ft.Colors.WHITE),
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
                        self._boton_comentario_titulo(
                            clave,
                            "Agregar o ver comentario del libro",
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
                padding=ft.Padding(left=10, top=8, right=10, bottom=8),
                border_radius=12,
                bgcolor=(
                    self._hex_color(color_resuelto)
                    if color_resuelto
                    else MARRON_PERLA
                    if seleccionado
                    else ft.Colors.WHITE
                ),
                border=(
                    ft.Border.all(2, MARRON_ACENTO)
                    if seleccionado
                    else self._borde_por_color(color_resuelto, default=BORDE_SUAVE, ancho=1)
                ),
                content=ft.Row(
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        self._control_identificador(
                            capitulo,
                            color_resuelto,
                            seleccionado=seleccionado,
                            ancho=58 if capitulo >= 10 else 48,
                            alto=34,
                        ),
                        ft.Text(
                            f"Capítulo {capitulo}",
                            expand=True,
                            weight=ft.FontWeight.BOLD,
                            color=self._texto_color(color_resuelto),
                            font_family=FUENTE_LECTURA_BIBLIA,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.ARTICLE_OUTLINED,
                            tooltip="Leer capitulo",
                            icon_size=18,
                            width=30,
                            height=30,
                            on_click=lambda e, c=capitulo: self.ir_a_capitulo(c),
                        ),
                        self._boton_comentario_titulo(
                            clave,
                            "Agregar o ver comentario del capítulo",
                        ),
                    ],
                ),
            ),
        )


    def _texto_versiculo_visual(self, libro, texto, color_base, expand=True):
        texto = str(texto or "")
        inicio_rojo = self._inicio_palabras_cordero(libro, texto)
        spans = []
        tiene_palabras_diccionario = False

        fragmentos = (
            fragmentos_con_diccionario(texto)
            if self._puede("biblia_diccionario_hebreo")
            else [(texto, None, 0, len(texto))]
        )
        for fragmento, entrada, inicio, _fin in fragmentos:
            es_palabra_cordero = inicio_rojo is not None and inicio >= inicio_rojo
            color_fragmento = COLOR_PALABRAS_CORDERO if es_palabra_cordero else color_base

            if entrada:
                tiene_palabras_diccionario = True
                spans.append(
                    ft.TextSpan(
                        fragmento,
                        style=ft.TextStyle(
                            color=color_fragmento,
                            weight=ft.FontWeight.BOLD,
                            decoration=ft.TextDecoration.UNDERLINE,
                            decoration_color=NARANJA_ACCENTO,
                            decoration_thickness=1.6,
                        ),
                        on_click=lambda e, ent=entrada: self.dialog_palabra_hebreo(ent),
                    )
                )
                continue

            spans.append(
                ft.TextSpan(
                    fragmento,
                    style=ft.TextStyle(
                        color=color_fragmento,
                        weight=ft.FontWeight.W_600 if es_palabra_cordero else None,
                    ),
                )
            )

        if inicio_rojo is None and not tiene_palabras_diccionario:
            return ft.Text(
                texto,
                color=color_base,
                expand=expand,
            )

        return ft.Text(
            spans=spans,
            expand=expand,
        )

    def _texto_detalle_diccionario(self, entrada):
        return ft.Column(
            tight=True,
            spacing=8,
            controls=[
                ft.Text(
                    entrada.get("palabra", ""),
                    size=22,
                    weight=ft.FontWeight.BOLD,
                    color=TEXTO_PRINCIPAL,
                ),
                ft.Text(
                    entrada.get("hebreo", ""),
                    size=28,
                    weight=ft.FontWeight.BOLD,
                    color=PURPURA_ACCENTO,
                    text_align=ft.TextAlign.RIGHT,
                ),
                ft.Text(
                    f"Transliteracion: {entrada.get('transliteracion', '')}",
                    size=13,
                    color=TEXTO_SECUNDARIO,
                ),
                ft.Container(
                    padding=10,
                    border_radius=12,
                    bgcolor=ft.Colors.with_opacity(0.08, NARANJA_ACCENTO),
                    content=ft.Text(
                        entrada.get("significado", ""),
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=TEXTO_PRINCIPAL,
                    ),
                ),
                ft.Text(
                    entrada.get("descripcion", ""),
                    size=13,
                    color=TEXTO_PRINCIPAL,
                    selectable=True,
                ),
            ],
        )

    def dialog_palabra_hebreo(self, entrada):
        def cerrar(e=None):
            dialog.open = False
            try:
                if dialog in self.page.overlay:
                    self.page.overlay.remove(dialog)
            except Exception:
                pass
            self.page.update()

        dialog = ft.AlertDialog(
            title=ft.Text("Diccionario hebreo"),
            content=ft.Container(
                width=330 if self.responsive.is_mobile() else 420,
                content=self._texto_detalle_diccionario(entrada),
            ),
            actions=[
                ft.ElevatedButton("Cerrar", on_click=cerrar),
            ],
        )

        self.page.overlay.append(dialog)
        dialog.open = True
        self.page.update()

    def _item_diccionario_hebreo(self, entrada):
        return ft.Container(
            padding=10,
            border_radius=12,
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, BORDE_SUAVE),
            on_click=lambda e, ent=entrada: self.dialog_palabra_hebreo(ent),
            content=ft.Column(
                tight=True,
                spacing=4,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                entrada.get("palabra", ""),
                                weight=ft.FontWeight.BOLD,
                                color=TEXTO_PRINCIPAL,
                            ),
                            ft.Text(
                                entrada.get("hebreo", ""),
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color=PURPURA_ACCENTO,
                            ),
                        ],
                    ),
                    ft.Text(
                        entrada.get("significado", ""),
                        size=12,
                        color=TEXTO_SECUNDARIO,
                    ),
                ],
            ),
        )

    def dialog_diccionario_hebreo(self, e=None):
        if not self._puede("biblia_diccionario_hebreo"):
            self._snack("El diccionario hebreo requiere el Nivel 4.")
            return
        def cerrar(ev=None):
            dialog.open = False
            self.page.update()

        lista = ft.ListView(
            height=360 if self.responsive.is_mobile() else 460,
            spacing=8,
            controls=[
                self._item_diccionario_hebreo(entrada)
                for entrada in entradas_diccionario()
            ],
        )

        dialog = ft.AlertDialog(
            title=ft.Text("Diccionario hebreo"),
            content=ft.Container(
                width=340 if self.responsive.is_mobile() else 520,
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    controls=[
                        ft.Text(
                            "Las palabras marcadas en negrita dentro de los versiculos se pueden tocar para ver su significado.",
                            size=12,
                            color=TEXTO_SECUNDARIO,
                        ),
                        lista,
                    ],
                ),
            ),
            actions=[
                ft.ElevatedButton("Cerrar", on_click=cerrar),
            ],
        )

        self.page.overlay.append(dialog)
        dialog.open = True
        self.page.update()

    def _inicio_palabras_cordero(self, libro, texto):
        libro_normalizado = str(libro or "").strip().lower()

        if libro_normalizado not in LIBROS_PALABRAS_CORDERO:
            return None

        verbos = (
            "dijo",
            "dice",
            "respondio",
            "respondió",
            "contesto",
            "contestó",
            "hablo",
            "habló",
            "clamo",
            "clamó",
        )

        for coincidencia in re.finditer(r":\s*", texto):
            previo = texto[max(0, coincidencia.start() - 130):coincidencia.start()].lower()
            menciona_cordero = (
                "jesus" in previo
                or "jesús" in previo
                or "cordero" in previo
            )

            if menciona_cordero and any(verbo in previo for verbo in verbos):
                return coincidencia.end()

        return None

    def _es_versiculo_palabras_cordero(self, libro, texto):
        return self._inicio_palabras_cordero(libro, texto) is not None

    def _versiculos_palabras_cordero(self):
        resultados = []

        for libro in self.libros or []:
            nombre_libro = libro.get("nombre", "")
            capitulos = libro.get("capitulos", [])

            for numero_capitulo, capitulo in enumerate(capitulos, start=1):
                for numero_versiculo, texto in enumerate(capitulo, start=1):
                    if not self._es_versiculo_palabras_cordero(nombre_libro, texto):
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
            if bs is not None:
                try:
                    bs.open = False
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
                self._refrescar_lectura_colores({verso})
            _cerrar_hoja()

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
                copiar_al_portapapeles(self.page, f"{referencia} {texto_verso}")
                self._snack("Versículo copiado.")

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
                # Previsualizar color en el versículo (en memoria, sin persistir)
                self.resaltados[verso] = nombre
                _actualizar_bordes_colores()
                self._refrescar_lectura_colores({verso})
            return _aplicar

        def guardar_verso(e=None):
            guardado["ok"] = True
            self.color_actual = self._normalizar_color(color_seleccionado["valor"])
            self.resaltados[verso] = self.color_actual
            self._programar_guardado_resaltados()
            _cerrar_hoja()
            self._snack("Guardado.")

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

        bs = ft.BottomSheet(
            open=True,
            on_dismiss=lambda e: None,
            content=ft.Container(
                padding=ft.Padding(left=20, top=16, right=20, bottom=24),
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
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_AROUND,
                            controls=[
                                self._boton_herramienta_verso("Guardar", ft.Icons.BOOKMARK_BORDER, guardar_verso),
                                self._boton_herramienta_verso("Nota", ft.Icons.EDIT_NOTE, lambda e: (cerrar(), self.dialog_comentario_biblia(verso))),
                                self._boton_herramienta_verso("Copiar", ft.Icons.COPY_OUTLINED, copiar_verso),
                                self._boton_herramienta_verso("Compartir", ft.Icons.SHARE_OUTLINED, lambda e: (cerrar(), self._compartir_verso_directo(verso))),
                                self._boton_herramienta_verso("Despintar", ft.Icons.FORMAT_COLOR_RESET, despintar_verso),
                            ],
                        ),
                    ],
                ),
            ),
        )
        bs_ref["control"] = bs
        self.page.overlay.append(bs)
        self.page.update()

    def _compartir_verso_directo(self, verso):
        texto = self._texto_desde_clave_verso(verso)
        referencia = self._referencia_desde_clave_verso(verso)
        if not texto:
            return
        contenido = f"{referencia}\n{texto}"
        compartir_texto(self.page, contenido, referencia)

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
        self.capitulo_actual = capitulo
        self.dropdown_libro.value = libro
        self.dropdown_capitulo.options = self._opciones_capitulos()
        self.dropdown_capitulo.value = str(capitulo)
        self.modo_vista = "Versiculos"
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = clave
        self.ultimo_verso_accionado = clave
        self._guardar_ultima_lectura()
        self._refrescar_lectura_actual()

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
                ft.Colors.BLACK,
            ),
            font_family=FUENTE_LECTURA_BIBLIA,
        )
        self._registrar_control_tamano_lectura(
            titulo_libro,
            lambda control=titulo_libro, extra=6 if movil else 8: setattr(
                control, "size", self.tamano_fuente_lectura + extra
            ),
        )
        self.panel_lectura.controls.append(
            ft.Container(
                padding=ft.Padding(left=0, top=0, right=0, bottom=10),
                border=ft.Border(bottom=ft.BorderSide(1, "#E8E8EA")),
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
                        self._barra_rapida_capitulos(),
                    ],
                ),
            )
        )

        # La lectura de capitulos se mantiene siempre en una sola columna.
        self.panel_lectura.controls.extend(bloques)

    def _render_libro_completo_lectura(self):
        libro = self._libro_actual()
        if not libro:
            return

        movil = self.responsive.is_mobile()
        self._libro_completo_cargado = libro["nombre"]
        self._siguiente_capitulo_libro = 1
        color_libro = self._color_libro_resaltado(libro["nombre"])
        titulo_libro = ft.Text(
            libro["nombre"],
            size=self.tamano_fuente_lectura + (6 if movil else 8),
            weight=ft.FontWeight.BOLD,
            color=self._texto_color(color_libro) if color_libro else ft.Colors.BLACK,
            font_family=FUENTE_LECTURA_BIBLIA,
        )
        subtitulo_libro = ft.Text(
            "Libro completo",
            size=self.tamano_fuente_lectura + (2 if movil else 4),
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.BLACK,
            font_family=FUENTE_LECTURA_BIBLIA,
        )
        self._registrar_control_tamano_lectura(
            titulo_libro,
            lambda control=titulo_libro, extra=6 if movil else 8: setattr(
                control, "size", self.tamano_fuente_lectura + extra
            ),
        )
        self._registrar_control_tamano_lectura(
            subtitulo_libro,
            lambda control=subtitulo_libro, extra=2 if movil else 4: setattr(
                control, "size", self.tamano_fuente_lectura + extra
            ),
        )
        self.panel_lectura.controls.append(
            ft.Container(
                padding=ft.Padding(left=0, top=0, right=0, bottom=10),
                border=ft.Border(bottom=ft.BorderSide(1, "#E8E8EA")),
                content=ft.Column(
                    tight=True,
                    spacing=2,
                    controls=[
                        self._encabezado_libro_lectura(
                            libro["nombre"],
                            titulo_libro,
                        ),
                        subtitulo_libro,
                        self._barra_rapida_libros(),
                    ],
                ),
            )
        )

        # Un unico hijo de altura real evita las estimaciones de ListView
        # entre capitulos de alturas muy distintas (y los saltos al ampliarlo).
        self._contenido_libro_completo = ft.Column(
            spacing=6,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=list(self.panel_lectura.controls),
        )
        self.panel_lectura.controls = [self._contenido_libro_completo]
        self._agregar_tramo_libro_completo(cantidad=2)

    def _encabezado_libro_lectura(self, libro_nombre, titulo_control):
        clave = self._clave_libro(libro_nombre)
        color = self.resaltados.get(clave)
        seleccionado = self._esta_marcado_para_color(clave)

        def tocar_titulo(e=None):
            self.marcar_para_colorear(clave, "Titulo del libro seleccionado.")

        return ft.GestureDetector(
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
                        titulo_control,
                        self._boton_comentario_titulo(
                            clave,
                            "Agregar o ver comentario del libro",
                        ),
                    ],
                ),
            ),
        )

    def _bloques_libro_completo_movil(self, bloques):
        """Mantiene una separacion visible y estable entre capitulos."""
        return [
            ft.Container(
                border=ft.Border(bottom=ft.BorderSide(1.2, ft.Colors.BLACK)),
                content=bloque,
            )
            for bloque in bloques
        ]

    def _agregar_tramo_libro_completo(self, cantidad=1):
        libro = self._libro_actual()
        if not libro or libro["nombre"] != self._libro_completo_cargado:
            return False

        capitulos = libro.get("capitulos", [])
        inicio = self._siguiente_capitulo_libro
        if inicio > len(capitulos):
            return False

        # Pocos capitulos por lote mantienen la respuesta de las herramientas
        # inmediata, incluso en los libros mas extensos. La lectura siempre se
        # muestra en una sola columna para que los bloques ya visibles no se
        # reordenen cuando se agrega contenido al final.
        fin = min(len(capitulos), inicio + cantidad - 1)
        bloques = [
            self._crear_bloque_capitulo_libro_completo(
                libro,
                numero_capitulo,
                capitulos[numero_capitulo - 1],
            )
            for numero_capitulo in range(inicio, fin + 1)
        ]
        self._siguiente_capitulo_libro = fin + 1
        self._contenido_libro_completo.controls.extend(
            self._bloques_libro_completo_movil(bloques)
        )
        return True

    def _al_desplazar_libro_completo(self, evento):
        if (
            self.modo_vista != "Libro"
            or self._cargando_tramo_libro
        ):
            return

        try:
            posicion_actual = max(0, float(evento.pixels))
            cerca_del_final = (
                evento.max_scroll_extent - posicion_actual
                <= max(900, float(evento.viewport_dimension) * 2)
            )
        except (AttributeError, TypeError, ValueError):
            return

        if not cerca_del_final:
            return

        self._cargando_tramo_libro = True
        try:
            if self._agregar_tramo_libro_completo():
                # Conserva el ListView y su posicion; solo amplia su contenido.
                self._contenido_libro_completo.update()
        except (RuntimeError, AssertionError):
            pass
        finally:
            self._cargando_tramo_libro = False

    def _crear_bloque_capitulo_libro_completo(
        self,
        libro,
        numero_capitulo,
        versiculos,
    ):
        parrafos = self._parrafos_capitulo_libro(libro, numero_capitulo, versiculos)
        spans, peso, rangos_seleccion = self._spans_capitulo_libro_completo(
            parrafos,
            libro["nombre"],
            numero_capitulo,
        )
        texto_capitulo = ft.Text(
            spans=spans,
            size=self.tamano_fuente_lectura,
            color=ft.Colors.BLACK,
            font_family=FUENTE_LECTURA_BIBLIA,
            text_align=ft.TextAlign.JUSTIFY,
            style=self._estilo_texto_lectura(
                libro["nombre"],
                numero_capitulo,
                parrafos,
            ),
        )
        versos_capitulo = [
            verso_id(libro["nombre"], numero_capitulo, int(segmento["versiculo"]))
            for bloque in parrafos
            for segmento in bloque.get("segmentos", [])
            if isinstance(segmento, dict) and str(segmento.get("versiculo") or "").isdigit()
        ]
        self._registrar_rangos_seleccion_lectura(texto_capitulo, rangos_seleccion)

        def actualizar_texto_capitulo(
            control=texto_capitulo,
            parrafos_capitulo=parrafos,
            nombre_libro=libro["nombre"],
            capitulo=numero_capitulo,
        ):
            spans_actualizados, _peso, rangos_actualizados = self._spans_capitulo_libro_completo(
                parrafos_capitulo,
                nombre_libro,
                capitulo,
            )
            control.spans = spans_actualizados
            self._registrar_rangos_seleccion_lectura(control, rangos_actualizados)
            control.style = self._estilo_texto_lectura(
                nombre_libro,
                capitulo,
                parrafos_capitulo,
            )
            control.update()

        self._registrar_control_texto_lectura(
            texto_capitulo,
            versos_capitulo,
            actualizar_texto_capitulo,
        )
        self._registrar_control_tamano_lectura(
            texto_capitulo,
            lambda control=texto_capitulo, parrafos_capitulo=parrafos,
            nombre_libro=libro["nombre"], capitulo=numero_capitulo: (
                setattr(control, "size", self.tamano_fuente_lectura),
                setattr(
                    control,
                    "style",
                    self._estilo_texto_lectura(
                        nombre_libro,
                        capitulo,
                        parrafos_capitulo,
                    ),
                ),
            ),
        )
        return ft.Container(
            data={"peso": peso},
            padding=ft.Padding(left=0, top=10, right=0, bottom=8),
            content=ft.Column(
                tight=True,
                spacing=8,
                controls=[
                    self._titulo_capitulo_lectura(
                        libro["nombre"],
                        numero_capitulo,
                        self.tamano_fuente_lectura + 2,
                    ),
                    texto_capitulo,
                ],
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
            color=self._texto_color(color) if color else ft.Colors.BLACK,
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

        return ft.GestureDetector(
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
                        self._boton_comentario_titulo(
                            clave_comentario,
                            "Agregar o ver comentario del capitulo",
                        ),
                    ],
                ),
            ),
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
                    spans.append(self._span_boton_comentario_titulo(clave_subtitulo))
                    posicion += len(MARCADOR_COMENTARIO)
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
                                color=CHOCOLATE_LECTURA,
                                weight=ft.FontWeight.BOLD,
                                decoration=ft.TextDecoration.UNDERLINE if seleccionado else None,
                                decoration_style=ft.TextDecorationStyle.DOTTED if seleccionado else None,
                                decoration_color=MARRON_ACENTO if seleccionado else None,
                            ),
                            on_click=lambda e, v=vid: self.dialog_acciones_numero_versiculo(v, e) if v else None,
                        )
                    )
                    posicion += len(f"{numero} ")
                color_texto = ft.Colors.BLACK
                fondo = self._fondo_resaltado_lectura(resaltado)
                if seleccionado_multiple:
                    fondo = "#FFF7D6"

                inicio_texto = posicion
                spans.extend(
                    self._spans_texto_lectura(
                        texto,
                        vid,
                        color_texto,
                        fondo,
                        interactivo=False,
                        usar_diccionario=False,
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
                size=self._tamano_subtitulo_lectura(),
                weight=ft.FontWeight.BOLD,
                color=self._texto_color(color, SUBTITULO_LECTURA),
                font_family=FUENTE_LECTURA_BIBLIA,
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
                    tight=True,
                    spacing=2,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        self._icono_marcado(visible=seleccionado, size=16),
                        subtitulo,
                        *(
                            [
                                self._boton_comentario_titulo(
                                    clave_subtitulo,
                                    "Agregar o ver comentario del subtitulo",
                                )
                            ]
                            if clave_subtitulo
                            else []
                        ),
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
            color=ft.Colors.BLACK,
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
                    vid = verso_id(libro_nombre, capitulo_numero, numero)
                    resaltado = self.resaltados.get(vid)
                    seleccionado = self.verso_seleccionado == vid or self._esta_marcado_para_color(vid)
                    seleccionado_multiple = vid in self.versos_compartir
                except (TypeError, ValueError):
                    vid = None

            if vid:
                spans.append(
                    ft.TextSpan(
                        f"{numero} ",
                        style=ft.TextStyle(
                            size=self._tamano_numero_lectura(),
                            color=CHOCOLATE_LECTURA,
                            weight=ft.FontWeight.BOLD,
                            decoration=ft.TextDecoration.UNDERLINE if seleccionado else None,
                            decoration_style=ft.TextDecorationStyle.DOTTED if seleccionado else None,
                            decoration_color=MARRON_ACENTO if seleccionado else None,
                        ),
                        on_click=lambda e, v=vid: self.dialog_acciones_numero_versiculo(v, e),
                    )
                )

            color_texto = ft.Colors.BLACK
            fondo = self._fondo_resaltado_lectura(resaltado)
            if seleccionado_multiple:
                fondo = "#FFF7D6"

            spans.extend(
                self._spans_texto_lectura(
                    texto,
                    vid,
                    color_texto,
                    fondo,
                    interactivo=False,
                    usar_diccionario=False,
                    libro_nombre=libro_nombre,
                    verso_seleccionado=seleccionado,
                )
            )
            spans.append(ft.TextSpan(" "))

        return spans

    def _spans_texto_lectura(
        self,
        texto,
        vid,
        color_base,
        fondo,
        interactivo=True,
        usar_diccionario=True,
        libro_nombre=None,
        verso_seleccionado=False,
    ):
        inicio_rojo = self._inicio_palabras_cordero(
            libro_nombre or self.libro_actual,
            texto,
        )
        fragmentos = (
            fragmentos_con_diccionario(texto)
            if usar_diccionario and self._puede("biblia_diccionario_hebreo")
            else [(texto, None, 0, len(texto))]
        )
        spans = []

        for fragmento, entrada, inicio, _fin in fragmentos:
            es_palabra_cordero = inicio_rojo is not None and inicio >= inicio_rojo
            color_fragmento = COLOR_PALABRAS_CORDERO if es_palabra_cordero else color_base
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

                if entrada and interactivo:
                    estilo.weight = ft.FontWeight.BOLD
                    estilo.decoration = ft.TextDecoration.UNDERLINE
                    estilo.decoration_color = NARANJA_ACCENTO
                    estilo.decoration_thickness = 1.6
                    spans.append(
                        ft.TextSpan(
                            parte,
                            style=estilo,
                            on_click=lambda e, ent=entrada: self.dialog_palabra_hebreo(ent),
                        )
                    )
                    continue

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
        self.modo_vista = "Libros" if valor == "Completa" else valor
        self.dropdown_modo.value = valor
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_lectura_actual()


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
        if self.modo_vista == "Versiculos":
            self.modo_vista = "Capitulos"
        elif self.modo_vista == "Libro":
            self.modo_vista = "Capitulos"
        elif self.modo_vista == "Capitulos":
            self.modo_vista = "Libros"
        else:
            return

        self._limpiar_seleccion_transitoria()
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_lectura_actual()

    def cambiar_libro(self, e):
        self.cambiar_libro_valor(e.control.value)

    def cambiar_libro_valor(self, valor):
        self._limpiar_seleccion_transitoria()
        self.libro_actual = valor
        self.capitulo_actual = 1
        self.dropdown_capitulo.options = self._opciones_capitulos()
        self.dropdown_capitulo.value = "1"
        self.dropdown_libro.value = valor
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_lectura_actual()

    def cambiar_capitulo(self, e):
        self.cambiar_capitulo_valor(int(e.control.value))

    def cambiar_capitulo_valor(self, valor):
        self._limpiar_seleccion_transitoria()
        self.capitulo_actual = valor
        self.dropdown_capitulo.value = str(valor)
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_lectura_actual()

    def ir_a_libro(self, nombre):
        self._limpiar_seleccion_transitoria()
        self.libro_actual = nombre
        self.capitulo_actual = 1
        self.dropdown_libro.value = nombre
        self.dropdown_capitulo.options = self._opciones_capitulos()
        self.dropdown_capitulo.value = "1"
        self.modo_vista = "Capitulos"
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_lectura_actual()

    def ir_a_libro_completo(self, nombre=None):
        self._limpiar_seleccion_transitoria()
        if nombre:
            self.libro_actual = nombre
            self.capitulo_actual = 1
            self.dropdown_libro.value = nombre
            self.dropdown_capitulo.options = self._opciones_capitulos()
            self.dropdown_capitulo.value = "1"

        self.modo_vista = "Libro"
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_lectura_actual()

    def ir_a_capitulo(self, capitulo):
        self._limpiar_seleccion_transitoria()
        self.capitulo_actual = capitulo
        self.dropdown_capitulo.value = str(capitulo)
        self.modo_vista = "Versiculos"
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._guardar_ultima_lectura()
        self._refrescar_lectura_actual()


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
                    if estilo and estilo.color != COLOR_PALABRAS_CORDERO:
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

                    encabezado = ft.Container(
                        padding=ft.Padding(left=10, top=6, right=10, bottom=6),
                        bgcolor=fondo,
                        border=ft.Border.all(1, borde),
                        border_radius=ft.BorderRadius(6, 6, 0 if expandido else 6, 0 if expandido else 6),
                        on_click=_toggle,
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
                    )

                    filas_versiculos = ft.Column(
                        tight=True,
                        spacing=1,
                        visible=expandido,
                        controls=[
                            ft.Container(
                                padding=ft.Padding(left=12, top=8, right=12, bottom=8),
                                bgcolor=fondo,
                                border=ft.Border(
                                    left=ft.BorderSide(1, borde),
                                    right=ft.BorderSide(1, borde),
                                    bottom=ft.BorderSide(1, borde),
                                ),
                                border_radius=ft.BorderRadius(0, 0, 6 if idx == len(versiculos_libro) - 1 else 0, 6 if idx == len(versiculos_libro) - 1 else 0),
                                on_click=lambda e, r=v: abrir_resultado(r),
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
                        ft.Container(
                            width=32,
                            height=32,
                            border_radius=4,
                            border=ft.Border.all(1.5, fondo if p == pagina else ft.Colors.GREY_400),
                            bgcolor=fondo if p == pagina else ft.Colors.TRANSPARENT,
                            on_click=_ir_pagina(p),
                            content=ft.Text(
                                str(p + 1),
                                size=13,
                                weight=ft.FontWeight.BOLD if p == pagina else ft.FontWeight.NORMAL,
                                color=texto_color if p == pagina else TEXTO_PRINCIPAL,
                                text_align=ft.TextAlign.CENTER,
                            ),
                            alignment=ft.alignment.center,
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

    def _crear_flotante_biblia(self, titulo, contenido, acciones, ancho=None, alto=None):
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

        return ft.Container(
            data="biblia_flotante",
            width=ancho_page,
            height=alto_page,
            bgcolor=ft.Colors.with_opacity(0.62, ft.Colors.BLACK),
            alignment=ft.Alignment(0, 0),
            content=ft.Container(
                width=ancho_modal,
                height=alto_modal,
                padding=ft.Padding(24, 22, 24, 18),
                border_radius=26,
                bgcolor=PERLA_PANEL,
                shadow=sombra_suave(),
                content=ft.Column(
                    spacing=14,
                    controls=[
                        ft.Text(
                            titulo,
                            size=24,
                            weight=ft.FontWeight.W_500,
                            color=TEXTO_PRINCIPAL,
                        ),
                        ft.Container(
                            expand=True,
                            alignment=ft.Alignment(0, 0),
                            content=contenido,
                        ),
                        acciones_control,
                    ],
                ),
            ),
        )






    def _texto_resultados_busqueda(self):
        termino = self.ultima_busqueda_texto or "Busqueda"
        lineas = [
            f"Busqueda biblica: {termino}",
            f"Resultados: {len(self.ultimos_resultados_busqueda)}",
            "",
        ]

        for resultado in self.ultimos_resultados_busqueda:
            lineas.append(
                (
                    f"{resultado['libro']} "
                    f"{resultado['capitulo']}:{resultado['versiculo']} "
                    f"{resultado['texto']}"
                )
            )

        return "\n".join(lineas)

    def guardar_busqueda(self, e=None):
        if not self.ultimos_resultados_busqueda:
            self._snack("Primero realice una busqueda con resultados.")
            return

        termino = self.ultima_busqueda_texto or "Busqueda"
        nombre_default = f"Busqueda {termino}"
        texto = self._texto_resultados_busqueda()
        ArchivoLocalService.guardar_texto(
            self.page,
            texto,
            nombre_default,
            "Guardar busqueda biblica en el dispositivo",
        )

    def ir_a_resultado(self, resultado):
        self._limpiar_seleccion_transitoria()
        self.libro_actual = resultado["libro"]
        self.capitulo_actual = resultado["capitulo"]
        self.dropdown_libro.value = self.libro_actual
        self.dropdown_capitulo.options = self._opciones_capitulos()
        self.dropdown_capitulo.value = str(self.capitulo_actual)
        self.modo_vista = "Versiculos"
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = verso_id(
            resultado["libro"],
            resultado["capitulo"],
            resultado["versiculo"],
        )
        self.ultimo_verso_accionado = self.verso_seleccionado
        self._guardar_ultima_lectura()
        self._refrescar_lectura_actual()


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
        self.modo_vista = "Libros"
        self.dropdown_modo.value = self.modo_vista
        self.verso_seleccionado = None
        self.ultimo_verso_accionado = None
        self._refrescar_lectura_actual()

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
