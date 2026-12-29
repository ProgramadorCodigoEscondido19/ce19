"""Generador local de QR estándar para una selección de versículos.

No sube texto a Internet y nunca recorta la selección.
"""

from dataclasses import dataclass
from io import BytesIO
from typing import Iterable, Mapping


# Capacidad máxima aproximada del QR estándar en modo byte, corrección M.
# Segno comprueba la capacidad exacta, incluida la cabecera ECI UTF-8.
MAX_BYTES_QR = 2331


class SeleccionQRDemasiadoLarga(ValueError):
    """El contenido no cabe íntegro en un QR estándar de corrección M."""


@dataclass(frozen=True)
class QRVersiculos:
    texto: str
    cantidad: int
    png: bytes

    @property
    def bytes_texto(self):
        return len(self.texto.encode("utf-8"))


def texto_versiculos_qr(versos: Iterable[Mapping[str, str]]):
    """Devuelve texto plano legible por cualquier lector, en el orden recibido."""
    bloques = []
    for verso in versos:
        referencia = verso.get("referencia")
        texto = verso.get("texto")
        if not isinstance(referencia, str) or not referencia.strip():
            raise ValueError("Hay un versículo sin referencia válida.")
        if not isinstance(texto, str) or not texto.strip():
            raise ValueError(f"No hay texto disponible para {referencia}.")
        # No normalizar ni recortar el texto original de la traducción.
        bloques.append(f"{referencia}\n{texto}")
    if not bloques:
        raise ValueError("Selecciona al menos un versículo.")
    return "\n\n".join(bloques), len(bloques)


def generar_qr_versiculos(versos: Iterable[Mapping[str, str]]) -> QRVersiculos:
    """Genera PNG negro/blanco con margen de 4 módulos y texto UTF-8."""
    texto, cantidad = texto_versiculos_qr(versos)
    cantidad_bytes = len(texto.encode("utf-8"))
    if cantidad_bytes > MAX_BYTES_QR:
        raise SeleccionQRDemasiadoLarga(
            f"El texto seleccionado ocupa {cantidad_bytes:,} bytes y no cabe "
            "completo en un solo QR. Selecciona menos versículos."
        )

    import segno

    try:
        qr = segno.make_qr(
            texto, error="M", mode="byte", encoding="utf-8",
            eci=True, boost_error=False,
        )
    except segno.DataOverflowError as error:
        raise SeleccionQRDemasiadoLarga(
            f"El texto seleccionado ocupa {cantidad_bytes:,} bytes y no cabe "
            "completo en un solo QR. Selecciona menos versículos."
        ) from error

    salida = BytesIO()
    qr.save(salida, kind="png", scale=10, border=4, dark="#000000", light="#FFFFFF")
    return QRVersiculos(texto=texto, cantidad=cantidad, png=salida.getvalue())
