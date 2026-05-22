"""
Cadenas de texto de la interfaz de usuario — idioma español.

Punto único donde viven TODOS los textos visibles al usuario.
Para cambiar un texto en toda la app, solo hay que modificarlo aquí.
Para añadir un nuevo idioma, crear ``i18n/en.py`` con las mismas claves.

NOTA: El módulo se llama ``i18n`` y NO ``locale`` para evitar colisión
con el módulo estándar de Python ``locale`` (usado internamente por pandas).

Convención de nombres:
    MAYÚSCULAS → constante de texto fija
    Secciones agrupadas por pantalla/componente con un comentario de bloque.
"""

# =============================================================================
# App general
# =============================================================================

APP_NAME = "WooDash"
APP_TAGLINE = "Analítica WooCommerce en tiempo real"

# Modo demo
DEMO_BANNER = "MODO DEMO — datos ficticios, sin conexión real"

# =============================================================================
# LoginPage  (/))
# =============================================================================

LOGIN_TITLE = "Conexión WooCommerce"
LOGIN_SUBTITLE = "Conecta con tu tienda introduciendo la URL y las claves de la API REST"
LOGIN_FIELD_URL = "URL de la tienda"
LOGIN_FIELD_KEY = "API Key"
LOGIN_FIELD_SECRET = "API Secret"
LOGIN_BUTTON = "Conectar"
LOGIN_SUCCESS = "¡Conexión exitosa!"
LOGIN_ERROR_EMPTY = "Por favor, completa todos los campos."
LOGIN_ERROR_CONNECTION = "No se pudo conectar. Comprueba la URL y las credenciales."

# -- Conexión rápida por QR de WooCommerce ------------------------------------
LOGIN_QR_SECTION_TITLE = "Conexión rápida con QR"
LOGIN_QR_SECTION_SUBTITLE = "Escanea el QR de WooCommerce con la cámara del móvil, cópialo al portapapeles y pégalo aquí."
LOGIN_QR_FIELD_HINT = "ck_...|cs_..."
LOGIN_QR_FIELD_LABEL = "QR de WooCommerce"
LOGIN_QR_BUTTON = "Conectar con QR"
LOGIN_QR_ERROR_EMPTY = "Introduce la URL de la tienda y pega el QR antes de continuar."
LOGIN_QR_ERROR_FORMAT = "El QR no tiene el formato correcto."
LOGIN_QR_SUCCESS = "QR válido. Conectando…"

LOGIN_DIVIDER_MANUAL = "o introduce las claves manualmente"
LOGIN_TOOLTIP_CONNECT_QR = "Conectar usando las credenciales del QR de WooCommerce"
LOGIN_TOOLTIP_CONNECT_MANUAL = "Conectar con las credenciales introducidas manualmente"

# =============================================================================
# DataPage  (/data)
# =============================================================================

DATA_TITLE = "Datos de Productos"
DATA_SUBTITLE = "Consulta y filtra el catálogo de productos de tu tienda"
DATA_FILTER_DATE_LABEL = "Fechas:"
DATA_FILTER_DATE_FROM = "Desde"
DATA_FILTER_DATE_TO = "Hasta"
DATA_FILTER_PRICE_LABEL = "Precio:"
DATA_FILTER_PRICE_FROM = "Precio desde"
DATA_FILTER_PRICE_TO = "Precio hasta"
DATA_FILTER_PARENT_LABEL = "Filtrar por:"
DATA_FILTER_PARENT_ALL = "Todos los productos"
DATA_FILTER_PARENT_PLACEHOLDER = "Producto padre"
DATA_FILTER_ID_PLACEHOLDER = "Buscar por ID exacto"
DATA_FILTER_VARIATION_ALL = "Todas las variaciones"
DATA_FILTER_VARIATION_PLACEHOLDER = "Variación"
DATA_TABLE_COL_ID = "ID"
DATA_TABLE_COL_NAME = "Producto"
DATA_TABLE_COL_TYPE = "Tipo"
DATA_TABLE_COL_PRICE = "Precio"
DATA_TABLE_COL_DATE = "Fecha"
DATA_TOOLTIP_ANALYTICS = "Ver gráficos y análisis de ventas"
DATA_TOOLTIP_ORDERS = "Ver pedidos agrupados por estado"
DATA_TOOLTIP_DASHBOARD = "Volver al dashboard"
DATA_TOOLTIP_DATE_FROM = "Filtrar desde esta fecha"
DATA_TOOLTIP_DATE_TO = "Filtrar hasta esta fecha"
DATA_TOOLTIP_PREV_PAGE = "Página anterior"
DATA_TOOLTIP_NEXT_PAGE = "Página siguiente"
DATA_TOOLTIP_EXPORT_CSV = "Exportar productos visibles a CSV"

# =============================================================================
# AnalyticsPage  (/analytics)
# =============================================================================

ANALYTICS_TITLE = "Análisis de Ventas"
ANALYTICS_SUBTITLE = "Gráficos de ingresos, pedidos y productos de los últimos 30 días"
ANALYTICS_TOOLTIP_DATA = "Ver tabla de productos"
ANALYTICS_TOOLTIP_ORDERS = "Ver pedidos agrupados por estado"
ANALYTICS_TOOLTIP_DASHBOARD = "Volver al dashboard"
ANALYTICS_CHART_PRICES = "Ingresos por día"
ANALYTICS_CHART_TYPES = "Pedidos por estado"
ANALYTICS_CHART_DAILY = "Pedidos por día"
ANALYTICS_CHART_CATEGORIES = "Unidades vendidas por categoría"
ANALYTICS_CHART_PRICES_X = "Precio"
ANALYTICS_CHART_PRICES_Y = "Cantidad"
ANALYTICS_CHART_DAILY_X = "Fecha"
ANALYTICS_CHART_DAILY_Y = "Cantidad"

