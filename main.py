import flet as ft

from router import Router
from services.app_config_service import AppConfigService
from services.app_paths import AppPaths
from services.app_startup_service import AppStartupService
from ui.intro import construir_intro
from ui.tema import APP_NAME, DORADO, PERLA_PANEL, PURPURA_INICIAL, PURPURA_IOS, sol_icono


FONDO_REGION_MARRON = "#5F3A2C"
MARRON_ACENTO = "#87543D"
CHOCOLATE_NIVEL = "#321B11"
NIVEL_TARJETAS = {
    1: {
        "imagen": "nivel_1.png",
        "fondo": CHOCOLATE_NIVEL,
        "borde": "#E5AF48",
        "halo": "#F4C95D",
        "texto": "#F8E3A4",
    },
    2: {
        "imagen": "nivel_2.png",
        "fondo": CHOCOLATE_NIVEL,
        "borde": "#D7A044",
        "halo": "#FFD978",
        "texto": "#F4D992",
    },
    3: {
        "imagen": "nivel_3.png",
        "fondo": CHOCOLATE_NIVEL,
        "borde": "#B8863B",
        "halo": "#EBC46C",
        "texto": "#F0D08A",
    },
    4: {
        "imagen": "nivel_4.png",
        "fondo": CHOCOLATE_NIVEL,
        "borde": "#D9A94A",
        "halo": "#8DC7F8",
        "texto": "#E7C879",
    },
}


COLORES_BANDERAS = {
    "Argentina": ("#75AADB", "#FFFFFF", "#75AADB"),
    "Bolivia": ("#D52B1E", "#F9E300", "#007A33"),
    "Chile": ("#0039A6", "#FFFFFF", "#D52B1E"),
    "Colombia": ("#FCD116", "#003893", "#CE1126"),
    "Costa Rica": ("#002B7F", "#FFFFFF", "#CE1126", "#FFFFFF", "#002B7F"),
    "Cuba": ("#002A8F", "#FFFFFF", "#CE1126"),
    "Ecuador": ("#FCD116", "#003893", "#CE1126"),
    "El Salvador": ("#0F47AF", "#FFFFFF", "#0F47AF"),
    "Guatemala": ("#4AB3E7", "#FFFFFF", "#4AB3E7"),
    "Guinea Ecuatorial": ("#FFFFFF", "#009B3A", "#E32118"),
    "Honduras": ("#0073CF", "#FFFFFF", "#0073CF"),
    "Mexico": ("#006847", "#FFFFFF", "#CE1126"),
    "Nicaragua": ("#0067C6", "#FFFFFF", "#0067C6"),
    "Panama": ("#FFFFFF", "#D21034", "#005293"),
    "Paraguay": ("#D52B1E", "#FFFFFF", "#0038A8"),
    "Peru": ("#D91023", "#FFFFFF", "#D91023"),
    "Republica Dominicana": ("#002D62", "#FFFFFF", "#CE1126"),
    "Uruguay": ("#FFFFFF", "#0F47AF", "#FFFFFF"),
    "Venezuela": ("#FCD116", "#003893", "#CE1126"),
}

COLORES_BANDERAS["Espa\u00f1a"] = ("#AA151B", "#F1BF00", "#AA151B")

CONTINENTES_DISPONIBLES = {
    "Am\u00e9rica": {
        "icono": ft.Icons.PUBLIC,
        "paises": {
            "Argentina", "Bolivia", "Chile", "Colombia", "Costa Rica", "Cuba", "Ecuador",
            "El Salvador", "Guatemala", "Honduras", "Mexico", "Nicaragua", "Panama",
            "Paraguay", "Peru", "Republica Dominicana", "Uruguay", "Venezuela",
        },
    },
    "Europa": {"icono": ft.Icons.LANGUAGE, "paises": {"Espa\u00f1a"}},
    "\u00c1frica": {"icono": ft.Icons.LANGUAGE, "paises": {"Guinea Ecuatorial"}},
}

CONTINENTES_BLOQUEADOS = ("Asia", "Ocean\u00eda")

