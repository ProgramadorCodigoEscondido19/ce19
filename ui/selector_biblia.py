"""Selector reutilizable de libros, capítulos y versículos mediante cuadrículas."""

import flet as ft

from ui.dialogos import cerrar_dialogo, mostrar_dialogo

GRUPOS_BIBLIA = {
    "antiguo": (
        ("TA", "TORÁ", "Ley / Pentateuco", (0, 1, 2, 3, 4)),
        ("NA", "PROFETAS", "Nevi'im", (5, 6, 8, 9, 10, 11, 22, 23, 25, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38)),
        ("J", "ESCRITOS", "Ketuvim", (7, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 24, 26)),
    ),
    "nuevo": (
        ("EV", "EVANGELIOS", "Mateo, Marcos, Lucas y Juan", (39, 40, 41, 42)),
        ("HIS", "HISTÓRICO", "Hechos", (43,)),
        ("EPIS", "EPÍSTOLAS", "Romanos a Judas", tuple(range(44, 65))),
        ("PROF", "PROFÉTICO", "Apocalipsis", (65,)),
    ),
}
TESTAMENTOS = {"antiguo": "Antiguo Testamento", "nuevo": "Nuevo Testamento"}


def clave_capitulo(libro, capitulo):
    return f"{libro}|{int(capitulo)}"


def clave_versiculo(libro, capitulo, versiculo):
    return f"{libro}|{int(capitulo)}|{int(versiculo)}"


def expandir_seleccion_biblica(libros, seleccion):
    """Expande una selección mixta a claves de versículos, en orden bíblico."""
    libros_elegidos = set(seleccion.get("libros") or [])
    capitulos_elegidos = set(seleccion.get("capitulos") or [])
    versos_elegidos = set(seleccion.get("versiculos") or [])
    resultado = []
    for libro in libros or []:
        nombre = str(libro.get("nombre") or "")
        for numero_capitulo, capitulo in enumerate(libro.get("capitulos") or [], start=1):
            capitulo_completo = nombre in libros_elegidos or clave_capitulo(nombre, numero_capitulo) in capitulos_elegidos
            for numero_versiculo, _texto in enumerate(capitulo, start=1):
                clave = clave_versiculo(nombre, numero_capitulo, numero_versiculo)
                if capitulo_completo or clave in versos_elegidos:
                    resultado.append(clave)
    return resultado


def compactar_seleccion_biblica(seleccion):
    """Conserva libros y capítulos como destinos compactos para una nota."""
    objetivos = [f"LIBRO|{nombre}" for nombre in seleccion.get("libros") or []]
    objetivos.extend(
        f"CAP|{clave}" for clave in seleccion.get("capitulos") or []
    )
    objetivos.extend(seleccion.get("versiculos") or [])
    return list(dict.fromkeys(objetivos))


def resumen_seleccion_biblica(seleccion):
    cantidades = (
        len(seleccion.get("libros") or []),
        len(seleccion.get("capitulos") or []),
        len(seleccion.get("versiculos") or []),
    )
    partes = []
    if cantidades[0]:
        partes.append(f"{cantidades[0]} libro(s)")
    if cantidades[1]:
        partes.append(f"{cantidades[1]} capítulo(s)")
    if cantidades[2]:
        partes.append(f"{cantidades[2]} versículo(s)")
    return ", ".join(partes) if partes else "Nada seleccionado"


