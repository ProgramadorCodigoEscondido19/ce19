# Auditoría general de Código Escondido 19

Fecha: 2026-12-07 (America/Buenos_Aires)  
Modo: auditoría exclusivamente; no se modificó código fuente ni datos de usuario.

## A. Resumen ejecutivo

El estado funcional general es **estable con riesgos importantes de privacidad, memoria y mantenibilidad**. Los 51 tests existentes finalizaron correctamente y los 70 archivos Python fuente analizados son sintácticamente válidos. La inspección visual en Windows confirmó que Biblia, Pizarra, Tiempo y la órbita 2D de Apophis abren y se dibujan, aunque no se validó Android en un dispositivo físico.

El hallazgo prioritario es `AUD-001`: el paquete web local `build/web/assets/app/app.zip` contiene 371 registros del historial y 16 análisis de colores generados localmente. La configuración actual intenta excluirlos, por lo que la causa más probable es una salida de compilación obsoleta o una limpieza incompleta. La APK inspeccionada no contiene esos historiales. Debe impedirse la publicación o entrega de ese paquete web hasta regenerarlo desde cero y comprobar su contenido.

La Biblia es el principal consumidor confirmado del heap Python: 24,712 MiB retenidos por los datos y 7,327 MiB adicionales por el índice. Construir el índice tardó 5,475 s con `tracemalloc` y 3,516 s bajo `cProfile`. La Pizarra puede multiplicar memoria y CPU porque conserva hasta 40 copias profundas completas por lienzo. Los exportadores de Aro Arcoiris son el mayor consumo de CPU observado en la suite.

### Conteo por gravedad

| Gravedad | Cantidad | IDs |
|---|---:|---|
| P0 crítico | 1 | AUD-001 |
| P1 alto | 3 | AUD-002, AUD-003, AUD-004 |
| P2 medio | 10 | AUD-005 a AUD-014 |
| P3 bajo | 4 | AUD-015 a AUD-018 |
| P4 opcional | 2 | AUD-019, AUD-020 |

No se confirmó pérdida ni corrupción de datos. `AppConfigService` usa temporales y reemplazo atómico, y las pruebas concurrentes pasaron.

## Estado del repositorio y punto de restauración

- Commit base registrado: `7bb91175c37ee3f5be59cf09448612a7fd46ef67`.
- Rama: `codex/simulacion-apophis-2029`.
- Cambios preexistentes preservados: `instalador/crear_instalador.py`, `vistas/tiempo.py` y los archivos nuevos de Apophis enumerados por `git status`.
- No se creó commit, stash ni etiqueta porque esta fase prohíbe modificar el repositorio. El commit y el estado sucio documentados constituyen la referencia de restauración no destructiva.
- Único contenido añadido por la auditoría: esta carpeta `auditoria/`.

## Tecnologías y dependencias

- Python 3.13.7 para la auditoría local; los artefactos incluyen Python 3.12 para Flet.
- Flet 0.85.3 y `flet-audio` 0.85.3.
- Pillow 12.2.0 para imágenes y exportaciones.
- Persistencia JSON local; no hay base de datos relacional.
- Android/Windows/Web generados por Flet/Flutter.
- Dependencias declaradas: Flet, Flet Audio, certifi y Pillow.

## Evidencia ejecutada

- `unittest discover`: 51 tests, 2,936 s, todos correctos.
- AST: sintaxis correcta en los 70 archivos fuente seleccionados.
- `pip check`: sin requisitos rotos.
- `ruff`, `mypy`, `pytest`, `memory_profiler` y `psutil`: no instalados.
- `cProfile`: 13.654.771 llamadas durante la suite instrumentada; 9,445 s totales.
- `tracemalloc`: perfiles de Biblia, Apophis, vistas y Pizarra.
- Inspección de ZIP/APK: se abrió el paquete interno sin extraer ni alterar archivos.
- Inspección visual Windows: resolución de escritorio 1366×768, aplicación Flet v1.9 ya en ejecución.

## B. Ranking resumido de memoria

Los valores son heap Python retenido, salvo donde se indica pico transitorio. No equivalen a RAM total del proceso.