# Cada grupo representa una version de idioma. Las banderas se agrupan para
# que elegir una version no dependa de un pais puntual.
IDIOMAS_CONTINENTE = {
    "Am\u00e9rica": [
        {
            "codigo": "es",
            "nombre": "Espa\u00f1ol",
            "paises": (
                "Argentina", "Bolivia", "Chile", "Colombia", "Costa Rica", "Cuba", "Ecuador",
                "El Salvador", "Guatemala", "Honduras", "Mexico", "Nicaragua", "Panama",
                "Paraguay", "Peru", "Republica Dominicana", "Uruguay", "Venezuela",
            ),
            "disponible": True,
        },
    ],
    "Europa": [
        {"codigo": "es", "nombre": "Espa\u00f1ol", "paises": ("Espa\u00f1a",), "disponible": True},
    ],
    "\u00c1frica": [
        {"codigo": "es", "nombre": "Espa\u00f1ol", "paises": ("Guinea Ecuatorial",), "disponible": True},
    ],
}

# Cada vista usa un recorte propio del mapa mundial. Asi el continente ocupa
# el espacio de lectura y los marcadores no compiten con el resto del mundo.
VISTAS_MAPA_CONTINENTE = {
    "Am\u00e9rica": {"src": "mapa_america.svg", "marco": (0.028, 0.431, 0.069, 1.000), "proporcion": 1.8},
    "Europa": {"src": "mapa_europa.svg", "marco": (0.431, 0.625, 0.069, 0.379), "proporcion": 1.8},
    "\u00c1frica": {"src": "mapa_africa.svg", "marco": (0.417, 0.681, 0.324, 0.848), "proporcion": 1.8},
    "Asia": {"src": "mapa_asia.svg", "marco": (0.0, 1.0, 0.0, 1.0), "proporcion": 1.8},
    "Ocean\u00eda": {"src": "mapa_oceania.svg", "marco": (0.0, 1.0, 0.0, 1.0), "proporcion": 1.8},
}

BANDERAS_IMAGEN = {
    "Cuba": "banderas/cuba.png",
    "Chile": "banderas/chile.png",
    "Republica Dominicana": "banderas/republica_dominicana.png",
}

NOMBRES_PAISES = {
    "Espana": "Espa\u00f1a",
    "Mexico": "M\u00e9xico",
    "Panama": "Panam\u00e1",
    "Peru": "Per\u00fa",
    "Republica Dominicana": "Rep\u00fablica Dominicana",
}

