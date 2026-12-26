import flet as ft

APP_NAME = "CODIGO ESCONDIDO 19"
APP_VERSION = "1.9.1"
ESTRELLA_ICONO = "icon.png"

# Paleta obligatoria del proyecto
NEGRO = "#171717"
MARRON = "#B97852"
ROJO = "#F01824"
NARANJA = "#FF7A24"
AMARILLO = "#FFF300"
VERDE = "#24AE52"
AZUL = "#7B8CE8"
PURPURA = "#A078C8"
GRIS = "#C9C9C9"
BLANCO = "#FFFFFF"

# Matices modernos para usar la misma paleta sin ensuciar la UI.
# El purpura se conserva como color semantico del numero 7. La interfaz usa
# acentos rojo bajo para que no se confunda con ese significado numerologico.
MARRON_SUAVE = "#F4E7DF"
ROJO_SUAVE = "#FFECEF"
NARANJA_SUAVE = "#FFF0E5"
AMARILLO_SUAVE = "#FFFAD1"
VERDE_SUAVE = "#EAF8EF"
AZUL_SUAVE = "#EEE8FF"
PURPURA_SUAVE_SEMANTICO = "#EEE8FF"
PURPURA_SUAVE = "#EEE8FF"
GRIS_SUAVE = "#F4F4F6"
NEGRO_SUAVE = "#242128"

PURPURA_INICIAL = "#7B55B8"
DORADO = "#F4A820"
PURPURA_IOS = "#9B72CC"
DORADO_IOS = "#E09A28"
PERLA = "#F8F4FF"
PERLA_PANEL = "#FAF7FF"
PERLA_PURPURA = "#EEE6FB"
PERLA_BORDE = "#D8C8F0"
FONDO_APP = "#FAF7FF"

# =====================================================
# FONDO GLOBAL DE TODA LA APP (NO AFECTA LA INTRO)
# =====================================================
FONDO_APP_IMAGEN = "fondo_cruz_numeros.png"
FONDO_IMAGEN_APP = FONDO_APP_IMAGEN
SUPERFICIE_BLANCA = "#FFFFFF"
SUPERFICIE_PERLADA = "#FAF7FF"
SUPERFICIE_GLASS = "#FFFFFFE8"
CAPA_CLARA_FONDO = "#FFFFFF1F"

SUPERFICIE = SUPERFICIE_PERLADA
SUPERFICIE_2 = "#F8F4FF"
TEXTO_PRINCIPAL = "#17131D"
TEXTO_SECUNDARIO = "#5A5068"
TEXTO_MUTED = TEXTO_SECUNDARIO
TEXTO = TEXTO_PRINCIPAL
BORDE_SUAVE = "#D8C8F0"
BORDE_COLORIDO = "#C8B0E8"

PALETA_ARCOIRIS = [NEGRO, MARRON, ROJO, NARANJA, AMARILLO, VERDE, AZUL, PURPURA, GRIS, BLANCO]
PALETA_SUAVE = [NEGRO_SUAVE, MARRON_SUAVE, ROJO_SUAVE, NARANJA_SUAVE, AMARILLO_SUAVE, VERDE_SUAVE, AZUL_SUAVE, PURPURA_SUAVE_SEMANTICO, GRIS_SUAVE, BLANCO]


def opacidad(valor, color):
    try:
        return ft.Colors.with_opacity(valor, color)
    except Exception:
        return color


def sombra_suave(opacity=0.065, blur=22, spread=0, y=7):
    return ft.BoxShadow(
        blur_radius=blur,
        spread_radius=spread,
        color=opacidad(opacity, ft.Colors.BLACK),
        offset=ft.Offset(0, y),
    )


def sombra_color(color=PURPURA_IOS, opacity=0.16, blur=34, y=12):
    return ft.BoxShadow(
        blur_radius=blur,
        spread_radius=0,
        color=opacidad(opacity, color),
        offset=ft.Offset(0, y),
    )


def icono_estrella(tamano=42):
    return ft.Container(
        width=tamano,
        height=tamano,
        border_radius=tamano / 2,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        border=ft.Border.all(2, DORADO),
        shadow=sombra_color(DORADO, 0.20, 20, 6),
        content=ft.Image(src=ESTRELLA_ICONO, fit=ft.BoxFit.COVER, width=tamano, height=tamano),
    )


def sol_icono(tamano=52):
    """Ícono de estrella usando la imagen icon.png."""
    return ft.Container(
        width=tamano,
        height=tamano,
        border_radius=tamano / 2,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        border=ft.Border.all(2, DORADO),
        shadow=sombra_color(DORADO, 0.20, 20, 6),
        content=ft.Image(src=ESTRELLA_ICONO, fit=ft.BoxFit.COVER, width=tamano, height=tamano),
    )


def panel_moderno(content, padding=18, expand=False, bgcolor=PERLA_PANEL, radius=20, shadow=True):
    return ft.Container(
        expand=expand,
        padding=padding,
        bgcolor=bgcolor,
        border=ft.Border.all(1, PERLA_BORDE),
        border_radius=radius,
        shadow=sombra_suave(0.055, 18, 0, 6) if shadow else None,
        content=content,
    )


def titulo_pagina(titulo, subtitulo=None, icono=None):
    controles = []
    if icono:
        controles.append(
            ft.Container(
                width=48,
                height=48,
                border_radius=18,
                bgcolor=PURPURA_SUAVE,
                alignment=ft.Alignment(0, 0),
                content=ft.Icon(icono, color=PURPURA_IOS, size=26),
            )
        )
    textos = [ft.Text(titulo, size=30, weight=ft.FontWeight.BOLD, color=TEXTO_PRINCIPAL)]
    if subtitulo:
        textos.append(ft.Text(subtitulo, size=13, color=TEXTO_SECUNDARIO))
    controles.append(ft.Column(tight=True, spacing=2, controls=textos))
    return ft.Row(spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=controles)


# ==========================================================
# Camino 2 - tokens de pulido final
# ==========================================================
RADIO_CHICO = 12
RADIO_MEDIO = 18
RADIO_GRANDE = 26
ESPACIADO_CHICO = 6
ESPACIADO_MEDIO = 12
ESPACIADO_GRANDE = 20
ALTURA_BOTON = 44
ALTURA_CAMPO = 48

COLOR_EXITO = VERDE
COLOR_INFO = AZUL
COLOR_ALERTA = NARANJA
COLOR_ERROR = ROJO

FONDO_EXITO = VERDE_SUAVE
FONDO_INFO = AZUL_SUAVE
FONDO_ALERTA = NARANJA_SUAVE
FONDO_ERROR = ROJO_SUAVE