# =============================================================================
# DateRangePicker (componente)
# =============================================================================

DATE_PICKER_START_HINT = "Fecha de inicio"
DATE_PICKER_END_HINT = "Fecha de fin"
DATE_PICKER_START_HELP = "Selecciona la fecha de inicio"
DATE_PICKER_END_HELP = "Selecciona la fecha de fin"
DATE_PICKER_CONFIRM = "Seleccionar"
DATE_PICKER_CANCEL = "Cancelar"
DATE_PICKER_BUTTON = "Confirmar Rango"

# =============================================================================
# DashboardPage  (/dashboard)
# =============================================================================

DASHBOARD_TITLE = "Dashboard"
DASHBOARD_SUBTITLE = "Resumen de ventas de hoy, esta semana y este mes"
DASHBOARD_TOOLTIP_DATA = "Ver tabla de productos"
DASHBOARD_TOOLTIP_ANALYTICS = "Ver gráficos y análisis de ventas"
DASHBOARD_TOOLTIP_ORDERS = "Ver pedidos agrupados por estado"
DASHBOARD_TOOLTIP_STATUS_CARD = "Ver detalle de pedidos por estado"
DASHBOARD_KPI_TODAY = "Ventas hoy"
DASHBOARD_KPI_WEEK = "Ventas esta semana"
DASHBOARD_KPI_MONTH = "Ventas este mes"
DASHBOARD_KPI_TOP5 = "Top 5 productos"
DASHBOARD_KPI_LAST_SALE = "Última venta"
DASHBOARD_NO_SALES = "Sin ventas en este período"
DASHBOARD_LOADING = "Cargando datos…"
DASHBOARD_CURRENCY = "€"

# =============================================================================
# DataPage — paginación y exportar CSV
# =============================================================================

DATA_PAGINATION_PAGE = "Página"
DATA_PAGINATION_PREV = "Anterior"
DATA_PAGINATION_NEXT = "Siguiente"
DATA_EXPORT_CSV_BUTTON = "Exportar CSV"
DATA_EXPORT_CSV_SUCCESS = "CSV exportado correctamente."
DATA_EXPORT_CSV_ERROR = "Error al exportar el CSV."
DATA_EMPTY = "No se encontraron productos con los filtros aplicados."

# =============================================================================
# LoginPage — 3.1 mejoras
# =============================================================================

LOGIN_CONNECTING = "Conectando…"
LOGIN_URL_INVALID = "La URL debe empezar por https:// o http://"

# =============================================================================
# OrdersPage  (/orders)
# =============================================================================

ORDERS_TITLE = "Pedidos por Estado"
ORDERS_SUBTITLE = "Analiza y filtra todos los pedidos de tu tienda agrupados por estado"
ORDERS_TOOLTIP_DASHBOARD = "Volver al dashboard"
ORDERS_TOOLTIP_DATA = "Ver tabla de productos"
ORDERS_TOOLTIP_ANALYTICS = "Ver gráficos y análisis de ventas"
ORDERS_TOOLTIP_PREV_PAGE = "Página anterior"
ORDERS_TOOLTIP_NEXT_PAGE = "Página siguiente"

# KPI estados
ORDERS_STATUS_ALL = "Todos"
ORDERS_STATUS_COMPLETED = "Completados"
ORDERS_STATUS_PROCESSING = "En proceso"
ORDERS_STATUS_PENDING = "Pendientes"
ORDERS_STATUS_REFUNDED = "Devueltos"
ORDERS_STATUS_CANCELLED = "Cancelados"
ORDERS_STATUS_ON_HOLD = "En espera"
ORDERS_STATUS_FAILED = "Fallidos"

ORDERS_KPI_ORDERS = "pedidos"
ORDERS_KPI_REVENUE = "en ventas"

# Gráficos
ORDERS_CHART_BY_STATUS = "Pedidos por estado"
ORDERS_CHART_PRODUCTS_BY_STATUS = "Productos más vendidos por estado"
ORDERS_CHART_REVENUE_BY_STATUS = "Ingresos por estado"

# Filtros
ORDERS_FILTER_STATUS = "Estado de pedido"
ORDERS_FILTER_PRODUCT = "Producto"
ORDERS_FILTER_ALL_PRODUCTS = "Todos los productos"

# Tabla
ORDERS_TABLE_EMPTY = "No hay pedidos para los filtros seleccionados."
ORDERS_TABLE_COL_ID = "ID"
ORDERS_TABLE_COL_CLIENT = "Cliente"
ORDERS_TABLE_COL_STATUS = "Estado"
ORDERS_TABLE_COL_TOTAL = "Total"
ORDERS_TABLE_COL_DATE = "Fecha"
ORDERS_TABLE_COL_PRODUCTS = "Productos"

# Dashboard bloque estados
DASHBOARD_ORDERS_BY_STATUS = "Resumen por estado"

# Comparativas de períodos
DASHBOARD_VS_YESTERDAY = "vs ayer"
DASHBOARD_VS_LAST_WEEK = "vs semana anterior"
DASHBOARD_VS_LAST_MONTH = "vs mes anterior"

# =============================================================================
# Errores genéricos
# =============================================================================

ERROR_NO_CONNECTION = "Sin conexión con WooCommerce. Vuelve a iniciar sesión."
ERROR_NETWORK = "Error de red. Comprueba tu conexión a internet."
ERROR_GENERIC = "Ha ocurrido un error inesperado."
