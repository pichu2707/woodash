# ROADMAP — WooDash

> **Hoja de ruta técnica del proyecto**  
> Última actualización: 2026-05-23 (Drawer de navegación global — cabeceras simplificadas)  
> Estado: En desarrollo activo

---

## Información del Proyecto

| Campo              | Valor                                                                   |
| ------------------ | ----------------------------------------------------------------------- |
| **Nombre**         | WooDash                                                                 |
| **Descripción**    | App móvil de analítica en tiempo real para tiendas WooCommerce          |
| **Stack**          | Python 3.12 · Flet 0.85.1 · WooCommerce REST API v3                     |
| **Target**         | Android · iOS · Web                                                     |
| **Gestor de deps** | `uv` (pyproject.toml)                                                   |
| **Repositorio**    | git / rama `master`                                                     |
| **Entrypoint**     | `main.py`                                                               |
| **Arquitectura**   | Enrutamiento por vistas Flet (`/`, `/dashboard`, `/data`, `/analytics`) |

### Páginas actuales

| Ruta         | Archivo                    | Responsabilidad                                                   |
| ------------ | -------------------------- | ----------------------------------------------------------------- |
| `/`          | `pages/login_page.py`      | Credenciales WooCommerce, conexión rápida por link                |
| `/dashboard` | `pages/dashboard_page.py`  | KPIs de ventas, última venta, Top 5 productos                     |
| `/data`      | `pages/data_page.py`       | Tarjetas de productos con filtros en cascada (ID/padre/variación) |
| `/analytics` | `pages/analytics_page.py`  | Gráficos de ingresos, pedidos, estados y categorías               |
| —            | `filter_date.py`           | Componente reutilizable de rango de fechas                        |
| —            | `services/demo_service.py` | Datos ficticios para modo demo (sin tienda real)                  |

---

## Fases de la hoja de ruta

### FASE 1 — Saneamiento y actualización de dependencias ✅

> Objetivo: Base sólida y actualizada antes de añadir funcionalidad

- [x] **1.1** Auditar y consolidar dependencias
- [x] **1.2** Actualizar `flet` a la versión estable más reciente
- [x] **1.3** Limpiar archivos huérfanos
- [x] **1.4** Establecer `.gitignore` completo
- [x] **1.5** Documentar variables de entorno necesarias
- [x] **1.6** Sistema de versión automática vinculada a commits (Conventional Commits + Semver)

---

### FASE 2 — Arquitectura y estructura de código ✅

> Objetivo: Separar responsabilidades y preparar la app para escalar

- [x] **2.1** Separar la capa de datos (servicios) de la capa de UI
- [x] **2.2** Crear un sistema de estado global
- [x] **2.2.1** Conexión rápida por link (`woodash://connect?...`)
- [x] **2.3** Gestión de errores centralizada (`notify_error`, `notify_success`, `notify_info`)
- [x] **2.4** Internacionalización básica (i18n)
- [x] **2.5** Configuración por entorno

---

### FASE 3 — Funcionalidad y UX ✅

> Objetivo: Completar las features del MVP

- [x] **3.1** `LoginPage` — mejoras de UX y validación
- [x] **3.2** `DataPage` — filtros en cascada (ID exacto / producto padre / variación)
  - Filtro por ID exacto con prioridad máxima sobre los demás filtros
  - Dropdown de producto padre que habilita el dropdown de variación de forma dependiente
  - Dropdown de variación cargado dinámicamente según el padre seleccionado
  - Vista de tarjetas responsive en lugar de `DataTable` (funciona en cualquier ancho de pantalla)
  - Exportar CSV via `FilePicker.save_file` (desktop/web); oculto en viewer móvil
  - Paginación client-side de 20 productos por página
- [x] **3.3** `AnalyticsPage` — gráficos reales con flet-charts
  - `ftc.BarChart` — ingresos por día con etiquetas Y abreviadas (`1.2k`)
  - `ftc.LineChart` — evolución del número de pedidos por día
  - `ftc.PieChart` — distribución de pedidos por estado
  - Gráfico de **unidades vendidas por categoría** con barras de progreso horizontales (responsive)
- [x] **3.4** Dashboard de resumen (`/dashboard`)
  - KPIs en columna (responsive mobile): ventas del día, semana y mes
  - Última venta con cliente, importe y estado
  - Top 5 productos más vendidos (últimos 30 días)
