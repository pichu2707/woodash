# ROADMAP — WooDash

> **Hoja de ruta técnica del proyecto**  
> Última actualización: 2026-05-17 (Fase 1 completa)  
> Estado: En desarrollo activo

---

## Información del Proyecto

| Campo              | Valor                                                          |
| ------------------ | -------------------------------------------------------------- |
| **Nombre**         | WooDash                                                        |
| **Descripción**    | App móvil de analítica en tiempo real para tiendas WooCommerce |
| **Stack**          | Python 3.12 · Flet 0.85.1 · WooCommerce REST API v3            |
| **Target**         | Android · iOS · Web                                            |
| **Gestor de deps** | `uv` (pyproject.toml)                                          |
| **Repositorio**    | git / rama `master`                                            |
| **Entrypoint**     | `main.py`                                                      |
| **Arquitectura**   | Enrutamiento por vistas Flet (`/`, `/data`, `/analytics`)      |

### Páginas actuales

| Ruta         | Archivo                   | Responsabilidad                                   |
| ------------ | ------------------------- | ------------------------------------------------- |
| `/`          | `pages/login_page.py`     | Credenciales WooCommerce y conexión inicial       |
| `/data`      | `pages/data_page.py`      | Tabla de productos con filtros por fecha y precio |
| `/analytics` | `pages/analytics_page.py` | Gráficas con Plotly (distribución, tipos, diario) |
| —            | `filter_date.py`          | Componente reutilizable de rango de fechas        |
| —            | `datos.py`                | Componente de conexión y tabla (legado / pruebas) |

---

## Fases de la hoja de ruta

### FASE 1 — Saneamiento y actualización de dependencias

> Objetivo: Base sólida y actualizada antes de añadir funcionalidad

- [x] **1.1** Auditar y consolidar dependencias
  - `pyproject.toml` solo declara `flet>=0.85.1` pero `requirements.txt` tiene `flet==0.25.2` → alinear
  - Decidir si se usa `uv` o `pip` como gestor único y eliminar el otro
  - Eliminar el entorno `venv/` huérfano (existe `app/` y `.venv/` además de `venv/`)

- [x] **1.2** Actualizar `flet` a la versión estable más reciente
  - Revisar breaking changes entre `0.25.x` y la versión actual
  - `ft.UserControl` fue deprecado en Flet → migrar a `ft.Column` / `ft.Container` como clase base o usar `ft.Control` directamente
  - `ft.MaterialState` → renombrado a `ft.ControlState` (ya migrado en `login_page.py`, pendiente en `filter_date.py` y `datos.py`)
  - `ft.colors` (minúsculas) → `ft.Colors` (enum), revisar todas las ocurrencias

- [x] **1.3** Limpiar archivos huérfanos
  - `app.py` — dos funciones `main()` duplicadas, código comentado → eliminar o convertir en archivo de pruebas
  - `prueba.py` — verificar contenido y eliminar si es temporal
  - `datos.py` — lógica duplicada con `pages/data_page.py` → consolidar o eliminar
  - `keys.txt` — credenciales en texto plano → agregar al `.gitignore` inmediatamente

- [x] **1.4** Establecer `.gitignore` completo
  - Asegurar que `keys.txt`, `.env`, `*.pyc`, `__pycache__/`, `.venv/`, `venv/`, `app/` están ignorados

- [x] **1.5** Documentar variables de entorno necesarias
  - `.env.example` creado con `WC_URL`, `WC_CONSUMER_KEY`, `WC_CONSUMER_SECRET`
  - Incluye instrucciones paso a paso para obtener las credenciales en WordPress
  - Variables opcionales reservadas para futuras funcionalidades documentadas como comentarios

