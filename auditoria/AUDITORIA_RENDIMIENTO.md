# Auditoría de rendimiento

## C. Ranking de procesamiento

| Pos. | Función/módulo | Archivo | Tiempo | Frecuencia | Clasificación |
|---:|---|---|---:|---|---|
| 1 | Generación PNG Aro Arcoiris | `services/exportador_circulo_biblico.py:23` | 6,502 s/4 llamadas; 1,626 s media | por exportación/modelo | Medido con `cProfile` |
| 2 | Índice de búsqueda bíblica | `logica/biblia.py:223` | 3,516 s en `cProfile`; 5,475 s con `tracemalloc` | una vez/refresco | Medido |
| 3 | PDF Aro Arcoiris | `services/exportador_circulo_biblico.py:190` | 4,406 s | exportación multipágina | Medido |
| 4 | 40 snapshots Pizarra | `vistas/pizarra.py:108` | 3,885 s | escenario intensivo | Medido con trazado |
| 5 | PBKDF2 compatible web | `services/permisos_service.py:63` | 1,192 s | cada clave, sin nativo | Medido en CPython; Pyodide pendiente |
| 6 | 100.000 distancias Apophis | `logica/orbitas_apophis.py:107` | 1,909 s | benchmark, no fotograma real | Medido |
| 7 | Carga Biblia gzip/JSON | `logica/biblia.py:140` | 0,148–0,335 s | inicio/refresco | Medido |
| 8 | 10.000 posiciones Apophis | `logica/orbitas_apophis.py:68-105` | 0,283 s | benchmark | Medido |
| 9 | PNG Pizarra blanco | `logica/pizarra_imagen.py:159` | 21,871 ms | por exportación | Medido |
| 10 | Búsqueda “Dios” | `logica/biblia.py:295-357` | 15–21 ms | por consulta | Medido |

## Análisis de complejidad

- Índice Biblia: tiempo O(V·L) y espacio O(V·L), con V versículos y L longitud de texto. Duplica cada texto en forma normalizada.
- Búsqueda Biblia: O(V·Q) por consulta, aunque evita normalizar nuevamente. No es un índice invertido; recorre todas las entradas.
- Historial Pizarra: O(H·S) espacio y tiempo acumulado, H hasta 40 por lienzo y S tamaño total del lienzo.
- Render Pizarra: O(W·H + objetos/píxeles afectados), con alto costo por representación Python de píxeles.
- Apophis: acceso/interpolación O(1) por cuerpo/fecha; memoria O(D·C), días por cuerpos. Es apropiado.
- Aro Arcoiris: rasterización aproximada O(W·H·sectores/chequeos); `cProfile` mostró millones de `hypot`, `atan2`, `abs` y comprobaciones de color.

## Bloqueo de interfaz

- La carga de Biblia se precalienta con `page.run_thread`; reduce espera visible, pero construir el índice usa CPU Python y puede competir por el GIL.
- PDF del Aro usa `asyncio.to_thread`, diseño correcto para no bloquear la UI.
- PBKDF2 web se llama desde la validación de clave; el fallback puro Python puede congelar la interfaz alrededor de un segundo o más.
- La exportación Pizarra llama al rasterizador antes de `ArchivoLocalService`; si se ejecuta desde el evento UI, puede generar pico/bloqueo perceptible con dibujos grandes.
- Tiempo actualiza solo controles cambiados, evitando `page.update()` completo en el ciclo normal.
- Apophis limita trayectoria a 90/150 muestras y anima a 20 FPS, decisiones razonables.

## Arquitectura de rendimiento positiva

- Registro perezoso de vistas: evita importar Biblia/Pizarra al arranque.
- Carga incremental del libro completo: un capítulo por lote, preservando `ListView` y posición.
- Efemérides compactas `float32` comprimidas.
- Reutilización de audio y actualización dirigida de controles.
- Escritura diferida de resaltados con versionado para agrupar cambios.

## Indicadores aún no medidos

- Tiempo real desde doble clic hasta primera pantalla utilizable.
- CPU/RAM en reposo.
- FPS, tiempo por frame, raster/UI jank y GPU.
- Consumo energético.
- Rendimiento de compilación release en Android y Windows limpios.
- Red en la app web y latencia de descarga del ZIP de 7,16 MiB.

## Baseline reproducible disponible

- Máquina: Windows, proceso CPython 64-bit, Python 3.13.7.
- Suite funcional: 51 tests, 2,936 s sin perfil.
- Suite con `cProfile`: 9,445 s, 13.654.771 llamadas.
- APK existente: 100,60 MiB, fecha 2026-12-02.
- distribución Windows existente: 101,96 MiB, fecha 2026-09-10.
- paquete web de aplicación: 7,16 MiB comprimido, fecha 2026-12-05.

