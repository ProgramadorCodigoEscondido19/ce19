"""Visualizacion heliocentrica 2D, liviana y sin conexion, de Apophis."""

from __future__ import annotations

import asyncio
from datetime import datetime
import math
import time

import flet as ft
import flet.canvas as cv

from logica.orbitas_apophis import EfemeridesApophis, NOMBRES
from ui.dialogos import cerrar_dialogo, mostrar_dialogo
from ui.tema import PALETA_ARCOIRIS


FONDO = "#050A10"
BORDE = "#26313D"
TEXTO = "#D8E5EE"
TEXTO_SUAVE = "#8295A5"
APOPHIS = "#FFF04A"

PLANETAS = {
    "mercurio": ("Mercurio", "#A9A9A9", 0.387, 3.0),
    "venus": ("Venus", "#E7B95D", 0.723, 4.0),
    "tierra": ("Tierra", "#20D9F5", 1.000, 4.5),
    "marte": ("Marte", "#E06143", 1.524, 3.8),
    "jupiter": ("Júpiter", "#D7A56D", 5.203, 7.0),
    "saturno": ("Saturno", "#E8D18A", 9.537, 6.4),
    "urano": ("Urano", "#75D8DF", 19.191, 5.3),
    "neptuno": ("Neptuno", "#4A79EE", 30.069, 5.1),
    "pluton": ("Plutón", "#C2A68B", 39.482, 3.2),
}


