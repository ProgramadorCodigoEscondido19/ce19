import gzip
import json
import unittest

from services.biblia_service import BibliaService
from services.palabras_jesus_service import PalabrasJesusService


class PalabrasJesusTests(unittest.TestCase):
    def setUp(self):
        PalabrasJesusService._cache = None

    def _fragmentos(self, libro, capitulo, versiculo):
        texto = BibliaService.obtener_versiculo(libro, capitulo, versiculo)
        rangos = PalabrasJesusService.rangos(
            libro,
            capitulo,
            versiculo,
            texto,
        )
        return texto, [texto[inicio:fin] for inicio, fin in rangos]

    def test_indice_completo_y_sin_omisiones(self):
        with gzip.open(
            PalabrasJesusService.RUTA_DATOS,
            "rt",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)
        estadisticas = datos["estadisticas"]
        self.assertEqual(estadisticas["versiculos"], 2032)
        self.assertEqual(estadisticas["omitidos"], [])
        self.assertGreater(estadisticas["completos"], 1400)
        self.assertGreater(estadisticas["parciales"], 600)

        indice = PalabrasJesusService.indice_referencias()
        total = sum(
            len(versiculos)
            for capitulos in indice.values()
            for versiculos in capitulos.values()
        )
        self.assertEqual(total, 2032)

    def test_sermon_del_monte_continua_entre_versiculos(self):
        for capitulo, versiculo in ((5, 3), (6, 33), (7, 27)):
            texto = BibliaService.obtener_versiculo("Mateo", capitulo, versiculo)
            self.assertEqual(
                PalabrasJesusService.rangos(
                    "Mateo",
                    capitulo,
                    versiculo,
                    texto,
                ),
                [(0, len(texto))],
            )
        texto_narrador = BibliaService.obtener_versiculo("Mateo", 5, 2)
        self.assertEqual(
            PalabrasJesusService.rangos("Mateo", 5, 2, texto_narrador),
            [],
        )

    def test_versiculo_mixto_excluye_narracion(self):
        texto, fragmentos = self._fragmentos("Mateo", 3, 15)
        self.assertEqual(
            fragmentos,
            ["Deja ahora, porque así conviene que cumplamos toda justicia. "],
        )
        self.assertTrue(texto.startswith("Pero Jesús le respondió:"))
        self.assertTrue(texto.endswith("Entonces le dejó."))

    def test_dichos_breves_y_epistola(self):
        _texto, fragmentos = self._fragmentos("Mateo", 14, 29)
        self.assertEqual(fragmentos, ["Ven."])
        _texto, fragmentos = self._fragmentos("1 Corintios", 11, 24)
        self.assertEqual(
            fragmentos,
            [
                "Tomad, comed; esto es mi cuerpo que por vosotros es partido; "
                "haced esto en memoria de mí."
            ],
        )

    def test_varios_fragmentos_en_un_versiculo(self):
        texto, fragmentos = self._fragmentos("Apocalipsis", 1, 8)
        self.assertEqual(len(fragmentos), 2)
        self.assertEqual(fragmentos[0], "Yo soy el Alfa y la Omega, principio y fin, ")
        self.assertEqual(
            fragmentos[1],
            "el que es y que era y que ha de venir, el Todopoderoso.",
        )
        self.assertIn("dice el Señor", texto)

    def test_correcciones_editoriales_de_mateo(self):
        esperados = {
            (8, 13): [
                "Ve, y como creíste, te sea hecho. "
                "Y su criado fue sanado en aquella misma hora."
            ],
            (9, 6): [
                "Pues para que sepáis que el Hijo del Hombre tiene potestad "
                "en la tierra para perdonar pecados",
                "Levántate, toma tu cama, y vete a tu casa.",
            ],
            (10, 5): [
                "Por camino de gentiles no vayáis, y en ciudad de samaritanos no entréis,"
            ],
            (14, 27): ["¡Tened ánimo; yo soy, no temáis!"],
            (16, 17): [
                "Bienaventurado eres, Simón, hijo de Jonás, porque no te lo reveló "
                "carne ni sangre, sino mi Padre que está en los cielos."
            ],
            (19, 18): [
                "No matarás. No adulterarás. No hurtarás. No dirás falso testimonio."
            ],
            (27, 46): [
                "Elí, Elí, ¿lama sabactani?",
                "Dios mío, Dios mío, ¿por qué me has desamparado?",
            ],
            (28, 20): [
                "enseñándoles que guarden todas las cosas que os he mandado; "
                "y he aquí yo estoy con vosotros todos los días, hasta el fin del mundo. Amén."
            ],
        }
        for referencia, fragmentos_esperados in esperados.items():
            with self.subTest(referencia=referencia):
                _texto, fragmentos = self._fragmentos("Mateo", *referencia)
                self.assertEqual(fragmentos, fragmentos_esperados)


if __name__ == "__main__":
    unittest.main()
