$ErrorActionPreference = 'Stop'
$config = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($config64)) | ConvertFrom-Json
$mutex = [Threading.Mutex]::new($false, 'Local\CE19Actualizacion')
$bloqueado = $false
$anteriores = [Collections.Generic.List[string]]::new()
$instalados = [Collections.Generic.List[string]]::new()

try {
    $bloqueado = $mutex.WaitOne(0)
    if (-not $bloqueado) { exit 1 }
    $proceso = Get-Process -Id $config.pid -ErrorAction SilentlyContinue
    if ($null -ne $proceso) { Wait-Process -InputObject $proceso -Timeout 45 }
    [void][IO.Directory]::CreateDirectory($config.respaldo)
    foreach ($elemento in Get-ChildItem -LiteralPath $config.nuevo -Force) {
        $destino = Join-Path $config.actual $elemento.Name
        if (Test-Path -LiteralPath $destino) {
            Move-Item -LiteralPath $destino -Destination $config.respaldo
            $anteriores.Add($elemento.Name)
        }
        Move-Item -LiteralPath $elemento.FullName -Destination $config.actual
        $instalados.Add($elemento.Name)
    }
    $exe = Join-Path $config.actual $config.ejecutable
    $iniciado = Start-Process -FilePath $exe -WorkingDirectory $config.actual -PassThru
    if ($iniciado.WaitForExit(2500) -and $iniciado.ExitCode -ne 0) {
        throw 'La nueva versión no pudo iniciar.'
    }
}
catch {
    $detalle = $_.Exception.Message
    foreach ($nombre in $instalados) {
        try { Move-Item -LiteralPath (Join-Path $config.actual $nombre) -Destination $config.nuevo }
        catch { $detalle += " No se pudo retirar $nombre." }
    }
    foreach ($nombre in $anteriores) {
        try { Move-Item -LiteralPath (Join-Path $config.respaldo $nombre) -Destination $config.actual }
        catch { $detalle += " No se pudo restaurar $nombre. Respaldo: $($config.respaldo)." }
    }
    $estado = @{ error = $detalle } | ConvertTo-Json -Compress
    [IO.File]::WriteAllText($config.estado, $estado)
    $exe = Join-Path $config.actual $config.ejecutable
    if ((Test-Path -LiteralPath $exe) -and -not (Get-Process -Id $config.pid -ErrorAction SilentlyContinue)) {
        Start-Process -FilePath $exe -WorkingDirectory $config.actual
    }
}
finally {
    if ($bloqueado) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
