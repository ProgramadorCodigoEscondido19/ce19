# Auditoría de errores y estabilidad

## D. Inventario de hallazgos

| ID | Gravedad | Categoría | Archivo/línea | Problema | Evidencia | Solución propuesta |
|---|---|---|---|---|---|---|
| AUD-001 | P0 | Privacidad/paquetizado | `build/web/assets/app/app.zip` | Incluye datos generados localmente. | 371 entradas de `historial.json`, 16 análisis y un log dentro del ZIP. | No publicar; limpiar `build`; reconstruir; inspeccionar ZIP en CI y fallar si aparecen rutas prohibidas. |
| AUD-002 | P1 | Memoria/rendimiento | `services/biblia_service.py:24-38`, `logica/biblia.py:223` | Biblia e índice retienen ~32 MiB de heap y el índice tarda segundos. | 24,712 + 7,327 MiB; 5,475 s con trazado. | Índice compacto/persistido, normalización más barata y carga bajo demanda. |
| AUD-003 | P1 | Memoria/CPU | `vistas/pizarra.py:108-112` | Cada acción conserva una copia profunda completa; 40 por lienzo y lienzos sin límite. | 3,267 MiB y 3,885 s para 40 snapshots de 10.000 puntos. | Historial de comandos/deltas y presupuesto global de bytes. |
| AUD-004 | P1 | Memoria | `logica/pizarra_imagen.py:159-469` | El rasterizador crea un buffer Python de píxeles grande antes de comprimir. | Pico transitorio +12,048 MiB incluso en imagen blanca 900×520. | Render por filas/bloques o Pillow directo; liberar buffers temprano. |
| AUD-005 | P2 | Ciclo de vida | `router.py:57, 103-106` | El Router conserva permanentemente cada vista visitada. | Diccionario `vistas`; no hay `dispose` ni descarga. | Contrato `on_dispose`; conservar solo estado mínimo de vistas pesadas. |
| AUD-006 | P2 | Rendimiento | `services/exportador_circulo_biblico.py:23,190` | Exportación nativa concentra la mayor CPU de la suite. | PNG 1,626 s promedio; PDF 4,406 s. | Dibujar por scanlines/buffers optimizados y mantener ejecución fuera del hilo UI. |
| AUD-007 | P2 | Compatibilidad | 32 usos en `vistas/`, `main.py`, `router.py` | `ft.ElevatedButton` está obsoleto y será eliminado en Flet 1.0. | `DeprecationWarning` confirmado en tests. | Migración acotada a `ft.Button`, con pruebas visuales. |
| AUD-008 | P2 | Seguridad funcional | `services/permisos_service.py:11-23,83-121` | El control de niveles es totalmente local y los niveles autorizados se guardan en claro. | Hashes y sal estáticos en cliente; lista editable en JSON/client storage. | Declararlo control de experiencia, no seguridad; si protege contenido, validar en servidor. |
| AUD-009 | P2 | Rendimiento web | `services/permisos_service.py:63-72` | PBKDF2 alternativo puro Python se ejecuta sincrónicamente. | 1,192 s por intento en escritorio; Pyodide puede ser más lento. | WebCrypto/worker, o reducir bloqueo sin debilitar el modelo. |
| AUD-010 | P2 | Diagnóstico | 98 `except Exception` | Excepciones amplias se silencian en rutas de archivos, UI y tareas. | Conteo AST; varias ramas hacen `pass`. | Capturar excepciones específicas y registrar contexto sin romper UX. |
| AUD-011 | P2 | Almacenamiento | `core/error_logger.py:8-10` vs `services/app_paths.py:22` | Dos ubicaciones incompatibles para logs; el logger central escribe en el directorio del programa. | `AppPaths.ERROR_LOG` usa datos de usuario, pero no se utiliza aquí. | Unificar en `AppPaths.ERROR_LOG` y limitar/rotar tamaño. |
| AUD-012 | P2 | Accesibilidad | `vistas/orbita_apophis.py:360-540` | El diálogo 2D visible no apareció en el árbol de accesibilidad; permaneció el diálogo anterior. | Observación UIA repetida en Windows. | Semántica para canvas/controles, foco modal y retirada del diálogo previo. |
| AUD-013 | P2 | Reproducibilidad | `pyproject.toml` | Pillow y certifi no están fijados exactamente; no hay lock/SBOM. | `pillow`, `certifi>=...`; entorno posee versiones futuras concretas. | Lock por plataforma, hashes y SBOM de cada release. |
| AUD-014 | P2 | Arquitectura | `main.py:134`, `vistas/biblia.py`, `vistas/tiempo.py`, `vistas/pizarra.py` | Funciones y clases monolíticas elevan riesgo de regresión. | `main`: 731 líneas/score 113; `BibliaView`: 5.337 líneas. | Extracciones pequeñas por responsabilidad, cubiertas por tests. |
| AUD-015 | P3 | UX/contraste | `vistas/tiempo.py:2426+` | El modal de trayectoria de Apophis deja ver demasiado el reloj/fondo. | Inspección visual 1366×768; texto y fondo compiten. | Aumentar opacidad del panel sin rediseño. |
| AUD-016 | P3 | Herramientas | entorno local | No están instalados `ruff`, `mypy`, `pytest`, `pip-audit`. | Comprobación directa. | Añadir grupo `dev`/CI, sin incluirlo en runtime. |
| AUD-017 | P3 | Cobertura | `tests/` | No hay pruebas de ciclo de vida de Router, presupuesto de memoria ni contenido final de paquetes. | 51 tests funcionales, ninguno sobre estas condiciones. | Tests de regresión específicos y umbrales reproducibles. |
| AUD-018 | P3 | Código muerto/paquete | paquetes existentes | Salidas web antiguas contienen archivos que ya no corresponden al árbol actual. | `vistas/simulacion_apophis.py` y log de compilación en ZIP web existente. | Compilación siempre limpia y manifest esperado. |
| AUD-019 | P4 | Optimización | `logica/biblia.py:263-267` | Tablas 0–999 se construyen al importar y retienen ~1,132 MiB junto con el módulo. | Perfil de importación. | Generación perezosa o tabla compacta si la medición posterior lo justifica. |
| AUD-020 | P4 | UX | navegación lateral | Iconos laterales dependen mucho de tooltip/forma visual. | Árbol de accesibilidad no mostró nombre claro para toda la navegación. | Etiquetas semánticas explícitas y prueba con lector de pantalla. |

## Comprobaciones sin errores

- Sintaxis Python: correcta.
- 51 pruebas: correctas.
- Dependencias instaladas: `pip check` correcto.
- Escritura JSON concurrente y reemplazo fallido: cubiertos por tests y correctos.
- Índices inválidos de Biblia: cubiertos por tests.
- Cierre de animación Apophis: usa `_activo` y token; no se confirmó tarea huérfana.
- No se encontraron claves API, tokens de servicios ni contraseñas en texto claro.

## Problemas confirmados, potenciales e hipótesis

- **Confirmados por prueba/medición:** AUD-001 a AUD-004, AUD-006, AUD-007, AUD-009, AUD-012, AUD-015.
- **Confirmados por análisis estático:** AUD-005, AUD-008, AUD-010, AUD-011, AUD-013, AUD-014, AUD-016 a AUD-020.
- **Potenciales:** agotamiento de memoria por muchos lienzos; retención acumulativa por vistas; lentitud PBKDF2 mayor en Pyodide.
- **Hipótesis pendientes:** que el ZIP contaminado haya sido publicado; fuga nativa/VRAM; regresión específica en Android.

