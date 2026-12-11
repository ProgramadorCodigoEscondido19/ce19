"""Regresiones de lectura y persistencia; no utiliza los datos del usuario."""
import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import MagicMock, patch

# Las rutas se resuelven durante los imports de la aplicacion.
_storage = tempfile.TemporaryDirectory()
os.environ["FLET_APP_STORAGE_DATA"] = _storage.name

from logica.biblia import (
    cargar_comentarios, cargar_resaltados,
    guardar_comentarios, guardar_resaltados,
)
from services.app_config_service import AppConfigService
from services.biblia_service import BibliaService
from services.concordancia_service import ConcordanciaService
from vistas.biblia import (
    ABREVIATURAS_CONCORDANCIA,
    ABREVIATURAS_LIBROS,
    GRUPOS_BIBLIA,
    BibliaView,
)


class IntegridadBibliaTest(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.ruta = Path(self.temporal.name) / "datos.json"
        self.libros = [{
            "nombre": "Prueba", "capitulos": [["amor y paz", "ultimo"], ["final"]],
            "secciones": [[{"titulo": "Inicio"}], [{"titulo": "Fin"}]],
            "parrafos": [[1], [2]],
        }]

    def test_indices_invalidos_no_devuelven_final(self):
        with patch.object(BibliaService, "libro_por_nombre", return_value=self.libros[0]):
            for indice in (0, -1, -2, "0", None, "invalido", 999):
                for metodo in ("obtener_capitulo", "obtener_parrafos"):
                    self.assertEqual(getattr(BibliaService, metodo)("Prueba", indice), [])
                self.assertEqual(BibliaService.obtener_versiculo("Prueba", 1, indice), "")
            self.assertEqual(BibliaService.obtener_versiculo("Prueba", 1, 2), "ultimo")

    def test_resaltados_danados_o_tipo_incorrecto(self):
        for contenido in ('{', 'null', '[]', '42', '"texto"'):
            self.ruta.write_text(contenido, encoding="utf-8")
            self.assertEqual(cargar_resaltados(self.ruta), {})
            self.assertEqual(cargar_comentarios(self.ruta), {})

    def test_guardados_conservan_texto(self):
        datos = {"Prueba|1|1": {"texto": "Anotación"}}
        for guardar, cargar in ((guardar_resaltados, cargar_resaltados),
                                (guardar_comentarios, cargar_comentarios)):
            guardar(datos, self.ruta)
            self.assertEqual(cargar(self.ruta), datos)

    def test_escrituras_concurrentes_generan_json_completo(self):
        def guardar(numero):
            AppConfigService.guardar_json(self.ruta, {"numero": numero, "texto": "ñ" * 1000})
        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(guardar, range(60)))
        datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        self.assertIn(datos["numero"], range(60))
        self.assertEqual(datos["texto"], "ñ" * 1000)
        self.assertEqual(list(self.ruta.parent.glob("*.tmp")), [])

    def test_fallo_de_reemplazo_conserva_original_y_limpia_temporal(self):
        self.ruta.write_text('{"original": true}', encoding="utf-8")
        with patch.object(Path, "replace", side_effect=OSError("fallo simulado")):
            with self.assertRaises(OSError):
                AppConfigService.guardar_json(self.ruta, {"nuevo": True})
        self.assertEqual(json.loads(self.ruta.read_text()), {"original": True})
        self.assertEqual(list(self.ruta.parent.glob("*.tmp")), [])

    def test_comentarios_ya_no_guardan_referencias(self):
        vista = BibliaView.__new__(BibliaView)
        vista.comentarios = {
            "Prueba|1|1": {"texto": "Anterior", "referencias": ["Juan 3:16"]}
        }

        vista._guardar_datos_comentario("Prueba|1|1", "Actualizado")

        self.assertEqual(vista.comentarios["Prueba|1|1"], {"texto": "Actualizado"})
        self.assertFalse(hasattr(BibliaService, "parsear_referencia"))
        self.assertFalse(hasattr(BibliaService, "cargar_historial_referencias"))

    def test_notas_conservan_temas_multiples_sin_campos_obsoletos(self):
        vista = BibliaView.__new__(BibliaView)
        vista.comentarios = {
            "Prueba|1|1": {
                "texto": "Anterior",
                "referencias": ["Juan 3:16"],
            }
        }

        vista._guardar_datos_comentario(
            "Prueba|1|1",
            "Actualizado",
            "Ángeles, Oración, ángeles",
        )

        self.assertEqual(
            vista.comentarios["Prueba|1|1"],
            {"texto": "Actualizado", "temas": ["Ángeles", "Oración"]},
        )

    def test_tamano_lectura_se_limita_entre_7_y_44(self):
        vista = BibliaView.__new__(BibliaView)
        self.assertEqual(vista._normalizar_tamano_fuente(-10), 7)
        self.assertEqual(vista._normalizar_tamano_fuente(0), 7)
        self.assertEqual(vista._normalizar_tamano_fuente(7), 7)
        self.assertEqual(vista._normalizar_tamano_fuente(44), 44)
        self.assertEqual(vista._normalizar_tamano_fuente(100), 44)

    def test_arquitectura_clasifica_los_66_libros_una_sola_vez(self):
        indices_antiguo = [
            indice
            for _codigo, _titulo, _subtitulo, indices in GRUPOS_BIBLIA["antiguo"]
            for indice in indices
        ]
        indices_nuevo = [
            indice
            for _codigo, _titulo, _subtitulo, indices in GRUPOS_BIBLIA["nuevo"]
            for indice in indices
        ]
        self.assertEqual(sorted(indices_antiguo), list(range(39)))
        self.assertEqual(sorted(indices_nuevo), list(range(39, 66)))
        self.assertEqual(len(set(indices_antiguo + indices_nuevo)), 66)
        self.assertEqual(len(ABREVIATURAS_LIBROS), 66)
        self.assertEqual(len(ABREVIATURAS_CONCORDANCIA), 66)

    def test_concordancia_comprimida_se_carga_y_busca_sin_reactivar_busqueda_biblica(self):
        self.assertGreater(len(ConcordanciaService.entradas()), 3000)
        palabras = [entrada.get("palabra") for entrada in ConcordanciaService.buscar("amor", limite=10)]
        self.assertIn("Amor", palabras)
        self.assertFalse(hasattr(BibliaService, "indice_busqueda"))

    def test_referencia_de_concordancia_abre_el_versiculo_exacto(self):
        vista = BibliaView.__new__(BibliaView)
        vista.libros = [
            {"nombre": f"Libro {indice}"}
            for indice in range(66)
        ]
        vista.ir_a_verso_clave = MagicMock()
        vista._snack = MagicMock()

        vista._abrir_referencia_concordancia("Job", "26.6")

        vista.ir_a_verso_clave.assert_called_once_with("Libro 17|26|6")
        vista._snack.assert_not_called()

    def test_busqueda_ya_no_forma_parte_del_servicio(self):
        self.assertFalse(hasattr(BibliaService, "indice_busqueda"))

    def test_carga_concurrente_y_refresco_de_libros(self):
        class ServicioAislado(BibliaService):
            _cache_libros = None
            _cache_libros_por_nombre = None
        with patch("services.biblia_service.cargar_biblia", return_value=self.libros) as cargar:
            with ThreadPoolExecutor(max_workers=8) as executor:
                libros = list(executor.map(lambda _: ServicioAislado.libros(), range(30)))
            cargar.assert_called_once()
            self.assertTrue(all(resultado is libros[0] for resultado in libros))
            ServicioAislado.libro_por_nombre("Prueba")
            ServicioAislado.libros(refrescar=True)
            self.assertEqual(ServicioAislado.libro_por_nombre("Prueba"), self.libros[0])


if __name__ == "__main__":
    unittest.main()
