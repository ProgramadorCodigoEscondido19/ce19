"""Genera el índice offline de palabras de Jesús para el texto RVR1960 local.

La atribución procede del corpus CC0 nolanbaxter/kjv-bible. Los versículos
interiores de cada discurso se marcan completos. En los versículos mixtos,
los límites editoriales se proyectan por posición de palabras y se ajustan a
la puntuación del texto español. El resultado almacena rangos concretos; la
aplicación nunca intenta deducir al hablante a partir de frases como
"Jesús dijo".
"""

import argparse
import gzip
import hashlib
import json
import re
import unicodedata
from pathlib import Path


LIBROS = {
    "matthew": "Mateo",
    "mark": "Marcos",
    "luke": "Lucas",
    "john": "Juan",
    "acts": "Hechos",
    "1_corinthians": "1 Corintios",
    "2_corinthians": "2 Corintios",
    "revelation": "Apocalipsis",
}
AJUSTES_RVR = {
    ("Mateo", 8, 13): (
        "Ve, y como creíste, te sea hecho. Y su criado fue sanado en aquella misma hora.",
    ),
    ("Mateo", 9, 6): (
        "Pues para que sepáis que el Hijo del Hombre tiene potestad en la tierra para perdonar pecados",
        "Levántate, toma tu cama, y vete a tu casa.",
    ),
    ("Mateo", 10, 5): (
        "Por camino de gentiles no vayáis, y en ciudad de samaritanos no entréis,",
    ),
    ("Mateo", 14, 27): ("¡Tened ánimo; yo soy, no temáis!",),
    ("Mateo", 14, 29): ("Ven.",),
    ("Mateo", 16, 17): (
        "Bienaventurado eres, Simón, hijo de Jonás, porque no te lo reveló carne ni sangre, sino mi Padre que está en los cielos.",
    ),
    ("Mateo", 19, 18): (
        "No matarás. No adulterarás. No hurtarás. No dirás falso testimonio.",
    ),
    ("Mateo", 27, 46): (
        "Elí, Elí, ¿lama sabactani?",
        "Dios mío, Dios mío, ¿por qué me has desamparado?",
    ),
    ("Mateo", 28, 20): (
        "enseñándoles que guarden todas las cosas que os he mandado; y he aquí yo estoy con vosotros todos los días, hasta el fin del mundo. Amén.",
    ),
    ("Marcos", 2, 10): (
        "Pues para que sepáis que el Hijo del Hombre tiene potestad en la tierra para perdonar pecados",
    ),
    ("Marcos", 2, 14): ("Sígueme.",),
    ("Marcos", 3, 3): ("Levántate y ponte en medio.",),
    ("Marcos", 5, 39): (
        "¿Por qué alborotáis y lloráis? La niña no está muerta, sino duerme.",
    ),
    ("Marcos", 5, 41): (
        "Talita cumi;",
        "Niña, a ti te digo, levántate.",
    ),
    ("Marcos", 7, 19): (
        "porque no entra en su corazón, sino en el vientre, y sale a la letrina?",
    ),
    ("Marcos", 7, 34): (
        "Efata, es decir: Sé abierto.",
    ),
    ("Marcos", 10, 14): (
        "Dejad a los niños venir a mí, y no se lo impidáis; porque de los tales es el reino de Dios.",
    ),
    ("Marcos", 15, 34): (
        "Eloi, Eloi, ¿lama sabactani?",
        "Dios mío, Dios mío, ¿por qué me has desamparado?",
    ),
    ("Lucas", 5, 14): (
        "ve, ",
        "muéstrate al sacerdote, y ofrece por tu purificación, según mandó Moisés, para testimonio a ellos.",
    ),
    ("Lucas", 5, 24): (
        "Pues para que sepáis que el Hijo del Hombre tiene potestad en la tierra para perdonar pecados",
        "A ti te digo: Levántate, toma tu lecho, y vete a tu casa.",
    ),
    ("Lucas", 6, 20): (
        "Bienaventurados vosotros los pobres, porque vuestro es el reino de Dios.",
    ),
    ("Lucas", 11, 2): (
        "Cuando oréis, decid: Padre nuestro que estás en los cielos, santificado sea tu nombre. Venga tu reino. Hágase tu voluntad, como en el cielo, así también en la tierra.",
    ),
    ("Lucas", 17, 37): (
        "Donde estuviere el cuerpo, allí se juntarán también las águilas.",
    ),
    ("Lucas", 18, 22): (
        "Aún te falta una cosa: vende todo lo que tienes, y dalo a los pobres, y tendrás tesoro en el cielo; y ven, sígueme.",
    ),
    ("Lucas", 19, 46): (
        "Escrito está: Mi casa es casa de oración; mas vosotros la habéis hecho cueva de ladrones.",
    ),
    ("Lucas", 22, 8): ("Id, preparadnos la pascua para que la comamos.",),
    ("Lucas", 22, 20): (
        "Esta copa es el nuevo pacto en mi sangre, que por vosotros se derrama.",
    ),
    ("Lucas", 22, 52): (
        "¿Como contra un ladrón habéis salido con espadas y palos?",
    ),
    ("Juan", 1, 38): ("¿Qué buscáis?",),
    ("Juan", 1, 42): (
        "Tú eres Simón, hijo de Jonás; tú serás llamado Cefas",
    ),
    ("Juan", 4, 53): (),
    ("Juan", 7, 37): ("Si alguno tiene sed, venga a mí y beba.",),
    ("Juan", 9, 7): ("Ve a lavarte en el estanque de Siloé",),
    ("Juan", 11, 4): (
        "Esta enfermedad no es para muerte, sino para la gloria de Dios, para que el Hijo de Dios sea glorificado por ella.",
    ),
    ("Juan", 13, 11): ("No estáis limpios todos.",),
    ("Juan", 16, 17): (),
    ("Juan", 16, 18): (),
    ("Hechos", 1, 4): (
        "la cual,",
        "oísteis de mí.",
    ),
    ("Hechos", 10, 13): ("Levántate, Pedro, mata y come.",),
    ("Hechos", 10, 15): ("Lo que Dios limpió, no lo llames tú común.",),
    ("Apocalipsis", 4, 1): (
        "Sube acá, y yo te mostraré las cosas que sucederán después de estas.",
    ),
    ("Lucas", 9, 13): ("Dadles vosotros de comer.",),
}
TOKEN = re.compile(r"\w+", re.UNICODE)


