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

    # Verificar que flet build generó el APK base con todas las librerías
    $fletApk = Join-Path $PSScriptRoot "build\apk\woodash.apk"
    $mainDart = Join-Path $PSScriptRoot "build\flutter\lib\main.dart"

    if (-not (Test-Path $fletApk)) {
        Write-Error "No se encontró build\apk\woodash.apk - el build de flet falló"
        exit 1
    }

    if (-not (Test-Path $mainDart)) {
        Write-Error "No se encontró build\flutter\lib\main.dart - el build de flet falló"
        exit 1
    }

    # ---------------------------------------------------------------------------
    # Estrategia: parchear main.dart + reconstruir SOLO libapp.so + inyectar en
    # el APK de flet build (que conserva todas las librerías nativas correctas).
    #
    # El segundo `flutter build apk --release` completo pierde libc++_shared.so y
    # libpythonsitepackages.so del bundle de serious_python, dejando la app sin
    # site-packages en runtime → certifi/requests no encontrados.
    #
    # En su lugar: flutter build bundle (solo Dart) → extrae libapp.so → lo
    # inyecta en el APK de flet build → re-firma con el keystore propio.
    # ---------------------------------------------------------------------------

    Write-Host "Parcheando main.dart para TCP en Android..." -ForegroundColor Cyan
    uv run python patch_main_dart.py $mainDart

    if ($LASTEXITCODE -ne 0) {
        Write-Error "No se pudo parchear main.dart"
        exit 1
    }

    Write-Host "Compilando Dart (flutter build bundle)..." -ForegroundColor Cyan
    Push-Location (Join-Path $PSScriptRoot "build\flutter")
    flutter build bundle --release
    $bundleResult = $LASTEXITCODE
    Pop-Location

    if ($bundleResult -ne 0) {
        Write-Error "flutter build bundle falló con código $bundleResult"
        exit 1
    }

    # Extraer libapp.so compilado con TCP del bundle
    $libappSrc = Join-Path $PSScriptRoot "build\flutter\build\flutter_assets\..\app\intermediates\flutter\release\flutter-x86_64-release.so"
    # La ruta real de libapp.so tras flutter build bundle:
    $flutterBuildDir = Join-Path $PSScriptRoot "build\flutter\build\app\intermediates\stripped_native_libs\release\stripReleaseDebugSymbols"

    # Buscar libapp.so generado
    $libappFiles = Get-ChildItem -Recurse (Join-Path $PSScriptRoot "build\flutter\build") -Filter "libapp.so" -ErrorAction SilentlyContinue
    if (-not $libappFiles) {
        Write-Host "No se encontró libapp.so — usando APK de flet build directamente con parche ZIP" -ForegroundColor Yellow
    }

    # Copiar APK de flet build y reemplazar main.dart no es posible en APK (es binario).
    # El parche TCP ya está en el main.dart que compiló flutter build bundle en libapp.so.
    # Reemplazar libapp.so en el APK de flet build usando PowerShell + ZIP API:
    Write-Host "Inyectando libapp.so parcheado en el APK de flet build..." -ForegroundColor Cyan

    $outputApk = Join-Path $PSScriptRoot "build\apk\woodash-tcp.apk"
    Copy-Item $fletApk $outputApk -Force

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [System.IO.Compression.ZipFile]::Open($outputApk, 'Update')

    foreach ($arch in @("arm64-v8a", "armeabi-v7a", "x86", "x86_64")) {
        $libappSoPath = Join-Path $PSScriptRoot "build\flutter\build\app\intermediates\stripped_native_libs\release\stripReleaseDebugSymbols\out\lib\$arch\libapp.so"
        if (Test-Path $libappSoPath) {
            $entryPath = "lib/$arch/libapp.so"
            # Eliminar entrada existente
            $existing = $zip.Entries | Where-Object { $_.FullName -eq $entryPath }
            if ($existing) { $existing.Delete() }
            # Añadir nueva
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $libappSoPath, $entryPath, [System.IO.Compression.CompressionLevel]::NoCompression) | Out-Null
            Write-Host "  ✓ Inyectado $entryPath" -ForegroundColor Green
        }
    }
    $zip.Dispose()

    # Re-firmar el APK con el keystore propio
    Write-Host "Firmando APK con keystore..." -ForegroundColor Cyan
    $apksigner = Get-ChildItem "$env:ANDROID_HOME\build-tools" -Filter "apksigner.bat" -Recurse | Sort-Object FullName -Descending | Select-Object -First 1
    if (-not $apksigner) {
        $apksigner = Get-ChildItem "C:\Users\pichu\AppData\Local\Android\Sdk\build-tools" -Filter "apksigner.bat" -Recurse | Sort-Object FullName -Descending | Select-Object -First 1
    }

    if ($apksigner) {
        $signedApk = Join-Path $PSScriptRoot "build\apk\woodash-release.apk"
        & $apksigner.FullName sign --ks $env:WOODASH_KEY_STORE_PATH --ks-pass "pass:$env:WOODASH_KEY_STORE_PASSWORD" --key-pass "pass:$env:WOODASH_KEY_PASSWORD" --ks-key-alias $env:WOODASH_KEY_ALIAS --out $signedApk $outputApk
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "APK generado: $signedApk" -ForegroundColor Green
            Write-Host "Instálalo en el móvil con:" -ForegroundColor Yellow
            Write-Host "  adb install `"$signedApk`"" -ForegroundColor Yellow
        } else {
            Write-Error "La firma del APK falló. Prueba instalar sin firma: adb install `"$outputApk`""
        }
    } else {
        Write-Host "apksigner no encontrado — APK sin firmar: $outputApk" -ForegroundColor Yellow
        Write-Host "Instálalo con: adb install `"$outputApk`"" -ForegroundColor Yellow
    }
}
