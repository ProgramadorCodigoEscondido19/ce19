import asyncio
import base64
import io
import json
import os
import sys
import zipfile

import flet as ft

from services.archivo_local_service import ArchivoLocalService
TOMA_CAPITULO = 0


def _voz_windows_disponible():
    return os.getenv("FLET_PLATFORM", "").lower() == "windows" or (
        sys.platform == "win32" and os.getenv("CE19_VISOR_VOZ_WINDOWS") == "1"
    )


def voz_biblia_disponible(page):
    if getattr(page, "web", False):
        try:
            from js import ce19VozBiblia
            return callable(ce19VozBiblia)
        except ImportError:
            return False
    return os.getenv("FLET_PLATFORM", "").lower() == "android" or _voz_windows_disponible()


def servicio_voz_biblia(page):
    if getattr(page, "web", False):
        return VozBibliaWeb()
    servicio = next((s for s in page.services if isinstance(s, VozBibliaAndroid)), None)
    if servicio is None:
        servicio = VozBibliaAndroid()
        page.services.append(servicio)
        page.update()
    return servicio


class VozBibliaWeb:
    permite_respaldo = True

    async def ejecutar(self, metodo, **argumentos):
        from js import ce19VozBiblia

        respuesta = json.loads(await ce19VozBiblia(metodo, json.dumps(argumentos)))
        if respuesta.get("error"):
            raise RuntimeError(respuesta["error"])
        return respuesta.get("valor")


@ft.control("VozBibliaAndroid")
class VozBibliaAndroid(ft.Service):
    @property
    def permite_respaldo(self):
        return _voz_windows_disponible()

    async def ejecutar(self, metodo, **argumentos):
        respuesta = await self._invoke_method(metodo, argumentos, timeout=90)
        if respuesta.get("error"):
            raise RuntimeError(respuesta["error"])
        return respuesta.get("valor")


