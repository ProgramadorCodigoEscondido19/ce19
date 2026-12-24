import asyncio
from datetime import datetime
from pathlib import Path

import flet as ft

from logica.analizador_colores import (
    DIGITO_COLORES,
    analizar_codigo_visual,
    conteo_colores_palabras,
    exportar_pdf_colores,
    guardar_historial,
    reducir_numero,
    suma_resultados_colores,
    tokenizar,
    valores_secundarios_colores,
    valores_terciarios_colores,
)
from services.biblia_service import BibliaService
from services.alfabetos_service import AlfabetosService
from services.archivo_local_service import ArchivoLocalService
from ui.clipboard import copiar_al_portapapeles
from ui.dialogos import cerrar_dialogo, mostrar_dialogo
from ui.responsive import Responsive
from ui.teclado import ocultar_teclado
from ui.sonidos import reproducir_resultado_8
from ui.selector_biblia import SelectorBibliaCuadricula, expandir_seleccion_biblica
from ui.tema import (
    BLANCO,
    MARRON,
    NEGRO,
    PERLA_BORDE,
    PURPURA_IOS,
    sombra_suave,
)


BORDE_SUAVE = PERLA_BORDE
COLOR_ICONOS = {
    "NEGRO": "\u2B1B",
    "MARRON": "\U0001F7EB",
    "ROJO": "\U0001F7E5",
    "NARANJA": "\U0001F7E7",
    "AMARILLO": "\U0001F7E8",
    "VERDE": "\U0001F7E9",
    "AZUL": "\U0001F7E6",
    "PURPURA": "\U0001F7EA",
    "GRIS": "\u25FD\uFE0F",
    "BLANCO": "\u2B1C",
}

COLOR_ORDEN = ["NEGRO", "MARRON", "ROJO", "NARANJA", "AMARILLO", "VERDE", "AZUL", "PURPURA", "GRIS", "BLANCO"]
COLOR_INICIALES = {
    "NEGRO": "N",
    "MARRON": "M",
    "ROJO": "R",
    "NARANJA": "N",
    "AMARILLO": "Am",
    "VERDE": "V",
    "AZUL": "Az",
    "PURPURA": "P",
    "GRIS": "G",
    "BLANCO": "B",
}


def _nombre_color_publico(nombre):
    nombre = str(nombre or "").upper().strip()
    if nombre in ("VIOLETA", "PÚRPURA"):
        return "PURPURA"
    return nombre


def _icono_color(nombre):
    return COLOR_ICONOS.get(_nombre_color_publico(nombre), "▫")


def _inicial_color(nombre):
    return COLOR_INICIALES.get(_nombre_color_publico(nombre), "")


