param(
    [string]$ProyectoFlutter = "build/flutter"
)

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$flutter = Join-Path $raiz $ProyectoFlutter
$android = Join-Path $flutter "android"
$recursos = Join-Path $android "app/src/main/res/raw"

if (-not (Test-Path (Join-Path $android "gradlew.bat"))) {
    throw "Primero debe generarse el proyecto Android con Flet."
}

& (Join-Path $raiz "env/Scripts/flet-notifications-patch.exe") --project-root $flutter
New-Item -ItemType Directory -Force -Path $recursos | Out-Null
Copy-Item -LiteralPath (Join-Path $raiz "android_resources/raw/alarma_anio_2000.wav") `
    -Destination (Join-Path $recursos "alarma_anio_2000.wav") -Force

Push-Location $android
try {
    & ".\gradlew.bat" assembleRelease
    if ($LASTEXITCODE -ne 0) {
        throw "No se pudo recompilar Android con la alarma."
    }
}
finally {
    Pop-Location
}
