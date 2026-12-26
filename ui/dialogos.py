import flet as ft

from ui.desplazamiento import desplazador_vertical, teclado_flotante


class DialogManager:
    """Punto común para las ventanas flotantes de la aplicación."""

    def __init__(self, page: ft.Page):
        self.page = page

    def mostrar(self, dialogo: ft.AlertDialog):
        """Abre un diálogo que se cierra al tocar fuera."""
        dialogo.modal = False
        contenido = dialogo.content
        if desplazador_vertical(contenido) is not None:
            if isinstance(contenido, ft.Container):
                if not isinstance(contenido.content, ft.KeyboardListener):
                    contenido.content = teclado_flotante(contenido.content)
            elif not isinstance(contenido, ft.KeyboardListener):
                dialogo.content = teclado_flotante(contenido)
        mostrar_nativo = getattr(self.page, "show_dialog", None)
        if callable(mostrar_nativo):
            try:
                mostrar_nativo(dialogo)
                return dialogo
            except RuntimeError:
                # Si Flet conserva el diálogo en su pila interna, creamos uno
                # nuevo desde el llamador o caemos al overlay de compatibilidad.
                pass
            except Exception:
                pass

        try:
            if dialogo not in self.page.overlay:
                self.page.overlay.append(dialogo)
            dialogo.open = True
            self.page.update()
            return dialogo
        except Exception:
            return dialogo

    def cerrar(self, dialogo: ft.AlertDialog | None = None):
        """Cierra correctamente diálogos nativos y los de compatibilidad."""
        cerrar_nativo = getattr(self.page, "pop_dialog", None)
        if callable(cerrar_nativo):
            try:
                cerrado = cerrar_nativo()
                if cerrado is not None:
                    return
            except Exception:
                pass

        try:
            if dialogo is not None:
                dialogo.open = False
                if dialogo in self.page.overlay:
                    self.page.overlay.remove(dialogo)
        except Exception:
            pass
        try:
            self.page.update()
        except Exception:
            pass

def dialogos_activos(page):
    dialogos = getattr(getattr(page, "_dialogs", None), "controls", ()) or ()
    return [
        control for control in (*getattr(page, "overlay", ()), *dialogos)
        if (isinstance(control, ft.DialogControl) and control.open)
        or getattr(control, "_cerrar_al_presionar_esc", None)
    ]


def teclado_dialogos_windows(page, alternativa=None):
    if getattr(page, "platform", None) != ft.PagePlatform.WINDOWS or getattr(page, "web", False):
        return alternativa

    async def manejar(evento):
        if evento.key.lower() not in {"esc", "escape"}:
            if alternativa:
                alternativa(evento)
            return

        if evento.alt or evento.ctrl or evento.meta or evento.shift:
            return

        dialogos = getattr(getattr(page, "_dialogs", None), "controls", ())
        activos = dialogos_activos(page)
        if not activos:
            return

        dialogo = activos[-1]
        cerrar = getattr(dialogo, "_cerrar_al_presionar_esc", None)
        if cerrar:
            await cerrar(evento)
        elif getattr(dialogo, "modal", False) or not getattr(dialogo, "dismissible", True):
            # Flutter ya cierra los diálogos descartables con Esc.
            if dialogo in dialogos:
                page.pop_dialog()
            else:
                dialogo.open = False
                dialogo.update()

    return manejar


def mostrar_dialogo(page: ft.Page, dialogo: ft.AlertDialog):
    return DialogManager(page).mostrar(dialogo)


def cerrar_dialogo(page: ft.Page, dialogo: ft.AlertDialog | None = None):
    DialogManager(page).cerrar(dialogo)
