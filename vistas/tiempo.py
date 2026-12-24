import asyncio
import calendar
from datetime import datetime, timedelta

import flet as ft
import flet_audio as fa

from services.app_config_service import AppConfigService
from services.app_paths import AppPaths
from services.alarma_anio_2000_service import (
    AlarmaAnio2000Service,
    FECHA_ANIO_2000,
)
from logica.calendario_360 import (
    BASE_ANIO,
    MESES_360,
    calcular_calendario_360,
    cargar_base_calendario,
    fecha_extendida_desde_datetime,
    _civil_desde_dias,
    _dias_desde_civil,
    fecha_gregoriana_desde_biblica,
    formatear_fecha_real,
    parsear_fecha_consulta,
)
from logica.calendarios_historicos import (
    convertir_fecha as convertir_calendario_historico,
    convertir_fecha_israelita,
    fiestas_judias_principales,
)
from logica.exportar_calendario import (
    exportar_almanaque_pdf,
    exportar_almanaque_xlsx,
)
from ui.dialogos import cerrar_dialogo, mostrar_dialogo
from ui.responsive import Responsive
from ui.tema import (
    BLANCO,
    DORADO,
    PERLA_BORDE,
    panel_moderno,
)
from ui.teclado import ocultar_teclado
from ui.compartir import descargar_archivo
from ui.clipboard import copiar_al_portapapeles


MARRON_RELOJ = "#5A3023"
MARRON_RELOJ_MEDIO = "#7D4937"
ALMANAQUE_TEXTO_CLARO = "#FFF7E6"
LINEA_TIEMPO_MARRON = "#B97554"
LINEA_TIEMPO_ROJO = "#F01824"
LINEA_TIEMPO_AMARILLO = "#F0E500"
LINEA_TIEMPO_VERDE = "#1EAD4B"
LINEA_TIEMPO_VIOLETA = "#A64CB0"
CLAVE_SONIDO_RELOJ = "tiempo_sonido_reloj_activo"
CLAVE_SONIDO_RELOJ_VERSION = "tiempo_sonido_reloj_v2"
MESES_GREGORIANOS = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)
FECHA_INICIO_APOPHIS = datetime(2004, 6, 19, 0, 0, 0)
FECHA_APOPHIS = datetime(2029, 4, 13, 0, 0, 0)
COLORES_DIGITOS = {
    "0": "#171717",
    "1": "#B97852",
    "2": "#F01824",
    "3": "#FF7A24",
    "4": "#FFF300",
    "5": "#24AE52",
    "6": "#4448C8",
    "7": "#A44BA8",
    "8": "#C9C9C9",
    "9": "#FFFFFF",
}
class TarjetaReloj:
    def __init__(self, valor, ancho, alto, tamano_texto, resolver_color):
        self.valor = str(valor)
        self.ancho = ancho
        self.alto = alto
        self.tamano_texto = tamano_texto
        self.resolver_color = resolver_color
        self.texto = ft.Text(
            self.valor,
            size=self.tamano_texto,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )
        self.control = ft.Container(
            width=ancho,
            height=alto,
            alignment=ft.Alignment(0, 0),
            border_radius=12,
            content=self.texto,
        )

    def establecer(self, nuevo_valor):
        nuevo_valor = str(nuevo_valor)
        if nuevo_valor == self.valor and self.control.bgcolor is not None:
            return False
        self.valor = nuevo_valor
        color = self.resolver_color(nuevo_valor)
        self.texto.value = nuevo_valor
        if nuevo_valor.isdigit():
            self.texto.color = MARRON_RELOJ if nuevo_valor == "9" else ft.Colors.WHITE
        else:
            self.texto.color = "#17131D" if color == DORADO else ft.Colors.WHITE
        borde = "#B8B8B8" if color == "#FFFFFF" else color
        self.control.bgcolor = color
        self.control.border = ft.Border.all(1.5, borde)
        return True


