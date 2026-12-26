import flet as ft

from router import Router
from services.app_config_service import AppConfigService
from services.app_paths import AppPaths
from services.app_startup_service import AppStartupService
from services.alarma_anio_2000_service import AlarmaAnio2000Service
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


IDIOMAS_INICIALES = (
    {"codigo": "es", "nombre": "Español", "disponible": True},
    {"codigo": "en", "nombre": "Inglés", "disponible": False},
    {"codigo": "pt", "nombre": "Portugués", "disponible": False},
    {"codigo": "fr", "nombre": "Francés", "disponible": False},
    {"codigo": "it", "nombre": "Italiano", "disponible": False},
    {"codigo": "de", "nombre": "Alemán", "disponible": False},
)

def main(page: ft.Page):
    AppStartupService.configurar_page(page)
    page.fonts = {
        **(getattr(page, "fonts", None) or {}),
        "Lora CE19": "/fonts/Lora.ttf",
        "Montserrat CE19": "/fonts/Montserrat.ttf",
        "Cormorant Garamond CE19": "/fonts/CormorantGaramond.ttf",
    }
    page.bgcolor = PURPURA_INICIAL

    root = ft.Container(expand=True, clip_behavior=ft.ClipBehavior.HARD_EDGE)
    page.add(root)
    AlarmaAnio2000Service.inicializar(page)

    app_iniciada = {"valor": False}
    selector_niveles_activo = {"valor": False}
    router_actual = {"valor": None}
    configuracion_region = AppConfigService.leer_json(AppPaths.CONFIG_APP, {}) or {}
    region_guardada = configuracion_region.get("region", {})
    idioma_seleccionado = {"valor": region_guardada.get("idioma", "")}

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
                    router.actualizar_barra_superior()
                    router._actualizar_barra_inferior()

            page.on_resize = adaptar_al_tamano

        except Exception as error:
            AppStartupService.pantalla_error(
                root,
                "No se pudo iniciar la app",
                error,
            )

        page.update()

    def mostrar_selector_idiomas(e=None):
        """Selecciona el idioma inicial sin cambiar la Biblia ni los datos locales."""
        selector_niveles_activo["valor"] = True
        if page.navigation_bar:
            page.navigation_bar.visible = False

        ancho_pantalla = getattr(page, "width", None) or 1000
        es_movil = ancho_pantalla < 700
        ancho_mapa = (
            max(250, int(ancho_pantalla) - 48)
            if es_movil
            else 720
        )
        # El mapa mundial tiene proporción 2:1 y nunca debe deformarse.
        proporcion_mapa = 2
        alto_mapa = max(125, int(ancho_mapa / proporcion_mapa))
        # El selector debe dejar siempre a la vista la acción final. Si la
        # ventana es baja, reducimos el mapa sin alterar su proporcion.
        alto_pantalla = getattr(page, "height", None) or 720
        alto_maximo_mapa = max(180 if es_movil else 250, int(alto_pantalla) - (390 if es_movil else 360))
        if alto_mapa > alto_maximo_mapa:
            alto_mapa = alto_maximo_mapa
            ancho_mapa = int(alto_mapa * proporcion_mapa)

        def adaptar_selector_idiomas(evento=None):
            if selector_niveles_activo["valor"]:
                mostrar_selector_idiomas()

        page.on_resize = adaptar_selector_idiomas

        def seleccionar_idioma(codigo):
            idioma = next(
                (item for item in IDIOMAS_INICIALES if item["codigo"] == codigo),
                None,
            )
            if not idioma or not idioma.get("disponible"):
                return
            idioma_seleccionado["valor"] = idioma["nombre"]
            datos = AppConfigService.leer_json(AppPaths.CONFIG_APP, {}) or {}
            datos["region"] = {
                "pais": "",
                "continente": "",
                "idioma": idioma["nombre"],
                "biblia": "Reina Valera 1960",
            }
            AppConfigService.guardar_json(AppPaths.CONFIG_APP, datos)
            mostrar_selector_niveles()

        def ficha_idioma(datos):
            disponible = datos.get("disponible", False)
            return ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK if disponible else ft.MouseCursor.BASIC,
                on_tap=(
                    lambda ev, codigo=datos["codigo"]: seleccionar_idioma(codigo)
                ) if disponible else None,
                content=ft.Container(
                    width=150 if not es_movil else 128,
                    height=82 if es_movil else 92,
                    padding=10,
                    border_radius=14,
                    border=ft.Border.all(
                        1.5,
                        PURPURA_IOS if disponible else "#D8CDD9",
                    ),
                    bgcolor="#FFFFFFB8",
                    alignment=ft.Alignment(0, 0),
                    content=ft.Column(
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=5,
                        controls=[
                            ft.Icon(
                                ft.Icons.LANGUAGE if disponible else ft.Icons.LOCK,
                                size=22,
                                color=PURPURA_IOS if disponible else "#9A8F9E",
                            ),
                            ft.Text(
                                datos["nombre"],
                                size=12 if es_movil else 13,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.Text(
                                "Disponible" if disponible else "Próximamente",
                                size=9 if es_movil else 10,
                                color="#746879",
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                    ),
                ),
            )

        def construir_pantalla():
            mapa_base = ft.Image(
                src="mapa_mundo_hispano.svg",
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
                                "Elegir idioma",
                                size=23 if es_movil else 28,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ],
                    ),
                    ft.Text(
                        "Selecciona el idioma con el que deseas ingresar.",
                        size=11 if es_movil else 13,
                        color="#6E6374",
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            )
            selector_paso = ft.Row(
                wrap=True,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=9,
                run_spacing=9,
                controls=[ficha_idioma(datos) for datos in IDIOMAS_INICIALES],
            )

            contenido_etapa = ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
                controls=[mapa, selector_paso],
            )

            panel = ft.Container(
                width=max(280, int(ancho_pantalla) - 20) if es_movil else 900,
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
            return ft.GestureDetector(
                expand=True,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=lambda ev, n=nivel: elegir_nivel(n),
                content=ft.Container(
                    expand=True,
                    height=150 if ventana_baja else (180 if es_movil else 220),
                    padding=4,
                    alignment=ft.Alignment(0, 0),
                    border_radius=14,
                    border=ft.Border.all(2, estilo["borde"]),
                    bgcolor=CHOCOLATE_NIVEL,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    content=ft.Image(
                        src=estilo["imagen"],
                        fit=ft.BoxFit.CONTAIN,
                    ),
                ),
            )

        def volver_niveles(ev=None):
            mostrar_selector_niveles()

        def volver_a_region(ev=None):
            # Permite cambiar el idioma desde el selector de niveles.
            idioma_seleccionado["valor"] = ""
            mostrar_selector_idiomas()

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
                                                "Cambiar idioma",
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
        intro, iniciar_animacion = construir_intro(page, mostrar_selector_idiomas)
        root.content = intro
        page.update()
        iniciar_animacion()
    except Exception:
        mostrar_selector_idiomas()


if __name__ == "__main__":
    AppStartupService.preparar_visor_windows_local()
    ft.run(main, assets_dir="assets", name=APP_NAME)
