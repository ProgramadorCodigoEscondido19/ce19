import json

import flet as ft

from ui.dialogos import cerrar_dialogo, mostrar_dialogo


class Apariencia:
    CLAVE = "ce19_apariencia"

    def __init__(self, page, al_cambiar):
        self.page = page
        self.al_cambiar = al_cambiar
        self.noche = False
        self.calida = False
        self.intensidad = 45
        self._editada = False

    async def restaurar(self):
        try:
            datos = json.loads(await self.page.shared_preferences.get(self.CLAVE) or "{}")
            intensidad = max(0, min(100, int(datos.get("intensidad", 45))))
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return
        if self._editada or not datos:
            return
        self.noche = datos.get("noche") is True
        self.calida = datos.get("calida") is True
        self.intensidad = intensidad
        self.al_cambiar(self.noche)

    def filtro(self):
        if not self.calida or not self.intensidad:
            return None
        fuerza = self.intensidad / 100
        verde = round(255 - 64 * fuerza ** 1.5)
        azul = round(255 - 190 * fuerza ** 1.5)
        return ft.ColorFilter(
            color=f"#FF{verde:02X}{azul:02X}", blend_mode=ft.BlendMode.MODULATE
        )

    def abrir(self, e=None):
        self._editada = True
        interruptor_noche = ft.Switch(label="Modo noche", value=self.noche)
        interruptor_calida = ft.Switch(label="Luz cálida", value=self.calida)
        intensidad = ft.Slider(
            min=0, max=100, divisions=20, label="{value}%",
            value=self.intensidad, disabled=not self.calida,
        )
        titulo_muestra = ft.Text("Vista previa de lectura")
        pasaje_muestra = ft.Text("Bienaventurados los pacificadores")
        muestra = ft.Container(
            border_radius=10, padding=12,
            content=ft.Column(tight=True, spacing=4, controls=[titulo_muestra, pasaje_muestra]),
        )

        def actualizar_muestra():
            muestra.bgcolor = "#201C25" if self.noche else "#FFF4CF"
            muestra.color_filter = self.filtro()
            titulo_muestra.color = "#F7EDF5" if self.noche else "#241D20"
            pasaje_muestra.color = "#FF7B83" if self.noche else "#C1121F"

        def previsualizar(e):
            cambio_noche = self.noche != interruptor_noche.value
            self.noche = interruptor_noche.value
            self.calida = interruptor_calida.value
            self.intensidad = round(intensidad.value)
            intensidad.disabled = not self.calida
            actualizar_muestra()
            self.al_cambiar(cambio_noche)

        async def guardar(e):
            try:
                await self.page.shared_preferences.set(self.CLAVE, json.dumps({
                    "noche": self.noche, "calida": self.calida, "intensidad": self.intensidad,
                }))
            except (AttributeError, RuntimeError):
                pass

        def cerrar(e):
            cerrar_dialogo(self.page, dialogo)

        interruptor_noche.on_change = previsualizar
        interruptor_calida.on_change = previsualizar
        intensidad.on_change = previsualizar
        actualizar_muestra()
        dialogo = ft.AlertDialog(
            title=ft.Text("Vistas"), scrollable=True,
            content=ft.Column(tight=True, spacing=4, controls=[
                interruptor_noche, interruptor_calida,
                ft.Text("Intensidad de luz cálida", size=12), intensidad, muestra,
            ]),
            actions=[ft.TextButton("Cerrar", on_click=cerrar)],
            on_dismiss=guardar,
        )
        mostrar_dialogo(self.page, dialogo)
