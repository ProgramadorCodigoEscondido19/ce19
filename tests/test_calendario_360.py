import unittest
from datetime import datetime

from logica.calendario_360 import calcular_calendario_360
from vistas.tiempo import TiempoView


class Calendario360ActivoTest(unittest.TestCase):
    def test_modulo_y_vista_tiempo_conservan_la_funcion_activa(self):
        self.assertIsNotNone(TiempoView)
        resultado = calcular_calendario_360(datetime(2029, 4, 11))
        self.assertEqual(resultado["anio"], 6000)
        self.assertEqual(resultado["mes_numero"], 1)
        self.assertEqual(resultado["dia_mes"], 1)


if __name__ == "__main__":
    unittest.main()
