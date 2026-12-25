import base64
import io
import unittest
import zipfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from ui.voz_biblia import DialogoVozBiblia


class VozBibliaTests(unittest.IsolatedAsyncioTestCase):
    def preparar(self):
        page = SimpleNamespace(width=390, update=Mock())
        servicio = SimpleNamespace(ejecutar=AsyncMock())
        dialogo = DialogoVozBiblia(page, servicio, 1, "Génesis", 1, ["uno", "dos", "tres"], 2)
        return dialogo, servicio.ejecutar

    async def test_guardar_la_toma_actualiza_el_progreso_del_versiculo(self):
        dialogo, comando = self.preparar()
        await dialogo._grabar(None)
        self.assertEqual(dialogo.estado_toma, "grabando")
        comando.assert_awaited_with("grabar", libro=1, capitulo=1, versiculo=2)
        await dialogo._grabar(None)
        self.assertEqual(dialogo.estado_toma, "lista")
        self.assertEqual(dialogo.grabados, set())
        await dialogo._guardar(None)
        self.assertEqual(dialogo.progreso.value, "1 grabados · 2 pendientes")
        self.assertEqual(dialogo.grabados, {2})

    async def test_escucha_capitulo_omite_pendientes_y_respeta_el_orden(self):
        dialogo, comando = self.preparar()
        dialogo.grabados = {3, 1}
        await dialogo._reproducir_capitulo(None)
        comando.assert_awaited_once_with("reproducir", libro=1, capitulo=1,
                                        versiculos=[1, 3], referencia="Génesis 1")

    async def test_toma_completa_es_independiente_de_los_versiculos(self):
        dialogo, comando = self.preparar()
        dialogo.grabados = {2}
        dialogo._elegir(0)
        self.assertEqual(dialogo.boton_grabar.content, "Grabar capítulo completo")
        await dialogo._grabar(None)
        comando.assert_awaited_with("grabar", libro=1, capitulo=1, versiculo=0)
        await dialogo._grabar(None)
        await dialogo._guardar(None)
        self.assertEqual(dialogo.grabados, {0, 2})
        self.assertEqual(dialogo.progreso.value, "1 grabados · 2 pendientes")
        await dialogo._reproducir_capitulo(None)
        comando.assert_awaited_with("reproducir", libro=1, capitulo=1,
                                    versiculos=[0], referencia="Génesis 1")

    async def test_respaldo_incluye_solo_las_tomas_grabadas(self):
        dialogo, comando = self.preparar()
        dialogo.grabados = {3, 1}
        comando.return_value = {"extension": "webm", "base64": base64.b64encode(b"muestra").decode()}
        with patch("ui.voz_biblia.ArchivoLocalService._guardar_bytes_async", new_callable=AsyncMock) as guardar:
            await dialogo._exportar(None)
        archivo = guardar.await_args.args[1]
        with zipfile.ZipFile(io.BytesIO(archivo)) as respaldo:
            self.assertEqual(respaldo.namelist(), ["Versículo 001.webm", "Versículo 003.webm"])
            self.assertEqual(respaldo.read("Versículo 003.webm"), b"muestra")
