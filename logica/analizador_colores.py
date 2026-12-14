import colorsys
import json
import os
import re
import time
import unicodedata
from pathlib import Path

from core.rutas import ruta_datos, ruta_exportacion
from collections import Counter


ALFABETO_29 = [
    "A", "B", "C", "CH", "D", "E", "F", "G", "H", "I",
    "J", "K", "L", "LL", "M", "N", "Ñ", "O", "P", "Q",
    "R", "S", "T", "U", "V", "W", "X", "Y", "Z",
]

VALORES = {
    letra: indice
    for indice, letra in enumerate(ALFABETO_29, start=1)
}

COLORES = {
    1: {"nombre": "MARRON", "hex": "#795548"},
    2: {"nombre": "ROJO", "hex": "#E53935"},
    3: {"nombre": "NARANJA", "hex": "#FB8C00"},
    4: {"nombre": "AMARILLO", "hex": "#FDD835"},
    5: {"nombre": "VERDE", "hex": "#43A047"},
    6: {"nombre": "AZUL", "hex": "#003BB1"},
    7: {"nombre": "PURPURA", "hex": "#AB6DD6"},
    8: {"nombre": "GRIS", "hex": "#757575"},
    9: {"nombre": "BLANCO", "hex": "#FFFFFF"},
}

DIGITO_COLORES = {
    0: {"nombre": "NEGRO", "hex": "#000000"},
    **COLORES,
}




def limpiar_texto(texto):
    texto = texto.upper()
    texto = texto.replace("Ñ", "__ENIE__")
    texto = texto.replace("Ü", "U")
    texto = "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caracter) != "Mn"
    )
    texto = "".join(c if c.isalpha() or c in "0123456789_" or c.isspace() else " " for c in texto)
    texto = texto.replace("__ENIE__", "Ñ")
    return re.sub(r"\s+", " ", texto).strip()


def tokenizar(texto, valores=None):
    valores = VALORES if valores is None else valores
    limpio = limpiar_texto(texto)
    tokens = []
    compuestos = sorted((letra for letra in valores if len(letra) > 1), key=len, reverse=True)
    i = 0

    while i < len(limpio):
        if limpio[i].isspace():
            i += 1
            continue

        dos = next((letra for letra in compuestos if limpio.startswith(letra, i)), None)

        if dos is not None:
            tokens.append(dos)
            i += len(dos)
            continue

        letra = limpio[i]

        if letra in "0123456789":
            # Cada digito se analiza como un valor literal. Asi 19 se muestra
            # y suma como 1 + 9, sin convertirse en una letra del alfabeto.
            tokens.append(letra)
            i += 1
            continue

        if letra in valores:
            tokens.append(letra)

        i += 1

    return tokens


def reducir_numero(numero):
    while numero > 9:
        numero = sum(int(digito) for digito in str(numero))

    return numero


def proceso_reduccion(numero):
    pasos = [int(numero or 0)]
    actual = int(numero or 0)

    while actual > 9:
        actual = sum(int(digito) for digito in str(actual))
        pasos.append(actual)

    return pasos


def analizar_colores(texto, valores=None):
    valores = VALORES if valores is None else valores
    letras = tokenizar(texto, valores)
    detalle = []

    for letra in letras:
        es_numero = letra.isdigit()
        valor = int(letra) if es_numero else valores[letra]
        reducido = reducir_numero(valor)
        color = DIGITO_COLORES[reducido]
        detalle.append(
            {
                "letra": letra,
                "valor": valor,
                "reducido": reducido,
                "color": color["nombre"],
                "hex": color["hex"],
            }
        )

    conteo = Counter(item["color"] for item in detalle)
    conteo_ordenado = {
        DIGITO_COLORES[numero]["nombre"]: conteo.get(DIGITO_COLORES[numero]["nombre"], 0)
        for numero in DIGITO_COLORES
    }

    positivos = {
        color: cantidad
        for color, cantidad in conteo_ordenado.items()
        if cantidad > 0
    }

    maximo = max(positivos.values(), default=0)
    minimo = min(positivos.values(), default=0)

    predominantes = [
        color
        for color, cantidad in positivos.items()
        if cantidad == maximo
    ]
    menores = [
        color
        for color, cantidad in positivos.items()
        if cantidad == minimo
    ]

    return {
        "texto_limpio": limpiar_texto(texto),
        "total_letras": len(letras),
        "detalle": detalle,
        "conteo": conteo_ordenado,
        "predominantes": predominantes,
        "menores": menores,
        "maximo": maximo,
        "minimo": minimo,
        "secuencia": [item["color"] for item in detalle],
        "mezcla": calcular_mezcla(conteo_ordenado),
    }


def contar_letras_informe(texto, valores=None):
    """Cuenta letras del texto, agrupando caracteres compuestos del diccionario."""
    valores = VALORES if valores is None else valores
    compuestos = sorted((limpiar_texto(c) for c in valores
                         if len(limpiar_texto(c)) > 1 and limpiar_texto(c).isalpha()),
                        key=len, reverse=True)
    limpio = limpiar_texto(texto)
    cantidad = indice = 0
    while indice < len(limpio):
        if limpio[indice].isalpha():
            compuesto = next((c for c in compuestos if limpio.startswith(c, indice)), "")
            cantidad += 1
            indice += len(compuesto) or 1
        else:
            indice += 1
    return cantidad


