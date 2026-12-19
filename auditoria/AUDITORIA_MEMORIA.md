# Auditoría de memoria

## Alcance y método

Se usó `tracemalloc` en Python 3.13.7, forzando recolección antes y después de cada operación. Los valores representan **heap Python administrado**, no RSS total, memoria nativa de Flet/Flutter, Dart heap ni VRAM. La medición de RSS mediante API del sistema no fue válida y se descartó. No se inventaron porcentajes sobre el total del proceso.

## B. Ranking detallado

| Pos. | Componente | Archivo | Memoria medida | Máximo/pico | Retenida | Causa | Impacto posible |
|---:|---|---|---:|---:|---:|---|---|
| 1 | Biblia completa | `logica/biblia.py:140`; `services/biblia_service.py:24` | +24,712 MiB | heap del proceso alcanzó 43,594 MiB durante carga | 24,712 MiB | JSON descomprimido con 31.164 strings y listas/dict | Alto: formato/índice compacto o carga por libro |
| 2 | Exportación Pizarra 900×520 | `logica/pizarra_imagen.py:159` | +12,048 MiB transitorios | 61,595 MiB vs 49,547 MiB | ~0,003 MiB | buffer/lista de píxeles Python y compresión | Alto en Android limitado |
| 3 | Índice Biblia | `logica/biblia.py:223`; `services/biblia_service.py:33` | +7,327 MiB | dentro del pico anterior de 44,282 MiB | 7,327 MiB | tupla por versículo + copia normalizada de texto | Alto: índice compacto/persistido |
| 4 | Historial Pizarra | `vistas/pizarra.py:108` | +3,267 MiB | 49,545 MiB | 3,267 MiB | 40 `deepcopy` de lienzo con 10.000 puntos | Alto al multiplicar lienzos/objetos |
| 5 | Globales numéricos Biblia | `logica/biblia.py:263-267` | importación total +1,132 MiB | 1,149 MiB | 1,132 MiB | tablas de variantes 0–999 | Medio/opcional |
| 6 | Efemérides Apophis | `logica/orbitas_apophis.py:36-54` | +1,104 MiB | estable tras carga | 1,104 MiB | todos los `float32` se descomprimen a `array('f')` | Bajo; razonable para acceso fluido |
| 7 | 10.000 posiciones benchmark | `logica/orbitas_apophis.py:68-105` | +1,073 MiB | temporal | temporal | lista creada por el benchmark | No representa la animación normal |
| 8 | Instancia `BibliaView` precalentada | `vistas/biblia.py:110-169` | +0,054 MiB | 44,695 MiB de proceso instrumentado | 0,054 MiB | estado/control inicial | Bajo antes de renderizar capítulos |
| 9 | Caché de vistas | `router.py:57,103-106` | N/D | N/D | potencialmente toda la sesión | referencias fuertes a vistas visitadas | Alto bajo navegación extensa |
| 10 | Texturas/controles gráficos | Flet/Flutter | N/D | N/D | N/D | fuera de `tracemalloc` | Requiere DevTools/Android Profiler |

## Escenarios medidos

| Escenario | Resultado |
|---|---|
| Importar lógica bíblica | 1,132 MiB retenidos; 120,823 ms con trazado |
| Cargar Biblia | 24,712 MiB retenidos; 345,503 ms con trazado |
| Construir índice | 7,327 MiB retenidos; 5.621,950 ms con trazado |
| Construir `BibliaView` después del precalentamiento | 0,054 MiB; se liberó al eliminar la única referencia |
| Cargar Efemérides Apophis | 1,104 MiB; 7,713 ms |
| Pizarra, 40 snapshots/10.000 puntos | 3,267 MiB; 3.885,462 ms |
| Render blanco 900×520 | pico transitorio aproximado 12,048 MiB; 21,871 ms |

## Retención y fugas

### Confirmado

- Las cachés de `BibliaService` retienen los datos y el índice durante toda la vida del proceso por diseño.
- El Router retiene todas las instancias creadas en `self.vistas`.
- Pizarra retiene hasta 40 estados completos **por lienzo**; al crear un lienzo reinicia historiales, pero la cantidad de lienzos no está acotada.
- El contenido de libro completo crece por capítulos a medida que se desplaza. Mantiene controles y callbacks del contenido ya leído para conservar el punto de lectura; es funcionalmente intencional, pero aumenta memoria hasta salir/recrear la vista.

### No confirmado como fuga

- El reloj de Tiempo sale del bucle cuando `router.activo != "tiempo"` y restablece `_timer_activo`.
- La órbita de Apophis invalida tareas con `_activo` y `_token` al cerrar.
- No se observaron temporizadores ilimitados basados en `threading.Timer`.
- El reproductor de sonido se reutiliza por página.

### Riesgos potenciales

- `ejecutar_demorado` crea un hilo daemon por llamada; si se invoca repetidamente con esperas largas puede acumular hilos temporalmente.
- Los diccionarios de referencias a controles de Biblia pueden retener controles ya no visibles si no se limpian en todos los cambios de modo/libro.
- Los diálogos anidados pueden permanecer en `page.overlay`; la inspección de accesibilidad mostró el modal anterior todavía expuesto al abrir la órbita.

## RAM, VRAM y otros dominios

| Dominio | Estado |
|---|---|
| Heap Python | Medido parcialmente con `tracemalloc` |
| RSS/RAM total | No disponible con fiabilidad en esta sesión |
| Heap Dart/Flutter | No medido |
| Memoria nativa | No medida |
| VRAM/texturas | No medida |
| Stack | Sin indicios de recursión descontrolada; no medido |
| Caché | Biblia, índice y vistas analizados estáticamente |
| Almacenamiento persistente | Inventariado en `AUDITORIA_RECURSOS.md` |

## Próximas mediciones requeridas

1. Android Studio Memory Profiler en APK release, con dispositivo de 2–4 GiB.
2. Flutter DevTools para heap Dart, raster cache y jank.
3. Windows Performance Recorder/Analyzer o Process Explorer para private bytes y GPU memory.
4. Secuencia automatizada: inicio, reposo, cada módulo, uso intensivo, 10 ciclos abrir/cerrar, 30 minutos, fondo/regreso y cierre.
5. Tomar snapshot después de `gc.collect()` y tras 30 s de inactividad para distinguir caché de fuga.