class DialogoVozBiblia:
    def __init__(self, page, servicio, numero_libro, nombre, capitulo, versos, inicial=None,
                 *, al_cambiar_toma_capitulo=None):
        self.page, self.servicio = page, servicio
        self.ubicacion = {"libro": numero_libro, "capitulo": capitulo}
        self.referencia = f"{nombre} {capitulo}"
        self.versos = versos
        self.al_cambiar_toma_capitulo = al_cambiar_toma_capitulo
        self.actual = inicial if inicial and 1 <= inicial <= len(versos) else 1
        self.grabados = set()
        self.estado_toma = "vacia"
        self.ocupado = False
        self.cargando = False
        self.dialogo = None
        self.mensaje = ft.Text(size=12, color=ft.Colors.ERROR)
        self.progreso = ft.Text(size=12)
        self.pasaje = ft.Text(size=16, selectable=True)
        self.panel_pasaje = ft.Container(content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            scroll=ft.ScrollMode.AUTO,
            controls=[self.pasaje],
        ))
        self.filas = ft.ListView(expand=True, spacing=1)
        self.boton_grabar = ft.FilledButton("Grabar versículo", icon=ft.Icons.MIC, on_click=self._grabar)
        self.boton_capitulo = ft.OutlinedButton("Grabar capítulo completo", icon=ft.Icons.MIC,
                                               on_click=self._grabar_capitulo)
        self.boton_probar = ft.IconButton(ft.Icons.HEADPHONES, tooltip="Escuchar toma", on_click=self._probar)
        self.boton_guardar = ft.IconButton(ft.Icons.CHECK, tooltip="Guardar toma", on_click=self._guardar)
        self.boton_descartar = ft.IconButton(ft.Icons.CLOSE, tooltip="Descartar toma", on_click=self._descartar)
        self.reproducir_capitulo = ft.OutlinedButton("Escuchar capítulo", icon=ft.Icons.PLAY_ARROW, on_click=self._reproducir_capitulo)
        self.detener = ft.IconButton(ft.Icons.STOP, tooltip="Detener reproducción", on_click=self._detener)
        self.respaldo = ft.IconButton(ft.Icons.DOWNLOAD, tooltip="Exportar grabaciones del capítulo",
                                    visible=getattr(servicio, "permite_respaldo", False) is True,
                                    on_click=self._exportar)
        self.cerrar = ft.TextButton("Cerrar", on_click=self._cerrar)
        self.pregunta = ft.Text(weight=ft.FontWeight.BOLD)
        self.aceptar = ft.FilledButton("Descartar")
        self.confirmacion = ft.Container(
            visible=False,
            padding=10,
            bgcolor=ft.Colors.SECONDARY_CONTAINER,
            border_radius=10,
            content=ft.Column(spacing=5, controls=[
                self.pregunta,
                ft.Row(wrap=True, spacing=6, controls=[
                    ft.TextButton("Cancelar", on_click=self._cancelar_confirmacion), self.aceptar,
                ]),
            ]),
        )

    async def _nativo(self, metodo, **datos):
        return await self.servicio.ejecutar(metodo, **self.ubicacion, **datos)

    async def _listar(self):
        self.grabados = set(await self._nativo("listar") or ())

    def _renderizar(self):
        bloqueado = self.cargando or self.ocupado or self.estado_toma != "vacia" or self.confirmacion.visible
        cantidad = len(self.grabados - {TOMA_CAPITULO})
        capitulo_completo = self.actual == TOMA_CAPITULO
        self.progreso.value = (
            "Buscando grabaciones…" if self.cargando
            else f"{cantidad} grabados · {len(self.versos) - cantidad} pendientes"
        )
        if capitulo_completo:
            self.pasaje.value = "\n".join(f"{n}. {texto}" for n, texto in enumerate(self.versos, 1))
        else:
            self.pasaje.value = f"{self.actual}. {self.versos[self.actual - 1]}"
        lista = self.estado_toma == "lista"
        grabando = self.estado_toma == "grabando"
        alto = getattr(self.page, "height", None) or 700
        self.panel_pasaje.expand = grabando
        self.panel_pasaje.height = None if grabando else min(150, max(64, alto * 0.22))
        self.filas.visible = not grabando
        if grabando:
            self.boton_grabar.content = "Terminar"
        elif capitulo_completo:
            self.boton_grabar.content = "Volver a grabar capítulo" if self.actual in self.grabados else "Grabar capítulo completo"
        else:
            self.boton_grabar.content = "Volver a grabar versículo" if self.actual in self.grabados else "Grabar versículo"
        self.boton_grabar.icon = ft.Icons.STOP_CIRCLE_OUTLINED if grabando else ft.Icons.MIC
        self.boton_grabar.disabled = self.cargando or self.ocupado or lista or self.confirmacion.visible
        self.boton_capitulo.visible = not capitulo_completo and self.estado_toma == "vacia"
        self.boton_capitulo.disabled = bloqueado
        for boton in (self.boton_probar, self.boton_guardar, self.boton_descartar):
            boton.visible = lista
            boton.disabled = self.ocupado or self.confirmacion.visible
        self.reproducir_capitulo.disabled = bloqueado or not self.grabados
        self.reproducir_capitulo.content = "Escuchar capítulo" if TOMA_CAPITULO in self.grabados else "Escuchar versículos grabados"
        self.detener.disabled = self.ocupado
        self.respaldo.disabled = bloqueado or not self.grabados
        self.filas.controls = []
        for numero in range(len(self.versos) + 1):
            grabado = numero in self.grabados
            etiqueta = "Capítulo completo" if numero == TOMA_CAPITULO else f"V{numero}"
            self.filas.controls.append(ft.Container(
                padding=ft.Padding(left=6, right=2, top=0, bottom=0),
                bgcolor=ft.Colors.SECONDARY_CONTAINER if numero == self.actual else ft.Colors.SURFACE,
                border_radius=7,
                content=ft.Row(spacing=4, controls=[
                    ft.Icon(ft.Icons.CHECK_BOX if grabado else ft.Icons.CHECK_BOX_OUTLINE_BLANK,
                            size=16, tooltip="Grabado" if grabado else "Pendiente"),
                    ft.TextButton(etiqueta, expand=True, disabled=bloqueado,
                                  on_click=lambda e, n=numero: self._elegir(n)),
                    ft.IconButton(ft.Icons.PLAY_ARROW, tooltip=f"Escuchar {etiqueta}", width=34,
                                  disabled=bloqueado or not grabado, on_click=self._escuchar, data=numero),
                    ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip=f"Borrar grabación · {etiqueta}", width=34,
                                  disabled=bloqueado or not grabado, on_click=self._confirmar_borrado, data=numero),
                ]),
            ))

    def _actualizar(self):
        self._renderizar()
        self.page.update()

    def _elegir(self, numero):
        if not self.ocupado and self.estado_toma == "vacia":
            self.actual = numero
            self.mensaje.value = ""
            self._actualizar()

    async def _operar(self, accion):
        if self.ocupado:
            return
        self.ocupado = True
        self.mensaje.value = ""
        self._actualizar()
        try:
            await accion()
        except Exception as error:
            self.mensaje.value = str(error)
        finally:
            self.ocupado = False
            self._actualizar()

    async def _grabar_capitulo(self, e):
        await self._grabar(e, numero=TOMA_CAPITULO)

    async def _grabar(self, e, numero=None):
        async def accion():
            if self.estado_toma == "grabando":
                self.estado_toma = "vacia"
                await self._nativo("terminar")
                self.estado_toma = "lista"
            elif self.estado_toma == "vacia":
                if numero is not None:
                    self.actual = numero
                await self._nativo("grabar", versiculo=self.actual)
                self.estado_toma = "grabando"
        await self._operar(accion)

    async def _probar(self, e):
        await self._operar(lambda: self._nativo("probar"))

    async def _guardar(self, e):
        async def accion():
            await self._nativo("guardar")
            self.estado_toma = "vacia"
            self.grabados.add(self.actual)
            if self.actual == TOMA_CAPITULO and self.al_cambiar_toma_capitulo:
                self.al_cambiar_toma_capitulo(True)
        await self._operar(accion)

    async def _descartar(self, e=None):
        async def accion():
            await self._nativo("descartar")
            self.estado_toma = "vacia"
        await self._operar(accion)

    def _confirmar_borrado(self, e):
        numero = e.control.data

        async def borrar(e):
            self.confirmacion.visible = False

            async def accion():
                await self._nativo("borrar", versiculo=numero)
                self.grabados.discard(numero)
                if numero == TOMA_CAPITULO and self.al_cambiar_toma_capitulo:
                    self.al_cambiar_toma_capitulo(False)
            await self._operar(accion)

        referencia = self.referencia if numero == TOMA_CAPITULO else f"{self.referencia}:{numero}"
        self._mostrar_confirmacion(f"¿Borrar la grabación de {referencia}?", "Borrar", borrar)

    async def _escuchar(self, e):
        await self._operar(lambda: self._reproducir([e.control.data]))

    async def _reproducir_capitulo(self, e):
        numeros = [TOMA_CAPITULO] if TOMA_CAPITULO in self.grabados else sorted(self.grabados)
        await self._operar(lambda: self._reproducir(numeros))

    async def _reproducir(self, numeros):
        await self._nativo("reproducir", versiculos=numeros, referencia=self.referencia)

    async def _detener(self, e):
        await self._operar(lambda: self._nativo("detener"))

    async def _exportar(self, e):
        async def accion():
            archivo = io.BytesIO()
            with zipfile.ZipFile(archivo, "w", compression=zipfile.ZIP_STORED) as respaldo:
                for numero in sorted(self.grabados):
                    pista = await self._nativo("leer", versiculo=numero)
                    extension = pista["extension"]
                    if extension not in {"m4a", "webm", "ogg"}:
                        raise RuntimeError("El formato de la grabación no se reconoce.")
                    nombre = "Capítulo completo" if numero == TOMA_CAPITULO else f"Versículo {numero:03d}"
                    respaldo.writestr(f"{nombre}.{extension}", base64.b64decode(pista["base64"]))
            nombre = ArchivoLocalService._nombre_seguro(f"Mi voz - {self.referencia}", "zip")
            await ArchivoLocalService._guardar_bytes_async(self.page, archivo.getvalue(), nombre, "zip", "Guardar grabaciones")

        await self._operar(accion)

    def _mostrar_confirmacion(self, pregunta, texto_boton, aceptar):
        self.pregunta.value = pregunta
        self.aceptar.content = texto_boton
        self.aceptar.on_click = aceptar
        self.confirmacion.visible = True
        self._actualizar()

    def _cancelar_confirmacion(self, e):
        self.confirmacion.visible = False
        self._actualizar()

    async def _cerrar(self, e):
        if self.ocupado:
            self.mensaje.value = "Esperá a que termine la operación en curso."
            self.mensaje.update()
            return
        if self.confirmacion.visible:
            self._cancelar_confirmacion(e)
            return
        if self.estado_toma == "vacia":
            if self.dialogo in self.page.overlay:
                self.page.overlay.remove(self.dialogo)
                self.page.update()
            return

        async def descartar_y_cerrar(evento):
            self.confirmacion.visible = False
            await self._descartar()
            if self.estado_toma == "vacia":
                await self._cerrar(evento)

        self._mostrar_confirmacion(
            "¿Descartar la toma actual?", "Descartar y cerrar", descartar_y_cerrar,
        )

    async def abrir(self):
        self.cargando = True
        self._renderizar()
        ancho = getattr(self.page, "width", None) or 390
        alto = getattr(self.page, "height", None) or 700
        self.dialogo = ft.Container(
            left=0, right=0, top=0, bottom=0,
            bgcolor=ft.Colors.BLACK54, alignment=ft.Alignment.CENTER,
            on_click=self._cerrar,
            content=ft.Container(
                width=min(520, ancho - 24), height=min(630, alto - 24), padding=14,
                bgcolor=ft.Colors.SURFACE, border_radius=22,
                on_click=lambda e: None,
                content=ft.Column(spacing=5, controls=[
                    ft.Row(controls=[
                        ft.Text(f"Mi voz · {self.referencia}", size=20, expand=True),
                        self.cerrar,
                    ]),
                    self.progreso,
                    ft.Row(wrap=True, spacing=4, controls=[self.reproducir_capitulo, self.detener, self.respaldo]),
                    self.panel_pasaje,
                    ft.Row(wrap=True, spacing=5, controls=[self.boton_grabar, self.boton_capitulo, self.boton_probar,
                                                          self.boton_guardar, self.boton_descartar]),
                    self.mensaje, self.confirmacion, ft.Divider(height=1), self.filas,
                ]),
            ),
        )
        self.dialogo._cerrar_al_presionar_esc = self._cerrar
        self.page.overlay.append(self.dialogo)
        self.page.update()
        try:
            await asyncio.wait_for(self._listar(), timeout=8)
        except TimeoutError:
            self.mensaje.value = "No se pudieron consultar las grabaciones a tiempo."
        except Exception as error:
            self.mensaje.value = f"No se pudieron consultar las grabaciones. {error}"
        finally:
            self.cargando = False
            if self.dialogo in self.page.overlay:
                self._actualizar()
