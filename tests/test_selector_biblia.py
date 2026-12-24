import unittest
from unittest.mock import patch

from services.calculadora_biblia_service import CalculadoraBibliaService
from ui.selector_biblia import (
    SelectorBibliaCuadricula,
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

    def test_caja_todo_selecciona_la_biblia_completa(self):
        selector = SelectorBibliaCuadricula(
            None,
            self.libros,
            lambda seleccion: None,
            permitir_todo=True,
        )

        selector._alternar_todo()

        self.assertEqual(selector.seleccion["libros"], {"Libro A", "Libro B"})
        self.assertEqual(
            len(expandir_seleccion_biblica(self.libros, selector.seleccion)),
            5,
        )

    def test_volver_en_el_selector_conserva_los_versiculos_marcados(self):
        confirmadas = []
        selector = SelectorBibliaCuadricula(None, self.libros, confirmadas.append)
        selector._renderizar()
        selector.rejilla.controls[0].on_tap(None)  # Antiguo Testamento
        selector.rejilla.controls[0].on_tap(None)  # Torá
        selector.rejilla.controls[0].on_tap(None)  # Libro A
        selector._tocar_capitulo(1)
        selector._tocar_versiculo(2)

        selector._volver()
        self.assertEqual(selector.libro_activo, "Libro A")
        selector._volver()
        self.assertEqual(selector.grupo_activo[0], "TA")
        selector._volver()
        self.assertEqual(selector.testamento_activo, "antiguo")
        selector._volver()
        self.assertEqual(selector.paso, "testamentos")
        selector._confirmar()

        self.assertEqual(confirmadas[0]["versiculos"], ["Libro A|1|2"])

    def test_texto_literal_respeta_libro_capitulo_versiculo_y_contenido(self):
        vista = BibliaView.__new__(BibliaView)
        vista.libros = self.libros

        texto = vista._texto_literal_para_descarga(
            ["Libro A|1|2", "Libro B|1|1"]
        )

        self.assertIn("LIBRO A\n\nCapítulo 1\n2 dos", texto)
        self.assertIn("LIBRO B\n\nCapítulo 1\n1 cuatro", texto)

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
