import unittest
from unittest.mock import patch

from services.calculadora_biblia_service import CalculadoraBibliaService
from ui.selector_biblia import (
    compactar_seleccion_biblica,
    expandir_seleccion_biblica,
)
from vistas.biblia import BibliaView


class SelectorBibliaTests(unittest.TestCase):
    def setUp(self):
        self.libros = [
            {"nombre": "Libro A", "capitulos": [["uno", "dos"], ["tres"]]},
            {"nombre": "Libro B", "capitulos": [["cuatro", "cinco"]]},
        ]

    def test_expande_cajas_independientes_sin_duplicar(self):
        seleccion = {
            "libros": ["Libro B"],
            "capitulos": ["Libro A|1"],
            "versiculos": ["Libro A|1|2", "Libro A|2|1"],
        }
        self.assertEqual(
            expandir_seleccion_biblica(self.libros, seleccion),
            ["Libro A|1|1", "Libro A|1|2", "Libro A|2|1", "Libro B|1|1", "Libro B|1|2"],
        )

    def test_notas_conservan_libros_y_capitulos_en_forma_compacta(self):
        seleccion = {
            "libros": ["Libro A"],
            "capitulos": ["Libro B|1"],
            "versiculos": ["Libro A|2|1"],
        }
        self.assertEqual(
            compactar_seleccion_biblica(seleccion),
            ["LIBRO|Libro A", "CAP|Libro B|1", "Libro A|2|1"],
        )

    def test_un_versiculo_puede_pertenecer_a_varias_notas(self):
        vista = BibliaView.__new__(BibliaView)
        vista.comentarios = {
            "NOTA|1": {"texto": "Primera", "objetivos": ["LIBRO|Libro A"]},
            "NOTA|2": {"texto": "Segunda", "objetivos": ["Libro A|1|1"]},
        }
        coincidencias = vista._notas_para_objetivo("Libro A|1|1")
        self.assertEqual({nota_id for nota_id, _ in coincidencias}, {"NOTA|1", "NOTA|2"})

    @patch(
        "services.calculadora_biblia_service.BibliaService.obtener_capitulo",
        return_value=["A", "B"],
    )
    def test_calculadora_combina_versiculos_independientes(self, _obtener):
        resultado = CalculadoraBibliaService().sumar_seleccion(
            ["Libro A|1|1", "Libro A|1|2"]
        )
        self.assertEqual(resultado["cantidad_letras"], 2)
        self.assertEqual(resultado["total"], 3)
        self.assertIn("2 versículos", resultado["referencia"])

    @patch(
        "services.calculadora_biblia_service.BibliaService.obtener_capitulo",
        return_value=["A", "B"],
    )
    @patch("services.calculadora_biblia_service.BibliaService.libros")
    def test_calculadora_entrega_segmentos_separados(self, libros, _obtener):
        libros.return_value = self.libros
        resultados = CalculadoraBibliaService().sumar_segmentos({
            "libros": [],
            "capitulos": [],
            "versiculos": ["Libro A|1|1", "Libro A|1|2"],
        })
        self.assertEqual([resultado["total"] for resultado in resultados], [1, 2])
        self.assertEqual(
            [resultado["referencia"] for resultado in resultados],
            ["Libro A 1:1", "Libro A 1:2"],
        )


if __name__ == "__main__":
    unittest.main()
