import asyncio
import os
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

_storage = tempfile.TemporaryDirectory()
os.environ["FLET_APP_STORAGE_DATA"] = _storage.name

import flet as ft
from PIL import Image

from main import IDIOMAS_INICIALES, NIVEL_TARJETAS
from router import Router
from services.archivo_local_service import ArchivoLocalService
from services.imagen_versiculo_service import ImagenVersiculoService
from logica.biblia import verso_id
from vistas.analizador_colores import AnalizadorColoresView
from vistas.biblia import BibliaView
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
            self.assertEqual(salida.suffix.lower(), ".jpg")
            self.assertEqual(servicio.listar(), (fondo,))
            self.assertTrue(servicio.eliminar(fondo))
            self.assertEqual(servicio.listar(), ())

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

    def test_creador_de_imagen_se_monta_con_un_versiculo_inicial(self):
        page = pagina()
        vista = BibliaView(page, Router(page, 4))
        carpeta_galeria = Path(_storage.name) / "galeria_prueba"
        origen_galeria = Path(_storage.name) / "fondo_vertical_prueba.jpg"
        Image.new("RGB", (300, 600), (90, 80, 70)).save(origen_galeria)
        vista.imagen_versiculo_service = ImagenVersiculoService(carpeta_galeria)
        vista.imagen_versiculo_service.importar(origen_galeria)
        clave = verso_id(vista.libros[0]["nombre"], 1, 1)
        vista.abrir_creador_imagen_versiculo(clave)
        self.assertEqual(len(page.overlay), 1)
        flotante = page.overlay[0]
        self.assertEqual(flotante.data, "biblia_flotante")
        contenido = flotante.content.content.controls[1].content
        self.assertEqual(contenido.scroll, ft.ScrollMode.AUTO)
        fila_biblioteca = contenido.controls[6]
        self.assertEqual(
            [boton.content for boton in fila_biblioteca.controls],
            ["Agregar imagen", "Ver mis imágenes"],
        )
        selector_fuente = contenido.controls[9].controls[0]
        self.assertEqual(
            [opcion.content.font_family for opcion in selector_fuente.options],
            ["Lora CE19", "Montserrat CE19", "Cormorant Garamond CE19"],
        )
        fila_biblioteca.controls[1].on_click(None)
        self.assertEqual(len(page.overlay), 2)
        galeria = page.overlay[-1]
        self.assertEqual(galeria.content.content.controls[0].controls[0].value, "Mis imágenes")
        biblioteca = galeria.content.content.controls[1].content.controls[1]
        imagen = biblioteca.controls[0].content.controls[0].content.content
        self.assertEqual(imagen.fit, ft.BoxFit.CONTAIN)
        galeria.on_click(None)
        self.assertNotIn(galeria, page.overlay)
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

    def test_mapa_no_destaca_paises_con_color(self):
        ruta = Path(__file__).resolve().parents[1] / "assets" / "mapa_mundo_hispano.png"
        with Image.open(ruta) as imagen:
            colores = {color for _cantidad, color in imagen.convert("RGB").getcolors(maxcolors=1_000_000)}
        self.assertNotIn((126, 34, 206), colores)
        self.assertNotIn((139, 90, 60), colores)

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

    def test_reloj_usa_texto_blanco_salvo_en_el_nueve(self):
        tarjeta = TarjetaReloj("4", 40, 60, 30, lambda valor: COLORES_DIGITOS[valor])
        tarjeta.establecer("4")
        self.assertEqual(tarjeta.texto.color, ft.Colors.WHITE)
        tarjeta.establecer("9")
        self.assertEqual(tarjeta.texto.color, "#5A3023")


if __name__ == "__main__":
    unittest.main()
