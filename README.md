# CODIGO ESCONDIDO 19

## Paquetes: v1.9 · Compilación 220683693

La versión web y el código fuente de esta rama corresponden a la base recuperada 1.9.1. Los instaladores de la compilación más reciente se publicaron por separado, con verificación SHA-256 y metadatos de actualización habilitados.

Los paquetes nuevos se reúnen en `Para_compartir/`. En Ajustes se puede silenciar
el añeñe del resultado 8. Tiempo y Apophis están disponibles desde el nivel 1.
Inicio actualiza su lista cuando se elimina un diccionario en Ajustes.
La página **Aro Arcoiris** representa dinámicamente cada libro bíblico con una
corona de capítulos y otra de cantidades de versículos, y permite exportarla a PNG.

### QR de versículos en la versión web

En Biblia, abre **Herramientas → QR** para elegir uno o varios versículos o pulsa **QR** en las acciones de un versículo. El código contiene el texto y las referencias, sin enlace ni envío a Internet. Si el texto no cabe en un QR, reduce la selección. La compilación nativa 220683693 publicada anteriormente aún no contiene esta función: se incorporará a los instaladores cuando se sincronice la fuente nativa más reciente.

La versión 1.9 descarta los accesos recordados de versiones anteriores. Ingresa
la clave de cada nivel y marca «Recordar acceso» solo si deseas conservarlo.
Los instaladores excluyen la configuración y los accesos del equipo de desarrollo.
## Abrir en la web

La aplicación web se abre desde:

https://programadorcodigoescondido19.github.io/ce19/

## Descargar la aplicación

[![Fecha de la última actualización web](https://programadorcodigoescondido19.github.io/ce19/actualizacion.svg)](https://programadorcodigoescondido19.github.io/ce19/descargas/)

- [Descargar para Windows o Android](https://programadorcodigoescondido19.github.io/ce19/descargas/)
- [Paquetes oficiales de la compilación 220683693](https://github.com/ProgramadorCodigoEscondido19/ce19/releases/tag/v1.9_nc.220683693)
- [Consultar todas las publicaciones de GitHub](https://github.com/ProgramadorCodigoEscondido19/ce19/releases)

En Windows, utiliza el instalador EXE o descomprime el archivo ZIP y ejecuta `CODIGO ESCONDIDO 19.exe`. En Android, instala el APK.
Desde 1.9.1, busca una compilación nueva en **Otras funciones → Actualizar app**. La compilación 220683693 comprueba actualizaciones al iniciar con Internet y presenta un aviso si existe una compilación superior; la instalación requiere confirmación.

### Publicación de nuevas compilaciones

Mantener la versión visible `1.9` e incrementar el número de compilación en los paquetes nativos. Publicar una Release estable con etiqueta `v1.9_nc.<compilacion>` y sus tres paquetes oficiales `CODIGO-ESCONDIDO-19-Android-v1.9_nc.<compilacion>.apk`, `CODIGO-ESCONDIDO-19-Windows-v1.9_nc.<compilacion>.exe` y `CODIGO-ESCONDIDO-19-Windows-v1.9_nc.<compilacion>.zip`. La [automatización de actualizaciones](.github/workflows/ce19-actualizaciones.yml) verifica las identidades, compilaciones y huellas SHA-256; publica los manifiestos y los alias para clientes antiguos, y conserva los avisos históricos que interfieran con la detección. Se ejecuta al publicar, admite invocación manual o desde el flujo de publicación, y tiene una comprobación programada cada hora. Los paquetes oficiales conservan su nombre con número de compilación. Si falla una comprobación, corregir la publicación antes de anunciarla. El código fuente de la compilación nativa 220683693 todavía no está sincronizado con esta rama; las verificaciones de publicación no sustituyen una prueba de instalación en dispositivos reales.
