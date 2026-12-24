"""Vista responsive Aro Arcoiris con cuatro alcances y PDF multipagina."""

import asyncio
import math

import flet as ft

from logica.circulo_biblico import (
    ALCANCE_BIBLIA, ALCANCE_CAPITULO, ALCANCE_LIBRO, ALCANCE_VERSICULO,
    COLOR_CONTORNO, color_texto_para_digito,
)
from services.archivo_local_service import ArchivoLocalService
from services.biblia_service import BibliaService
from services.circulo_biblico_service import CirculoBiblicoService
from services.exportador_circulo_biblico import generar_pdf_modelos_nativo, generar_png_circulo_nativo
from ui.leyenda_colores import leyenda_nueve_colores
from ui.selector_biblia import SelectorBibliaCuadricula
from ui.selector_pdf_arcoiris import SelectorPdfAro
from ui.tema import TEXTO_PRINCIPAL, TEXTO_SECUNDARIO


class CirculoBiblicoView:
    def __init__(self, page, router):
        self.page, self.router = page, router
        self.libros = CirculoBiblicoService.nombres_libros()
        self.capturador = None
        self._imagenes_circulo = {}
        self.alcance = ALCANCE_BIBLIA
        self.referencia = ()
        self.zoom = 1.0
        self.boton_analizar = ft.FilledButton(
            "Iniciar análisis",
            icon=ft.Icons.PLAY_ARROW,
            on_click=self._analizar,
        )
        self.boton_limpiar = ft.OutlinedButton(
            "Limpiar",
            icon=ft.Icons.RESTART_ALT,
            on_click=self._limpiar,
        )
        self.boton_pdf = ft.OutlinedButton("Descargar PDF", icon=ft.Icons.PICTURE_AS_PDF, on_click=self._exportar_pdf)
        self.boton_png = ft.OutlinedButton("Guardar PNG", icon=ft.Icons.IMAGE, on_click=self._exportar_png)
        self.modelo = None

    def _crear_modelo(self):
        if not self.libros:
            return None
        return CirculoBiblicoService.crear_modelo(self.alcance, *self.referencia)

    def _elegir_alcance(self, alcance):
        if alcance == ALCANCE_BIBLIA:
            self.alcance, self.referencia = alcance, ()
            self._analizar()
            return
        tipo, titulo = {
            ALCANCE_LIBRO: ("libros", "Elegir libro"),
            ALCANCE_CAPITULO: ("capitulos", "Elegir capítulo"),
            ALCANCE_VERSICULO: ("versiculos", "Elegir versículo"),
        }[alcance]

        def aplicar(seleccion):
            self.alcance = alcance
            self.referencia = tuple(seleccion[tipo][0].split("|"))
            self._analizar()

        inicial = {tipo: ["|".join(self.referencia)]} if self.alcance == alcance else None
        SelectorBibliaCuadricula(
            self.page, BibliaService.libros(), aplicar, titulo=titulo,
            alcances=(tipo,), seleccion_unica=True, seleccion_inicial=inicial,
            accion="Mostrar aro",
        ).abrir()

    def _analizar(self, e=None):
        try:
            modelo = self._crear_modelo()
            if not modelo:
                raise ValueError("No hay datos bíblicos cargados.")
            self._imagenes_circulo.clear()
            self.modelo = modelo
            self.zoom = 1.0
            self.router.refrescar()
        except Exception as error:
            ArchivoLocalService._avisar(self.page, f"No se pudo iniciar el análisis: {error}", error=True)

    def _limpiar(self, e=None):
        self.alcance, self.referencia = ALCANCE_BIBLIA, ()
        self.zoom = 1.0
        self.modelo = None
        self.capturador = None
        self._imagenes_circulo.clear()
        self.router.refrescar()

    def _tamano_circulo(self):
        ancho = float(getattr(self.page, "width", 0) or 900)
        margen = 48
        if ancho >= 700:
            margen += 236 if getattr(self.router, "menu_lateral_abierto", True) else 78
        if self._leyenda_lateral():
            margen += 154
        return max(100, min(760, ancho - margen))

    def _leyenda_lateral(self):
        return (getattr(self.page, "width", None) or 900) >= 950

    def _circulo(self, fondo="#FFFDF8", texto_centro=COLOR_CONTORNO, zoom=1.0):
        base = self._tamano_circulo()
        lado = round(base * zoom)
        resolucion = max(320, min(1200, round(base * 2)))
        clave_imagen = (self.modelo.clave, resolucion, fondo)
        datos = self._imagenes_circulo.get(clave_imagen)
        if datos is None:
            datos = generar_png_circulo_nativo(self.modelo, resolucion, fondo=fondo)
            if len(self._imagenes_circulo) >= 4:
                self._imagenes_circulo.pop(next(iter(self._imagenes_circulo)))
            self._imagenes_circulo[clave_imagen] = datos
        imagen = ft.Image(
            src=datos,
            width=lado,
            height=lado,
            fit=ft.BoxFit.CONTAIN,
            filter_quality=ft.FilterQuality.HIGH,
            anti_alias=True,
            semantics_label=f"Aro Arcoiris: {self.modelo.titulo}",
            error_content=ft.Text("No se pudo mostrar el círculo.", color=ft.Colors.RED_700),
        )
        centro = lado / 2
        radio_exterior = lado * 0.465
        radio_limite = radio_exterior * 0.76
        radio_hueco = radio_exterior * 0.23
        controles = [imagen]
        controles.extend(self._etiquetas_anillo(self.modelo.exterior, centro, (radio_limite + radio_exterior) / 2, lado))
        controles.extend(self._etiquetas_anillo(self.modelo.interior, centro, (radio_hueco + radio_limite) / 2, lado))
        controles.append(ft.Container(
            left=centro - radio_hueco * 0.92,
            top=centro - radio_hueco * 0.76,
            width=radio_hueco * 1.84,
            height=radio_hueco * 1.52,
            alignment=ft.Alignment(0, 0),
            content=ft.Text(
                size=min(lado * 0.064, lado * 0.28 / max(1, len(self.modelo.texto_centro))),
                max_lines=1, text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.BOLD,
                spans=[ft.TextSpan(texto, style=ft.TextStyle(
                    color=color or texto_centro,
                    bgcolor=COLOR_CONTORNO if color in ("#FFFFFF", "#FDD835") else None,
                )) for texto, color in self.modelo.centro],
            ),
        ))
        grafico = ft.Stack(width=lado, height=lado, controls=controles)
        return ft.Container(width=lado, height=lado, alignment=ft.Alignment(0, 0), content=grafico)

    @staticmethod
    def _etiquetas_anillo(anillo, centro, radio, lado):
        controles = []
        if anillo.secciones:
            cantidad = len(anillo.secciones)
            tamano = max(3.0, min(12.0, lado * 0.52 / max(35, cantidad * 0.62)))
            for seccion in anillo.secciones:
                angulo = math.radians(seccion.medio_grados)
                giro_grados = seccion.medio_grados % 360
                if 90 < giro_grados < 270:
                    giro_grados += 180
                ancho = max(16, len(seccion.etiqueta) * tamano * 0.72)
                controles.append(ft.Text(
                    seccion.etiqueta,
                    left=centro + radio * math.cos(angulo) - ancho / 2,
                    top=centro + radio * math.sin(angulo) - tamano * 0.8,
                    width=ancho,
                    size=tamano,
                    weight=ft.FontWeight.BOLD,
                    color=color_texto_para_digito(seccion.digito),
                    text_align=ft.TextAlign.CENTER,
                    max_lines=1,
                    rotate=ft.Rotate(angle=math.radians(giro_grados)),
                ))
        elif anillo.etiqueta_solida:
            tamano = max(6, lado * 0.014)
            ancho = max(28, len(anillo.etiqueta_solida) * tamano * 0.72)
            controles.append(ft.Text(
                anillo.etiqueta_solida,
                left=centro - ancho / 2,
                top=centro - radio - tamano * 0.8,
                width=ancho,
                size=tamano,
                weight=ft.FontWeight.BOLD,
                color=color_texto_para_digito(anillo.digito_solido),
                text_align=ft.TextAlign.CENTER,
                max_lines=1,
            ))
        return controles

    def _exportar_png(self, e=None):
        if not self.modelo:
            ArchivoLocalService._avisar(self.page, "Primero pulse Iniciar análisis.", error=True)
            return
        self.page.run_task(self._exportar_png_async)

    def _exportar_pdf(self, e=None):
        valores_por_defecto = (None, "1", "1")
        libro, capitulo, versiculo = self.referencia + valores_por_defecto[len(self.referencia):]
        SelectorPdfAro(
            self.page,
            self.alcance, libro, capitulo, versiculo,
            self._iniciar_exportacion_pdf,
        ).mostrar()

    def _iniciar_exportacion_pdf(self, modelos):
        self.page.run_task(self._exportar_pdf_async, modelos)

    async def _capturar_resultado(self):
        capturador = self.capturador
        if not capturador:
            raise RuntimeError("El resultado todavía no está listo.")
        vista = capturador.content
        try:
            capturador.content = self._resultado(noche=False, exportar=True)
            capturador.update()
            datos = await capturador.capture(pixel_ratio=2)
        finally:
            if self.capturador is capturador:
                capturador.content = vista
                capturador.update()
        if not datos or not bytes(datos).startswith(b"\x89PNG"):
            raise RuntimeError("No se pudo capturar el resultado visible.")
        return bytes(datos)

    async def _guardar_directo(self, datos, nombre, extension, titulo):
        nombre_archivo = ArchivoLocalService._nombre_seguro(nombre, extension)
        await ArchivoLocalService._guardar_bytes_async(
            self.page, bytes(datos), nombre_archivo, extension, titulo,
        )

    async def _exportar_png_async(self):
        self.boton_png.disabled = True
        try:
            self.boton_png.update()
        except (RuntimeError, AssertionError):
            pass
        try:
            datos = await self._capturar_resultado()
            await self._guardar_directo(
                datos, f"Aro Arcoiris - {self.modelo.titulo}", "png", "Guardar Aro Arcoiris como PNG",
            )
        except Exception as error:
            ArchivoLocalService._avisar(self.page, f"No se pudo generar el PNG: {error}", error=True)
        finally:
            self.boton_png.disabled = False
            try:
                self.boton_png.update()
            except (RuntimeError, AssertionError):
                pass

    async def _exportar_pdf_async(self, modelos):
        self.boton_pdf.disabled = True
        try:
            self.boton_pdf.update()
        except (RuntimeError, AssertionError):
            pass
        try:
            datos = await asyncio.to_thread(generar_pdf_modelos_nativo, modelos)
            await self._guardar_directo(datos, "Aro Arcoiris", "pdf", "Guardar Aro Arcoiris como PDF")
        except Exception as error:
            ArchivoLocalService._avisar(self.page, f"No se pudo generar el PDF: {error}", error=True)
        finally:
            self.boton_pdf.disabled = False
            try:
                self.boton_pdf.update()
            except (RuntimeError, AssertionError):
                pass

    def _vista_nocturna(self):
        return getattr(getattr(self.router, "apariencia", None), "noche", False)

    def _visor_circulo(self, circulo):
        def ajustar(zoom):
            self.zoom = max(0.5, min(2.0, zoom))
            self.router.refrescar()

        return ft.Column(tight=True, spacing=4, controls=[
            ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=4, controls=[
                ft.IconButton(ft.Icons.ZOOM_OUT, tooltip="Achicar aro", on_click=lambda e: ajustar(self.zoom / 1.25)),
                ft.IconButton(ft.Icons.ZOOM_IN, tooltip="Agrandar aro", on_click=lambda e: ajustar(self.zoom * 1.25)),
                ft.IconButton(ft.Icons.FIT_SCREEN, tooltip="Ajustar aro", on_click=lambda e: ajustar(1.0)),
            ]),
            ft.Container(alignment=ft.Alignment.CENTER, content=ft.Row(
                tight=True, scroll=ft.ScrollMode.AUTO, controls=[circulo],
            )),
        ])

    def _resultado(self, noche, exportar=False):
        fondo = "#211B27" if noche else "#FFFDF8"
        texto = "#F3EAF6" if noche else TEXTO_PRINCIPAL
        secundario = "#D3C4DA" if noche else TEXTO_SECUNDARIO
        circulo = self._circulo(fondo, texto if noche else COLOR_CONTORNO, 1.0 if exportar else self.zoom)
        dibujo = circulo if exportar else self._visor_circulo(circulo)
        leyenda = ft.Column(tight=True, spacing=5, controls=[
            ft.Text("De afuera hacia adentro", size=11, color=secundario),
            *[ft.Row(tight=True, spacing=5, controls=[
                ft.Container(width=10, height=10, border_radius=3, bgcolor=color or fondo,
                             border=ft.Border.all(1, secundario)),
                ft.Text(nombre, size=11, color=texto),
            ]) for nombre, color in self.modelo.leyenda_bordes],
        ])
        if self._leyenda_lateral():
            dibujo = ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=10, controls=[
                dibujo if exportar else ft.Container(expand=True, content=dibujo),
                ft.Container(width=144, content=leyenda),
            ])
        else:
            dibujo = ft.Column(tight=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                               controls=[dibujo, leyenda])
        return ft.Container(
            bgcolor=fondo, border_radius=14, padding=12,
            content=ft.Column(tight=True, spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    *([ft.Text("Aro Arcoiris", size=28, weight=ft.FontWeight.BOLD, color=texto)] if exportar else []),
                    ft.Text(self.modelo.titulo, size=22, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER, color=texto),
                    ft.Text(self.modelo.resumen, color=secundario, text_align=ft.TextAlign.CENTER),
                    dibujo,
                    leyenda_nueve_colores(),
                ]),
        )

    def obtener_vista(self):
        if not self.libros:
            return ft.Container(expand=True, alignment=ft.Alignment(0, 0), content=ft.Text("No hay datos bíblicos cargados."))
        self.boton_png.disabled = self.modelo is None
        self.boton_png.visible = self.modelo is not None
        self.boton_limpiar.visible = self.modelo is not None
        self.boton_pdf.disabled = not self.libros
        selectores = ft.Row(wrap=True, spacing=8, run_spacing=8, controls=[
            ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=lambda e, valor=alcance: self._elegir_alcance(valor),
                content=ft.Container(
                    width=124, height=48, alignment=ft.Alignment.CENTER,
                    border_radius=9, border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    bgcolor=ft.Colors.SECONDARY_CONTAINER if alcance == self.alcance else ft.Colors.SURFACE,
                    content=ft.Text(titulo, weight=ft.FontWeight.W_600),
                ),
            )
            for alcance, titulo in (
                (ALCANCE_BIBLIA, "Biblia completa"), (ALCANCE_LIBRO, "Libro"),
                (ALCANCE_CAPITULO, "Capítulo"), (ALCANCE_VERSICULO, "Versículo"),
            )
        ])
        if self.modelo:
            self.capturador = ft.Screenshot(content=self._resultado(self._vista_nocturna()))
            bloque = self.capturador
        else:
            self.capturador = None
            bloque = ft.Container(
                padding=12,
                content=ft.Text("El resultado aparecerá aquí al iniciar el análisis.", color=ft.Colors.ON_SURFACE_VARIANT),
            )
        return ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                ft.Container(bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border_radius=14, padding=12,
                    content=ft.Column(tight=True, spacing=8, controls=[
                    ft.Text("Aro Arcoiris", size=22, weight=ft.FontWeight.BOLD),
                    selectores,
                    ft.Row(wrap=True, spacing=8, run_spacing=6, controls=[
                        self.boton_analizar,
                        self.boton_limpiar,
                        self.boton_png, self.boton_pdf,
                    ]),
                ])),
                bloque,
            ])
