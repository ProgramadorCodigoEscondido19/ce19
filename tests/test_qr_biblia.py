import io
import unittest

from PIL import Image
import zxingcpp

from services.qr_biblia_service import (
    SeleccionQRDemasiadoLarga,
    generar_qr_versiculos,
    texto_versiculos_qr,
)


class QRBibliaTest(unittest.TestCase):
    def decodificar(self, datos):
        with Image.open(io.BytesIO(datos)) as imagen:
            resultado = zxingcpp.read_barcode(imagen.convert("RGB"))
        self.assertIsNotNone(resultado, "El PNG no pudo escanearse")
        return resultado.text

    def test_un_versiculo_unicode(self):
        # Ejemplo de prueba inventado: no es una traducción bíblica.
        verso = {"referencia": "Libro 1:1", "texto": "¡Prueba con ñ y acentos: á, é, í, ó, ú!"}
        qr = generar_qr_versiculos([verso])
        self.assertTrue(qr.png.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(self.decodificar(qr.png), verso["referencia"] + "\n" + verso["texto"])
        self.assertEqual(qr.cantidad, 1)

    def test_varios_versiculos_exactos(self):
        versos = [
            {"referencia": "Libro 1:2", "texto": "Texto de prueba 2."},
            {"referencia": "Otro libro 4:3", "texto": "Texto de prueba 3.\nSegunda línea."},
        ]
        qr = generar_qr_versiculos(versos)
        self.assertEqual(qr.cantidad, 2)
        self.assertEqual(self.decodificar(qr.png), texto_versiculos_qr(versos)[0])
        self.assertEqual(qr.bytes_texto, len(qr.texto.encode("utf-8")))

    def test_qr_denso_no_recorta(self):
        versos = [{"referencia": "Libro 2:1", "texto": "a" * 2000}]
        qr = generar_qr_versiculos(versos)
        self.assertEqual(self.decodificar(qr.png), texto_versiculos_qr(versos)[0])

    def test_demasiado_texto(self):
        with self.assertRaises(SeleccionQRDemasiadoLarga):
            generar_qr_versiculos([{"referencia": "Libro 1:1", "texto": "ñ" * 2000}])

    def test_sin_seleccion(self):
        with self.assertRaises(ValueError):
            generar_qr_versiculos([])

    def test_sin_texto(self):
        with self.assertRaises(ValueError):
            generar_qr_versiculos([{"referencia": "Libro 1:1", "texto": ""}])


if __name__ == "__main__":
    unittest.main()
