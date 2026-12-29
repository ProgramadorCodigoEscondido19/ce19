"""Selector, vista previa y exportación de QR de Biblia para CE19."""

import hashlib
import tempfile
from pathlib import Path

import flet as ft

from services.qr_biblia_service import (
    SeleccionQRDemasiadoLarga,
    generar_qr_versiculos,
)
from ui.compartir import compartir_archivo, descargar_archivo
from ui.selector_biblia import GRUPOS_BIBLIA, SelectorBibliaCuadricula


def abrir_qr_biblia(vista, verso=None):
    """Entrar desde Herramientas o desde las acciones de un versículo."""
    ids_iniciales = {verso} if verso else set(vista.versos_compartir or ())
    if not ids_iniciales and vista.verso_seleccionado:
        ids_iniciales.add(vista.verso_seleccionado)

    def seleccionar(ids):
        selector = SelectorBibliaCuadricula(
            vista.page,
            vista.libros,
            lambda seleccion: mostrar(set(seleccion.get("versiculos") or ())),
            titulo="Seleccionar versículos para QR",
            seleccion_inicial={"versiculos": sorted(ids)},
            alcances=("versiculos",),
            alcance_inicial="versiculos",
            accion="Generar QR",
        )
        # Abrir directamente el capítulo que el usuario estaba leyendo.
        # El botón Volver del selector permite elegir otros capítulos y libros.
        if len(ids) == 1:
            libro, capitulo, _ = vista._desarmar_clave_verso(next(iter(ids)))
        else:
            libro = vista.libro_actual
            capitulo = vista.capitulo_actual
        libros = vista.libros or []
        indice = next(
            (i for i, item in enumerate(libros) if item.get("nombre") == libro),
            None,
        )
        if indice is not None and isinstance(capitulo, int) and 1 <= capitulo <= len(
            libros[indice].get("capitulos") or []
        ):
            for testamento, grupos in GRUPOS_BIBLIA.items():
                grupo = next((g for g in grupos if indice in g[3]), None)
                if grupo is not None:
                    selector.testamento_activo = testamento
                    selector.grupo_activo = grupo
                    selector.libro_activo = libro
                    selector.capitulo_activo = capitulo
                    selector.paso = "versiculos"
                    break
        selector.abrir()

    def mostrar(ids):
        if not ids:
            vista._snack("Selecciona al menos un versículo.")
            return
        versos = vista._versos_ordenados_para_compartir(ids)
        if {item["id"] for item in versos} != ids:
            vista._snack("No se encontraron todos los versículos de la selección.")
            seleccionar(ids)
            return

        dialogo = None

        def cerrar(e=None):
            vista._cerrar_dialogo_biblia(dialogo)

        def cambiar_seleccion(e=None):
            cerrar()
            seleccionar(ids)

        try:
            qr = generar_qr_versiculos(versos)
        except SeleccionQRDemasiadoLarga as error:
            dialogo = ft.AlertDialog(
                title=ft.Text("El texto no cabe en un QR"),
                content=ft.Text(str(error)),
                actions=[
                    ft.TextButton("Cerrar", on_click=cerrar),
                    ft.ElevatedButton("Cambiar selección", on_click=cambiar_seleccion),
                ],
            )
            vista._abrir_dialogo_biblia(dialogo)
            return
        except Exception as error:
            vista._snack(f"No se pudo crear el QR: {error}")
            return

        def exportar(compartir=False):
            # Se escribe una imagen sólo cuando se pulsa descargar o compartir.
            # Las utilidades existentes gestionan el destino elegido por el usuario.
            try:
                carpeta = Path(tempfile.gettempdir()) / "codigo_escondido_19_qr"
                carpeta.mkdir(parents=True, exist_ok=True)
                huella = hashlib.sha256(qr.png).hexdigest()[:16]
                ruta = carpeta / f"CE19-Biblia-QR-{huella}.png"
                ruta.write_bytes(qr.png)
                if compartir:
                    compartir_archivo(vista.page, ruta, "Compartir QR bíblico")
                else:
                    descargar_archivo(vista.page, ruta, "Guardar QR bíblico")
            except Exception as error:
                vista._snack(f"No se pudo exportar el QR: {error}")

        ancho = getattr(vista.page, "width", None) or 720
        alto = getattr(vista.page, "height", None) or 760
        lado = max(176, min(340, int(ancho) - 100, int(alto) - 270))
        etiqueta = "versículo" if qr.cantidad == 1 else "versículos"
        botones = [
            ft.ElevatedButton(
                "Descargar PNG", icon=ft.Icons.DOWNLOAD,
                on_click=lambda e: exportar(),
            ),
            ft.OutlinedButton(
                "Compartir", icon=ft.Icons.SHARE,
                on_click=lambda e: exportar(True),
            ),
            ft.TextButton("Cambiar selección", on_click=cambiar_seleccion),
        ]
        dialogo = ft.AlertDialog(
            modal=False,
            title=ft.Text("QR de versículos", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=lado,
                content=ft.Column(
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                    controls=[
                        ft.Text(
                            f"{qr.cantidad} {etiqueta} · {qr.bytes_texto} bytes",
                            text_align=ft.TextAlign.CENTER, size=12,
                        ),
                        ft.Image(
                            src=qr.png, width=lado, height=lado,
                            fit=ft.BoxFit.CONTAIN, gapless_playback=True,
                        ),
                        ft.Text(
                            "Contiene las referencias y el texto. Escanea sin Internet.",
                            text_align=ft.TextAlign.CENTER, size=12,
                        ),
                        ft.Row(
                            wrap=True, spacing=6, run_spacing=6,
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=botones,
                        ),
                    ],
                ),
            ),
            actions=[ft.TextButton("Cerrar", on_click=cerrar)],
            inset_padding=ft.Padding(12, 12, 12, 12),
        )
        vista._abrir_dialogo_biblia(dialogo)

    if verso:
        mostrar(ids_iniciales)
    else:
        seleccionar(ids_iniciales)