- [x] **3.5** Modo offline / caché
- [x] **3.6** Modo demo (`WOODASH_DEMO=true`)
  - `DemoService` con datos ficticios realistas: 8 productos padre + 9 variaciones
  - Productos con categorías (`Camisetas`, `Pantalones`, `Vestidos`, `Sudaderas`, `Camisas`, `Chaquetas`)
  - 30 días de pedidos con variación realista (más ventas en fin de semana)
  - Salta el login y muestra el dashboard directamente con banner naranja

---

### FASE 3.7 — Compatibilidad móvil (viewer + APK) ✅

> Completado durante el desarrollo con el viewer `flet run --android`

- [x] **3.7.1** Corrección de crashes al montar vistas (`self.update()` antes de estar en `page.views`)
  - `DashboardPage`, `AnalyticsPage` y `DataPage` usan `asyncio.create_task(_deferred_load())` con `await asyncio.sleep(0)`
- [x] **3.7.2** Routing correcto en modo demo
  - Flag `_demo_landed` en `main.py` fuerza `/dashboard` en la primera carga, ignorando el hash restaurado por el browser/viewer
- [x] **3.7.3** Migración de APIs deprecadas de Flet 0.85.1
  - `DropdownM2` + `on_change` → `Dropdown` (M3) + `on_select`
  - `DatePicker.pick_date()` + `page.overlay` → `page.show_dialog(picker)`
  - `SnackBar` via `page.show_dialog` → un solo `SnackBar` en `page.overlay` con `open=True` (evita "Unknown control" en el viewer móvil)
- [x] **3.7.4** `FilePicker` no registrado en mobile
  - `page.platform.is_mobile()` controla si se registra el picker en `page.overlay`
  - Botón CSV oculto en el viewer móvil; funciona en desktop, web y APK compilado
- [x] **3.7.5** Layout responsive en todas las pantallas
  - Cabeceras: `size=30` → `size=20`, `vertical_alignment=CENTER`, `tight=True` en iconos
  - KPI cards: `ft.Row` → `ft.Column` (una tarjeta por línea)
  - Filtros: `width=260` fijo → `expand=True`, dropdowns en columna independiente
  - Tabla de productos: `DataTable` → tarjetas con campos apilados
- [x] **3.7.6** Preparación para build APK
  - `ft.AppView.WEB_BROWSER` condicional según `sys.platform`
  - `FilePicker.save_file(src_bytes=...)` para exportación cross-platform
  - Instrucciones documentadas: Flutter SDK + Android Studio + `uv run flet build apk` desde PowerShell en Windows nativo

- [x] **3.8** Control de productos por estado de pedido.
  - Los productos se podrá ver cuales y cuantos están por cada estado de pedido

---

### FASE 3.x — Paridad Android y corrección de bugs críticos ✅

> Completado: 2026-05-21

- [x] **3.x.1** Routing unificado — sistema único `build_content()` para web y Android APK
  - Eliminado el doble sistema de routing (`ft.View` + funciones `_build_android_*`)
  - Todas las páginas exponen `build_content(page)` que devuelve un `ft.Container` fresh
  - `main.py` usa ese método en ambas plataformas — mismo código, mismo diseño
- [x] **3.x.2** Bug crítico — `parse_connection_link` devolvía `ParsedLink` en lugar de `WooCredentials`
  - Login por link en Android fallaba en runtime con `AttributeError: 'ParsedLink' has no attribute 'url'`
- [x] **3.x.3** Bug crítico — caché offline nunca se guardaba ni cargaba
  - `save_cache`/`load_cache` son `async` pero se llamaban sin `await` desde métodos síncronos
  - Movida la lógica de caché a la capa async de cada página (`_deferred_load`)
- [x] **3.x.4** Bug crítico — sesión no se restauraba al arrancar la app
  - `restore_from_preferences` existía en `AppState` pero nunca se llamaba en `main.py`
  - El usuario tenía que hacer login cada vez que abría la app
- [x] **3.x.5** Paridad de UI Android — todas las páginas con funcionalidad completa
  - Dashboard: KPIs con colores, resumen por estado, Top 5 con barras de progreso
  - Productos: filtros en cascada (ID exacto / padre / variación), paginación, exportar CSV
  - Analíticas: BarChart, LineChart, PieChart y barras horizontales por categoría
  - Pedidos: KPIs por estado, gráficos de ingresos y productos, filtros y tabla paginada

