from pathlib import Path
import os
import shutil
import sys
import traceback

import flet as ft

from ui.dialogos import teclado_dialogos_windows
from ui.tema import APP_NAME, APP_VERSION, FONDO_APP, PERLA_PANEL, PERLA_PURPURA, PURPURA_IOS, icono_estrella
from services.rutas_service import RutasService
from services.vistas_registry_service import VistasRegistryService

try:
    from services.app_paths import AppPaths
except Exception:
    AppPaths = None


class AppStartupService:
    """Centraliza el arranque de la app.

    Version final del Camino 1:
    - usa AppPaths si existe
    - registra vistas desde VistasRegistryService
    - mantiene pantalla de error clara
    """

    RUTAS_BASE = ("datos", "logs")

    @staticmethod
    def preparar_visor_windows_local():
        """Usa el visor compilado con Mi voz al ejecutar main.py en Windows."""
        if sys.platform != "win32" or os.getenv("FLET_PLATFORM") or os.getenv("FLET_VIEW_PATH"):
            return

        compilacion = Path(__file__).resolve().parents[1] / "build"
        preferido = Path.cwd() / "build" / "windows"
        if any(preferido.glob("*.exe")):
            if (preferido / "record_windows_plugin.dll").is_file():
                os.environ["CE19_VISOR_VOZ_WINDOWS"] = "1"
            return

        visor = compilacion / "flutter/build/windows/x64/runner/Release"
        ejecutable = visor / f"{APP_NAME}.exe"
        if not ejecutable.is_file() or not (visor / "record_windows_plugin.dll").is_file():
            return

        # Flet busca flet.exe en el directorio indicado por FLET_VIEW_PATH.
        alias = visor / "flet.exe"
        if not alias.is_file() or alias.stat().st_mtime_ns != ejecutable.stat().st_mtime_ns:
            shutil.copy2(ejecutable, alias)
        os.environ["FLET_VIEW_PATH"] = str(visor)
        os.environ["CE19_VISOR_VOZ_WINDOWS"] = "1"

    @staticmethod
    def preparar_estructura_base():
        if AppPaths is not None:
            AppPaths.asegurar_directorios()
            return
        for ruta in AppStartupService.RUTAS_BASE:
            Path(ruta).mkdir(parents=True, exist_ok=True)

    @staticmethod
    def precalentar_biblia(page):
        """Carga los datos en segundo plano para que Biblia abra sin espera."""
        def cargar():
            try:
                from services.biblia_service import BibliaService

                BibliaService.libros()
            except Exception:
                pass

        try:
            page.run_thread(cargar)
        except (AttributeError, RuntimeError):
            pass

    @staticmethod
    def registrar_vistas(router, page):
        return VistasRegistryService.registrar_todas(router, page)

    @staticmethod
    def crear_navigation_bar(page, router):
        def cambiar_pagina(e):
            indice = getattr(e.control, "selected_index", 0)
            router.navegar(RutasService.ruta_por_indice(indice))

        page.navigation_bar = ft.NavigationBar(
            selected_index=0,
            on_change=cambiar_pagina,
            bgcolor=PERLA_PANEL,
            indicator_color=PERLA_PURPURA,
            elevation=0,
            destinations=RutasService.navigation_destinations(
                icono_inicio=icono_estrella,
                rutas_bloqueadas=router.rutas_bloqueadas(),
            ),
        )

    @staticmethod
    def configurar_page(page):
        page.on_keyboard_event = teclado_dialogos_windows(page, getattr(page, "on_keyboard_event", None))
        page.title = f"{APP_NAME} v{APP_VERSION}"
        page.bgcolor = FONDO_APP
        page.theme_mode = ft.ThemeMode.LIGHT
        cursor_boton = ft.ButtonStyle(mouse_cursor=ft.MouseCursor.CLICK)
        page.theme = ft.Theme(
            color_scheme_seed=PURPURA_IOS,
            color_scheme=ft.ColorScheme(
                surface=PERLA_PANEL, on_surface="#17131D", on_surface_variant="#5A5068",
                surface_container_low=PERLA_PANEL, secondary_container=PERLA_PURPURA,
                tertiary="#7D4937",
            ),
            button_theme=ft.ButtonTheme(style=cursor_boton),
            outlined_button_theme=ft.OutlinedButtonTheme(style=cursor_boton),
            text_button_theme=ft.TextButtonTheme(style=cursor_boton),
            filled_button_theme=ft.FilledButtonTheme(style=cursor_boton),
            icon_button_theme=ft.IconButtonTheme(style=cursor_boton),
        )
        page.dark_theme = ft.Theme(
            color_scheme_seed=PURPURA_IOS,
            color_scheme=ft.ColorScheme(
                surface="#211B27", surface_container_low="#27212D",
                on_surface="#F3EAF6", on_surface_variant="#D3C4DA",
                tertiary="#EAB59C",
            ),
            button_theme=ft.ButtonTheme(style=cursor_boton),
        )
        page.padding = 0
        page.spacing = 0

        ventana = getattr(page, "window", None)
        if ventana is not None:
            ventana.min_width = 360
            ventana.min_height = 600
            ventana.title = f"{APP_NAME} v{APP_VERSION}"
            ventana.bgcolor = FONDO_APP
            ventana.title_bar_hidden = False
            ventana.title_bar_buttons_hidden = False
            try:
                ventana.icon = "assets/icon.ico"
            except Exception:
                pass

    @staticmethod
    def pantalla_error(root, titulo, error, detalle=None):
        detalle_texto = detalle or traceback.format_exc()
        root.content = ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            padding=24,
            bgcolor=FONDO_APP,
            content=ft.Container(
                width=680,
                padding=24,
                bgcolor="#FFFFFF",
                border_radius=24,
                border=ft.Border.all(1, "#E6E6EA"),
                content=ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                    controls=[
                        ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, size=52, color=PURPURA_IOS),
                        ft.Text(titulo, size=24, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                        ft.Text(str(error), selectable=True, text_align=ft.TextAlign.CENTER),
                        ft.Container(
                            padding=12,
                            bgcolor="#F7F7FA",
                            border_radius=12,
                            content=ft.Text(detalle_texto, selectable=True, size=12),
                        ),
                    ],
                ),
            ),
        )
