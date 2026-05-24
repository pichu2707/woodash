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
    "--org", "com.flet",
    "--bundle-id", "com.flet.woodash",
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
# El problema: SELinux bloquea Unix Domain Sockets en Android. Flet genera
# main.dart usando UDS por defecto para Android. Necesitamos parchear a TCP.
#
# Ademas, serious_python tiene dos issues en Android:
#   a) liblog.so no se encuentra sin ANDROID_NATIVE_LIBRARY_DIR
#   b) certifi.where() crashea (importlib.resources no encuentra cacert.pem)
#
# La solucion (build en 2 fases):
#   1. flet build apk  -> APK completo con TODAS las librerias nativas
#      (libpythonsitepackages.so, app.zip con Python + site-packages)
#   2. Parchear main.dart para TCP (condiciones android -> TCP)
#   3. Parchear python.dart para liblog.so + certifi try/except + socket retry
#   4. flutter build apk --release -> recompila Dart AOT con los parches
#      Genera libapp.so actualizado en un APK nuevo
#   5. Extraer libapp.so del APK nuevo e inyectarlo en el APK base de flet
#      (que tiene libpythonsitepackages.so + app.zip correctos)
#   6. Re-firmar con apksigner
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

    # IMPORTANTE: flet build apk regenera main.dart y python.dart desde plantilla.
    # Los parches se aplican AHORA, antes del flutter build apk --release que
    # compilara el Dart AOT con los parches ya incorporados.

    # Paso 2: parchear main.dart para TCP
    Write-Host "Parcheando main.dart para TCP en Android..." -ForegroundColor Cyan
    uv run python patch_main_dart.py $mainDart

    if ($LASTEXITCODE -ne 0) {
        Write-Error "No se pudo parchear main.dart"
        exit 1
    }

    # Paso 2b: parchear python.dart para fix liblog.so en Android
    Write-Host "Parcheando python.dart para liblog.so fix..." -ForegroundColor Cyan
    $pythonDart = Join-Path $PSScriptRoot "build\flutter\lib\python.dart"
    uv run python patch_python_dart.py $pythonDart

    if ($LASTEXITCODE -ne 0) {
        Write-Error "No se pudo parchear python.dart"
        exit 1
    }

    # Paso 3: compilar Dart AOT con signing para obtener libapp.so con parches TCP
    Write-Host "Compilando Dart AOT (flutter build apk --release)..." -ForegroundColor Cyan

    # Borrar TODO el cache de build de Flutter para forzar recompilación completa
    Write-Host "  Borrando cache de build Flutter..." -ForegroundColor DarkGray
    $flutterBuildDir = Join-Path $PSScriptRoot "build\flutter\build"
    if (Test-Path $flutterBuildDir) {
        # Borrar intermediates y outputs (donde vive el libapp.so compilado)
        @("intermediates", "outputs", "generated", "tmp") | ForEach-Object {
            $dir = Join-Path $flutterBuildDir "app\$_"
            if (Test-Path $dir) {
                Remove-Item $dir -Recurse -Force -ErrorAction SilentlyContinue
                Write-Host "    Borrado: app\$_" -ForegroundColor DarkGray
            }
        }
    }
    # Borrar cache de Dart (.dill, .stamp, .d, .so en .dart_tool)
    $dartBuildDir = Join-Path $PSScriptRoot "build\flutter\.dart_tool\flutter_build"
    if (Test-Path $dartBuildDir) {
        Remove-Item $dartBuildDir -Recurse -Force -ErrorAction SilentlyContinue
        Write-Host "    Borrado: .dart_tool\flutter_build" -ForegroundColor DarkGray
    }

    # SERIOUS_PYTHON_SITE_PACKAGES — necesario para el plugin serious_python_android
    # Flet lo crea en build/site-packages/ con subcarpetas por ABI
    $env:SERIOUS_PYTHON_SITE_PACKAGES = (Join-Path $PSScriptRoot "build\site-packages")

    # build.gradle.kts usa variables FLET_ANDROID_SIGNING_* — las seteamos desde .env.signing
    $env:FLET_ANDROID_SIGNING_KEY_ALIAS    = $env:WOODASH_KEY_ALIAS
    $env:FLET_ANDROID_SIGNING_KEY_PASSWORD = $env:WOODASH_KEY_PASSWORD
    $env:FLET_ANDROID_SIGNING_KEY_STORE    = $env:WOODASH_KEY_STORE_PATH
    $env:FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD = $env:WOODASH_KEY_STORE_PASSWORD

    Push-Location (Join-Path $PSScriptRoot "build\flutter")
    flutter build apk --release --no-pub
    $bundleResult = $LASTEXITCODE
    Pop-Location

    if ($bundleResult -ne 0) {
        Write-Error "flutter build apk --release fallo con codigo $bundleResult"
        exit 1
    }

    # Paso 4: inyectar libapp.so del flutter build apk en el APK de flet build
    # El flutter build apk --release genera su propio APK con el libapp.so correcto (TCP+parches)
    # Lo extraemos de ese APK y lo inyectamos en el APK base de flet (que tiene libpythonsitepackages.so)
    Write-Host "Inyectando libapp.so parcheado en el APK de flet build..." -ForegroundColor Cyan

    $flutterBuiltApk = Join-Path $PSScriptRoot "build\flutter\build\app\outputs\flutter-apk\app-release.apk"
    $outputApk = Join-Path $PSScriptRoot "build\apk\woodash-tcp.apk"
    Copy-Item $fletApk $outputApk -Force

    Add-Type -AssemblyName System.IO.Compression.FileSystem

    # Extraer libapp.so del APK generado por flutter build apk --release
    $flutterZip = [System.IO.Compression.ZipFile]::OpenRead($flutterBuiltApk)
    $zip = [System.IO.Compression.ZipFile]::Open($outputApk, 'Update')

    $injected = 0
    foreach ($arch in @("arm64-v8a", "armeabi-v7a", "x86", "x86_64")) {
        $entryPath = "lib/$arch/libapp.so"
        $sourceEntry = $flutterZip.Entries | Where-Object { $_.FullName -eq $entryPath }
        if ($sourceEntry) {
            # Extraer a temp
            $tempFile = [System.IO.Path]::GetTempFileName()
            $stream = $sourceEntry.Open()
            $fs = [System.IO.File]::Create($tempFile)
            $stream.CopyTo($fs)
            $fs.Close()
            $stream.Close()
            # Inyectar en el APK destino
            $existing = $zip.Entries | Where-Object { $_.FullName -eq $entryPath }
            if ($existing) { $existing.Delete() }
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $tempFile, $entryPath, [System.IO.Compression.CompressionLevel]::NoCompression) | Out-Null
            Remove-Item $tempFile -Force
            Write-Host "  OK: $entryPath" -ForegroundColor Green
            $injected++
        }
    }
    $flutterZip.Dispose()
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
