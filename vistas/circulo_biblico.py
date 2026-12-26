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
from ui.dialogos import cerrar_dialogo, mostrar_dialogo
from ui.selector_biblia import SelectorBibliaCuadricula
from ui.selector_pdf_arcoiris import SelectorPdfAro
from ui.tema import TEXTO_PRINCIPAL, TEXTO_SECUNDARIO


class CirculoBiblicoView:
    def __init__(self, page, router):
        self.page, self.router = page, router
        self.libros = CirculoBiblicoService.nombres_libros()
        self._imagenes_circulo = {}
        self.alcance = ALCANCE_BIBLIA
        self.referencia = ()
        self.zoom = 1.0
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
        self._imagenes_circulo.clear()
        self.router.refrescar()

    def _tamano_circulo(self):
        ancho = float(getattr(self.page, "width", 0) or 900)
        margen = 48
        if ancho >= 700 and not getattr(self.router, "usa_barra_superior", False):
            margen += 236 if getattr(self.router, "menu_lateral_abierto", True) else 78
        if self._leyenda_lateral():
            margen += 154
        return max(100, min(760, ancho - margen))

    def _leyenda_lateral(self):
        return (getattr(self.page, "width", None) or 900) >= 950

    def _circulo(self, fondo="#FFFDF8", texto_centro=COLOR_CONTORNO, zoom=1.0, *, modelo=None, base=None):
        modelo = modelo or self.modelo
        base = base or self._tamano_circulo()
        lado = round(base * zoom)
        resolucion = max(320, min(1200, round(base * 2)))
        clave_imagen = (modelo.clave, resolucion, fondo)
        datos = self._imagenes_circulo.get(clave_imagen)
        if datos is None:
            datos = generar_png_circulo_nativo(modelo, resolucion, fondo=fondo)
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
            semantics_label=f"Aro Arcoiris: {modelo.titulo}",
            error_content=ft.Text("No se pudo mostrar el círculo.", color=ft.Colors.RED_700),
        )
        centro = lado / 2
        _, _, radio_hueco = modelo.radios(lado)
        controles = [imagen]
        for anillo, radio in modelo.anillos_con_radio(lado):
            controles.extend(self._etiquetas_anillo(anillo, centro, radio, lado))
        controles.append(ft.Container(
            left=centro - radio_hueco * 0.92,
            top=centro - radio_hueco * 0.76,
            width=radio_hueco * 1.84,
            height=radio_hueco * 1.52,
            alignment=ft.Alignment(0, 0),
            content=ft.Text(
                size=min(lado * 0.064, lado * 0.28 / max(1, len(modelo.texto_centro))),
                max_lines=1, text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.BOLD,
                spans=[ft.TextSpan(texto, style=ft.TextStyle(
                    color=color or texto_centro,
                    bgcolor=COLOR_CONTORNO if color == "#FFFFFF" else None,
                )) for texto, color in modelo.centro],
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

    async def _guardar_directo(self, datos, nombre, extension, titulo):
        nombre_archivo = ArchivoLocalService._nombre_seguro(nombre, extension)
        await ArchivoLocalService._guardar_bytes_async(
            self.page, bytes(datos), nombre_archivo, extension, titulo,
        )

    def _abrir_descarga(self, e=None):
        modelo_actual = self.modelo
        if modelo_actual is None:
            return
        ancho = max(180, min(520, (getattr(self.page, "width", None) or 760) - 80))
        base = min(344, ancho - 30)
        modelos_pdf = [modelo_actual]
        indice = 0
        formatos = ft.SegmentedButton(
            selected=["png"],
            segments=[ft.Segment(value="png", label="PNG"), ft.Segment(value="pdf", label="PDF")],
        )
        vista = ft.Container()
        pagina = ft.Text(size=12)
        anterior = ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Página anterior", on_click=lambda e: mover(-1))
        siguiente = ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Página siguiente", on_click=lambda e: mover(1))
        paginador = ft.Row(tight=True, spacing=4, controls=[anterior, pagina, siguiente])
        elegir_paginas = ft.TextButton("Elegir páginas", icon=ft.Icons.LIBRARY_BOOKS_OUTLINED, on_click=lambda e: seleccionar())
        boton = ft.FilledButton("Descargar", icon=ft.Icons.DOWNLOAD, on_click=lambda e: self.page.run_task(descargar))

        def actualizar():
            es_pdf = "pdf" in formatos.selected
            modelo = modelos_pdf[indice] if es_pdf else modelo_actual
            contenido = self._resultado(False, exportar=True, modelo=modelo, base=base)
            vista.content = contenido if es_pdf else ft.Screenshot(content=contenido)
            elegir_paginas.visible = es_pdf
            paginador.visible = es_pdf and len(modelos_pdf) > 1
            anterior.disabled = indice == 0
            siguiente.disabled = indice == len(modelos_pdf) - 1
            pagina.value = f"Página {indice + 1} de {len(modelos_pdf)}"

        def mover(delta):
            nonlocal indice
            indice = max(0, min(len(modelos_pdf) - 1, indice + delta))
            actualizar()
            dialogo.update()

        def seleccionar():
            def aplicar(modelos):
                nonlocal modelos_pdf, indice
                modelos_pdf, indice = list(modelos), 0
                actualizar()
                dialogo.update()

            valores = (None, "1", "1")
            referencia = self.referencia + valores[len(self.referencia):]
            SelectorPdfAro(self.page, self.alcance, *referencia, aplicar, accion="Ver vista previa").mostrar()

        async def descargar():
            if boton.disabled:
                return
            formato = "pdf" if "pdf" in formatos.selected else "png"
            boton.disabled = formatos.disabled = elegir_paginas.disabled = True
            dialogo.update()
            try:
                if formato == "pdf":
                    datos = await asyncio.to_thread(generar_pdf_modelos_nativo, tuple(modelos_pdf))
                    nombre = "Aro Arcoiris"
                else:
                    datos = await vista.content.capture(pixel_ratio=2)
                    if not datos or not bytes(datos).startswith(b"\x89PNG"):
                        raise RuntimeError("No se pudo capturar la vista previa.")
                    nombre = f"Aro Arcoiris - {modelo_actual.titulo}"
                await self._guardar_directo(datos, nombre, formato, f"Guardar Aro Arcoiris como {formato.upper()}")
            except Exception as error:
                ArchivoLocalService._avisar(self.page, f"No se pudo descargar: {error}", error=True)
            finally:
                boton.disabled = formatos.disabled = elegir_paginas.disabled = False
                if dialogo.open:
                    dialogo.update()

        def cambiar_formato(e):
            actualizar()
            dialogo.update()

        formatos.on_change = cambiar_formato
        dialogo = ft.AlertDialog(
            title=ft.Text("Vista previa"), scrollable=True,
            content=ft.Container(width=ancho, content=ft.Column(tight=True, spacing=8, controls=[
                formatos, elegir_paginas, paginador, vista,
            ])),
            actions=[ft.TextButton("Cerrar", on_click=lambda e: cerrar_dialogo(self.page, dialogo)), boton],
        )
        actualizar()
        mostrar_dialogo(self.page, dialogo)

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

    def _resultado(self, noche, exportar=False, *, modelo=None, base=None):
        modelo = modelo or self.modelo
        fondo = "#211B27" if noche else "#FFFDF8"
        texto = "#F3EAF6" if noche else TEXTO_PRINCIPAL
        secundario = "#D3C4DA" if noche else TEXTO_SECUNDARIO
        circulo = self._circulo(
            fondo, texto if noche else COLOR_CONTORNO, 1.0 if exportar else self.zoom,
            modelo=modelo, base=base,
        )
        dibujo = circulo if exportar else self._visor_circulo(circulo)
        leyenda = ft.Column(tight=True, spacing=5, controls=[
            ft.Text("De afuera hacia adentro", size=11, color=secundario),
            *[ft.Row(tight=True, spacing=5, controls=[
                ft.Container(width=10, height=10, border_radius=3, bgcolor=color or fondo,
                             border=ft.Border.all(1, secundario)),
                ft.Text(nombre, size=11, color=texto),
            ]) for nombre, color in modelo.leyenda_bordes],
        ])
        if not exportar and self._leyenda_lateral():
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
                    ft.Text(modelo.titulo, size=22, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER, color=texto),
                    ft.Text(modelo.resumen, color=secundario, text_align=ft.TextAlign.CENTER),
                    dibujo,
                ]),
        )

    def _abrir_secciones(self, e=None):
        def elegir(alcance):
            cerrar_dialogo(self.page, dialogo)
            self._elegir_alcance(alcance)

        selectores = ft.Row(wrap=True, spacing=8, run_spacing=8, controls=[
            ft.GestureDetector(
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=lambda e, valor=alcance: elegir(valor),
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
        dialogo = ft.AlertDialog(
            title=ft.Text("Sección"),
            content=ft.Container(width=260, content=selectores),
            actions=[ft.TextButton("Cancelar", on_click=lambda e: cerrar_dialogo(self.page, dialogo))],
        )
        mostrar_dialogo(self.page, dialogo)

    def _barra_acciones(self):
        compacto = (getattr(self.page, "width", None) or 900) < 700
        mostrar_menu_lateral = compacto and not getattr(self.router, "usa_barra_superior", False)
        seleccion = {
            ALCANCE_BIBLIA: "Biblia", ALCANCE_LIBRO: "Libro",
            ALCANCE_CAPITULO: "Capítulo", ALCANCE_VERSICULO: "Versículo",
        }.get(self.modelo.alcance) if self.modelo else None
        acciones = ft.Row(spacing=6, controls=[
            *([ft.IconButton(ft.Icons.MENU, tooltip="Abrir menú lateral",
                             on_click=lambda e: self.router.alternar_menu_lateral(e))] if mostrar_menu_lateral else []),
            ft.OutlinedButton("Sección", icon=ft.Icons.GRID_VIEW, on_click=self._abrir_secciones),
            ft.Container(expand=True, content=ft.Text(
                seleccion, size=12, color=ft.Colors.ON_SURFACE_VARIANT,
            ) if seleccion else None),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Limpiar aro", icon_color=ft.Colors.ERROR,
                          disabled=self.modelo is None, on_click=self._limpiar),
        ])
        return ft.Container(
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border_radius=12,
            padding=ft.Padding(left=8, top=3, right=8, bottom=3),
            content=acciones,
        )

    def obtener_vista(self):
        if not self.libros:
            return ft.Container(expand=True, alignment=ft.Alignment.CENTER, content=ft.Text("No hay datos bíblicos cargados."))
        barra = self._barra_acciones()
        if self.modelo:
            resultado = [self._resultado(self._vista_nocturna()), ft.Container(
                alignment=ft.Alignment.CENTER_RIGHT, padding=6,
                content=ft.IconButton(ft.Icons.DOWNLOAD_ROUNDED, tooltip="Vista previa y descarga",
                                      bgcolor=ft.Colors.SECONDARY_CONTAINER,
                                      icon_color=ft.Colors.ON_SECONDARY_CONTAINER,
                                      width=46, height=46, on_click=self._abrir_descarga),
            )]
        else:
            resultado = [ft.Container(
                padding=12,
                content=ft.Text("Elegí una sección para ver su aro.", color=ft.Colors.ON_SURFACE_VARIANT),
            )]
        return ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[barra, *resultado])