def _sin_marcas(texto):
    return texto.replace("[", "").replace("]", "").replace("{", "").replace("}", "")


def _normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _tokens(texto):
    return [(m.group(), m.start(), m.end()) for m in TOKEN.finditer(texto)]


def _offset_limpio(texto_marcado, posicion):
    return len(_sin_marcas(texto_marcado[:posicion]))


def _limites_rojos(texto_marcado):
    rangos = []
    pila = None
    for indice, caracter in enumerate(texto_marcado):
        if caracter == "{":
            pila = _offset_limpio(texto_marcado, indice)
        elif caracter == "}" and pila is not None:
            fin = _offset_limpio(texto_marcado, indice)
            rangos.append((pila, fin))
            pila = None
    return _sin_marcas(texto_marcado), rangos


def _indice_token(tokens, posicion, final=False):
    if not tokens:
        return 0
    for indice, (_texto, inicio, fin) in enumerate(tokens):
        if posicion <= inicio:
            return indice
        if inicio < posicion < fin:
            return indice + (1 if final else 0)
    return len(tokens)


def _candidatos_puntuacion(texto, inicio):
    candidatos = {0, len(texto)}
    for m in re.finditer(r"[:,;.!?]\s*|[—–-]\s*", texto):
        candidatos.add(m.end())
    return sorted(candidatos)


def _proyectar_limite(origen, destino, posicion, inicio):
    tokens_origen = _tokens(origen)
    tokens_destino = _tokens(destino)
    if posicion <= 0:
        return 0
    if posicion >= len(origen):
        return len(destino)
    indice = _indice_token(tokens_origen, posicion, final=not inicio)
    proporcion = indice / max(1, len(tokens_origen))
    destino_indice = round(proporcion * len(tokens_destino))
    if destino_indice <= 0:
        estimado = 0
    elif destino_indice >= len(tokens_destino):
        estimado = len(destino)
    else:
        estimado = tokens_destino[destino_indice][1]
    if inicio:
        margen_colon = max(15, len(destino) * 0.08)
        dos_puntos = [
            m.end()
            for m in re.finditer(r":\s*", destino)
            if abs(m.end() - estimado) <= margen_colon
        ]
        if dos_puntos:
            return min(dos_puntos, key=lambda c: abs(c - estimado))
    else:
        cierre_origen = origen[:posicion].rstrip()[-1:]
        if cierre_origen in ".!?":
            if cierre_origen in "!?":
                ordinal = origen[:posicion].count(cierre_origen)
                equivalentes = list(re.finditer(re.escape(cierre_origen), destino))
                if 0 < ordinal <= len(equivalentes):
                    return equivalentes[ordinal - 1].end()
            margen_cierre = max(25, len(destino) * 0.15)
            cierres = [
                m.end()
                for m in re.finditer(r"[.!?]\s*", destino)
                if m.group().strip() == cierre_origen
                and abs(m.end() - estimado) <= margen_cierre
            ]
            if cierres:
                return min(cierres, key=lambda c: abs(c - estimado))
    candidatos = _candidatos_puntuacion(destino, inicio)
    cercanos = [c for c in candidatos if abs(c - estimado) <= max(18, len(destino) * 0.12)]
    if cercanos:
        return min(cercanos, key=lambda c: abs(c - estimado))
    return estimado