def analizar_codigo_visual(texto, valores=None):
    valores = VALORES if valores is None else {
        limpiar_texto(letra): int(valor) for letra, valor in valores.items()
        if limpiar_texto(letra) and int(valor) > 0
    }
    letras = tokenizar(texto, valores)
    detalle = []
    total_codigo = 0

    for letra in letras:
        es_numero = letra.isdigit()
        valor = int(letra) if es_numero else valores[letra]
        reducido = reducir_numero(valor)
        digitos = [int(digito) for digito in str(valor)]
        color = DIGITO_COLORES[reducido]
        total_codigo += valor
        detalle.append(
            {
                "letra": letra,
                "valor": valor,
                "digitos": digitos,
                "reducido": reducido,
                "color": color["nombre"],
                "hex": color["hex"],
                "digitos_colores": [
                    {
                        "digito": digito,
                        "color": DIGITO_COLORES[digito]["nombre"],
                        "hex": DIGITO_COLORES[digito]["hex"],
                    }
                    for digito in digitos
                ],
            }
        )

    pasos = proceso_reduccion(total_codigo)
    resultado_final = pasos[-1] if pasos else 0
    color_final = DIGITO_COLORES.get(resultado_final, DIGITO_COLORES[0])
    # Reutiliza el detalle ya calculado. Antes se volvía a tokenizar el texto y
    # se creaba una segunda lista de diccionarios, duplicando tiempo y memoria.
    conteo = Counter(item["color"] for item in detalle)
    conteo_ordenado = {
        DIGITO_COLORES[numero]["nombre"]: conteo.get(
            DIGITO_COLORES[numero]["nombre"], 0
        )
        for numero in DIGITO_COLORES
    }
    positivos = {
        color: cantidad
        for color, cantidad in conteo_ordenado.items()
        if cantidad > 0
    }
    maximo = max(positivos.values(), default=0)
    minimo = min(positivos.values(), default=0)
    base = {
        "texto_limpio": limpiar_texto(texto),
        "total_letras": len(letras),
        # Ambas claves apuntan a la misma lista para conservar compatibilidad
        # sin duplicar miles de registros en textos extensos.
        "detalle": detalle,
        "conteo": conteo_ordenado,
        "predominantes": [
            color for color, cantidad in positivos.items() if cantidad == maximo
        ],
        "menores": [
            color for color, cantidad in positivos.items() if cantidad == minimo
        ],
        "maximo": maximo,
        "minimo": minimo,
        "secuencia": [item["color"] for item in detalle],
        "mezcla": calcular_mezcla(conteo_ordenado),
    }

    base.update(
        {
            "detalle_visual": detalle,
            "total_codigo": total_codigo,
            "pasos_reduccion": pasos,
            "resultado_final": resultado_final,
            "color_final": color_final["nombre"],
            "hex_final": color_final["hex"],
            "diccionario_valores": dict(valores),
            "texto_original": texto,
            "cantidad_palabras": len(re.findall(r"[^\W\d_]+", texto, re.UNICODE)),
            "cantidad_letras": contar_letras_informe(texto, valores),
        }
    )
    base["conteo_colores_palabras"] = conteo_colores_palabras(base)
    base["suma_resultados"] = suma_resultados_colores(base)
    return base


def conteo_colores_palabras(resultado):
    """Cuenta reducidos individuales y digitos de valores originales de dos cifras."""
    una_cifra = Counter()
    dos_cifras = Counter()

    for item in (resultado or {}).get("detalle_visual", []):
        try:
            valor = abs(int(item.get("valor", 0)))
        except (TypeError, ValueError):
            continue

        # Los valores personalizados de tres o mas cifras quedan fuera de este informe.
        if valor >= 100:
            continue

        reducido = item.get("reducido")
        try:
            reducido = int(reducido)
        except (TypeError, ValueError):
            reducido = reducir_numero(valor)
        una_cifra[reducido] += 1

        if valor >= 10:
            dos_cifras.update(int(digito) for digito in str(valor))

    total = una_cifra + dos_cifras

    def ordenar(conteo):
        return {numero: conteo[numero] for numero in sorted(conteo)}

    return {
        "una_cifra": ordenar(una_cifra),
        "dos_cifras": ordenar(dos_cifras),
        "total": ordenar(total),
    }


def suma_resultados_colores(resultado):
    """Final primario mas los dos resultados sin reducir de la vista."""
    return (int(resultado.get("resultado_final", 0))
            + sum(valores_terciarios_colores(resultado))
            + sum(valores_secundarios_colores(resultado)))


def _color_texto_para(hex_color):
    color = str(hex_color or "#FFFFFF").lstrip("#")
    if len(color) != 6:
        return "#111111"
    r, g, b = (int(color[i:i + 2], 16) for i in (0, 2, 4))
    return "#111111" if (r * 0.299 + g * 0.587 + b * 0.114) > 160 else "#FFFFFF"


def _slug_colores(texto):
    texto = re.sub(r"\s+", "_", str(texto or "").strip())
    texto = re.sub(r"[^A-Za-z0-9_]+", "", texto)
    return texto.strip("_") or "colores"


def valores_secundarios_colores(resultado):
    return [
        int(item.get("reducido") or 0)
        for item in (resultado or {}).get("detalle_visual", [])
    ]


