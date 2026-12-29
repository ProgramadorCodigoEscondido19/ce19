"""Pruebas unitarias de nombres y selección de compilación del actualizador."""
import unittest
from unittest.mock import patch

from services import actualizacion_service as actualizacion


def publicacion(numero, version="1.9", *, legado=False, plataforma="windows"):
    nombre = actualizacion.NOMBRES[plataforma]
    extension = actualizacion.EXTENSIONES[plataforma]
    archivo = f"CODIGO-ESCONDIDO-19-{nombre}-v{version}"
    if not legado:
        archivo += f"_nc.{numero}"
    archivo += f".{extension}"
    manifest = f"CE19-{nombre}-actualizacion.json"
    release = {
        "tag_name": f"v{version}_nc.{numero}",
        "assets": [
            {"name": manifest, "state": "uploaded"},
            {"name": archivo, "state": "uploaded", "size": 1024, "digest": "sha256:" + "a" * 64},
        ],
    }
    return release, {"version": version, "compilacion": numero, "plataforma": plataforma}


class TestNombreActualizacion(unittest.TestCase):
    def consultar(self, publicaciones, instalada, plataforma="windows"):
        releases = [r for r, _ in publicaciones]
        manifiestos = {
            actualizacion._url_archivo(r, f"CE19-{actualizacion.NOMBRES[plataforma]}-actualizacion.json"): m
            for r, m in publicaciones
        }

        def leer(url, limite):
            if url.startswith(actualizacion.URL_RELEASES):
                return releases
            return manifiestos[url]

        with patch.object(actualizacion, "_leer_json", side_effect=leer):
            return actualizacion.buscar_paquete(plataforma, instalada)

    def test_nuevo_nombre_windows(self):
        p = self.consultar([publicacion(220683694)], 220683693)
        self.assertTrue(p.url.endswith("CODIGO-ESCONDIDO-19-Windows-v1.9_nc.220683694.zip"))
        self.assertEqual(p.compilacion, 220683694)

    def test_nuevo_nombre_android(self):
        p = self.consultar([publicacion(220683694, plataforma="android")], 220683693, "android")
        self.assertTrue(p.url.endswith("CODIGO-ESCONDIDO-19-Android-v1.9_nc.220683694.apk"))

    def test_nombre_anterior(self):
        p = self.consultar([publicacion(29900000, "1.9.1", legado=True)], 29899999)
        self.assertTrue(p.url.endswith("CODIGO-ESCONDIDO-19-Windows-v1.9.1.zip"))

    def test_mayor_compilacion_independiente_del_orden(self):
        p = self.consultar([publicacion(220683691), publicacion(220683695), publicacion(220683694)], 220683691)
        self.assertEqual(p.compilacion, 220683695)

    def test_no_retrocede(self):
        self.assertIsNone(self.consultar([publicacion(220683693)], 220683694))

    def test_rechaza_huella_invalida(self):
        r, m = publicacion(220683694)
        r["assets"][1]["digest"] = "invalido"
        with self.assertRaises(ValueError):
            self.consultar([(r, m)], 220683693)


if __name__ == "__main__":
    unittest.main()
