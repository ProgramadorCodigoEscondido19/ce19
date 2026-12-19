# Plan de optimización propuesto

No se aplicó ninguna corrección. Todas requieren autorización.

## F. Plan priorizado

| Prioridad | Acción | Beneficio esperado | Riesgo | Complejidad |
|---:|---|---|---|---|
| 1 | Poner en cuarentena la salida web y regenerar desde un directorio limpio. | Elimina riesgo de exposición de datos locales. | Bajo si se conserva copia forense. | Baja |
| 2 | Añadir verificador de contenido a APK/ZIP/web en CI. | Evita reincidencia de AUD-001. | Bajo. | Baja |
| 3 | Establecer línea base real en Windows y Android release. | Permite decidir con datos RSS/VRAM/FPS. | Ninguno. | Media |
| 4 | Rediseñar índice bíblico compacto y medir alternativas. | Reduce 7,3 MiB y varios segundos. | Búsquedas incorrectas si se altera normalización. | Media/alta |
| 5 | Sustituir snapshots de Pizarra por comandos/deltas con presupuesto global. | Memoria/CPU proporcionales al cambio, no al lienzo completo. | Deshacer/rehacer puede cambiar. | Alta |
| 6 | Renderizar exportaciones con buffers compactos/Pillow. | Reduce picos de ~12 MiB y CPU. | Diferencias visuales. | Media |
| 7 | Introducir `on_dispose` y política de caché de vistas. | Evita acumulación al navegar. | Puede perder posición si no se separa estado. | Media |
| 8 | Optimizar exportador Aro Arcoiris manteniéndolo fuera del hilo UI. | Menor tiempo y energía. | Precisión visual. | Media |
| 9 | Unificar logs y excepciones con contexto. | Diagnóstico fiable en instalaciones. | Crecimiento de logs si no se rota. | Baja |
| 10 | Migrar botones obsoletos y añadir semántica/foco modal. | Compatibilidad Flet 1.x y accesibilidad. | Regresión visual. | Media |
| 11 | Fijar dependencias y generar SBOM. | Builds reproducibles y auditables. | Actualizaciones más deliberadas. | Baja |
| 12 | Dividir clases monolíticas por responsabilidades verificables. | Mantenibilidad y pruebas más sencillas. | Alto si se hace masivamente. | Alta, incremental |

## Secuencia segura de corrección

### Fase 0 — Contención

1. No distribuir `build/web` actual.
2. Copiar únicamente los hashes y el listado de contenido como evidencia; no publicar los datos incluidos.
3. Limpiar una salida de build específica, no el repositorio ni los datos del usuario.
4. Reconstruir Web/APK/Windows y comparar el manifest contra una lista permitida.

### Fase 1 — Baseline

Condiciones mínimas:

- Windows 10/11, compilación release, dos resoluciones.
- Android de 2–4 GiB RAM y otro moderno.
- 10 aperturas/cierres por módulo, 30 minutos de navegación, segundo plano/regreso.
- Herramientas: Android Studio Profiler/Perfetto, Flutter DevTools, Process Explorer o WPR/WPA.

Registrar RSS privada, heap Python, Dart/Flutter heap, GPU/VRAM cuando esté disponible, CPU, jank, FPS, inicio y tamaño final.

### Fase 2 — Memoria

Probar tres alternativas para Biblia:

1. Índice persistido de tokens/offsets compactos.
2. Índice por libro cargado bajo demanda.
3. Mantener índice actual pero almacenar solo texto normalizado y referencias enteras compactas.

La alternativa ganadora debe conservar exactamente los resultados de la suite actual y añadir casos con acentos, números y errores admitidos.

Para Pizarra, guardar comandos reversibles o diferencias por objeto. Imponer límite por bytes, no solo 40 acciones por lienzo.

### Fase 3 — CPU y render

- Perfilar `generar_png_circulo_nativo` y evitar cálculos trigonométricos/pixel repetidos.
- Renderizar Pizarra con `PIL.ImageDraw` o filas compactas, sin lista Python de píxeles RGBA.
- Mantener `asyncio.to_thread` para exportaciones y añadir progreso/cancelación.
- Mover PBKDF2 web a WebCrypto/worker si la plataforma lo permite.

### Fase 4 — Arquitectura y compatibilidad

- Extraer selectores de país/nivel desde `main` sin cambiar comportamiento.
- Separar estado, render y diálogos de Biblia/Tiempo/Pizarra.
- Implementar `on_enter`, `on_leave`, `on_dispose` coherentes.
- Migrar APIs Flet obsoletas en lotes pequeños.

## Criterios de aceptación

- Ningún paquete contiene `historial`, `guardados`, configuraciones, notas, resaltados, logs, `tests`, `tools` o salidas anteriores salvo recursos explícitamente públicos.
- 51 tests actuales y nuevos tests de paquete/ciclo de vida correctos.
- Mismas búsquedas bíblicas y resultados matemáticos.
- Pizarra conserva 40 deshacer o una capacidad equivalente, con memoria acotada.
- Sin degradación visual significativa en Windows y Android.
- Cada mejora muestra medición antes/después bajo condiciones equivalentes.

## Plantilla de medición posterior

| Indicador | Antes | Después | Diferencia | Mejora % |
|---|---:|---:|---:|---:|
| Heap Biblia + índice | 32,039 MiB | Pendiente | Pendiente | Pendiente |
| Tiempo índice (tracemalloc) | 5,475 s | Pendiente | Pendiente | Pendiente |
| Pico render Pizarra 900×520 | +12,048 MiB | Pendiente | Pendiente | Pendiente |
| 40 snapshots/10.000 puntos | 3,267 MiB / 3,885 s | Pendiente | Pendiente | Pendiente |
| APK existente | 100,60 MiB | Pendiente | Pendiente | Pendiente |
| Windows existente | 101,96 MiB | Pendiente | Pendiente | Pendiente |