---

- [ ] **3.9** Conexión con prestashop a través de API.
  - Dar la posibilidad de conexión con prestashop vía API y ver los gráficos de estas tiendas online

---

- [x] **3.10** Guía de conexión y explicación de la APP
  - Nueva página `/setup` — guía visual paso a paso para obtener las claves API de WooCommerce
  - 5 pasos numerados con icono y color: WordPress → Ajustes → Crear clave → Guardar QR → Conectar
  - Nota de aviso sobre guardar las claves en lugar seguro
  - Accesible sin login desde botón «¿Cómo obtener las claves API?» en la pantalla de conexión
  - Sección de ayuda en `/help` actualizada para referenciar la guía

- [x] **3.11** Errores con mensajes comprensibles para el usuario.
  - `friendly_error(exc)` en `ui_helpers.py` traduce excepciones técnicas a español claro
  - Cubre: sin internet, timeout, SSL, 401, 403, 404, 5xx, JSON parse error
  - Aplicado en todas las páginas: dashboard, analytics, productos, pedidos, login

---

### FASE 3.14 — UX de ayuda y onboarding _(baja-media complejidad)_

> Objetivo: Que cualquier usuario sin conocimientos técnicos entienda qué ve y qué hace cada parte de la app

- [ ] **3.14.1** Tooltips en todos los iconos y botones
  - Cada `IconButton` y botón de acción tendrá un `tooltip` descriptivo
  - Aplica a: Dashboard, Analytics, Pedidos, Productos, Login
- [x] **3.14.2** Subtítulos descriptivos en cada página
  - Texto corto debajo del título de cada vista explicando qué muestra
  - Ejemplos: "Resumen de tus ventas de hoy, esta semana y este mes"
- [x] **3.14.3** Pantalla de ayuda (`/help`)
  - Página accesible desde el Dashboard con icono de interrogación
  - Explica cada sección con capturas o iconos + texto
- [ ] **3.14.4** Tour guiado al primer arranque
  - Primera vez que se instala la app, muestra un overlay paso a paso
  - Señala cada sección principal con descripción breve
  - "No volver a mostrar" guardado en `shared_preferences`

### FASE 3.9b — Integración con Google Analytics 4 _(alta complejidad)_

> Objetivo: Conectar con una propiedad GA4 via OAuth 2.0 para enriquecer
> el análisis con datos de tráfico y comportamiento de la tienda

- [ ] **3.9b.1** Crear proyecto en Google Cloud Console y credenciales OAuth
  - Tipo: "Aplicación para Android" + "Aplicación web" (para web/desktop)
  - Añadir `com.woodash.app` como package name autorizado
  - Scope requerido: `analytics.readonly`
- [ ] **3.9b.2** Pantalla de conexión GA4 en ajustes
  - Botón "Conectar con Google" abre el flujo OAuth
  - En web/desktop: servidor local temporal captura el callback
  - En Android APK: custom URL scheme via intent filter en `AndroidManifest.xml`
    _(requiere modificación del build nativo de Flutter — fuera del viewer)_
- [ ] **3.9b.3** Persistencia del token de acceso y refresh token
  - Guardar en `shared_preferences` cifrado
  - Renovación automática del access token al expirar (1h)
- [ ] **3.9b.4** Selector de propiedad GA4
  - Lista las propiedades accesibles con la cuenta autenticada
  - Persistir la propiedad seleccionada por tienda activa
- [ ] **3.9b.5** Vista `/analytics-ga4` — métricas de tráfico
  - Sesiones, usuarios activos, tasa de rebote por rango de fechas
  - Fuentes de tráfico (orgánico, directo, social, referral)
- [ ] **3.9b.6** Vista combinada WooCommerce + GA4
  - Correlacionar ingresos (WooCommerce) con sesiones (GA4) en el mismo eje temporal
  - Objetivo: detectar si el tráfico convierte bien o hay fuga

---

### FASE 3.10 — Multicuenta _(media complejidad)_

> Objetivo: Gestionar varias tiendas WooCommerce desde una sola app

