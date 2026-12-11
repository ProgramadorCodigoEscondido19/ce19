"""Lectura compacta de efemerides y tramo final hipotetico de Apophis."""

from __future__ import annotations

import array
from datetime import date, datetime, timedelta
import gzip
import math
from pathlib import Path
import struct
import sys

from core.rutas import ruta_recurso


NOMBRES = (
    "mercurio",
    "venus",
    "tierra",
    "marte",
    "jupiter",
    "saturno",
    "urano",
    "neptuno",
    "pluton",
    "apophis",
)
FECHA_DESCUBRIMIENTO = date(2004, 6, 19)
FECHA_IMPACTO = date(2029, 4, 13)
TRAMO_HIPOTETICO_DIAS = 30
UNIDAD_ASTRONOMICA_KM = 149_597_870.7
ARCHIVO_ORBITAS = Path(ruta_recurso("logica/recursos/apophis_orbitas.bin.gz"))


class EfemeridesApophis:
    def __init__(self, archivo: Path | None = None):
        ruta = archivo or ARCHIVO_ORBITAS
        with gzip.open(ruta, "rb") as entrada:
            cabecera = entrada.read(struct.calcsize("<4sIHB"))
            magic, ordinal, cantidad_dias, cantidad_cuerpos = struct.unpack("<4sIHB", cabecera)
            bruto = entrada.read()
        if magic != b"APO3" or cantidad_cuerpos != len(NOMBRES):
            raise ValueError("El recurso orbital de Apophis no es compatible")
        valores = array.array("f")
        valores.frombytes(bruto)
        if sys.byteorder != "little":
            valores.byteswap()
        esperado = cantidad_dias * cantidad_cuerpos * 3
        if len(valores) != esperado:
            raise ValueError("El recurso orbital de Apophis esta incompleto")
        self.inicio = date.fromordinal(ordinal)
        self.cantidad_dias = cantidad_dias
        self.fin = self.inicio + timedelta(days=cantidad_dias - 1)
        self._valores = valores
        self._indices = {nombre: indice for indice, nombre in enumerate(NOMBRES)}

    def limitar_indice(self, indice: int | float) -> float:
        return max(0.0, min(float(self.cantidad_dias - 1), float(indice)))

    def indice_fecha(self, valor: date | datetime) -> int:
        if isinstance(valor, datetime):
            valor = valor.date()
        return int(self.limitar_indice((valor - self.inicio).days))

    def fecha_indice(self, indice: int | float) -> date:
        return self.inicio + timedelta(days=int(round(self.limitar_indice(indice))))

    def posicion_3d(self, nombre: str, indice: int | float) -> tuple[float, float, float]:
        indice = self.limitar_indice(indice)
        inferior = int(indice)
        superior = min(inferior + 1, self.cantidad_dias - 1)
        fraccion = indice - inferior
        cuerpo = self._indices[nombre]
        base_a = (inferior * len(NOMBRES) + cuerpo) * 3
        base_b = (superior * len(NOMBRES) + cuerpo) * 3
        componentes = tuple(
            float(
                self._valores[base_a + eje]
                + (self._valores[base_b + eje] - self._valores[base_a + eje]) * fraccion
            )
            for eje in range(3)
        )
        return componentes

    def posicion(self, nombre: str, indice: int | float) -> tuple[float, float]:
        x, y, _ = self.posicion_3d(nombre, indice)
        return x, y

    def posicion_apophis_3d(
        self, indice: int | float, hipotetico: bool = True
    ) -> tuple[float, float, float]:
        real = self.posicion_3d("apophis", indice)
        if not hipotetico:
            return real
        inicio_desvio = self.cantidad_dias - 1 - TRAMO_HIPOTETICO_DIAS
        if indice <= inicio_desvio:
            return real
        t = max(0.0, min(1.0, (float(indice) - inicio_desvio) / TRAMO_HIPOTETICO_DIAS))
        t = t * t * (3.0 - 2.0 * t)
        tierra = self.posicion_3d("tierra", indice)
        return tuple(real[eje] + (tierra[eje] - real[eje]) * t for eje in range(3))

    def posicion_apophis(self, indice: int | float, hipotetico: bool = True) -> tuple[float, float]:
        x, y, _ = self.posicion_apophis_3d(indice, hipotetico=hipotetico)
        return x, y

    def distancia_tierra_apophis_km(
        self, indice: int | float, hipotetico: bool = True
    ) -> float:
        tierra = self.posicion_3d("tierra", indice)
        apophis = self.posicion_apophis_3d(indice, hipotetico=hipotetico)
        distancia_au = math.sqrt(sum((apophis[eje] - tierra[eje]) ** 2 for eje in range(3)))
        return distancia_au * UNIDAD_ASTRONOMICA_KM

