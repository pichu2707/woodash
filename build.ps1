# =============================================================================
# build.ps1 - Script de build de WooDash para Windows PowerShell
#
# Genera el AAB (Play Store) y el APK (pruebas manuales) firmados.
#
# PREREQUISITOS:
#   - Flutter SDK instalado y en el PATH
#   - Android Studio + Android SDK instalados
#   - uv instalado (winget install astral-sh.uv)
#   - Keystore generado (ver PUBLISHING.md paso 3)
#   - Archivo .env.signing con las contrasenas
#
# USO:
#   .\build.ps1          -> build AAB + APK
#   .\build.ps1 -aab     -> solo AAB (Play Store)
#   .\build.ps1 -apk     -> solo APK (pruebas)
#   .\build.ps1 -clean   -> limpiar cache antes de build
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
    Write-Error "No se encontro .env.signing. Crea el archivo con las contrasenas del keystore."
    exit 1
}

Get-Content $envFile | ForEach-Object {
    if ($_ -match '^([^#][^=]+)=(.+)$') {
        $name = $Matches[1].Trim()
        $value = $Matches[2].Trim()
        Set-Item -Path "Env:\$name" -Value $value
    }
}

# Verificar que las variables estan cargadas
$required = @("WOODASH_KEY_STORE_PATH", "WOODASH_KEY_STORE_PASSWORD", "WOODASH_KEY_PASSWORD", "WOODASH_KEY_ALIAS")
foreach ($var in $required) {
    if (-not (Get-Item -Path "Env:\$var" -ErrorAction SilentlyContinue)) {
        Write-Error "Variable $var no encontrada en .env.signing"
        exit 1
    }
}

# ---------------------------------------------------------------------------
# Leer version desde pyproject.toml
# ---------------------------------------------------------------------------
$version = (Get-Content pyproject.toml | Select-String '^version = "(.+)"' | Select-Object -First 1).Matches.Groups[1].Value
Write-Host "Version: $version" -ForegroundColor Cyan

# ---------------------------------------------------------------------------
# Parametros comunes del build
# ---------------------------------------------------------------------------
$commonArgs = @(
    "--project", "woodash",
    "--product", "WooDash",
    "--org", "com.woodash",
    "--bundle-id", "com.woodash.app",
    "--description", "Analitica WooCommerce en tiempo real",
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
# Build AAB - para Play Store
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
        Write-Host "Sube este archivo en Play Console -> Produccion -> Nueva version" -ForegroundColor Yellow
    } else {
        Write-Error "El build del AAB fallo con codigo $LASTEXITCODE"
    }
}

