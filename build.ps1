# =============================================================================
# build.ps1 — Script de build de WooDash para Windows PowerShell
#
# Genera el AAB (Play Store) y el APK (pruebas manuales) firmados.
#
# PREREQUISITOS:
#   - Flutter SDK instalado y en el PATH
#   - Android Studio + Android SDK instalados
#   - uv instalado (winget install astral-sh.uv)
#   - Keystore generado (ver PUBLISHING.md paso 3)
#   - Archivo .env.signing con las contraseñas
#
# USO:
#   .\build.ps1          → build AAB + APK
#   .\build.ps1 -aab     → solo AAB (Play Store)
#   .\build.ps1 -apk     → solo APK (pruebas)
#   .\build.ps1 -clean   → limpiar caché antes de build
# =============================================================================

param(
    [switch]$aab,
    [switch]$apk,
    [switch]$clean
)

# Si no se especifica nada, hacer los dos
if (-not $aab -and -not $apk) {
    $aab = $true
    $apk = $true
}

# ---------------------------------------------------------------------------
# Cargar variables de entorno desde .env.signing
# ---------------------------------------------------------------------------
$envFile = Join-Path $PSScriptRoot ".env.signing"
if (-not (Test-Path $envFile)) {
    Write-Error "No se encontró .env.signing. Crea el archivo con las contraseñas del keystore (ver PUBLISHING.md paso 3)."
    exit 1
}

Get-Content $envFile | ForEach-Object {
    if ($_ -match '^([^#][^=]+)=(.+)$') {
        $name = $Matches[1].Trim()
        $value = $Matches[2].Trim()
        Set-Item -Path "Env:\$name" -Value $value
    }
}

# Verificar que las variables están cargadas
$required = @("WOODASH_KEY_STORE_PATH", "WOODASH_KEY_STORE_PASSWORD", "WOODASH_KEY_PASSWORD", "WOODASH_KEY_ALIAS")
foreach ($var in $required) {
    if (-not (Get-Item -Path "Env:\$var" -ErrorAction SilentlyContinue)) {
        Write-Error "Variable $var no encontrada en .env.signing"
        exit 1
    }
}

# ---------------------------------------------------------------------------
# Leer versión desde pyproject.toml
# ---------------------------------------------------------------------------
$version = (Get-Content pyproject.toml | Select-String '^version = "(.+)"' | Select-Object -First 1).Matches.Groups[1].Value
Write-Host "Versión: $version" -ForegroundColor Cyan

# ---------------------------------------------------------------------------
# Parámetros comunes del build
# ---------------------------------------------------------------------------
$commonArgs = @(
    "--project", "woodash",
    "--product", "WooDash",
    "--org", "com.woodash",
    "--bundle-id", "com.woodash.app",
    "--description", "Analítica WooCommerce en tiempo real",
    "--build-version", $version,
    "--splash-color", "#FFFFFF",
    "--android-signing-key-store", $env:WOODASH_KEY_STORE_PATH,
    "--android-signing-key-store-password", $env:WOODASH_KEY_STORE_PASSWORD,
    "--android-signing-key-password", $env:WOODASH_KEY_PASSWORD,
    "--android-signing-key-alias", $env:WOODASH_KEY_ALIAS
)

if ($clean) {
    $commonArgs += "--clear-cache"
}

# ---------------------------------------------------------------------------
# Build AAB — para Play Store
# ---------------------------------------------------------------------------
if ($aab) {
    Write-Host ""
    Write-Host "Construyendo AAB (Play Store)..." -ForegroundColor Green

    $buildNumber = Read-Host "Build number para AAB (debe ser mayor que el anterior en Play Store)"

    Push-Location $PSScriptRoot
    uv run flet build aab @commonArgs --build-number $buildNumber --module-name main
    Pop-Location

    if ($LASTEXITCODE -eq 0) {
        $aabPath = Join-Path $PSScriptRoot "build\aab\app-release.aab"
        Write-Host ""
        Write-Host "AAB generado: $aabPath" -ForegroundColor Green
        Write-Host "Sube este archivo en Play Console → Producción → Nueva versión" -ForegroundColor Yellow
    } else {
        Write-Error "El build del AAB falló con código $LASTEXITCODE"
    }
}

# ---------------------------------------------------------------------------
# Build APK — para pruebas manuales
# ---------------------------------------------------------------------------
if ($apk) {
    Write-Host ""
    Write-Host "Construyendo APK (pruebas manuales)..." -ForegroundColor Green

    # Compilar .pyc antes del build para que flet los empaquete
    Write-Host "Compilando .pyc..." -ForegroundColor Cyan
    uv run python -m compileall -b main.py pages/ services/ i18n/

    uv run flet build apk @commonArgs --build-number 0 --module-name main

    if ($LASTEXITCODE -eq 0) {
        $apkPath = Join-Path $PSScriptRoot "build\apk\app-release.apk"
        Write-Host ""
        Write-Host "APK generado: $apkPath" -ForegroundColor Green
        Write-Host "Instálalo en el móvil con: adb install `"$apkPath`"" -ForegroundColor Yellow
    } else {
        Write-Error "El build del APK falló con código $LASTEXITCODE"
    }
}
