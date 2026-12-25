import re
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import flet as ft

from logica.circulo_biblico import reducir_a_un_digito
from services.biblia_service import BibliaService
from services.circulo_biblico_service import CirculoBiblicoService
from services.exportador_circulo_biblico import (
    MULTIPLICADOR_BORDE_SUMA, _decodificar_png_rgb, generar_pdf_modelos_nativo, generar_png_circulo_nativo,
)
from services.rutas_service import RutasService
from ui.selector_pdf_arcoiris import SelectorPdfAro
from vistas.circulo_biblico import CirculoBiblicoView


class CirculoBiblicoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.biblia = CirculoBiblicoService.modelo_biblia()
        cls.genesis = CirculoBiblicoService.modelo_libro("Génesis")
        cls.genesis_1 = CirculoBiblicoService.modelo_capitulo("Génesis", 1)
        cls.genesis_24 = CirculoBiblicoService.modelo_capitulo("Génesis", 24)
        cls.apocalipsis_1 = CirculoBiblicoService.modelo_capitulo("Apocalipsis", 1)
        cls.apocalipsis_22 = CirculoBiblicoService.modelo_capitulo("Apocalipsis", 22)

    def test_reduccion_repetida(self):
        self.assertEqual((reducir_a_un_digito(19), reducir_a_un_digito(29), reducir_a_un_digito(67)), (1, 2, 4))

    def test_biblia_completa(self):
        self.assertEqual(len(BibliaService.libros()), 66)
        self.assertEqual(self.biblia.exterior.color_solido, "#FB8C00")
        self.assertEqual(self.biblia.exterior.color_borde, "#FB8C00")
        self.assertEqual(self.biblia.interior.color_borde, "#FB8C00")
        self.assertEqual(len(self.biblia.interior.secciones), 66)
        self.assertEqual(self.biblia.interior.secciones[0].valor, 1)
        self.assertEqual(self.biblia.interior.secciones[0].color, "#795548")
        self.assertEqual(self.biblia.interior.secciones[1].color, "#E53935")

    def test_libro_divide_numero_de_libro_y_capitulos(self):
        self.assertEqual(len(self.genesis.exterior.secciones), 1)
        self.assertEqual(len(self.genesis.interior.secciones), 50)
        self.assertEqual(self.genesis.exterior.color_borde, "#795548")
        self.assertEqual(self.genesis.interior.color_borde, "#43A047")
        salmos = CirculoBiblicoService.modelo_libro("Salmos")
        self.assertEqual(len(salmos.exterior.secciones), 19)
        self.assertEqual(len(salmos.interior.secciones), 150)

    def test_capitulo_muestra_solo_el_anillo_de_versiculos(self):
        for modelo, capitulos, versos in (
            (self.genesis_1, "C1", 31), (self.genesis_24, "C24", 67),
            (self.apocalipsis_1, "C1", 20), (self.apocalipsis_22, "C22", 21),
        ):
            self.assertFalse(modelo.exterior.secciones)
            self.assertEqual(modelo.exterior.etiqueta_solida, capitulos)
            self.assertEqual(len(modelo.interior.secciones), versos)
            self.assertEqual([anillo for anillo, _ in modelo.anillos_con_radio(400)], [modelo.interior])
        self.assertEqual(self.genesis_24.exterior.color_borde, "#003BB1")
        self.assertEqual(self.genesis_24.bordes_externos, ("#003BB1",))
        self.assertEqual(self.apocalipsis_22.bordes_externos, ("#FDD835",))
        self.assertEqual(self.apocalipsis_22.centro, (("C", None), ("2", "#E53935"), ("2", "#E53935")))
        self.assertEqual(self.genesis_24.centro, (("C", None), ("2", "#E53935"), ("4", "#FDD835")))
        self.assertEqual(self.biblia.centro, (("6", "#003BB1"), ("6", "#003BB1")))
        self.assertEqual(self.genesis.centro, (("1", "#795548"),))

    def test_png_de_capitulo_22_con_30_versiculos(self):
        libro = {"capitulos": [[""] for _ in range(21)] + [[""] * 30]}
        with patch.object(CirculoBiblicoService, "_libro", return_value=(libro, 66)):
            modelo = CirculoBiblicoService.modelo_capitulo("Ejemplo", 22)
        self.assertEqual(modelo.leyenda_bordes, (("Número de capítulo", "#FDD835"), ("Versículos", "#FB8C00")))
        ancho, _, pixeles = _decodificar_png_rgb(generar_png_circulo_nativo(modelo, 400))
        for x, color in ((254, "fb8c00"), (370, "757575"), (383, "fb8c00"), (388, "fdd835")):
            inicio = (200 * ancho + x) * 3
            self.assertEqual(bytes(pixeles[inicio:inicio + 3]).hex(), color)

    def test_colores_de_sectores(self):
        self.assertEqual(self.genesis_1.exterior.color_solido, "#795548")
        self.assertEqual(self.genesis_24.exterior.color_solido, "#003BB1")
        self.assertEqual(self.genesis_1.interior.secciones[30].color, "#FDD835")
        self.assertEqual(self.genesis_24.interior.secciones[66].color, "#FDD835")
        self.assertEqual(self.apocalipsis_1.interior.secciones[19].color, "#E53935")
        self.assertEqual(self.apocalipsis_22.interior.secciones[20].color, "#FB8C00")

    def test_versiculo_exterior_y_cifras_interiores(self):
        modelo = CirculoBiblicoService.modelo_versiculo("Génesis", 1, 16)
        self.assertFalse(modelo.exterior.secciones)
        self.assertEqual(modelo.exterior.etiqueta_solida, "V16")
        self.assertEqual(modelo.exterior.color_solido, "#AB6DD6")
        suma = int(modelo.resumen.split("suma del texto: ", 1)[1].split(" ", 1)[0])
        self.assertEqual([seccion.valor for seccion in modelo.interior.secciones], [int(cifra) for cifra in str(suma)])
        self.assertEqual("".join(cifra for cifra, _ in modelo.centro), str(suma))
        self.assertEqual([color for _, color in modelo.centro], [seccion.color for seccion in modelo.interior.secciones])
        self.assertFalse(modelo.interior.color_solido)
        self.assertIn("suma del texto", modelo.resumen)

        genesis_3_4 = CirculoBiblicoService.modelo_versiculo("Génesis", 3, 4)
        self.assertEqual(genesis_3_4.exterior.color_borde, "#FDD835")
        self.assertEqual(genesis_3_4.bordes_externos, ("#FB8C00", "#795548"))
        self.assertEqual(MULTIPLICADOR_BORDE_SUMA, 4)

    def test_orientacion_independiente(self):
        for anillo in (self.genesis_24.interior, self.genesis_1.interior):
            self.assertEqual(anillo.secciones[0].inicio_grados, -90.0)
            self.assertGreater(anillo.secciones[1].inicio_grados, anillo.secciones[0].inicio_grados)
            self.assertAlmostEqual(anillo.secciones[0].fin_grados, anillo.secciones[1].inicio_grados)

    def test_png_dibuja_los_bordes_en_orden(self):
        modelo = CirculoBiblicoService.modelo_versiculo("Apocalipsis", 2, 1)
        ancho, _, pixeles = _decodificar_png_rgb(generar_png_circulo_nativo(modelo, 400))
        colores = []
        for x in (370, 388, 393):
            inicio = (200 * ancho + x) * 3
            colores.append(bytes(pixeles[inicio:inicio + 3]).hex())
        self.assertEqual(colores, ["795548", "e53935", "fb8c00"])

    def test_bordes_interiores_toman_el_color_de_la_suma(self):
        with patch("services.circulo_biblico_service.analizar_codigo_visual",
                   return_value={"total_codigo": 2077, "resultado_final": 7}):
            modelo = CirculoBiblicoService.modelo_versiculo("Apocalipsis", 2, 13)
        self.assertEqual(modelo.interior.color_borde, "#AB6DD6")
        self.assertEqual(modelo.bordes_externos, ("#E53935", "#FB8C00"))
        ancho, _, pixeles = _decodificar_png_rgb(generar_png_circulo_nativo(modelo, 400))
        for x in (243, 341):
            inicio = (200 * ancho + x) * 3
            self.assertEqual(bytes(pixeles[inicio:inicio + 3]).hex(), "ab6dd6")

    def test_hechos_mantiene_bordes_y_colorea_el_numero_del_libro(self):
        modelo = CirculoBiblicoService.modelo_libro("Hechos")
        self.assertEqual(modelo.centro, (("4", "#FDD835"), ("4", "#FDD835")))
        ancho, _, pixeles = _decodificar_png_rgb(generar_png_circulo_nativo(modelo, 400))
        for x, color in ((243, "795548"), (341, "795548"), (384, "757575")):
            inicio = (200 * ancho + x) * 3
            self.assertEqual(bytes(pixeles[inicio:inicio + 3]).hex(), color)

    def test_exportacion_png_y_pdf_multipagina(self):
        png_nativo = generar_png_circulo_nativo(self.genesis_1, lado=500)
        self.assertTrue(png_nativo.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(struct.unpack(">II", png_nativo[16:24]), (500, 500))
        pdf_modelos = generar_pdf_modelos_nativo([self.genesis_1, self.apocalipsis_22], lado=700)
        self.assertTrue(pdf_modelos.startswith(b"%PDF"))
        self.assertEqual(len(re.findall(rb"/Type /Page\b", pdf_modelos)), 2)
        self.assertNotIn(b"(1 MARRON)", pdf_modelos)

    def test_ruta_vista_responsive(self):
        self.assertTrue(RutasService.existe("aro_arcoiris"))
        page = SimpleNamespace(width=390, services=[], run_task=MagicMock(), update=MagicMock())
        router = SimpleNamespace(refrescar=MagicMock(), navegar=MagicMock())
        vista = CirculoBiblicoView(page, router)
        self.assertLessEqual(vista._tamano_circulo(), page.width)
        control = vista.obtener_vista()
        self.assertIsNotNone(control)
        self.assertIn("Sección", repr(control))
        self.assertNotIn("Volver", repr(control))
        self.assertIsNone(vista.modelo)
        self.assertTrue(control.controls[0].content.controls[-1].disabled)
        vista._analizar()
        self.assertIsNotNone(vista.modelo)
        control = vista.obtener_vista()
        resultado = control.controls[1].content.controls
        visor = resultado[2].controls[0]
        self.assertIsInstance(visor.controls[1].content.controls[0].content, ft.Stack)
        visor.controls[0].controls[1].on_click(None)
        self.assertEqual(vista.zoom, 1.25)
        visor.controls[0].controls[2].on_click(None)
        self.assertEqual(vista.zoom, 1.0)
        grafico = vista._circulo().content
        self.assertIsInstance(grafico, ft.Stack)
        self.assertIsInstance(grafico.controls[0], ft.Image)
        self.assertTrue(grafico.controls[0].src.startswith(b"\x89PNG"))
        self.assertTrue(any(getattr(control, "rotate", None) for control in grafico.controls[1:]))
        self.assertFalse(control.controls[0].content.controls[-1].disabled)
        self.assertEqual(control.controls[-1].content.tooltip, "Vista previa y descarga")
        self.assertNotIn("Agregar otro círculo", repr(vista.obtener_vista()))
        vista.alcance = "versiculo"
        vista.referencia = ("Génesis", "2", "3")
        vista._limpiar()
        self.assertIsNone(vista.modelo)
        self.assertEqual(vista.alcance, "biblia")
        self.assertEqual(vista.referencia, ())
        page.width = 1280
        self.assertEqual(vista._tamano_circulo(), 760)

    @patch("vistas.circulo_biblico.mostrar_dialogo")
    def test_descarga_abre_vista_previa_de_png_y_pdf(self, mostrar):
        page = SimpleNamespace(width=390, services=[], run_task=MagicMock(), update=MagicMock())
        router = SimpleNamespace(refrescar=MagicMock(), navegar=MagicMock())
        vista = CirculoBiblicoView(page, router)
        vista._analizar()
        vista._abrir_descarga()
        dialogo = mostrar.call_args.args[1]
        formatos, elegir_paginas, _, previa = dialogo.content.content.controls
        self.assertIsInstance(previa.content, ft.Screenshot)
        self.assertFalse(elegir_paginas.visible)
        dialogo.update = MagicMock()
        formatos.selected = ["pdf"]
        formatos.on_change(None)
        self.assertTrue(elegir_paginas.visible)
        self.assertIsInstance(previa.content, ft.Container)
        dialogo.actions[-1].on_click(None)
        page.run_task.assert_called_once()

    def test_selector_pdf_admite_varios_capitulos(self):
        page = SimpleNamespace(update=MagicMock())
        confirmar = MagicMock()
        selector = SelectorPdfAro(page, "capitulo", "Génesis", 1, 1, confirmar)
        selector.lista.controls[0].value = True
        selector.lista.controls[1].value = True
        selector._confirmar()
        modelos = confirmar.call_args.args[0]
        self.assertEqual([modelo.clave for modelo in modelos], ["capitulo-Génesis-1", "capitulo-Génesis-2"])


if __name__ == "__main__":
    unittest.main()
