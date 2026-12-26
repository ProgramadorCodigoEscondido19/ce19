import asyncio
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call, patch

_storage = tempfile.TemporaryDirectory()
os.environ["FLET_APP_STORAGE_DATA"] = _storage.name

import flet as ft
from PIL import Image

from main import IDIOMAS_INICIALES, NIVEL_TARJETAS
from router import Router
from services.archivo_local_service import ArchivoLocalService
from services.app_paths import AppPaths
from services.alarma_anio_2000_service import (
    AlarmaAnio2000Service,
    CANAL_NOTIFICACION,
    construir_audio_alarma,
    construir_audio_voz,
    piezas_frase,
    piezas_numero,
)
from services.alarma_voz_duraciones import RANGOS_VOZ
from services.imagen_versiculo_service import ImagenVersiculoService
from logica.biblia import verso_id
from vistas.analizador_colores import AnalizadorColoresView
from vistas.biblia import CARRIL_SCROLL_LECTURA, BibliaView
from vistas.tiempo import (
    COLORES_DIGITOS,
    FECHA_ANIO_2000,
    FECHA_APOPHIS,
    TarjetaReloj,
    TiempoView,
)
from ui.mensajes import COPIADO_CORRECTAMENTE
from ui.compartir import compartir_archivo


def pagina(ancho=390):
    page = MagicMock(
        width=ancho,
        height=850,
        web=False,
        platform=ft.PagePlatform.WINDOWS,
    )
    page.window = SimpleNamespace(width=ancho, height=850)
    page.overlay = []
    page.services = []
    page.navigation_bar = None
    return page


