import flet as ft

from ui.mensajes import COPIADO_CORRECTAMENTE


async def _copiar_async(page, texto):
    clipboard = getattr(page, "clipboard", None)

    if clipboard and hasattr(clipboard, "set"):
        try:
            await clipboard.set(str(texto))
            _mostrar_estado_copiado(page, True)
            return True
        except Exception:
            _mostrar_estado_copiado(page, False)
            return False

    _mostrar_estado_copiado(page, False)
    return False


def _mostrar_estado_copiado(page, correcto):
    try:
        mensaje = COPIADO_CORRECTAMENTE if correcto else "No se pudo copiar. Inténtalo nuevamente."
        page.snack_bar = ft.SnackBar(
            content=ft.Row(
                tight=True,
                spacing=10,
                controls=[
                    ft.Icon(
                        ft.Icons.CHECK_CIRCLE if correcto else ft.Icons.ERROR_OUTLINE,
                        color="#2E7D32" if correcto else ft.Colors.RED_700,
                    ),
                    ft.Text(mensaje, weight=ft.FontWeight.BOLD),
                ],
            ),
            duration=1800,
            behavior=ft.SnackBarBehavior.FLOATING,
            margin=ft.Margin(left=18, top=0, right=18, bottom=72),
            show_close_icon=True,
        )
        page.snack_bar.open = True
        page.update()
    except Exception:
        pass


def copiar_al_portapapeles(page, texto):
    try:
        if hasattr(page, "run_task"):
            page.run_task(_copiar_async, page, texto)
            return True
    except Exception:
        return False

    return False
