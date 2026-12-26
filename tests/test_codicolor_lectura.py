"""Casos de diccionarios de CODICOLOR y lectura bíblica."""
import asyncio
import os
import re
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

_storage = tempfile.TemporaryDirectory()
os.environ["FLET_APP_STORAGE_DATA"] = _storage.name

import flet as ft
from logica.analizador_colores import (
    DIGITO_COLORES,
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
    def test_codicolor_muestra_texto_coloreado_y_detalle_por_palabra(self):
        valores = {"H": 9, "O": 18, "L": 13, "A": 1}
        page = pagina(390)
        vista = AnalizadorColoresView(page, Router(page, 4))
        vista.resultado = analizar_codigo_visual("HOLA", valores)

        control = vista._bloques_caracteres()
        palabra = control.content.controls[0].controls[0]
        segmentos = palabra.content.controls

        self.assertEqual("".join(segmento.value for segmento in segmentos), "HOLA")
        self.assertIsNone(palabra.width)
        self.assertIsNone(palabra.height)
        self.assertEqual(segmentos[0].color, "#FFFFFF")
        self.assertEqual(len(segmentos[0].style.shadow), 4)
        self.assertIsNone(segmentos[0].height)
        self.assertEqual(palabra.tooltip.message, "9 + 18 + 13 + 1 = 41")
        self.assertEqual(palabra.tooltip.trigger_mode, ft.TooltipTriggerMode.TAP)
        # El toque queda reservado al Tooltip; un on_click adicional impide
        # que Flet abra el detalle en Android.
        self.assertIsNone(palabra.on_click)
        self.assertFalse(hasattr(vista, "_bloque_caracter"))

    def test_codicolor_cursor_abre_y_cierra_detalle_sin_click(self):
        page = pagina(1280)
        vista = AnalizadorColoresView(page, Router(page, 4))
        vista.resultado = analizar_codigo_visual("AB", {"A": 1, "B": 2})
        control = vista._bloques_caracteres()
        palabra = control.content.controls[0].controls[0]

        self.assertIsNone(palabra.on_click)
        self.assertEqual(palabra.tooltip.message, "1 + 2 = 3")
        self.assertIsNone(palabra.tooltip.trigger_mode)
        palabra.on_hover(SimpleNamespace(data="true"))
        self.assertEqual(palabra.bgcolor, "#EEE6FB")
        palabra.on_hover(SimpleNamespace(data="false"))
        self.assertIsNone(palabra.bgcolor)

    def test_codicolor_texto_largo_muestra_suma_en_cada_palabra(self):
        page = pagina(390)
        vista = AnalizadorColoresView(page, Router(page, 4))
        vista.resultado = analizar_codigo_visual(" ".join(["AB"] * 400), {"A": 1, "B": 2})

        control = vista._bloques_caracteres()
        bloques = control.content.controls

        self.assertGreater(len(bloques), 1)
        self.assertEqual(bloques[0].controls[0].tooltip.message, "1 + 2 = 3")
        self.assertEqual(bloques[-1].controls[-1].tooltip.message, "1 + 2 = 3")

    def test_pdf_codicolor_usa_letras_coloreadas_y_borde_marron_para_blanco(self):
        resultado = analizar_codigo_visual(
            "HOLA",
            {"H": 9, "O": 18, "L": 13, "A": 1},
        )
        with tempfile.TemporaryDirectory() as carpeta:
            for formato in ("pc", "celular"):
                ruta = Path(carpeta) / f"coloreado_{formato}.pdf"
                exportar_pdf_colores(resultado, archivo=ruta, formato=formato)
                contenido = ruta.read_bytes()
                self.assertIn(b"0.992 0.847 0.208 rg", contenido)
                self.assertIn(b"0.475 0.333 0.282 RG", contenido)
                self.assertIn(b"2 Tr", contenido)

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

    def test_navegacion_por_ventanas_y_acciones_por_diccionario(self):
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
            ventana_resultados = vista.panel_resultado.controls[0].content
            secciones = ventana_resultados.controls[2].controls
            self.assertEqual(len(secciones), 3)
            for seccion, resultado in zip(secciones, resultados):
                columna = seccion.content
                self.assertEqual(columna.controls[0].value, resultado["diccionario_nombre"])
                tarjetas = columna.controls[1].content.controls
                self.assertEqual(len(tarjetas), 4)
                self.assertEqual(
                    [tarjeta.data["etiqueta"] for tarjeta in tarjetas],
                    ["Primario", "Secundario", "Terciario", "Total"],
                )
                for tarjeta in tarjetas:
                    esperado = DIGITO_COLORES[tarjeta.data["reducido"]]["hex"]
                    self.assertEqual(tarjeta.bgcolor, esperado)

                acciones_y_detalles = columna.controls[2]
                acciones = acciones_y_detalles.controls[0]
                self.assertEqual(len(acciones.controls), 2)
                for indice, metodo in enumerate(("abrir_opciones_pdf", "abrir_opciones_copiado")):
                    with patch.object(vista, metodo) as accion:
                        acciones.controls[indice].on_click(None)
                        accion.assert_called_once_with(None)
                        self.assertIs(vista.resultado, resultado)

            # El botón abre una ventana intermedia con cinco cajas.
            primera = secciones[0].content
            primera.controls[2].controls[1].on_click(None)
            menu = vista.panel_resultado.controls[0].content.controls[2]
            cajas = menu.controls[1].controls
            self.assertEqual(len(cajas), 5)
            titulos_desplegables = [caja.content.controls[1].value for caja in cajas]
            self.assertEqual(
                titulos_desplegables,
                [
                    "Texto coloreado",
                    "Estadísticas",
                    "Análisis primario",
                    "Análisis secundario",
                    "Análisis terciario",
                ],
            )

            # Cada caja abre una pantalla individual y permite regresar.
            cajas[0].on_click(None)
            self.assertEqual(
                vista.panel_resultado.controls[0].content.controls[0].controls[-1].value,
                "Texto coloreado",
            )
            vista.panel_resultado.controls[0].content.controls[0].controls[0].content.on_click(None)
            menu = vista.panel_resultado.controls[0].content.controls[2]
            self.assertEqual(len(menu.controls[1].controls), 5)

            # Cambiar la escala o refrescar conserva todos los resultados.
            vista._render_resultado()
            self.assertEqual(len(vista.panel_resultado.controls), 1)
            self.assertEqual(
                len(vista.panel_resultado.controls[0].content.controls[2].controls),
                3,
            )

    def test_consulta_fecha_usa_casillas_numericas_y_analiza(self):
        page = pagina(390)
        vista = AnalizadorColoresView(page, Router(page, 4))

        with patch("vistas.analizador_colores.mostrar_dialogo") as mostrar:
            vista.abrir_consulta_fecha()

        dialogo = mostrar.call_args.args[1]
        fila_fecha = dialogo.content.controls[1]
        dia, mes, anio = fila_fecha.controls[0], fila_fecha.controls[2], fila_fecha.controls[4]
        for campo in (dia, mes, anio):
            self.assertEqual(campo.keyboard_type, ft.KeyboardType.NUMBER)
            self.assertIsInstance(campo.input_filter, ft.NumbersOnlyInputFilter)

        dia.value = "7"
        mes.value = "3"
        anio.value = "2029"
        with patch.object(vista, "analizar") as analizar:
            dialogo.actions[1].on_click(None)

        self.assertEqual(vista.texto.value, "07-03-2029")
        self.assertEqual(vista.texto.label, "Fecha consultada")
        analizar.assert_called_once_with()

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

    def test_vista_movil_fija_sin_superposicion_ni_flecha_volver(self):
        page = pagina(390)
        vista = BibliaView(page, Router(page, 4))
        vista.libro_actual = vista.libros[0]["nombre"]
        vista._ubicar_libro_en_arquitectura(vista.libro_actual)

        self.assertIsInstance(vista.panel_lectura, ft.Column)
        self.assertIsNone(vista.panel_lectura.on_scroll)

        vista.modo_vista = "Portada"
        barra_portada = vista._barra_funcion_biblia().content
        self.assertEqual(barra_portada.controls[0].content.border_radius, 17)
        vista.modo_vista = "Mapas"
        barra_mapa = vista._barra_funcion_biblia().content
        self.assertEqual(
            barra_mapa.controls[0].content.content.icon,
            ft.Icons.HOME_OUTLINED,
        )

        vista.modo_vista = "Grupos"
        contenido_grupos = vista._contenido()
        fila_grupos = contenido_grupos.controls[0].content
        self.assertEqual(len(fila_grupos.controls), 3)
        boton_inicio = fila_grupos.controls[0].content
        self.assertEqual(
            boton_inicio.content.content.icon,
            ft.Icons.HOME_OUTLINED,
        )
        with patch.object(vista, "ir_inicio_biblia") as volver:
            boton_inicio.on_tap(None)
            volver.assert_called_once_with()

        vista.modo_vista = "Capitulos"
        contenido_capitulos = vista._contenido()
        self.assertIsInstance(contenido_capitulos, ft.Column)
        self.assertIsNone(vista.panel_lectura.on_scroll)
        self.assertEqual(vista.panel_lectura.controls[-1].height, 74)
        self.assertIs(contenido_capitulos.controls[0], vista._barra_ruta_control)
        fila_ruta = vista._barra_ruta_control.content
        self.assertEqual(len(fila_ruta.controls), 4)
        boton_inicio_capitulos = fila_ruta.controls[0]
        self.assertEqual(
            boton_inicio_capitulos.content.content.icon,
            ft.Icons.HOME_OUTLINED,
        )
        ruta_central = fila_ruta.controls[2].content.controls
        self.assertEqual(
            [control.content.content.value for control in ruta_central],
            [vista.grupo_actual, vista._abreviatura_libro()],
        )
        area = contenido_capitulos.controls[1]
        self.assertIsInstance(area, ft.Stack)
        self.assertIsNone(area.controls[0].padding)
        botones = area.controls[1].content.controls
        self.assertEqual(len(botones), 1)
        self.assertEqual(botones[0].content.icon, ft.Icons.MENU)
        self.assertTrue(all(boton.bgcolor == ft.Colors.WHITE for boton in botones))

        vista.modo_vista = "Versiculos"
        contenido_versiculos = vista._contenido()
        self.assertIsInstance(contenido_versiculos, ft.Column)
        self.assertIsNone(vista.panel_lectura.on_scroll)
        self.assertEqual(vista.panel_lectura.controls[-1].height, 132)
        botones_lectura = contenido_versiculos.controls[1].controls[1].content.controls
        self.assertEqual(len(botones_lectura), 2)
        self.assertEqual(botones_lectura[0].content.icon, ft.Icons.HANDYMAN_OUTLINED)
        self.assertEqual(botones_lectura[1].content.icon, ft.Icons.MENU)

        herramientas = vista._menu_herramientas_biblia()
        self.assertNotIn("Notas de la Biblia", [item.content for item in herramientas.items])

    def test_pc_no_muestra_flecha_volver_lateral(self):
        page = pagina(1280)
        vista = BibliaView(page, Router(page, 4))
        vista.libro_actual = vista.libros[0]["nombre"]
        vista._ubicar_libro_en_arquitectura(vista.libro_actual)
        vista.modo_vista = "Versiculos"

        contenido = vista._contenido()

        fila = contenido.controls[1]
        self.assertEqual(len(fila.controls), 2)
        self.assertIsInstance(fila.controls[0], ft.Container)
        self.assertIsInstance(fila.controls[1], ft.Container)
        self.assertEqual(
            fila.controls[1].content.controls[0].icon,
            ft.Icons.HANDYMAN_OUTLINED,
        )

        vista.modo_vista = "Capitulos"
        contenido_capitulos = vista._contenido()
        self.assertEqual(len(contenido_capitulos.controls[1].controls), 1)

        barra = vista._barra_ruta()
        ruta = barra.content.controls[0]
        boton_inicio = ruta.controls[0]
        self.assertEqual(boton_inicio.content.content.value, "‹ INICIO")
        with patch.object(vista, "ir_inicio_biblia") as inicio:
            boton_inicio.on_tap(None)
            inicio.assert_called_once_with()

    def test_barra_movil_con_abreviaturas_largas_conserva_flechas_capitulo(self):
        page = pagina(320)
        vista = BibliaView(page, Router(page, 4))
        vista.testamento_actual = "nuevo"
        vista.grupo_actual = "EPIS"
        vista.libro_actual = vista.libros[44]["nombre"]
        vista.capitulo_actual = 9999
        vista.modo_vista = "Versiculos"

        barra = vista._barra_ruta_movil()
        fila = barra.content
        ruta = fila.controls[2].content.controls

        self.assertEqual(fila.controls[0].content.content.icon, ft.Icons.HOME_OUTLINED)
        self.assertEqual(ruta[-3].icon, ft.Icons.CHEVRON_LEFT)
        self.assertEqual(ruta[-1].icon, ft.Icons.CHEVRON_RIGHT)
        self.assertEqual(ruta[-3].width, 24)
        self.assertEqual(ruta[-1].width, 24)
        anchos = [
            control.width if isinstance(control, ft.IconButton) else control.content.width
            for control in ruta
        ]
        self.assertLessEqual(sum(anchos) + (len(anchos) - 1) * 2, 170)
        self.assertTrue(
            all(
                control.content.width <= 42
                for control in ruta
                if isinstance(control, ft.GestureDetector)
            )
        )

    def test_inicio_biblia_regresa_directamente_a_portada(self):
        page = pagina(1280)
        vista = BibliaView(page, Router(page, 4))
        vista.modo_vista = "Versiculos"
        vista.testamento_actual = "nuevo"
        vista.grupo_actual = "HIS"
        vista._refrescar_estructura = MagicMock()

        vista.ir_inicio_biblia()

        self.assertEqual(vista.modo_vista, "Portada")
        self.assertIsNone(vista.testamento_actual)
        self.assertIsNone(vista.grupo_actual)
        vista._refrescar_estructura.assert_called_once_with()

    def test_flecha_fisica_repetida_desplaza_sin_acumular_animaciones(self):
        page = pagina(1280)
        vista = BibliaView(page, Router(page, 4))
        vista.router.ruta_actual = "biblia"
        vista.router._contenido_teclado = vista.panel_lectura
        evento = SimpleNamespace(
            key="Arrow Down",
            ctrl=False,
            alt=False,
            meta=False,
        )

        with patch.object(vista.panel_lectura, "scroll_to", new_callable=AsyncMock) as desplazar:
            asyncio.run(vista.router._desplazar_con_flechas(evento))
            asyncio.run(vista.router._desplazar_con_flechas(evento))
            self.assertEqual(desplazar.await_count, 2)
            desplazar.assert_awaited_with(delta=58, duration=0)

    def test_lector_pc_escucha_pulsacion_y_repeticion_de_tecla(self):
        page = pagina(1280)
        vista = BibliaView(page, Router(page, 4))
        vista.aviso_aceptado = True

        vista.router.root = ft.Container()
        vista.router._montar_contenido(vista.obtener_vista())
        control = vista.router.root.content

        self.assertIsInstance(control, ft.KeyboardListener)
        self.assertIsNotNone(control.on_key_down)
        self.assertIsNotNone(control.on_key_repeat)
        self.assertTrue(control.autofocus)

    def test_flechas_horizontales_cambian_capitulo_en_computadora(self):
        page = pagina(1280)
        vista = BibliaView(page, Router(page, 4))
        vista.router.ruta_actual = "biblia"
        vista.router.vistas["biblia"] = vista
        vista.aviso_aceptado = True
        vista.modo_vista = "Versiculos"
        vista.cambiar_capitulo_con_flecha = MagicMock()

        for tecla, direccion in (("Arrow Left", -1), ("Arrow Right", 1)):
            asyncio.run(vista.router._desplazar_con_flechas(SimpleNamespace(
                key=tecla, ctrl=False, alt=False, meta=False,
            )))
            vista.cambiar_capitulo_con_flecha.assert_called_with(direccion)

    def test_deslizamiento_horizontal_cambia_capitulo_en_celular(self):
        page = pagina(390)
        vista = BibliaView(page, Router(page, 4))
        vista.modo_vista = "Versiculos"
        vista.cambiar_capitulo_con_flecha = MagicMock()

        vista._iniciar_deslizamiento_capitulo()
        vista._actualizar_deslizamiento_capitulo(
            SimpleNamespace(primary_delta=-82, local_delta=None)
        )
        vista._finalizar_deslizamiento_capitulo(
            SimpleNamespace(primary_velocity=0)
        )

        vista.cambiar_capitulo_con_flecha.assert_called_once_with(1)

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
        version_antes = vista._version_analisis
        vista.limpiar()
        self.assertEqual(vista.resultados_comparacion, [])
        self.assertEqual(vista._version_analisis, version_antes + 1)
        self.assertEqual(len(vista.panel_resultado.controls), 1)
        ventana = vista.panel_resultado.controls[0].content
        titulo = ventana.controls[0].controls[-1].value
        self.assertEqual(titulo, "Ingresar texto")
        mensaje = ventana.controls[2].controls[0].value
        self.assertIn("Escriba el texto", mensaje)


if __name__ == "__main__":
    unittest.main()