def _cargar_rvr(ruta):
    with gzip.open(ruta, "rt", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    return {
        libro["nombre"]: libro.get("capitulos", [])
        for libro in datos.get("libros", [])
    }


def generar(origen_kjv, biblia_rvr, salida):
    libros_rvr = _cargar_rvr(biblia_rvr)
    versiculos = {}
    parciales = 0
    completos = 0
    varios = 0
    omitidos = []
    for archivo_id, nombre_rvr in LIBROS.items():
        ruta = origen_kjv / "books" / f"{archivo_id}.json"
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        for capitulo_texto, versos in datos["chapters"].items():
            capitulo = int(capitulo_texto)
            for versiculo_texto, texto_kjv_marcado in versos.items():
                versiculo = int(versiculo_texto)
                ajustes = AJUSTES_RVR.get((nombre_rvr, capitulo, versiculo))
                if "{" not in texto_kjv_marcado and ajustes is None:
                    continue
                texto_rvr = libros_rvr[nombre_rvr][capitulo - 1][versiculo - 1]
                if "{" not in texto_kjv_marcado:
                    rangos_rvr = []
                    for fragmento in ajustes:
                        inicio = texto_rvr.index(fragmento)
                        rangos_rvr.append([inicio, inicio + len(fragmento)])
                    clave = f"{_normalizar(nombre_rvr)}.{capitulo}.{versiculo}"
                    versiculos[clave] = rangos_rvr
                    parciales += 1
                    continue
                texto_kjv, rangos_kjv = _limites_rojos(texto_kjv_marcado)
                rangos_rvr = []
                for inicio, fin in rangos_kjv:
                    inicio_rvr = _proyectar_limite(texto_kjv, texto_rvr, inicio, True)
                    fin_rvr = _proyectar_limite(texto_kjv, texto_rvr, fin, False)
                    if inicio == 0:
                        inicio_rvr = 0
                    if fin == len(texto_kjv):
                        fin_rvr = len(texto_rvr)
                    if fin_rvr > inicio_rvr:
                        rangos_rvr.append([inicio_rvr, fin_rvr])
                if ajustes is not None:
                    rangos_rvr = []
                    for fragmento in ajustes:
                        inicio = texto_rvr.index(fragmento)
                        rangos_rvr.append([inicio, inicio + len(fragmento)])
                    if not ajustes:
                        continue
                if not rangos_rvr:
                    omitidos.append(f"{nombre_rvr} {capitulo}:{versiculo}")
                    continue
                clave = f"{_normalizar(nombre_rvr)}.{capitulo}.{versiculo}"
                versiculos[clave] = rangos_rvr
                if rangos_rvr == [[0, len(texto_rvr)]]:
                    completos += 1
                else:
                    parciales += 1
                if len(rangos_rvr) > 1:
                    varios += 1
    bruto = biblia_rvr.read_bytes()
    resultado = {
        "version": 1,
        "fuente_atribucion": "nolanbaxter/kjv-bible red-letter, CC0-1.0",
        "fuente_url": "https://github.com/nolanbaxter/kjv-bible",
        "metodo": "rangos editoriales proyectados y fijados sobre RVR1960 local",
        "biblia_sha256": hashlib.sha256(bruto).hexdigest(),
        "estadisticas": {
            "versiculos": len(versiculos),
            "completos": completos,
            "parciales": parciales,
            "varios_fragmentos": varios,
            "omitidos": omitidos,
        },
        "versiculos": dict(sorted(versiculos.items())),
    }
    salida.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(salida, "wt", encoding="utf-8", compresslevel=9) as archivo:
        json.dump(resultado, archivo, ensure_ascii=False, separators=(",", ":"))
    return resultado["estadisticas"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("origen_kjv", type=Path)
    parser.add_argument("--biblia", type=Path, default=Path("datos/biblia_rvr1960.json.gz"))
    parser.add_argument("--salida", type=Path, default=Path("datos/palabras_jesus.json.gz"))
    args = parser.parse_args()
    print(generar(args.origen_kjv, args.biblia, args.salida))


if __name__ == "__main__":
    main()
