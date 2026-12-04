import flet as ft


class DialogManager:
    """Punto común para las ventanas flotantes de la aplicación."""

    def __init__(self, page: ft.Page):
        self.page = page

    def mostrar(self, dialogo: ft.AlertDialog, cerrar_al_tocar_fuera=True):
        """Abre un diálogo nativo y permite cerrar tocando fuera por defecto."""
        dialogo.modal = not cerrar_al_tocar_fuera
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

def mostrar_dialogo(page: ft.Page, dialogo: ft.AlertDialog, cerrar_al_tocar_fuera=True):
    return DialogManager(page).mostrar(dialogo, cerrar_al_tocar_fuera)


def cerrar_dialogo(page: ft.Page, dialogo: ft.AlertDialog | None = None):
    DialogManager(page).cerrar(dialogo)