| Pos. | Componente | Heap/RAM medida | VRAM | Retenida | Evidencia |
|---:|---|---:|---:|---:|---|
| 1 | Datos completos de Biblia | 24,712 MiB | N/D | 24,712 MiB | `tracemalloc`, recarga limpia |
| 2 | Render PNG Pizarra 900×520 | +12,048 MiB pico | N/D | 0,003 MiB | pico 49,547→61,595 MiB |
| 3 | Índice de búsqueda bíblica | 7,327 MiB | N/D | 7,327 MiB | 31.164 versículos |
| 4 | 40 snapshots, trazo de 10.000 puntos | 3,267 MiB | N/D | 3,267 MiB | escenario sintético reproducible |
| 5 | Tablas globales de `logica.biblia` | 1,132 MiB | N/D | 1,132 MiB | importación aislada |
| 6 | Efemérides de Apophis | 1,104 MiB | N/D | 1,104 MiB | `array('f')` descomprimido |
| 7 | Lista temporal de 10.000 posiciones | 1,073 MiB | N/D | temporal | benchmark, no ruta normal confirmada |
| 8 | Construcción de `BibliaView` ya precalentada | 0,054 MiB | N/D | 0,054 MiB | constructor sin render completo |
| 9 | Caché acumulativa de vistas del Router | N/D | N/D | potencial | análisis estático: todas las vistas quedan referenciadas |
| 10 | Imágenes/texturas Flet | N/D | N/D | N/D | requiere perfil Android/Flutter |

## C. Ranking resumido de procesamiento

| Pos. | Función o módulo | CPU/GPU | Tiempo medido | Frecuencia/escenario |
|---:|---|---|---:|---|
| 1 | Generar PNG Aro Arcoiris | CPU | 6,502 s total; 1,626 s/promedio | 4 llamadas en tests |
| 2 | Construir índice bíblico | CPU | 5,475 s con `tracemalloc`; 3,516 s con `cProfile` | una vez por proceso/refresco |
| 3 | Generar PDF Aro Arcoiris | CPU | 4,406 s | una exportación multipágina |
| 4 | 40 snapshots Pizarra/10.000 puntos | CPU | 3,885 s | escenario intensivo |
| 5 | PBKDF2 compatible web puro Python | CPU | 1,192 s | cada validación si falta PBKDF2 nativo |
| 6 | 100.000 distancias Apophis | CPU | 1,909 s total | benchmark sintético |
| 7 | Cargar Biblia comprimida | CPU/E/S | 0,335 s con `tracemalloc`; 0,148 s en perfil | inicio/precalentamiento |
| 8 | 10.000 posiciones Apophis | CPU | 0,283 s | benchmark sintético |
| 9 | Render PNG Pizarra blanco 900×520 | CPU | 21,871 ms | una exportación mínima |
| 10 | Buscar “Dios” en índice | CPU | 20,938 ms | una búsqueda; resultados abundantes |

## Riesgos y prioridades

1. Bloquear y regenerar la salida web; verificar que no contenga datos locales.
2. Reducir el costo del índice bíblico y evitar que el precalentamiento compita con la interfaz.
3. Cambiar el historial de Pizarra de snapshots completos a comandos/deltas o presupuesto de memoria.
4. Optimizar exportadores por bloques y medir en Android de recursos limitados.
5. Introducir ciclo de vida/descarga de vistas pesadas y cachés.
6. Corregir compatibilidad Flet y accesibilidad antes de migrar a Flet 1.x.

## H. Limitaciones

- No hubo dispositivo Android, ADB ni perfil de producción en hardware real.
- No se midió VRAM, GPU, energía, FPS ni memoria nativa/administrada por Flutter.
- La API disponible no entregó RSS válido; por eso solo se informan asignaciones Python de `tracemalloc`.
- No se hizo prueba prolongada, segundo plano/regreso ni cierre repetido de todas las pantallas.
- La salida web remota de GitHub Pages no pudo abrirse como ZIP con la herramienta web; el riesgo P0 está confirmado en la salida local, no confirmado en el servidor remoto.
- La búsqueda pública no encontró un aviso específico de Flet 0.85.3, pero no sustituye un escaneo SBOM/OSV completo.
- Los tamaños de APK/Windows corresponden a artefactos existentes, no a una compilación limpia realizada durante esta auditoría.

