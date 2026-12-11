from datetime import date
import unittest

from logica.orbitas_apophis import (
    EfemeridesApophis,
    FECHA_DESCUBRIMIENTO,
    FECHA_IMPACTO,
    TRAMO_HIPOTETICO_DIAS,
)
from vistas.orbita_apophis import OrbitaApophisView


class OrbitasApophisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.efemerides = EfemeridesApophis()

    def test_cubre_desde_descubrimiento_hasta_impacto(self):
        self.assertEqual(self.efemerides.inicio, FECHA_DESCUBRIMIENTO)
        self.assertEqual(self.efemerides.fin, FECHA_IMPACTO)
        self.assertEqual(self.efemerides.indice_fecha(date(1900, 1, 1)), 0)
        self.assertEqual(self.efemerides.fecha_indice(10**9), FECHA_IMPACTO)

    def test_posiciones_son_heliocentricas_y_finitas(self):
        indice = self.efemerides.indice_fecha(date(2026, 12, 6))
        for nombre in ("mercurio", "tierra", "jupiter", "pluton", "apophis"):
            x, y = self.efemerides.posicion(nombre, indice)
            self.assertLess(abs(x), 50)
            self.assertLess(abs(y), 50)
        self.assertNotEqual(self.efemerides.posicion_3d("apophis", indice)[2], 0)

    def test_tramo_hipotetico_termina_en_la_tierra(self):
        final = self.efemerides.cantidad_dias - 1
        self.assertEqual(self.efemerides.posicion_apophis(final), self.efemerides.posicion("tierra", final))
        antes = final - TRAMO_HIPOTETICO_DIAS
        self.assertEqual(self.efemerides.posicion_apophis(antes), self.efemerides.posicion("apophis", antes))

    def test_distancia_3d_desciende_hasta_cero_en_el_impacto(self):
        final = self.efemerides.cantidad_dias - 1
        self.assertGreater(self.efemerides.distancia_tierra_apophis_km(final - 10), 0)
        self.assertAlmostEqual(self.efemerides.distancia_tierra_apophis_km(final), 0, places=5)

    def test_boton_hoy_vuelve_a_la_fecha_actual_y_detiene(self):
        vista = OrbitaApophisView(None)
        vista.indice = 0
        vista._reproduciendo = True
        vista._ir_a_hoy()
        self.assertFalse(vista._reproduciendo)
        self.assertEqual(vista.indice, float(vista.efemerides.indice_fecha(date.today())))


if __name__ == "__main__":
    unittest.main()
