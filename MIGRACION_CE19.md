# Preparación de la migración de CE19 (29/12/2026)

Repositorio principal: https://github.com/ProgramadorCodigoEscondido19/ce19

Esta rama parte de `e6ce076` (la fuente recuperada). No contiene la fuente más reciente de la compilación 220683693, que no está publicada en el repositorio de distribución de la cuenta anterior. No fusionar ni publicar como nueva versión hasta integrar esa fuente.

## Convención
- Versión visible fija: 1.9.
- Número de compilación separado y creciente. El instalador admite `CE19_BUILD_NUMBER` para generar ambos paquetes con el mismo identificador. Elegir uno mayor que todos los ya publicados.
- Windows ZIP y Android APK: `CODIGO-ESCONDIDO-19-<plataforma>-v1.9_nc.<compilacion>.<extension>`.
- Cada plataforma conserva su manifiesto `CE19-<plataforma>-actualizacion.json`.
- El actualizador reconoce el nuevo nombre y el nombre histórico, usa el repositorio recuperado y mantiene la verificación SHA-256. Los clientes antiguos necesitan una migración manual verificada o bien un archivo compatible con su actualizador; no sobrescribir la publicación anterior.

## Antes de publicar
1. Recuperar la fuente de la compilación 220683693 y la fuente independiente de Santa Biblia; integrar los cambios sin perder funciones.
2. Verificar el identificador de paquete, firma Android, manifiestos internos y estructura Windows antes de reusar los instaladores; si contienen URL de la cuenta anterior, recompilar desde fuente.
3. Construir Windows (ZIP y, cuando exista el instalador correspondiente, EXE) y Android APK, probar arranque, actualización y preservación de los datos de usuario. Generar sumas SHA-256.
4. Crear Releases en la cuenta recuperada, publicar los archivos y comprobar las descargas. Actualizar los enlaces de web solamente cuando los nuevos paquetes estén disponibles; mantener los anteriores hasta entonces.
5. Crear y publicar Santa Biblia como repositorio independiente en la cuenta recuperada. No modificar los repositorios de la cuenta anterior.

El acceso de escritura sobre el repositorio CE19 está verificado; la creación de nuevos repositorios y Releases requiere el acceso de publicación de GitHub.
