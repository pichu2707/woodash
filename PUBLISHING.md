# Guía de publicación en Google Play Store — WooDash

> **Prerrequisito**: todo el proceso de build debe ejecutarse en **Windows nativo**
> (PowerShell), NO en WSL. Flutter no funciona correctamente desde WSL para builds
> de Android.

---

## Paso 1 — Instalar dependencias en Windows

### 1.1 Flutter SDK
1. Descarga el instalador: https://docs.flutter.dev/get-started/install/windows/desktop
2. Extrae en `C:\flutter`
3. Añade `C:\flutter\bin` al PATH de Windows
4. Verifica: `flutter --version`

### 1.2 Android Studio + Android SDK
1. Descarga: https://developer.android.com/studio
2. Durante la instalación marca **Android SDK**, **Android SDK Platform-Tools**
3. Abre Android Studio → SDK Manager → SDK Tools → instala:
   - Android SDK Build-Tools (versión que pida `flutter doctor`)
   - Android SDK Platform (API 33 o superior)
4. Acepta las licencias:
   ```powershell
   flutter doctor --android-licenses
   ```

### 1.3 Python + uv en Windows
```powershell
winget install astral-sh.uv
```

### 1.4 Verificar que todo está OK
```powershell
flutter doctor
```
Todos los checks deben estar en verde antes de continuar.

---

## Paso 2 — Clonar/copiar el proyecto en Windows

```powershell
# Si tienes el proyecto en WSL, cópialo a Windows nativo primero
# Por ejemplo: C:\Users\TuUsuario\Projects\woodash
cd C:\Users\TuUsuario\Projects\woodash
uv sync
```

---

## Paso 3 — Crear el Keystore de firma (solo una vez)

El keystore es el certificado que identifica tu app en Play Store.
**Guárdalo en un lugar seguro — si lo pierdes no podrás actualizar la app.**

```powershell
# Ejecutar desde la carpeta del proyecto
keytool -genkey -v `
  -keystore woodash-release.jks `
  -alias woodash `
  -keyalg RSA `
  -keysize 2048 `
  -validity 10000
```

Te pedirá:
- **Contraseña del keystore** — memorízala o guárdala en un gestor de contraseñas
- **Nombre y apellidos** — tu nombre o el de tu empresa
- **Organización** — puede quedar en blanco
- **Ciudad, Estado, País** (ES para España)

> ⚠️ **NUNCA subas `woodash-release.jks` a Git.** Ya está en `.gitignore`.

Crea el archivo `.env.signing` en la raíz del proyecto con las contraseñas:

```env
WOODASH_KEY_STORE_PASSWORD=tu_contraseña_keystore
WOODASH_KEY_PASSWORD=tu_contraseña_clave
WOODASH_KEY_ALIAS=woodash
WOODASH_KEY_STORE_PATH=woodash-release.jks
```

> ⚠️ **NUNCA subas `.env.signing` a Git.** Ya está en `.gitignore`.

---

## Paso 4 — Build del AAB (Android App Bundle)

Play Store requiere AAB, no APK. El APK es para pruebas manuales.

### 4.1 Cargar variables de entorno
```powershell
# En PowerShell
Get-Content .env.signing | ForEach-Object {
    if ($_ -match '^([^#][^=]+)=(.+)$') {
        [System.Environment]::SetEnvironmentVariable($Matches[1].Trim(), $Matches[2].Trim())
    }
}
```

### 4.2 Build del AAB para Play Store

> Usa el script `build.ps1` que lee la versión automáticamente desde `pyproject.toml`:

```powershell
.\build.ps1 -aab
```

O manualmente con la versión actualizada:

```powershell
uv run flet build aab `
  --project woodash `
  --product "WooDash" `
  --org com.woodash `
  --bundle-id com.woodash.app `
  --description "Analítica WooCommerce en tiempo real" `
  --build-version "0.8.0" `
  --build-number 3 `
  --splash-color "#FFFFFF" `
  --android-signing-key-store $env:WOODASH_KEY_STORE_PATH `
  --android-signing-key-store-password $env:WOODASH_KEY_STORE_PASSWORD `
  --android-signing-key-password $env:WOODASH_KEY_PASSWORD `
  --android-signing-key-alias $env:WOODASH_KEY_ALIAS `
  main.py
```

El AAB queda en: `build\aab\app-release.aab`

### 4.3 Build del APK para pruebas manuales

```powershell
.\build.ps1
```

O manualmente:

```powershell
uv run flet build apk `
  --project woodash `
  --product "WooDash" `
  --org com.woodash `
  --bundle-id com.woodash.app `
  --build-version "0.8.0" `
  --build-number 3 `
  --splash-color "#FFFFFF" `
  --android-signing-key-store $env:WOODASH_KEY_STORE_PATH `
  --android-signing-key-store-password $env:WOODASH_KEY_STORE_PASSWORD `
  --android-signing-key-password $env:WOODASH_KEY_PASSWORD `
  --android-signing-key-alias $env:WOODASH_KEY_ALIAS `
  main.py
```