- [x] **1.6** Sistema de versión automática vinculada a commits (Conventional Commits + Semver)
  - Herramientas: `commitizen` (asistente + bump local) + `python-semantic-release` (automatización CI/CD)
  - Hook `commit-msg` en `.git/hooks/` que rechaza commits con formato incorrecto
  - Reglas de versionado configuradas en `pyproject.toml`:
    - `fix:` / `perf:` / `revert:` → PATCH (`0.1.0` → `0.1.1`)
    - `feat:` → MINOR (`0.1.0` → `0.2.0`)
    - `docs:` / `chore:` / `style:` / `refactor:` / `test:` / `ci:` → sin bump
    - `feat!:` / cualquier tipo con `!` o `BREAKING CHANGE:` → MAJOR (`0.1.0` → `1.0.0`)
  - Comandos disponibles:
    - `uv run cz commit` → asistente interactivo de commit
    - `uv run cz bump` → calcula y aplica nueva versión + tag
    - `uv run cz changelog` → genera `CHANGELOG.md`
    - `uv run semantic-release version` → versión automática desde CI

---

### FASE 2 — Arquitectura y estructura de código

> Objetivo: Separar responsabilidades y preparar la app para escalar

- [x] **2.1** Separar la capa de datos (servicios) de la capa de UI
  - `services/woocommerce_service.py` creado con `WooCommerceService`, `WooCredentials`, `WooConnectionError`, `WooRequestError`
  - `WooCommerceService.connect()` valida credenciales; `get_products()`, `get_parent_products()`, `get_orders()` centralizan todos los parámetros
  - Las tres páginas activas (`LoginPage`, `DataPage`, `AnalyticsPage`) ya no instancian `API()` directamente
  - `datos.py` es código legacy sin uso (ninguna página lo importa) — pendiente de eliminar en limpieza futura

- [x] **2.2** Crear un sistema de estado global
  - `services/app_state.py` — `AppState` como dataclass en `page.session` (efímero) + credenciales en `page.shared_preferences` (persistente)
  - Restauración automática de sesión al arrancar si existen credenciales guardadas
  - `AppState.authenticate()` y `AppState.logout()` como únicos puntos de gestión de sesión

- [x] **2.2.1** Conexión rápida por link (Opción B — link copiable)
  - Flet 0.85.x no expone API para interceptar deep links del SO (no hay `on_app_link` ni custom URL scheme desde Python). El deep link nativo queda bloqueado hasta que Flet lo soporte.
  - Implementado como **link copiable** con scheme `woodash://connect?url=...&key=...&secret=...`
  - `services/link_parser.py` — parsea, valida y construye el link. Valida scheme, host, formato de `ck_`/`cs_` y que la URL sea http/https.
  - `LoginPage` ampliada con tres secciones:
    1. **Conexión rápida** — campo para pegar el link generado por WP o recibido por email
    2. **Formulario manual** — los tres campos originales, ahora se rellenan automáticamente al pegar un link válido
    3. **Compartir link** — visible solo con sesión activa; genera el link de la sesión actual para copiarlo a otro dispositivo
  - Snippet PHP para generar el link desde `functions.php` de WordPress documentado en `services/link_parser.py`
  - Pendiente: deep link nativo del SO cuando Flet lo soporte (registrar `woodash://` en `AndroidManifest.xml` / `Info.plist`)

- [x] **2.3** Gestión de errores centralizada
  - `services/ui_helpers.py` — `notify_error()`, `notify_success()`, `notify_info()` usando `page.open(ft.SnackBar(...))` (API correcta en Flet 0.85)
  - `require_auth()` como helper de guardia para vistas protegidas
  - Errores tipados en el servicio: `WooConnectionError` y `WooRequestError` con `status_code`

- [x] **2.4** Internacionalización básica (i18n)
  - `i18n/es.py` centraliza todos los strings de UI (renombrado de `locale/` para no colisionar con el stdlib `locale` de Python que usa pandas)

- [x] **2.5** Configuración por entorno
  - `load_dotenv()` en `main.py` al arranque — carga `.env` en desarrollo, sin efecto en builds móviles
  - Credenciales gestionadas por `AppState` a través de `page.shared_preferences`, nunca desde `keys.txt`

---

### FASE 3 — Funcionalidad y UX

> Objetivo: Completar las features del MVP

- [x] **3.1** `LoginPage` — mejoras
  - Validación de formato de URL (`http://` / `https://`) antes de llamar a la API
  - `ProgressRing` visible durante la conexión; botón deshabilitado para evitar doble envío
  - URL persistida en `shared_preferences["last_wc_url"]` — se pre-rellena en la próxima sesión
  - Tras conectar navega a `/dashboard` en lugar de `/data`

