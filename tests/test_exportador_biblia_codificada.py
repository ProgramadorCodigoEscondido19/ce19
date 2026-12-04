import tempfile
import unittest
from pathlib import Path

from services.exportador_biblia_codificada import ExportadorBibliaCodificada


class ExportadorBibliaCodificadaTest(unittest.TestCase):
    def setUp(self):
        self.exportador = ExportadorBibliaCodificada()

    def test_pdf_salta_solo_entre_palabras_codificadas(self):
        codigo = "1_2_3__4_5__6_7_8"
        lineas = self.exportador._envolver_pdf(codigo, ancho=7)

        self.assertEqual("".join(lineas), codigo)
        self.assertEqual(lineas, ["1_2_3__", "4_5__", "6_7_8"])
        self.assertTrue(all(linea.endswith("__") for linea in lineas[:-1]))

    def test_pdf_no_corta_una_palabra_mas_larga_que_el_renglon(self):
        palabra = "1_2_3_4_5_6_7_8_9"
        self.assertEqual(self.exportador._envolver_pdf(palabra, ancho=8), [palabra])
        self.assertLess(self.exportador._tamano_pdf_para_linea(palabra, 9, ancho_maximo=40), 9)

    def test_documento_y_pdf_conservan_doble_guion(self):
        versos = [
            {
                "libro": "Juan",
                "capitulo": 1,
                "versiculo": 1,
                "texto": "LALA LALA",
            }
        ]
        lineas = self.exportador.construir_documento(versos)
        codigo = lineas[-1]["texto"]

        self.assertIn("__", codigo)
        self.assertEqual("".join(self.exportador._envolver_pdf(codigo, ancho=12)), codigo)

        with tempfile.TemporaryDirectory() as carpeta:
            destino = Path(carpeta) / "biblia.pdf"
            self.exportador._crear_pdf(lineas, destino)
            self.assertTrue(destino.read_bytes().startswith(b"%PDF-1.4"))


if __name__ == "__main__":
    unittest.main()
