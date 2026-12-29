import asyncio
import json
import re
import sys
import time
from pathlib import Path
from urllib.request import urlopen

import flet as ft

from services.app_config_service import AppConfigService
from services.app_paths import AppPaths
from services.actualizacion_service import buscar_paquete, descargar_paquete, version_instalada
from ui.tema import APP_VERSION, PERLA_BORDE, PERLA_PANEL


URL_WEB = "https://programadorcodigoescondido19.github.io/ce19/"


class ActualizacionView:
    def __init__(self, page, router):
        self.page = page
        self.router = router
        self.revision = AppConfigService.leer_json(
            AppPaths.ROOT / "datos" / "version_web.json", {},
        ).get("revision")
        self.instalada = version_instalada()
        self.paquete = None
        self.incidencia = ""
        if not page.web and self.instalada.get("plataforma") == "windows":
            anterior = AppPaths.DATOS / "updates" / "estado-windows.json"
            self.incidencia = AppConfigService.leer_json(anterior, {}).get("error", "")
            if self.incidencia:
                anterior.unlink(missing_ok=True)
        self.estado = ft.Text()
        self.buscar = ft.OutlinedButton(
            "Buscar actualizaciones", icon=ft.Icons.REFRESH, on_click=self._iniciar_consulta,
        )
        self.actualizar = ft.ElevatedButton(
            "Actualizar", icon=ft.Icons.SYSTEM_UPDATE_ALT, visible=False,
        )
        self.buscando = False
        self.instalando = False

    def on_enter(self):
        self._iniciar_consulta()

    def _iniciar_consulta(self, evento=None):
        if self.buscando or self.instalando:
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
        if not self.page.web:
            await self._consultar_paquete()
            return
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
            if self.revision == revision:
                self.estado.value = f"Estás usando la última versión web ({version})."
            else:
                self.estado.value = f"Versión web disponible: {version} · {revision[:7]}"
                self.actualizar.url = ft.Url(
                    f"{URL_WEB}?v={revision}",
                    target=ft.UrlTarget.SELF,
                )
                self.actualizar.visible = True
        finally:
            self.buscar.disabled = self.buscando = False
            if self.router.activo == "actualizacion":
                self.page.update()

    async def _consultar_paquete(self):
        plataforma = self.instalada.get("plataforma")
        compilacion = self.instalada.get("compilacion")
        try:
            if plataforma not in {"windows", "android"} or not isinstance(compilacion, int):
                self.estado.value = "La actualización integrada está disponible en los paquetes oficiales."
                return
            self.paquete = await asyncio.to_thread(buscar_paquete, plataforma, compilacion)
            if self.paquete is None:
                self.estado.value = "Tienes la última actualización publicada para tu plataforma."
                return
            self.estado.value = (
                f"Actualización disponible · Versión {self.paquete.version} · Compilación {self.paquete.compilacion} · "
                f"{self.paquete.bytes / 1024**2:.0f} MB"
            )
            self.actualizar.on_click = self._instalar
            self.actualizar.visible = True
        except (KeyError, ValueError, TypeError, OSError):
            self.estado.value = "No se pudo consultar la actualización. Intenta de nuevo."
        finally:
            self.buscando = self.buscar.disabled = False
            if self.router.activo == "actualizacion":
                self.page.update()

    async def _instalar(self, evento):
        if self.instalando or self.paquete is None:
            return
        from ui.voz_biblia import servicio_voz_biblia

        self.instalando = self.actualizar.disabled = self.buscar.disabled = True
        self.estado.value = "Descargando y verificando la actualización…"
        self.page.update()
        try:
            nativo = servicio_voz_biblia(self.page)
            if self.instalada["plataforma"] == "android":
                ruta = Path(await nativo.ejecutar("ruta_actualizacion"))
                await asyncio.to_thread(descargar_paquete, self.paquete, ruta)
                if await nativo.ejecutar("instalar_actualizacion"):
                    self.estado.value = "Confirma la instalación en Android."
                else:
                    self.estado.value = "Autoriza la instalación en Android y vuelve a pulsar Actualizar."
            else:
                from services.actualizacion_windows import preparar_reemplazo

                info = await nativo.ejecutar("ubicacion_actualizacion")
                carpeta = AppPaths.DATOS / "updates"
                await asyncio.to_thread(descargar_paquete, self.paquete, carpeta / "actualizacion.zip")
                await asyncio.to_thread(
                    preparar_reemplazo, self.paquete, carpeta / "actualizacion.zip",
                    info["ejecutable"], info["pid"],
                )
                self.estado.value = "Reiniciando para aplicar la actualización…"
                self.page.update()
                await self.page.window.close()
        except Exception as error:
            self.estado.value = f"No se pudo instalar la actualización. {error}"
        finally:
            self.instalando = self.actualizar.disabled = self.buscar.disabled = False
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
                        ft.Text(
                            f"N.º de compilación: {self.instalada.get('compilacion', 'No disponible')}",
                            visible=not self.page.web,
                        ),
                        ft.Text(f"No se pudo completar la actualización anterior. {self.incidencia}",
                                visible=bool(self.incidencia)),
                        self.estado,
                        ft.Row(wrap=True, spacing=8, run_spacing=8, controls=botones),
                    ],
                ),
            )],
        )