class SelectorBibliaCuadricula:
    def __init__(
        self,
        page,
        libros,
        al_confirmar,
        titulo="Seleccionar contenido bíblico",
        seleccion_inicial=None,
        alcances=("versiculos", "capitulos", "libros"),
        alcance_inicial="versiculos",
        controles_extra=None,
        permitir_todo=False,
        accion="Confirmar selección",
        versiculo_unico=False,
        seleccion_unica=False,
    ):
        self.page = page
        self.libros = libros or []
        self.al_confirmar = al_confirmar
        self.titulo = titulo
        self.alcances = tuple(alcances)
        self.alcance = alcance_inicial if alcance_inicial in self.alcances else self.alcances[0]
        self.controles_extra = list(controles_extra or [])
        self.permitir_todo = bool(permitir_todo)
        self.accion = accion
        self.versiculo_unico = versiculo_unico
        self.seleccion_unica = seleccion_unica
        seleccion_inicial = seleccion_inicial or {}
        self.seleccion = {
            "libros": set(seleccion_inicial.get("libros") or []),
            "capitulos": set(seleccion_inicial.get("capitulos") or []),
            "versiculos": set(seleccion_inicial.get("versiculos") or []),
        }
        self.paso = "testamentos"
        self.testamento_activo = None
        self.grupo_activo = None
        self.libro_activo = None
        self.capitulo_activo = None
        self.rejilla = ft.Row(wrap=True, spacing=7, run_spacing=7)
        self.ruta = ft.Text(weight=ft.FontWeight.BOLD, size=14)
        self.resumen = ft.Text(size=12, color="#6F5A50")
        self.boton_volver = ft.IconButton(
            icon=ft.Icons.ARROW_BACK,
            tooltip="Volver",
            visible=False,
            on_click=self._volver,
        )
        self.botones_alcance = ft.Row(
            wrap=True, spacing=6, run_spacing=6, visible=len(self.alcances) > 1
        )
        self.dialogo = None

    def _libro(self, nombre):
        return next((libro for libro in self.libros if libro.get("nombre") == nombre), None)

    def _tarjeta(self, texto, seleccionado, al_tocar, ancho=92, subtitulo=None):
        return ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=al_tocar,
            content=ft.Container(
                width=ancho,
                height=66 if subtitulo else 52,
                padding=6,
                alignment=ft.Alignment(0, 0),
                border_radius=10,
                bgcolor=ft.Colors.SECONDARY_CONTAINER if seleccionado else ft.Colors.SURFACE_CONTAINER_LOW,
                border=ft.Border.all(2 if seleccionado else 1, ft.Colors.OUTLINE if seleccionado else ft.Colors.OUTLINE_VARIANT),
                content=ft.Column(
                    tight=True,
                    spacing=2,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            texto,
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        *([ft.Text(subtitulo, size=9, color=ft.Colors.ON_SURFACE_VARIANT)] if subtitulo else []),
                    ],
                ),
            ),
        )

    def _seleccionar_alcance(self, alcance):
        self.alcance = alcance
        if alcance == "libros" and self.paso in ("capitulos", "versiculos"):
            self.paso = "libros"
            self.libro_activo = None
        elif alcance == "capitulos" and self.paso == "versiculos":
            self.paso = "capitulos"
        if self.paso != "versiculos":
            self.capitulo_activo = None
        self._renderizar()

    def _abrir_testamento(self, testamento):
        self.testamento_activo = testamento
        self.paso = "secciones"
        self._renderizar()

    def _abrir_grupo(self, grupo):
        self.grupo_activo = grupo
        self.paso = "libros"
        self._renderizar()

    def _abrir_libro(self, nombre):
        if self.alcance == "libros":
            self._alternar_seleccion("libros", nombre)
        else:
            self.libro_activo = nombre
            self.paso = "capitulos"
        self._renderizar()

    def _alternar_todo(self, e=None):
        nombres = {
            str(libro.get("nombre") or "")
            for libro in self.libros
            if libro.get("nombre")
        }
        todo_marcado = bool(nombres) and nombres.issubset(self.seleccion["libros"])
        for valores in self.seleccion.values():
            valores.clear()
        if not todo_marcado:
            self.seleccion["libros"].update(nombres)
        self._renderizar()

    def _tocar_capitulo(self, numero):
        clave = clave_capitulo(self.libro_activo, numero)
        if self.alcance == "capitulos":
            self._alternar_seleccion("capitulos", clave)
        else:
            self.capitulo_activo = numero
            self.paso = "versiculos"
        self._renderizar()

    def _tocar_versiculo(self, numero):
        clave = clave_versiculo(self.libro_activo, self.capitulo_activo, numero)
        self._alternar_seleccion("versiculos", clave)
        self._renderizar()

    def _alternar_seleccion(self, alcance, clave):
        seleccion = self.seleccion[alcance]
        if clave in seleccion:
            seleccion.remove(clave)
        else:
            if self.seleccion_unica or (alcance == "versiculos" and self.versiculo_unico):
                seleccion.clear()
            seleccion.add(clave)

    def _volver(self, e=None):
        if self.paso == "versiculos":
            self.paso = "capitulos"
            self.capitulo_activo = None
        elif self.paso == "capitulos":
            self.paso = "libros"
            self.libro_activo = None
        elif self.paso == "libros":
            self.paso = "secciones"
            self.grupo_activo = None
        elif self.paso == "secciones":
            self.paso = "testamentos"
            self.testamento_activo = None
        self._renderizar()

    def _renderizar(self):
        etiquetas = {"versiculos": "Versículos", "capitulos": "Capítulos", "libros": "Libros"}
        self.botones_alcance.controls = [
            ft.OutlinedButton(
                etiquetas[alcance],
                style=ft.ButtonStyle(
                    bgcolor="#F5E6C8" if alcance == self.alcance else None,
                ),
                on_click=lambda e, valor=alcance: self._seleccionar_alcance(valor),
            )
            for alcance in self.alcances if len(self.alcances) > 1
        ]
        self.rejilla.controls.clear()
        self.boton_volver.visible = self.paso != "testamentos"
        if self.paso == "testamentos":
            self.ruta.value = "Elija un testamento"
            if self.permitir_todo:
                nombres = {
                    str(libro.get("nombre") or "")
                    for libro in self.libros
                    if libro.get("nombre")
                }
                todo_marcado = bool(nombres) and nombres.issubset(
                    self.seleccion["libros"]
                )
                self.rejilla.controls.append(
                    self._tarjeta(
                        "TODO",
                        todo_marcado,
                        self._alternar_todo,
                        subtitulo="Biblia completa",
                    )
                )
            for codigo, nombre in TESTAMENTOS.items():
                self.rejilla.controls.append(self._tarjeta(
                    nombre, False,
                    lambda e, valor=codigo: self._abrir_testamento(valor),
                    ancho=120,
                ))
        elif self.paso == "secciones":
            self.ruta.value = TESTAMENTOS[self.testamento_activo]
            for grupo in GRUPOS_BIBLIA[self.testamento_activo]:
                if any(indice < len(self.libros) for indice in grupo[3]):
                    self.rejilla.controls.append(self._tarjeta(
                        grupo[1], False,
                        lambda e, valor=grupo: self._abrir_grupo(valor),
                        ancho=120,
                    ))
        elif self.paso == "libros":
            self.ruta.value = self.grupo_activo[1]
            for indice in self.grupo_activo[3]:
                if indice >= len(self.libros):
                    continue
                libro = self.libros[indice]
                nombre = str(libro.get("nombre") or "")
                marcado = nombre in self.seleccion["libros"]
                if self.alcance == "capitulos":
                    marcado = marcado or any(clave.startswith(nombre + "|") for clave in self.seleccion["capitulos"])
                elif self.alcance == "versiculos":
                    marcado = marcado or any(clave.startswith(nombre + "|") for clave in self.seleccion["versiculos"])
                self.rejilla.controls.append(
                    self._tarjeta(
                        nombre,
                        marcado,
                        lambda e, valor=nombre: self._abrir_libro(valor),
                        subtitulo=f"{len(libro.get('capitulos') or [])} cap.",
                    )
                )
        elif self.paso == "capitulos":
            libro = self._libro(self.libro_activo) or {}
            self.ruta.value = self.libro_activo or "Capítulos"
            for numero in range(1, len(libro.get("capitulos") or []) + 1):
                clave = clave_capitulo(self.libro_activo, numero)
                marcado = self.libro_activo in self.seleccion["libros"] or clave in self.seleccion["capitulos"] or any(
                    verso.startswith(clave + "|") for verso in self.seleccion["versiculos"]
                )
                self.rejilla.controls.append(
                    self._tarjeta(
                        f"C{numero}",
                        marcado,
                        lambda e, valor=numero: self._tocar_capitulo(valor),
                        ancho=66,
                    )
                )
        else:
            libro = self._libro(self.libro_activo) or {}
            capitulos = libro.get("capitulos") or []
            versos = capitulos[self.capitulo_activo - 1] if self.capitulo_activo and self.capitulo_activo <= len(capitulos) else []
            self.ruta.value = f"{self.libro_activo} · Capítulo {self.capitulo_activo}"
            for numero in range(1, len(versos) + 1):
                clave = clave_versiculo(self.libro_activo, self.capitulo_activo, numero)
                clave_cap = clave_capitulo(self.libro_activo, self.capitulo_activo)
                self.rejilla.controls.append(
                    self._tarjeta(
                        str(numero),
                        self.libro_activo in self.seleccion["libros"]
                        or clave_cap in self.seleccion["capitulos"]
                        or clave in self.seleccion["versiculos"],
                        lambda e, valor=numero: self._tocar_versiculo(valor),
                        ancho=54,
                    )
                )
        self.resumen.value = resumen_seleccion_biblica(self.seleccion)
        try:
            self.page.update(self.botones_alcance, self.boton_volver, self.ruta, self.rejilla, self.resumen)
        except (RuntimeError, AssertionError, AttributeError):
            pass

    def _cerrar(self, e=None):
        if self.dialogo is None:
            return
        cerrar_dialogo(self.page, self.dialogo)

    def _confirmar(self, e=None):
        salida = {clave: sorted(valores) for clave, valores in self.seleccion.items()}
        if not any(salida.values()):
            return
        self._cerrar()
        self.al_confirmar(salida)

    def abrir(self):
        self._renderizar()
        ancho = getattr(self.page, "width", None) or 760
        alto = getattr(self.page, "height", None) or 720
        self.dialogo = ft.AlertDialog(
            modal=False,
            title=ft.Text(self.titulo, weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=min(680, max(200, ancho - 80)),
                height=min(540, max(360, alto - 180)),
                content=ft.Column(
                    expand=True,
                    spacing=8,
                    controls=[
                        self.botones_alcance,
                        *self.controles_extra,
                        ft.Row(controls=[self.boton_volver, ft.Container(expand=True, content=self.ruta)]),
                        ft.Divider(height=1),
                        ft.ListView(expand=True, controls=[self.rejilla]),
                        self.resumen,
                    ],
                ),
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=self._cerrar),
                ft.ElevatedButton(self.accion, on_click=self._confirmar),
            ],
        )
        mostrar_dialogo(self.page, self.dialogo)
        return self.dialogo

