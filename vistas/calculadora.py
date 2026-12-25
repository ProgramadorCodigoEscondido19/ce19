from decimal import Decimal, InvalidOperation

import flet as ft

from services.biblia_service import BibliaService
from services.calculadora_biblia_service import CalculadoraBibliaService
from ui.dialogos import teclado_dialogos_windows
from ui.responsive import Responsive
from ui.selector_biblia import (
    SelectorBibliaCuadricula,
    expandir_seleccion_biblica,
)
from ui.tema import (
    PERLA_BORDE,
    SUPERFICIE_PERLADA,
    TEXTO_PRINCIPAL,
    TEXTO_SECUNDARIO,
)


class CalculadoraView:
    def __init__(self, page, router):
        self.page = page
        self.router = router
        self.responsive = Responsive(page)
        self.expresion = ""
        self._resultado_calculadora_activo = False
        self.sumador_biblia = CalculadoraBibliaService()
        self.libros_biblia = BibliaService.libros()
        self.seleccion_suma_biblia = {
            "libros": [],
            "capitulos": [],
            "versiculos": [],
        }
        self._visor_biblia_activo = False
        self.display = ft.Text(
            "0",
            size=40,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.RIGHT,
            color=TEXTO_PRINCIPAL,
        )
        self.display_sub = ft.Text(
            "Calculadora interna",
            size=12,
            color=TEXTO_SECUNDARIO,
            text_align=ft.TextAlign.RIGHT,
        )
        self.modo_resultado_biblia = "separado"

    def _on_resize(self, e):
        self.router.refrescar()

    def on_enter(self):
        # Activa el teclado antes de construir la vista para que responda
        # desde el mismo instante en que se abre la calculadora.
        if self.page.on_keyboard_event != getattr(self, "_manejador_teclado", None) or not self.page.on_keyboard_event:
            self._teclado_anterior = self.page.on_keyboard_event
            self._manejador_teclado = teclado_dialogos_windows(self.page, self._teclado_fisico)
            self.page.on_keyboard_event = self._manejador_teclado
            try:
                # Los eventos de Page necesitan una actualización de Page;
                # actualizar solo el contenedor de la ruta no los registra.
                self.page.update()
            except (RuntimeError, AssertionError):
                pass

    def on_leave(self):
        if self.page.on_keyboard_event == getattr(self, "_manejador_teclado", None) and self.page.on_keyboard_event:
            self.page.on_keyboard_event = self._teclado_anterior
            try:
                self.page.update()
            except (RuntimeError, AssertionError):
                pass

    def _puede_sumar_biblia(self):
        comprobar = getattr(self.router, "tiene_capacidad", None)
        return bool(comprobar("calculadora_suma_biblia")) if callable(comprobar) else True

    def _franja_colores(self, es_movil):
        colores = (
            "#171717", "#7D4937", "#F01824", "#FF7A24", "#FFF300",
            "#24AE52", "#4448C8", "#A44BA8", "#C9C9C9", "#FFFFFF",
        )
        return ft.Container(
            width=184 if es_movil else 220,
            height=34 if es_movil else 40,
            padding=3,
            bgcolor="#FFF300",
            border=ft.Border.all(4, "#FFF300"),
            border_radius=16,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            content=ft.Row(
                spacing=0,
                controls=[
                    ft.Container(
                        expand=True,
                        height=32,
                        bgcolor=color,
                        border=(
                            ft.Border.all(1, "#B97852")
                            if color == "#FFFFFF" else None
                        ),
                    )
                    for color in colores
                ],
            ),
        )

    def obtener_vista(self):
        self.page.on_resize = self._on_resize
        self.on_enter()
        es_movil = self.responsive.is_mobile()
        ancho_pagina = getattr(self.page, "width", None) or 390
        ancho_calculadora = max(300, min(430, ancho_pagina - (12 if es_movil else 36)))
        self.display.size = 36 if es_movil else 52

        visor = ft.Container(
            height=112 if es_movil else 128,
            padding=10,
            bgcolor="#FFF300",
            border=ft.Border.all(5, "#A64CB0"),
            border_radius=4,
            content=ft.Stack(
                expand=True,
                controls=[
                    ft.Container(
                        left=0,
                        top=0,
                        right=52,
                        bottom=0,
                        alignment=ft.Alignment(1, 0),
                        content=ft.Column(
                            expand=True,
                            scroll=ft.ScrollMode.AUTO,
                            auto_scroll=True,
                            spacing=3,
                            horizontal_alignment=ft.CrossAxisAlignment.END,
                            controls=[self.display_sub, self.display],
                        ),
                    ),
                    ft.Container(
                        right=0,
                        bottom=0,
                        width=44,
                        height=44,
                        padding=5,
                        border_radius=10,
                        tooltip="Calcular segmentos de Biblia",
                        ink=True,
                        visible=self._puede_sumar_biblia(),
                        on_click=self._abrir_selector_suma_biblia,
                        content=ft.Image(
                            src="icono_biblia.png",
                            fit=ft.BoxFit.CONTAIN,
                        ),
                    ),
                ],
            ),
        )
        calculadora = ft.Container(
            width=ancho_calculadora,
            padding=16 if es_movil else 20,
            bgcolor="#FFB52A",
            border=ft.Border.all(6, "#A64CB0"),
            border_radius=34,
            shadow=ft.BoxShadow(
                blur_radius=12,
                spread_radius=1,
                color=ft.Colors.with_opacity(0.22, "#71300F"),
                offset=ft.Offset(0, 5),
            ),
            content=ft.Column(
                tight=True,
                spacing=14,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        controls=[self._franja_colores(es_movil)],
                    ),
                    visor,
                    self._teclado(es_movil),
                ],
            ),
        )

        return ft.Container(
            expand=True,
            bgcolor=ft.Colors.TRANSPARENT,
            padding=6 if es_movil else 18,
            content=ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[calculadora],
            ),
        )

    def _abreviar_referencia_biblica(self, referencia):
        referencia = str(referencia or "")
        abreviaturas = (
            "Gn", "Ex", "Lv", "Nm", "Dt", "Jos", "Jue", "Rt", "1 S", "2 S",
            "1 R", "2 R", "1 Cr", "2 Cr", "Esd", "Neh", "Est", "Job", "Sal",
            "Pr", "Ec", "Cnt", "Is", "Jer", "Lm", "Ez", "Dn", "Os", "Jl",
            "Am", "Abd", "Jon", "Miq", "Nah", "Hab", "Sof", "Hag", "Zac",
            "Mal", "Mt", "Mc", "Lc", "Jn", "Hch", "Ro", "1 Co", "2 Co", "Gl",
            "Ef", "Flp", "Col", "1 Ts", "2 Ts", "1 Ti", "2 Ti", "Tit", "Flm",
            "Heb", "Stg", "1 P", "2 P", "1 Jn", "2 Jn", "3 Jn", "Jud", "Ap",
        )
        for indice, libro in enumerate(self.libros_biblia):
            nombre = str(libro.get("nombre") or "")
            if referencia == nombre or referencia.startswith(nombre + " "):
                return abreviaturas[indice] + referencia[len(nombre):]
        return referencia

    def _calcular_suma_biblica(self, seleccion):
        if not self._puede_sumar_biblia():
            return
        segmentos = self.sumador_biblia.sumar_segmentos(seleccion)
        if not segmentos:
            self._snack("Seleccione al menos un libro, capítulo o versículo.")
            return

        modo = self.modo_resultado_biblia
        if modo == "junto":
            claves = expandir_seleccion_biblica(self.libros_biblia, seleccion)
            resultado = self.sumador_biblia.sumar_seleccion(claves)
            referencia = (
                self._abreviar_referencia_biblica(segmentos[0]["referencia"])
                if len(segmentos) == 1
                else f"{len(segmentos)} segmentos juntos"
            )
            lineas = [
                f"Resultado de {referencia} = "
                f"{self._formatear_numero(resultado['total'])}"
            ]
        else:
            lineas = [
                f"Resultado de {self._abreviar_referencia_biblica(resultado['referencia'])} = "
                f"{self._formatear_numero(resultado['total'])}"
                for resultado in segmentos
            ]

        self.seleccion_suma_biblia = seleccion
        self.expresion = ""
        self._visor_biblia_activo = True
        self.display_sub.value = (
            "Resultado bíblico" if len(lineas) == 1 else "Resultados bíblicos"
        )
        self.display.value = "\n".join(lineas)
        self.display.size = 34 if len(lineas) == 1 else 22
        try:
            self.page.update(self.display_sub, self.display)
        except (RuntimeError, AssertionError, AttributeError):
            pass

    def _abrir_selector_suma_biblia(self, e=None):
        if not self.libros_biblia:
            self._snack("No se encontró la Biblia cargada.")
            return

        selector_modo = ft.SegmentedButton(
            selected=[self.modo_resultado_biblia],
            show_selected_icon=True,
            segments=[
                ft.Segment(value="separado", label="Por segmentos"),
                ft.Segment(value="junto", label="Todo junto"),
            ],
        )

        def aplicar(seleccion):
            self.modo_resultado_biblia = next(
                iter(selector_modo.selected or ["separado"])
            )
            self._calcular_suma_biblica(seleccion)

        SelectorBibliaCuadricula(
            self.page,
            self.libros_biblia,
            aplicar,
            titulo="Calcular segmentos de Biblia",
            accion="Sumar",
            permitir_todo=True,
            seleccion_inicial=self.seleccion_suma_biblia,
            controles_extra=[
                ft.Container(
                    padding=10,
                    bgcolor=SUPERFICIE_PERLADA,
                    border=ft.Border.all(1, PERLA_BORDE),
                    border_radius=10,
                    content=ft.Column(
                        tight=True,
                        spacing=6,
                        controls=[
                            ft.Text(
                                "Forma de cálculo",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=TEXTO_PRINCIPAL,
                            ),
                            selector_modo,
                        ],
                    ),
                )
            ],
        ).abrir()

    def _snack(self, mensaje):
        self.page.snack_bar = ft.SnackBar(content=ft.Text(mensaje))
        self.page.snack_bar.open = True
        self.page.update()

    def _formatear_numero(self, valor):
        try:
            return f"{int(valor):,}".replace(",", ".")
        except (TypeError, ValueError):
            return str(valor)

    def _actualizar_control(self, control):
        try:
            control.update()
        except (RuntimeError, AssertionError):
            pass

    def _boton(self, valor, es_movil, expand=1, height=None):
        etiqueta = {"/": "÷", "*": "×"}.get(valor, valor)
        return ft.ElevatedButton(
            (
                ft.Icon(ft.Icons.BACKSPACE_OUTLINED, size=24, color="#71300F")
                if valor == "⌫" else etiqueta
            ),
            expand=expand,
            height=height or (56 if es_movil else 62),
            bgcolor="#FFE7B0",
            color="#402016",
            elevation=1,
            style=ft.ButtonStyle(
                side=ft.BorderSide(4, "#71300F"),
                shape=ft.RoundedRectangleBorder(radius=12),
                text_style=ft.TextStyle(
                    size=25 if es_movil else 29,
                    weight=ft.FontWeight.BOLD,
                ),
            ),
            on_click=lambda e, v=valor: self._presionar(v),
            on_long_press=(
                (lambda e: self._presionar("C"))
                if valor in {"⌫", "="}
                else None
            ),
            tooltip=(
                "Borrar · mantener para limpiar"
                if valor == "⌫"
                else "Mantener presionado para limpiar"
                if valor == "="
                else None
            ),
        )

    def _teclado(self, es_movil=None):
        es_movil = self.responsive.is_mobile() if es_movil is None else es_movil
        alto_boton = 56 if es_movil else 62
        espacio = 8 if es_movil else 10
        fila = lambda valores: ft.Row(
            spacing=espacio,
            controls=[self._boton(valor, es_movil) for valor in valores],
        )
        bloque_central = ft.Row(
            spacing=espacio,
            controls=[
                ft.Column(
                    expand=3,
                    spacing=espacio,
                    controls=[fila(["4", "5", "6"]), fila(["1", "2", "3"])],
                ),
                self._boton(
                    "+",
                    es_movil,
                    height=(alto_boton * 2) + espacio,
                ),
            ],
        )

        return ft.Container(
            height=312 if es_movil else 350,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            content=ft.Column(
                spacing=espacio,
                controls=[
                    ft.Row(
                        spacing=espacio,
                        controls=[
                            self._boton("/", es_movil),
                            self._boton("*", es_movil),
                            self._boton("⌫", es_movil, expand=2),
                        ],
                    ),
                    fila(["7", "8", "9", "-"]),
                    bloque_central,
                    ft.Row(
                        spacing=espacio,
                        controls=[
                            self._boton("0", es_movil),
                            self._boton(".", es_movil),
                            self._boton("=", es_movil, expand=2),
                        ],
                    ),
                ],
            ),
        )

    def _presionar(self, valor):
        if self._visor_biblia_activo:
            self._visor_biblia_activo = False
            self.expresion = ""
            self.display.size = 36 if self.responsive.is_mobile() else 52
        if self._resultado_calculadora_activo:
            if valor.isdigit() or valor == ".":
                self.expresion = ""
            self._resultado_calculadora_activo = False
        if self.expresion == "Error" and valor not in {"C", "⌫"}:
            self.expresion = ""

        if valor == "⌫":
            self.expresion = self.expresion[:-1]
            self._actualizar_display()
            return

        if valor == "C":
            self.expresion = ""
        elif valor == "=":
            self._calcular()
        elif valor in "+-*/":
            self._agregar_operador(valor)
        elif valor == ".":
            self._agregar_decimal()
        else:
            self.expresion += valor

        self._actualizar_display()

    def _teclado_fisico(self, e):
        """Permite usar el teclado numerico sin interceptar las otras vistas."""
        if getattr(self.router, "activo", None) != "calculadora":
            return
        if any(getattr(e, modificador, False) for modificador in ("ctrl", "alt", "meta")):
            return

        tecla = str(getattr(e, "key", "") or "")
        normalizada = tecla.lower().replace(" ", "")
        equivalencias = {
            "enter": "=",
            "return": "=",
            "numpadenter": "=",
            "=": "=",
            "add": "+",
            "numpadadd": "+",
            "subtract": "-",
            "numpadsubtract": "-",
            "multiply": "*",
            "numpadmultiply": "*",
            "x": "*",
            "×": "*",
            "divide": "/",
            "numpaddivide": "/",
            "÷": "/",
            "decimal": ".",
            "numpaddecimal": ".",
            ",": ".",
            ".": ".",
            "backspace": "⌫",
            "delete": "⌫",
            "del": "⌫",
            "escape": "C",
            "clear": "C",
        }
        valor = equivalencias.get(normalizada)

        if valor is None:
            if len(tecla) == 1 and tecla in "0123456789+-*/":
                valor = tecla
            elif normalizada.startswith(("numpad", "num", "digit")) and normalizada[-1:] in "0123456789":
                valor = normalizada[-1]

        if valor is not None:
            self._presionar(valor)

    def _agregar_operador(self, operador):
        if not self.expresion:
            if operador == "-":
                self.expresion = "-"
            return

        ultimo = self.expresion[-1]
        if operador == "-" and ultimo in "+*/":
            self.expresion += operador
            return

        if ultimo in "+-*/.":
            self.expresion = self.expresion[:-1] + operador
        else:
            self.expresion += operador

    def _agregar_decimal(self):
        parte = self._ultima_parte()
        if "." not in parte:
            self.expresion += "." if parte else "0."

    def _ultima_parte(self):
        if not self.expresion:
            return ""

        inicio = 0
        for indice in range(len(self.expresion) - 1, -1, -1):
            if self.expresion[indice] in "+*/":
                inicio = indice + 1
                break
            if self.expresion[indice] == "-" and indice > 0:
                inicio = indice + 1
                break

        return self.expresion[inicio:]

    def _calcular(self):
        if not self.expresion or self.expresion[-1] in "+-*/.":
            return

        try:
            resultado = self._evaluar(self.expresion)
        except (InvalidOperation, ZeroDivisionError, ValueError):
            self.expresion = "Error"
            return

        self.expresion = self._formatear_decimal(resultado)
        self._resultado_calculadora_activo = True

    def _evaluar(self, expresion):
        tokens = self._tokenizar(expresion)
        if not tokens:
            raise ValueError("Expresion vacia")
        valores = []
        operadores = []
        prioridad = {"+": 1, "-": 1, "*": 2, "/": 2}

        def aplicar():
            if len(valores) < 2 or not operadores:
                raise ValueError("Expresion incompleta")
            b = valores.pop()
            a = valores.pop()
            op = operadores.pop()
            if op == "+":
                valores.append(a + b)
            elif op == "-":
                valores.append(a - b)
            elif op == "*":
                valores.append(a * b)
            else:
                valores.append(a / b)

        for token in tokens:
            if token in prioridad:
                while operadores and prioridad[operadores[-1]] >= prioridad[token]:
                    aplicar()
                operadores.append(token)
            else:
                valores.append(Decimal(token))

        while operadores:
            aplicar()

        if len(valores) != 1:
            raise ValueError("Expresion incompleta")

        return valores[0]

    def _tokenizar(self, expresion):
        tokens = []
        actual = ""
        anterior = ""

        for caracter in expresion:
            if caracter in "+-*/":
                es_signo = caracter == "-" and (not actual and (not tokens or anterior in "+-*/"))
                if es_signo:
                    actual = "-"
                    anterior = caracter
                    continue
                if actual:
                    tokens.append(actual)
                    actual = ""
                tokens.append(caracter)
            else:
                actual += caracter
            anterior = caracter

        if actual:
            tokens.append(actual)

        return tokens

    def _formatear_decimal(self, valor):
        if valor == valor.to_integral_value():
            return str(int(valor))

        texto = format(valor.normalize(), "f").rstrip("0").rstrip(".")
        return texto or "0"

    def _actualizar_display(self):
        self._visor_biblia_activo = False
        self.display.size = 36 if self.responsive.is_mobile() else 52
        self.display.value = (
            self.expresion or "0"
        ).replace("*", "×").replace("/", "÷")
        self.display_sub.value = "Resultado" if self.expresion and self.expresion != "Error" else "Calculadora interna"
        try:
            self.display.update()
            self.display_sub.update()
        except (RuntimeError, AssertionError):
            pass
