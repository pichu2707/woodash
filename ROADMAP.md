# ROADMAP — WooDash

> **Hoja de ruta técnica del proyecto**  
> Última actualización: 2026-05-17 (Fase 4 completa)  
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

- [ ] **3.8** Control de productos por estado de pedido.
  - Los productos se podrá ver cuales y cuantos están por cada estado de pedido

- [ ] **3.9** Conexión con prestashop a través de API.
  - Dar la posibilidad de conexión con prestashop vía API y ver los gráficos de estas tiendas online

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

- [ ] **5.1** Tests unitarios — capa de servicios (sin Flet)
- [ ] **5.2** Tests unitarios — lógica de negocio (filtros, parsing)
- [ ] **5.3** Tests de integración — páginas con mock de API
- [ ] **5.4** Fixtures de datos (`tests/fixtures/products.json`, `orders.json`)
- [ ] **5.5** Tests de humo (Smoke Tests) — checklist manual pre-release
- [ ] **5.6** CI con GitHub Actions — `pytest` en cada push a `master`

---

### FASE 6 — Publicación en Play Store

> Objetivo: Distribución en Google Play

- [ ] **6.1** Configurar metadatos del APK
  - `flet build apk --org com.woodash --project woodash --name WooDash`
  - Icono de la app, splash screen, nombre de paquete único

- [ ] **6.2** Firmar el APK con keystore de release
  - `keytool` para generar el keystore
  - `flet build apk --project woodash` con configuración de firma

- [ ] **6.3** Crear cuenta de desarrollador en Google Play Console ($25)

- [ ] **6.4** Preparar los assets de la ficha de Play Store
  - Capturas de pantalla, descripción, categoría, política de privacidad

- [ ] **6.5** Subir el AAB (Android App Bundle) a Play Store
  - `flet build aab` genera el bundle optimizado para Play Store
  - El APK directo es para instalación manual; Play Store requiere AAB

---

## Deuda técnica pendiente

Sin deuda técnica conocida en este momento.

---

## Notas de compatibilidad móvil

- El viewer `flet run --android` conecta al servidor en la misma red WiFi/LAN vía QR
- `FilePicker` no está soportado en el viewer — sí funciona en APK compilado
- `SnackBar` debe ir en `page.overlay` con `open=True`, NO vía `page.show_dialog()` (renderiza como columna lateral en el viewer)
- El build de APK requiere **Windows nativo** (no WSL): Flutter SDK + Android Studio + `uv run flet build apk`
- Para Play Store usar `flet build aab` (Android App Bundle) en lugar de APK
