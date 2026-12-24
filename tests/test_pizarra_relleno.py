import unittest

from logica.pizarra_imagen import calcular_relleno_zona, rectangulos_relleno


class RellenoPizarraTests(unittest.TestCase):
    def setUp(self):
        self.pizarra = {"fondo": "#FFFFFF", "objetos": []}
        self.limites = (0, 0, 90, 80)

    def trazo(self, *puntos):
        self.pizarra["objetos"].append({"tipo": "trazo", "puntos": puntos, "grosor": 3})

    def test_rellena_solo_un_segmento_del_dibujo_libre(self):
        self.trazo((10, 10), (80, 10), (80, 70))
        self.trazo((80, 70), (10, 70), (10, 10))
        self.trazo((45, 10), (45, 70))
        zona = calcular_relleno_zona(self.pizarra, (25, 30), "#8E24AA", self.limites)
        self.assertIsNotNone(zona)
        self.assertLess(zona["hasta"][0], 45)
        self.assertGreater(zona["desde"][0], 10)
        self.assertEqual(self.pizarra["fondo"], "#FFFFFF")
        self.pizarra["objetos"].append(zona)
        otra_zona = calcular_relleno_zona(self.pizarra, (65, 30), "#757575", self.limites)
        self.assertGreater(otra_zona["desde"][0], 45)
        self.assertTrue(list(rectangulos_relleno(zona)))

    def test_un_contorno_abierto_no_cambia_el_lienzo(self):
        self.trazo((10, 10), (80, 10), (80, 70), (10, 70))
        self.assertIsNone(calcular_relleno_zona(self.pizarra, (25, 30), "#8E24AA", self.limites))
        self.assertEqual(len(self.pizarra["objetos"]), 1)
