"""Casos de diccionarios de CODICOLOR y lectura bíblica."""
import os
import re
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

_storage = tempfile.TemporaryDirectory()
os.environ["FLET_APP_STORAGE_DATA"] = _storage.name

import flet as ft
from logica.analizador_colores import (
    analizar_codigo_visual,
    conteo_colores_palabras,
    exportar_pdf_colores,
    resumen_colores_informe,
    tokenizar,
)
from pathlib import Path
from router import Router
from vistas.analizador_colores import AnalizadorColoresView
from vistas.biblia import BibliaView
from services.contenido_biblia_service import ContenidoBibliaService


def pagina(ancho=390):
    page = MagicMock(width=ancho, height=850, web=False, platform=ft.PagePlatform.WINDOWS)
    page.window = SimpleNamespace(width=ancho, height=850)
    page.overlay = []
    page.services = []
    return page


class CodicolorTest(unittest.TestCase):
    def test_contador_respeta_caracteres_del_diccionario(self):
        self.assertEqual(analizar_codigo_visual("hola matias")["cantidad_letras"], 10)
        self.assertEqual(analizar_codigo_visual("hola matias")["cantidad_palabras"], 2)
        for valores, esperado in (({"CH": 999, "C": 2, "H": 3}, 1), ({"C": 2, "H": 3}, 2), ({"X": 1}, 2)):
            r = analizar_codigo_visual("ch 19", valores)
            self.assertEqual(r["cantidad_letras"], esperado)
            self.assertEqual(r["cantidad_palabras"], 1)

    def test_resumen_colores_suma_cantidades(self):
        r = analizar_codigo_visual("AB", {"A": 10, "B": 20})
        conteos = resumen_colores_informe(r)
        self.assertEqual(sum(conteos["Texto"].values()), 2)
        for digito in range(10):
            self.assertEqual(conteos["Total"][digito], sum(conteos[e][digito] for e in ("Texto", "Primario", "Secundario", "Terciario")))

    def test_conteo_colores_lala_respeta_repeticiones(self):
        resultado = analizar_codigo_visual("LALA")
        self.assertEqual(
            resultado["conteo_colores_palabras"],
            {
                "una_cifra": {1: 2, 4: 2},
                "dos_cifras": {1: 2, 3: 2},
                "total": {1: 4, 3: 2, 4: 2},
            },
        )

    def test_conteo_colores_excluye_valores_de_tres_cifras(self):
        resultado = analizar_codigo_visual("AAB", {"A": 999, "B": 10})
        self.assertEqual(
            conteo_colores_palabras(resultado),
            {
                "una_cifra": {1: 1},
                "dos_cifras": {0: 1, 1: 1},
                "total": {0: 1, 1: 2},
            },
        )

    def test_numeros_escritos_se_cuentan_digito_por_digito(self):
        resultado = analizar_codigo_visual("LALA 19")
        self.assertEqual(
            resultado["conteo_colores_palabras"],
            {
                "una_cifra": {1: 3, 4: 2, 9: 1},
                "dos_cifras": {1: 2, 3: 2},
                "total": {1: 5, 3: 2, 4: 2, 9: 1},
            },
        )
        self.assertEqual(
            analizar_codigo_visual("99")["conteo_colores_palabras"],
            {
                "una_cifra": {9: 2},
                "dos_cifras": {},
                "total": {9: 2},
            },
        )

    def test_pdf_completo_sin_paginas_de_detalle(self):
        resultados = []
        for nombre, valores in (("Biblico", {"CH": 4}), ("Americano", {"C": 3, "H": 8})):
            r = analizar_codigo_visual("CH", valores)
            r["diccionario_nombre"] = nombre
            resultados.append(r)
        with tempfile.TemporaryDirectory() as carpeta:
            for formato, paginas in (("pc", 6), ("celular", 8)):
                ruta = Path(carpeta) / f"{formato}.pdf"
                exportar_pdf_colores(resultados[0], archivo=ruta, formato=formato, resultados=resultados)
                contenido = ruta.read_bytes()
                self.assertIn(f"/Count {paginas}".encode(), contenido)
                self.assertIn(b"Biblico", contenido)
                self.assertIn(b"Americano", contenido)
                self.assertNotIn(b"DETALLE DEL", contenido)
                self.assertEqual(contenido.count(b"RESUMEN DE COLORES"), 2)
                self.assertIn(b"Letras: 1", contenido)
                self.assertIn(b"Letras: 2", contenido)

    def test_pdf_texto_largo_conserva_inicio_y_final(self):
        texto = "INICIO " + "PALABRA " * 180 + "FINAL"
        resultado = analizar_codigo_visual(texto)
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "largo.pdf"
            exportar_pdf_colores(resultado, archivo=ruta, formato="pc")
            contenido = ruta.read_bytes()
            self.assertIn(b"INICIO", contenido)
            self.assertIn(b"FINAL", contenido)
            paginas = re.search(rb"/Type /Pages .*?/Count (\d+)", contenido)
            self.assertIsNotNone(paginas)
            self.assertGreater(int(paginas.group(1)), 2)

    def test_analisis_apilados_y_acciones_por_diccionario(self):
        for ancho in (390, 1280):
            page = pagina(ancho)
            vista = AnalizadorColoresView(page, Router(page, 4))
            resultados = []
            for nombre, valor in (("Biblico", 1), ("Americano", 10), ("Otro", 100)):
                resultado = analizar_codigo_visual("AA", {"A": valor})
                resultado["diccionario_nombre"] = nombre
                resultados.append(resultado)
            vista.resultados_comparacion = resultados
            vista.resultado = resultados[0]
            vista._render_resultado()
            secciones = vista.panel_resultado.controls[1:]
            self.assertEqual(len(secciones), 3)
            for seccion, resultado in zip(secciones, resultados):
                encabezado = seccion.controls[0].content.controls[0].value
                self.assertIn(resultado["diccionario_nombre"], encabezado)
                self.assertEqual(len(seccion.controls), 8)
                titulos_desplegables = [
                    seccion.controls[indice].content.title.value
                    for indice in range(2, 6)
                ]
                self.assertEqual(
                    titulos_desplegables,
                    [
                        "Detalle y estadísticas",
                        "Análisis primario",
                        "Análisis secundario",
                        "Análisis terciario",
                    ],
                )
                self.assertTrue(
                    all(not seccion.controls[indice].content.expanded for indice in range(2, 6))
                )
                # El contenido pesado no se crea hasta abrir la sección.
                detalle = seccion.controls[2].content
                self.assertIsNone(detalle.controls[0].content)
                detalle.expanded = True
                detalle.on_change(SimpleNamespace(control=detalle, data="true"))
                self.assertIsNotNone(detalle.controls[0].content)
                for indice, metodo in enumerate(("guardar_resultado", "abrir_opciones_pdf", "abrir_opciones_copiado")):
                    with patch.object(vista, metodo) as accion:
                        seccion.controls[6].controls[indice].on_click(None)
                        accion.assert_called_once_with(None)
                        self.assertIs(vista.resultado, resultado)
            # Cambiar la escala o refrescar conserva todos los analisis.
            vista._render_resultado()
            self.assertEqual(len(vista.panel_resultado.controls), 4)

    def test_suma_confirmada(self):
        resultado = analizar_codigo_visual("AB", {"A": 10, "B": 20})
        self.assertEqual(resultado["total_codigo"], 30)
        self.assertEqual(resultado["resultado_final"], 3)
        # Primario visible: 30, 3+0=3, final 3 -> 12; reducidos 1+2 -> 3.
        self.assertEqual(resultado["suma_resultados"], 3 + 12 + 3)

    def test_compuestos_solo_si_existen_y_prioriza_el_mas_largo(self):
        self.assertEqual(tokenizar("CH LL", {"C": 1, "H": 2, "L": 3}), ["C", "H", "L", "L"])
        self.assertEqual(tokenizar("CH LL"), ["CH", "LL"])
        self.assertEqual(tokenizar("ABC", {"A": 1, "AB": 4, "ABC": 8}), ["ABC"])

    def test_hebreo_griego_y_digitos_literales(self):
        for texto, valores, esperado in (("אב 19", {"א": 10, "ב": 20}, 40),
                                         ("άλφα", {"Α": 5, "Λ": 10, "Φ": 20}, 40)):
            self.assertEqual(analizar_codigo_visual(texto, valores)["total_codigo"], esperado)

    def test_contenido_y_mapas_biblicos_estan_disponibles(self):
        mapas = ContenidoBibliaService.mapas()
        self.assertEqual(len(mapas), 12)
        self.assertTrue(all(Path(mapa["ruta"]).is_file() for mapa in mapas))
        self.assertEqual(len(ContenidoBibliaService.bloques()), 75)
        self.assertIn("Mois", ContenidoBibliaService.detalle_libro("Éxodo"))
        self.assertEqual(
            ContenidoBibliaService.detalle_libro("1 Samuel"),
            ContenidoBibliaService.detalle_libro("2 Samuel"),
        )
        page = pagina(1280)
        vista = BibliaView(page, Router(page, 4))
        vista.testamento_actual = "antiguo"
        vista.grupo_actual = "TA"
        tarjeta = vista._tarjeta_libro(vista.libros[0])
        self.assertIsNotNone(tarjeta.tooltip)
        self.assertIn(vista.libros[0]["nombre"], tarjeta.tooltip.message)
        vista.panel_lectura = ft.Column()
        vista._render_mapas_biblia()
        self.assertEqual(len(vista.panel_lectura.controls), 2)
        self.assertEqual(len(vista.panel_lectura.controls[1].controls), 12)

    def test_pagina_de_libros_construye_sus_tarjetas(self):
        page = pagina(1280)
        vista = BibliaView(page, Router(page, 4))
        vista.testamento_actual = "antiguo"
        vista.grupo_actual = "TA"
        vista.panel_lectura = ft.Column()

        vista._render_libros()

        self.assertEqual(len(vista.panel_lectura.controls), 2)
        fila = vista.panel_lectura.controls[1]
        self.assertIsInstance(fila, ft.Row)
        self.assertEqual(len(fila.controls), len(vista._libros_grupo_actual()))
        self.assertGreater(len(fila.controls), 0)

    def test_navegacion_movil_solo_reaparece_junto_al_titulo(self):
        page = pagina(390)
        vista = BibliaView(page, Router(page, 4))
        vista._barra_ruta_control = ft.Container(visible=True)
        vista._riel_lectura_control = ft.Container(visible=True)

        vista._al_desplazar_lectura_movil(SimpleNamespace(pixels=240, event_type="end"))
        self.assertFalse(vista._barra_ruta_control.visible)
        self.assertFalse(vista._riel_lectura_control.visible)

        vista._al_desplazar_lectura_movil(SimpleNamespace(pixels=90, event_type="end"))
        self.assertFalse(vista._barra_ruta_control.visible)
        self.assertFalse(vista._riel_lectura_control.visible)

        vista._al_desplazar_lectura_movil(SimpleNamespace(pixels=20, event_type="end"))
        self.assertTrue(vista._barra_ruta_control.visible)
        self.assertTrue(vista._riel_lectura_control.visible)

    def test_comparar_personalizados_y_copiado(self):
        page = pagina()
        vista = AnalizadorColoresView(page, Router(page, 4))
        diccionarios = [{"id": str(i), "nombre": f"Personalizado {i}", "valores": {"A": i}}
                        for i in (1, 10, 100)]
        vista.diccionarios_seleccionados = ["1", "10", "100"]
        vista.texto.value = "AA"
        with patch("vistas.analizador_colores.AlfabetosService.listar", return_value=diccionarios), \
             patch("vistas.analizador_colores.guardar_historial"):
            vista.analizar()
            vista.abrir_diccionarios()
        self.assertEqual([r["total_codigo"] for r in vista.resultados_comparacion], [2, 20, 200])
        vista.resultado = vista.resultados_comparacion[2]
        self.assertIn("Suma de Resultados:", vista._texto_resultados_copiado({}))
        self.assertEqual(vista._resultado_para_guardar()["diccionario_valores"], {"A": 100})
        vista.limpiar()
        self.assertEqual(vista.resultados_comparacion, [])


if __name__ == "__main__":
    unittest.main()