def main(page: ft.Page):
    AppStartupService.configurar_page(page)
    page.bgcolor = PURPURA_INICIAL

    root = ft.Container(expand=True, clip_behavior=ft.ClipBehavior.HARD_EDGE)
    page.add(root)

    app_iniciada = {"valor": False}
    selector_niveles_activo = {"valor": False}
    router_actual = {"valor": None}
    configuracion_region = AppConfigService.leer_json(AppPaths.CONFIG_APP, {}) or {}
    region_guardada = configuracion_region.get("region", {})
    idioma_seleccionado = {"valor": region_guardada.get("idioma", "")}
    continente_seleccionado = {"valor": None}

    def iniciar_app(nivel=4):
        if app_iniciada["valor"]:
            router = router_actual["valor"]
            if router is not None:
                selector_niveles_activo["valor"] = False
                router.nivel = nivel
                AppStartupService.crear_navigation_bar(page, router)
                router.navegar("inicio")
            return

        app_iniciada["valor"] = True

        try:
            AppStartupService.preparar_estructura_base()

            router = Router(page, nivel=nivel)
            router.root = root
            router.on_cambiar_nivel = mostrar_selector_niveles
            router_actual["valor"] = router
            selector_niveles_activo["valor"] = False

            AppStartupService.registrar_vistas(router, page)
            AppStartupService.crear_navigation_bar(page, router)

            # Restaurar última ruta visitada si existe en client_storage
            try:
                ultima_ruta = page.client_storage.get("ce19_ultima_ruta")
            except Exception:
                ultima_ruta = None
            ruta_inicio = ultima_ruta if (ultima_ruta and router.puede_acceder(ultima_ruta)) else "inicio"
            router.iniciar(ruta_inicio)
            AppStartupService.precalentar_biblia(page)

            ultimo_modo = {"movil": router._es_movil()}

            def adaptar_al_tamano(e=None):
                if selector_niveles_activo["valor"]:
                    return
                modo_movil = router._es_movil()
                if modo_movil != ultimo_modo["movil"]:
                    ultimo_modo["movil"] = modo_movil
                    router.menu_lateral_abierto = not modo_movil
                    router.refrescar()
                else:
                    router._actualizar_barra_inferior()

            page.on_resize = adaptar_al_tamano

        except Exception as error:
            AppStartupService.pantalla_error(
                root,
                "No se pudo iniciar la app",
                error,
            )

        page.update()

    def mostrar_selector_pais(e=None):
        """Configura la region inicial sin cambiar la Biblia ni los datos locales."""
        selector_niveles_activo["valor"] = True
        if page.navigation_bar:
            page.navigation_bar.visible = False

        ancho_pantalla = getattr(page, "width", None) or 1000
        es_movil = ancho_pantalla < 700
        continente_actual = continente_seleccionado["valor"]
        # En la segunda etapa el mapa funciona como referencia del continente:
        # debe verse entero y dejar espacio inmediato para elegir el idioma.
        ancho_mapa = (
            max(250, int(ancho_pantalla) - 48)
            if es_movil
            else (500 if continente_actual else 720)
        )
        # Los mapas generados tienen una proporcion 2:1. Se conserva siempre
        # para que no se estiren al mostrar un continente ampliado.
        proporcion_mapa = VISTAS_MAPA_CONTINENTE.get(continente_actual, {}).get("proporcion", 2)
        alto_mapa = max(125, int(ancho_mapa / proporcion_mapa))
        # El selector debe dejar siempre a la vista la acción final. Si la
        # ventana es baja, reducimos el mapa sin alterar su proporcion.
        alto_pantalla = getattr(page, "height", None) or 720
        alto_maximo_mapa = max(180 if es_movil else 250, int(alto_pantalla) - (390 if es_movil else 360))
        if alto_mapa > alto_maximo_mapa:
            alto_mapa = alto_maximo_mapa
            ancho_mapa = int(alto_mapa * proporcion_mapa)

        def adaptar_selector_pais(evento=None):
            if selector_niveles_activo["valor"]:
                mostrar_selector_pais()

        page.on_resize = adaptar_selector_pais

        def seleccionar_idioma(codigo):
            idioma_seleccionado["valor"] = codigo
            construir_pantalla()

        def seleccionar_continente(nombre):
            continente_seleccionado["valor"] = nombre
            idioma_seleccionado["valor"] = ""
            # Reconstruye la etapa con medidas nuevas para que el continente
            # seleccionado use toda la superficie disponible.
            mostrar_selector_pais()

        def volver_a_continentes(evento=None):
            continente_seleccionado["valor"] = None
            idioma_seleccionado["valor"] = ""
            mostrar_selector_pais()

        def bandera_pais(nombre, ancho=24, alto=15):
            imagen_bandera = BANDERAS_IMAGEN.get(nombre)
            if imagen_bandera:
                return ft.Container(
                    width=ancho,
                    height=alto,
                    border_radius=3,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    border=ft.Border.all(1, "#D8CBDD"),
                    content=ft.Image(src=imagen_bandera, fit=ft.BoxFit.FILL),
                )
            colores = COLORES_BANDERAS.get(nombre, ("#AA151B", "#F1BF00", "#AA151B"))
            verticales = {"Mexico", "Peru", "Guatemala"}
            if nombre in verticales:
                contenido = ft.Row(
                    spacing=0,
                    controls=[ft.Container(expand=True, bgcolor=color) for color in colores],
                )
            elif nombre == "Panama":
                contenido = ft.Column(
                    spacing=0,
                    controls=[
                        ft.Row(spacing=0, expand=True, controls=[ft.Container(expand=True, bgcolor="#FFFFFF"), ft.Container(expand=True, bgcolor="#D21034")]),
                        ft.Row(spacing=0, expand=True, controls=[ft.Container(expand=True, bgcolor="#005293"), ft.Container(expand=True, bgcolor="#FFFFFF")]),
                    ],
                )
            elif nombre == "Republica Dominicana":
                contenido = ft.Column(
                    spacing=0,
                    controls=[
                        ft.Row(spacing=0, expand=True, controls=[ft.Container(expand=True, bgcolor="#002D62"), ft.Container(expand=True, bgcolor="#CE1126")]),
                        ft.Row(spacing=0, expand=True, controls=[ft.Container(expand=True, bgcolor="#CE1126"), ft.Container(expand=True, bgcolor="#002D62")]),
                    ],
                )
            else:
                alto_franja = max(2, alto // len(colores))
                contenido = ft.Column(
                    spacing=0,
                    controls=[ft.Container(height=alto_franja, bgcolor=color) for color in colores],
                )
            return ft.Container(
                width=ancho,
                height=alto,
                border_radius=3,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                border=ft.Border.all(1, "#D8CBDD"),
                content=contenido,
            )

        def continuar(e=None):
            idioma = idioma_seleccionado["valor"]
            if not idioma:
                return
            datos = AppConfigService.leer_json(AppPaths.CONFIG_APP, {}) or {}
            datos["region"] = {
                "pais": "",
                "continente": continente_seleccionado["valor"],
                "idioma": idioma,
                "biblia": "Reina Valera 1960",
            }
            AppConfigService.guardar_json(AppPaths.CONFIG_APP, datos)
            mostrar_selector_niveles()

        def ficha_continente(nombre, disponible=True):
            datos = CONTINENTES_DISPONIBLES.get(nombre, {})
            seleccionado = continente_seleccionado["valor"] == nombre
            return ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK if disponible else ft.MouseCursor.BASIC,
                on_tap=(lambda ev, n=nombre: seleccionar_continente(n)) if disponible else None,
                content=ft.Container(
                    width=150 if not es_movil else 128,
                    height=82 if es_movil else 92,
                    padding=10,
                    border_radius=14,
                    border=ft.Border.all(1.5, DORADO if seleccionado else "#E6D8EA"),
                    bgcolor="#FFF7DE" if seleccionado else "#FFFFFFB8",
                    alignment=ft.Alignment(0, 0),
                    content=ft.Column(
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=5,
                        controls=[
                        ft.Icon(datos.get("icono", ft.Icons.LOCK), size=22, color=PURPURA_IOS if disponible else "#9A8F9E"),
                        ft.Text(nombre, size=12 if es_movil else 13, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            f"{len(datos.get('paises', []))} pa\u00edses disponibles" if disponible else "Pr\u00f3ximamente",
                            size=9 if es_movil else 10,
                            color="#746879",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ],
                    ),
                ),
            )

        def grupo_idioma(datos):
            codigo = datos["codigo"]
            disponible = datos.get("disponible", False)
            seleccionado = idioma_seleccionado["valor"] == codigo
            color_borde = DORADO if seleccionado else (PURPURA_IOS if disponible else "#D8CDD9")
            return ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK if disponible else ft.MouseCursor.BASIC,
                on_tap=(lambda ev, c=codigo: seleccionar_idioma(c)) if disponible else None,
                content=ft.Container(
                    width=None if es_movil else 340,
                    padding=12,
                    border_radius=14,
                    bgcolor="#FFF9E9" if seleccionado else "#FFFFFF",
                    border=ft.Border.all(1.5, color_borde),
                    content=ft.Column(
                        tight=True,
                        spacing=8,
                        controls=[
                        ft.Row(
                            tight=True,
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.LANGUAGE if disponible else ft.Icons.LOCK, color=PURPURA_IOS if disponible else "#8D8393", size=19),
                                ft.Text(datos["nombre"], weight=ft.FontWeight.BOLD, size=14),
                                ft.Text("Disponible" if disponible else "Pr\u00f3ximamente", size=11, color="#746879"),
                            ],
                        ),
                        ft.Row(
                            wrap=True,
                            spacing=5,
                            run_spacing=5,
                            controls=[bandera_pais(nombre, ancho=22, alto=14) for nombre in datos.get("paises", ())],
                        ),
                        ],
                    ),
                ),
            )

        def construir_pantalla():
            idioma = idioma_seleccionado["valor"]
            continente = continente_seleccionado["valor"]
            vista_mapa = VISTAS_MAPA_CONTINENTE.get(continente)
            src_mapa = vista_mapa["src"] if vista_mapa else "mapa_mundo_hispano.svg"
            mapa_base = ft.Image(
                src=src_mapa,
                width=ancho_mapa,
                height=alto_mapa,
                fit=ft.BoxFit.FILL,
            )
            # InteractiveViewer deja el mapa en gris en algunos equipos. El
            # mapa se muestra a su tamano natural y el ListView principal
            # permite recorrerlo completo sin deformarlo.
            mapa = ft.Container(
                width=ancho_mapa,
                height=alto_mapa,
                bgcolor="#FCFAFD",
                border_radius=12,
                border=ft.Border.all(1, "#E5DAE9"),
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                content=mapa_base,
            )

            encabezado = ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                controls=[
                    ft.Row(
                        tight=True,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(ft.Icons.PUBLIC, color=PURPURA_IOS, size=27),
                            ft.Text(
                                "Elige una versi\u00f3n" if continente else "Elige tu continente",
                                size=23 if es_movil else 28,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ],
                    ),
                    ft.Text(
                        "Selecciona un idioma para configurar tu experiencia." if continente else "Primero elige el continente desde donde deseas continuar.",
                        size=11 if es_movil else 13,
                        color="#6E6374",
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            )

            seleccion = ft.Container(
                padding=10,
                border_radius=12,
                bgcolor="#F7EDF9",
                border=ft.Border.all(1, "#E7D6EC"),
                content=ft.Row(
                    tight=True,
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(ft.Icons.CHECK_CIRCLE if idioma else ft.Icons.INFO_OUTLINE, color=PURPURA_IOS, size=19),
                        ft.Text(
                            "Espa\u00f1ol seleccionado" if idioma else (
                                f"{continente} seleccionado. Elige una versi\u00f3n de idioma" if continente else "Selecciona un continente para continuar"
                            ),
                            size=12 if es_movil else 13,
                            weight=ft.FontWeight.W_500,
                        ),
                    ],
                ),
            )

            if continente:
                selector_paso = ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=9,
                    controls=[
                        ft.TextButton("Volver a continentes", icon=ft.Icons.ARROW_BACK, on_click=volver_a_continentes),
                        ft.Text("Versiones disponibles", size=13, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            "Las banderas reunidas usan la misma versión de idioma.",
                            size=11,
                            color="#746879",
                            text_align=ft.TextAlign.CENTER,
                        ),
                        ft.Column(
                            tight=True,
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[grupo_idioma(datos) for datos in IDIOMAS_CONTINENTE.get(continente, ())],
                        ),
                    ],
                )
            else:
                selector_paso = ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=9,
                    controls=[
                        ft.Text("Continentes", size=13, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            wrap=True,
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=9,
                            run_spacing=9,
                            controls=[
                                *[ficha_continente(nombre) for nombre in CONTINENTES_DISPONIBLES],
                                *[ficha_continente(nombre, disponible=False) for nombre in CONTINENTES_BLOQUEADOS],
                            ],
                        ),
                    ],
                )

            contenido_etapa = (
                ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                    controls=[mapa, selector_paso],
                )
                if es_movil or not continente
                else ft.Row(
                    tight=True,
                    spacing=24,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        mapa,
                        ft.Container(width=360, content=selector_paso),
                    ],
                )
            )

            estado_final = (
                ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                    controls=[seleccion],
                )
                if es_movil
                else ft.Row(
                    tight=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=16,
                    controls=[seleccion],
                )
            )

            panel = ft.Container(
                width=max(280, int(ancho_pantalla) - 20) if es_movil else (950 if continente else 900),
                padding=12 if es_movil else 18,
                bgcolor=PERLA_PANEL,
                border_radius=26,
                border=ft.Border.all(1, "#E7DBEB"),
                content=ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=14 if es_movil else 18,
                    controls=[
                        encabezado,
                        contenido_etapa,
                        estado_final,
                        *([
                            ft.ElevatedButton(
                                "Continuar",
                                icon=ft.Icons.ARROW_FORWARD,
                                bgcolor=PURPURA_IOS,
                                color=ft.Colors.WHITE,
                                on_click=continuar,
                            )
                        ] if idioma else []),
                    ],
                ),
            )

            root.content = ft.Container(
                expand=True,
                bgcolor=FONDO_REGION_MARRON,
                content=ft.ListView(
                    expand=True,
                    padding=10 if es_movil else 16,
                    spacing=0,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=[panel],
                        )
                    ],
                ),
            )
            page.update()

        construir_pantalla()

    def mostrar_selector_niveles(e=None):
        """Permite escoger un nivel antes de montar las vistas de la app."""
        selector_niveles_activo["valor"] = True
        if page.navigation_bar:
            page.navigation_bar.visible = False
        ancho = getattr(page, "width", None) or 900
        alto = getattr(page, "height", None) or 720
        es_movil = ancho < 700
        ventana_baja = alto < 760

        def adaptar_selector_niveles(evento=None):
            if selector_niveles_activo["valor"]:
                mostrar_selector_niveles()

        page.on_resize = adaptar_selector_niveles

        def tarjeta_nivel(nivel):
            estilo = NIVEL_TARJETAS[nivel]
            altura_tarjeta = 132 if ventana_baja else (154 if es_movil else 178)
            alto_imagen = 72 if ventana_baja else (86 if es_movil else 108)

            return ft.Container(
                expand=True,
                height=altura_tarjeta,
                padding=8 if es_movil else 10,
                border_radius=14,
                bgcolor=estilo["fondo"],
                border=ft.Border.all(1.4, estilo["borde"]),
                shadow=ft.BoxShadow(
                    blur_radius=20,
                    spread_radius=0,
                    color=ft.Colors.with_opacity(0.20, estilo["halo"]),
                    offset=ft.Offset(0, 5),
                ),
                content=ft.Column(
                    expand=True,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    spacing=6,
                    controls=[
                        ft.GestureDetector(
                            expand=True,
                            mouse_cursor=ft.MouseCursor.CLICK,
                            on_tap=lambda ev, n=nivel: elegir_nivel(n),
                            content=ft.Container(
                                expand=True,
                                border_radius=10,
                                alignment=ft.Alignment(0, 0),
                                content=ft.Column(
                                    tight=True,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=6,
                                    controls=[
                                    ft.Container(
                                        height=alto_imagen,
                                        padding=4,
                                        border_radius=10,
                                        bgcolor=estilo["fondo"],
                                        border=ft.Border.all(1, ft.Colors.with_opacity(0.86, estilo["borde"])),
                                        alignment=ft.Alignment(0, 0),
                                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                                        content=ft.Image(
                                            src=estilo["imagen"],
                                            height=alto_imagen - 8,
                                            fit=ft.BoxFit.CONTAIN,
                                            color=estilo["fondo"],
                                            color_blend_mode=ft.BlendMode.LIGHTEN,
                                        ),
                                    ),
                                    ft.Text(
                                        f"Nivel {nivel}",
                                        size=14 if es_movil else 15,
                                        weight=ft.FontWeight.BOLD,
                                        color=estilo["texto"],
                                    ),
                                    ],
                                ),
                            ),
                        ),
                    ],
                ),
            )

        def volver_niveles(ev=None):
            mostrar_selector_niveles()

        def volver_a_region(ev=None):
            # Mantiene la region actual a la vista para que el usuario pueda
            # volver un paso y cambiar continente o idioma cuando lo necesite.
            mostrar_selector_pais()

        def elegir_nivel(nivel):
            iniciar_app(nivel)

        root.content = ft.Container(
            expand=True,
            bgcolor=FONDO_REGION_MARRON,
            content=ft.ListView(
                expand=True,
                padding=8 if ventana_baja else (10 if es_movil else 20),
                spacing=0,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=max(280, int(ancho) - 16) if es_movil else 640,
                                padding=14 if ventana_baja else (18 if es_movil else 28),
                                bgcolor=PERLA_PANEL,
                                border_radius=26,
                                content=ft.Column(
                                    tight=True,
                                    spacing=9 if ventana_baja else (12 if es_movil else 18),
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Container(
                                            alignment=ft.Alignment(-1, 0),
                                            content=ft.TextButton(
                                                "Cambiar continente o idioma",
                                                icon=ft.Icons.ARROW_BACK,
                                                on_click=volver_a_region,
                                            ),
                                        ),
                                        sol_icono(44 if ventana_baja else (52 if es_movil else 64)),
                                        ft.Text("Selecciona un nivel", size=21 if ventana_baja else (23 if es_movil else 27), weight=ft.FontWeight.BOLD),
                                        ft.Text("Elige el nivel con el que quieres ingresar.", size=12 if es_movil else 13, color="#6E6374"),
                                        ft.Row(
                                            spacing=10,
                                            alignment=ft.MainAxisAlignment.CENTER,
                                            controls=[tarjeta_nivel(1), tarjeta_nivel(2)],
                                        ),
                                        ft.Row(
                                            spacing=10,
                                            alignment=ft.MainAxisAlignment.CENTER,
                                            controls=[tarjeta_nivel(3), tarjeta_nivel(4)],
                                        ),
                                    ],
                                ),
                            )
                        ],
                    )
                ],
            ),
        )
        page.update()

    try:
        intro, iniciar_animacion = construir_intro(page, mostrar_selector_pais)
        root.content = intro
        page.update()
        iniciar_animacion()
    except Exception:
        mostrar_selector_pais()


if __name__ == "__main__":
    ft.run(main, assets_dir="assets", name=APP_NAME)