class OrbitaApophisView:
    def __init__(self, page: ft.Page, al_cerrar=None):
        self.page = page
        self.al_cerrar = al_cerrar
        self.efemerides = EfemeridesApophis()
        self.indice = float(self.efemerides.indice_fecha(datetime.now()))
        self.velocidad = 1
        self.modo = "general"
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self._zoom_gesto = 1.0
        self._activo = False
        self._reproduciendo = False
        self._token = 0
        self._impacto_progreso = 0.0
        self._ultimo_dia_renderizado = -1
        self.ancho = 820.0
        self.alto = 500.0
        self.dialog = None
        self.canvas = None
        self.slider = None
        self.texto_fecha = None
        self.texto_distancia = None
        self.texto_vista = None
        self.boton_play = None
        self.boton_general = None
        self.boton_interior = None
        self.boton_seguir = None

    @staticmethod
    def _pintura(color, ancho=1.0, relleno=False, guiones=None):
        return ft.Paint(
            color=color,
            stroke_width=ancho,
            anti_alias=True,
            style=ft.PaintingStyle.FILL if relleno else ft.PaintingStyle.STROKE,
            stroke_dash_pattern=guiones,
        )

    @staticmethod
    def _ruta(puntos, color, ancho=1.0, guiones=None):
        if len(puntos) < 2:
            return None
        elementos = [cv.Path.MoveTo(puntos[0][0], puntos[0][1])]
        elementos.extend(cv.Path.LineTo(x, y) for x, y in puntos[1:])
        return cv.Path(
            elementos,
            paint=OrbitaApophisView._pintura(color, ancho, guiones=guiones),
        )

    def _camara(self):
        if self.modo == "general":
            centro = (0.0, 0.0)
            radio = 43.0
        elif self.modo == "interior":
            centro = (0.0, 0.0)
            radio = 1.8
        else:
            centro = self.efemerides.posicion_apophis(self.indice)
            radio = 0.34
        escala = min(self.ancho, self.alto) / (2.0 * radio) * self.zoom
        return centro, escala

    def _pantalla(self, x, y, centro, escala):
        return (
            self.ancho / 2 + (x - centro[0]) * escala + self.pan_x,
            self.alto / 2 - (y - centro[1]) * escala + self.pan_y,
        )

    def _formas(self):
        centro, escala = self._camara()
        formas = []
        # Campo estelar determinista: decorativo, sin imagen ni memoria adicional.
        for i in range(34):
            x = (i * 97 + 31) % max(1, int(self.ancho))
            y = (i * 53 + 19) % max(1, int(self.alto))
            formas.append(cv.Circle(x, y, 0.55, self._pintura("#31404D", relleno=True)))

        sol_x, sol_y = self._pantalla(0.0, 0.0, centro, escala)
        for nombre, (_, color, semieje, _) in PLANETAS.items():
            radio = semieje * escala
            if radio < 2 or radio > max(self.ancho, self.alto) * 4:
                continue
            formas.append(
                cv.Circle(
                    sol_x,
                    sol_y,
                    radio,
                    self._pintura("#263440", 0.8, guiones=[3, 5] if nombre == "pluton" else None),
                )
            )

        # Trayectoria acumulada y cola reciente de Apophis, siempre limitadas.
        fin = int(self.indice)
        recorrido_inicio = max(0, fin - 450)
        recorrido_dias = max(1, fin - recorrido_inicio)
        paso = max(1, recorrido_dias // (90 if self._reproduciendo else 150))
        indices = list(range(recorrido_inicio, fin + 1, paso))
        if not indices or indices[-1] != fin:
            indices.append(fin)
        recorrido = [self._pantalla(*self.efemerides.posicion_apophis(i), centro, escala) for i in indices]
        ruta = self._ruta(recorrido, "#7A7130", 1.0)
        if ruta:
            formas.append(ruta)
        cola_inicio = max(0, fin - 120)
        cola_indices = list(range(cola_inicio, fin + 1, 6))
        if not cola_indices or cola_indices[-1] != fin:
            cola_indices.append(fin)
        cola = [self._pantalla(*self.efemerides.posicion_apophis(i), centro, escala) for i in cola_indices]
        for i in range(len(cola) - 1):
            color = PALETA_ARCOIRIS[(i + max(0, fin // 6)) % len(PALETA_ARCOIRIS)]
            formas.append(cv.Line(*cola[i], *cola[i + 1], self._pintura(color, 2.2)))

        formas.extend(
            [
                cv.Circle(sol_x, sol_y, 10, self._pintura("#F6A623", relleno=True)),
                cv.Circle(sol_x, sol_y, 5, self._pintura("#FFF3A0", relleno=True)),
                cv.Text(sol_x + 12, sol_y - 7, "Sol", style=ft.TextStyle(size=10, color="#FFD26B")),
            ]
        )

        posiciones_pantalla = {}
        for nombre in NOMBRES[:-1]:
            etiqueta, color, _, radio = PLANETAS[nombre]
            x, y = self.efemerides.posicion(nombre, self.indice)
            px, py = self._pantalla(x, y, centro, escala)
            posiciones_pantalla[nombre] = (px, py)
            if not (-30 <= px <= self.ancho + 30 and -30 <= py <= self.alto + 30):
                continue
            formas.append(cv.Circle(px, py, radio, self._pintura(color, relleno=True)))
            if nombre == "saturno":
                formas.append(cv.Circle(px, py, radio + 3, self._pintura("#BFAE75", 1.2)))
            formas.append(cv.Text(px + radio + 3, py - 7, etiqueta, style=ft.TextStyle(size=9, color=color)))

        ax, ay = self._pantalla(*self.efemerides.posicion_apophis(self.indice), centro, escala)
        if -30 <= ax <= self.ancho + 30 and -30 <= ay <= self.alto + 30:
            formas.append(cv.Circle(ax, ay, 5.4, self._pintura(APOPHIS, relleno=True)))
            formas.append(cv.Circle(ax, ay, 8.2, self._pintura("#FFF8A6", 1.0)))
            formas.append(cv.Text(ax + 10, ay - 8, "Apofis", style=ft.TextStyle(size=10, color=APOPHIS, weight=ft.FontWeight.BOLD)))

        if self._impacto_progreso > 0:
            tierra = posiciones_pantalla.get("tierra")
            if tierra:
                radio_maximo = min(self.ancho, self.alto) * 0.30
                for i, color in enumerate(PALETA_ARCOIRIS):
                    fase = max(0.0, self._impacto_progreso - i * 0.045)
                    radio = 8 + fase * radio_maximo
                    formas.append(cv.Circle(tierra[0], tierra[1], radio, self._pintura(color, 3.0)))
        return formas

    def _actualizar_textos(self):
        fecha = self.efemerides.fecha_indice(self.indice)
        if self.texto_fecha:
            self.texto_fecha.value = fecha.strftime("%d/%m/%Y")
        if self.texto_distancia:
            kilometros = max(0, round(self.efemerides.distancia_tierra_apophis_km(self.indice)))
            cantidad = f"{kilometros:,}".replace(",", ".")
            self.texto_distancia.value = f"DISTANCIA RESTANTE: {cantidad} KM"
        if self.slider:
            self.slider.value = self.indice
        if self.boton_play:
            self.boton_play.icon = ft.Icons.PAUSE if self._reproduciendo else ft.Icons.PLAY_ARROW
            self.boton_play.tooltip = "Pausar" if self._reproduciendo else "Reproducir"
        nombres = {"general": "Sistema completo", "interior": "Sistema interior", "seguir": "Siguiendo a Apofis"}
        if self.texto_vista:
            self.texto_vista.value = f"{nombres[self.modo]} · {int(self.zoom * 100)}%"
        for boton, modo in ((self.boton_general, "general"), (self.boton_interior, "interior"), (self.boton_seguir, "seguir")):
            if boton:
                boton.selected = self.modo == modo

    def _renderizar(self, pagina=False):
        if not self._activo or not self.canvas:
            return
        self.canvas.shapes = self._formas()
        self._actualizar_textos()
        try:
            if pagina:
                self.page.update()
            else:
                self.canvas.update()
                self.texto_fecha.update()
                self.texto_distancia.update()
                self.texto_vista.update()
                self.slider.update()
                self.boton_play.update()
        except RuntimeError:
            pass

    def _detener(self):
        self._reproduciendo = False
        self._token += 1
        self._impacto_progreso = 0.0

    def _cambiar_fecha(self, e):
        self._detener()
        self.indice = self.efemerides.limitar_indice(round(float(e.control.value)))
        self._renderizar(pagina=True)

    def _saltar(self, dias):
        self._detener()
        self.indice = self.efemerides.limitar_indice(self.indice + dias)
        self._renderizar(pagina=True)

    def _ir_a_hoy(self, e=None):
        self._detener()
        self.indice = float(self.efemerides.indice_fecha(datetime.now()))
        self._renderizar(pagina=True)

    def _cambiar_velocidad(self, e):
        self.velocidad = int(e.control.value or 1)

    def _cambiar_modo(self, modo):
        self.modo = modo
        self.zoom = 1.0
        self.pan_x = self.pan_y = 0.0
        self._renderizar(pagina=True)

    def _zoom(self, factor):
        self.zoom = max(0.35, min(30.0, self.zoom * factor))
        self._renderizar(pagina=True)

    def _iniciar_gesto(self, e):
        self._zoom_gesto = self.zoom

    def _actualizar_gesto(self, e):
        escala = float(getattr(e, "scale", 1.0) or 1.0)
        self.zoom = max(0.35, min(30.0, self._zoom_gesto * escala))
        delta = getattr(e, "focal_point_delta", None)
        if delta:
            self.pan_x += float(delta.x)
            self.pan_y += float(delta.y)
        self._renderizar()

    def _rueda(self, e):
        delta = getattr(getattr(e, "scroll_delta", None), "y", 0) or 0
        self._zoom(1.14 if delta < 0 else 1 / 1.14)

    def _canvas_redimensionado(self, e):
        ancho = float(getattr(e, "width", 0) or 0)
        alto = float(getattr(e, "height", 0) or 0)
        if ancho < 1 or alto < 1:
            return
        if abs(ancho - self.ancho) < 1 and abs(alto - self.alto) < 1:
            return
        self.ancho = ancho
        self.alto = alto
        self._renderizar()

    async def _animar_impacto(self, token):
        inicio = time.monotonic()
        while self._activo and token == self._token:
            transcurrido = time.monotonic() - inicio
            self._impacto_progreso = min(1.0, transcurrido / 3.0)
            self._renderizar()
            if transcurrido >= 3.0:
                break
            await asyncio.sleep(1 / 20)
        self._impacto_progreso = 1.0
        self._renderizar(pagina=True)

    async def _reproducir(self, token):
        anterior = time.monotonic()
        ultimo_dia = int(self.indice)
        while self._activo and self._reproduciendo and token == self._token:
            await asyncio.sleep(0.05 if self.velocidad >= 100 else 0.10)
            ahora = time.monotonic()
            self.indice = self.efemerides.limitar_indice(self.indice + (ahora - anterior) * self.velocidad)
            anterior = ahora
            dia = int(self.indice)
            if dia != ultimo_dia or self.indice >= self.efemerides.cantidad_dias - 1:
                ultimo_dia = dia
                self._renderizar()
            if self.indice >= self.efemerides.cantidad_dias - 1:
                self.indice = float(self.efemerides.cantidad_dias - 1)
                self._reproduciendo = False
                self._renderizar(pagina=True)
                await self._animar_impacto(token)
                return

    def _alternar_reproduccion(self, e=None):
        if self._reproduciendo:
            self._detener()
            self._renderizar(pagina=True)
            return
        if self.indice >= self.efemerides.cantidad_dias - 1:
            self._impacto_progreso = 0.0
        self._reproduciendo = True
        self._token += 1
        token = self._token
        self._renderizar(pagina=True)
        self.page.run_task(self._reproducir, token)

    def _cerrar(self, e=None):
        estaba_activo = self._activo
        self._activo = False
        self._detener()
        if self.al_cerrar and estaba_activo:
            self.al_cerrar()
        if self.dialog and estaba_activo:
            cerrar_dialogo(self.page, self.dialog)

    def ajustar_dialogo(self, ancho_nuevo, alto_nuevo=None):
        if not self._activo or not ancho_nuevo:
            return
        movil = ancho_nuevo < 700
        margen = 12 if movil else 48
        self.ancho = max(260.0, min(1040.0, float(ancho_nuevo) - margen))
        disponible_alto = float(alto_nuevo or getattr(self.page, "height", 760) or 760)
        self.alto = max(
            240.0 if movil else 260.0,
            min(520.0 if movil else 600.0, disponible_alto - (450 if movil else 330)),
        )
        espacio_controles = 320 if movil else 240
        self.dialog.content.width = self.ancho
        self.dialog.content.height = min(
            disponible_alto - 85,
            self.alto + espacio_controles,
        )
        self.canvas.width = self.ancho
        self.canvas.height = self.alto
        self._renderizar(pagina=True)

    def abrir(self):
        self._activo = True
        self.texto_fecha = ft.Text("", color="#FFFFFF", size=17, weight=ft.FontWeight.BOLD)
        self.texto_distancia = ft.Text(
            "",
            color="#FF3B45",
            size=16,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )
        self.texto_vista = ft.Text("", color=TEXTO_SUAVE, size=11)
        self.canvas = cv.Canvas(
            width=self.ancho,
            height=self.alto,
            shapes=[],
            on_resize=self._canvas_redimensionado,
        )
        detector = ft.GestureDetector(
            drag_interval=16,
            trackpad_scroll_causes_scale=True,
            on_scale_start=self._iniciar_gesto,
            on_scale_update=self._actualizar_gesto,
            on_scroll=self._rueda,
            content=ft.Container(
                bgcolor=FONDO,
                border=ft.Border.all(1, BORDE),
                border_radius=12,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                content=self.canvas,
            ),
        )
        self.slider = ft.Slider(
            min=0,
            max=self.efemerides.cantidad_dias - 1,
            value=self.indice,
            active_color="#B94BC6",
            inactive_color="#303945",
            thumb_color="#F3D8FA",
            on_change=self._cambiar_fecha,
            expand=True,
        )
        self.boton_play = ft.IconButton(icon=ft.Icons.PLAY_ARROW, icon_color="#FFFFFF", bgcolor="#6E2A78", on_click=self._alternar_reproduccion)
        velocidad = ft.Dropdown(
            value="1",
            width=116,
            dense=True,
            bgcolor="#111923",
            color=TEXTO,
            border_color=BORDE,
            menu_style=ft.MenuStyle(
                bgcolor="#111923",
                shadow_color="#000000",
                elevation=10,
            ),
            options=[
                ft.DropdownOption(
                    key=str(v),
                    text=f"{v}×",
                    content=ft.Text(
                        f"{v}×",
                        color="#FFFFFF",
                        weight=ft.FontWeight.BOLD,
                    ),
                    style=ft.ButtonStyle(
                        color="#FFFFFF",
                        bgcolor={
                            ft.ControlState.HOVERED: "#263440",
                            ft.ControlState.FOCUSED: "#263440",
                        },
                    ),
                )
                for v in (1, 10, 100, 1000)
            ],
            on_select=self._cambiar_velocidad,
        )
        self.boton_general = ft.IconButton(icon=ft.Icons.PUBLIC, tooltip="Sistema completo", on_click=lambda e: self._cambiar_modo("general"))
        self.boton_interior = ft.IconButton(icon=ft.Icons.FILTER_CENTER_FOCUS, tooltip="Sistema interior", on_click=lambda e: self._cambiar_modo("interior"))
        self.boton_seguir = ft.IconButton(icon=ft.Icons.MY_LOCATION, tooltip="Seguir a Apofis", on_click=lambda e: self._cambiar_modo("seguir"))
        herramientas = ft.Row(
            wrap=True,
            spacing=3,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                self.boton_general,
                self.boton_interior,
                self.boton_seguir,
                ft.IconButton(icon=ft.Icons.ZOOM_OUT, tooltip="Alejar", on_click=lambda e: self._zoom(1 / 1.25)),
                ft.IconButton(icon=ft.Icons.ZOOM_IN, tooltip="Acercar", on_click=lambda e: self._zoom(1.25)),
                ft.IconButton(icon=ft.Icons.REPLAY, tooltip="Restablecer vista", on_click=lambda e: self._cambiar_modo(self.modo)),
            ],
        )
        grupo_reproduccion = ft.Row(
            tight=True,
            spacing=4,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.IconButton(icon=ft.Icons.SKIP_PREVIOUS, tooltip="Un día atrás", on_click=lambda e: self._saltar(-1)),
                self.boton_play,
                ft.IconButton(icon=ft.Icons.SKIP_NEXT, tooltip="Un día adelante", on_click=lambda e: self._saltar(1)),
                velocidad,
            ],
        )
        grupo_fecha = ft.Row(
            tight=True,
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                self.texto_fecha,
                ft.OutlinedButton(
                    "Hoy",
                    icon=ft.Icons.TODAY,
                    tooltip="Ir a la fecha actual",
                    style=ft.ButtonStyle(color="#FFFFFF", side=ft.BorderSide(1, BORDE)),
                    on_click=self._ir_a_hoy,
                ),
            ],
        )
        reproduccion = ft.Row(
            wrap=True,
            spacing=8,
            run_spacing=4,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[grupo_reproduccion, grupo_fecha],
        )
        barra_tiempo = ft.Container(
            height=48,
            padding=ft.Padding(12, 4, 12, 8),
            alignment=ft.Alignment(0, 0),
            content=ft.Row(controls=[self.slider]),
        )
        cabecera = ft.Row(
            wrap=True,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Column(
                    tight=True,
                    spacing=1,
                    controls=[
                        ft.Text("ÓRBITA HELIOCÉNTRICA · VISTA SUPERIOR", color=TEXTO, size=12, weight=ft.FontWeight.BOLD),
                        self.texto_vista,
                    ],
                ),
                herramientas,
            ],
        )
        contenido = ft.Container(
            width=self.ancho,
            height=self.alto + 320,
            padding=10,
            bgcolor="#091019",
            border=ft.Border.all(1, BORDE),
            border_radius=14,
            content=ft.Column(
                spacing=7,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    cabecera,
                    self.texto_distancia,
                    detector,
                    barra_tiempo,
                    reproduccion,
                ],
            ),
        )
        self.dialog = ft.AlertDialog(
            modal=False,
            bgcolor="#050A10",
            content=contenido,
            content_padding=0,
            actions=[ft.TextButton("Cerrar", on_click=self._cerrar)],
            actions_alignment=ft.MainAxisAlignment.END,
            inset_padding=ft.Padding(6, 6, 6, 6),
            on_dismiss=self._cerrar,
        )
        ancho_pagina = getattr(self.page, "width", None) or 900
        alto_pagina = getattr(self.page, "height", None) or 760
        self.ajustar_dialogo(ancho_pagina, alto_pagina)
        self._renderizar(pagina=False)
        mostrar_dialogo(self.page, self.dialog)

