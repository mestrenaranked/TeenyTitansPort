<#
.SYNOPSIS
  Recria o ambiente de modding do Teen Titans GO Figure v1.1.10 a partir do APK + OBB.

.EXAMPLE
  .\setup.ps1 -Apk C:\caminho\Teen-Titans-GO-Figure-v1-1-10.apk -Obb C:\caminho\main.198.com.turner.ttgfigures2.obb
  .\setup.ps1 -Apk ... -Obb ... -ExportarAssets   # tambem gera o projeto Unity (~2 GB, demora)

  Resultado (tudo dentro de .\work, ignorado pelo git):
    work\jogo_completo   APK + OBB extraidos juntos (base para remontar o APK modado)
    work\codigo_dump     dump.cs, script.json, DummyDll (Il2CppDumper)
    work\projeto_unity   projeto Unity exportado (so com -ExportarAssets)
#>
param(
    [Parameter(Mandatory)] [string]$Apk,
    [Parameter(Mandatory)] [string]$Obb,
    [switch]$ExportarAssets
)
$ErrorActionPreference = 'Stop'
$root  = $PSScriptRoot
$tools = Join-Path $root 'ferramentas'
$work  = Join-Path $root 'work'
$jogo  = Join-Path $work 'jogo_completo'
$dump  = Join-Path $work 'codigo_dump'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Get-Tool($name, $url, $exe) {
    $dir = Join-Path $tools $name
    $path = Join-Path $dir $exe
    if (-not (Test-Path $path)) {
        Write-Host "Baixando $name..."
        New-Item -ItemType Directory -Force $dir | Out-Null
        $zip = Join-Path $tools "$name.zip"
        Invoke-WebRequest -UseBasicParsing $url -OutFile $zip
        tar -xf $zip -C $dir
        Remove-Item $zip
    }
    return $path
}

$il2 = Get-Tool 'Il2CppDumper' 'https://github.com/Perfare/Il2CppDumper/releases/download/v6.7.46/Il2CppDumper-win-v6.7.46.zip' 'Il2CppDumper.exe'
$cfg = Join-Path (Split-Path $il2) 'config.json'
(Get-Content $cfg -Raw) -replace '"RequireAnyKey": true', '"RequireAnyKey": false' | Set-Content $cfg -Encoding ascii

if (-not (Test-Path (Join-Path $jogo 'lib'))) {
    Write-Host 'Extraindo APK + OBB...'
    New-Item -ItemType Directory -Force $jogo | Out-Null
    tar -xf $Apk -C $jogo
    tar -xf $Obb -C $jogo
}

if (-not (Test-Path (Join-Path $dump 'dump.cs'))) {
    Write-Host 'Rodando Il2CppDumper...'
    New-Item -ItemType Directory -Force $dump | Out-Null
    & $il2 (Join-Path $jogo 'lib\arm64-v8a\libil2cpp.so') (Join-Path $jogo 'assets\bin\Data\Managed\Metadata\global-metadata.dat') $dump
}

if ($ExportarAssets) {
    $ar = Get-Tool 'AssetRipper' 'https://github.com/AssetRipper/AssetRipper/releases/download/2.0.0/AssetRipper_win_x64.zip' 'AssetRipper.GUI.Free.exe'
    $port = 51777
    $proc = Start-Process $ar -ArgumentList "--headless --port $port --log=false" -PassThru -WindowStyle Hidden
    try {
        $base = "http://127.0.0.1:$port"
        for ($i = 0; $i -lt 60; $i++) {
            try { Invoke-WebRequest -UseBasicParsing $base -TimeoutSec 2 | Out-Null; break } catch { Start-Sleep 1 }
        }
        Write-Host 'AssetRipper: carregando jogo...'
        Invoke-WebRequest -UseBasicParsing -Method Post "$base/LoadFolder" -Body @{ path = $jogo } -TimeoutSec 3600 -MaximumRedirection 0 -ErrorAction SilentlyContinue | Out-Null
        Write-Host 'AssetRipper: exportando projeto Unity (demora)...'
        Invoke-WebRequest -UseBasicParsing -Method Post "$base/Export/UnityProject" -Body @{ path = (Join-Path $work 'projeto_unity') } -TimeoutSec 7200 -MaximumRedirection 0 -ErrorAction SilentlyContinue | Out-Null
    } finally {
        Stop-Process -Id $proc.Id -ErrorAction SilentlyContinue
    }
}

Write-Host "`nPronto. Para o disassembler: python -m pip install --user capstone"