# ---------------------------------------------------------------------------
# Build APK - para pruebas manuales
#
# Estrategia de build con parche TCP:
#
# El problema: flutter build apk --release (segundo paso) pierde
# libc++_shared.so y libpythonsitepackages.so del bundle de serious_python.
# Sin libpythonsitepackages.so no hay site-packages en runtime.
#
# La solucion:
#   1. flet build apk  -> APK completo con TODAS las librerias nativas
#   2. Parchear main.dart para TCP (SELinux bloquea UDS en Android)
#   3. flutter build bundle -> compila solo Dart -> genera libapp.so con TCP
#   4. Inyectar libapp.so parcheado en el APK de flet build (ZIP update)
#   5. Re-firmar con apksigner
# ---------------------------------------------------------------------------
if ($apk) {
    Write-Host ""
    Write-Host "Construyendo APK (pruebas manuales)..." -ForegroundColor Green

    # Hacer backup del APK anterior antes de sobreescribir
    $previousApk = Join-Path $PSScriptRoot "build\apk\woodash-release.apk"
    if (Test-Path $previousApk) {
        $timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
        $backupApk = Join-Path $PSScriptRoot "build\apk\woodash-release_$timestamp.apk"
        Copy-Item $previousApk $backupApk -Force
        Write-Host "Backup del APK anterior: build\apk\woodash-release_$timestamp.apk" -ForegroundColor DarkGray
    }

    # Compilar .pyc antes del build para que flet los empaquete
    Write-Host "Compilando .pyc..." -ForegroundColor Cyan
    uv run python -m compileall -b main.py pages/ services/ i18n/

    uv run flet build apk @commonArgs --build-number 0 --module-name main --source-packages certifi

    # Verificar que flet build genero el APK base con todas las librerias
    $fletApk = Join-Path $PSScriptRoot "build\apk\woodash.apk"
    $mainDart = Join-Path $PSScriptRoot "build\flutter\lib\main.dart"

    if (-not (Test-Path $fletApk)) {
        Write-Error "No se encontro build\apk\woodash.apk - el build de flet fallo"
        exit 1
    }

    if (-not (Test-Path $mainDart)) {
        Write-Error "No se encontro build\flutter\lib\main.dart - el build de flet fallo"
        exit 1
    }

    # Paso 2: parchear main.dart para TCP
    Write-Host "Parcheando main.dart para TCP en Android..." -ForegroundColor Cyan
    uv run python patch_main_dart.py $mainDart

    if ($LASTEXITCODE -ne 0) {
        Write-Error "No se pudo parchear main.dart"
        exit 1
    }

    # Paso 3: compilar solo Dart para obtener libapp.so con TCP
    Write-Host "Compilando Dart (flutter build bundle)..." -ForegroundColor Cyan
    Push-Location (Join-Path $PSScriptRoot "build\flutter")
    flutter build bundle --release
    $bundleResult = $LASTEXITCODE
    Pop-Location

    if ($bundleResult -ne 0) {
        Write-Error "flutter build bundle fallo con codigo $bundleResult"
        exit 1
    }

    # Paso 4: inyectar libapp.so parcheado en el APK de flet build
    Write-Host "Inyectando libapp.so parcheado en el APK de flet build..." -ForegroundColor Cyan

    $outputApk = Join-Path $PSScriptRoot "build\apk\woodash-tcp.apk"
    Copy-Item $fletApk $outputApk -Force

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [System.IO.Compression.ZipFile]::Open($outputApk, 'Update')

    $injected = 0
    foreach ($arch in @("arm64-v8a", "armeabi-v7a", "x86", "x86_64")) {
        $libappSoPath = Join-Path $PSScriptRoot "build\flutter\build\app\intermediates\stripped_native_libs\release\stripReleaseDebugSymbols\out\lib\$arch\libapp.so"
        if (Test-Path $libappSoPath) {
            $entryPath = "lib/$arch/libapp.so"
            $existing = $zip.Entries | Where-Object { $_.FullName -eq $entryPath }
            if ($existing) { $existing.Delete() }
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $libappSoPath, $entryPath, [System.IO.Compression.CompressionLevel]::NoCompression) | Out-Null
            Write-Host "  OK: $entryPath" -ForegroundColor Green
            $injected++
        }
    }
    $zip.Dispose()

    if ($injected -eq 0) {
        Write-Host "AVISO: No se encontro libapp.so en la ruta esperada." -ForegroundColor Yellow
        Write-Host "Ruta buscada: build\flutter\build\app\intermediates\stripped_native_libs\release\stripReleaseDebugSymbols\out\lib\<arch>\libapp.so" -ForegroundColor Yellow
    } else {
        Write-Host "Inyectados $injected archivos libapp.so" -ForegroundColor Green
    }

    # Paso 5: re-firmar el APK con el keystore propio
    Write-Host "Firmando APK con keystore..." -ForegroundColor Cyan
    $apksigner = Get-ChildItem "C:\Users\pichu\AppData\Local\Android\Sdk\build-tools" -Filter "apksigner.bat" -Recurse -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1

    if ($apksigner) {
        $signedApk = Join-Path $PSScriptRoot "build\apk\woodash-release.apk"
        & $apksigner.FullName sign --ks $env:WOODASH_KEY_STORE_PATH --ks-pass "pass:$env:WOODASH_KEY_STORE_PASSWORD" --key-pass "pass:$env:WOODASH_KEY_PASSWORD" --ks-key-alias $env:WOODASH_KEY_ALIAS --out $signedApk $outputApk
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "APK generado: $signedApk" -ForegroundColor Green
            Write-Host "Instala con:" -ForegroundColor Yellow
            Write-Host "  adb install `"$signedApk`"" -ForegroundColor Yellow
        } else {
            Write-Error "La firma del APK fallo. Instala sin firma:"
            Write-Host "  adb install `"$outputApk`"" -ForegroundColor Yellow
        }
    } else {
        Write-Host "apksigner no encontrado. APK sin firmar: $outputApk" -ForegroundColor Yellow
        Write-Host "Instala con: adb install `"$outputApk`"" -ForegroundColor Yellow
    }
}