- [ ] **3.10.1** Almacenar múltiples perfiles de tienda en `shared_preferences`
  - Cada perfil: nombre de tienda, URL, Consumer Key, Consumer Secret
  - Guardar hasta N tiendas (sin límite fijo)
- [ ] **3.10.2** Pantalla de selección de tienda al arrancar
  - Lista de tiendas guardadas con nombre + URL
  - Botón "Añadir tienda nueva" → flujo de login normal
  - Botón "Editar / Eliminar" por tienda
- [ ] **3.10.3** Cambio de tienda activa desde el dashboard
  - Selector rápido en la cabecera del dashboard
  - Recarga automática de datos al cambiar de tienda

---

### FASE 3.11 — Conexión rápida por QR de WooCommerce _(alta complejidad)_

> Objetivo: Reducir la fricción del onboarding — el usuario no tiene que escribir
> las dos claves API a mano. WooCommerce genera un QR con el formato `ck_...|cs_...`.
>
> **Formato confirmado del QR de WooCommerce**: `ck_171288d2e85472c825e794c7c04cdbfed2785580|cs_cf359ff02f48a8d50ee1830281f6d7ef674d9f21`
> La URL de la tienda siempre la introduce el usuario manualmente (no viene en el QR).

#### Flujo principal — cámara integrada _(bloqueado por Flet)_

- [ ] **3.11.1** Integrar `mobile_scanner` como custom control Dart en el APK
  - Añadir dependencia Flutter `mobile_scanner` al `pubspec.yaml` del build
  - Escribir un custom control Dart↔Python para exponer el escáner a Flet
  - Permisos de cámara en `AndroidManifest.xml` (`--permissions camera` en `flet build`)
  - **Complejidad**: requiere código Dart nativo — fuera del alcance de Flet puro
- [ ] **3.11.2** Pantalla de escaneo en login
  - El usuario escribe la URL de la tienda → pulsa "Escanear QR" → se abre la cámara
  - App parsea `ck_...|cs_...` y conecta automáticamente sin más pasos

#### Flujo secundario — portapapeles _(implementable hoy)_

- [x] **3.11.3** Parser del formato `ck_...|cs_...` en `services/link_parser.py`
  - `parse_qr_text(raw)` extrae Consumer Key y Consumer Secret del texto QR
  - Validación de formato `ck_` / `cs_` con mensajes de error claros
