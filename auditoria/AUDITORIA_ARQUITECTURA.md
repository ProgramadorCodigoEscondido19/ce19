# Auditoría de arquitectura y diseño

## G. Diagnóstico arquitectónico

La aplicación tiene una separación inicial útil (`vistas`, `logica`, `services`, `ui`, `core`), pero varias vistas concentran estado, reglas, renderizado, diálogos, exportación y persistencia. Esto incrementa el costo de comprender y probar cambios.

## Fortalezas

- Registro central de vistas con fábricas perezosas.
- Servicios separados para Biblia, rutas, permisos, exportadores y configuración.
- Persistencia JSON atómica y protegida con `RLock`.
- Pruebas de integridad, concurrencia, calendario, CODICOLOR, audio, exportaciones y Apophis.
- APIs de ciclo de vida `on_enter`/`on_leave` ya previstas en Router.
- Lógica científica de Apophis separada del canvas visual.

## Deuda estructural cuantificada

| Elemento | Tamaño/indicador | Riesgo |
|---|---:|---|
| `BibliaView` | 5.337 líneas de clase | Cambios cruzados, retención de controles, difícil aislamiento |
| `TiempoView` | 2.691 líneas | Calendarios, reloj, gráficos y modales mezclados |
| `PizarraView` | 2.385 líneas | Modelo, comandos, render y UI unidos |
| `AnalizadorColoresView` | 1.668 líneas | Análisis, presentación, PDF y guardado unidos |
| `main()` | 731 líneas, score aproximado 113 | Arranque y selectores anidados difíciles de probar |
| `construir_intro()` | 432 líneas, score 54 | Animaciones/tareas y controles muy acoplados |
| Excepciones amplias | 98 `except Exception` | Fallos ocultos y diagnóstico inconsistente |

El score es una aproximación AST de ramas/bucles/try/comprensiones; sirve para priorizar, no como métrica absoluta de calidad.

## Acoplamiento y estado

- Las vistas reciben `page` y `router` y llaman directamente a `page.update`, almacenamiento, overlay y servicios. Esto dificulta tests sin mocks.
- Router funciona también como caché permanente de vistas. No distingue estado de dominio de árbol de controles.
- `page.on_resize` es reasignado por algunas vistas; el contrato de restauración al salir no está centralizado.
- Las capacidades de nivel están en Router, mientras la autenticación local está en `PermisosService`: separación válida, pero no es una frontera de seguridad.
- `core.error_logger` duplica la decisión de ruta que ya existe en `AppPaths`.

## SOLID/DRY/KISS/YAGNI aplicados con criterio

- **Responsabilidad única:** incumplimiento claro en las vistas gigantes y `main`; conviene extraer componentes solo donde existan tests y mediciones.
- **Abierto/cerrado:** el registro por fábricas permite añadir rutas sin importar todo; es un punto positivo.
- **Inversión de dependencias:** las vistas dependen de servicios concretos y Flet. Introducir interfaces en toda la app sería excesivo; basta inyectar persistencia/exportadores en módulos críticos.
- **DRY:** la duplicación exacta de `tarjeta_versiculo_base.png` es física; además hay múltiples patrones de diálogo/cierre y actualización defensiva.
- **KISS:** JSON local y `array('f')` son soluciones simples adecuadas.
- **YAGNI:** no se recomienda migrar a una base de datos ni reescribir la app sin evidencia.

## Arquitectura objetivo incremental

```text
Router / navegación
  ├─ Estado de sesión mínimo
  ├─ Ciclo de vida de vistas
  └─ Fábricas perezosas

Vista Flet
  ├─ Controlador de interacción
  ├─ Estado de pantalla serializable
  └─ Componentes visuales pequeños

Servicios de dominio
  ├─ Biblia / calendarios / CODICOLOR / Apophis
  ├─ Exportadores
  └─ Persistencia y rutas
```

No es necesario imponer un framework de estado. El objetivo es poder destruir controles pesados y reconstruirlos desde un estado pequeño, sin perder posición de lectura o trabajo del usuario.

## Recomendaciones concretas

1. Añadir `on_dispose()` opcional y una política Router: mantener Inicio/Ajustes, descargar vistas pesadas tras inactividad o presión de memoria.
2. Extraer de `BibliaView` búsqueda, render de lectura, resaltados y diálogos de exportación como colaboradores probables, uno por vez.
3. Representar el historial de Pizarra como comandos (`AgregarObjeto`, `Mover`, `CambiarColor`) con `undo` reversible.
4. Separar selectores de país/nivel de `main` en componentes probables y testeables.
5. Unificar todos los diálogos con un administrador que retire overlay, restaure foco y cancele tareas asociadas.
6. Centralizar logging en `AppPaths`, con rotación y niveles.
7. Añadir reglas CI: AST/sintaxis, `ruff`, tests, `pip-audit`/OSV, manifest de paquete y build release.

## Riesgo de refactor

Alto en Biblia, Tiempo y Pizarra. Debe hacerse en cambios pequeños, preservando controles de scroll, reglas de negocio y resultados. No se recomienda dividir archivos solo para reducir líneas; cada extracción debe reducir acoplamiento o habilitar una prueba/medición concreta.