class TiempoView:
    def __init__(self, page, router):
        self.page = page
        self.router = router
        self.responsive = Responsive(page)
        self._timer_activo = False
        self._consulta_historica_activa = False
        self.base_real = cargar_base_calendario()
        self.datos_actuales = calcular_calendario_360(base_real=self.base_real)
        self.datos_consulta = None
        self._anio_almanaque = BASE_ANIO
        self._anio_almanaque_gregoriano = datetime.now().year
        self._ancho_ultimo_resize = None
        self._alto_ultimo_resize = None
        self._ajustar_dialogo_activo = None
        self._tarjetas_reloj = {}
        self.alarma_anio_2000 = AlarmaAnio2000Service.inicializar(page)
        self.boton_alarma_anio_2000 = ft.IconButton(
            icon=(ft.Icons.ALARM_ON if self.alarma_anio_2000.activa else ft.Icons.ALARM_OFF),
            icon_color=ft.Colors.TERTIARY,
            tooltip=(
                "Desactivar alarma diaria"
                if self.alarma_anio_2000.activa
                else "Activar alarma diaria"
            ),
            on_click=self._alternar_alarma_anio_2000,
        )
        configuracion = AppConfigService.leer_json(AppPaths.CONFIG_APP, {})
        configuracion = configuracion if isinstance(configuracion, dict) else {}
        if not configuracion.get(CLAVE_SONIDO_RELOJ_VERSION):
            configuracion[CLAVE_SONIDO_RELOJ] = True
            configuracion[CLAVE_SONIDO_RELOJ_VERSION] = True
            AppConfigService.guardar_json(AppPaths.CONFIG_APP, configuracion)
        self.sonido_reloj_activo = bool(
            configuracion.get(CLAVE_SONIDO_RELOJ, True)
        )
        self._audio_reloj = None
        self._audio_reloj_cargado = False
        self.boton_sonido_reloj = ft.IconButton(
            icon=(
                ft.Icons.VOLUME_UP
                if self.sonido_reloj_activo
                else ft.Icons.VOLUME_OFF
            ),
            icon_color=ft.Colors.TERTIARY,
            tooltip=(
                "Desactivar tic-tac"
                if self.sonido_reloj_activo
                else "Activar tic-tac"
            ),
            on_click=self._alternar_sonido_reloj,
        )
        self.reloj_fecha = ft.Container()
        self.reloj_hora = ft.Container()
        self.consulta_input = ft.TextField(
            label="Fecha",
            hint_text="DD-MM-AAAA",
            value=datetime.now().strftime("%d-%m-%Y"),
            keyboard_type=ft.KeyboardType.DATETIME,
            on_submit=self.calcular_consulta,
            on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
        )
        self.consulta_operacion = ft.SegmentedButton(
            selected=["convertir"],
            show_selected_icon=True,
            segments=[
                ft.Segment(
                    value="convertir",
                    icon=ft.Icons.SWAP_HORIZ,
                    label="Convertir fecha",
                ),
                ft.Segment(
                    value="contar",
                    icon=ft.Icons.CALENDAR_VIEW_DAY,
                    label="Contar días",
                ),
            ],
            on_change=self._cambiar_operacion_consulta,
        )
        self.consulta_calendario = ft.SegmentedButton(
            selected=["biblico"],
            show_selected_icon=False,
            segments=[
                ft.Segment(
                    value="biblico",
                    icon=ft.Icons.AUTO_STORIES,
                    label="Bíblico",
                ),
                ft.Segment(
                    value="gregoriano",
                    icon=ft.Icons.CALENDAR_MONTH,
                    label="Gregoriano",
                ),
            ],
            on_change=self._cambiar_tipo_consulta,
        )
        self.consulta_dias_input = ft.TextField(
            label="Cantidad de días",
            hint_text="Ej.: 10",
            value="0",
            width=150,
            keyboard_type=ft.KeyboardType.NUMBER,
            on_submit=self.calcular_consulta,
            on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
        )
        self.consulta_direccion = ft.SegmentedButton(
            selected=["adelante"],
            show_selected_icon=False,
            segments=[
                ft.Segment(value="atras", label="Hacia atrás"),
                ft.Segment(value="adelante", label="Hacia adelante"),
            ],
        )
        self.consulta_desplazamiento = ft.Row(
            wrap=True,
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[self.consulta_dias_input, self.consulta_direccion],
        )
        self.consulta_calendario_destino = ft.Dropdown(
            label="Calendario de destino",
            value="gregoriano",
            options=[
                ft.dropdown.Option("gregoriano", "Gregoriano"),
                ft.dropdown.Option("maya", "Maya · Cuenta Larga GMT"),
                ft.dropdown.Option("egipcio", "Egipcio civil · era Nabonassar"),
                ft.dropdown.Option("lunar", "Lunar · Hijri tabular civil"),
                ft.dropdown.Option("israelita", "Israelita · hebreo fijo"),
                ft.dropdown.Option("sumerio", "Sumerio · Nippur (reconstrucción)") ,
                ft.dropdown.Option("babilonico", "Babilónico · ciclo metónico proléptico"),
                ft.dropdown.Option("romano", "Romano · Kalendas, Nonas e Idus"),
                ft.dropdown.Option("juliano", "Juliano · proléptico"),
                ft.dropdown.Option("helenico", "Helénico ático · ciclo metónico proléptico"),
            ],
        )
        self.consulta_alcance = ft.SegmentedButton(
            selected=["exacta"],
            show_selected_icon=False,
            segments=[
                ft.Segment(value="exacta", label="Fecha exacta"),
                ft.Segment(value="edades", label="Tres edades"),
            ],
        )
        self.consulta_era = ft.SegmentedButton(
            selected=["DC"],
            show_selected_icon=False,
            segments=[
                ft.Segment(
                    value="DC",
                    label="DC",
                    tooltip="Después de Cristo",
                ),
                ft.Segment(
                    value="AC",
                    label="AC",
                    tooltip="Antes de Cristo",
                ),
            ],
        )
        self.consulta_opciones_biblicas = ft.Container(visible=False)
        self.consulta_opciones_gregorianas = ft.Column(
            tight=True,
            visible=False,
            spacing=10,
            controls=[
                ft.Text(
                    "Era",
                    size=12,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    weight=ft.FontWeight.BOLD,
                ),
                self.consulta_era,
                ft.Text(
                    "Resultado bíblico",
                    size=12,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    weight=ft.FontWeight.BOLD,
                ),
                self.consulta_alcance,
            ],
        )
        self.consulta_resultado = ft.Text(
            "",
            selectable=True,
            color=ft.Colors.ON_SURFACE,
        )
        self.consulta_resultado_panel = ft.Container(
            visible=False,
            padding=ft.Padding(left=2, top=8, right=2, bottom=2),
            content=self.consulta_resultado,
        )
        self.consulta_destino_panel = ft.Container()
        self.consulta_conteo_panel = ft.Container(visible=False)
        self.acciones_consulta = ft.Row(
            visible=False,
            controls=[
                ft.IconButton(
                    icon=ft.Icons.CONTENT_COPY,
                    tooltip="Copiar resultado",
                    on_click=lambda e: copiar_al_portapapeles(
                        self.page, self.consulta_resultado.value
                    ),
                ),
            ],
        )
        self.biblica_anio_input = ft.TextField(
            label="Año bíblico",
            value=str(BASE_ANIO),
            width=150,
            keyboard_type=ft.KeyboardType.NUMBER,
            on_submit=self.calcular_fecha_gregoriana,
            on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
        )
        self.biblica_mes_input = ft.TextField(
            label="Mes (1-12)",
            value="1",
            width=130,
            keyboard_type=ft.KeyboardType.NUMBER,
            on_submit=self.calcular_fecha_gregoriana,
            on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
        )
        self.biblica_dia_input = ft.TextField(
            label="Día (1-30)",
            value="1",
            width=130,
            keyboard_type=ft.KeyboardType.NUMBER,
            on_submit=self.calcular_fecha_gregoriana,
            on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
        )
        self.biblica_resultado = ft.Text(
            "",
            selectable=True,
            color=ft.Colors.ON_SURFACE,
        )
        self.biblica_resultado_panel = ft.Container(
            visible=False,
            padding=14,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1, PERLA_BORDE),
            border_radius=16,
            content=self.biblica_resultado,
        )
        self.acciones_biblica = ft.Row(
            visible=False,
            controls=[
                ft.IconButton(
                    icon=ft.Icons.CONTENT_COPY,
                    tooltip="Copiar resultado",
                    on_click=lambda e: copiar_al_portapapeles(
                        self.page, self.biblica_resultado.value
                    ),
                ),
            ],
        )

    def _on_resize(self, e):
        ancho = getattr(e, "width", None)
        alto = getattr(e, "height", None)
        if ancho:
            self._ancho_ultimo_resize = float(ancho)
        if alto:
            self._alto_ultimo_resize = float(alto)
        if callable(self._ajustar_dialogo_activo):
            self._ajustar_dialogo_activo(
                self._ancho_ultimo_resize,
                self._alto_ultimo_resize,
            )
        self.router.refrescar()

    def _crear_almanaque(
        self,
        es_movil,
        anio=None,
        contenedor=None,
        modo="biblico",
        mes_seleccionado=None,
        al_seleccionar_mes=None,
    ):
        """Crea las tarjetas de meses o los días del mes seleccionado."""
        es_gregoriano = modo == "gregoriano"
        anio = (
            self._anio_almanaque_gregoriano if es_gregoriano else self._anio_almanaque
        ) if anio is None else anio
        contenedor = contenedor or ft.Column(spacing=10)
        contenedor.controls.clear()
        nombres = (
            MESES_GREGORIANOS
            if es_gregoriano
            else tuple(MESES_360)
        )
        colores = (
            ("#EAF7EE", "#B9E4C7", "#176B3A", "#2E9D5B")
            if es_gregoriano
            else ("#FFF2D5", "#E8B86B", "#7A3E22", "#D46B28")
        )

        if mes_seleccionado is None:
            columnas = 2 if es_movil else 4
            ancho = 136 if es_movil else 146
            tarjetas = []
            for indice, nombre in enumerate(nombres, start=1):
                tarjeta = ft.Container(
                    width=ancho,
                    height=82 if es_movil else 92,
                    padding=10,
                    alignment=ft.Alignment(0, 0),
                    border_radius=15,
                    bgcolor=colores[0],
                    border=ft.Border.all(1.5, colores[1]),
                    content=ft.Column(
                        tight=True,
                        spacing=5,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(
                                ft.Icons.CALENDAR_MONTH_OUTLINED,
                                color=colores[3],
                                size=22,
                            ),
                            ft.Text(
                                nombre,
                                color=colores[2],
                                weight=ft.FontWeight.BOLD,
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                    ),
                )
                tarjetas.append(
                    ft.GestureDetector(
                        mouse_cursor=ft.MouseCursor.CLICK,
                        tooltip=f"Abrir {nombre}",
                        on_tap=(
                            lambda ev, numero=indice: al_seleccionar_mes(numero)
                            if callable(al_seleccionar_mes)
                            else None
                        ),
                        content=tarjeta,
                    )
                )
            for inicio in range(0, len(tarjetas), columnas):
                contenedor.controls.append(
                    ft.Row(
                        wrap=False,
                        spacing=8,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=tarjetas[inicio:inicio + columnas],
                    )
                )
            return contenedor

        nombre_mes = nombres[mes_seleccionado - 1]
        cantidad_dias = (
            calendar.monthrange(anio, mes_seleccionado)[1]
            if es_gregoriano
            else 30
        )
        dias = []
        for dia in range(1, cantidad_dias + 1):
            if es_gregoriano:
                fecha_civil = datetime(anio, mes_seleccionado, dia)
                fecha_extendida = fecha_extendida_desde_datetime(fecha_civil)
                fecha_hebraica = convertir_fecha_israelita(fecha_extendida)
                fiestas = fiestas_judias_principales(fecha_extendida)
                fecha_biblica = calcular_calendario_360(
                    fecha_civil, base_real=self.base_real
                )
                equivalencia = (
                    f"Día bíblico: {fecha_biblica['dia_mes']} de "
                    f"{MESES_360[fecha_biblica['mes_numero'] - 1]} de "
                    f"{fecha_biblica['anio']}\n"
                    f"Calendario hebreo: {fecha_hebraica['dia']} de "
                    f"{fecha_hebraica['nombre_mes']} de {fecha_hebraica['anio']} AM"
                )
                if fiestas:
                    equivalencia = f"{', '.join(fiestas)}\n{equivalencia}"
                fondo = "#218B50" if fiestas else colores[0]
                texto = ft.Colors.WHITE if fiestas else colores[2]
                borde = "#126A39" if fiestas else colores[1]
            else:
                fecha_gregoriana = fecha_gregoriana_desde_biblica(
                    anio, mes_seleccionado, dia
                )
                equivalencia = (
                    "Calendario gregoriano: "
                    f"{formatear_fecha_real(fecha_gregoriana)}"
                )
                es_hoy = (
                    anio == self.datos_actuales["anio"]
                    and mes_seleccionado == self.datos_actuales["mes_numero"]
                    and dia == self.datos_actuales["dia_mes"]
                )
                fondo = DORADO if es_hoy else colores[0]
                texto = MARRON_RELOJ if es_hoy else colores[2]
                borde = DORADO if es_hoy else colores[1]

            dias.append(
                ft.GestureDetector(
                    mouse_cursor=ft.MouseCursor.CLICK,
                    tooltip=equivalencia,
                    content=ft.Container(
                        width=48 if es_movil else 58,
                        height=48 if es_movil else 58,
                        alignment=ft.Alignment(0, 0),
                        border_radius=11,
                        bgcolor=fondo,
                        border=ft.Border.all(1.3, borde),
                        content=ft.Text(
                            str(dia),
                            color=texto,
                            size=14 if es_movil else 16,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ),
                )
            )
        contenedor.controls.extend(
            [
                ft.Text(
                    nombre_mes,
                    size=20,
                    color=colores[2],
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Row(
                    wrap=True,
                    spacing=7,
                    run_spacing=7,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=dias,
                ),
            ]
        )
        return contenedor

    def _ancho_pantalla_actual(self):
        anchos = []
        if self._ancho_ultimo_resize:
            anchos.append(self._ancho_ultimo_resize)
        for origen in (self.page, getattr(self.page, "window", None)):
            ancho = getattr(origen, "width", None) if origen is not None else None
            if ancho:
                anchos.append(ancho)
        return min(anchos) if anchos else self.responsive.width()

    def _ancho_dialogo_almanaque(self, es_movil):
        ancho = self._ancho_pantalla_actual()
        if es_movil:
            return max(230, min(520, ancho - 28))
        return max(560, min(760, ancho - 120))

    def _alto_dialogo_almanaque(self, es_movil):
        alto = getattr(self.page, "height", None)
        if alto is None and hasattr(self.page, "window"):
            alto = getattr(self.page.window, "height", None)
        alto = alto or 720
        if es_movil:
            return max(360, min(520, alto - 190))
        return max(460, min(590, alto - 170))




    def _puede(self, capacidad):
        comprobar = getattr(self.router, "tiene_capacidad", None)
        return bool(comprobar(capacidad)) if callable(comprobar) else True

    def _guardar_sonido_reloj(self):
        configuracion = AppConfigService.leer_json(AppPaths.CONFIG_APP, {})
        configuracion = configuracion if isinstance(configuracion, dict) else {}
        configuracion[CLAVE_SONIDO_RELOJ] = self.sonido_reloj_activo
        AppConfigService.guardar_json(AppPaths.CONFIG_APP, configuracion)

    def _alternar_alarma_anio_2000(self, e=None):
        activa = not self.alarma_anio_2000.activa
        self.alarma_anio_2000.activa = activa
        self.boton_alarma_anio_2000.icon = ft.Icons.ALARM_ON if activa else ft.Icons.ALARM_OFF
        self.boton_alarma_anio_2000.tooltip = (
            "Desactivar alarma diaria" if activa else "Activar alarma diaria"
        )
        try:
            self.boton_alarma_anio_2000.update()
            self.page.run_task(self.alarma_anio_2000.establecer_activa, activa)
        except (RuntimeError, AssertionError, AttributeError):
            pass

    def _actualizar_boton_sonido_reloj(self):
        self.boton_sonido_reloj.icon = (
            ft.Icons.VOLUME_UP
            if self.sonido_reloj_activo
            else ft.Icons.VOLUME_OFF
        )
        self.boton_sonido_reloj.tooltip = (
            "Desactivar tic-tac"
            if self.sonido_reloj_activo
            else "Activar tic-tac"
        )
        try:
            self.boton_sonido_reloj.update()
        except (RuntimeError, AssertionError, AttributeError):
            pass

    def _preparar_sonido_reloj(self):
        if self._audio_reloj is not None:
            return

        async def al_cargar(e=None):
            self._audio_reloj_cargado = True
            await self._aplicar_estado_sonido_reloj()

        self._audio_reloj = fa.Audio(
            src=(AppPaths.ASSETS / "reloj_tic_tac_loop.wav").read_bytes(),
            autoplay=False,
            volume=0.52,
            release_mode=fa.ReleaseMode.LOOP,
            on_loaded=al_cargar,
        )
        self.page.services.append(self._audio_reloj)
        try:
            self.page.update()
        except (RuntimeError, AssertionError, AttributeError):
            pass

    async def _aplicar_estado_sonido_reloj(self):
        if self._audio_reloj is None or not self._audio_reloj_cargado:
            return
        try:
            if self.sonido_reloj_activo and self.router.activo == "tiempo":
                await self._audio_reloj.play(position=0)
            else:
                await self._audio_reloj.pause()
        except Exception:
            pass

    def _alternar_sonido_reloj(self, e=None):
        self.sonido_reloj_activo = not self.sonido_reloj_activo
        self._guardar_sonido_reloj()
        self._actualizar_boton_sonido_reloj()
        self._preparar_sonido_reloj()
        try:
            self.page.run_task(self._aplicar_estado_sonido_reloj)
        except (RuntimeError, AssertionError, AttributeError):
            pass

    def on_enter(self):
        if self._audio_reloj is not None:
            try:
                self.page.run_task(self._aplicar_estado_sonido_reloj)
            except (RuntimeError, AssertionError, AttributeError):
                pass

    def on_leave(self):
        if self._audio_reloj is None:
            return
        try:
            self.page.run_task(self._pausar_sonido_reloj)
        except (RuntimeError, AssertionError, AttributeError):
            pass

    async def _pausar_sonido_reloj(self):
        if self._audio_reloj is None or not self._audio_reloj_cargado:
            return
        try:
            await self._audio_reloj.pause()
        except Exception:
            pass

    def _grupo_tarjetas_reloj(self, controles, etiqueta, es_movil):
        return ft.Column(
            tight=True,
            spacing=5,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(
                    tight=True,
                    spacing=3 if es_movil else 4,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=controles,
                ),
                ft.Text(
                    etiqueta,
                    size=9 if es_movil else 11,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    weight=ft.FontWeight.BOLD,
                ),
            ],
        )

    def _configurar_relojes(self, es_movil, bajo=False):
        datos = self.datos_actuales
        muy_estrecho = es_movil and self._ancho_pantalla_actual() < 300
        if muy_estrecho:
            ancho_digito, alto_tarjeta, tamano_digito = 22, 42, 22
            ancho_mes, tamano_mes = 48, 18
        elif es_movil:
            ancho_digito, alto_tarjeta, tamano_digito = 28, 46, 26
            ancho_mes, tamano_mes = 62, 22
        elif bajo:
            ancho_digito, alto_tarjeta, tamano_digito = 40, 60, 36
            ancho_mes, tamano_mes = 86, 28
        else:
            ancho_digito, alto_tarjeta, tamano_digito = 48, 72, 44
            ancho_mes, tamano_mes = 100, 34

        self._tarjetas_reloj = {}

        def tarjeta(clave, valor, ancho=None, tamano=None, resolver=None):
            control = TarjetaReloj(
                valor,
                ancho or ancho_digito,
                alto_tarjeta,
                tamano or tamano_digito,
                resolver or (lambda texto: COLORES_DIGITOS.get(texto[-1:], BLANCO)),
            )
            self._tarjetas_reloj[clave] = control
            control.establecer(valor)
            return control.control

        dia = f"{datos['dia_mes']:02d}"
        anio = f"{datos['anio']:04d}"
        hora = f"{datos['hora']:02d}"
        minuto = f"{datos['minuto']:02d}"
        segundo = f"{datos['segundo']:02d}"
        mes = datos["mes"][:3].upper()

        grupo_dia = self._grupo_tarjetas_reloj(
            [tarjeta(f"dia_{indice}", valor) for indice, valor in enumerate(dia)],
            "DÍA",
            es_movil,
        )
        grupo_mes = self._grupo_tarjetas_reloj(
            [
                tarjeta(
                    "mes",
                    mes,
                    ancho=ancho_mes,
                    tamano=tamano_mes,
                    resolver=lambda texto: DORADO,
                )
            ],
            "MES",
            es_movil,
        )
        grupo_anio = self._grupo_tarjetas_reloj(
            [tarjeta(f"anio_{indice}", valor) for indice, valor in enumerate(anio)],
            "AÑO",
            es_movil,
        )
        grupo_hora = self._grupo_tarjetas_reloj(
            [tarjeta(f"hora_{indice}", valor) for indice, valor in enumerate(hora)],
            "HORA",
            es_movil,
        )
        grupo_minuto = self._grupo_tarjetas_reloj(
            [tarjeta(f"minuto_{indice}", valor) for indice, valor in enumerate(minuto)],
            "MINUTO",
            es_movil,
        )
        grupo_segundo = self._grupo_tarjetas_reloj(
            [tarjeta(f"segundo_{indice}", valor) for indice, valor in enumerate(segundo)],
            "SEGUNDO",
            es_movil,
        )
        separador_tiempo = lambda: ft.Container(
            height=alto_tarjeta,
            alignment=ft.Alignment(0, 0),
            content=ft.Text(
                ":",
                size=24 if es_movil else 34,
                color=ft.Colors.TERTIARY,
                weight=ft.FontWeight.BOLD,
            ),
        )

        def panel_reloj(titulo, icono, grupos, accion=None):
            return ft.Container(
                padding=8 if muy_estrecho else (10 if es_movil else 14),
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border=ft.Border.all(1.5, DORADO),
                border_radius=16,
                content=ft.Column(
                    tight=True,
                    spacing=9 if es_movil else 12,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Row(
                            tight=True,
                            spacing=6,
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=[
                                ft.Icon(icono, size=16 if es_movil else 18, color=DORADO),
                                ft.Text(
                                    titulo,
                                    size=11 if es_movil else 13,
                                    color=ft.Colors.ON_SURFACE,
                                    weight=ft.FontWeight.BOLD,
                                ),
                                *([accion] if accion is not None else []),
                            ],
                        ),
                        ft.Row(
                            tight=True,
                            wrap=False,
                            spacing=5 if muy_estrecho else (7 if es_movil else 12),
                            alignment=ft.MainAxisAlignment.CENTER,
                            vertical_alignment=ft.CrossAxisAlignment.START,
                            controls=grupos,
                        ),
                    ],
                ),
            )

        self.reloj_fecha = panel_reloj(
            "FECHA BÍBLICA",
            ft.Icons.CALENDAR_MONTH,
            [grupo_dia, grupo_mes, grupo_anio],
        )
        self.reloj_hora = panel_reloj(
            "HORA BÍBLICA",
            ft.Icons.SCHEDULE,
            [
                grupo_hora,
                separador_tiempo(),
                grupo_minuto,
                separador_tiempo(),
                grupo_segundo,
            ],
            self.boton_sonido_reloj,
        )

    def obtener_vista(self):
        self.page.on_resize = self._on_resize
        es_movil = self._ancho_pantalla_actual() < 700
        alto = (
            self._alto_ultimo_resize
            or getattr(self.page, "height", None)
            or getattr(self.page.window, "height", None)
            or 720
        )
        bajo = alto < 680
        self.datos_actuales = calcular_calendario_360(base_real=self.base_real)
        self._configurar_relojes(es_movil, bajo)
        self._preparar_sonido_reloj()
        self._iniciar_timer()
        herramientas = self._herramientas_reloj(es_movil)
        panel_reloj = self._panel_reloj(es_movil)
        cuentas = self._panel_cuentas_dias(es_movil)
        if es_movil:
            # Una sola superficie desplazable evita que un panel expandido
            # absorba el alto disponible y oculte los contadores inferiores.
            contenido = ft.ListView(
                expand=True,
                spacing=8,
                padding=0,
                controls=[herramientas, panel_reloj, cuentas],
            )
        else:
            contenido = ft.Column(
                expand=True,
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    herramientas,
                    ft.Container(expand=True, content=panel_reloj),
                    cuentas,
                ],
            )

        return ft.Container(
            expand=True,
            bgcolor=ft.Colors.TRANSPARENT,
            padding=ft.Padding(left=4 if es_movil else 6, top=4 if es_movil else 6, right=4 if es_movil else 6, bottom=4),
            content=contenido,
        )

    def _panel_reloj(self, es_movil):
        if es_movil:
            contenido = ft.Column(
                tight=True,
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[self.reloj_fecha, self.reloj_hora],
            )
        else:
            contenido = ft.Row(
                wrap=True,
                spacing=14,
                run_spacing=12,
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[self.reloj_fecha, self.reloj_hora],
            )
        return ft.Container(
            expand=False if es_movil else True,
            bgcolor=ft.Colors.TRANSPARENT,
            padding=0,
            alignment=ft.Alignment(0, 0),
            content=contenido,
        )

    def _boton_herramienta_reloj(self, texto, icono, on_click, es_movil):
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            tooltip=texto,
            on_tap=on_click,
            content=ft.Container(
                width=132 if es_movil else 158,
                height=78 if es_movil else 88,
                padding=8,
                alignment=ft.Alignment(0, 0),
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border=ft.Border.all(1.5, DORADO),
                border_radius=14,
                content=ft.Column(
                    tight=True,
                    spacing=6,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(icono, size=25 if es_movil else 28, color=ft.Colors.TERTIARY),
                        ft.Text(
                            texto,
                            size=11 if es_movil else 12,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.ON_SURFACE,
                            text_align=ft.TextAlign.CENTER,
                            max_lines=2,
                        ),
                    ],
                ),
            ),
        )

    def _tarjeta_cuenta_dias(self, titulo, fecha, icono, es_movil, accion=None):
        diferencia = (
            self.alarma_anio_2000.dias_restantes()
            if fecha.date() == FECHA_ANIO_2000.date()
            else (fecha.date() - datetime.now().date()).days
        )
        if diferencia > 0:
            estado = "días restantes"
            cantidad = diferencia
        elif diferencia < 0:
            estado = "días transcurridos"
            cantidad = abs(diferencia)
        else:
            estado = "es hoy"
            cantidad = 0
        return ft.Container(
            expand=not es_movil,
            height=126,
            padding=12,
            alignment=ft.Alignment(0, 0),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1.5, DORADO),
            border_radius=14,
            content=ft.Column(
                tight=True,
                spacing=5,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        tight=True,
                        spacing=6,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(icono, color=ft.Colors.TERTIARY, size=20),
                            ft.Text(
                                titulo,
                                expand=es_movil,
                                size=12 if es_movil else 14,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_SURFACE,
                                text_align=ft.TextAlign.CENTER,
                                max_lines=2 if es_movil else 1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            *([accion] if accion is not None else []),
                        ],
                    ),
                    ft.Text(
                        f"{cantidad:,}".replace(",", "."),
                        size=28 if es_movil else 34,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.TERTIARY,
                    ),
                    ft.Text(
                        estado,
                        size=11,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )

    def _panel_cuentas_dias(self, es_movil):
        tarjetas = [
            self._tarjeta_cuenta_dias(
                "Año 2000 bíblico · fecha estimada cercana al 11/04/2029",
                FECHA_ANIO_2000,
                ft.Icons.EVENT,
                es_movil,
                self.boton_alarma_anio_2000,
            ),
            self._tarjeta_cuenta_dias(
                "Apofis · 13/04/2029",
                FECHA_APOPHIS,
                ft.Icons.TRACK_CHANGES,
                es_movil,
            ),
        ]
        if es_movil:
            return ft.Column(
                tight=True,
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=tarjetas,
            )
        return ft.Row(
            spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=tarjetas,
        )

    def _herramientas_reloj(self, es_movil):
        botones = [
            self._boton_herramienta_reloj(
                "Almanaque",
                ft.Icons.CALENDAR_MONTH,
                self.abrir_almanaque,
                es_movil,
            ),
            self._boton_herramienta_reloj(
                "Apofis",
                ft.Icons.TRACK_CHANGES,
                self.abrir_linea_apofis,
                es_movil,
            ),
        ]
        if self._puede("tiempo_consultar"):
            botones.append(
                self._boton_herramienta_reloj(
                    "Consultas",
                    ft.Icons.DATE_RANGE,
                    self.abrir_consultas,
                    es_movil,
                )
            )
        if es_movil:
            return ft.Container(
                padding=ft.Padding(8, 8, 8, 8),
                border_radius=12,
                bgcolor=ft.Colors.TRANSPARENT,
                content=ft.Row(
                    wrap=True,
                    spacing=6,
                    run_spacing=6,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=botones,
                ),
            )
        return ft.Container(
            padding=ft.Padding(10, 8, 10, 8),
            border_radius=14,
            bgcolor=ft.Colors.TRANSPARENT,
            content=ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
                controls=botones,
            )
        )

    def abrir_consultas(self, e=None):
        self._consulta_historica_activa = True
        es_movil = self._ancho_pantalla_actual() < 700
        ancho = self._ancho_dialogo_fecha(es_movil)
        ventana = getattr(self.page, "window", None)
        alto_pantalla = (
            getattr(self.page, "height", None)
            or getattr(ventana, "height", None)
            or 720
        )
        alto = max(380, min(560, alto_pantalla - 120))
        panel = self._panel_consulta(es_movil)

        def cerrar(ev=None):
            cerrar_dialogo(self.page, dialog)

        dialog = ft.AlertDialog(
            modal=False,
            title=ft.Text(
                "Consultas",
                color=ft.Colors.ON_SURFACE,
                weight=ft.FontWeight.BOLD,
            ),
            content=ft.Container(
                width=ancho,
                height=alto,
                content=panel,
            ),
            actions=[ft.TextButton("Cerrar", on_click=cerrar)],
            actions_alignment=ft.MainAxisAlignment.END,
            inset_padding=ft.Padding(
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
            ),
        )
        mostrar_dialogo(self.page, dialog)
    def _tarjeta_paso_consulta(self, numero, titulo, contenido):
        return ft.Container(
            padding=12,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1, PERLA_BORDE),
            border_radius=14,
            content=ft.Column(
                tight=True,
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(
                                width=28,
                                height=28,
                                alignment=ft.Alignment(0, 0),
                                bgcolor=MARRON_RELOJ_MEDIO,
                                border_radius=14,
                                content=ft.Text(
                                    str(numero),
                                    color=BLANCO,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ),
                            ft.Text(
                                titulo,
                                expand=True,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_SURFACE,
                            ),
                        ],
                    ),
                    contenido,
                ],
            ),
        )

    def _panel_consulta(self, es_movil):
        self._actualizar_resultado_consulta_visible()
        self.consulta_destino_panel.content = self._tarjeta_paso_consulta(
            4,
            "Calendario de destino",
            self.consulta_calendario_destino,
        )
        self.consulta_conteo_panel.content = self._tarjeta_paso_consulta(
            4,
            "Cantidad y dirección",
            self.consulta_desplazamiento,
        )
        contenido = ft.Column(
            scroll=ft.ScrollMode.AUTO,
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            "Conversión de fecha",
                            size=18 if es_movil else 20,
                            color=ft.Colors.ON_SURFACE,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.TODAY,
                            tooltip="Usar hoy",
                            on_click=lambda e: self.usar_ahora(),
                        ),
                    ],
                ),
                self._tarjeta_paso_consulta(
                    1,
                    "Seleccionar operación",
                    self.consulta_operacion,
                ),
                self._tarjeta_paso_consulta(
                    2,
                    "Calendario de inicio",
                    self.consulta_calendario,
                ),
                self._tarjeta_paso_consulta(
                    3,
                    "Ingresar fecha",
                    ft.Column(
                        tight=True,
                        spacing=10,
                        controls=[
                            self.consulta_input,
                            self.consulta_opciones_biblicas,
                            self.consulta_opciones_gregorianas,
                        ],
                    ),
                ),
                self.consulta_destino_panel,
                self.consulta_conteo_panel,
                ft.Text(
                    "Se usan variantes de cálculo documentadas. El calendario Hijri tabular puede diferir de la observación lunar local.",
                    size=11,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                ft.Row(
                    spacing=8,
                    alignment=ft.MainAxisAlignment.START,
                    controls=[
                        ft.ElevatedButton(
                            "Consultar",
                            icon=ft.Icons.SEARCH,
                            bgcolor=MARRON_RELOJ_MEDIO,
                            color=BLANCO,
                            on_click=self.calcular_consulta,
                        ),
                    ],
                ),
                self.consulta_resultado_panel,
                self.acciones_consulta,
            ],
        )
        self._cambiar_operacion_consulta(actualizar=False)
        return panel_moderno(
            contenido, padding=14 if es_movil else 18, expand=True,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        )

    def _ancho_dialogo_fecha(self, es_movil):
        margen = 28 if es_movil else 120
        return min(620, max(220, self._ancho_pantalla_actual() - margen))



    def _actualizar_resultado_consulta_visible(self):
        visible = bool((self.consulta_resultado.value or "").strip())
        self.consulta_resultado_panel.visible = visible
        self.acciones_consulta.visible = visible

    def _actualizar_resultado_biblico_visible(self):
        visible = bool((self.biblica_resultado.value or "").strip())
        self.biblica_resultado_panel.visible = visible
        self.acciones_biblica.visible = visible

    def _valor_segmentado(self, control, predeterminado):
        seleccion = getattr(control, "selected", None) or []
        return seleccion[0] if seleccion else predeterminado

    def _cambiar_operacion_consulta(self, e=None, actualizar=True):
        convertir = self._valor_segmentado(
            self.consulta_operacion, "convertir"
        ) == "convertir"
        self.consulta_destino_panel.visible = convertir
        self.consulta_conteo_panel.visible = not convertir
        self.consulta_resultado.value = ""
        self._actualizar_resultado_consulta_visible()
        if actualizar:
            try:
                self.page.update()
            except (RuntimeError, AssertionError):
                pass

    def _cambiar_tipo_consulta(self, e=None):
        es_biblico = (
            self._valor_segmentado(self.consulta_calendario, "biblico")
            == "biblico"
        )
        self.consulta_opciones_biblicas.visible = False
        self.consulta_opciones_gregorianas.visible = not es_biblico
        self.consulta_input.label = "Fecha bíblica" if es_biblico else "Fecha gregoriana"
        self.consulta_input.hint_text = (
            "DD-MM-AAAA · días 1-30"
            if es_biblico
            else "DD-MM-AAAA"
        )
        destino_equivalente = "gregoriano" if es_biblico else "biblico"
        opciones_destino = [
            ft.dropdown.Option(destino_equivalente, "Gregoriano" if es_biblico else "Bíblico"),
            ft.dropdown.Option("maya", "Maya · Cuenta Larga GMT"),
            ft.dropdown.Option("egipcio", "Egipcio civil · era Nabonassar"),
            ft.dropdown.Option("lunar", "Lunar · Hijri tabular civil"),
            ft.dropdown.Option("israelita", "Israelita · hebreo fijo"),
            ft.dropdown.Option("sumerio", "Sumerio · Nippur (reconstrucción)"),
            ft.dropdown.Option("babilonico", "Babilónico · ciclo metónico proléptico"),
            ft.dropdown.Option("romano", "Romano · Kalendas, Nonas e Idus"),
            ft.dropdown.Option("juliano", "Juliano · proléptico"),
            ft.dropdown.Option("helenico", "Helénico ático · ciclo metónico proléptico"),
        ]
        if self.consulta_calendario_destino.value not in {
            destino_equivalente, "maya", "egipcio", "lunar", "israelita",
            "sumerio", "babilonico", "romano", "juliano", "helenico"
        }:
            self.consulta_calendario_destino.value = destino_equivalente
        self.consulta_calendario_destino.options = opciones_destino
        self.consulta_resultado.value = ""
        self._actualizar_resultado_consulta_visible()
        try:
            self.page.update()
        except (RuntimeError, AssertionError):
            pass

    def _partes_fecha_consulta(self):
        valor = (self.consulta_input.value or "").strip()
        partes = valor.split("-")
        if len(partes) != 3:
            raise ValueError("Use el formato DD-MM-AAAA.")
        try:
            dia, mes, anio = [int(parte) for parte in partes]
        except ValueError as error:
            raise ValueError("Use el formato DD-MM-AAAA.") from error
        if anio <= 0:
            raise ValueError("El año debe ser mayor a 0.")
        return dia, mes, anio


    def _texto_fecha_biblica(self, anio, mes, dia):
        return f"{dia:02d}-{mes:02d}-{anio:04d} ({MESES_360[mes - 1]})"

    def _avisar_conversion(self):
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text("Conversión realizada correctamente"),
            duration=1800,
            behavior=ft.SnackBarBehavior.FLOATING,
        )
        self.page.snack_bar.open = True

    def _actualizar_textos(self):
        self.datos_actuales = calcular_calendario_360(base_real=self.base_real)
        datos = self.datos_actuales
        valores = {
            "mes": datos["mes"][:3].upper(),
        }
        for prefijo, valor in (
            ("dia", f"{datos['dia_mes']:02d}"),
            ("anio", f"{datos['anio']:04d}"),
            ("hora", f"{datos['hora']:02d}"),
            ("minuto", f"{datos['minuto']:02d}"),
            ("segundo", f"{datos['segundo']:02d}"),
        ):
            for indice, caracter in enumerate(valor):
                valores[f"{prefijo}_{indice}"] = caracter

        cambiadas = []
        for clave, valor in valores.items():
            tarjeta = self._tarjetas_reloj.get(clave)
            if tarjeta is None:
                continue
            if tarjeta.establecer(valor):
                cambiadas.append(tarjeta)
        return cambiadas

    def _iniciar_timer(self):
        if self._timer_activo:
            return
        self._timer_activo = True
        if hasattr(self.page, "run_task"):
            self.page.run_task(self._ciclo_reloj)

    def _anexar_conversion_destino(self, fecha, resultado):
        if not self._consulta_historica_activa:
            return resultado
        if self._valor_segmentado(self.consulta_operacion, "convertir") != "convertir":
            return resultado
        destino = self.consulta_calendario_destino.value or "gregoriano"
        nombres = {
            "gregoriano": "Calendario gregoriano",
            "biblico": "Calendario bíblico",
            "maya": "Calendario maya (Long Count GMT)",
            "egipcio": "Calendario egipcio civil (era Nabonassar)",
            "lunar": "Calendario lunar Hijri tabular civil",
            "israelita": "Calendario israelita hebreo fijo",
            "sumerio": "Calendario sumerio de Nippur (reconstrucción)",
            "babilonico": "Calendario babilónico (ciclo metónico proléptico)",
            "romano": "Calendario romano (Kalendas, Nonas e Idus)",
            "juliano": "Calendario juliano proléptico",
            "helenico": "Calendario helénico ático (ciclo metónico proléptico)",
        }
        if destino == "gregoriano":
            conversion = formatear_fecha_real(fecha)
        elif destino == "biblico":
            datos = self.datos_consulta
            conversion = self._texto_fecha_biblica(
                datos["anio"], datos["mes_numero"], datos["dia_mes"]
            )
        else:
            conversion = convertir_calendario_historico(fecha, destino)
        return f"{resultado}\n\n{nombres[destino]}:\n{conversion}"

    def _refrescar_tarjetas_reloj(self, tarjetas):
        controles = [tarjeta.control for tarjeta in tarjetas]
        if controles:
            self.page.update(*controles)

    async def _ciclo_reloj(self):
        while self.router.activo == "tiempo":
            cambiadas = self._actualizar_textos()
            if cambiadas:
                try:
                    self._refrescar_tarjetas_reloj(cambiadas)
                except (RuntimeError, AssertionError):
                    self._timer_activo = False
                    return
            espera = max(0.05, 1 - (datetime.now().microsecond / 1_000_000))
            await asyncio.sleep(espera)
        self._timer_activo = False

    def calcular_consulta(self, e=None):
        if not self._puede("tiempo_consultar"):
            return
        if e is not None:
            ocultar_teclado(self.page, e.control)
        try:
            dia, mes, anio = self._partes_fecha_consulta()
            operacion = self._valor_segmentado(self.consulta_operacion, "convertir")
            try:
                cantidad_dias = (
                    int((self.consulta_dias_input.value or "0").strip())
                    if operacion == "contar"
                    else 0
                )
            except ValueError as error:
                raise ValueError("Ingrese una cantidad entera de días para contar.") from error
            if cantidad_dias < 0:
                raise ValueError("La cantidad de días debe ser 0 o mayor; elija la dirección aparte.")
            direccion = self._valor_segmentado(self.consulta_direccion, "adelante")
            desplazamiento = cantidad_dias if direccion == "adelante" else -cantidad_dias
            calendario = self._valor_segmentado(
                self.consulta_calendario, "biblico"
            )
            if calendario == "biblico":
                if mes < 1 or mes > 12 or dia < 1 or dia > 30:
                    raise ValueError(
                        "La fecha bíblica admite meses del 1 al 12 y días del 1 al 30."
                    )
                if anio > BASE_ANIO:
                    raise ValueError(
                        f"El calendario bíblico admite años del 1 al {BASE_ANIO}."
                    )
                fecha_exacta = fecha_gregoriana_desde_biblica(anio, mes, dia)
                if desplazamiento:
                    indice = ((anio - BASE_ANIO) * 360) + ((mes - 1) * 30) + dia - 1 + desplazamiento
                    anio = BASE_ANIO + indice // 360
                    resto = indice % 360
                    mes = resto // 30 + 1
                    dia = resto % 30 + 1
                    if anio < 1 or anio > BASE_ANIO:
                        raise ValueError(f"La fecha desplazada queda fuera del rango bíblico (1 a {BASE_ANIO}).")
                    fecha_exacta = fecha_gregoriana_desde_biblica(anio, mes, dia)
                self.datos_consulta = calcular_calendario_360(
                    fecha_exacta,
                    base_real=self.base_real,
                )
                self.consulta_resultado.value = (
                    f"Fecha bíblica {'resultante' if operacion == 'contar' else 'de inicio'}: "
                    f"{self._texto_fecha_biblica(anio, mes, dia)}"
                )
                self.consulta_resultado.value = self._anexar_conversion_destino(
                    fecha_exacta, self.consulta_resultado.value
                )
            else:
                era = self._valor_segmentado(self.consulta_era, "DC")
                fecha = parsear_fecha_consulta(
                    f"{dia:02d}/{mes:02d}/{anio}",
                    era,
                )
                if desplazamiento:
                    base = fecha.anio_astronomico
                    dias_civiles = (base, fecha.mes, fecha.dia)
                    anio_astro, mes, dia = _civil_desde_dias(
                        _dias_desde_civil(*dias_civiles) + desplazamiento
                    )
                    era = "DC" if anio_astro >= 1 else "AC"
                    anio = anio_astro if era == "DC" else 1 - anio_astro
                    fecha = parsear_fecha_consulta(f"{dia:02d}/{mes:02d}/{anio}", era)
                self.datos_consulta = calcular_calendario_360(
                    fecha,
                    base_real=self.base_real,
                )
                datos = self.datos_consulta
                fecha_dia = fecha.dia
                fecha_mes = fecha.mes
                fecha_anio = fecha.anio
                fecha_era = fecha.era
                alcance = self._valor_segmentado(
                    self.consulta_alcance, "exacta"
                )
                if operacion == "contar":
                    alcance = "exacta"
                if alcance == "edades":
                    posicion = ((datos["anio"] - 1) % 2000) + 1
                    edades = (
                        ("Edad del Caos", posicion),
                        ("Edad de las Arenas", posicion + 2000),
                        ("Edad de las Estrellas", posicion + 4000),
                    )
                    lineas = [f"Posición dentro del período: {posicion}/2000"]
                    for nombre, anio_edad in edades:
                        lineas.append(
                            f"{nombre}: "
                            f"{self._texto_fecha_biblica(anio_edad, datos['mes_numero'], datos['dia_mes'])}"
                        )
                    self.consulta_resultado.value = "\n".join(lineas)
                else:
                    self.consulta_resultado.value = (
                        f"Fecha gregoriana {'resultante' if operacion == 'contar' else 'de inicio'}: "
                        f"{fecha_dia:02d}-{fecha_mes:02d}-{fecha_anio:04d} {fecha_era}"
                    )
                self.consulta_resultado.value = self._anexar_conversion_destino(
                    fecha, self.consulta_resultado.value
                )
        except ValueError as error:
            self.datos_consulta = None
            self.consulta_resultado.value = str(error)
            self._actualizar_resultado_consulta_visible()
            self.page.update()
            return
        self._actualizar_resultado_consulta_visible()
        self._avisar_conversion()
        self.page.update()

    def usar_ahora(self):
        self.consulta_input.value = datetime.now().strftime("%d-%m-%Y")
        self.consulta_calendario.selected = ["gregoriano"]
        self.consulta_era.selected = ["DC"]
        self.consulta_dias_input.value = "0"
        self.consulta_operacion.selected = ["convertir"]
        self._cambiar_tipo_consulta()
        self.calcular_consulta()

    def calcular_fecha_gregoriana(self, e=None):
        """Convierte directamente una fecha biblica de 360 dias a gregoriana."""
        if not self._puede("tiempo_consultar"):
            return
        if e is not None:
            ocultar_teclado(self.page, e.control)
        try:
            anio = int((self.biblica_anio_input.value or "").strip())
            mes = int((self.biblica_mes_input.value or "").strip())
            dia = int((self.biblica_dia_input.value or "").strip())
            fecha = fecha_gregoriana_desde_biblica(anio, mes, dia)
            self.biblica_resultado.value = (
                f"Fecha gregoriana equivalente: {formatear_fecha_real(fecha)}\n"
                f"Referencia: Año {BASE_ANIO}, mes 1, día 1 = "
                "11/04/2029 00:00:00 DC."
            )
        except ValueError:
            self.biblica_resultado.value = (
                "Ingresá valores numéricos válidos. El mes debe estar entre 1 y 12 "
                "y el día entre 1 y 30."
            )
        self._actualizar_resultado_biblico_visible()
        self._avisar_conversion()
        self.page.update()


    def _posicion_linea_tiempo(self, valor, minimo, maximo, ancho, margen=36):
        if maximo <= minimo:
            return margen
        progreso = (valor - minimo) / (maximo - minimo)
        progreso = max(0, min(1, progreso))
        return margen + progreso * max(1, ancho - (margen * 2))

    def _anio_biblico_decimal(self, datos):
        return datos["anio"] + ((datos["dia_anio"] - 1) / 360)




    def _control_linea_tiempo(self, izquierda, arriba, ancho, color, alto=6):
        return ft.Container(
            left=izquierda,
            top=arriba,
            width=max(2, ancho),
            height=alto,
            bgcolor=color,
            border_radius=3,
        )

    def _texto_linea_tiempo(self, texto, izquierda, arriba, color, tamano=13, ancho=None, peso=None):
        return ft.Container(
            left=izquierda,
            top=arriba,
            width=ancho,
            content=ft.Text(
                texto,
                size=tamano,
                color=color,
                weight=peso or ft.FontWeight.BOLD,
                text_align=ft.TextAlign.CENTER,
            ),
        )

    def _marca_linea_tiempo(
        self,
        x,
        y,
        color,
        etiqueta=None,
        arriba=True,
        ancho_etiqueta=84,
        tamano_etiqueta=13,
    ):
        controles = [
            ft.Container(
                left=x - 1.5,
                top=y - 12,
                width=3,
                height=27,
                bgcolor=color,
                border_radius=2,
            )
        ]
        if etiqueta:
            controles.append(
                self._texto_linea_tiempo(
                    etiqueta,
                    max(0, x - (ancho_etiqueta / 2)),
                    y - (42 if arriba else -19),
                    color,
                    tamano_etiqueta,
                    ancho_etiqueta,
                )
            )
        return controles

    def _dibujito_apophis_linea_tiempo(self, x, y, ancho=58, alto=54):
        return ft.Container(
            left=x - (ancho / 2),
            top=y,
            width=ancho,
            height=alto,
            tooltip="Apophis · 13/04/2029",
            content=ft.Image(
                src="apophis.png",
                width=ancho,
                height=alto,
                fit=ft.BoxFit.CONTAIN,
            ),
        )

    def _dias_hasta_texto(self, destino, texto):
        if not isinstance(destino, datetime):
            anio = destino.anio if destino.era == "DC" else 1 - destino.anio
            ordinal = _dias_desde_civil(anio, destino.mes, destino.dia)
            hoy = datetime.now().date()
            dias = ordinal - _dias_desde_civil(hoy.year, hoy.month, hoy.day)
        else:
            dias = (destino.date() - datetime.now().date()).days
        if dias >= 0:
            return f"Faltan {dias} días {texto}"
        return f"Pasaron {abs(dias)} días {texto}"



    def _tarjeta_fecha_linea_tiempo(self, x, y, ancho, fecha_real, datos, color):
        ancho_tarjeta = min(176, max(132, ancho * 0.24))
        izquierda = max(10, min(ancho - ancho_tarjeta - 10, x - (ancho_tarjeta / 2)))
        return ft.Container(
            left=izquierda,
            top=y,
            width=ancho_tarjeta,
            padding=ft.Padding(8, 6, 8, 6),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.55, color)),
            border_radius=8,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=8,
                color=ft.Colors.with_opacity(0.10, ft.Colors.BLACK),
                offset=ft.Offset(0, 2),
            ),
            content=ft.Column(
                spacing=1,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(
                        f"Año bíblico {datos['anio']}\n"
                        f"{datos['mes']} · día {datos['dia_mes']} "
                        f"(mes {datos['mes_numero']})",
                        size=10,
                        color=color,
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )

    def _texto_edad_linea_tiempo(self, texto, izquierda, ancho, color, activo):
        return ft.Container(
            left=izquierda,
            top=18,
            width=ancho,
            padding=ft.Padding(3, 2, 3, 2),
            border_radius=4,
            bgcolor=ft.Colors.with_opacity(0.11 if activo else 0.045, color),
            content=ft.Text(
                texto,
                size=9,
                color=color,
                weight=ft.FontWeight.BOLD,
                text_align=ft.TextAlign.CENTER,
            ),
        )

    def _crear_grafico_linea_tiempo(
        self,
        modo,
        fecha_real,
        datos,
        ancho,
        es_movil,
        al_elegir_edad=None,
        al_mover_fecha=None,
        al_ir_anio_redondo=None,
    ):
        alto = 390 if es_movil else 340
        margen = 16 if es_movil else 30
        izquierda = margen
        derecha = ancho - margen
        ancho_linea = max(1, derecha - izquierda)
        x_6000_visual = derecha - (18 if es_movil else 32)
        ancho_biblico = x_6000_visual + margen if modo == "actual" else ancho
        ancho_marca = 32 if es_movil else 72
        tamano_marca = 9 if es_movil else 11
        eras = {
            "caos": ("EDAD DEL CAOS", 1, 2000, LINEA_TIEMPO_MARRON),
            "arenas": ("EDAD DE LAS ARENAS", 2001, 4000, LINEA_TIEMPO_ROJO),
            "estrellas": ("EDAD DE LAS ESTRELLAS", 4001, BASE_ANIO, LINEA_TIEMPO_AMARILLO),
        }
        inicio, fin = 1, BASE_ANIO
        color_activo = LINEA_TIEMPO_ROJO
        if modo in eras:
            _, inicio, fin, color_activo = eras[modo]

        y_linea = 118 if es_movil else 160
        y_real = y_linea + 84
        ancho_fecha_real = min(188, ancho_linea)
        x_actual = self._posicion_linea_tiempo(
            self._anio_biblico_decimal(datos),
            inicio,
            fin,
            ancho_biblico if modo == "actual" else ancho,
            margen,
        )
        controles = [
            ft.Container(
                left=0,
                top=0,
                width=ancho,
                height=alto,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border_radius=8,
                border=ft.Border.all(1, PERLA_BORDE),
            )
        ]

        if modo == "actual":
            for clave, (titulo, edad_inicio, edad_fin, color) in eras.items():
                x_inicio = self._posicion_linea_tiempo(edad_inicio, 1, BASE_ANIO, ancho_biblico, margen)
                x_fin = self._posicion_linea_tiempo(edad_fin, 1, BASE_ANIO, ancho_biblico, margen)
                controles.append(
                    self._texto_edad_linea_tiempo(
                        titulo,
                        x_inicio,
                        max(50, x_fin - x_inicio),
                        color,
                        False,
                    )
                )
                controles.append(
                    self._control_linea_tiempo(x_inicio, y_linea, max(2, x_fin - x_inicio), color, 3)
                )
                controles.extend(
                    self._marca_linea_tiempo(
                        x_inicio,
                        y_linea,
                        color,
                        str(edad_inicio),
                        False,
                        ancho_marca,
                        tamano_marca,
                    )
                )
            controles.extend(
                [
                    *self._marca_linea_tiempo(
                        x_6000_visual,
                        y_linea,
                        LINEA_TIEMPO_AMARILLO,
                        str(BASE_ANIO),
                        False,
                        ancho_marca,
                        tamano_marca,
                    ),
                ]
            )
            if not es_movil:
                paneles_izquierda = x_actual > derecha - 320
                panel_dias_6000_x = izquierda if paneles_izquierda else max(izquierda, derecha - 272)
                controles.extend(
                    [
                        ft.Container(
                            left=panel_dias_6000_x,
                            top=52,
                            width=242,
                            padding=ft.Padding(10, 7, 10, 7),
                            border=ft.Border.all(1, ft.Colors.with_opacity(0.75, LINEA_TIEMPO_MARRON)),
                            border_radius=6,
                            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                            content=ft.Text(
                                self._dias_hasta_texto(datetime(2029, 4, 11), "para el año 6000 bíblico"),
                                size=11,
                                color=LINEA_TIEMPO_MARRON,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ),
                    ]
                )
                panel_apophis_x = max(izquierda, derecha - 272) if paneles_izquierda else izquierda
                controles.append(
                    ft.Container(
                        left=panel_apophis_x,
                        top=52,
                        width=242,
                        padding=ft.Padding(10, 7, 10, 7),
                        border=ft.Border.all(1, ft.Colors.with_opacity(0.75, LINEA_TIEMPO_VIOLETA)),
                        border_radius=6,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                        content=ft.Text(
                            self._dias_hasta_texto(FECHA_APOPHIS, "para Apophis"),
                            size=11,
                            color=LINEA_TIEMPO_VIOLETA,
                            weight=ft.FontWeight.BOLD,
                        ),
                    )
                )
            else:
                controles.extend(
                    [
                        ft.Container(
                            left=izquierda,
                            top=290,
                            width=ancho_linea,
                            padding=ft.Padding(8, 5, 8, 5),
                            border=ft.Border.all(1, ft.Colors.with_opacity(0.75, LINEA_TIEMPO_MARRON)),
                            border_radius=6,
                            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                            content=ft.Text(
                                self._dias_hasta_texto(datetime(2029, 4, 11), "para el año 6000 bíblico"),
                                size=10,
                                color=LINEA_TIEMPO_MARRON,
                                weight=ft.FontWeight.BOLD,
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ),
                        ft.Container(
                            left=izquierda,
                            top=338,
                            width=ancho_linea,
                            padding=ft.Padding(8, 5, 8, 5),
                            border=ft.Border.all(1, ft.Colors.with_opacity(0.75, LINEA_TIEMPO_VIOLETA)),
                            border_radius=6,
                            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                            content=ft.Text(
                                self._dias_hasta_texto(FECHA_APOPHIS, "para Apophis"),
                                size=10,
                                color=LINEA_TIEMPO_VIOLETA,
                                weight=ft.FontWeight.BOLD,
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ),
                    ]
                )
        else:
            titulo, _, _, color = eras[modo]
            if modo == "estrellas":
                controles.append(
                    ft.Container(
                        left=izquierda,
                        top=290 if es_movil else 275,
                        width=ancho_linea,
                        padding=ft.Padding(8, 5, 8, 5),
                        border=ft.Border.all(1, ft.Colors.with_opacity(0.75, LINEA_TIEMPO_AMARILLO)),
                        border_radius=6,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                        content=ft.Text(
                            self._dias_hasta_texto(datetime(2029, 4, 11), "para completar el año bíblico 6000"),
                            size=10 if es_movil else 11,
                            color=LINEA_TIEMPO_AMARILLO,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    )
                )
            if not es_movil:
                controles.append(
                    ft.GestureDetector(
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap=lambda ev: al_elegir_edad("actual") if callable(al_elegir_edad) else None,
                        left=izquierda,
                        top=18,
                        content=ft.Container(
                            padding=ft.Padding(5, 3, 5, 3),
                            border_radius=6,
                            bgcolor=ft.Colors.with_opacity(0.07, ft.Colors.ON_SURFACE_VARIANT),
                            content=ft.Row(
                                tight=True,
                                spacing=3,
                                controls=[
                                    ft.Icon(ft.Icons.ARROW_BACK, size=14, color=ft.Colors.ON_SURFACE_VARIANT),
                                    ft.Text("Todas las edades", size=10, color=ft.Colors.ON_SURFACE_VARIANT),
                                ],
                            ),
                        ),
                    )
                )
                controles.append(
                    self._texto_linea_tiempo(
                        titulo,
                        ancho * 0.28,
                        24,
                        color,
                        14,
                        ancho * 0.44,
                    )
                )
            controles.extend(
                [
                    self._control_linea_tiempo(izquierda, y_linea, ancho_linea, color, 3),
                    *self._marca_linea_tiempo(izquierda, y_linea, color, str(inicio), False, ancho_marca, tamano_marca),
                    *self._marca_linea_tiempo(derecha, y_linea, color, str(fin), False, ancho_marca, tamano_marca),
                ]
            )

        tarjeta_fecha = self._tarjeta_fecha_linea_tiempo(
            x_actual,
            40 if es_movil else 72,
            ancho,
            fecha_real,
            datos,
            color_activo,
        )
        flecha_biblica = ft.Icon(
            ft.Icons.ARROW_DROP_DOWN,
            color=color_activo,
            size=30,
            left=x_actual - 15,
            top=y_linea - 32,
        )
        marca_biblica = ft.Container(
            left=x_actual - 1,
            top=y_linea - 8,
            width=2,
            height=20,
            bgcolor=color_activo,
            border_radius=1,
        )
        flecha_gregoriana = ft.Icon(
            ft.Icons.ARROW_DROP_UP,
            color=LINEA_TIEMPO_VERDE,
            size=34,
            left=x_actual - 17,
            top=y_real + 2,
        )
        fecha_gregoriana_texto = self._texto_linea_tiempo(
            formatear_fecha_real(fecha_real),
            max(
                izquierda,
                min(derecha - ancho_fecha_real, x_actual - (ancho_fecha_real / 2)),
            ),
            y_real + 38,
            ft.Colors.ON_SURFACE_VARIANT,
            9 if es_movil else 10,
            ancho_fecha_real,
            ft.FontWeight.W_500,
        )
        controles.extend(
            [
                tarjeta_fecha,
                flecha_biblica,
                marca_biblica,
                self._control_linea_tiempo(
                    izquierda,
                    y_real,
                    ancho_linea,
                    LINEA_TIEMPO_VERDE,
                    3,
                ),
                flecha_gregoriana,
                fecha_gregoriana_texto,
                self._texto_linea_tiempo(
                    "Calendario gregoriano",
                    izquierda,
                    y_real + 57,
                    LINEA_TIEMPO_VERDE,
                    10,
                    ancho_linea,
                    ft.FontWeight.W_500,
                ),
            ]
        )

        def actualizar_indicadores(fecha_nueva, datos_nuevos):
            x_nuevo = self._posicion_linea_tiempo(
                self._anio_biblico_decimal(datos_nuevos),
                inicio,
                fin,
                ancho_biblico if modo == "actual" else ancho,
                margen,
            )
            tarjeta_fecha.left = max(
                10,
                min(
                    ancho - tarjeta_fecha.width - 10,
                    x_nuevo - (tarjeta_fecha.width / 2),
                ),
            )
            tarjeta_fecha.content.controls[0].value = (
                f"Año bíblico {datos_nuevos['anio']}\n"
                f"{datos_nuevos['mes']} · día {datos_nuevos['dia_mes']} "
                f"(mes {datos_nuevos['mes_numero']})"
            )
            flecha_biblica.left = x_nuevo - 15
            marca_biblica.left = x_nuevo - 1
            flecha_gregoriana.left = x_nuevo - 17
            fecha_gregoriana_texto.left = max(
                izquierda,
                min(
                    derecha - ancho_fecha_real,
                    x_nuevo - (ancho_fecha_real / 2),
                ),
            )
            fecha_gregoriana_texto.content.value = formatear_fecha_real(fecha_nueva)
            try:
                lienzo.update()
            except RuntimeError:
                pass

        def mover_desde_evento(ev, permitir_accesos_directos=False):
            posicion = getattr(ev, "local_position", None)
            x = getattr(posicion, "x", None)
            y = getattr(posicion, "y", None)
            if x is None:
                x = getattr(ev, "local_x", None)
            if y is None:
                y = getattr(ev, "local_y", None)
            if x is None:
                return
            if permitir_accesos_directos and modo == "actual" and y is not None and 12 <= y <= 66:
                progreso = max(0, min(1, (float(x) - margen) / ancho_linea))
                for clave, (_, edad_inicio, edad_fin, _) in eras.items():
                    if edad_inicio <= 1 + ((BASE_ANIO - 1) * progreso) <= edad_fin:
                        if callable(al_elegir_edad):
                            al_elegir_edad(clave)
                        return
            if permitir_accesos_directos and modo == "actual" and y is not None and y_linea - 56 <= y <= y_linea + 72:
                for anio_redondo in (1, 2000, 4000, BASE_ANIO):
                    x_redondo = self._posicion_linea_tiempo(
                        anio_redondo,
                        1,
                        BASE_ANIO,
                        ancho_biblico,
                        margen,
                    )
                    if abs(float(x) - x_redondo) <= (18 if es_movil else 24):
                        if callable(al_ir_anio_redondo):
                            al_ir_anio_redondo(anio_redondo)
                        return
            if callable(al_mover_fecha):
                resultado = al_mover_fecha(
                    x,
                    inicio,
                    fin,
                    margen,
                    ancho_biblico if modo == "actual" else ancho,
                )
                if resultado:
                    actualizar_indicadores(*resultado)

        def mover_al_tocar(ev):
            cambiar_cursor(ft.MouseCursor.CLICK)
            mover_desde_evento(ev, permitir_accesos_directos=True)

        def iniciar_arrastre(ev):
            cambiar_cursor(ft.MouseCursor.GRABBING)
            mover_desde_evento(ev, permitir_accesos_directos=False)

        def continuar_arrastre(ev):
            cambiar_cursor(ft.MouseCursor.GRABBING)
            mover_desde_evento(ev, permitir_accesos_directos=False)

        def finalizar_arrastre(ev=None):
            cambiar_cursor(ft.MouseCursor.GRAB)

        def cambiar_cursor(cursor):
            if detector.mouse_cursor == cursor:
                return
            detector.mouse_cursor = cursor
            try:
                detector.update()
            except RuntimeError:
                pass

        lienzo = ft.Container(
            width=ancho,
            height=alto,
            content=ft.Stack(width=ancho, height=alto, controls=controles),
        )
        detector = ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.GRAB,
            drag_interval=20,
            on_tap=mover_al_tocar,
            on_tap_move=iniciar_arrastre,
            on_double_tap_down=mover_al_tocar,
            on_tap_cancel=finalizar_arrastre,
            on_pan_down=iniciar_arrastre,
            on_pan_start=iniciar_arrastre,
            on_pan_update=continuar_arrastre,
            on_pan_end=finalizar_arrastre,
            on_pan_cancel=finalizar_arrastre,
            on_exit=finalizar_arrastre,
            width=ancho,
            height=alto,
            content=lienzo,
        )
        return detector


    def _crear_grafico_apofis(
        self,
        fecha_real,
        datos,
        ancho,
        es_movil,
        al_mover_fecha=None,
    ):
        alto = 300 if es_movil else 280
        margen = 30 if es_movil else 30
        izquierda = margen
        derecha = ancho - margen
        ancho_linea = max(1, derecha - izquierda)
        y_linea = 176 if es_movil else 164
        total_segundos = max(
            1,
            (FECHA_APOPHIS - FECHA_INICIO_APOPHIS).total_seconds(),
        )

        def posicion_fecha(fecha):
            progreso = (
                (fecha - FECHA_INICIO_APOPHIS).total_seconds() / total_segundos
            )
            progreso = max(0, min(1, progreso))
            return izquierda + (progreso * ancho_linea)

        x_actual = posicion_fecha(fecha_real)
        ancho_tarjeta = (
            min(184, max(132, ancho * 0.46))
            if es_movil
            else min(210, max(146, ancho * 0.48))
        )
        margen_tarjeta = 24 if es_movil else 8

        def texto_fecha_tarjeta(fecha):
            if es_movil:
                return fecha.strftime("%d/%m/%Y %H:%M")
            return formatear_fecha_real(fecha)

        tarjeta_fecha_real = ft.Text(
            texto_fecha_tarjeta(fecha_real),
            size=10 if es_movil else 11,
            color=ft.Colors.ON_SURFACE,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )
        tarjeta_fecha_biblica = ft.Text(
            f"Año bíblico {datos['anio']} · {datos['mes_numero']}/{datos['dia_mes']}",
            size=9 if es_movil else 10,
            color=LINEA_TIEMPO_VIOLETA,
            text_align=ft.TextAlign.CENTER,
        )
        tarjeta = ft.Container(
            left=max(
                margen_tarjeta,
                min(
                    ancho - ancho_tarjeta - margen_tarjeta,
                    x_actual - (ancho_tarjeta / 2),
                ),
            ),
            top=52 if es_movil else 48,
            width=ancho_tarjeta,
            padding=ft.Padding(8, 6, 8, 6),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(
                1,
                ft.Colors.with_opacity(0.60, LINEA_TIEMPO_VIOLETA),
            ),
            border_radius=6,
            content=ft.Column(
                spacing=1,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[tarjeta_fecha_real, tarjeta_fecha_biblica],
            ),
        )
        progreso_linea = self._control_linea_tiempo(
            izquierda,
            y_linea,
            max(2, x_actual - izquierda),
            LINEA_TIEMPO_VIOLETA,
            3,
        )
        ancho_icono = 44 if es_movil else 58
        alto_icono = 42 if es_movil else 54
        margen_icono = 12 if es_movil else 8
        centro_icono = max(
            margen_icono + (ancho_icono / 2),
            min(ancho - margen_icono - (ancho_icono / 2), x_actual),
        )
        icono_apofis = self._dibujito_apophis_linea_tiempo(
            centro_icono,
            y_linea - (50 if es_movil else 57),
            ancho_icono,
            alto_icono,
        )
        marca_actual = ft.Container(
            left=x_actual - 1.5,
            top=y_linea - 8,
            width=3,
            height=18,
            bgcolor=LINEA_TIEMPO_VIOLETA,
            border_radius=2,
        )
        datos_inicio = calcular_calendario_360(
            FECHA_INICIO_APOPHIS,
            base_real=self.base_real,
        )
        datos_fin = calcular_calendario_360(
            FECHA_APOPHIS,
            base_real=self.base_real,
        )
        ancho_extremo = ancho_linea / 2
        controles = [
            ft.Container(
                left=0,
                top=0,
                width=ancho,
                height=alto,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border=ft.Border.all(1, PERLA_BORDE),
                border_radius=8,
            ),
            self._texto_linea_tiempo(
                "TRAYECTO DE APOFIS",
                izquierda,
                18,
                LINEA_TIEMPO_VIOLETA,
                10 if es_movil else 12,
                ancho_linea,
            ),
            tarjeta,
            self._control_linea_tiempo(
                izquierda,
                y_linea,
                ancho_linea,
                ft.Colors.with_opacity(0.22, LINEA_TIEMPO_VIOLETA),
                3,
            ),
            progreso_linea,
            ft.Container(
                left=izquierda - 1.5,
                top=y_linea - 8,
                width=3,
                height=18,
                bgcolor=LINEA_TIEMPO_MARRON,
                border_radius=2,
            ),
            ft.Container(
                left=derecha - 1.5,
                top=y_linea - 8,
                width=3,
                height=18,
                bgcolor=LINEA_TIEMPO_VIOLETA,
                border_radius=2,
            ),
            icono_apofis,
            marca_actual,
            self._texto_linea_tiempo(
                "19/06/2004\n"
                f"Año {datos_inicio['anio']} · {datos_inicio['mes_numero']}/{datos_inicio['dia_mes']}",
                izquierda,
                y_linea + 18,
                LINEA_TIEMPO_MARRON,
                8 if es_movil else 9,
                ancho_extremo,
                ft.FontWeight.W_500,
            ),
            self._texto_linea_tiempo(
                "13/04/2029\n"
                f"Año {datos_fin['anio']} · {datos_fin['mes_numero']}/{datos_fin['dia_mes']}",
                izquierda + ancho_extremo,
                y_linea + 18,
                LINEA_TIEMPO_VIOLETA,
                8 if es_movil else 9,
                ancho_extremo,
                ft.FontWeight.W_500,
            ),
            self._texto_linea_tiempo(
                "Dos días después del inicio del año bíblico 6000",
                izquierda,
                y_linea + (82 if es_movil else 68),
                ft.Colors.ON_SURFACE_VARIANT,
                8 if es_movil else 9,
                ancho_linea,
                ft.FontWeight.W_500,
            ),
        ]

        def actualizar_indicador(fecha_nueva, datos_nuevos):
            x_nuevo = posicion_fecha(fecha_nueva)
            progreso_linea.width = max(2, x_nuevo - izquierda)
            marca_actual.left = x_nuevo - 1.5
            icono_apofis.left = max(
                margen_icono,
                min(
                    ancho - icono_apofis.width - margen_icono,
                    x_nuevo - (icono_apofis.width / 2),
                ),
            )
            tarjeta.left = max(
                margen_tarjeta,
                min(
                    ancho - ancho_tarjeta - margen_tarjeta,
                    x_nuevo - (ancho_tarjeta / 2),
                ),
            )
            tarjeta_fecha_real.value = texto_fecha_tarjeta(fecha_nueva)
            tarjeta_fecha_biblica.value = (
                f"Año bíblico {datos_nuevos['anio']} · "
                f"{datos_nuevos['mes_numero']}/{datos_nuevos['dia_mes']}"
            )
            try:
                lienzo.update()
            except RuntimeError:
                pass

        def mover_desde_evento(ev):
            posicion = getattr(ev, "local_position", None)
            x = getattr(posicion, "x", None)
            if x is None:
                x = getattr(ev, "local_x", None)
            if x is None or not callable(al_mover_fecha):
                return
            resultado = al_mover_fecha(
                max(izquierda, min(derecha, float(x))),
                izquierda,
                derecha,
            )
            if resultado:
                actualizar_indicador(*resultado)

        def mover_al_tocar(ev):
            cambiar_cursor(ft.MouseCursor.CLICK)
            mover_desde_evento(ev)

        def iniciar_arrastre(ev):
            cambiar_cursor(ft.MouseCursor.GRABBING)
            mover_desde_evento(ev)

        def continuar_arrastre(ev):
            cambiar_cursor(ft.MouseCursor.GRABBING)
            mover_desde_evento(ev)

        def finalizar_arrastre(ev=None):
            cambiar_cursor(ft.MouseCursor.GRAB)

        def cambiar_cursor(cursor):
            if detector.mouse_cursor == cursor:
                return
            detector.mouse_cursor = cursor
            try:
                detector.update()
            except RuntimeError:
                pass

        lienzo = ft.Container(
            width=ancho,
            height=alto,
            content=ft.Stack(width=ancho, height=alto, controls=controles),
        )
        detector = ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.GRAB,
            drag_interval=20,
            on_tap=mover_al_tocar,
            on_tap_move=iniciar_arrastre,
            on_tap_cancel=finalizar_arrastre,
            on_pan_down=iniciar_arrastre,
            on_pan_start=iniciar_arrastre,
            on_pan_update=continuar_arrastre,
            on_pan_end=finalizar_arrastre,
            on_pan_cancel=finalizar_arrastre,
            on_exit=finalizar_arrastre,
            width=ancho,
            height=alto,
            content=lienzo,
        )
        return detector

    def abrir_lineas_tiempo(self, e=None):
        def calcular_dimensiones(ancho_pantalla, alto_pantalla=None):
            movil = ancho_pantalla < 700
            disponible = ancho_pantalla - (16 if movil else 60)
            ancho_dialogo_local = max(
                190 if movil else 560,
                min(1040, disponible),
            )
            ancho_carril_local = max(
                170 if movil else 520,
                ancho_dialogo_local - (20 if movil else 28),
            )
            ancho_grafico_local = ancho_carril_local
            alto_base = 460 if movil else 420
            alto_dialogo_local = (
                max(300, min(alto_base, alto_pantalla - 150))
                if alto_pantalla
                else alto_base
            )
            return (
                movil,
                ancho_dialogo_local,
                ancho_carril_local,
                ancho_grafico_local,
                alto_dialogo_local,
            )

        alto_pantalla = self._alto_ultimo_resize or getattr(self.page, "height", None)
        es_movil, ancho_dialogo, ancho_carril, ancho, alto = calcular_dimensiones(
            self._ancho_pantalla_actual(),
            alto_pantalla,
        )
        fecha_estado = {"valor": datetime.now().replace(microsecond=0)}
        edades_orden = ("caos", "arenas", "estrellas")
        edades_datos = {
            "caos": ("Edad del Caos", "1-2000", LINEA_TIEMPO_MARRON),
            "arenas": ("Edad de las Arenas", "2001-4000", LINEA_TIEMPO_ROJO),
            "estrellas": ("Edad de las Estrellas", "4001-6000", LINEA_TIEMPO_AMARILLO),
        }

        def edad_de_anio(anio):
            if anio <= 2000:
                return "caos"
            if anio <= 4000:
                return "arenas"
            return "estrellas"

        datos_iniciales = calcular_calendario_360(
            fecha_estado["valor"], base_real=self.base_real
        )
        modo_estado = {
            "valor": edad_de_anio(datos_iniciales["anio"]) if es_movil else "actual"
        }
        grafico = ft.Container(width=ancho)
        carril = ft.Row(
            width=ancho_carril,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[grafico],
        )
        edad_etiqueta = ft.Text(
            "",
            size=12,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )
        edad_anterior = ft.IconButton(
            icon=ft.Icons.CHEVRON_LEFT,
            tooltip="Edad anterior",
        )
        edad_siguiente = ft.IconButton(
            icon=ft.Icons.CHEVRON_RIGHT,
            tooltip="Edad siguiente",
        )
        navegador_edades = ft.Container(
            visible=es_movil,
            width=ancho_carril,
            padding=ft.Padding(4, 2, 4, 2),
            border=ft.Border.all(1, PERLA_BORDE),
            border_radius=8,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    edad_anterior,
                    ft.Container(expand=True, alignment=ft.Alignment(0, 0), content=edad_etiqueta),
                    edad_siguiente,
                ],
            ),
        )

        def mover_a_posicion(x, inicio, fin, margen, ancho_grafico):
            ancho_util = max(1, ancho_grafico - (margen * 2))
            progreso = max(0, min(1, (float(x) - margen) / ancho_util))
            dias = int(round((fin - inicio) * 360 * progreso))
            anio = min(fin, inicio + (dias // 360))
            dia_anio = (dias % 360) + 1
            mes = ((dia_anio - 1) // 30) + 1
            dia = ((dia_anio - 1) % 30) + 1
            nueva_fecha = fecha_gregoriana_desde_biblica(anio, mes, dia)
            if formatear_fecha_real(nueva_fecha) == formatear_fecha_real(fecha_estado["valor"]):
                return
            fecha_estado["valor"] = nueva_fecha
            datos_nuevos = calcular_calendario_360(
                nueva_fecha,
                base_real=self.base_real,
            )
            return nueva_fecha, datos_nuevos

        def refrescar_navegador(actualizar=False):
            modo = modo_estado["valor"]
            if modo not in edades_orden:
                datos = calcular_calendario_360(
                    fecha_estado["valor"], base_real=self.base_real
                )
                modo = edad_de_anio(datos["anio"])
            indice = edades_orden.index(modo)
            titulo, rango, color = edades_datos[modo]
            edad_etiqueta.value = f"{titulo}\n{rango}"
            edad_etiqueta.color = color
            edad_anterior.disabled = indice == 0
            edad_siguiente.disabled = indice == len(edades_orden) - 1
            if actualizar:
                try:
                    navegador_edades.update()
                except (RuntimeError, AssertionError):
                    pass

        def elegir_edad(modo):
            rangos = {
                "caos": (1, 2000),
                "arenas": (2001, 4000),
                "estrellas": (4001, BASE_ANIO),
            }
            if modo in rangos:
                datos_actuales = calcular_calendario_360(
                    fecha_estado["valor"], base_real=self.base_real
                )
                inicio, fin = rangos[modo]
                if not inicio <= datos_actuales["anio"] <= fin:
                    posicion_periodo = (datos_actuales["anio"] - 1) % 2000
                    anio_equivalente = min(fin, inicio + posicion_periodo)
                    fecha_estado["valor"] = fecha_gregoriana_desde_biblica(
                        anio_equivalente,
                        datos_actuales["mes_numero"],
                        datos_actuales["dia_mes"],
                    )
            modo_estado["valor"] = modo
            refrescar_navegador(actualizar=True)
            renderizar()

        def mover_edad(pasos):
            modo = modo_estado["valor"]
            if modo not in edades_orden:
                datos = calcular_calendario_360(
                    fecha_estado["valor"], base_real=self.base_real
                )
                modo = edad_de_anio(datos["anio"])
            indice = max(
                0,
                min(len(edades_orden) - 1, edades_orden.index(modo) + pasos),
            )
            elegir_edad(edades_orden[indice])

        edad_anterior.on_click = lambda ev: mover_edad(-1)
        edad_siguiente.on_click = lambda ev: mover_edad(1)

        def volver_hoy(ev=None):
            fecha_estado["valor"] = datetime.now().replace(microsecond=0)
            datos_hoy = calcular_calendario_360(
                fecha_estado["valor"], base_real=self.base_real
            )
            modo_estado["valor"] = (
                edad_de_anio(datos_hoy["anio"]) if es_movil else "actual"
            )
            refrescar_navegador(actualizar=True)
            renderizar()

        def ir_a_anio_redondo(anio):
            fecha_estado["valor"] = fecha_gregoriana_desde_biblica(anio, 1, 1)
            modo_estado["valor"] = edad_de_anio(anio) if es_movil else "actual"
            refrescar_navegador(actualizar=True)
            renderizar()

        def renderizar(actualizar=True):
            datos = calcular_calendario_360(fecha_estado["valor"], base_real=self.base_real)
            grafico.content = self._crear_grafico_linea_tiempo(
                modo_estado["valor"],
                fecha_estado["valor"],
                datos,
                ancho,
                es_movil,
                elegir_edad,
                mover_a_posicion,
                ir_a_anio_redondo,
            )
            if actualizar:
                try:
                    grafico.update()
                except RuntimeError:
                    self.page.update()

        refrescar_navegador()
        renderizar(False)

        def cerrar(ev=None):
            if self._ajustar_dialogo_activo is ajustar_dialogo:
                self._ajustar_dialogo_activo = None
            cerrar_dialogo(self.page, dialog)

        dialog = ft.AlertDialog(
            modal=False,
            content_padding=0,
            content=ft.Container(
                width=ancho_dialogo,
                height=alto,
                padding=10 if es_movil else 14,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border_radius=8,
                border=ft.Border.all(1, PERLA_BORDE),
                content=ft.Column(
                    spacing=8,
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.END,
                            spacing=2,
                            controls=[
                                ft.OutlinedButton(
                                    "Hoy",
                                    icon=ft.Icons.TODAY,
                                    icon_color=LINEA_TIEMPO_VERDE,
                                    tooltip="Volver a la fecha actual",
                                    on_click=volver_hoy,
                                ),
                            ],
                        ),
                        navegador_edades,
                        carril,
                    ],
                ),
            ),
            actions=[ft.TextButton("Cerrar", on_click=cerrar)],
            actions_alignment=ft.MainAxisAlignment.END,
            inset_padding=ft.Padding(
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
            ),
        )
        def ajustar_dialogo(ancho_nuevo, alto_nuevo=None):
            nonlocal es_movil, ancho_dialogo, ancho_carril, ancho, alto
            if not ancho_nuevo:
                return
            era_movil = es_movil
            (
                es_movil,
                ancho_dialogo,
                ancho_carril,
                ancho,
                alto,
            ) = calcular_dimensiones(ancho_nuevo, alto_nuevo)
            if es_movil != era_movil:
                datos_visibles = calcular_calendario_360(
                    fecha_estado["valor"], base_real=self.base_real
                )
                modo_estado["valor"] = (
                    edad_de_anio(datos_visibles["anio"])
                    if es_movil
                    else "actual"
                )
            dialog.content.width = ancho_dialogo
            dialog.content.height = alto
            dialog.content.padding = 10 if es_movil else 14
            dialog.inset_padding = ft.Padding(
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
            )
            navegador_edades.visible = es_movil
            navegador_edades.width = ancho_carril
            carril.width = ancho_carril
            grafico.width = ancho
            refrescar_navegador()
            renderizar(False)
            try:
                self.page.update()
            except RuntimeError:
                pass

        self._ajustar_dialogo_activo = ajustar_dialogo
        mostrar_dialogo(self.page, dialog)
    def abrir_linea_apofis(self, e=None):
        def calcular_dimensiones(ancho_pantalla, alto_pantalla=None):
            movil = ancho_pantalla < 700
            disponible = ancho_pantalla - (48 if movil else 60)
            ancho_dialogo_local = max(
                230 if movil else 560,
                min(860, disponible),
            )
            ancho_grafico_local = max(
                210,
                ancho_dialogo_local - (20 if movil else 28),
            )
            alto_base = 440 if movil else 400
            alto_dialogo_local = (
                max(330 if movil else 300, min(alto_base, alto_pantalla - (110 if movil else 150)))
                if alto_pantalla
                else alto_base
            )
            return movil, ancho_dialogo_local, ancho_grafico_local, alto_dialogo_local

        def limitar_fecha(fecha):
            return max(FECHA_INICIO_APOPHIS, min(FECHA_APOPHIS, fecha))

        alto_pantalla = self._alto_ultimo_resize or getattr(self.page, "height", None)
        es_movil, ancho_dialogo, ancho, alto = calcular_dimensiones(
            self._ancho_pantalla_actual(),
            alto_pantalla,
        )
        fecha_estado = {
            "valor": limitar_fecha(datetime.now().replace(microsecond=0))
        }
        grafico = ft.Container(width=ancho)
        carril = ft.Row(
            width=ancho,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[grafico],
        )

        def mover_a_posicion(x, izquierda, derecha):
            ancho_util = max(1, derecha - izquierda)
            progreso = max(0, min(1, (float(x) - izquierda) / ancho_util))
            nueva_fecha = (
                FECHA_INICIO_APOPHIS
                + ((FECHA_APOPHIS - FECHA_INICIO_APOPHIS) * progreso)
            ).replace(microsecond=0)
            if nueva_fecha == fecha_estado["valor"]:
                return
            fecha_estado["valor"] = nueva_fecha
            datos_nuevos = calcular_calendario_360(
                nueva_fecha,
                base_real=self.base_real,
            )
            return nueva_fecha, datos_nuevos

        def renderizar(actualizar=True):
            datos = calcular_calendario_360(
                fecha_estado["valor"],
                base_real=self.base_real,
            )
            grafico.content = self._crear_grafico_apofis(
                fecha_estado["valor"],
                datos,
                ancho,
                es_movil,
                mover_a_posicion,
            )
            if actualizar:
                try:
                    grafico.update()
                except RuntimeError:
                    self.page.update()

        def elegir_fecha(fecha):
            fecha_estado["valor"] = limitar_fecha(fecha)
            renderizar()

        renderizar(False)

        def cerrar(ev=None):
            if self._ajustar_dialogo_activo is ajustar_dialogo:
                self._ajustar_dialogo_activo = None
            cerrar_dialogo(self.page, dialog)

        def abrir_orbita_apophis(ev=None):
            if self._ajustar_dialogo_activo is ajustar_dialogo:
                self._ajustar_dialogo_activo = None
            cerrar_dialogo(self.page, dialog)
            from vistas.orbita_apophis import OrbitaApophisView

            def finalizar_orbita():
                if self._ajustar_dialogo_activo is vista.ajustar_dialogo:
                    self._ajustar_dialogo_activo = None

            vista = OrbitaApophisView(self.page, al_cerrar=finalizar_orbita)
            vista.abrir()
            self._ajustar_dialogo_activo = vista.ajustar_dialogo

        boton_inicio_escritorio = ft.OutlinedButton(
            "Inicio",
            icon=ft.Icons.FIRST_PAGE,
            visible=not es_movil,
            on_click=lambda ev: elegir_fecha(FECHA_INICIO_APOPHIS),
        )
        boton_inicio_movil = ft.IconButton(
            icon=ft.Icons.FIRST_PAGE,
            tooltip="Ir al descubrimiento",
            visible=es_movil,
            on_click=lambda ev: elegir_fecha(FECHA_INICIO_APOPHIS),
        )
        boton_hoy = ft.OutlinedButton(
            "Hoy",
            icon=ft.Icons.TODAY,
            icon_color=LINEA_TIEMPO_VERDE,
            on_click=lambda ev: elegir_fecha(datetime.now().replace(microsecond=0)),
        )
        boton_llegada_movil = ft.IconButton(
            icon=ft.Icons.LAST_PAGE,
            icon_color=LINEA_TIEMPO_VIOLETA,
            tooltip="Ir a la llegada",
            visible=es_movil,
            on_click=lambda ev: elegir_fecha(FECHA_APOPHIS),
        )
        boton_llegada_escritorio = ft.OutlinedButton(
            "Llegada",
            icon=ft.Icons.LAST_PAGE,
            icon_color=LINEA_TIEMPO_VIOLETA,
            visible=not es_movil,
            on_click=lambda ev: elegir_fecha(FECHA_APOPHIS),
        )
        fila_fechas = ft.Row(
            tight=True,
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                boton_inicio_escritorio,
                boton_inicio_movil,
                boton_hoy,
                boton_llegada_movil,
                boton_llegada_escritorio,
            ],
        )
        boton_orbita = ft.FilledButton(
            "Ver órbita 2D de Apophis",
            icon=ft.Icons.PUBLIC,
            bgcolor=LINEA_TIEMPO_VIOLETA,
            color=ft.Colors.WHITE,
            on_click=abrir_orbita_apophis,
        )
        botones_fecha = ft.Row(
            wrap=True,
            spacing=6,
            run_spacing=6,
            alignment=(
                ft.MainAxisAlignment.CENTER
                if es_movil
                else ft.MainAxisAlignment.END
            ),
            controls=[
                fila_fechas,
                boton_orbita,
            ],
        )
        dialog = ft.AlertDialog(
            modal=False,
            content_padding=0,
            content=ft.Container(
                width=ancho_dialogo,
                height=alto,
                padding=10 if es_movil else 14,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border=ft.Border.all(1, PERLA_BORDE),
                border_radius=8,
                content=ft.Column(
                    spacing=8,
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[botones_fecha, carril],
                ),
            ),
            actions=[ft.TextButton("Cerrar", on_click=cerrar)],
            actions_alignment=ft.MainAxisAlignment.END,
            inset_padding=ft.Padding(
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
            ),
        )

        def ajustar_dialogo(ancho_nuevo, alto_nuevo=None):
            nonlocal es_movil, ancho_dialogo, ancho, alto
            if not ancho_nuevo:
                return
            es_movil, ancho_dialogo, ancho, alto = calcular_dimensiones(
                ancho_nuevo,
                alto_nuevo,
            )
            dialog.content.width = ancho_dialogo
            dialog.content.height = alto
            dialog.content.padding = 10 if es_movil else 14
            botones_fecha.alignment = (
                ft.MainAxisAlignment.CENTER
                if es_movil
                else ft.MainAxisAlignment.END
            )
            boton_inicio_escritorio.visible = not es_movil
            boton_inicio_movil.visible = es_movil
            boton_llegada_movil.visible = es_movil
            boton_llegada_escritorio.visible = not es_movil
            dialog.inset_padding = ft.Padding(
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
                8 if es_movil else 24,
            )
            carril.width = ancho
            grafico.width = ancho
            renderizar(False)
            try:
                self.page.update()
            except RuntimeError:
                pass

        self._ajustar_dialogo_activo = ajustar_dialogo
        mostrar_dialogo(self.page, dialog)
    def abrir_almanaque(self, e=None):
        """Abre las vistas bíblica y gregoriana del almanaque."""
        es_movil = self._ancho_pantalla_actual() < 700
        self._anio_almanaque = BASE_ANIO
        self._anio_almanaque_gregoriano = datetime.now().year
        ancho_dialogo = self._ancho_dialogo_almanaque(es_movil)
        alto_dialogo = self._alto_dialogo_almanaque(es_movil)
        meses = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        estado = {"modo": "gregoriano", "mes": None}
        selector_vista = ft.SegmentedButton(
            selected=["gregoriano"],
            show_selected_icon=False,
            segments=[
                ft.Segment(
                    value="gregoriano",
                    icon=ft.Icons.CALENDAR_MONTH,
                    label="Gregoriano",
                ),
                ft.Segment(
                    value="biblico",
                    icon=ft.Icons.AUTO_STORIES,
                    label="Bíblico",
                ),
            ],
        )
        anio_input = ft.TextField(
            value=str(self._anio_almanaque_gregoriano),
            keyboard_type=ft.KeyboardType.NUMBER,
            width=112 if es_movil else 130,
            dense=True,
            text_align=ft.TextAlign.CENTER,
            text_style=ft.TextStyle(size=15, weight=ft.FontWeight.BOLD),
            on_tap_outside=lambda ev: ocultar_teclado(self.page, ev.control),
        )
        aviso = ft.Text(
            "",
            visible=False,
            size=11,
            color=ft.Colors.RED_700,
            text_align=ft.TextAlign.CENTER,
        )
        volver_mes = ft.IconButton(
            icon=ft.Icons.ARROW_BACK,
            tooltip="Volver a los meses",
            visible=False,
        )
        anterior = ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, tooltip="Año anterior")
        siguiente = ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, tooltip="Año siguiente")
        panel_desplazable = ft.Column(
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
            controls=[
                meses,
            ],
        )

        def anio_actual():
            return (
                self._anio_almanaque_gregoriano
                if estado["modo"] == "gregoriano"
                else self._anio_almanaque
            )

        def seleccionar_mes(numero):
            estado["mes"] = numero
            refrescar()

        def refrescar(ev=None):
            anio = anio_actual()
            anio_input.value = str(anio)
            aviso.visible = False
            volver_mes.visible = estado["mes"] is not None
            anterior.disabled = anio <= 1
            self._crear_almanaque(
                es_movil,
                anio,
                meses,
                modo=estado["modo"],
                mes_seleccionado=estado["mes"],
                al_seleccionar_mes=seleccionar_mes,
            )
            self.page.update()
            if hasattr(self.page, "run_task"):
                self.page.run_task(panel_desplazable.scroll_to, offset=0)

        def ir_anterior(ev=None):
            if anio_actual() <= 1:
                return
            if estado["modo"] == "gregoriano":
                self._anio_almanaque_gregoriano -= 1
            else:
                self._anio_almanaque -= 1
            refrescar()

        def ir_siguiente(ev=None):
            if estado["modo"] == "gregoriano":
                self._anio_almanaque_gregoriano += 1
            else:
                self._anio_almanaque += 1
            refrescar()

        def establecer_anio(ev=None):
            try:
                nuevo_anio = int((anio_input.value or "").strip())
                if nuevo_anio <= 0:
                    raise ValueError
            except ValueError:
                aviso.value = "Ingresá un año válido."
                aviso.visible = True
                self.page.update()
                return
            if estado["modo"] == "gregoriano":
                self._anio_almanaque_gregoriano = nuevo_anio
            else:
                self._anio_almanaque = nuevo_anio
            refrescar()

        def cambiar_vista(ev=None):
            seleccion = list(selector_vista.selected or ["gregoriano"])
            estado["modo"] = seleccion[0] if seleccion else "gregoriano"
            estado["mes"] = None
            refrescar()

        def volver_a_meses(ev=None):
            estado["mes"] = None
            refrescar()

        anterior.on_click = ir_anterior
        siguiente.on_click = ir_siguiente
        anio_input.on_submit = establecer_anio
        selector_vista.on_change = cambiar_vista
        volver_mes.on_click = volver_a_meses
        refrescar()

        def cerrar(ev=None):
            cerrar_dialogo(self.page, dialog)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Column(
                tight=True,
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    selector_vista,
                    ft.Row(
                        tight=True,
                        alignment=ft.MainAxisAlignment.CENTER,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[volver_mes, anterior, anio_input, siguiente],
                    ),
                    aviso,
                ],
            ),
            title_padding=ft.Padding(
                left=8 if es_movil else 16,
                top=10 if es_movil else 14,
                right=8 if es_movil else 16,
                bottom=4,
            ),
            content_padding=0,
            actions_padding=ft.Padding(
                left=8 if es_movil else 16,
                top=6,
                right=8 if es_movil else 16,
                bottom=8 if es_movil else 12,
            ),
            inset_padding=ft.Padding(
                left=8 if es_movil else 24,
                top=8 if es_movil else 24,
                right=8 if es_movil else 24,
                bottom=8 if es_movil else 24,
            ),
            content=ft.Container(
                width=ancho_dialogo,
                height=alto_dialogo,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border_radius=14,
                padding=10 if es_movil else 16,
                content=panel_desplazable,
            ),
            actions=[
                ft.OutlinedButton(
                    "Exportar",
                    icon=ft.Icons.DOWNLOAD,
                    on_click=lambda ev: self.abrir_exportacion_almanaque(ev, dialog),
                    visible=estado["modo"] == "biblico",
                ),
                ft.TextButton("Cerrar", on_click=cerrar),
            ],
            actions_alignment=(
                ft.MainAxisAlignment.CENTER if es_movil else ft.MainAxisAlignment.END
            ),
        )
        # El gestor monta el dialogo antes de abrirlo. Esto evita que Flet
        # intente actualizar un control aun ajeno a la pagina.
        mostrar_dialogo(self.page, dialog)

    def abrir_exportacion_almanaque(self, e=None, dialogo_padre=None):
        anio_actual = str(self._anio_almanaque)
        desde = ft.TextField(
            label="Desde el año bíblico",
            value=anio_actual,
            keyboard_type=ft.KeyboardType.NUMBER,
            width=210,
        )
        hasta = ft.TextField(
            label="Hasta el año bíblico",
            value=anio_actual,
            keyboard_type=ft.KeyboardType.NUMBER,
            width=210,
        )
        aviso = ft.Text("", color=ft.Colors.RED, size=12)

        def cerrar(ev=None):
            cerrar_dialogo(self.page, dialog)

        def exportar(formato):
            try:
                inicio = int((desde.value or "").strip())
                fin = int((hasta.value or "").strip())
                if formato == "xlsx":
                    archivo = exportar_almanaque_xlsx(inicio, fin)
                    titulo = "Guardar almanaque Excel"
                else:
                    archivo = exportar_almanaque_pdf(inicio, fin)
                    titulo = "Guardar almanaque PDF"
            except (ValueError, OSError) as error:
                aviso.value = str(error)
                self.page.update()
                return

            cerrar()
            if dialogo_padre is not None:
                cerrar_dialogo(self.page, dialogo_padre)
            descargar_archivo(self.page, archivo, titulo)

        dialog = ft.AlertDialog(
            title=ft.Text("Exportar almanaque"),
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Text(
                        "Elija un segmento de años. Excel crea una hoja por año y PDF una página por año.",
                        size=13,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.Row(wrap=True, spacing=10, controls=[desde, hasta]),
                    aviso,
                ],
            ),
            actions=[
                ft.ElevatedButton(
                    "Excel",
                    icon=ft.Icons.TABLE_CHART,
                    bgcolor=MARRON_RELOJ_MEDIO,
                    color=BLANCO,
                    on_click=lambda ev: exportar("xlsx"),
                ),
                ft.OutlinedButton(
                    "PDF",
                    icon=ft.Icons.PICTURE_AS_PDF,
                    on_click=lambda ev: exportar("pdf"),
                ),
                ft.TextButton("Cancelar", on_click=cerrar),
            ],
        )
        mostrar_dialogo(self.page, dialog)