- [x] **3.2** `DataPage` — completar la integración de filtros
  - Filtros server-side (fecha, padre) y client-side (precio) correctamente separados
  - Paginación client-side de 20 productos por página con controles Anterior / Página X / Siguiente
  - Botón "Exportar CSV" genera `woodash_productos.csv` en el home del usuario (BOM para Excel)
  - Botones de navegación a `/dashboard` y `/analytics` en el encabezado

- [x] **3.3** `AnalyticsPage` — gráficos reales con flet-charts
  - Instalado `flet-charts==0.85.1` (compatible Android, iOS, Web)
  - `ftc.BarChart` — ingresos por día (suma de `total` de pedidos)
  - `ftc.LineChart` — evolución del número de pedidos por día
  - `ftc.PieChart` — distribución de pedidos por estado (`status`)
  - Cambiado de endpoint `/products` a `/orders` para datos de ventas reales
  - Eliminadas importaciones de Plotly (ya no usadas en esta página)

- [x] **3.4** Dashboard de resumen (`/dashboard`)
  - Nueva página `pages/dashboard_page.py` — primera vista tras el login
  - KPIs: ventas del día, ventas de la semana, ventas del mes (importe + nº pedidos)
  - Última venta: pedido más reciente con cliente, importe y estado
  - Top 5 productos más vendidos (últimos 30 días) con barra de progreso relativa
  - Rutas de navegación a `/data` y `/analytics` desde el encabezado

- [x] **3.5** Modo offline / caché
  - `AppState.save_cache` / `load_cache` guardan y recuperan datos en `shared_preferences`
  - `WooCommerceService.get_products` y `get_orders` aceptan `page=` opcional
  - Si la petición falla (sin red), devuelven la última respuesta cacheada automáticamente

---

### FASE 4 — Optimización de código

> Objetivo: Rendimiento, mantenibilidad y calidad

- [ ] **4.1** Llamadas asíncronas a la API
  - Todas las llamadas a WooCommerce son síncronas y bloquean el hilo principal de Flet
  - Usar `asyncio` + `async def` con `await page.run_task()` o `threading.Thread`

- [ ] **4.2** Eliminar dependencias no utilizadas
  - `scipy`, `statsmodels`, `cookiecutter`, `fastapi`, `uvicorn`, `patsy` aparecen en requirements pero no se usan en el código actual → auditarlos y eliminar los innecesarios

- [ ] **4.3** Type hints en todo el código
  - Añadir tipos a todos los métodos y funciones para mejorar mantenibilidad y detección de bugs

- [ ] **4.4** Linting y formateo
  - Configurar `ruff` como linter/formatter en `pyproject.toml`
  - Agregar `pre-commit` con `ruff check` y `ruff format`

- [ ] **4.5** Logging estructurado
  - Reemplazar todos los `print()` por el módulo `logging` con niveles apropiados

---

### FASE 5 — Testing

> Objetivo: Cobertura de pruebas válida para Android e iOS con Flet

#### Estrategia de testing en Flet

> Flet no tiene un framework de testing oficial para UI en móvil (a diferencia de Flutter con `flutter_test`).  
> La estrategia recomendada es una pirámide de tres capas:

```
           [E2E / Smoke]         ← manual o Appium en dispositivo real
          [Integration tests]    ← pytest + mock de la API
         [Unit tests]            ← pytest puro, sin Flet
```

- [ ] **5.1** Tests unitarios — capa de servicios (sin Flet)
  - Testear `WooCommerceService` aislado con `unittest.mock` o `pytest-mock`
  - Casos: conexión exitosa, credenciales inválidas, timeout, respuesta 404, respuesta malformada
  - Herramienta: `pytest` + `pytest-mock`

- [ ] **5.2** Tests unitarios — lógica de negocio
  - Filtros de fecha: validar que el formato `%Y-%m-%dT00:00:00` se construye correctamente
  - Filtros de precio: testear que los filtros client-side devuelven los productos correctos
  - Parsing de respuesta API: testear que los campos `price`, `date_created`, `type` se procesan bien cuando vienen `null` o vacíos

