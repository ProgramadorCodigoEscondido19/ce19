# Router visual unificado - Camino 2
import flet as ft

from core.error_logger import registrar_error, ruta_log
from services.app_config_service import AppConfigService
from services.app_paths import AppPaths
from services.rutas_service import RutasService
from ui.apariencia import Apariencia
from ui.desplazamiento import desplazar_con_flecha
from ui.dialogos import dialogos_activos

from ui.tema import (
    BLANCO,
    FONDO_APP,
    FONDO_APP_IMAGEN,
    NARANJA,
    PERLA_BORDE,
    SUPERFICIE,
    TEXTO,
    TEXTO_MUTED,
    PURPURA,
    PURPURA_IOS,
    APP_VERSION,
    sol_icono,
    opacidad,
    sombra_color,
    sombra_suave,
)


class Router:
    RUTAS_POR_NIVEL = {
        1: {"inicio", "biblia", "aro_arcoiris", "tiempo", "ajustes"},
        2: {"inicio", "biblia", "aro_arcoiris", "calculadora", "tiempo", "ajustes"},
        3: {"inicio", "pizarra", "colores", "biblia", "aro_arcoiris", "tiempo", "calculadora", "ajustes"},
        4: {"inicio", "pizarra", "colores", "biblia", "aro_arcoiris", "tiempo", "calculadora", "ajustes"},
    }

    # Las vistas consultan estas capacidades para proteger sus acciones, no solo
    # para ocultar botones del menú.
    CAPACIDADES_POR_NIVEL = {
        "inicio_diccionarios": 4,
        "inicio_comparar": 4,
        "biblia_editar": 3,
        "biblia_color": 1,
        "biblia_marcas": 1,
        "biblia_cordero": 1,
        "tiempo_consultar": 3,
        "tiempo_guardar": 3,
        "calculadora_suma_biblia": 3,
    }

    def __init__(self, page, nivel=4):
        self.page = page
        self.apariencia = Apariencia(page, self._aplicar_apariencia)
        self.nivel = max(1, min(4, int(nivel or 4)))
        self.vistas = {}
        self.fabricas_vistas = {}
        self.root = None
        self.on_cambiar_nivel = None
        self.ruta_actual = None
        self._refrescando = False
        self._ultimo_modo_movil = self._es_movil()
        self.menu_lateral_abierto = not self._ultimo_modo_movil
        self._menu_superior = None
        self._contenido_teclado = None
        self._teclado_desplazamiento = None
        self.orden_rutas = RutasService.orden()
        self.orden_navegacion = RutasService.orden_navegacion()
        self.orden_navegacion_principal = [
            ruta for ruta in self.orden_navegacion if ruta != "pizarra"
        ]
        self.meta_rutas = {ruta: (RutasService.label(ruta), RutasService.icono(ruta)) for ruta in self.orden_rutas}
        self.meta_rutas["ajustes"] = ("Ajustes", ft.Icons.SETTINGS)

    def puede_acceder(self, ruta):
        return ruta == "actualizacion" or ruta in self.RUTAS_POR_NIVEL.get(
            self.nivel, self.RUTAS_POR_NIVEL[4],
        )

    def tiene_capacidad(self, capacidad):
        nivel_requerido = self.CAPACIDADES_POR_NIVEL.get(capacidad, 4)
        return self.nivel >= nivel_requerido

    def rutas_bloqueadas(self):
        return [ruta for ruta in self.orden_rutas if not self.puede_acceder(ruta)]

    def cambiar_nivel(self, e=None):
        if callable(self.on_cambiar_nivel):
            self.on_cambiar_nivel()

    def _avisar_bloqueo(self, ruta):
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(f"{RutasService.label(ruta)} requiere un nivel superior."),
            behavior=ft.SnackBarBehavior.FLOATING,
            show_close_icon=True,
        )
        self.page.snack_bar.open = True
        try:
            self.page.update()
        except (RuntimeError, AssertionError):
            pass

    def registrar_lazy(self, nombre, fabrica):
        self.vistas[nombre] = None
        self.fabricas_vistas[nombre] = fabrica

    def _obtener_vista_registrada(self, ruta):
        if ruta not in self.vistas:
            return None

        vista = self.vistas.get(ruta)
        if vista is None and ruta in self.fabricas_vistas:
            vista = self.fabricas_vistas[ruta]()
            self.vistas[ruta] = vista

        return vista

    @property
    def activo(self):
        return self.ruta_actual

    def iniciar(self, ruta):
        self.ruta_actual = ruta
        vista = None
        try:
            vista = self._obtener_vista_registrada(ruta)
        except Exception as error:
            registrar_error("Router.iniciar.crear_vista", error, f"ruta={ruta}")

        if vista is not None and hasattr(vista, "on_enter"):
            try:
                vista.on_enter()
            except Exception as error:
                registrar_error("Router.iniciar", error, f"ruta={ruta}")
        self.cargar_vista(ruta)
        ejecutar = getattr(self.page, "run_task", None)
        if callable(ejecutar):
            ejecutar(self.apariencia.restaurar)

    def abrir_vistas(self, e=None):
        if self._es_movil() and self.menu_lateral_abierto:
            self.menu_lateral_abierto = False
            self.refrescar()
        self.apariencia.abrir(e)

    def _aplicar_apariencia(self, cambio_noche):
        noche = self.apariencia.noche
        self.page.theme_mode = ft.ThemeMode.DARK if noche else ft.ThemeMode.LIGHT
        self.page.bgcolor = "#151219" if noche else FONDO_APP
        if self.root is not None:
            self.root.color_filter = self.apariencia.filtro()
            if cambio_noche:
                self.refrescar()
        self.page.update()

    def navegar(self, ruta):
        if not self.puede_acceder(ruta):
            if self.page.navigation_bar and self.ruta_actual in self.orden_navegacion:
                self.page.navigation_bar.selected_index = self.orden_navegacion.index(self.ruta_actual)
            self._avisar_bloqueo(ruta)
            return

        if self._es_movil() and self.menu_lateral_abierto:
            self.menu_lateral_abierto = False

        ruta_anterior = self.ruta_actual
        if ruta != ruta_anterior:
            vista_anterior = self.vistas.get(ruta_anterior)
            salir = getattr(vista_anterior, "on_leave", None)
            if callable(salir):
                try:
                    salir()
                except Exception as error:
                    registrar_error("Router.navegar.on_leave", error, f"ruta={ruta_anterior}")
        self.ruta_actual = ruta

        # Persistir ruta en el navegador para restaurar al refrescar
        try:
            self.page.client_storage.set("ce19_ultima_ruta", ruta)
        except Exception:
            pass

        if self.page.navigation_bar and ruta in self.orden_navegacion:
            self.page.navigation_bar.selected_index = self.orden_navegacion.index(ruta)

        vista = None
        try:
            vista = self._obtener_vista_registrada(ruta)
        except Exception as error:
            registrar_error("Router.navegar.crear_vista", error, f"ruta={ruta}")

        if ruta != ruta_anterior and vista is not None and hasattr(vista, "on_enter"):
            try:
                vista.on_enter()
            except Exception as error:
                registrar_error("Router.navegar.on_enter", error, f"ruta={ruta}")

        self.cargar_vista(ruta)

    def cargar_vista(self, ruta):
        if ruta not in self.vistas:
            self._montar_contenido(self._vista_error(
                "Vista no encontrada", f"No existe una vista registrada con el nombre: {ruta}",
            ))
            return

        try:
            vista = self._obtener_vista_registrada(ruta)
            if vista is None:
                raise RuntimeError(f"No existe una vista registrada con el nombre: {ruta}")
            contenido = vista.obtener_vista()
        except Exception as error:
            registrar_error("Router.cargar_vista", error, f"ruta={ruta}")
            contenido = self._vista_error("La vista no pudo cargarse", f"{error}\n\nSe guardó el detalle en: {ruta_log()}")

        self._montar_contenido(contenido)

    def _montar_contenido(self, contenido):
        marco = self._envolver_en_marco(contenido)
        if self._teclado_desplazamiento is None:
            self._teclado_desplazamiento = ft.KeyboardListener(
                expand=True, autofocus=True, content=marco,
                on_key_down=self._desplazar_con_flechas,
                on_key_repeat=self._desplazar_con_flechas,
            )
        else:
            self._teclado_desplazamiento.content = marco
        self.root.content = self._teclado_desplazamiento
        self._actualizar_root()

    def _actualizar_root(self):
        try:
            self.root.update()
        except (RuntimeError, AssertionError):
            try:
                self.page.update()
            except Exception:
                pass

    def _vista_error(self, titulo, detalle):
        return ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            padding=24,
            content=ft.Container(
                width=650,
                padding=26,
                bgcolor=SUPERFICIE,
                border=ft.Border.all(1, PERLA_BORDE),
                border_radius=28,
                shadow=sombra_suave(0.10, 30, 1, 10),
                content=ft.Column(
                    tight=True,
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, size=46, color=NARANJA),
                        ft.Text(titulo, size=24, weight=ft.FontWeight.BOLD, color=TEXTO, text_align=ft.TextAlign.CENTER),
                        ft.Text(detalle, size=13, color=TEXTO_MUTED, text_align=ft.TextAlign.CENTER, selectable=True),
                        ft.ElevatedButton("Volver a Inicio", icon=ft.Icons.HOME, bgcolor=PURPURA_IOS, color=BLANCO, on_click=lambda e: self.navegar("inicio")),
                    ],
                ),
            ),
        )

    def _ancho(self):
        ancho = getattr(self.page, "width", None)
        ancho_ventana = None
        if hasattr(self.page, "window"):
            ancho_ventana = getattr(self.page.window, "width", None)
        anchos = [
            valor
            for valor in (ancho, ancho_ventana)
            if isinstance(valor, (int, float)) and valor > 0
        ]
        return min(anchos) if anchos else 1200

    def _es_movil(self):
        return self._ancho() < 700

    @property
    def usa_barra_superior(self):
        if self._es_movil():
            return False
        plataforma = getattr(self.page, "platform", None)
        if not getattr(self.page, "web", False):
            return plataforma == ft.PagePlatform.WINDOWS
        return plataforma not in {ft.PagePlatform.ANDROID, ft.PagePlatform.IOS}

    def _deseleccionar_vista_actual(self, e=None):
        vista = self.vistas.get(self.ruta_actual)
        metodo = getattr(vista, "deseleccionar_actual", None)

        if not callable(metodo):
            return

        try:
            metodo(e)
        except Exception as error:
            registrar_error("Router.deseleccionar_vista_actual", error, f"ruta={self.ruta_actual}")

    async def _desplazar_con_flechas(self, evento):
        tecla = evento.key.lower().replace(" ", "")
        if tecla not in {"arrowleft", "left", "arrowright", "right", "arrowup", "up", "arrowdown", "down"}:
            return
        if (
            dialogos_activos(self.page)
            or any(getattr(control, "data", None) == "biblia_flotante" for control in self.page.overlay)
            or (self._es_movil() and self.menu_lateral_abierto)
        ):
            return
        if tecla in {"arrowleft", "left", "arrowright", "right"}:
            if self.ruta_actual == "biblia" and "biblia" in self.vistas:
                self.vistas["biblia"].teclado_capitulos(tecla)
        else:
            await desplazar_con_flecha(evento, self._contenido_teclado)

    def _envolver_en_marco(self, contenido):
        self._actualizar_barra_inferior()

        es_movil = self._es_movil()
        barra_superior = self.usa_barra_superior
        if not barra_superior:
            self._menu_superior = None
        if es_movil != self._ultimo_modo_movil:
            self._ultimo_modo_movil = es_movil
            self.menu_lateral_abierto = not es_movil
        preferencias = AppConfigService.leer_json(AppPaths.CONFIG_APP, {})
        mostrar_fondo = preferencias.get("fondo_decorativo", True) if isinstance(preferencias, dict) else True
        padding = 4 if es_movil else 10
        bottom_padding = 6 if es_movil else 10
        self._contenido_teclado = contenido
        contenido_principal = ft.Container(
            expand=True,
            padding=ft.Padding(
                left=4 if es_movil else (20 if barra_superior else 10),
                top=4 if es_movil or barra_superior else 10,
                right=4 if es_movil else (22 if barra_superior else 12),
                bottom=4 if es_movil else 10,
            ),
            content=ft.Column(
                expand=True,
                spacing=10,
                controls=[ft.Container(expand=True, content=contenido)],
            ),
        )

        if barra_superior:
            contenido_responsivo = ft.Column(
                expand=True,
                spacing=0,
                controls=[self._barra_superior(), contenido_principal],
            )
        elif es_movil:
            capas_movil = [contenido_principal]
            if self.menu_lateral_abierto:
                capas_movil.extend(
                    [
                        ft.Container(
                            expand=True,
                            bgcolor=opacidad(0.28, "#000000"),
                            on_click=self._alternar_menu_lateral,
                        ),
                        ft.Container(
                            left=0,
                            top=0,
                            bottom=0,
                            width=220,
                            content=self._menu_lateral(),
                        ),
                    ]
                )
            else:
                menu_integrado = self.ruta_actual in {"biblia", "aro_arcoiris"}
                if not menu_integrado:
                    capas_movil.append(
                        ft.Container(
                            left=8,
                            top=8,
                            width=44,
                            height=44,
                            bgcolor="#27212D" if self.apariencia.noche else opacidad(0.96, BLANCO),
                            border=ft.Border.all(1, opacidad(0.78, PERLA_BORDE)),
                            border_radius=14,
                            shadow=sombra_suave(0.08, 12, 0, 3),
                            content=ft.IconButton(
                                icon=ft.Icons.MENU,
                                tooltip="Abrir menú",
                                icon_color=PURPURA_IOS,
                                on_click=self._alternar_menu_lateral,
                            ),
                        )
                    )
            contenido_responsivo = ft.Stack(expand=True, controls=capas_movil)
        else:
            contenido_responsivo = ft.Row(
                expand=True,
                spacing=0,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[self._menu_lateral(), contenido_principal],
            )

        return ft.Container(
            expand=True,
            content=ft.Stack(
                expand=True,
                controls=[
                    ft.Container(
                        expand=True,
                        on_click=self._deseleccionar_vista_actual,
                        image=(
                            ft.DecorationImage(src=FONDO_APP_IMAGEN, fit=ft.BoxFit.COVER)
                            if mostrar_fondo and not self.apariencia.noche
                            else None
                        ),
                        bgcolor="#151219" if self.apariencia.noche else FONDO_APP,
                    ),

                    # Capa mínima para que el fondo sea fuerte,
                    # pero el contenido blanco no se mezcle.
                    ft.Container(
                        expand=True,
                        on_click=self._deseleccionar_vista_actual,
                        bgcolor=opacidad(0.06, FONDO_APP),
                    ),

                    ft.SafeArea(
                        expand=True,
                        minimum_padding=0,
                        content=ft.Container(
                            expand=True,
                            padding=ft.Padding(
                                left=0 if barra_superior else padding,
                                top=0 if barra_superior else padding,
                                right=0 if barra_superior else padding,
                                bottom=bottom_padding,
                            ),
                            content=contenido_responsivo,
                        ),
                    ),
                ],
            ),
        )

    def _estilo_boton_menu_superior(self):
        return ft.ButtonStyle(
            bgcolor=ft.Colors.TRANSPARENT,
            side=ft.BorderSide(0, ft.Colors.TRANSPARENT),
            shape=ft.RoundedRectangleBorder(radius=0),
            padding=0,
            overlay_color={
                ft.ControlState.HOVERED: opacidad(0.08, PURPURA_IOS),
                ft.ControlState.FOCUSED: opacidad(0.15, PURPURA_IOS),
                ft.ControlState.PRESSED: opacidad(0.18, PURPURA_IOS),
            },
            mouse_cursor=ft.MouseCursor.CLICK,
        )

    def _color_menu_superior(self, seleccionado):
        if seleccionado:
            return "#D9BDF8" if self.apariencia.noche else "#7144A6"
        return ft.Colors.ON_SURFACE_VARIANT

    def _contenido_menu_superior(self, etiqueta, icono, seleccionado, compacto,
                                  bloqueado=False, desplegable=False):
        color = self._color_menu_superior(seleccionado)
        controles = [
            ft.Icon(
                ft.Icons.BLOCK if bloqueado else icono,
                size=16,
                color=ft.Colors.ERROR if bloqueado else color,
            ),
        ]
        if not compacto:
            controles.append(ft.Text(
                etiqueta, size=12, color=color,
                weight=ft.FontWeight.W_600 if seleccionado else ft.FontWeight.NORMAL,
                max_lines=1,
                no_wrap=True,
            ))
        if desplegable:
            controles.append(ft.Icon(ft.Icons.KEYBOARD_ARROW_DOWN, size=16, color=color))
        return ft.Row(
            tight=True, spacing=5,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=controles,
        )

    def _pestana_menu_superior(self, boton, ancho, seleccionado):
        # El indicador ocupa el borde inferior de la pestaña, sin recuadros.
        return ft.Container(
            width=ancho,
            content=ft.Column(
                tight=True, spacing=0,
                controls=[
                    boton,
                    ft.Container(
                        height=3,
                        bgcolor=self._color_menu_superior(True) if seleccionado else ft.Colors.TRANSPARENT,
                    ),
                ],
            ),
        )

    def _opciones_menu_superior(self, compacto):
        # 657 px en total + márgenes: todas las etiquetas caben desde 700 px.
        anchos = {"inicio": 72, "colores": 96, "biblia": 108,
                  "aro_arcoiris": 86, "tiempo": 79, "calculadora": 65}
        opciones = []
        for ruta in self.orden_navegacion_principal:
            etiqueta, icono = self.meta_rutas[ruta]
            seleccionado = ruta == self.ruta_actual
            bloqueado = not self.puede_acceder(ruta)
            ancho = 48 if compacto else anchos[ruta]
            boton = ft.TextButton(
                width=ancho, height=35, tooltip=etiqueta,
                content=self._contenido_menu_superior(
                    etiqueta, icono, seleccionado, compacto, bloqueado=bloqueado,
                ),
                style=self._estilo_boton_menu_superior(),
                on_click=lambda e, destino=ruta: self.navegar(destino),
            )
            opciones.append(self._pestana_menu_superior(boton, ancho, seleccionado))

        otras = [
            ("Pizarra", self.meta_rutas["pizarra"][1], lambda e: self.navegar("pizarra")),
            ("Seleccionar nivel", ft.Icons.LAYERS_OUTLINED, self.cambiar_nivel),
            ("Ajustes", self.meta_rutas["ajustes"][1], lambda e: self.navegar("ajustes")),
            ("Actualizar app", self.meta_rutas["actualizacion"][1], lambda e: self.navegar("actualizacion")),
            ("Vistas", ft.Icons.VISIBILITY_OUTLINED, self.abrir_vistas),
        ]
        seleccionado = self.ruta_actual in {"pizarra", "ajustes", "actualizacion"}
        ancho = 56 if compacto else 151
        boton = ft.PopupMenuButton(
            width=ancho, height=35, padding=0, tooltip="Otras funciones",
            content=self._contenido_menu_superior(
                "Otras funciones", ft.Icons.MORE_HORIZ, seleccionado, compacto,
                desplegable=True,
            ),
            style=self._estilo_boton_menu_superior(),
            menu_position=ft.PopupMenuPosition.UNDER,
            bgcolor=ft.Colors.SURFACE,
            items=[
                ft.PopupMenuItem(
                    content=ft.Text(etiqueta, size=13), icon=icono,
                    on_click=accion,
                ) for etiqueta, icono, accion in otras
            ],
        )
        opciones.append(self._pestana_menu_superior(boton, ancho, seleccionado))
        return opciones

    def _barra_superior(self):
        compacto = self._ancho() < 700
        self._menu_superior = ft.Row(
            data=compacto, spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=self._opciones_menu_superior(compacto),
        )
        return ft.Container(
            bgcolor="#211B27" if self.apariencia.noche else BLANCO,
            padding=ft.Padding(left=10, top=0, right=10, bottom=0),
            border=ft.Border.only(bottom=ft.BorderSide(
                1, "#39303F" if self.apariencia.noche else "#E9E4EF",
            )),
            content=self._menu_superior,
        )

    def actualizar_barra_superior(self):
        menu = self._menu_superior
        compacto = self._ancho() < 700
        if menu is not None and menu.data != compacto:
            menu.controls = self._opciones_menu_superior(compacto)
            menu.data = compacto
            menu.update()

    def _menu_lateral(self):
        compacto = not self.menu_lateral_abierto
        es_movil = self._es_movil()
        ancho = (64 if es_movil else 78) if compacto else (220 if es_movil else 236)
        return ft.Container(
            width=ancho,
            expand=False,
            padding=ft.Padding(left=6, top=8, right=6, bottom=8),
            bgcolor="#211B27" if self.apariencia.noche else opacidad(0.98, BLANCO),
            border=ft.Border.only(right=ft.BorderSide(1, opacidad(0.78, PERLA_BORDE))),
            content=ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    self._encabezado_menu(compacto),
                    ft.Divider(height=8, color=opacidad(0.65, PERLA_BORDE)),
                    ft.Column(
                        spacing=4,
                        controls=[
                            self._item_menu(ruta, compacto)
                            for ruta in self.orden_navegacion_principal
                        ],
                    ),
                    ft.Container(expand=True),
                    self._seccion_otras_funciones(compacto),
                    ft.Text(
                        f"v{APP_VERSION}",
                        visible=not compacto,
                        size=10,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )

    def _encabezado_menu(self, compacto):
        boton_toggle = ft.IconButton(
            icon=ft.Icons.MENU if compacto else ft.Icons.CLOSE,
            tooltip="Abrir otras funciones" if compacto else "Cerrar menú",
            icon_color=ft.Colors.ON_SURFACE_VARIANT,
            on_click=self._alternar_menu_lateral,
        )

        if compacto:
            return ft.Column(
                tight=True,
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    boton_toggle,
                    sol_icono(46),
                ],
            )

        return ft.Column(
            tight=True,
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(alignment=ft.MainAxisAlignment.END, controls=[boton_toggle]),
                sol_icono(48),
                ft.Text("Código Escondido", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE, text_align=ft.TextAlign.CENTER),
                ft.Text(f"Nivel {self.nivel}", size=11, color=PURPURA_IOS, weight=ft.FontWeight.BOLD),
            ],
        )

    def _seccion_otras_funciones(self, compacto):
        if compacto:
            return ft.Container(height=0, visible=False)

        controles = [
            ft.Text(
                "OTRAS FUNCIONES",
                size=10,
                color=ft.Colors.ON_SURFACE_VARIANT,
                weight=ft.FontWeight.BOLD,
                text_align=ft.TextAlign.CENTER,
            )
        ]
        controles.append(self._item_menu("pizarra", compacto=False))
        controles.append(
            self._item_accion_menu(
                "Seleccionar nivel",
                ft.Icons.LAYERS_OUTLINED,
                self.cambiar_nivel,
            )
        )
        controles.append(self._item_menu("ajustes", compacto=False))
        controles.append(self._item_menu("actualizacion", compacto=False))
        controles.append(self._item_accion_menu("Vistas", ft.Icons.VISIBILITY_OUTLINED, self.abrir_vistas))
        return ft.Column(spacing=4, controls=controles)

    def _item_accion_menu(self, label, icono, on_click):
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=on_click,
            content=ft.Container(
                height=42,
                padding=ft.Padding(left=10, top=0, right=10, bottom=0),
                border_radius=8,
                content=ft.Row(
                    spacing=10,
                    controls=[
                        ft.Icon(icono, size=20, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(label, size=13, color=ft.Colors.ON_SURFACE),
                    ],
                ),
            ),
        )

    def _item_menu(self, ruta, compacto=False):
        label, icono = self.meta_rutas[ruta]
        bloqueado = not self.puede_acceder(ruta)
        seleccionado = ruta == self.ruta_actual
        fondo = ft.Colors.SECONDARY_CONTAINER if seleccionado else ft.Colors.TRANSPARENT
        borde = opacidad(0.95, PERLA_BORDE) if seleccionado else ft.Colors.TRANSPARENT

        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=lambda e, r=ruta: self.navegar(r),
            content=ft.Container(
                height=42,
                padding=ft.Padding(left=10, top=0, right=10, bottom=0),
                bgcolor=fondo,
                border=ft.Border.all(1, borde),
                border_radius=8,
                shadow=sombra_color(PURPURA, 0.08, 12, 3) if seleccionado else None,
                content=ft.Row(
                    spacing=10,
                    alignment=ft.MainAxisAlignment.CENTER if compacto else ft.MainAxisAlignment.START,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                    ft.Icon(
                        ft.Icons.BLOCK if bloqueado else icono,
                        size=20,
                        color=ft.Colors.ERROR if bloqueado else ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.Text(
                        label,
                        visible=not compacto,
                        size=13,
                        weight=ft.FontWeight.BOLD if seleccionado else ft.FontWeight.NORMAL,
                        color=ft.Colors.ERROR if bloqueado else ft.Colors.ON_SURFACE,
                    ),
                    ],
                ),
            ),
        )

    def _alternar_menu_lateral(self, e=None):
        if self.usa_barra_superior:
            return
        self.menu_lateral_abierto = not self.menu_lateral_abierto
        self.refrescar()

    def alternar_menu_lateral(self, e=None):
        """Acción pública para vistas que integran el botón del menú."""
        self._alternar_menu_lateral(e)

    def _actualizar_barra_inferior(self):
        # La barra lateral reemplaza la navegación inferior en todas las vistas.
        if not self.page.navigation_bar:
            return
        if self.page.navigation_bar.visible:
            self.page.navigation_bar.visible = False
            try:
                self.page.update()
            except (RuntimeError, AssertionError):
                pass

    def refrescar(self):
        if self._refrescando or self.root is None or self.ruta_actual is None:
            return
        self._refrescando = True
        try:
            self.cargar_vista(self.ruta_actual)
        finally:
            self._refrescando = False
