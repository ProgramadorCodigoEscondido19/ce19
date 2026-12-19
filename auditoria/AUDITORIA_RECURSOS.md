# Auditoría de recursos, almacenamiento y paquetes

## E. Inventario principal

| Recurso/artefacto | Tamaño | Uso | Problema | Propuesta |
|---|---:|---|---|---|
| `datos/biblia_rvr1960.json.gz` | 2.579.075 B | Biblia runtime | Descomprime a ~24,7 MiB heap | Mantener comprimido; evaluar carga/indexado parcial |
| `assets/tarjeta_versiculo_base.png` | 2.553.984 B | Tarjetas | Duplicado exacto | Conservar una sola copia si las rutas se unifican |
| `logica/recursos/tarjeta_versiculo_base.png` | 2.553.984 B | Exportador | Duplicado SHA-256 exacto | Igual que anterior |
| `assets/referencia_colores.png` | 1.968.371 B | UI | Grande; resolución/uso no perfilados | Convertir solo tras comparar visualmente |
| `assets/fondo_cruz_numeros.png` | 1.609.237 B | UI | Grande | Evaluar WebP/PNG optimizado sin pérdida visual |
| `assets/apophis.png` | 1.431.735 B | Sin referencia Python detectada | Posible recurso de desarrollo | Confirmar referencias dinámicas y excluir si no se usa |
| `logica/recursos/apophis_orbitas.bin.gz` | 1.023.428 B | Simulación | 1,104 MiB heap, razonable | Mantener; validar precisión/versionado |
| `assets/icon.png` | 513.006 B | Paquetes | Necesario | Mantener y generar variantes en build |
| `assets/world.geojson` | 252.487 B | Herramienta generadora | No usado en runtime, aparece en APK | Excluir de release o mover a tools |
| mapas SVG | ~160–176 KB c/u | Selector inicial | Usados | Mantener; son más adecuados que PNG |
| mapas PNG | ~27–52 KB c/u | No referenciados por runtime detectado | Duplican mapas SVG | Confirmar y excluir del paquete si son solo auxiliares |
| APK existente | 105.486.830 B (100,60 MiB) | Android | Grande | Analizar APK con App Size Analyzer; no asumir que assets son la mayoría |
| Windows existente | 106.908.339 B (101,96 MiB) | Windows | Grande, incluye runtime | Medir por directorio/archivo en build limpio |
| Web `app.zip` | 7.512.023 B (7,16 MiB) | Web | Contiene datos locales y restos | Bloquear, limpiar y reconstruir |

## Hallazgo de privacidad en Web

`build/web/assets/app/app.zip` contiene, entre otros:

- `datos/historial.json`: 371 registros con texto/palabra, alfabeto, valores y resultados.
- `datos/analisis_colores_historial.json`: 16 análisis.
- `build-windows-1.10-sin-alarma.log`.
- un módulo antiguo `vistas/simulacion_apophis.py` que ya no aparece en el árbol fuente actual.

Esto demuestra que el artefacto no es una compilación limpia. La APK de 2026-12-02 fue inspeccionada por separado: su `assets/flutter_assets/app/app.zip` no contiene esos historiales ni configuraciones personales.

La configuración actual de `pyproject.toml` y el workflow de Pages ya listan exclusiones, pero una exclusión declarada no basta: hay que validar el artefacto final y eliminar salidas anteriores antes de construir.

## Contenido innecesario confirmado en APK existente

- Dos copias idénticas de la plantilla de tarjeta: ahorro comprimido potencial cercano a 2,55 MiB porque el PNG ya está comprimido.
- `assets/world.geojson` (252 KB), usado por herramientas, no por la app runtime detectada.
- módulos `tools/*.pyc` incluidos.
- PNG de mapas además de SVG.
- `assets/apophis.png` sin referencia de runtime encontrada.

No se recomienda eliminar nada hasta ejecutar un rastreo de referencias dinámicas y una prueba completa de paquetes.

## Persistencia

- No hay base de datos; se usan JSON en la carpeta de datos del usuario.
- `AppConfigService` escribe en un archivo temporal único y usa `replace`, protegido por `RLock`.
- Los tests confirman integridad bajo escrituras concurrentes y conservación ante fallo de reemplazo.
- `ruta_datos` puede copiar archivos semilla desde `datos/`; es correcto para migración inicial.
- Los logs carecen de rotación y la ruta está duplicada/inconsistente.

## Dependencias y seguridad de suministro

Versiones observadas: Flet/Flet Audio 0.85.3, Pillow 12.2.0, certifi 2026.6.17, httpx 0.28.1, requests 2.34.2 y urllib3 2.7.0. `pip check` no informó conflictos.

Flet está fijado, pero Pillow no. Se recomienda:

1. Lock reproducible por plataforma con hashes.
2. SBOM CycloneDX/SPDX por release.
3. Escaneo OSV/pip-audit en CI.
4. Revisar changelog antes de actualizar Flet: existen APIs obsoletas en uso.

La búsqueda pública de esta auditoría no encontró un advisory específico para Flet 0.85.3; esto no prueba ausencia de vulnerabilidades.

## Regla de manifest propuesta

Fallar el build si el paquete contiene patrones como:

```text
datos/historial*
datos/guardados*
datos/config*
datos/*notas*
datos/*resaltados*
logs/
*.log
tests/
tools/
auditoria/
build/
dist/
```

También conviene construir desde un checkout limpio en CI y publicar solo el artefacto producido en ese job.