class RecursosBiblicosTests(unittest.TestCase):
    def test_alarma_compone_los_numeros_por_centenas_decenas_y_unidades(self):
        self.assertEqual(piezas_numero(844), ["800", "40", "y", "4"])
        self.assertEqual(piezas_numero(121), ["101", "21"])
        self.assertEqual(piezas_numero(100), ["100"])
        self.assertEqual(
            piezas_frase(844),
            ["faltan", "800", "40", "y", "4", "dias_para"],
        )
        page = pagina(390)
        with patch(
            "services.alarma_anio_2000_service.AppConfigService.leer_json",
            return_value={"tiempo_alarma_anio_2000_v1": True},
        ):
            alarma = AlarmaAnio2000Service(page)
        self.assertEqual(alarma.dias_restantes(datetime(2026, 12, 19, 23, 59)), 844)
        self.assertEqual(alarma.dias_restantes(datetime(2026, 12, 20, 0, 0)), 843)

    def test_alarma_usa_campanadas_y_todas_las_piezas_de_voz(self):
        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / "assets/alarma_anio_2000_campanas.wav").is_file())
        for pieza in piezas_frase(844):
            self.assertIn(pieza, RANGOS_VOZ)
        self.assertTrue((root / "services/alarma_voz_sprite.bin").is_file())
        audio, duracion = construir_audio_voz(844)
        self.assertTrue(audio.startswith(b"RIFF"))
        self.assertGreater(duracion, 1)
        mezclado, duracion_mezclada = construir_audio_alarma(844, 0.7, 0.5)
        self.assertTrue(mezclado.startswith(b"RIFF"))
        self.assertGreaterEqual(duracion_mezclada, 21.7)

    def test_alarma_android_programa_medianoche_como_despertador(self):
        page = pagina(390)
        page.platform = ft.PagePlatform.ANDROID
        notificaciones = MagicMock()
        notificaciones.request_permissions = AsyncMock(return_value=True)
        notificaciones.can_schedule_exact_notifications = AsyncMock(return_value=True)
        notificaciones.request_full_screen_intent_permission = AsyncMock(return_value=True)
        notificaciones.create_notification_channel = AsyncMock()
        notificaciones.cancel = AsyncMock()
        notificaciones.schedule = AsyncMock()
        with patch(
            "services.alarma_anio_2000_service.AppConfigService.leer_json",
            return_value={"tiempo_alarma_anio_2000_v1": True},
        ), patch(
            "services.alarma_anio_2000_service.fn.LocalNotifications",
            return_value=notificaciones,
        ):
            servicio = AlarmaAnio2000Service(page)
            asyncio.run(servicio._configurar_notificacion())

        argumentos = notificaciones.schedule.await_args
        self.assertEqual(argumentos.kwargs["match_components"].value, "time")
        self.assertEqual(argumentos.kwargs["schedule_mode"].value, "alarmClock")
        self.assertEqual(argumentos.kwargs["channel_id"], CANAL_NOTIFICACION)
        self.assertEqual(CANAL_NOTIFICACION, "alarma_anio_2000_v2")
        self.assertTrue(argumentos.kwargs["options"].android.full_screen_intent)

    def test_notas_es_recurso_separado_solo_en_portada_para_todos_los_formatos(self):
        for ancho in (390, 1280):
            with self.subTest(ancho=ancho):
                page = pagina(ancho)
                vista = BibliaView(page, Router(page, 4))
                vista.panel_lectura = ft.Column()
                with patch.object(vista, "dialog_notas_biblia") as abrir_notas:
                    vista._render_portada_testamentos()
                    columna = vista.panel_lectura.controls[0].content
                    bloque_notas = columna.controls[2]
                    self.assertEqual(bloque_notas.margin.top, 8)
                    boton_notas = bloque_notas.content.controls[0]
                    self.assertEqual(
                        boton_notas.content.content.controls[0].icon,
                        ft.Icons.NOTE_ALT_OUTLINED,
                    )
                    self.assertEqual(
                        boton_notas.content.content.controls[1].value,
                        "NOTAS",
                    )
                    boton_notas.on_tap(None)
                    abrir_notas.assert_called_once_with(None)

    def test_inicio_biblia_usa_menu_integrado_sin_boton_global_superpuesto(self):
        page = pagina(390)
        router = Router(page, 4)
        router.ruta_actual = "biblia"
        router.vistas["biblia"] = SimpleNamespace(modo_vista="Portada")
        router.menu_lateral_abierto = False

        marco = router._envolver_en_marco(ft.Container())
        capas_movil = marco.content.controls[2].content.content

        self.assertIsInstance(capas_movil, ft.Stack)
        self.assertEqual(len(capas_movil.controls), 1)

    def test_barra_general_biblia_aparece_en_inicio_y_recursos(self):
        nombres = {
            "Portada": "SANTA BIBLIA",
            "Concordancia": "CONCORDANCIA",
            "Mapas": "MAPAS",
            "Contenido": "CONTENIDO",
        }
        for ancho in (390, 1280):
            for modo, nombre in nombres.items():
                with self.subTest(ancho=ancho, modo=modo):
                    page = pagina(ancho)
                    vista = BibliaView(page, Router(page, 4))
                    vista.modo_vista = modo
                    vista.testamento_actual = None
                    barra = (
                        vista._barra_ruta_movil()
                        if ancho < 820
                        else vista._barra_ruta()
                    )
                    fila = barra.content
                    self.assertEqual(len(fila.controls), 4)
                    self.assertEqual(
                        fila.controls[0].content.content.icon,
                        ft.Icons.HOME_OUTLINED,
                    )
                    self.assertEqual(fila.controls[1].content.value, nombre)
                    with patch.object(vista, "ir_inicio_biblia") as inicio:
                        fila.controls[0].on_tap(None)
                        inicio.assert_called_once_with()
                    with patch.object(vista, "seleccionar_testamento") as seleccionar:
                        fila.controls[2].on_tap(None)
                        fila.controls[3].on_tap(None)
                        self.assertEqual(
                            seleccionar.call_args_list,
                            [call("antiguo"), call("nuevo")],
                        )
                    contenido = vista._contenido()
                    self.assertIsInstance(contenido, ft.Column)
                    self.assertEqual(
                        contenido.controls[0].content.controls[1].content.value,
                        nombre,
                    )

    def test_compartir_imagen_usa_ruta_jpg_sin_doble_extension(self):
        page = pagina()
        with tempfile.TemporaryDirectory() as temporal:
            origen = Path(temporal) / "versiculo.jpg"
            origen.write_bytes(b"jpeg-prueba")
            self.assertTrue(compartir_archivo(page, origen, "Compartir imagen"))
            argumentos = page.run_task.call_args.args
            ruta_compartida = Path(argumentos[2])
            self.assertTrue(ruta_compartida.exists())
            self.assertEqual(ruta_compartida.suffix.lower(), ".jpg")
            self.assertFalse(ruta_compartida.name.lower().endswith(".jpg.jpeg"))
            ruta_compartida.unlink(missing_ok=True)

    def test_guardado_android_no_envia_jpg_antes_de_que_el_selector_agregue_extension(self):
        page = pagina()
        page.platform = ft.PagePlatform.ANDROID
        picker = MagicMock()
        picker.save_file = AsyncMock(return_value=None)
        with patch.object(ArchivoLocalService, "_picker", return_value=picker):
            asyncio.run(
                ArchivoLocalService._guardar_bytes_async(
                    page,
                    b"jpeg-prueba",
                    "versiculo.jpg",
                    "jpg",
                    "Guardar imagen",
                )
            )
        self.assertEqual(picker.save_file.await_args.kwargs["file_name"], "versiculo")

    def test_selector_de_imagen_acepta_solo_rango_continuo_de_un_libro(self):
        page = pagina()
        vista = BibliaView(page, Router(page, 4))
        libro = vista.libros[0]
        nombre = libro["nombre"]
        ultimo_c1 = len(libro["capitulos"][0])
        continuo = [
            verso_id(nombre, 1, ultimo_c1),
            verso_id(nombre, 2, 1),
        ]
        discontinuo = [verso_id(nombre, 1, 1), verso_id(nombre, 1, 3)]
        otro_libro = [verso_id(nombre, 1, 1), verso_id(vista.libros[1]["nombre"], 1, 1)]
        self.assertTrue(vista._rango_versiculos_valido(continuo))
        self.assertFalse(vista._rango_versiculos_valido(discontinuo))
        self.assertFalse(vista._rango_versiculos_valido(otro_libro))

    def test_servicio_imagen_importa_compone_y_elimina(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            origen = raiz / "fondo.jpg"
            Image.new("RGB", (420, 700), (70, 100, 140)).save(origen)
            servicio = ImagenVersiculoService(raiz / "biblioteca")
            fondo = servicio.importar(origen)
            salida = servicio.componer(
                fondo,
                "Porque de tal manera amó Dios al mundo",
                "Juan 3:16",
                color="blanco",
                fuente="lora",
                tamano=48,
                tamano_cita=26,
                posicion="centro",
            )
            with Image.open(salida) as imagen:
                self.assertEqual(imagen.size, (1080, 1920))
                self.assertEqual(imagen.format, "JPEG")
                self.assertNotEqual(
                    imagen.convert("RGB").getpixel((102, 102)),
                    (70, 100, 140),
                    "El sello circular debe quedar incrustado arriba a la izquierda.",
                )
            salida_sin_sello = servicio.componer(
                fondo,
                "Porque de tal manera amó Dios al mundo",
                "Juan 3:16",
                incluir_sello=False,
            )
            with Image.open(salida_sin_sello) as imagen:
                pixel = imagen.convert("RGB").getpixel((102, 102))
                self.assertTrue(
                    all(abs(actual - esperado) <= 2 for actual, esperado in zip(pixel, (70, 100, 140))),
                    "La imagen debe poder generarse sin el sello circular.",
                )
            self.assertEqual(salida.suffix.lower(), ".jpg")
            self.assertEqual(servicio.listar()[0], fondo)
            self.assertTrue(servicio.eliminar(fondo))
            self.assertTrue(all(servicio.es_plantilla_incluida(ruta) for ruta in servicio.listar()))

    def test_configuracion_predeterminada_exige_fondo_y_conserva_dos_tamanos(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            origen = raiz / "fondo.jpg"
            Image.new("RGB", (300, 600), (70, 60, 50)).save(origen)
            servicio = ImagenVersiculoService(raiz / "biblioteca")
            fondo = servicio.importar(origen)
            with patch.object(AppPaths, "CONFIG_APP", raiz / "config.json"):
                guardada = servicio.guardar_predeterminada(
                    fondo,
                    "cormorant",
                    "dorado",
                    58,
                    28,
                    False,
                )
                self.assertEqual(guardada["fondo"], fondo)
                self.assertEqual(guardada["tamano_texto"], 58)
                self.assertEqual(guardada["tamano_cita"], 28)
                self.assertFalse(guardada["incluir_sello"])
                self.assertEqual(servicio.cargar_predeterminada(), guardada)

    def test_creador_incluye_tres_fuentes_y_cuatro_colores(self):
        self.assertEqual(
            set(ImagenVersiculoService.FUENTES),
            {"lora", "montserrat", "cormorant"},
        )
        self.assertTrue(all(ruta.exists() for ruta in ImagenVersiculoService.FUENTES.values()))
        self.assertEqual(
            set(ImagenVersiculoService.COLORES_TEXTO),
            {"blanco", "negro", "dorado", "marron"},
        )

    def test_modo_predeterminado_permanece_bloqueado_sin_configuracion(self):
        page = pagina()
        vista = BibliaView(page, Router(page, 4))
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            vista.imagen_versiculo_service = ImagenVersiculoService(raiz / "biblioteca")
            with (
                patch.object(AppPaths, "CONFIG_APP", raiz / "config.json"),
                patch.object(ImagenVersiculoService, "PLANTILLAS", raiz / "sin_plantillas"),
            ):
                vista.abrir_biblioteca_imagenes()
                contenido = page.overlay[-1].content.content.controls[1].content.content
                self.assertTrue(contenido.controls[3].disabled)
                clave = verso_id(vista.libros[0]["nombre"], 1, 1)
                self.assertIsNone(vista.abrir_creador_imagen_versiculo(clave))

    def test_configurar_predeterminada_habilita_creacion_directa_desde_versiculo(self):
        page = pagina()
        vista = BibliaView(page, Router(page, 4))
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            origen = raiz / "fondo.jpg"
            Image.new("RGB", (300, 600), (100, 80, 60)).save(origen)
            servicio = ImagenVersiculoService(raiz / "biblioteca")
            servicio.importar(origen)
            vista.imagen_versiculo_service = servicio
            with patch.object(AppPaths, "CONFIG_APP", raiz / "config.json"):
                dialogo_config = vista.abrir_creador_imagen_versiculo(modo="configuracion")
                contenido = dialogo_config.content.content.controls[1].content.content
                contenido.controls[1].controls[1].on_click(None)
                galeria = page.overlay[-1]
                biblioteca = galeria.content.content.controls[1].content.content.controls[1]
                biblioteca.controls[0].content.controls[0].on_tap(None)
                contenido.controls[-1].controls[-1].content.on_click(None)
                self.assertIn("PASO 3", contenido.controls[0].value)
                contenido.controls[-1].controls[-1].content.on_click(None)
                self.assertNotIn(dialogo_config, page.overlay)
                self.assertIsNotNone(servicio.cargar_predeterminada())

                configuracion_reabierta = vista.abrir_creador_imagen_versiculo(
                    modo="configuracion"
                )
                contenido_config = configuracion_reabierta.content.content.controls[1].content.content
                self.assertEqual(
                    contenido_config.controls[2].value,
                    "Imagen predeterminada actual",
                )
                self.assertIsInstance(
                    contenido_config.controls[3].content,
                    ft.Column,
                )
                imagen_predeterminada = contenido_config.controls[3].content.controls[0]
                self.assertIsInstance(imagen_predeterminada.src, str)
                self.assertEqual(
                    Path(imagen_predeterminada.src),
                    Path(servicio.cargar_predeterminada()["fondo"]).resolve(),
                )
                self.assertIn(
                    "Imagen seleccionada:",
                    contenido_config.controls[3].content.controls[1].value,
                )
                configuracion_reabierta.on_click(None)

                clave = verso_id(vista.libros[0]["nombre"], 1, 1)
                dialogo_final = vista.abrir_creador_imagen_versiculo(clave)
                contenido_final = dialogo_final.content.content.controls[1].content.content
                self.assertIn("PASO 4", contenido_final.controls[0].controls[0].value)
                self.assertIsInstance(contenido_final.controls[1].content, ft.GestureDetector)
                self.assertIn("Imagen creada correctamente", contenido_final.controls[2].value)
                contenido_final.controls[0].controls[1].on_click(None)
                editor = page.overlay[-1]
                cuerpo_editor = editor.content.content.controls[1].content.content
                cuerpo_editor.controls[1].on_click(None)
                botones_predeterminados = contenido_final.controls[1]
                self.assertEqual(len(botones_predeterminados.controls), 1)
                self.assertEqual(
                    botones_predeterminados.controls[0].content,
                    "Seleccionar de mis imágenes",
                )
                dialogo_final.on_click(None)

    def test_subtitulo_movil_ocupa_el_ancho_y_no_limita_lineas(self):
        page = pagina(390)
        vista = BibliaView(page, Router(page, 4))
        control = vista._control_bloque_lectura(
            {"tipo": "titulo", "texto": "Un subtítulo bíblico suficientemente largo para envolver"},
            indice_bloque=0,
            libro_nombre=vista.libros[0]["nombre"],
            capitulo_numero=1,
        )
        fila = control.content.content
        subtitulo = fila.controls[-1]
        self.assertFalse(fila.tight)
        self.assertTrue(subtitulo.expand)
        self.assertIsNone(subtitulo.max_lines)

    def test_capitulo_reserva_carril_interno_para_scrollbar_en_todos_los_anchos(self):
        for ancho in (390, 1280):
            with self.subTest(ancho=ancho):
                page = pagina(ancho)
                vista = BibliaView(page, Router(page, 4))
                vista.panel_lectura = ft.Column(spacing=6)

                vista._render_versiculos_lectura()

                contenido_capitulo = vista.panel_lectura.controls[0]
                self.assertEqual(
                    contenido_capitulo.padding.right,
                    CARRIL_SCROLL_LECTURA,
                )
                self.assertIsInstance(contenido_capitulo.content, ft.Column)
                self.assertGreater(len(contenido_capitulo.content.controls), 1)

    def test_gestor_de_carga_muestra_las_imagenes_guardadas(self):
        page = pagina()
        vista = BibliaView(page, Router(page, 4))
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            origen = raiz / "guardada.jpg"
            Image.new("RGB", (300, 600), (40, 60, 80)).save(origen)
            servicio = ImagenVersiculoService(raiz / "biblioteca")
            servicio.importar(origen)
            vista.imagen_versiculo_service = servicio
            vista._abrir_gestor_biblioteca_laminas()
            dialogo = page.overlay[-1]
            contenido = dialogo.content.content.controls[1].content.content
            biblioteca = contenido.controls[2]
            self.assertGreater(len(biblioteca.controls), 1)
            imagen = biblioteca.controls[0].content.controls[0].content
            self.assertEqual(imagen.fit, ft.BoxFit.CONTAIN)
            dialogo.on_click(None)

    def test_creador_de_imagen_se_monta_con_un_versiculo_inicial(self):
        page = pagina()
        vista = BibliaView(page, Router(page, 4))
        carpeta_galeria = Path(_storage.name) / "galeria_prueba"
        origen_galeria = Path(_storage.name) / "fondo_vertical_prueba.jpg"
        Image.new("RGB", (300, 600), (90, 80, 70)).save(origen_galeria)
        vista.imagen_versiculo_service = ImagenVersiculoService(carpeta_galeria)
        vista.imagen_versiculo_service.importar(origen_galeria)
        clave = verso_id(vista.libros[0]["nombre"], 1, 1)
        vista.abrir_creador_imagen_versiculo(clave, modo="detallado")
        self.assertEqual(len(page.overlay), 1)
        flotante = page.overlay[0]
        self.assertEqual(flotante.data, "biblia_flotante")
        contenido = flotante.content.content.controls[1].content.content
        self.assertEqual(contenido.scroll, ft.ScrollMode.AUTO)
        navegacion_inicial = contenido.controls[-1]
        self.assertFalse(navegacion_inicial.controls[0].visible)
        self.assertEqual(navegacion_inicial.controls[-1].width, 64)
        self.assertEqual(navegacion_inicial.controls[-1].content.icon_size, 36)
        contenido.controls[-1].controls[-1].content.on_click(None)
        fila_biblioteca = contenido.controls[1]
        self.assertEqual(
            [boton.content for boton in fila_biblioteca.controls],
            ["Seleccionar de mis imágenes"],
        )
        fila_biblioteca.controls[0].on_click(None)
        self.assertEqual(len(page.overlay), 2)
        galeria = page.overlay[-1]
        self.assertEqual(galeria.content.content.controls[0].controls[0].value, "Mis imágenes")
        biblioteca = galeria.content.content.controls[1].content.content.controls[1]
        imagen = biblioteca.controls[0].content.controls[0].content.controls[0].content
        self.assertEqual(imagen.fit, ft.BoxFit.CONTAIN)
        biblioteca.controls[0].content.controls[0].on_tap(None)
        self.assertNotIn(galeria, page.overlay)
        contenido.controls[-1].controls[-1].content.on_click(None)
        selector_fuente = contenido.controls[2].controls[0]
        self.assertEqual(
            [opcion.content.font_family for opcion in selector_fuente.options],
            ["Lora CE19", "Montserrat CE19", "Cormorant Garamond CE19"],
        )
        flotante.on_click(None)
        self.assertNotIn(flotante, page.overlay)

    def test_portada_reemplaza_genealogia_por_biblioteca_de_imagenes(self):
        page = pagina()
        vista = BibliaView(page, Router(page, 4))
        vista.panel_lectura = ft.Column()
        vista._render_portada_testamentos()
        fila_recursos = vista.panel_lectura.controls[0].content.controls[1]
        etiquetas = [
            boton.content.content.controls[1].value
            for boton in fila_recursos.controls
        ]
        self.assertIn("IMÁGENES", etiquetas)
        self.assertNotIn("GENEALOGÍA", etiquetas)
        self.assertNotIn("CRONOLOGÍAS", etiquetas)

    def test_barra_biblica_adopta_el_fondo_de_lectura(self):
        page = pagina()
        vista = BibliaView(page, Router(page, 4))
        vista.modo_vista = "Libros"
        vista.testamento_actual = "antiguo"
        vista.grupo_actual = "TA"
        vista.fondo_lectura = "noche"
        barra = vista._barra_ruta()
        self.assertEqual(barra.bgcolor, vista._fondo_lectura_hex())

    def test_volver_regresa_desde_los_nuevos_recursos_a_la_portada(self):
        page = pagina()
        vista = BibliaView(page, Router(page, 4))
        vista._refrescar_estructura = MagicMock()
        for modo in ("Mapas", "Contenido"):
            vista.modo_vista = modo
            vista.volver_lectura()
            self.assertEqual(vista.modo_vista, "Portada")

    def test_mensaje_de_copiado_es_breve_y_explicito(self):
        self.assertEqual(COPIADO_CORRECTAMENTE, "Se ha copiado correctamente.")


class ControlesVisualesTests(unittest.TestCase):
    def test_inicio_ofrece_seis_idiomas_y_solo_espanol_esta_disponible(self):
        self.assertEqual(
            [item["nombre"] for item in IDIOMAS_INICIALES],
            ["Español", "Inglés", "Portugués", "Francés", "Italiano", "Alemán"],
        )
        self.assertEqual(
            [item["nombre"] for item in IDIOMAS_INICIALES if item["disponible"]],
            ["Español"],
        )

    def test_niveles_usan_las_cuatro_imagenes(self):
        self.assertEqual(
            [NIVEL_TARJETAS[nivel]["imagen"] for nivel in range(1, 5)],
            ["nivel_1.png", "nivel_2.png", "nivel_3.png", "nivel_4.png"],
        )

    def test_mapa_global_pinta_todos_los_paises_en_violeta(self):
        ruta = Path(__file__).resolve().parents[1] / "assets" / "mapa_mundo_hispano.png"
        with Image.open(ruta) as imagen:
            colores = {color for _cantidad, color in imagen.convert("RGB").getcolors(maxcolors=1_000_000)}
        self.assertIn((126, 34, 206), colores)
        self.assertNotIn((227, 220, 231), colores)

    def test_codicolor_tiene_tres_botones_flotantes_y_comparar_en_herramientas(self):
        page = pagina()
        vista = AnalizadorColoresView(page, Router(page, 4))
        botones = vista._panel_entrada()
        self.assertEqual(len(botones.controls), 3)
        menu = botones.controls[-1].content
        self.assertIsInstance(menu, ft.PopupMenuButton)
        self.assertIn("Comparar", str(menu.items[0].content))

    def test_tiempo_quita_tres_edades_y_conserva_apofis(self):
        page = pagina(1280)
        router = SimpleNamespace(
            activo="tiempo",
            tiene_capacidad=lambda capacidad: True,
        )
        vista = TiempoView(page, router)
        herramientas = vista._herramientas_reloj(False).content
        etiquetas = [
            boton.content.content.controls[1].value
            for boton in herramientas.controls
        ]
        self.assertNotIn("Lineas del Tiempo", etiquetas)
        self.assertIn("Apofis", etiquetas)
        cuentas = vista._panel_cuentas_dias(False)
        self.assertEqual(len(cuentas.controls), 2)
        self.assertEqual(FECHA_ANIO_2000.strftime("%d/%m/%Y"), "11/04/2029")
        self.assertEqual(FECHA_APOPHIS.strftime("%d/%m/%Y"), "13/04/2029")
        self.assertEqual(FECHA_APOPHIS - FECHA_ANIO_2000, timedelta(days=2))

    def test_tiempo_movil_muestra_relojes_y_contadores_en_una_sola_lista(self):
        page = pagina(390)
        page.height = 710
        page.window.height = 710
        router = SimpleNamespace(
            activo="tiempo",
            tiene_capacidad=lambda capacidad: True,
            refrescar=MagicMock(),
        )
        vista = TiempoView(page, router)
        control = vista.obtener_vista()
        self.assertIsInstance(control.content, ft.ListView)
        self.assertEqual(len(control.content.controls), 3)
        panel_reloj = control.content.controls[1]
        self.assertFalse(panel_reloj.expand)
        cuentas = control.content.controls[2]
        self.assertIsInstance(cuentas, ft.Column)
        self.assertEqual(len(cuentas.controls), 2)
        self.assertTrue(all(tarjeta.height == 126 for tarjeta in cuentas.controls))

    def test_reloj_incluye_bocina_para_tic_tac(self):
        page = pagina(1280)
        router = SimpleNamespace(
            activo="tiempo",
            tiene_capacidad=lambda capacidad: True,
        )
        with patch("vistas.tiempo.AppConfigService.leer_json", return_value={}), \
             patch("vistas.tiempo.AppConfigService.guardar_json"):
            vista = TiempoView(page, router)
        vista._configurar_relojes(False)

        encabezado_hora = vista.reloj_hora.content.controls[0]
        self.assertIs(encabezado_hora.controls[-1], vista.boton_sonido_reloj)
        self.assertEqual(vista.boton_sonido_reloj.icon, ft.Icons.VOLUME_UP)

    def test_tic_tac_alterna_sonidos_y_recuerda_eleccion(self):
        page = pagina(1280)
        router = SimpleNamespace(
            activo="tiempo",
            tiene_capacidad=lambda capacidad: True,
        )
        audio = MagicMock()
        audio.play = AsyncMock()
        audio.pause = AsyncMock()
        with patch(
            "vistas.tiempo.AppConfigService.leer_json",
            return_value={
                "tiempo_sonido_reloj_activo": False,
                "tiempo_sonido_reloj_v2": True,
            },
        ), \
             patch("vistas.tiempo.AppConfigService.guardar_json") as guardar, \
             patch("vistas.tiempo.fa.Audio", return_value=audio) as crear_audio:
            vista = TiempoView(page, router)
            vista._alternar_sonido_reloj()
            vista._audio_reloj_cargado = True
            asyncio.run(vista._aplicar_estado_sonido_reloj())

        self.assertTrue(vista.sonido_reloj_activo)
        self.assertEqual(vista.boton_sonido_reloj.icon, ft.Icons.VOLUME_UP)
        self.assertEqual(page.services, [audio])
        self.assertTrue(crear_audio.call_args.kwargs["src"].startswith(b"RIFF"))
        audio.play.assert_awaited_once_with(position=0)
        self.assertTrue(guardar.call_args.args[1]["tiempo_sonido_reloj_activo"])

    def test_reloj_usa_texto_blanco_salvo_en_el_nueve(self):
        tarjeta = TarjetaReloj("4", 40, 60, 30, lambda valor: COLORES_DIGITOS[valor])
        tarjeta.establecer("4")
        self.assertEqual(tarjeta.texto.color, ft.Colors.WHITE)
        tarjeta.establecer("9")
        self.assertEqual(tarjeta.texto.color, "#5A3023")


if __name__ == "__main__":
    unittest.main()