- [x] **3.11.4** Campo "QR de WooCommerce" en la pantalla de login
  - El usuario escanea el QR con la cámara nativa del móvil (Google Lens, app de cámara)
  - Pega el texto `ck_...|cs_...` en el campo QR junto con la URL de la tienda
  - Sección de "Conexión rápida por link" (woodash://) eliminada — nadie la usaba
  - Sección de "Compartir link" eliminada — dependía del formato anterior

---

### FASE 3.12 — Inteligencia Artificial con Gemini _(alta complejidad)_

> Objetivo: Añadir análisis inteligente de datos de ventas via Gemini API

- [ ] **3.12.1** Integración con Gemini API (google-generativeai)
  - Añadir dependencia `google-generativeai` al proyecto
  - Pantalla de configuración para introducir API Key de Gemini
  - Guardar API Key en `shared_preferences` cifrada
- [ ] **3.12.2** Análisis automático del dashboard
  - Botón "Analizar con IA" en el dashboard
  - Envía KPIs, Top5, tendencias a Gemini
  - Muestra resumen en lenguaje natural: "Esta semana has vendido un 23% más..."
- [ ] **3.12.3** Chat de preguntas sobre tus datos
  - Pantalla de chat (`/ai`) donde el usuario puede preguntar
  - Ejemplos: "¿Cuál es mi producto más rentable?", "¿Cuándo vendo más?"
  - Gemini recibe contexto de la tienda + datos recientes
- [ ] **3.12.4** Alertas inteligentes
  - Detecta caídas de ventas, stock bajo, pedidos pendientes acumulados
  - Notificación en el dashboard con recomendación de acción

---

### FASE 3.13 — Comparativas temporales (YoY / MoM / PoP) _(media complejidad)_

> Objetivo: Contextualizar cada métrica mostrando su evolución respecto
> al mismo período anterior, para detectar tendencias de un vistazo

- [x] **3.13.1** Servicio de comparación de períodos
  - Dado un rango activo, calcular automáticamente el rango equivalente anterior
  - PoP hoy vs ayer, semana vs semana anterior, mes vs mes anterior
  - Una sola llamada API (desde mes anterior hasta hoy) — todo el filtrado en cliente
- [ ] **3.13.2** Selector de modo de comparación en AnalyticsPage
  - Segmented button o toggle: Sin comparación / MoM / YoY / PoP
  - Persiste la preferencia del usuario en `shared_preferences`
- [x] **3.13.3** Indicadores de variación en los KPIs del Dashboard
  - Badge con flecha y porcentaje junto a cada KPI (ej. ↑ +12% vs mes anterior)
  - Verde si sube, rojo si baja, gris si sin cambio o ambos a 0
  - Aplica a: ventas del día (vs ayer), semana (vs semana anterior), mes (vs mes anterior)
- [ ] **3.13.4** Gráficos comparativos en AnalyticsPage
  - Ingresos por día: dos series superpuestas (período actual vs anterior)
  - Pedidos por día: ídem con LineChart de dos líneas
  - Estados de pedidos: PieChart o barras apiladas con delta porcentual
- [ ] **3.13.5** Vista de resumen comparativo
  - Tabla compacta: métrica | período actual | período anterior | variación %
  - Exportable a CSV junto con los datos existentes

---

### FASE 4 — Optimización de código ✅

> Objetivo: Rendimiento, mantenibilidad y calidad

- [x] **4.1** Llamadas asíncronas a la API
  - `asyncio.to_thread()` en `DashboardPage`, `DataPage` y `AnalyticsPage`
  - `AnalyticsPage` lanza pedidos y productos en **paralelo** con `asyncio.gather`
  - La UI ya no se congela mientras espera respuesta de red

- [x] **4.2** Eliminar dependencias no utilizadas
  - `plotly` eliminado de `pyproject.toml` (no se usaba desde la migración a flet-charts)
  - `datos.py`, `app.py`, `prueba.py` eliminados (código legacy sin uso)
  - `ruff` añadido al grupo `dev`

- [x] **4.3** Type hints completos en todo el código
  - Corregidos automáticamente por `ruff --fix`: comillas innecesarias en anotaciones,
    imports de `dataclasses.field` y `datetime.date` sin uso

- [x] **4.4** Linting y formateo
  - `ruff` configurado en `pyproject.toml` con reglas `E`, `W`, `F`, `I`, `UP`, `B`, `C4`, `RUF`
  - 10 archivos reformateados, 28 errores resueltos (21 automáticos)
  - Comandos: `uv run ruff check .` / `uv run ruff check . --fix` / `uv run ruff format .`

- [x] **4.5** Eliminación de `print()` de debug
  - Único `print()` en código activo eliminado de `filter_date.py`
  - Resto estaban en archivos legacy ya borrados

---

### FASE 5 — Testing

> Objetivo: Cobertura de pruebas válida

- [x] **5.1** Tests unitarios — capa de servicios (sin Flet)
- [x] **5.2** Tests unitarios — lógica de negocio (filtros, parsing)
- [x] **5.3** Tests de integración — páginas con mock de API
- [x] **5.4** Fixtures de datos (`tests/fixtures/products.json`, `orders.json`)
- [x] **5.5** Tests de humo (Smoke Tests) — checklist manual pre-release
- [ ] **5.6** CI con GitHub Actions — `pytest` en cada push a `master`

---

### FASE 6 — Publicación en Play Store

> Objetivo: Distribución en Google Play  
> Guía completa: ver `PUBLISHING.md`

- [x] **6.1** Configurar metadatos e icono/splash del build
  - `assets/icon.png` (419×404px) e `assets/splash.png` (583×1074px) en su lugar
  - `assets/icon_android.png` y `assets/splash_android.png` para Android específico
  - `assets_dir="assets"` configurado en `ft.run()`
  - Logo visible en `LoginPage`
  - Bundle ID: `com.woodash.app` · Org: `com.woodash` · Product: `WooDash`

- [x] **6.2** Script de build automatizado (`build.ps1`)
  - Genera AAB (Play Store) y APK (pruebas) en un solo comando
  - Lee versión automáticamente desde `pyproject.toml`
  - Integra firma con keystore vía `.env.signing`
  - `.env.signing.example` como plantilla · `*.jks` en `.gitignore`

- [ ] **6.3** Generar keystore de release _(pendiente — requiere Windows)_
  - `keytool -genkey -v -keystore woodash-release.jks -alias woodash ...`
  - Guardar en lugar seguro — sin él no se puede actualizar la app
  - Rellenar `.env.signing` con las contraseñas

- [ ] **6.4** Crear cuenta de desarrollador en Google Play Console
  - https://play.google.com/console — pago único de **25 USD**

- [ ] **6.5** Preparar assets de la ficha de Play Store _(pendiente)_
  - Icono 512×512px sin transparencia
  - Mínimo 2 capturas de pantalla del móvil
  - Descripción corta (80 chars) y completa (4000 chars) — borradores en `PUBLISHING.md`
  - URL de política de privacidad — obligatoria

- [ ] **6.6** Build del AAB firmado y subida a Play Store _(pendiente)_
  - `.\build.ps1 -aab` desde PowerShell en Windows
  - Subir `build\aab\app-release.aab` en Play Console → Producción → Nueva versión
  - Revisión de Google: 1-7 días en la primera publicación

---

## Deuda técnica pendiente

### Android APK — Paridad completa con web ✅ (v0.8.x)

La deuda técnica de UI Android ha sido resuelta completamente (2026-05-21).

**Solución implementada**: sistema de routing unificado con `build_content(page)`.
Cada página hereda de `ft.View` pero expone un método `build_content()` que devuelve
un `ft.Container` fresh. `main.py` usa ese método en ambas plataformas — sin código duplicado.

**Estado actual de las páginas**:
| Página | Web/Desktop | APK Android |
|--------|------------|-------------|
| Login | Completo (link + formulario + compartir) | Idéntico |
| Dashboard | KPIs + colores + barras de progreso + Top5 | Idéntico |
| Pedidos | KPIs + gráficos + filtros + tabla paginada | Idéntico |
| Analíticas | BarChart + LineChart + PieChart + categorías | Idéntico |
| Productos | Filtros en cascada + paginación + CSV | Idéntico |

**Caché offline**: integrada correctamente en `DashboardPage._deferred_load` y
`DataPage._deferred_load_parents`. Se guarda tras cada carga exitosa y se usa
automáticamente cuando no hay red.

### Android APK — Bug `certifi` en build ⚠️ (pendiente)

`ModuleNotFoundError: No module named 'certifi'` al arrancar el APK.

**Causa**: `certifi` es dependencia transitiva de `woocommerce` → `requests`. El paso
`flutter build apk --release` en `build.ps1` (línea 138) reconstruye Flutter directamente
sin pasar por `flet build`, por lo que `SERIOUS_PYTHON_SITE_PACKAGES` no tiene efecto —
ese env var solo lo consume `flet build`, no Flutter. Los site-packages del bundle
son los que empaquetó `flet build apk` en el paso anterior, y `certifi` no se incluye
si no aparece importado directamente en el código de la app.

**Solución pendiente**: añadir `import certifi` explícito en `main.py` o forzar la
inclusión via `--source-packages certifi` en el comando `flet build apk` dentro de `build.ps1`.
Debe ejecutarse desde **PowerShell en Windows nativo** — desde WSL el `.venv` es Linux
y `uv` lo recrea vacío, rompiendo el entorno.

---

## Notas de compatibilidad móvil

- El viewer `flet run --android` conecta al servidor en la misma red WiFi/LAN vía QR
- `FilePicker` no está soportado en el viewer — sí funciona en APK compilado
- `SnackBar` debe ir en `page.overlay` con `open=True`, NO vía `page.show_dialog()` (renderiza como columna lateral en el viewer)
- El build de APK requiere **Windows nativo** (no WSL): Flutter SDK + Android Studio + `uv run flet build apk`
- Para Play Store usar `flet build aab` (Android App Bundle) en lugar de APK
- Transport: TCP en Android (UDS bloqueado por SELinux). `main.dart` usa `tcp://127.0.0.1:PORT`
- El build sin `-clean` reutiliza el caché de Flutter y preserva los cambios en `main.dart`
- Con `-clean` se regeneran `main.dart` y `python.dart` desde la plantilla de Flet (se pierden cambios)