def valores_terciarios_colores(resultado):
    """Devuelve los dígitos tal como aparecen en todo el análisis primario."""
    resultado = resultado or {}
    total = resultado.get("total_codigo", 0)
    pasos = list(resultado.get("pasos_reduccion") or [])
    final = resultado.get("resultado_final", pasos[-1] if pasos else total)

    def digitos(valor):
        return [int(digito) for digito in str(abs(int(valor or 0)))]

    # El panel primario muestra el total, ambos lados de cada reducción y el
    # resultado final. El terciario suma todos esos bloques visibles.
    valores = digitos(total)
    if len(pasos) <= 1:
        valores.extend(digitos(pasos[0] if pasos else total))
    else:
        for indice in range(len(pasos) - 1):
            valores.extend(digitos(pasos[indice]))
            valores.extend(digitos(pasos[indice + 1]))
    valores.extend(digitos(final))
    return valores or [0]


def _pdf_escape(texto):
    return str(texto).encode("cp1252", errors="replace").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _pdf_rgb(hex_color):
    color = str(hex_color or "#000000").strip().lstrip("#")
    if len(color) != 6:
        color = "000000"
    try:
        return tuple(int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return (0, 0, 0)


def _pdf_color(hex_color, operador="rg"):
    r, g, b = _pdf_rgb(hex_color)
    return f"{r:.3f} {g:.3f} {b:.3f} {operador}".encode("ascii")


def _pdf_text_width(texto, tamano):
    return len(str(texto or "")) * tamano * 0.52


def _pdf_texto(comandos, texto, x, y, tamano=10, color="#17131D", negrita=False, centrado=False):
    if centrado:
        x -= _pdf_text_width(texto, tamano) / 2
    fuente = "F2" if negrita else "F1"
    comandos.append(
        b"BT /" + fuente.encode("ascii") + f" {tamano} Tf ".encode("ascii")
        + _pdf_color(color)
        + f" 1 0 0 1 {x:.2f} {y:.2f} Tm ".encode("ascii")
        + b"(" + _pdf_escape(texto) + b") Tj ET"
    )


def _pdf_texto_coloreado(comandos, texto, x, y, tamano, color, borde=None):
    fuente = b"F2"
    partes = [
        b"BT /" + fuente + f" {tamano} Tf ".encode("ascii"),
        _pdf_color(color),
    ]
    if borde:
        partes.extend(
            [
                b" ",
                _pdf_color(borde, "RG"),
                b" 0.70 w 2 Tr",
            ]
        )
    partes.extend(
        [
            f" 1 0 0 1 {x:.2f} {y:.2f} Tm ".encode("ascii"),
            b"(" + _pdf_escape(texto) + b") Tj",
            b" 0 Tr" if borde else b"",
            b" ET",
        ]
    )
    comandos.append(b"".join(partes))


def _grupos_texto_coloreado(resultado):
    resultado = resultado or {}
    detalle = resultado.get("detalle_visual", [])
    texto = resultado.get("texto_limpio", "")
    valores = resultado.get("diccionario_valores")
    grupos = []
    indice = 0
    for palabra in str(texto).split():
        cantidad = len(tokenizar(palabra, valores))
        items = detalle[indice:indice + cantidad]
        indice += cantidad
        grupos.append((palabra, items))
    return grupos


def _pdf_lineas_texto_coloreado(resultado, ancho_maximo, tamano):
    lineas = []
    actual = []
    ancho_actual = 0.0
    ancho_espacio = _pdf_text_width(" ", tamano)
    for palabra, items in _grupos_texto_coloreado(resultado):
        texto_visible = "".join(str(item.get("letra", "")) for item in items) or palabra
        ancho_palabra = sum(
            _pdf_text_width(str(item.get("letra", "")), tamano)
            for item in items
        ) or _pdf_text_width(texto_visible, tamano)
        incremento = ancho_palabra + (ancho_espacio if actual else 0)
        if actual and ancho_actual + incremento > ancho_maximo:
            lineas.append(actual)
            actual = []
            ancho_actual = 0.0
            incremento = ancho_palabra
        actual.append((texto_visible, items))
        ancho_actual += incremento
    if actual:
        lineas.append(actual)
    return lineas or [[("Sin texto", [])]]


def _pdf_dibujar_linea_coloreada(comandos, linea, x, y, tamano):
    cursor = float(x)
    for texto_visible, items in linea:
        if items:
            for item in items:
                letra = str(item.get("letra", ""))
                reducido = int(item.get("reducido", 0) or 0)
                _pdf_texto_coloreado(
                    comandos,
                    letra,
                    cursor,
                    y,
                    tamano,
                    item.get("hex", "#FFFFFF"),
                    "#795548" if reducido == 9 else None,
                )
                cursor += _pdf_text_width(letra, tamano)
        else:
            _pdf_texto(comandos, texto_visible, cursor, y, tamano, "#6F6677", True)
            cursor += _pdf_text_width(texto_visible, tamano)
        cursor += _pdf_text_width(" ", tamano)


def _pdf_rect(comandos, x, y, ancho, alto, relleno="#FFFFFF", borde="#EFD7DB", grosor=1):
    comandos.append(
        b"q "
        + f"{grosor:.2f} w ".encode("ascii")
        + _pdf_color(relleno, "rg") + b" "
        + _pdf_color(borde, "RG") + b" "
        + f"{x:.2f} {y:.2f} {ancho:.2f} {alto:.2f} re B Q".encode("ascii")
    )


def _pdf_bloque_digito(comandos, digito, x, y, tamano=28):
    digito = int(digito or 0)
    info = DIGITO_COLORES.get(digito, DIGITO_COLORES[0])
    color = info["hex"]
    borde = "#795548" if digito == 9 else "#EFD7DB"
    _pdf_rect(comandos, x, y, tamano, tamano, color, borde, 1.2)
    _pdf_texto(
        comandos,
        str(digito),
        x + tamano / 2,
        y + tamano * 0.34,
        max(8, tamano * 0.42),
        _color_texto_para(color),
        True,
        True,
    )


def _pdf_digitos_numero(valor):
    texto = str(abs(int(valor or 0)))
    return [int(digito) for digito in texto] or [0]


def _pdf_fila_digitos(comandos, digitos, centro_x, y, tamano=30, espacio=12):
    ancho = len(digitos) * tamano + max(0, len(digitos) - 1) * espacio
    x = centro_x - ancho / 2
    for digito in digitos:
        _pdf_bloque_digito(comandos, digito, x, y, tamano)
        x += tamano + espacio


def _pdf_fila_suma(comandos, valores, centro_x, y, tamano=24, max_ancho=300, resultado=None):
    elementos = []
    for indice, valor in enumerate(valores):
        if indice:
            elementos.append("+")
        elementos.append(int(valor or 0))
    if resultado is not None:
        elementos.append("=")
        elementos.extend(_pdf_digitos_numero(resultado))

    ancho = 0
    for elemento in elementos:
        ancho += tamano if isinstance(elemento, int) else 12
    ancho += max(0, len(elementos) - 1) * 6
    x = centro_x - min(ancho, max_ancho) / 2
    cursor_x = x
    cursor_y = y

    for elemento in elementos:
        ancho_elemento = tamano if isinstance(elemento, int) else 12
        if cursor_x + ancho_elemento > centro_x + max_ancho / 2 and cursor_x > x:
            cursor_x = x
            cursor_y -= tamano + 10
        if isinstance(elemento, int):
            _pdf_bloque_digito(comandos, elemento, cursor_x, cursor_y, tamano)
        else:
            _pdf_texto(comandos, elemento, cursor_x + 5, cursor_y + 7, 13, "#171717", True)
        cursor_x += ancho_elemento + 6
    return cursor_y


def _pdf_wrap(texto, max_chars):
    palabras = str(texto or "").split()
    lineas = []
    actual = ""
    for palabra in palabras:
        candidato = f"{actual} {palabra}".strip()
        if len(candidato) > max_chars and actual:
            lineas.append(actual)
            actual = palabra
        else:
            actual = candidato
    if actual:
        lineas.append(actual)
    return lineas or [""]


def _pdf_pagina_base_pc(titulo):
    comandos = [b"0.988 0.980 1.000 rg 0 0 842 595 re f"]
    _pdf_texto(comandos, "CÓDIGO ESCONDIDO 19 - COLORES", 421, 558, 18, "#17131D", True, True)
    _pdf_texto(comandos, titulo or "Análisis de colores", 421, 536, 10, "#6F6677", False, True)
    return comandos


def _pdf_altura_panel_primario(resultado):
    pasos = list(resultado.get("pasos_reduccion") or [])
    if len(pasos) <= 1:
        return 130

    cursor = -92
    inferior = cursor
    for indice in range(len(pasos) - 1):
        inferior_fila = _pdf_fila_suma(
            [],
            _pdf_digitos_numero(pasos[indice]),
            0,
            cursor,
            22,
            360,
            pasos[indice + 1],
        )
        inferior = min(inferior, inferior_fila)
        cursor = inferior_fila - 32
    return max(130, int(-inferior + 40))


def _pdf_altura_panel_suma(valores, tamano, max_ancho, inicio=77):
    inferior = _pdf_fila_suma([], valores, 0, -inicio, tamano, max_ancho)
    return max(130, int(-inferior + 50))


def _pdf_panel_primario_fluido(comandos, resultado, superior, altura):
    panel_x = 36
    panel_ancho = 770
    inferior = superior - altura
    total = resultado.get("total_codigo", 0)
    pasos = list(resultado.get("pasos_reduccion") or [])
    final = resultado.get("resultado_final", 0)
    final_hex = resultado.get("hex_final", "#FFFFFF")

    _pdf_rect(comandos, panel_x, inferior, panel_ancho, altura, "#FFFEFC", "#171717", 1.4)
    _pdf_texto(comandos, "ANÁLISIS PRIMARIO", 421, superior - 22, 12, "#17131D", True, True)
    _pdf_texto(comandos, "TOTAL DE CÓDIGOS:", 146, superior - 56, 12, "#17131D", True, True)
    _pdf_fila_digitos(comandos, _pdf_digitos_numero(total), 146, superior - 93, 27, 14)
    _pdf_texto(comandos, "PROCESO DE REDUCCIÓN", 418, superior - 56, 9, "#6F6677", True, True)
    y = superior - 92
    if len(pasos) <= 1:
        _pdf_fila_digitos(comandos, _pdf_digitos_numero(total), 418, y, 23, 8)
    else:
        for indice in range(len(pasos) - 1):
            y = _pdf_fila_suma(
                comandos,
                _pdf_digitos_numero(pasos[indice]),
                418,
                y,
                22,
                360,
                pasos[indice + 1],
            ) - 32
    _pdf_texto(comandos, "RESULTADO FINAL", 706, superior - 56, 9, "#6F6677", True, True)
    _pdf_rect(comandos, 668, superior - 104, 76, 44, final_hex, final_hex, 1.4)
    _pdf_texto(comandos, str(final), 706, superior - 90, 23, _color_texto_para(final_hex), True, True)


def _pdf_panel_secundario_fluido(comandos, resultado, superior, altura):
    panel_x = 36
    panel_ancho = 770
    inferior = superior - altura
    valores = valores_terciarios_colores(resultado)
    visibles = valores[:42]
    total = sum(valores)

    _pdf_rect(comandos, panel_x, inferior, panel_ancho, altura, "#FFFEFC", "#171717", 1.4)
    _pdf_texto(comandos, "ANÁLISIS SECUNDARIO", 421, superior - 22, 12, "#17131D", True, True)
    _pdf_texto(comandos, "SUMA DE TODOS LOS NÚMEROS DEL ANÁLISIS PRIMARIO:", 421, superior - 48, 9, "#6F6677", True, True)
    _pdf_fila_suma(comandos, visibles, 421, superior - 77, 18, panel_ancho - 72)
    if len(valores) > len(visibles):
        _pdf_texto(comandos, f"+ {len(valores) - len(visibles)} valores incluidos", 240, inferior + 22, 8, "#6F6677", False, True)
    _pdf_texto(comandos, "RESULTADO SIN REDUCIR:", 520, inferior + 22, 9, "#6F6677", True, True)
    _pdf_fila_digitos(comandos, _pdf_digitos_numero(total), 700, inferior + 14, 22, 6)


def _pdf_panel_terciario_fluido(comandos, resultado, superior, altura):
    panel_x = 36
    panel_ancho = 770
    inferior = superior - altura
    valores = valores_secundarios_colores(resultado)
    visibles = valores[:16]
    total = sum(valores)

    _pdf_rect(comandos, panel_x, inferior, panel_ancho, altura, "#FFFEFC", "#171717", 1.4)
    _pdf_texto(comandos, "ANÁLISIS TERCIARIO", 421, superior - 22, 12, "#17131D", True, True)
    _pdf_texto(comandos, "SUMA DE RESULTADOS EN 1 DÍGITO:", 421, superior - 48, 10, "#17131D", True, True)
    _pdf_fila_suma(comandos, visibles, 421, superior - 78, 19, panel_ancho - 72)
    if len(valores) > len(visibles):
        _pdf_texto(comandos, f"+ {len(valores) - len(visibles)} valores más incluidos en el total", 230, inferior + 22, 8, "#6F6677", False, True)
    _pdf_texto(comandos, "RESULTADO SIN REDUCIR:", 520, inferior + 22, 9, "#6F6677", True, True)
    _pdf_fila_digitos(comandos, _pdf_digitos_numero(total), 700, inferior + 14, 22, 6)


def _pdf_paginas_resumen(resultado, titulo):
    """Compone el resumen en flujo; nunca recorta texto ni superpone paneles."""
    paginas = []
    comandos = _pdf_pagina_base_pc(titulo)
    cursor = 510

    def nueva_pagina():
        nonlocal comandos, cursor
        paginas.append(comandos)
        comandos = _pdf_pagina_base_pc(titulo)
        cursor = 510

    lineas = _pdf_lineas_texto_coloreado(resultado, 748, 10)
    indice = 0
    while indice < len(lineas):
        max_lineas = max(1, int((cursor - 58) // 13))
        bloque = lineas[indice:indice + max_lineas]
        altura = max(38, 24 + len(bloque) * 13)
        if altura > cursor - 42:
            nueva_pagina()
            continue
        inferior = cursor - altura
        _pdf_rect(comandos, 32, inferior, 778, altura, "#FFFEFC", "#EFD7DB")
        for posicion, linea in enumerate(bloque):
            _pdf_dibujar_linea_coloreada(
                comandos,
                linea,
                46,
                cursor - 18 - posicion * 13,
                10,
            )
        cursor = inferior - 14
        indice += len(bloque)

    valores_secundarios = valores_terciarios_colores(resultado)[:42]
    valores_terciarios = valores_secundarios_colores(resultado)[:16]
    paneles = [
        (_pdf_altura_panel_primario(resultado), _pdf_panel_primario_fluido),
        (_pdf_altura_panel_suma(valores_secundarios, 18, 698), _pdf_panel_secundario_fluido),
        (_pdf_altura_panel_suma(valores_terciarios, 19, 698, 78), _pdf_panel_terciario_fluido),
    ]

    for altura, dibujar in paneles:
        if altura > cursor - 42:
            nueva_pagina()
        dibujar(comandos, resultado, cursor, altura)
        cursor -= altura + 14

    paginas.append(comandos)
    return paginas


def _pdf_fila_digitos_envuelta(
    comandos,
    digitos,
    centro_x,
    y,
    tamano=28,
    espacio=8,
    max_ancho=360,
):
    digitos = list(digitos or [0])
    por_fila = max(1, int((max_ancho + espacio) // (tamano + espacio)))
    for inicio in range(0, len(digitos), por_fila):
        _pdf_fila_digitos(
            comandos,
            digitos[inicio:inicio + por_fila],
            centro_x,
            y,
            tamano,
            espacio,
        )
        y -= tamano + 10
    return y


def _pdf_encabezado_celular(comandos, titulo, seccion):
    _pdf_texto(comandos, "CÓDIGO ESCONDIDO 19", 210, 712, 16, "#17131D", True, True)
    _pdf_texto(comandos, seccion, 210, 688, 11, "#9A4550", True, True)
    lineas = _pdf_wrap(titulo or "Análisis de colores", 50)[:2]
    for indice, linea in enumerate(lineas):
        _pdf_texto(comandos, linea, 210, 668 - indice * 13, 9, "#6F6677", False, True)


def _pdf_paginas_texto_celular(resultado, titulo):
    lineas = _pdf_lineas_texto_coloreado(resultado, 350, 9)
    paginas = []
    fondo = b"0.988 0.980 1.000 rg 0 0 420 744 re f"
    por_pagina = 36
    for inicio in range(0, len(lineas), por_pagina):
        comandos = [fondo]
        _pdf_encabezado_celular(comandos, titulo, "TEXTO ANALIZADO")
        bloque = lineas[inicio:inicio + por_pagina]
        altura = 28 + len(bloque) * 14
        superior = 632
        _pdf_rect(comandos, 20, superior - altura, 380, altura, "#FFFEFC", "#EFD7DB")
        for indice, linea in enumerate(bloque):
            _pdf_dibujar_linea_coloreada(
                comandos,
                linea,
                32,
                superior - 20 - indice * 14,
                9,
            )
        paginas.append(comandos)
    return paginas


def _pdf_paginas_resumen_celular(resultado, titulo):
    paginas = []
    fondo = b"0.988 0.980 1.000 rg 0 0 420 744 re f"
    lineas_texto = _pdf_lineas_texto_coloreado(resultado, 350, 9)
    texto_en_paginas = len(lineas_texto) > 3
    if texto_en_paginas:
        paginas.extend(_pdf_paginas_texto_celular(resultado, titulo))
    total = resultado.get("total_codigo", 0)
    pasos = resultado.get("pasos_reduccion", [])
    final = resultado.get("resultado_final", 0)
    final_hex = resultado.get("hex_final", "#FFFFFF")

    comandos = [fondo]
    _pdf_encabezado_celular(comandos, titulo, "ANÁLISIS PRIMARIO")
    _pdf_rect(comandos, 20, 580, 380, 62, "#FFFEFC", "#EFD7DB")
    lineas_primario = ["Texto completo en las páginas anteriores."] if texto_en_paginas else lineas_texto
    for indice, linea in enumerate(lineas_primario[:3]):
        if texto_en_paginas:
            _pdf_texto(
                comandos,
                str(linea),
                32,
                616 - indice * 14,
                9,
                "#17131D",
                indice == 0,
            )
        else:
            _pdf_dibujar_linea_coloreada(
                comandos,
                linea,
                32,
                616 - indice * 14,
                9,
            )

    _pdf_texto(comandos, "TOTAL DE CÓDIGOS", 210, 550, 10, "#17131D", True, True)
    y = _pdf_fila_digitos_envuelta(
        comandos,
        _pdf_digitos_numero(total),
        210,
        502,
        30,
        10,
        350,
    )
    _pdf_texto(comandos, "PROCESO DE REDUCCIÓN", 210, y - 2, 10, "#6F6677", True, True)
    y -= 44
    if len(pasos) <= 1:
        y = _pdf_fila_digitos_envuelta(
            comandos,
            _pdf_digitos_numero(total),
            210,
            y,
            25,
            8,
            350,
        )
    else:
        for indice in range(len(pasos) - 1):
            y = _pdf_fila_suma(
                comandos,
                _pdf_digitos_numero(pasos[indice]),
                210,
                y,
                24,
                350,
                pasos[indice + 1],
            ) - 38

    resultado_y = max(62, min(150, y - 76))
    _pdf_texto(comandos, "RESULTADO FINAL", 210, resultado_y + 78, 10, "#6F6677", True, True)
    _pdf_rect(comandos, 165, resultado_y, 90, 62, final_hex, final_hex, 1.4)
    _pdf_texto(
        comandos,
        str(final),
        210,
        resultado_y + 20,
        28,
        _color_texto_para(final_hex),
        True,
        True,
    )
    paginas.append(comandos)

    valores = valores_secundarios_colores(resultado)
    total_secundario = sum(valores)
    comandos = [fondo]
    _pdf_encabezado_celular(comandos, titulo, "ANÁLISIS TERCIARIO")
    _pdf_rect(comandos, 20, 72, 380, 560, "#FFFEFC", "#171717", 1.2)
    _pdf_texto(comandos, "SUMA DE RESULTADOS EN 1 DÍGITO", 210, 598, 10, "#17131D", True, True)
    visibles = valores[:48]
    y = _pdf_fila_suma(comandos, visibles, 210, 548, 22, 344)
    if len(valores) > len(visibles):
        _pdf_texto(
            comandos,
            f"+ {len(valores) - len(visibles)} valores incluidos en el total",
            210,
            max(160, y - 22),
            8,
            "#6F6677",
            False,
            True,
        )
    _pdf_texto(comandos, "RESULTADO SIN REDUCIR", 210, 132, 10, "#6F6677", True, True)
    _pdf_fila_digitos_envuelta(
        comandos,
        _pdf_digitos_numero(total_secundario),
        210,
        86,
        28,
        8,
        340,
    )
    paginas.append(comandos)

    valores_terciarios = valores_terciarios_colores(resultado)
    total_terciario = sum(valores_terciarios)
    comandos = [fondo]
    _pdf_encabezado_celular(comandos, titulo, "ANÁLISIS SECUNDARIO")
    _pdf_rect(comandos, 20, 72, 380, 560, "#FFFEFC", "#171717", 1.2)
    _pdf_texto(comandos, "SUMA DE TODOS LOS NÚMEROS", 210, 598, 10, "#17131D", True, True)
    _pdf_texto(comandos, "DEL ANÁLISIS PRIMARIO", 210, 582, 9, "#6F6677", True, True)
    visibles = valores_terciarios[:48]
    y = _pdf_fila_suma(comandos, visibles, 210, 532, 22, 344)
    if len(valores_terciarios) > len(visibles):
        _pdf_texto(
            comandos,
            f"+ {len(valores_terciarios) - len(visibles)} valores incluidos",
            210,
            max(160, y - 22),
            8,
            "#6F6677",
            False,
            True,
        )
    _pdf_texto(comandos, "RESULTADO SIN REDUCIR", 210, 132, 10, "#6F6677", True, True)
    _pdf_fila_digitos_envuelta(
        comandos,
        _pdf_digitos_numero(total_terciario),
        210,
        86,
        28,
        8,
        340,
    )
    paginas.append(comandos)
    cantidad_texto = len(paginas) - 3
    resumen = paginas[cantidad_texto:]
    return paginas[:cantidad_texto] + [resumen[0], resumen[2], resumen[1]]


def _pdf_guardar(paginas, archivo, ancho=842, alto=595):
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        None,
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
    ]
    paginas_ids = []
    for comandos in paginas:
        stream = b"\n".join(comandos)
        pagina_id = len(objetos) + 1
        contenido_id = pagina_id + 1
        paginas_ids.append(pagina_id)
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {ancho} {alto}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {contenido_id} 0 R >>".encode("ascii")
        )
        objetos.append(b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream")

    objetos[1] = ("<< /Type /Pages /Kids [" + " ".join(f"{identificador} 0 R" for identificador in paginas_ids) + f"] /Count {len(paginas_ids)} >>").encode("ascii")
    salida = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for indice, objeto in enumerate(objetos, start=1):
        offsets.append(len(salida))
        salida.extend(f"{indice} 0 obj\n".encode("ascii"))
        salida.extend(objeto)
        salida.extend(b"\nendobj\n")
    inicio_xref = len(salida)
    salida.extend(f"xref\n0 {len(objetos) + 1}\n".encode("ascii"))
    salida.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        salida.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    salida.extend(f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF".encode("ascii"))

    with open(archivo, "wb") as destino:
        destino.write(salida)
    return archivo


def resumen_colores_informe(resultado):
    """Cuenta apariciones de colores, sin multiplicarlas por su valor."""
    def contar(valores):
        return Counter(int(d) for valor in valores for d in str(abs(int(valor))))

    primario = valores_terciarios_colores(resultado)
    reducidos = valores_secundarios_colores(resultado)
    etapas = {
        "Texto": Counter(reducidos),
        "Primario": Counter(primario),
        "Secundario": contar(primario + [sum(primario)]),
        "Terciario": contar(reducidos + [sum(reducidos)]),
    }
    etapas["Total"] = sum(etapas.values(), Counter())
    return etapas


def _pdf_resumen_colores(resultado, titulo, formato):
    movil = formato == "celular"
    ancho, alto = (420, 744) if movil else (842, 595)
    comandos = []
    _pdf_rect(comandos, 0, 0, ancho, alto, "#FCFAFF", "#FCFAFF")
    _pdf_texto(comandos, "RESUMEN DE COLORES", ancho / 2, alto - 40, 16, "#17131D", True, True)
    for i, linea in enumerate(_pdf_wrap(titulo, 52 if movil else 100)[:2]):
        _pdf_texto(comandos, linea, ancho / 2, alto - 64 - 14 * i, 10, "#6F6677", False, True)
    texto = resultado.get("texto_original", resultado.get("texto_limpio", ""))
    palabras = resultado.get("cantidad_palabras", len(re.findall(r"[^\W\d_]+", texto)))
    letras = resultado.get("cantidad_letras", contar_letras_informe(texto, resultado.get("diccionario_valores")))
    _pdf_texto(comandos, f"Palabras: {palabras}    Letras: {letras}", ancho / 2, alto - 112, 12, "#17131D", True, True)
    resumen = resumen_colores_informe(resultado)
    x_nombre = 28 if movil else 68
    columnas = [148, 200, 252, 304, 366] if movil else [280, 390, 500, 610, 735]
    y = alto - 157
    _pdf_texto(comandos, "Color", x_nombre, y, 10, "#17131D", True)
    for nombre, x in zip(("Texto", "Prim.", "Sec.", "Terc.", "Total"), columnas):
        _pdf_texto(comandos, nombre, x, y, 10, "#17131D", True, True)
    for digito, color in DIGITO_COLORES.items():
        y -= 24
        _pdf_rect(comandos, x_nombre, y - 2, 11, 11, color["hex"], "#777777")
        _pdf_texto(comandos, color["nombre"], x_nombre + 17, y, 8 if movil else 10, "#17131D")
        for valores, x in zip(resumen.values(), columnas):
            _pdf_texto(comandos, str(valores[digito]), x, y, 10, "#17131D", False, True)
    y -= 30
    _pdf_texto(comandos, "TOTAL", x_nombre, y, 10, "#17131D", True)
    for valores, x in zip(resumen.values(), columnas):
        _pdf_texto(comandos, str(sum(valores.values())), x, y, 10, "#17131D", True, True)
    y -= 32
    final = resultado.get("resultado_final", 0)
    secundario = sum(valores_terciarios_colores(resultado))
    terciario = sum(valores_secundarios_colores(resultado))
    _pdf_texto(comandos, f"Suma de Resultados: {final} + {secundario} + {terciario} = {final + secundario + terciario}", ancho / 2, y, 11, "#17131D", True, True)
    for i, linea in enumerate(_pdf_wrap(
        "Texto: un color por carácter analizado. Primario, secundario y terciario: "
        "colores de los dígitos de las operaciones y sus resultados completos. "
        "Total: suma de las cuatro columnas. Las letras se cuentan sin valores según el diccionario; CH/LL cuentan como una cuando están incluidas.",
        64 if movil else 120,
    )):
        _pdf_texto(comandos, linea, x_nombre, y - 26 - 12 * i, 8, "#6F6677")
    return comandos


def exportar_pdf_colores(resultado, titulo=None, archivo=None, formato="pc", resultados=None):
    titulo = str(titulo or (resultado or {}).get("texto_limpio") or "Análisis de colores").strip()
    formato = str(formato or "pc").strip().lower()
    if formato not in {"pc", "celular"}:
        raise ValueError("El formato del PDF debe ser 'pc' o 'celular'.")
    if archivo is None:
        archivo = ruta_exportacion(
            f"analisis_colores_{_slug_colores(titulo)}_{formato}_{int(time.time() * 1000)}.pdf"
        )
    Path(archivo).parent.mkdir(parents=True, exist_ok=True)
    paginas = []
    for item in resultados if resultados is not None else [resultado or {}]:
        nombre = item.get("diccionario_nombre")
        titulo_item = nombre or titulo
        if formato == "celular":
            paginas.extend(_pdf_paginas_resumen_celular(item, titulo_item))
        else:
            paginas.extend(_pdf_paginas_resumen(item, titulo_item))
        paginas.append(_pdf_resumen_colores(item, titulo_item, formato))
    ancho, alto = (420, 744) if formato == "celular" else (842, 595)
    return _pdf_guardar(paginas or [[b"BT ET"]], archivo, ancho, alto)


def calcular_mezcla(conteo):
    colores_presentes = [
        color
        for color in COLORES.values()
        if conteo.get(color["nombre"], 0) > 0
    ]
    total = len(colores_presentes)

    if total == 0:
        return {
            "nombre": "Sin datos",
            "hex": "#FFFFFF",
            "colores_usados": [],
            "metodo": "Sin repetir colores",
        }

    r = 0
    g = 0
    b = 0

    for color in colores_presentes:
        hex_color = color["hex"].lstrip("#")
        r += int(hex_color[0:2], 16)
        g += int(hex_color[2:4], 16)
        b += int(hex_color[4:6], 16)

    promedio = (
        round(r / total),
        round(g / total),
        round(b / total),
    )

    nombre = color_base_mezcla(promedio)
    hex_promedio = "#{:02X}{:02X}{:02X}".format(*promedio)

    return {
        "nombre": nombre,
        "hex": hex_color_puro(nombre, hex_promedio),
        "hex_calculado": hex_promedio,
        "colores_usados": [
            color["nombre"]
            for color in colores_presentes
        ],
        "metodo": "Sin repetir colores",
    }


def color_base_mezcla(rgb):
    r, g, b = rgb
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    hue = h * 360

    if v < 0.16:
        return "NEGRO"

    if s < 0.12:
        if v > 0.86:
            return "BLANCO"
        if v < 0.36:
            return "GRIS"
        return "GRIS"

    if 8 <= hue < 68 and v < 0.72:
        if g > r * 1.05:
            return "MARRON VERDOSO"
        else:
            return "MARRON"
    elif 68 <= hue < 95 and v < 0.66 and r > b * 1.35:
        return "MARRON VERDOSO"
    elif hue < 16 or hue >= 344:
        return "ROJO"
    elif hue < 42:
        return "NARANJA"
    elif hue < 68:
        return "AMARILLO"
    elif hue < 166:
        return "VERDE"
    elif hue < 246:
        return "AZUL"
    elif hue < 326:
        return "PURPURA"
    else:
        return "ROJO VIOLACEO"


def hex_color_puro(nombre, fallback="#FFFFFF"):
    nombre = str(nombre or "").upper().strip()

    equivalencias = {
        "MARRON VERDOSO": "MARRON",
        "ROJO VIOLACEO": "ROJO",
        "VIOLETA": "PURPURA",
        "PÚRPURA": "PURPURA",
        "NEGRO": "MARRON",
    }
    nombre = equivalencias.get(nombre, nombre)

    for color in COLORES.values():
        if color["nombre"] == nombre:
            return color["hex"]

    return fallback


def guardar_historial(resultado, archivo=None):
    archivo = archivo or ruta_datos("analisis_colores_historial.json")
    os.makedirs(os.path.dirname(archivo), exist_ok=True)

    historial = []

    if os.path.exists(archivo):
        with open(archivo, "r", encoding="utf-8") as entrada:
            historial = json.load(entrada)

    historial.insert(0, resultado)
    historial = historial[:50]

    with open(archivo, "w", encoding="utf-8") as salida:
        json.dump(historial, salida, indent=4, ensure_ascii=False)
