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

    # --source-packages certifi: fuerza la inclusión de certifi en el bundle Android.
    # certifi es dependencia transitiva de requests (via woocommerce) y serious_python
    # no la detecta automáticamente sin un import directo visible en el código raíz.
    uv run flet build apk @commonArgs --build-number 0 --module-name main --source-packages certifi

    # Parchear main.dart para usar TCP en Android (SELinux bloquea UDS)
    $mainDart = Join-Path $PSScriptRoot "build\flutter\lib\main.dart"
    if (Test-Path $mainDart) {
        Write-Host "Parcheando main.dart para TCP en Android..." -ForegroundColor Cyan
        uv run python patch_main_dart.py $mainDart

        if ($LASTEXITCODE -eq 0) {
            # Reconstruir APK con el main.dart parcheado (TCP para Android)
            # Solo se pasan las variables de signing — los site-packages ya
            # están empaquetados por flet build apk en el paso anterior.
            $env:FLET_ANDROID_SIGNING_KEY_STORE = $env:WOODASH_KEY_STORE_PATH
            $env:FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD = $env:WOODASH_KEY_STORE_PASSWORD
            $env:FLET_ANDROID_SIGNING_KEY_PASSWORD = $env:WOODASH_KEY_PASSWORD
            $env:FLET_ANDROID_SIGNING_KEY_ALIAS = $env:WOODASH_KEY_ALIAS
            Push-Location (Join-Path $PSScriptRoot "build\flutter")
            flutter build apk --release
            Pop-Location

            if ($LASTEXITCODE -eq 0) {
                $apkPath = Join-Path $PSScriptRoot "build\flutter\build\app\outputs\flutter-apk\app-release.apk"
                Write-Host ""
                Write-Host "APK generado: $apkPath" -ForegroundColor Green
                Write-Host "Instálalo en el móvil con: adb install `"$apkPath`"" -ForegroundColor Yellow
            } else {
                Write-Error "La reconstruccion Flutter del APK fallo con codigo $LASTEXITCODE"
            }
        } else {
            Write-Error "No se pudo parchear main.dart"
        }
    } else {
        Write-Error "No se encontro build/flutter/lib/main.dart - el build de flet fallo"
    }
}