class AnalizadorColoresView:
    def __init__(self, page, router):
        self.page = page
        self.router = router
        self.responsive = Responsive(page)
        self.resultado = None
        self.resultados_comparacion = []
        self.diccionarios_seleccionados = [AlfabetosService.obtener()["id"]]
        self.ultimo_archivo_tarjeta = None
        self.tamano_vista = 12
        self.escala_vista = self.tamano_vista / 14
        self.dialogo_importar = None
        self.file_picker_pdf = None
        self._version_analisis = 0
        self._detalle_palabra_activo = None
        self._estilos_letra_coloreada = {}
        self._selector_importacion = None

        self.libros_datos = BibliaService.libros()
        self.libros = [str(libro.get("nombre") or "") for libro in self.libros_datos]

        self.texto = ft.TextField(
            label="Texto",
            multiline=True,
            min_lines=4,
            max_lines=8,
            content_padding=ft.Padding(left=14, top=14, right=52, bottom=14),
            border_radius=18,
            filled=True,
            bgcolor=ft.Colors.SURFACE,
            border_color=PERLA_BORDE,
            focused_border_color=PURPURA_IOS,
            on_focus=lambda e: self._preparar_entrada_texto(e.control),
            on_tap_outside=lambda e: ocultar_teclado(self.page, e.control),
        )
        self.boton_copiar_texto = ft.IconButton(
            icon=ft.Icons.CONTENT_COPY,
            icon_color=ft.Colors.ON_SURFACE,
            icon_size=21,
            tooltip="Copiar texto ingresado",
            on_click=self._copiar_texto_entrada,
        )
        self.campo_texto_con_copia = ft.Stack(
            controls=[
                self.texto,
                ft.Container(
                    right=8,
                    bottom=8,
                    content=self.boton_copiar_texto,
                ),
            ],
        )

        self.panel_resultado = ft.Column(
            expand=True,
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            scroll_interval=80,
            on_scroll=self._cerrar_detalle_palabra,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _on_resize(self, e):
        self.router.refrescar()

    def obtener_vista(self):
        self.page.on_resize = self._on_resize
        return ft.Container(
            expand=True,
            padding=self._padding(),
            content=self._contenido(),
        )

    def _padding(self):
        if self.responsive.is_mobile():
            return 4
        if self.responsive.is_tablet():
            return 6
        return 6

    def _card(self, content, padding=14, expand=False):
        return ft.Container(
            expand=expand,
            padding=padding,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1, BORDE_SUAVE),
            border_radius=20,
            shadow=sombra_suave(0.055, 18, 0, 6),
            content=content,
        )

    def _contenido(self):
        salida = self._panel_salida()
        return ft.Stack(
            expand=True,
            controls=[
                ft.Container(
                    expand=True,
                    padding=ft.Padding(left=0, top=58, right=0, bottom=0),
                    content=salida,
                ),
                ft.Container(right=6, top=4, content=self._panel_entrada()),
            ],
        )

    def _panel_entrada(self):
        def flotante(control):
            return ft.Container(
                width=46,
                height=46,
                alignment=ft.Alignment(0, 0),
                bgcolor=ft.Colors.SURFACE,
                border=ft.Border.all(1, BORDE_SUAVE),
                border_radius=12,
                shadow=sombra_suave(0.06, 12, 0, 3),
                content=control,
            )

        controles = ft.Row(
            tight=True,
            spacing=6,
            alignment=ft.MainAxisAlignment.END,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                flotante(
                    ft.IconButton(
                        icon=ft.Icons.TEXT_FIELDS,
                        icon_color=PURPURA_IOS,
                        tooltip="Ingresar texto",
                        on_click=self._mostrar_pantalla_entrada,
                    )
                ),
                flotante(
                    ft.IconButton(
                        icon=ft.Icons.DELETE_OUTLINE,
                        icon_color=ft.Colors.RED_700,
                        tooltip="Borrar texto y análisis",
                        on_click=self.limpiar,
                    )
                ),
                flotante(
                    ft.PopupMenuButton(
                        icon=ft.Icons.HANDYMAN_OUTLINED,
                        tooltip="Herramientas de CODICOLOR",
                        icon_color=PURPURA_IOS,
                        items=[
                            ft.PopupMenuItem(
                                "Comparar diccionarios",
                                icon=ft.Icons.COMPARE_ARROWS,
                                on_click=self.abrir_diccionarios,
                            ),
                            ft.PopupMenuItem(
                                "Tamaño de visualización",
                                icon=ft.Icons.ZOOM_IN,
                                on_click=self.dialog_tamano_vista,
                            ),
                        ],
                    )
                ),
            ],
        )
        return controles

    def abrir_texto(self, e=None):
        self._mostrar_pantalla_entrada()

    def abrir_consulta_fecha(self, e=None):
        def campo_fecha(etiqueta, ancho, maximo, autofocus=False):
            return ft.TextField(
                label=etiqueta,
                width=ancho,
                max_length=maximo,
                keyboard_type=ft.KeyboardType.NUMBER,
                input_filter=ft.NumbersOnlyInputFilter(),
                text_align=ft.TextAlign.CENTER,
                autofocus=autofocus,
                dense=True,
                border_radius=12,
            )

        dia = campo_fecha("DD", 72, 2, autofocus=True)
        mes = campo_fecha("MM", 72, 2)
        anio = campo_fecha("AAAA", 104, 4)
        aviso = ft.Text("", color=ft.Colors.RED_700, size=12)

        def consultar(evento=None):
            try:
                dia_numero = int((dia.value or "").strip())
                mes_numero = int((mes.value or "").strip())
                anio_texto = (anio.value or "").strip()
                if len(anio_texto) != 4:
                    raise ValueError
                anio_numero = int(anio_texto)
                datetime(anio_numero, mes_numero, dia_numero)
            except (TypeError, ValueError):
                aviso.value = "Ingrese una fecha válida con formato DD-MM-AAAA."
                try:
                    self.page.update(aviso)
                except (RuntimeError, AssertionError, AttributeError):
                    self.page.update()
                return

            self.texto.value = f"{dia_numero:02d}-{mes_numero:02d}-{anio_numero:04d}"
            self.texto.label = "Fecha consultada"
            cerrar_dialogo(self.page, dialogo)
            self.analizar()

        anio.on_submit = consultar
        dialogo = ft.AlertDialog(
            title=ft.Row(
                spacing=8,
                controls=[
                    ft.Icon(ft.Icons.CALENDAR_MONTH_OUTLINED, color=PURPURA_IOS, size=22),
                    ft.Text("Consultar fecha"),
                ],
            ),
            content=ft.Column(
                tight=True,
                spacing=12,
                controls=[
                    ft.Text(
                        "Ingrese la fecha usando únicamente números.",
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.Row(
                        tight=True,
                        spacing=6,
                        alignment=ft.MainAxisAlignment.CENTER,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            dia,
                            ft.Text("-", size=20, weight=ft.FontWeight.BOLD),
                            mes,
                            ft.Text("-", size=20, weight=ft.FontWeight.BOLD),
                            anio,
                        ],
                    ),
                    aviso,
                ],
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda evento: cerrar_dialogo(self.page, dialogo)),
                ft.ElevatedButton(
                    "Consultar",
                    icon=ft.Icons.CALENDAR_MONTH_OUTLINED,
                    on_click=consultar,
                ),
            ],
        )
        mostrar_dialogo(self.page, dialogo)

    def abrir_importar(self, e=None):
        self._selector_importacion = SelectorBibliaCuadricula(
            self.page,
            self.libros_datos,
            self._importar_seleccion_cuadricula,
            titulo="Importar fragmentos de Biblia",
            accion="Importar",
        )
        self._selector_importacion.abrir()

    def _importar_seleccion_cuadricula(self, seleccion):
        claves = expandir_seleccion_biblica(self.libros_datos, seleccion)
        textos = []
        for clave in claves:
            try:
                libro, capitulo, versiculo = clave.rsplit("|", 2)
                capitulo = int(capitulo)
                versiculo = int(versiculo)
                contenido = BibliaService.obtener_capitulo(libro, capitulo)
                if 0 < versiculo <= len(contenido):
                    textos.append(str(contenido[versiculo - 1]))
            except (TypeError, ValueError, IndexError):
                continue
        if not textos:
            self._snack("La selección no contiene versículos para importar.")
            return
        self.texto.value = " ".join(textos)
        self.texto.label = f"Fragmentos de Biblia · {len(claves)} versículos"
        self._mostrar_pantalla_entrada()
        self._snack("El texto bíblico se importó correctamente.")

    def _establecer_tamano_vista(self, valor):
        tamano = max(8, min(22, int(round(float(valor)))))
        if tamano == self.tamano_vista:
            return
        self.tamano_vista = tamano
        self.escala_vista = tamano / 14
        if self.resultado:
            self._render_resultado()

    def dialog_tamano_vista(self, e=None):
        valor_actual = ft.Text(
            str(self.tamano_vista),
            size=20,
            weight=ft.FontWeight.BOLD,
            color=PURPURA_IOS,
            text_align=ft.TextAlign.CENTER,
        )
        muestra = ft.Text(
            "Vista de CODICOLOR",
            size=self.tamano_vista,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.ON_SURFACE,
            text_align=ft.TextAlign.CENTER,
        )

        def previsualizar(evento):
            valor = max(8, min(22, int(round(float(evento.control.value)))))
            valor_actual.value = str(valor)
            muestra.size = valor
            try:
                self.page.update(valor_actual, muestra)
            except (RuntimeError, AssertionError, AttributeError):
                pass

        def aplicar(evento=None):
            control = getattr(evento, "control", None)
            valor = getattr(control, "value", barra.value)
            self._establecer_tamano_vista(valor)

        def cerrar(evento=None):
            self._establecer_tamano_vista(barra.value)
            cerrar_dialogo(self.page, dialog)

        barra = ft.Slider(
            min=8,
            max=22,
            divisions=14,
            value=self.tamano_vista,
            label="{value:.0f}",
            active_color=PURPURA_IOS,
            mouse_cursor=ft.MouseCursor.CLICK,
            on_change=previsualizar,
            on_change_end=aplicar,
        )
        dialog = ft.AlertDialog(
            modal=False,
            title=ft.Text("Tamaño de visualización"),
            content=ft.Container(
                width=340 if self.responsive.is_mobile() else 460,
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        muestra,
                        ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text("8", color=ft.Colors.ON_SURFACE_VARIANT),
                                ft.Container(expand=True, content=barra),
                                ft.Text("22", color=ft.Colors.ON_SURFACE_VARIANT),
                            ],
                        ),
                        valor_actual,
                    ],
                ),
            ),
            actions=[ft.TextButton("Cerrar", on_click=cerrar)],
        )
        mostrar_dialogo(self.page, dialog)

    def _cambiar_escala(self, delta):
        self._establecer_tamano_vista(self.tamano_vista + delta)

    def _tam(self, valor, minimo=None):
        ajustado = int(round(valor * self.escala_vista))
        if minimo is not None:
            return max(minimo, ajustado)
        return ajustado

    def _panel_salida(self):
        if not self.resultado:
            self._mostrar_estado_inicial()

        return ft.Container(
            expand=True,
            padding=4,
            bgcolor=ft.Colors.SURFACE,
            border=ft.Border.all(1, PERLA_BORDE),
            border_radius=10,
            content=self.panel_resultado,
        )

    def _mostrar_estado_inicial(self):
        self._mostrar_pantalla_entrada(actualizar=False)

    def _actualizar_panel(self, controles, actualizar=True):
        self._cerrar_detalle_palabra(actualizar=False)
        self.panel_resultado.controls = controles
        self.panel_resultado.spacing = self._tam(12, 7)
        self.panel_resultado.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
        if actualizar:
            try:
                self.page.update(self.panel_resultado)
            except (RuntimeError, AssertionError, AttributeError):
                self.page.update()

    def _barra_ventana(self, titulo, volver=None, icono=ft.Icons.PALETTE_OUTLINED):
        controles = []
        if volver is not None:
            controles.append(
                ft.Container(
                    width=self._tam(38, 34),
                    height=self._tam(38, 34),
                    alignment=ft.Alignment(0, 0),
                    bgcolor=ft.Colors.SECONDARY_CONTAINER,
                    border_radius=10,
                    content=ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        icon_size=self._tam(20, 17),
                        tooltip="Volver",
                        on_click=volver,
                    ),
                )
            )
        controles.extend(
            [
                ft.Container(
                    width=self._tam(38, 34),
                    height=self._tam(38, 34),
                    alignment=ft.Alignment(0, 0),
                    bgcolor=ft.Colors.with_opacity(0.10, PURPURA_IOS),
                    border_radius=10,
                    content=ft.Icon(icono, color=PURPURA_IOS, size=self._tam(21, 18)),
                ),
                ft.Text(
                    titulo,
                    expand=True,
                    size=self._tam(19, 16),
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE,
                ),
            ]
        )
        return ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=controles,
        )

    def _panel_ventana(self, titulo, contenido, volver=None, icono=ft.Icons.PALETTE_OUTLINED):
        return self._card(
            ft.Column(
                tight=True,
                spacing=self._tam(12, 8),
                controls=[
                    self._barra_ventana(titulo, volver=volver, icono=icono),
                    ft.Divider(height=1, color=PERLA_BORDE),
                    contenido,
                ],
            ),
            padding=self._tam(14, 9),
        )

    def _mostrar_pantalla_entrada(self, e=None, actualizar=True):
        self._actualizar_panel(
            [
                self._panel_ventana(
                    "Ingresar texto",
                    ft.Column(
                        tight=True,
                        spacing=self._tam(16, 10),
                        controls=[
                            ft.Text(
                                "Escriba el texto o impórtelo desde la Santa Biblia.",
                                color=ft.Colors.ON_SURFACE_VARIANT,
                                text_align=ft.TextAlign.CENTER,
                            ),
                            self.campo_texto_con_copia,
                            ft.Column(
                                tight=True,
                                spacing=8,
                                controls=[
                                    ft.Row(
                                        wrap=True,
                                        alignment=ft.MainAxisAlignment.START,
                                        spacing=10,
                                        run_spacing=8,
                                        controls=[
                                            ft.OutlinedButton(
                                                "Consultar fecha",
                                                icon=ft.Icons.CALENDAR_MONTH_OUTLINED,
                                                on_click=self.abrir_consulta_fecha,
                                            ),
                                            ft.OutlinedButton(
                                                "Importar Biblia",
                                                icon=ft.Icons.MENU_BOOK_OUTLINED,
                                                on_click=self.abrir_importar,
                                            ),
                                        ],
                                    ),
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.END,
                                        controls=[
                                            ft.ElevatedButton(
                                                "Analizar",
                                                icon=ft.Icons.ARROW_FORWARD,
                                                on_click=self.analizar,
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    icono=ft.Icons.TEXT_FIELDS,
                ),
            ],
            actualizar=actualizar,
        )

    def _copiar_texto_entrada(self, e=None):
        texto = self.texto.value or ""
        if not texto:
            self._snack("No hay texto para copiar.")
            return
        copiar_al_portapapeles(self.page, texto)
        try:
            self.page.run_task(self._animar_copia_texto)
        except (RuntimeError, AttributeError):
            pass

    async def _animar_copia_texto(self):
        self.boton_copiar_texto.icon = ft.Icons.CHECK
        self.boton_copiar_texto.icon_color = ft.Colors.GREEN_700
        try:
            self.boton_copiar_texto.update()
        except (RuntimeError, AssertionError):
            return
        await asyncio.sleep(1)
        self.boton_copiar_texto.icon = ft.Icons.CONTENT_COPY
        self.boton_copiar_texto.icon_color = ft.Colors.ON_SURFACE
        try:
            self.boton_copiar_texto.update()
        except (RuntimeError, AssertionError):
            pass


    def _texto_contraste(self, hex_color):
        color = str(hex_color or "").strip().lstrip("#")
        if len(color) == 6:
            try:
                rojo, verde, azul = (int(color[indice:indice + 2], 16) for indice in (0, 2, 4))
                luminancia = (rojo * 299 + verde * 587 + azul * 114) / 1000
                return NEGRO if luminancia >= 155 else BLANCO
            except ValueError:
                pass
        return NEGRO

    def limpiar(self, e=None):
        # Invalida también un análisis pesado que pudiera terminar después de
        # pulsar Borrar y volver a llenar la pantalla.
        self._version_analisis += 1
        self.resultados_comparacion = []
        self.texto.value = ""
        self.texto.label = "Texto"
        self.resultado = None
        self.ultimo_archivo_tarjeta = None
        self._cerrar_detalle_palabra(actualizar=False)
        self._mostrar_pantalla_entrada()

    def abrir_diccionarios(self, e=None):
        disponibles = AlfabetosService.listar()
        opciones = [ft.Checkbox(
            label=item["nombre"], value=item["id"] in self.diccionarios_seleccionados,
            data=item["id"],
        ) for item in disponibles]
        aviso = ft.Text("", color=ft.Colors.RED)

        def aplicar(e):
            seleccion = [opcion.data for opcion in opciones if opcion.value]
            if not seleccion:
                aviso.value = "Selecciona al menos un diccionario."
                self.page.update()
                return
            self.diccionarios_seleccionados = seleccion
            cerrar_dialogo(self.page, dialogo)
            if (self.texto.value or "").strip():
                self.analizar()

        dialogo = ft.AlertDialog(
            title=ft.Text("Diccionarios de Codicolor"),
            content=ft.Column(tight=True, scroll=ft.ScrollMode.AUTO, controls=[
                ft.Text("Elige uno para analizar o dos o más para comparar. Incluye los diccionarios creados en Ajustes."),
                *opciones, aviso,
            ]),
            actions=[ft.TextButton("Cancelar", on_click=lambda e: cerrar_dialogo(self.page, dialogo)),
                     ft.ElevatedButton("Aplicar", on_click=aplicar)],
        )
        mostrar_dialogo(self.page, dialogo)

    def analizar(self, e=None):
        if self.responsive.is_mobile():
            ocultar_teclado(self.page, self.texto)
        texto = self.texto.value or ""

        if not texto.strip():
            self._snack("Ingrese un texto para analizar.")
            return

        disponibles = AlfabetosService.listar()
        seleccionados = [item for item in disponibles if item["id"] in self.diccionarios_seleccionados]
        if not seleccionados:
            self._snack("El diccionario seleccionado ya no existe. Elige otro en Diccionarios.")
            return
        self._version_analisis = getattr(self, "_version_analisis", 0) + 1
        version = self._version_analisis
        self._cerrar_detalle_palabra(actualizar=False)
        # En textos largos el cálculo completo continúa, pero fuera del hilo
        # visual para que la aplicación siga respondiendo.
        if len(texto) > 1500 or (len(seleccionados) > 1 and len(texto) > 800):
            self.panel_resultado.controls = [
                self._card(
                    ft.Column(
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=12,
                        controls=[
                            ft.ProgressRing(),
                            ft.Text(
                                "Analizando el texto completo…",
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                    )
                )
            ]
            try:
                self.page.update(self.panel_resultado)
                self.page.run_task(
                    self._analizar_texto_largo,
                    version,
                    texto,
                    seleccionados,
                )
                return
            except (RuntimeError, AssertionError, AttributeError):
                pass

        resultados = self._calcular_resultados(texto, seleccionados)
        self._aplicar_resultados(version, resultados)

    @staticmethod
    def _calcular_resultados(texto, seleccionados):
        resultados = []
        for diccionario in seleccionados:
            resultado = analizar_codigo_visual(texto, diccionario["valores"])
            resultado["diccionario_id"] = diccionario["id"]
            resultado["diccionario_nombre"] = diccionario["nombre"]
            resultados.append(resultado)
        return resultados

    async def _analizar_texto_largo(self, version, texto, seleccionados):
        try:
            resultados = await asyncio.to_thread(
                self._calcular_resultados, texto, seleccionados
            )
        except Exception as error:
            if version == self._version_analisis:
                self._snack(f"No se pudo analizar el texto: {error}")
            return
        self._aplicar_resultados(version, resultados)

    def _aplicar_resultados(self, version, resultados):
        if version != self._version_analisis or not resultados:
            return
        self.resultados_comparacion = resultados
        for resultado in resultados:
            self.resultado = resultado
            try:
                guardar_historial(self._resultado_para_guardar())
            except (OSError, ValueError, TypeError):
                pass
        self.resultado = resultados[0]
        self._render_resultado()
        if any(r.get("resultado_final") == 8 for r in resultados):
            reproducir_resultado_8(self.page)
        self._preparar_entrada_texto(self.texto)

    def _preparar_entrada_texto(self, control=None):
        control = control or self.texto
        control.disabled = False
        control.read_only = False
        control.can_request_focus = True
        try:
            control.update()
        except (RuntimeError, AssertionError):
            pass

    def _barra_navegacion_resultado(self, resultado, volver, activo=None):
        def boton(icono, ayuda, accion, clave=None):
            seleccionado = clave is not None and clave == activo
            return ft.Container(
                width=self._tam(38, 34),
                height=self._tam(38, 34),
                alignment=ft.Alignment(0, 0),
                bgcolor=ft.Colors.with_opacity(
                    0.18 if seleccionado else 0.08,
                    PURPURA_IOS,
                ),
                border=ft.Border.all(1, PERLA_BORDE) if seleccionado else None,
                border_radius=10,
                content=ft.IconButton(
                    icon=icono,
                    icon_color=PURPURA_IOS,
                    icon_size=self._tam(20, 17),
                    tooltip=ayuda,
                    on_click=accion,
                ),
            )

        accesos = [
            boton(ft.Icons.ARROW_BACK, "Volver", volver),
            boton(
                ft.Icons.TEXT_FIELDS,
                "Ingresar o editar texto",
                self._mostrar_pantalla_entrada,
                "entrada",
            ),
            boton(
                ft.Icons.TEXT_FORMAT,
                "Texto coloreado",
                lambda e: self._mostrar_detalle(resultado, "texto"),
                "texto",
            ),
            boton(
                ft.Icons.QUERY_STATS,
                "Estadísticas",
                lambda e: self._mostrar_detalle(resultado, "estadisticas"),
                "estadisticas",
            ),
            boton(
                ft.Icons.FILTER_1,
                "Análisis primario",
                lambda e: self._mostrar_detalle(resultado, "primario"),
                "primario",
            ),
            boton(
                ft.Icons.FILTER_2,
                "Análisis secundario",
                lambda e: self._mostrar_detalle(resultado, "secundario"),
                "secundario",
            ),
            boton(
                ft.Icons.FILTER_3,
                "Análisis terciario",
                lambda e: self._mostrar_detalle(resultado, "terciario"),
                "terciario",
            ),
        ]
        return ft.Column(
            tight=True,
            spacing=8,
            controls=[
                ft.Row(
                    wrap=True,
                    spacing=8,
                    run_spacing=8,
                    controls=accesos,
                ),
                ft.Divider(height=1, color=PERLA_BORDE),
            ],
        )

    def _render_resultado(self):
        if not self.resultado:
            self._mostrar_pantalla_entrada()
            return

        resultado_activo = self.resultado
        resultados = self.resultados_comparacion or [resultado_activo]
        tarjetas_resultado = []
        try:
            for resultado in resultados:
                self.resultado = resultado
                nombre = resultado.get("diccionario_nombre", "ABC Bíblico")
                tarjetas_resultado.append(
                    ft.Container(
                        padding=self._tam(14, 9),
                        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                        border=ft.Border.all(1, PERLA_BORDE),
                        border_radius=14,
                        content=ft.Column(
                            tight=True,
                            spacing=self._tam(14, 8),
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                ft.Text(
                                    nombre,
                                    size=self._tam(18, 14),
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.ON_SURFACE,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                self._resumen_resultados_compacto(resultado),
                                self._acciones_resultado(resultado),
                            ],
                        ),
                    )
                )
        finally:
            self.resultado = resultado_activo
        self._actualizar_panel(
            [
                self._card(
                    ft.Column(
                        tight=True,
                        spacing=self._tam(12, 8),
                        controls=[
                            self._barra_navegacion_resultado(
                                resultado_activo,
                                self._mostrar_pantalla_entrada,
                            ),
                            *tarjetas_resultado,
                        ],
                    ),
                    padding=self._tam(14, 9),
                )
            ]
        )

    def _caja_navegacion_detalle(self, titulo, subtitulo, icono, accion):
        return ft.Container(
            width=self._tam(220 if not self.responsive.is_mobile() else 154, 138),
            height=self._tam(116 if not self.responsive.is_mobile() else 104, 90),
            padding=self._tam(12, 8),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1, PERLA_BORDE),
            border_radius=14,
            ink=True,
            on_click=accion,
            content=ft.Column(
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                controls=[
                    ft.Container(
                        width=self._tam(38, 32),
                        height=self._tam(38, 32),
                        alignment=ft.Alignment(0, 0),
                        bgcolor=ft.Colors.with_opacity(0.10, PURPURA_IOS),
                        border_radius=10,
                        content=ft.Icon(icono, color=PURPURA_IOS, size=self._tam(21, 18)),
                    ),
                    ft.Text(
                        titulo,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.ON_SURFACE,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        subtitulo,
                        size=self._tam(11, 9),
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ],
            ),
        )

    def _mostrar_menu_detalles(self, resultado):
        self.resultado = resultado
        opciones = [
            ("Texto coloreado", "Lectura y suma por palabra", ft.Icons.TEXT_FORMAT, "texto"),
            ("Estadísticas", "Colores, palabras y letras", ft.Icons.QUERY_STATS, "estadisticas"),
            ("Análisis primario", "Códigos y reducción", ft.Icons.FILTER_1, "primario"),
            ("Análisis secundario", "Suma del análisis primario", ft.Icons.FILTER_2, "secundario"),
            ("Análisis terciario", "Resultados en un dígito", ft.Icons.FILTER_3, "terciario"),
        ]
        cajas = [
            self._caja_navegacion_detalle(
                titulo,
                subtitulo,
                icono,
                lambda e, tipo=tipo, r=resultado: self._mostrar_detalle(r, tipo),
            )
            for titulo, subtitulo, icono, tipo in opciones
        ]
        self._actualizar_panel(
            [
                self._panel_ventana(
                    "Detalles",
                    ft.Column(
                        tight=True,
                        spacing=14,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            self._barra_navegacion_resultado(
                                resultado,
                                lambda e: self._render_resultado(),
                            ),
                            ft.Text(
                                resultado.get("diccionario_nombre", "ABC Bíblico"),
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                            ft.Row(
                                wrap=True,
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=12,
                                run_spacing=12,
                                controls=cajas,
                            ),
                        ],
                    ),
                    icono=ft.Icons.DASHBOARD_OUTLINED,
                ),
            ]
        )

    def _mostrar_detalle(self, resultado, tipo):
        self.resultado = resultado
        detalles = {
            "texto": ("Texto coloreado", ft.Icons.TEXT_FORMAT, self._bloques_caracteres),
            "estadisticas": (
                "Estadísticas",
                ft.Icons.QUERY_STATS,
                lambda: ft.Column(
                    tight=True,
                    spacing=8,
                    controls=[self._panel_cantidad_colores(), self._panel_contador_texto()],
                ),
            ),
            "primario": ("Análisis primario", ft.Icons.FILTER_1, self._panel_analisis_primario),
            "secundario": ("Análisis secundario", ft.Icons.FILTER_2, self._panel_analisis_secundario),
            "terciario": ("Análisis terciario", ft.Icons.FILTER_3, self._panel_analisis_terciario),
        }
        titulo, icono, constructor = detalles[tipo]
        self._actualizar_panel(
            [
                self._panel_ventana(
                    titulo,
                    ft.Column(
                        tight=True,
                        spacing=self._tam(12, 8),
                        controls=[
                            self._barra_navegacion_resultado(
                                resultado,
                                lambda e: self._render_resultado(),
                                activo=tipo,
                            ),
                            constructor(),
                        ],
                    ),
                    icono=icono,
                ),
            ]
        )

    def _resumen_resultados_compacto(self, resultado=None):
        resultado = self.resultado if resultado is None else resultado
        primario = int(resultado.get("resultado_final", 0) or 0)
        secundario = sum(valores_terciarios_colores(resultado))
        terciario = sum(valores_secundarios_colores(resultado))
        suma = suma_resultados_colores(resultado)

        def tarjeta(etiqueta, valor):
            reducido = reducir_numero(abs(int(valor or 0)))
            color = DIGITO_COLORES.get(reducido, DIGITO_COLORES[0])["hex"]
            return ft.Container(
                width=150 if not self.responsive.is_mobile() else 132,
                height=self._tam(92, 72),
                padding=10,
                bgcolor=color,
                border=ft.Border.all(2, MARRON) if reducido == 9 else ft.Border.all(1, color),
                border_radius=10,
                data={"etiqueta": etiqueta, "valor": valor, "reducido": reducido},
                content=ft.Column(
                    tight=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=4,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            str(valor),
                            size=self._tam(29, 20),
                            weight=ft.FontWeight.BOLD,
                            color=self._texto_contraste(color),
                        ),
                        ft.Text(
                            etiqueta,
                            size=self._tam(11, 9),
                            color=self._texto_contraste(color),
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                ),
            )

        return ft.Container(
            padding=10,
            bgcolor=ft.Colors.SURFACE,
            border=ft.Border.all(1, PERLA_BORDE),
            border_radius=14,
            content=ft.Row(
                wrap=True,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
                run_spacing=8,
                controls=[
                    tarjeta("Primario", primario),
                    tarjeta("Secundario", secundario),
                    tarjeta("Terciario", terciario),
                    tarjeta("Total", suma),
                ],
            ),
        )

    def _panel_cantidad_colores(self):
        conteos = self.resultado.get("conteo_colores_palabras")
        if not isinstance(conteos, dict):
            conteos = conteo_colores_palabras(self.resultado)

        grupos = (
            ("NÚMEROS DE 1 CIFRA", conteos.get("una_cifra", {})),
            ("NÚMEROS DE 2 CIFRAS", conteos.get("dos_cifras", {})),
            ("TOTAL", conteos.get("total", {})),
        )

        tarjetas = []
        for titulo, valores in grupos:
            filas = []
            for numero, cantidad in sorted(valores.items(), key=lambda item: int(item[0])):
                filas.append(
                    ft.Row(
                        tight=True,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=self._tam(8, 4),
                        controls=[
                            self._cuadro_digito(int(numero), compacto=True),
                            ft.Text(
                                f": {cantidad} {'vez' if int(cantidad) == 1 else 'veces'}",
                                size=self._tam(14, 10),
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_SURFACE,
                            ),
                        ],
                    )
                )

            if not filas:
                filas.append(
                    ft.Text(
                        "Sin valores",
                        size=self._tam(13, 9),
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER,
                    )
                )

            tarjetas.append(
                ft.Container(
                    width=self._tam(250 if self.responsive.is_mobile() else 280, 180),
                    padding=self._tam(10, 6),
                    bgcolor=ft.Colors.SURFACE,
                    border=ft.Border.all(1, PERLA_BORDE),
                    border_radius=10,
                    content=ft.Column(
                        tight=True,
                        spacing=self._tam(7, 4),
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                titulo,
                                size=self._tam(12, 9),
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                                text_align=ft.TextAlign.CENTER,
                            ),
                            *filas,
                        ],
                    ),
                )
            )

        return self._panel_analisis(
            "Cantidad de colores en las palabras",
            [
                ft.Row(
                    wrap=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=self._tam(10, 5),
                    run_spacing=self._tam(10, 5),
                    controls=tarjetas,
                )
            ],
        )

    def _panel_contador_texto(self):
        palabras = int(self.resultado.get("cantidad_palabras", 0) or 0)
        letras = int(self.resultado.get("cantidad_letras", 0) or 0)

        def indicador(etiqueta, cantidad):
            return ft.Container(
                width=self._tam(210 if self.responsive.is_mobile() else 250, 150),
                padding=self._tam(12, 7),
                bgcolor=ft.Colors.SURFACE,
                border=ft.Border.all(1, PERLA_BORDE),
                border_radius=10,
                content=ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=self._tam(4, 2),
                    controls=[
                        ft.Text(etiqueta, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(
                            str(cantidad),
                            size=self._tam(28, 18),
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.ON_SURFACE,
                            selectable=True,
                        ),
                    ],
                ),
            )

        return self._panel_analisis(
            "Cantidad del texto",
            [
                ft.Row(
                    wrap=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=self._tam(12, 6),
                    run_spacing=self._tam(10, 5),
                    controls=[indicador("PALABRAS", palabras), indicador("LETRAS", letras)],
                )
            ],
        )

    def _bloques_caracteres(self):
        grupos = self._grupos_palabras_detalle()
        controles_texto = []
        palabras_por_bloque = 180 if self.responsive.is_mobile() else 260
        for inicio in range(0, len(grupos), palabras_por_bloque):
            palabras = [
                self._control_palabra_coloreada(palabra, items)
                for palabra, items in grupos[inicio:inicio + palabras_por_bloque]
            ]
            controles_texto.append(
                ft.Row(
                    wrap=True,
                    spacing=self._tam(7, 4),
                    run_spacing=self._tam(8, 4),
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=palabras,
                )
            )

        if not controles_texto:
            controles_texto.append(ft.Text("Sin texto analizable.", color=ft.Colors.ON_SURFACE_VARIANT))
        return ft.Container(
            padding=self._tam(14, 8),
            bgcolor=ft.Colors.SURFACE,
            border=ft.Border.all(1, PERLA_BORDE),
            border_radius=10,
            content=ft.Column(
                tight=True,
                spacing=self._tam(8, 4),
                controls=controles_texto,
            ),
        )

    def _grupos_palabras_detalle(self):
        detalle = self.resultado.get("detalle_visual", [])
        texto = self.resultado.get("texto_limpio", "")
        grupos = []
        indice = 0

        for palabra in texto.split():
            cantidad = len(tokenizar(palabra, self.resultado.get("diccionario_valores")))
            items = detalle[indice:indice + cantidad]
            indice += cantidad
            grupos.append((palabra, items))
        return grupos

    def _estilo_letra_coloreada(self, item):
        color = item.get("hex", "#FFFFFF")
        reducido = int(item.get("reducido", 0) or 0)
        clave = (color, reducido)
        cache = getattr(self, "_estilos_letra_coloreada", None)
        if cache is None:
            cache = {}
            self._estilos_letra_coloreada = cache
        if clave in cache:
            return cache[clave]
        sombras = None
        if reducido == 9:
            sombras = [
                ft.BoxShadow(blur_radius=0, color=MARRON, offset=ft.Offset(x, y))
                for x, y in ((-0.8, 0), (0.8, 0), (0, -0.8), (0, 0.8))
            ]
        estilo = ft.TextStyle(color=color, weight=ft.FontWeight.BOLD, shadow=sombras)
        cache[clave] = estilo
        return estilo

    def _control_palabra_coloreada(self, palabra, items):
        valores = [int(item.get("valor", 0) or 0) for item in items]
        formula_base = " + ".join(str(valor) for valor in valores)
        formula = f"{formula_base} = {sum(valores)}" if formula_base else ""
        tamano_texto = self._tam(21, 14)
        segmentos = []
        for item in items:
            estilo = self._estilo_letra_coloreada(item)
            letra = str(item.get("letra", ""))
            if segmentos and segmentos[-1][0] is estilo:
                segmentos[-1] = (estilo, segmentos[-1][1] + letra)
            else:
                segmentos.append((estilo, letra))
        if not segmentos:
            segmentos = [(ft.TextStyle(color=ft.Colors.ON_SURFACE_VARIANT), palabra)]

        # TextSpan no se pinta de forma confiable en Flet 0.85. Cada tramo
        # contiguo usa un Text normal con valor real y tamaño intrinseco.
        texto = ft.Row(
            tight=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(
                    value=contenido,
                    size=tamano_texto,
                    no_wrap=True,
                    selectable=False,
                    color=estilo.color,
                    weight=ft.FontWeight.BOLD,
                    style=(estilo if estilo.shadow else None),
                )
                for estilo, contenido in segmentos
            ],
        )
        control = ft.Container(
            padding=ft.Padding(left=2, top=1, right=2, bottom=1),
            border_radius=6,
            content=texto,
        )
        movil = self.responsive.is_mobile()

        if formula:
            control.tooltip = ft.Tooltip(
                message=formula,
                prefer_below=False,
                bgcolor=ft.Colors.SURFACE,
                text_style=ft.TextStyle(
                    color=MARRON,
                    weight=ft.FontWeight.BOLD,
                    size=self._tam(14, 11),
                ),
                padding=ft.Padding(left=12, top=8, right=12, bottom=8),
                wait_duration=0,
                show_duration=600000,
                tap_to_dismiss=True,
                trigger_mode=ft.TooltipTriggerMode.TAP if movil else None,
            )
            if not movil:
                def al_hover(e, objetivo=control):
                    entrando = str(getattr(e, "data", "")).lower() in ("true", "1", "enter")
                    if entrando:
                        self._activar_detalle_palabra(objetivo, alternar=False)
                    else:
                        self._cerrar_detalle_palabra(objetivo=objetivo)

                control.on_hover = al_hover
        return control

    def _activar_detalle_palabra(self, span, alternar=False):
        activo = getattr(self, "_detalle_palabra_activo", None)
        if alternar and activo and activo.get("span") is span:
            self._cerrar_detalle_palabra()
            return
        self._cerrar_detalle_palabra(actualizar=False)
        span.bgcolor = ft.Colors.SECONDARY_CONTAINER
        span.border = ft.Border.all(1, PURPURA_IOS)
        self._detalle_palabra_activo = {"span": span}
        self._actualizar_detalle_palabra(span)

    def _cerrar_detalle_palabra(self, e=None, objetivo=None, actualizar=True):
        activo = getattr(self, "_detalle_palabra_activo", None)
        if not activo or (objetivo is not None and activo.get("span") is not objetivo):
            return
        span = activo.get("span")
        if span:
            span.bgcolor = None
            span.border = None
        self._detalle_palabra_activo = None
        if actualizar:
            self._actualizar_detalle_palabra(span)

    def _actualizar_detalle_palabra(self, *controles):
        for control in controles:
            if control is None:
                continue
            try:
                control.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass

    def _resumen_codigo(self):
        controles = [
            self._panel_analisis_primario(),
            self._panel_analisis_secundario(),
            self._panel_analisis_terciario(),
        ]

        if self.responsive.width() < 980:
            return ft.Column(
                spacing=self._tam(10, 5),
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=controles,
            )

        return ft.Row(
            spacing=self._tam(12, 6),
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Container(expand=True, content=controles[0]),
                ft.Container(expand=True, content=controles[1]),
                ft.Container(expand=True, content=controles[2]),
            ],
        )

    def _panel_analisis(self, titulo, controles):
        return ft.Container(
            padding=self._tam(12, 7),
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1.4, NEGRO),
            border_radius=12,
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=self._tam(11, 5),
                controls=[
                    ft.Text(titulo, size=self._tam(14, 10), weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
                    *controles,
                ],
            ),
        )

    def _panel_analisis_primario(self):
        total = self.resultado.get("total_codigo", 0)
        pasos = self.resultado.get("pasos_reduccion", [])
        final = self.resultado.get("resultado_final", 0)
        final_hex = self.resultado.get("hex_final", "#FFFFFF")
        bloque_final = ft.Container(
            width=self._tam(96 if self.responsive.is_mobile() else 118, 68),
            height=self._tam(70 if self.responsive.is_mobile() else 84, 52),
            alignment=ft.Alignment(0, 0),
            bgcolor=final_hex,
            border=ft.Border.all(2, final_hex),
            border_radius=8,
            content=ft.Text(str(final), size=self._tam(34 if self.responsive.is_mobile() else 40, 24), weight=ft.FontWeight.BOLD, color=self._texto_contraste(final_hex)),
        )

        return self._panel_analisis(
            "ANÁLISIS PRIMARIO",
            [
                ft.Text("TOTAL DE CÓDIGOS:", size=self._tam(17, 11), weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
                self._digitos_en_fila(total, alineacion=ft.MainAxisAlignment.CENTER, separacion=self._tam(18, 7)),
                ft.Text("PROCESO DE REDUCCIÓN", size=self._tam(13, 9), weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=self._tam(10, 5),
                    controls=self._filas_proceso_reduccion(pasos),
                ),
                ft.Text("RESULTADO FINAL", size=self._tam(13, 9), weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE_VARIANT),
                bloque_final,
            ],
        )

    def _panel_analisis_secundario(self):
        valores = valores_terciarios_colores(self.resultado)
        total = sum(valores)

        return self._panel_analisis(
            "ANÁLISIS SECUNDARIO",
            [
                ft.Text(
                    "SUMA DE TODOS LOS NÚMEROS DEL ANÁLISIS PRIMARIO:",
                    size=self._tam(12, 8),
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE,
                    text_align=ft.TextAlign.CENTER,
                ),
                self._fila_valores_secundarios(valores),
                ft.Text("RESULTADO SIN REDUCIR:", size=self._tam(13, 9), weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE_VARIANT),
                self._digitos_en_fila(total, alineacion=ft.MainAxisAlignment.CENTER, separacion=self._tam(8, 4)),
            ],
        )

    def _panel_analisis_terciario(self):
        valores = valores_secundarios_colores(self.resultado)
        total = sum(valores)
        limite_base = 46 if self.responsive.is_mobile() else 82
        limite = max(24, int(limite_base / max(0.62, self.escala_vista)))
        visibles = valores[:limite]
        faltantes = len(valores) - len(visibles)

        controles_suma = [self._fila_valores_secundarios(visibles)]
        if faltantes > 0:
            controles_suma.append(
                ft.Text(
                    f"+ {faltantes} valores más incluidos en el total",
                    size=self._tam(11, 8),
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    text_align=ft.TextAlign.CENTER,
                )
            )

        return self._panel_analisis(
            "ANÁLISIS TERCIARIO",
            [
                ft.Text("SUMA DE RESULTADOS EN 1 DÍGITO:", size=self._tam(13, 9), weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE, text_align=ft.TextAlign.CENTER),
                ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=self._tam(6, 3),
                    controls=controles_suma,
                ),
                ft.Text(
                    "RESULTADO SIN REDUCIR:",
                    size=self._tam(13, 9),
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                self._digitos_en_fila(
                    total,
                    alineacion=ft.MainAxisAlignment.CENTER,
                    separacion=self._tam(8, 4),
                ),
            ],
        )

    def _fila_valores_secundarios(self, valores):
        controles = []
        for indice, valor in enumerate(valores):
            if indice:
                controles.append(self._signo_operacion("+", tamano=15))
            controles.append(self._cuadro_digito(valor, compacto=True))

        if not controles:
            controles.append(self._cuadro_digito(0, compacto=True))

        return ft.Row(
            wrap=True,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=self._tam(4, 2),
            run_spacing=self._tam(7, 3),
            controls=controles,
        )

    def _filas_proceso_reduccion(self, pasos):
        if not pasos:
            return []

        if len(pasos) == 1:
            return [self._digitos_en_fila(pasos[0], alineacion=ft.MainAxisAlignment.CENTER)]

        filas = []
        for indice in range(len(pasos) - 1):
            filas.append(self._fila_suma(pasos[indice], pasos[indice + 1]))
        return filas

    def _fila_suma(self, origen, resultado):
        controles = []
        digitos_origen = self._digitos_numero(origen)
        for indice, digito in enumerate(digitos_origen):
            if indice:
                controles.append(self._signo_operacion("+"))
            controles.append(self._cuadro_digito(digito))

        controles.append(self._signo_operacion("="))
        controles.extend(self._cuadro_digito(digito) for digito in self._digitos_numero(resultado))

        return ft.Row(
            wrap=True,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=self._tam(6, 3),
            run_spacing=self._tam(8, 4),
            controls=controles,
        )

    def _digitos_en_fila(self, valor, alineacion=ft.MainAxisAlignment.START, separacion=8):
        return ft.Row(
            wrap=True,
            alignment=alineacion,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=separacion,
            run_spacing=self._tam(8, 4),
            controls=[self._cuadro_digito(digito) for digito in self._digitos_numero(valor)],
        )

    @staticmethod
    def _digitos_numero(valor):
        texto = str(abs(int(valor or 0)))
        return [int(digito) for digito in texto] or [0]

    def _cuadro_digito(self, digito, compacto=False):
        color = DIGITO_COLORES.get(int(digito or 0), DIGITO_COLORES[0])["hex"]
        ancho = self._tam(42 if compacto else 54, 28 if compacto else 34)
        alto = self._tam(36 if compacto else 44, 24 if compacto else 30)
        return ft.Container(
            width=ancho,
            height=alto,
            alignment=ft.Alignment(0, 0),
            bgcolor=color,
            border=ft.Border.all(1.5, MARRON) if int(digito or 0) == 9 else ft.Border.all(1, PERLA_BORDE),
            border_radius=5,
            content=ft.Text(str(digito), size=self._tam(16 if compacto else 18, 10 if compacto else 12), weight=ft.FontWeight.BOLD, color=self._texto_contraste(color)),
        )

    def _signo_operacion(self, signo, tamano=20):
        return ft.Text(signo, size=self._tam(tamano, 10), weight=ft.FontWeight.BOLD, color=NEGRO)

    def _acciones_resultado(self, resultado=None):
        resultado = self.resultado if resultado is None else resultado

        def ejecutar(accion, evento):
            # Cada fila opera sobre el diccionario de su propio analisis.
            self.resultado = resultado
            self.ultimo_archivo_tarjeta = None
            accion(evento)

        return ft.Row(
            wrap=True,
            spacing=8,
            run_spacing=8,
            controls=[
                ft.OutlinedButton("PDF", icon=ft.Icons.PICTURE_AS_PDF, on_click=lambda e: ejecutar(self.abrir_opciones_pdf, e)),
                ft.OutlinedButton("Copiar", icon=ft.Icons.CONTENT_COPY, on_click=lambda e: ejecutar(self.abrir_opciones_copiado, e)),
            ],
        )

    def _resultado_para_guardar(self):
        if not self.resultado:
            return {}
        datos = dict(self.resultado)
        detalle_base = datos.get("detalle", [])
        secuencia = datos.get("secuencia", [])
        detalle = datos.get("detalle_visual", [])
        datos["detalle"] = detalle_base[:300]
        datos["detalle_total"] = len(detalle_base)
        datos["secuencia"] = secuencia[:300]
        datos["secuencia_total"] = len(secuencia)
        datos["detalle_visual"] = detalle[:300]
        datos["detalle_visual_total"] = len(detalle)
        return datos

    def _titulo_resultado(self):
        etiqueta = self.texto.label if self.texto.label and self.texto.label != "Texto" else "Análisis de colores"
        nombre = (self.resultado or {}).get("diccionario_nombre", "")
        return f"{etiqueta} - {nombre}" if nombre else etiqueta

    def _texto_resumen(self):
        if not self.resultado:
            return ""
        pasos = " -> ".join(str(p) for p in self.resultado.get("pasos_reduccion", []))
        detalle = self.resultado.get("detalle_visual", [])
        partes = []

        for item in detalle:
            digitos = item.get("digitos_colores", [])
            iconos_digitos = "".join(_icono_color(d.get("color", "")) for d in digitos)
            icono_final = _icono_color(item.get("color", ""))
            if len(digitos) > 1:
                partes.append(f"{item.get('letra', '')} {iconos_digitos} = {icono_final} {item.get('reducido', '')}")
            else:
                partes.append(f"{item.get('letra', '')} {icono_final} {item.get('reducido', '')}")

        caracteres = " | ".join(partes)
        return (
            "CÓDIGO ESCONDIDO 19 - COLORES\n\n"
            f"Texto: {self._titulo_resultado()}\n"
            f"Caracteres: {caracteres}\n"
            f"Total de códigos: {self.resultado.get('total_codigo', 0)}\n"
            f"Proceso de reducción: {pasos}\n"
            f"Resultado final: {self.resultado.get('resultado_final', 0)} "
            f"{_icono_color(self.resultado.get('color_final', ''))} "
            f"({_nombre_color_publico(self.resultado.get('color_final', ''))})"
        )

    def guardar_resultado(self, e=None):
        if not self.resultado:
            self._snack("Primero realiza un análisis.")
            return
        resumen = self._texto_resumen()
        contenido = self._resultado_para_guardar()
        contenido["texto_compartir"] = resumen
        ArchivoLocalService.guardar_json(
            self.page,
            contenido,
            self._titulo_resultado(),
            "Guardar analisis de colores en el dispositivo",
        )

    def _obtener_file_picker_pdf(self):
        if self.file_picker_pdf is not None:
            return self.file_picker_pdf

        self.file_picker_pdf = ft.FilePicker()

        try:
            self.page.services.append(self.file_picker_pdf)
            self.page.update()
        except Exception:
            try:
                self.page.overlay.append(self.file_picker_pdf)
                self.page.update()
            except Exception:
                pass

        return self.file_picker_pdf

    def abrir_opciones_pdf(self, e=None):
        if not self.resultado:
            self._snack("Primero realiza un análisis.")
            return

        completo = ft.Checkbox(
            label="PDF completo: todos los diccionarios seleccionados",
            value=len(self.resultados_comparacion) > 1,
            visible=len(self.resultados_comparacion) > 1,
        )

        def cerrar(ev=None):
            cerrar_dialogo(self.page, dialog)

        def elegir(formato):
            cerrar()
            self.descargar_pdf_resultado(formato=formato, completo=bool(completo.value))

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Formato del PDF"),
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    completo,
                    ft.ElevatedButton(
                        "Vista para PC",
                        icon=ft.Icons.DESKTOP_WINDOWS,
                        on_click=lambda ev: elegir("pc"),
                    ),
                    ft.OutlinedButton(
                        "Vista para celular",
                        icon=ft.Icons.SMARTPHONE,
                        on_click=lambda ev: elegir("celular"),
                    ),
                ],
            ),
            actions=[ft.TextButton("Cancelar", on_click=cerrar)],
        )
        mostrar_dialogo(self.page, dialog)

    def descargar_pdf_resultado(self, e=None, formato="pc", completo=False):
        if not self.resultado:
            self._snack("Primero realiza un análisis.")
            return

        try:
            archivo = exportar_pdf_colores(
                self.resultado,
                "Informe completo de diccionarios" if completo else self._titulo_resultado(),
                formato=formato,
                resultados=self.resultados_comparacion if completo else None,
            )
        except Exception:
            self._snack("No se pudo generar el PDF.")
            return

        if hasattr(self.page, "run_task"):
            self.page.run_task(self._descargar_pdf_resultado_async, archivo)
            return

        ArchivoLocalService.guardar_archivo(
            self.page,
            archivo,
            "Guardar análisis de colores PDF",
        )

    async def _descargar_pdf_resultado_async(self, archivo):
        ruta = Path(archivo)
        try:
            datos = ruta.read_bytes()
        except Exception:
            self._snack("No se pudo leer el PDF.")
            return

        picker = self._obtener_file_picker_pdf()
        try:
            destino = await picker.save_file(
                dialog_title="Guardar análisis de colores PDF",
                file_name=ruta.name,
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["pdf"],
                src_bytes=datos,
            )
        except Exception:
            self._snack("No se pudo abrir el selector de guardado.")
            return

        if not destino:
            self._snack("Guardado PDF cancelado.")
            return

        plataforma = getattr(self.page, "platform", None)
        es_movil_o_web = bool(getattr(self.page, "web", False)) or plataforma in (
            ft.PagePlatform.ANDROID,
            ft.PagePlatform.IOS,
        )

        if not es_movil_o_web:
            destino_path = Path(destino)
            if destino_path.suffix.lower() != ".pdf":
                destino_path = destino_path.with_suffix(".pdf")

            try:
                destino_path.write_bytes(datos)
                destino = str(destino_path)
            except Exception:
                self._snack("No se pudo guardar el PDF en esa ubicación.")
                return

        self._snack(f"PDF guardado: {destino}")

    def _opciones_copiado_base(self):
        return {
            "letras_numeros": False,
            "resultados": True,
            "sumas": True,
            "cuadritos": False,
            "solo_palabras": False,
            "todo": False,
        }

    def _marca_color_copiado(self, color, incluir_cuadrito):
        if not incluir_cuadrito:
            return ""
        color = _nombre_color_publico(color)
        if color == "GRIS":
            return "[G]"
        if color == "BLANCO":
            return "[B]"
        return _icono_color(color)

    def _numero_con_color(self, valor, color, incluir_letra, incluir_cuadrito=False):
        texto = str(valor)
        if incluir_letra:
            texto += _inicial_color(color)
        marca = self._marca_color_copiado(color, incluir_cuadrito)
        if marca:
            texto += marca
        return texto

    def _leyenda_colores_copiado(self, opciones):
        incluir_letra = bool(opciones.get("letras_numeros"))
        incluir_cuadrito = bool(opciones.get("cuadritos"))
        if not incluir_letra and not incluir_cuadrito:
            return ""

        partes = []
        for color in COLOR_ORDEN:
            etiqueta = _inicial_color(color) if incluir_letra else ""
            marca = self._marca_color_copiado(color, incluir_cuadrito)
            partes.append(f"{etiqueta}{marca}" or color)
        return "-".join(partes)

    def _token_item_copiado(self, item, opciones, detallado=False):
        letras_numeros = bool(opciones.get("letras_numeros"))
        incluir_sumas = bool(opciones.get("sumas"))
        incluir_cuadrito = bool(opciones.get("cuadritos"))
        reducido = item.get("reducido", "")
        digitos = item.get("digitos_colores", [])
        color_final = _nombre_color_publico(item.get("color", ""))
        final_texto = self._numero_con_color(reducido, color_final, letras_numeros, incluir_cuadrito)

        if detallado and incluir_sumas and len(digitos) > 1:
            partes = [
                self._numero_con_color(
                    d.get("digito", ""),
                    d.get("color", ""),
                    letras_numeros,
                    incluir_cuadrito,
                )
                for d in digitos
            ]
            return f"({''.join(partes)}={final_texto})"

        return final_texto

    def _color_digito_copiado(self, digito):
        try:
            return _nombre_color_publico(DIGITO_COLORES[int(digito)]["nombre"])
        except (KeyError, TypeError, ValueError):
            return "NEGRO"

    def _digito_con_color_copiado(self, digito, opciones):
        color = self._color_digito_copiado(digito)
        return self._numero_con_color(
            digito,
            color,
            bool(opciones.get("letras_numeros")),
            bool(opciones.get("cuadritos")),
        )

    def _digitos_numero_copiado(self, valor, opciones, separador=""):
        return separador.join(
            self._digito_con_color_copiado(digito, opciones)
            for digito in self._digitos_numero(valor)
        )

    def _suma_digitos_numero_copiado(self, valor, opciones):
        return self._digitos_numero_copiado(valor, opciones, " + ")

    def _fila_reduccion_copiado(self, origen, resultado, opciones):
        return (
            f"{self._suma_digitos_numero_copiado(origen, opciones)} = "
            f"{self._digitos_numero_copiado(resultado, opciones)}"
        )

    def _texto_resultados_copiado(self, opciones):
        valores_secundarios = valores_secundarios_colores(self.resultado)
        total_secundario = sum(valores_secundarios)
        valores_terciarios = valores_terciarios_colores(self.resultado)
        total_terciario = sum(valores_terciarios)
        pasos = self.resultado.get("pasos_reduccion", [])
        total = self.resultado.get("total_codigo", 0)
        final = pasos[-1] if pasos else self.resultado.get("resultado_final", 0)
        proceso = [
            self._fila_reduccion_copiado(pasos[indice], pasos[indice + 1], opciones)
            for indice in range(len(pasos) - 1)
        ]
        suma_terciaria = " + ".join(
            self._digito_con_color_copiado(valor, opciones)
            for valor in valores_terciarios
        )
        suma_secundaria = " + ".join(
            self._digito_con_color_copiado(valor, opciones)
            for valor in valores_secundarios
        )
        if not suma_secundaria:
            suma_secundaria = self._digito_con_color_copiado(0, opciones)

        lineas = [
            "Análisis primario:",
            f"Total de códigos: {self._suma_digitos_numero_copiado(total, opciones)}",
            "Proceso de reducción:",
        ]
        lineas.extend(proceso or [self._digitos_numero_copiado(final, opciones)])
        lineas.extend(
            [
                f"Resultado primario: {self._digitos_numero_copiado(final, opciones)}",
                "",
                "Análisis secundario:",
                f"Suma de números del análisis primario: {suma_terciaria}",
                f"Resultado secundario sin reducir: {self._digitos_numero_copiado(total_terciario, opciones)}",
                "",
                "Análisis terciario:",
                f"Suma de resultados en 1 dígito: {suma_secundaria}",
                f"Resultado terciario: {self._digitos_numero_copiado(total_secundario, opciones)}",
                "",
                f"Suma de Resultados: {final} + {total_terciario} + {total_secundario} = {suma_resultados_colores(self.resultado)}",
            ]
        )
        return "\n".join(lineas)

    def _texto_palabras_copiado(self, opciones):
        texto_limpio = self.resultado.get("texto_limpio", "")
        palabras = [p for p in texto_limpio.split() if p.strip()]
        lineas = []
        detallado = bool(opciones.get("todo")) or bool(opciones.get("sumas"))
        for palabra in palabras:
            analisis = analizar_codigo_visual(palabra, self.resultado.get("diccionario_valores"))
            final = analisis.get("resultado_final", 0)
            color = _nombre_color_publico(analisis.get("color_final", ""))
            final_texto = self._numero_con_color(
                final,
                color,
                bool(opciones.get("letras_numeros")),
                bool(opciones.get("cuadritos")),
            )
            if detallado:
                partes = [
                    self._token_item_copiado(item, opciones, detallado=True)
                    for item in analisis.get("detalle_visual", [])
                ]
                formula = " + ".join(partes)
                if formula:
                    lineas.append(f"{palabra}= {formula}={final_texto}")
                    continue
            lineas.append(f"{palabra}={final_texto}")

        if not lineas:
            return "Resultado por palabra:\nSin palabras para copiar."

        if detallado:
            return "\n".join(lineas)
        return " | ".join(lineas)

    def _texto_resumen(self, opciones=None):
        if not self.resultado:
            return ""

        incluir_encabezado = opciones is None
        opciones = opciones or self._opciones_copiado_base()
        solo_palabras = bool(opciones.get("solo_palabras")) and not bool(opciones.get("todo"))
        mostrar_detalle = not solo_palabras and bool(opciones.get("todo"))
        secciones = []

        referencia = self._titulo_resultado()
        texto_limpio = self.resultado.get("texto_limpio", "")
        texto = texto_limpio if referencia == "Análisis de colores" else f"{referencia}\n{texto_limpio}"
        leyenda = self._leyenda_colores_copiado(opciones)
        if leyenda:
            secciones.append(leyenda)
        if mostrar_detalle or solo_palabras or opciones.get("resultados"):
            secciones.append(f"Texto analizado:\n{texto}")

        if mostrar_detalle or solo_palabras:
            secciones.append(self._texto_palabras_copiado(opciones))

        if opciones.get("resultados"):
            secciones.append(self._texto_resultados_copiado(opciones))

        if not secciones:
            secciones.append(f"Texto analizado:\n{texto}")

        contenido = "\n\n".join(secciones)
        if incluir_encabezado:
            return "CÓDIGO ESCONDIDO 19 - COLORES\n\n" + contenido
        return contenido

    def abrir_opciones_copiado(self, e=None):
        if not self.resultado:
            self._snack("Primero realiza un análisis.")
            return

        opciones_iniciales = self._opciones_copiado_base()

        def casilla(etiqueta, valor):
            return ft.Checkbox(
                label=ft.Text(
                    etiqueta,
                    size=13,
                    color=ft.Colors.ON_SURFACE,
                    no_wrap=False,
                ),
                value=valor,
            )

        check_letras = casilla(
            "Letras junto a números", opciones_iniciales["letras_numeros"]
        )
        check_resultados = casilla(
            "Incluir análisis primario, secundario y terciario",
            opciones_iniciales["resultados"],
        )
        check_sumas = casilla(
            "Incluir suma de números", opciones_iniciales["sumas"]
        )
        check_cuadritos = casilla(
            "Cuadritos de colores", opciones_iniciales["cuadritos"]
        )
        check_palabras = casilla(
            "Solo resultado palabra por palabra",
            opciones_iniciales["solo_palabras"],
        )
        check_todo = casilla("Todo", opciones_iniciales["todo"])
        preview = ft.Text(
            self._texto_resumen(opciones_iniciales),
            size=12,
            color=ft.Colors.ON_SURFACE_VARIANT,
            selectable=True,
        )

        def leer_opciones():
            return {
                "letras_numeros": bool(check_letras.value),
                "resultados": bool(check_resultados.value),
                "sumas": bool(check_sumas.value),
                "cuadritos": bool(check_cuadritos.value),
                "solo_palabras": bool(check_palabras.value),
                "todo": bool(check_todo.value),
            }

        def refrescar(e=None):
            opciones = leer_opciones()
            preview.value = self._texto_resumen(opciones)
            try:
                self.page.update()
            except Exception:
                pass

        def cambiar_todo(e=None):
            activar = bool(check_todo.value)
            check_letras.value = activar
            check_resultados.value = activar
            check_sumas.value = activar
            check_cuadritos.value = activar
            check_palabras.value = activar
            refrescar()

        def cambiar_opcion(e=None):
            check_todo.value = all(
                bool(c.value)
                for c in (check_letras, check_resultados, check_sumas, check_cuadritos, check_palabras)
            )
            refrescar()

        for check in (check_letras, check_resultados, check_sumas, check_cuadritos, check_palabras):
            check.on_change = cambiar_opcion
        check_todo.on_change = cambiar_todo

        def cerrar(e=None):
            cerrar_dialogo(self.page, dialog)

        def copiar(e=None):
            texto = self._texto_resumen(leer_opciones())
            cerrar_dialogo(self.page, dialog)
            copiar_al_portapapeles(self.page, texto)

        ancho_disponible = getattr(self.page, "width", None) or 600
        ancho_dialogo = max(260, min(520, ancho_disponible - 80))
        dialog = ft.AlertDialog(
            title=ft.Text("Forma de copiado"),
            content=ft.Container(
                width=ancho_dialogo,
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    controls=[
                        ft.Column(
                            tight=True,
                            spacing=0,
                            controls=[
                                check_letras,
                                check_resultados,
                                check_sumas,
                                check_cuadritos,
                                check_palabras,
                                check_todo,
                            ],
                        ),
                        ft.Container(
                            height=220,
                            padding=10,
                            border=ft.Border.all(1, PERLA_BORDE),
                            border_radius=8,
                            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                            content=ft.Column(
                                scroll=ft.ScrollMode.AUTO,
                                controls=[preview],
                            ),
                        ),
                    ],
                ),
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=cerrar),
                ft.ElevatedButton("Copiar", icon=ft.Icons.CONTENT_COPY, on_click=copiar),
            ],
        )
        mostrar_dialogo(self.page, dialog)

    def _snack(self, mensaje):
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(mensaje),
            behavior=ft.SnackBarBehavior.FLOATING,
            margin=ft.Margin(left=18, top=0, right=18, bottom=72),
            show_close_icon=True,
        )
        self.page.snack_bar.open = True
        self.page.update()
