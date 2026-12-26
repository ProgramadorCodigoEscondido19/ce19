import flet as ft


def desplazador_vertical(control):
    if control is None or not getattr(control, "visible", True):
        return None
    if isinstance(control, (ft.ListView, ft.GridView)) and not control.horizontal:
        return control
    if isinstance(control, ft.Column) and control.scroll is not None:
        return control
    candidato = desplazador_vertical(getattr(control, "content", None))
    if candidato is not None:
        return candidato
    for hijo in getattr(control, "controls", ()) or ():
        candidato = desplazador_vertical(hijo)
        if candidato is not None:
            return candidato
    return None


async def desplazar_con_flecha(evento, contenido):
    tecla = evento.key.lower().replace(" ", "")
    delta = {"arrowup": -58, "up": -58, "arrowdown": 58, "down": 58}.get(tecla)
    if delta is None:
        return
    control = desplazador_vertical(contenido)
    if control is not None:
        try:
            await control.scroll_to(delta=delta, duration=0)
        except (RuntimeError, AssertionError):
            pass


def teclado_flotante(contenido, expand=False):
    async def manejar(evento):
        await desplazar_con_flecha(evento, contenido)

    return ft.KeyboardListener(
        expand=expand, autofocus=True, content=contenido,
        on_key_down=manejar, on_key_repeat=manejar,
    )