- [ ] **5.3** Tests de integración — páginas con mock de API
  - Usar `pytest` con un `MockWooCommerceAPI` que devuelve fixtures JSON
  - Verificar que `DataPage` construye correctamente las filas de la tabla con datos mockeados
  - Verificar que `AnalyticsPage` no lanza excepciones con un DataFrame vacío

- [ ] **5.4** Fixtures de datos
  - Crear `tests/fixtures/products.json` y `tests/fixtures/orders.json` con respuestas reales anonimizadas
  - Reutilizar en todos los tests para consistencia

- [ ] **5.5** Tests de humo (Smoke Tests) — validación en dispositivo
  - Checklist manual mínimo antes de cada release para Android/iOS:
    1. La app abre sin crash
    2. El formulario de login valida campos vacíos
    3. La conexión con credenciales inválidas muestra error (no crash)
    4. La conexión exitosa navega a `/data`
    5. El filtro de fechas actualiza la tabla
    6. La navegación a `/analytics` no crashea
    7. El botón de volver funciona correctamente
    8. La app se comporta correctamente sin conexión a internet

- [ ] **5.6** Configurar CI mínimo
  - GitHub Actions: ejecutar `pytest` en cada push a `master`
  - No requiere dispositivo físico: solo tests unitarios y de integración con mocks

---

## Prioridades sugeridas

| Prioridad | Tarea                                             | Impacto      | Esfuerzo |
| --------- | ------------------------------------------------- | ------------ | -------- |
| 🔴 Alta   | 1.3 — Limpiar `keys.txt` del repositorio          | Seguridad    | Bajo     |
| 🔴 Alta   | 1.2 — Migrar `ft.UserControl` deprecado           | Estabilidad  | Medio    |
| 🔴 Alta   | 3.3 — Renderizar gráficos reales en AnalyticsPage | UX           | Alto     |
| 🟡 Media  | 2.1 — Separar servicio WooCommerce de las páginas | Arquitectura | Medio    |
| 🟡 Media  | 4.1 — Llamadas asíncronas                         | Rendimiento  | Alto     |
| 🟡 Media  | 5.1 — Tests unitarios de la capa de servicios     | Calidad      | Medio    |
| 🟢 Baja   | 3.4 — Dashboard de KPIs                           | UX           | Alto     |
| 🟢 Baja   | 4.4 — Ruff + pre-commit                           | DX           | Bajo     |

---

## Deuda técnica detectada

| ID  | Descripción                                                      | Archivo afectado             |
| --- | ---------------------------------------------------------------- | ---------------------------- |
| DT1 | `ft.UserControl` deprecado — migrar a nuevo modelo de controles  | `datos.py`, `filter_date.py` |
| DT2 | `ft.MaterialState` → `ft.ControlState`                           | `filter_date.py`, `datos.py` |
| DT3 | `ft.colors` → `ft.Colors`                                        | `analytics_page.py`          |
| DT4 | Dos `def main()` en `app.py` (solo la segunda funciona)          | `app.py`                     |
| DT5 | Gráficos Plotly creados pero no renderizados                     | `analytics_page.py`          |
| DT6 | `keys.txt` en el repositorio (credenciales expuestas)            | raíz del proyecto            |
| DT7 | Tres entornos virtuales coexistiendo (`app/`, `.venv/`, `venv/`) | raíz del proyecto            |
| DT8 | Todas las llamadas a API son síncronas (bloquean UI)             | todas las páginas            |
| DT9 | `datos.py` duplica lógica de `data_page.py`                      | `datos.py`                   |

---

## Notas de compatibilidad móvil (Flet en Android/iOS)

- Flet compila a una app Flutter nativa para Android e iOS mediante `flet build apk` / `flet build ipa`
- **No hay acceso a `ft.PlotlyChart` en móvil** — Plotly requiere WebView; en móvil usar `ft.BarChart`, `ft.LineChart`, `ft.PieChart` nativos
- `page.client_storage` funciona en móvil con persistencia local (SharedPreferences en Android, UserDefaults en iOS)
- Las llamadas de red síncronas bloquean el hilo de UI en móvil más notoriamente que en escritorio
- `width=400` en campos del formulario puede romperse en pantallas pequeñas — usar `expand=True` o porcentajes
- Flet requiere Python embebido en la app móvil — el tamaño final del APK/IPA es mayor que una app Flutter pura
