import asyncio
import json
import re
import sys
import time
from urllib.request import urlopen

import flet as ft

from services.app_config_service import AppConfigService
from services.app_paths import AppPaths
from ui.tema import APP_VERSION, PERLA_BORDE, PERLA_PANEL


URL_WEB = "https://programadorcodigoescondido19.github.io/ce19/"


class ActualizacionView:
    def __init__(self, page, router):
        self.page = page
        self.router = router
        self.revision = AppConfigService.leer_json(
            AppPaths.ROOT / "datos" / "version_web.json", {},
        ).get("revision")
        self.estado = ft.Text()
        self.buscar = ft.OutlinedButton(
            "Buscar actualizaciones", icon=ft.Icons.REFRESH, on_click=self._iniciar_consulta,
        )
        self.actualizar = ft.ElevatedButton(
            icon=ft.Icons.SYSTEM_UPDATE_ALT, visible=False,
        )
        self.buscando = False

    def on_enter(self):
        self._iniciar_consulta()

    def _iniciar_consulta(self, evento=None):
        if self.buscando:
            return
        self.buscando = self.buscar.disabled = True
        self.actualizar.visible = False
        self.estado.value = "Buscando la última versión publicada…"
        if evento is not None:
            self.page.update()
        self.page.run_task(self._consultar)

    @staticmethod
    def _leer_version(url):
        with urlopen(url, timeout=10) as respuesta:
            return json.load(respuesta)

    async def _consultar(self):
        url = f"{URL_WEB}actualizacion.json?t={time.time_ns()}"
        try:
            if sys.platform == "emscripten":
                from pyodide.http import pyfetch

                respuesta = await asyncio.wait_for(pyfetch(url, cache="no-store"), 10)
                if not respuesta.ok:
                    raise ValueError("Manifiesto no disponible")
                datos = await respuesta.json()
            else:
                datos = await asyncio.to_thread(self._leer_version, url)
            revision = datos["revision"]
            version = datos["version"]
            if not re.fullmatch(r"[0-9a-f]{40}", revision) or not re.fullmatch(r"[\d.]{1,24}", version):
                raise ValueError("Manifiesto inválido")
        except Exception:
            self.estado.value = "No se pudo consultar la versión web. Intenta de nuevo."
        else:
            if self.page.web and self.revision == revision:
                self.estado.value = f"Estás usando la última versión web ({version})."
            else:
                self.estado.value = f"Versión web disponible: {version} · {revision[:7]}"
                self.actualizar.content = "Actualizar" if self.page.web else "Abrir versión web"
                self.actualizar.url = ft.Url(
                    f"{URL_WEB}?v={revision}",
                    target=ft.UrlTarget.SELF if self.page.web else ft.UrlTarget.BLANK,
                )
                self.actualizar.visible = True
        finally:
            self.buscar.disabled = self.buscando = False
            if self.router.activo == "actualizacion":
                self.page.update()

    def obtener_vista(self):
        botones = [self.actualizar, self.buscar]
        if not self.page.web:
            botones.append(ft.OutlinedButton(
                "Instaladores", icon=ft.Icons.DOWNLOAD, url=f"{URL_WEB}descargas/",
            ))
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            controls=[ft.Container(
                padding=18,
                bgcolor=PERLA_PANEL,
                border=ft.Border.all(1, PERLA_BORDE),
                border_radius=18,
                content=ft.Column(
                    spacing=12,
                    controls=[
                        ft.Text("Actualizar app", size=24, weight=ft.FontWeight.BOLD),
                        ft.Text(f"Versión actual: {APP_VERSION}"),
                        self.estado,
                        ft.Row(wrap=True, spacing=8, run_spacing=8, controls=botones),
                    ],
                ),
            )],
        )
