# WooDash

![Versión](https://img.shields.io/badge/versión-0.8.10-blue)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Flet](https://img.shields.io/badge/flet-0.85.1-purple)
![Estado](https://img.shields.io/badge/estado-en%20desarrollo-yellow)
![Plataforma](https://img.shields.io/badge/plataforma-Android%20%7C%20iOS%20%7C%20Web-green)

App móvil de analítica en tiempo real para tiendas **WooCommerce**.  
Conéctate a tu ecommerce de WordPress y consulta datos de productos y ventas desde cualquier dispositivo, tomando decisiones más rápidas con información siempre actualizada.

---

## Índice

- [Características](#características)
- [Requisitos previos](#requisitos-previos)
- [Instalación rápida](#instalación-rápida)
- [Modo demo (sin tienda real)](#modo-demo-sin-tienda-real)
- [Configuración de credenciales](#configuración-de-credenciales)
- [Uso en desarrollo](#uso-en-desarrollo)
- [Compilar para Android](#compilar-para-android)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Versionado](#versionado)
- [Documentación adicional](#documentación-adicional)

---

## Características

- **Dashboard de ventas** — KPIs del día, semana y mes; última venta; Top 5 productos
- **Catálogo de productos** — filtros en cascada (ID exacto / padre / variación), paginación, exportar CSV
- **Analíticas** — gráficos de ingresos diarios, evolución de pedidos, distribución por estado y categorías
- **Pedidos por estado** — desglose completo con importes y productos por cada estado
- **Modo demo** — datos ficticios realistas sin necesidad de tienda real
- **Conexión rápida** — link copiable `woodash://connect?...` para conectar sin escribir credenciales
- **Offline** — caché local de los últimos datos cargados
- **Multiplataforma** — Android, iOS y Web desde el mismo código (Flet + Python)

---

## Requisitos previos

| Herramienta | Versión mínima | Instalación |
|---|---|---|
| Python | 3.12 | https://www.python.org |
| uv | última | `pip install uv` o https://docs.astral.sh/uv |
| Flutter SDK | 3.x | Solo para builds Android/iOS — ver [Compilar para Android](#compilar-para-android) |

> Para desarrollo en web/desktop **solo necesitas Python + uv**. Flutter solo es necesario para generar el APK/AAB.

---

## Instalación rápida

```bash
# 1. Clona el repositorio
git clone <url-del-repo>
cd woodash

# 2. Instala las dependencias
uv sync

# 3. Copia la plantilla de variables de entorno
cp .env.example .env

# 4. Rellena .env con tus credenciales (ver sección Configuración)
```

---

## Modo demo (sin tienda real)

Puedes probar la app completa sin necesidad de tener una tienda WooCommerce:

```bash
WOODASH_DEMO=true uv run python main.py
```

Esto carga datos ficticios realistas (8 productos, 9 variaciones, 30 días de pedidos) y salta directamente al dashboard con un banner naranja de aviso.

---

## Configuración de credenciales

Edita el archivo `.env` con las credenciales de tu tienda:

```env
WC_URL=https://tu-tienda.com
WC_CONSUMER_KEY=ck_xxxxxxxxxxxxxxxxxxxx
WC_CONSUMER_SECRET=cs_xxxxxxxxxxxxxxxxxxxx
```

### Cómo obtener las credenciales de WooCommerce

1. Panel de WordPress → **WooCommerce → Ajustes → Avanzado → API REST**
2. Clic en **Añadir clave**
3. Descripción: `WooDash`, permiso: **Lectura**
4. Clic en **Generar clave de API**
5. Copia la **Consumer Key** y el **Consumer Secret** — el Secret no vuelve a mostrarse

---

## Uso en desarrollo

```bash
# Ejecutar en el navegador (modo web, recomendado para desarrollo)
uv run python main.py

# Ejecutar en modo demo (sin credenciales WooCommerce)
WOODASH_DEMO=true uv run python main.py

# Ver la app en un móvil Android de la misma red WiFi
uv run flet run --android main.py
```

La app estará disponible en `http://localhost:8888` en modo web.

---

## Compilar para Android

> El build de Android **requiere Windows nativo** (PowerShell). No funciona desde WSL.  
> Consulta la guía completa en [PUBLISHING.md](./PUBLISHING.md).

### Requisitos para el build

1. **Flutter SDK** — descargar en https://docs.flutter.dev/get-started/install/windows/desktop  
   Extraer en `C:\flutter` y añadir `C:\flutter\bin` al PATH
2. **Android Studio** — descargar en https://developer.android.com/studio  
   Instalar Android SDK, Platform-Tools y aceptar licencias:
   ```powershell
   flutter doctor --android-licenses
   ```
3. Verificar que todo está OK:
   ```powershell
   flutter doctor
   ```

### Generar APK (pruebas manuales)

```powershell
# Carga las variables de firma
Get-Content .env.signing | ForEach-Object {
    if ($_ -match '^([^#][^=]+)=(.+)$') {
        [System.Environment]::SetEnvironmentVariable($Matches[1].Trim(), $Matches[2].Trim())
    }
}

# Build del APK
.\build.ps1
```

El APK quedará en `build\apk\app-release.apk`.

### Generar AAB (Play Store)

```powershell
.\build.ps1 -aab
```

El AAB quedará en `build\aab\app-release.aab`.

> Para configurar la firma de release (keystore) y subir a Play Store, ver [PUBLISHING.md](./PUBLISHING.md).

---

## Estructura del proyecto

```
woodash/
├── main.py                      # Entrypoint — routing y arranque de la app
├── filter_date.py               # Componente reutilizable de rango de fechas
│
├── pages/
│   ├── login_page.py            # Vista / — credenciales y conexión rápida
│   ├── dashboard_page.py        # Vista /dashboard — KPIs, última venta, Top 5
│   ├── data_page.py             # Vista /data — catálogo con filtros en cascada
│   └── analytics_page.py        # Vista /analytics — gráficos de ingresos y pedidos
│
├── services/
│   ├── woocommerce_service.py   # Capa de datos — llamadas a la API REST de WooCommerce
│   ├── app_state.py             # Estado global — credenciales, caché, preferencias
│   ├── demo_service.py          # Datos ficticios para el modo demo
│   └── ui_helpers.py            # Helpers de UI — notify_error, notify_success, etc.
│
├── i18n/
│   └── strings.py               # Internacionalización — textos de la UI
│
├── scripts/
│   └── version.py               # Lee la versión desde pyproject.toml
│
├── tests/
│   ├── fixtures/                # Datos de prueba (products.json, orders.json)
│   ├── test_woocommerce_service.py
│   ├── test_app_state.py
│   └── test_demo_service.py
│
├── assets/
│   ├── icon.png                 # Icono de la app
│   └── splash.png               # Pantalla de inicio
│
├── build.ps1                    # Script de build para Windows (APK + AAB)
├── .env.example                 # Plantilla de variables de entorno
├── .env.signing.example         # Plantilla de variables de firma Android
├── pyproject.toml               # Dependencias, versión y configuración de herramientas
├── ROADMAP.md                   # Hoja de ruta técnica con estado de cada fase
├── PUBLISHING.md                # Guía completa de publicación en Google Play
├── CHANGELOG.md                 # Historial de versiones
└── PRIVACY_POLICY.md            # Política de privacidad (requerida por Play Store)
```

---

## Versionado

Este proyecto sigue [Conventional Commits](https://www.conventionalcommits.org/es/) y [Semantic Versioning](https://semver.org/lang/es/).

| Tipo de commit | Ejemplo | Efecto en versión |
|---|---|---|
| `fix:` | `fix: corregir crash en login` | `0.1.0` → `0.1.1` (PATCH) |
| `feat:` | `feat: añadir dashboard de ventas` | `0.1.0` → `0.2.0` (MINOR) |
| `feat!:` | `feat!: cambiar autenticación` | `0.1.0` → `1.0.0` (MAJOR) |
| `docs:` `chore:` `style:` `refactor:` `test:` | — | Sin cambio de versión |

### Comandos de versionado

```bash
# Asistente interactivo para escribir el commit correctamente
uv run cz commit

# Calcular y aplicar la nueva versión según los commits desde el último tag
uv run cz bump

# Generar o actualizar CHANGELOG.md
uv run cz changelog
```

> El hook `commit-msg` rechaza automáticamente los commits que no sigan el formato.

---

## Documentación adicional

| Documento | Contenido |
|---|---|
| [ROADMAP.md](./ROADMAP.md) | Fases del proyecto, funcionalidades completadas y pendientes |
| [PUBLISHING.md](./PUBLISHING.md) | Guía paso a paso para generar el APK/AAB y publicar en Play Store |
| [CHANGELOG.md](./CHANGELOG.md) | Historial detallado de versiones |
| [PRIVACY_POLICY.md](./PRIVACY_POLICY.md) | Política de privacidad requerida por Google Play |

---

## Licencia

Uso privado. Sin licencia pública por el momento.