El APK queda en: `build\apk\app-release.apk`
Instálalo en el móvil activando "Orígenes desconocidos" en Ajustes → Seguridad.

---

## Paso 5 — Crear cuenta de desarrollador en Google Play

1. Ve a https://play.google.com/console
2. Inicia sesión con tu cuenta de Google
3. Acepta el pago único de **25 USD** para la cuenta de desarrollador
4. Rellena el perfil del desarrollador (nombre, email de contacto)

---

## Paso 6 — Crear la app en Play Console

1. Play Console → **Crear aplicación**
2. Nombre: `WooDash`
3. Idioma predeterminado: Español
4. Tipo: App
5. Gratis / De pago: Gratis
6. Acepta las políticas

---

## Paso 7 — Assets de la ficha de Play Store

Necesitarás preparar estos recursos antes de poder publicar:

### Obligatorios
| Asset | Tamaño | Notas |
|---|---|---|
| **Icono de la app** | 512×512px PNG | Sin transparencia, esquinas redondeadas opcionales |
| **Captura de pantalla** | Mín. 2 por dispositivo | Al menos 2 de móvil (1080×1920 o similar) |
| **Descripción corta** | Máx. 80 caracteres | "Analítica WooCommerce en tiempo real para tu tienda" |
| **Descripción completa** | Máx. 4000 caracteres | Ver borrador más abajo |
| **Política de privacidad** | URL pública | Obligatoria aunque la app no recopile datos |

### Opcionales pero recomendados
| Asset | Tamaño | Notas |
|---|---|---|
| Gráfico de características | 1024×500px | Banner que aparece en la ficha |
| Video de presentación | YouTube URL | Máx. 30 segundos |

### Borrador de descripción corta
```
Analítica WooCommerce en tiempo real: ventas, pedidos y productos desde el móvil.
```

### Borrador de descripción completa
```
WooDash te conecta con tu tienda WooCommerce para que tengas toda la analítica
en la palma de tu mano.

CARACTERÍSTICAS PRINCIPALES:

📊 Dashboard de ventas
• KPIs en tiempo real: ventas del día, semana y mes
• Resumen de pedidos por estado (completados, pendientes, en proceso, devueltos)
• Top 5 productos más vendidos
• Última venta con detalle de cliente e importe

📦 Catálogo de productos
• Explora todo tu catálogo con filtros en cascada
• Filtra por ID exacto, producto padre o variación específica
• Filtros de precio y fecha
• Vista responsiva optimizada para móvil

📈 Análisis de ventas
• Gráfico de ingresos por día (últimos 30 días)
• Evolución del número de pedidos
• Distribución por estado de pedido
• Unidades vendidas por categoría

🧾 Análisis de pedidos por estado
• Desglose completo por estado con importes
• Productos más vendidos en cada estado
• Tabla detallada de pedidos con filtros

🔐 Conexión segura
• Autenticación con Consumer Key + Secret de WooCommerce
• Conexión rápida mediante link generado desde WordPress
• Credenciales guardadas de forma segura entre sesiones

REQUISITOS:
• Tienda WordPress con plugin WooCommerce activo
• Credenciales de la API REST de WooCommerce (solo lectura)

COMPATIBILIDAD:
• Android 6.0 (API 23) o superior
• Compatible con WooCommerce 3.0+
```

---

## Paso 8 — Política de privacidad

Google exige una URL de política de privacidad. Opciones:
- Crea una página en tu WordPress: `https://tu-tienda.com/politica-privacidad-woodash`
- Usa un generador gratuito: https://www.privacypolicygenerator.info/

Contenido mínimo que debe incluir:
- Qué datos recoge la app (credenciales de API, datos de la tienda)
- Que los datos NO se comparten con terceros
- Cómo contactar al desarrollador

---

## Paso 9 — Subir el AAB y publicar

1. Play Console → tu app → **Producción** → **Crear nueva versión**
2. Sube el archivo `build\aab\app-release.aab`
3. Añade las notas de la versión (changelog):
   ```
   Primera versión de WooDash.
   Dashboard de ventas, análisis de pedidos, catálogo de productos
   con filtros avanzados y gráficos de analítica.
   ```
4. Guarda y **Enviar para revisión**

Google tarda entre **1 y 7 días** en revisar la primera publicación.

---

## Actualizar la app (versiones futuras)

Cada vez que publiques una actualización:

1. Incrementa `--build-number` en el comando de build (debe ser mayor que el anterior)
2. Actualiza `--build-version` si corresponde (`uv run cz bump` lo hace automáticamente)
3. Genera el nuevo AAB con el script `build.ps1`
4. Sube el AAB en Play Console → Producción → Nueva versión

---

## Script rápido: `build.ps1`

Ver el archivo `build.ps1` en la raíz del proyecto para el comando completo con
todas las opciones ya configuradas.
