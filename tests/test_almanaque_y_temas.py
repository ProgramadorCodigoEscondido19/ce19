import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import flet as ft

from logica.biblia import cargar_temas_notas, guardar_temas_notas
from logica.calendario_360 import BASE_REAL, fecha_extendida_desde_datetime
from logica.calendarios_historicos import (
    convertir_fecha_israelita,
    fiestas_judias_principales,
)
from vistas.tiempo import TarjetaReloj, TiempoView


class CalendarioIsraelitaTests(unittest.TestCase):
    def _fecha(self, anio, mes, dia):
        return fecha_extendida_desde_datetime(datetime(anio, mes, dia))

    def test_rosh_hashana_2024(self):
        fecha = self._fecha(2024, 10, 3)
        datos = convertir_fecha_israelita(fecha)
        self.assertEqual((datos["dia"], datos["nombre_mes"], datos["anio"]), (1, "Tishri", 5785))
        self.assertEqual(fiestas_judias_principales(fecha), ["Rosh Hashaná"])

    def test_pesaj_y_shavuot_dias_diaspora(self):
        self.assertEqual(fiestas_judias_principales(self._fecha(2025, 4, 20)), ["Pésaj"])
        self.assertEqual(fiestas_judias_principales(self._fecha(2025, 6, 3)), ["Shavuot"])

    def test_dia_comun_no_es_fiesta(self):
        self.assertEqual(fiestas_judias_principales(self._fecha(2025, 1, 15)), [])


class TemasNotasTests(unittest.TestCase):
    def test_catalogo_de_temas_se_guarda_separado_de_las_notas(self):
        with tempfile.TemporaryDirectory() as temporal:
            archivo = Path(temporal) / "temas.json"
            guardar_temas_notas(["Ángeles", "Profecías"], archivo)
            self.assertEqual(cargar_temas_notas(archivo), ["Ángeles", "Profecías"])


class AlmanaqueVisualTests(unittest.TestCase):
    def _vista(self):
        vista = TiempoView.__new__(TiempoView)
        vista.base_real = BASE_REAL
        vista.datos_actuales = {"anio": 6000, "mes_numero": 1, "dia_mes": 1}
        return vista

    def test_meses_gregorianos_se_muestran_en_espanol(self):
        contenido = ft.Column()
        self._vista()._crear_almanaque(False, 2026, contenido, modo="gregoriano")
        nombres = [
            tarjeta.content.content.controls[1].value
            for fila in contenido.controls
            for tarjeta in fila.controls
        ]
        self.assertEqual(nombres[:4], ["Enero", "Febrero", "Marzo", "Abril"])
        self.assertEqual(nombres[-2:], ["Noviembre", "Diciembre"])

    def test_fiestas_gregorianas_se_pintan_verdes_y_muestran_equivalencia(self):
        contenido = ft.Column()
        self._vista()._crear_almanaque(
            False,
            2024,
            contenido,
            modo="gregoriano",
            mes_seleccionado=10,
        )
        dias = contenido.controls[1].controls
        self.assertIn("Rosh Hashaná", dias[2].tooltip)
        self.assertIn("Día bíblico:", dias[2].tooltip)
        self.assertEqual(dias[2].content.bgcolor, "#218B50")
        self.assertEqual(dias[3].content.bgcolor, "#218B50")

    def test_vista_biblica_usa_gama_calida(self):
        contenido = ft.Column()
        self._vista()._crear_almanaque(False, 6000, contenido, modo="biblico")
        primera = contenido.controls[0].controls[0].content
        self.assertEqual(primera.bgcolor, "#FFF2D5")
        self.assertEqual(primera.border.top.color, "#E8B86B")

    def test_reloj_es_una_caja_estatica_coloreada_sin_animacion(self):
        tarjeta = TarjetaReloj("1", 40, 60, 32, lambda valor: "#B97852")
        self.assertIsInstance(tarjeta.control, ft.Container)
        self.assertNotIsInstance(tarjeta.control.content, ft.Stack)
        self.assertTrue(tarjeta.establecer("2"))
        self.assertEqual(tarjeta.control.bgcolor, "#B97852")
        self.assertEqual(tarjeta.texto.value, "2")


class ConsultasVisualesTests(unittest.TestCase):
    def _vista(self):
        page = MagicMock(
            width=390,
            height=850,
            web=False,
            platform=ft.PagePlatform.WINDOWS,
        )
        page.window = SimpleNamespace(width=390, height=850)
        page.overlay = []
        router = SimpleNamespace(tiene_capacidad=lambda capacidad: True)
        return TiempoView(page, router)

    def test_operaciones_muestran_solamente_los_pasos_necesarios(self):
        vista = self._vista()
        vista.consulta_operacion.selected = ["contar"]
        vista._cambiar_operacion_consulta(actualizar=False)
        self.assertFalse(vista.consulta_destino_panel.visible)
        self.assertTrue(vista.consulta_conteo_panel.visible)

        vista.consulta_operacion.selected = ["convertir"]
        vista._cambiar_operacion_consulta(actualizar=False)
        self.assertTrue(vista.consulta_destino_panel.visible)
        self.assertFalse(vista.consulta_conteo_panel.visible)

    def test_contar_dias_conserva_el_calendario_de_inicio(self):
        vista = self._vista()
        vista.consulta_operacion.selected = ["contar"]
        vista.consulta_calendario.selected = ["gregoriano"]
        vista.consulta_input.value = "01-01-2026"
        vista.consulta_dias_input.value = "10"
        vista.consulta_direccion.selected = ["adelante"]
        vista.calcular_consulta()
        self.assertIn("11-01-2026 DC", vista.consulta_resultado.value)
        self.assertNotIn("Calendario bíblico", vista.consulta_resultado.value)


if __name__ == "__main__":
    unittest.main()
