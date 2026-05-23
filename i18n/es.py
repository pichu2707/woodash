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
DATA_SUBTITLE = "Consulta y filtra el catálogo de tu tienda"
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
ANALYTICS_SUBTITLE = "Ingresos, pedidos y productos — últimos 30 días"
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
ORDERS_SUBTITLE = "Pedidos de tu tienda agrupados por estado"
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
# GeminiPage  (/gemini)
# =============================================================================

GEMINI_TITLE = "Gemini AI"
GEMINI_SUBTITLE = "Análisis inteligente de tu tienda"

# API Key
GEMINI_APIKEY_LABEL = "API Key de Gemini"
GEMINI_APIKEY_HINT = "AIza..."
GEMINI_APIKEY_HELP = "Obtén tu clave gratuita en aistudio.google.com"
GEMINI_APIKEY_SAVE = "Guardar clave"
GEMINI_APIKEY_SAVED = "Clave guardada correctamente."
GEMINI_APIKEY_ERROR_EMPTY = "Introduce tu API Key antes de continuar."
GEMINI_APIKEY_ERROR_FORMAT = "El formato de la API Key no es válido. Debe empezar por AIza..."
GEMINI_APIKEY_CHANGE = "Cambiar clave API"

# Análisis automático
GEMINI_ANALYZE_BUTTON = "Analizar mis ventas"
GEMINI_ANALYZE_LOADING = "Analizando datos..."
GEMINI_ANALYZE_TOOLTIP = "Obtener análisis automático de tus ventas con IA"

# Chat
GEMINI_CHAT_HINT = "Pregunta algo sobre tus ventas..."
GEMINI_CHAT_SEND_TOOLTIP = "Enviar pregunta"
GEMINI_CHAT_LOADING = "Pensando..."
GEMINI_CHAT_CLEAR = "Nueva conversación"
GEMINI_CHAT_CLEAR_TOOLTIP = "Borrar historial y empezar de nuevo"
GEMINI_CHAT_WELCOME = (
    "Hola, soy tu asistente de ventas con IA.\n\n"
    "Pulsa «Analizar mis ventas» para obtener un análisis automático, "
    "o escríbeme una pregunta directamente.\n\n"
    "Ejemplos:\n"
    "• ¿Cuál es mi producto más rentable?\n"
    "• ¿Cuánto he vendido esta semana?\n"
    "• ¿Qué productos tienen poca salida?\n"
    "• ¿Cómo van mis ventas respecto al mes pasado?"
)

GEMINI_ERROR_NO_DATA = "No hay datos de ventas disponibles. Espera a que el dashboard cargue."
GEMINI_ERROR_NO_KEY = "Introduce tu API Key para usar el asistente."

# Dashboard button
DASHBOARD_GEMINI_BUTTON = "Analizar con IA"
DASHBOARD_GEMINI_TOOLTIP = "Analizar ventas con Gemini AI"

# =============================================================================
# HelpPage  (/help)
# =============================================================================

HELP_TITLE = "Ayuda"
HELP_SUBTITLE = "Guía rápida de WooDash"

# Sección Dashboard
HELP_SECTION_DASHBOARD = "Dashboard"
HELP_SECTION_DASHBOARD_BODY = (
    "Muestra un resumen de las ventas de tu tienda en tres períodos: "
    "hoy, esta semana y este mes.\n\n"
    "Cada tarjeta incluye el importe total, el número de pedidos y una "
    "comparativa con el período anterior (↑ sube, ↓ baja).\n\n"
    "También verás un resumen de pedidos por estado, la última venta "
    "recibida y el Top 5 de productos más vendidos."
)

# Sección Productos
HELP_SECTION_PRODUCTS = "Productos"
HELP_SECTION_PRODUCTS_BODY = (
    "Muestra el catálogo completo de productos de tu tienda.\n\n"
    "Puedes filtrar por rango de fechas, rango de precio, producto padre "
    "y variación. Los filtros funcionan en cascada: al seleccionar un "
    "producto padre se cargan sus variaciones automáticamente.\n\n"
    "Usa 'Exportar CSV' para descargar los productos visibles en ese momento."
)

# Sección Pedidos
HELP_SECTION_ORDERS = "Pedidos"
HELP_SECTION_ORDERS_BODY = (
    "Muestra todos los pedidos agrupados por estado.\n\n"
    "Estados más comunes:\n"
    "• Completado — el pedido se ha entregado y pagado\n"
    "• En proceso — pago recibido, preparando envío\n"
    "• Pendiente — esperando confirmación de pago\n"
    "• En espera — en espera de acción manual\n"
    "• Devuelto — el cliente ha solicitado devolución\n"
    "• Cancelado — cancelado por el cliente o la tienda\n\n"
    "Puedes filtrar por estado y por producto para ver qué se vende más "
    "en cada situación."
)

# Sección Analíticas
HELP_SECTION_ANALYTICS = "Analíticas"
HELP_SECTION_ANALYTICS_BODY = (
    "Muestra cuatro gráficos con los datos de los últimos 30 días:\n\n"
    "• Ingresos por día — barras con el importe facturado cada día\n"
    "• Pedidos por día — evolución del número de pedidos\n"
    "• Pedidos por estado — distribución en gráfico circular\n"
    "• Unidades vendidas por categoría — qué categorías venden más"
)

# Sección Conexión
HELP_SECTION_CONNECTION = "Conexión con WooCommerce"
HELP_SECTION_CONNECTION_BODY = (
    "Para conectar WooDash necesitas tres datos de tu tienda:\n\n"
    "1. URL de la tienda — por ejemplo: https://mitienda.com\n\n"
    "2. Consumer Key y Consumer Secret — se generan en:\n"
    "   WooCommerce → Ajustes → Avanzado → API REST → Añadir clave\n\n"
    "Si tienes el QR de WooCommerce, escanéalo con la cámara del móvil "
    "y pega el texto en el campo QR.\n\n"
    "Pulsa «¿Cómo obtener las claves API?» en la pantalla de inicio "
    "para ver la guía paso a paso."
)

HELP_TOOLTIP = "Ayuda y guía de uso"

# =============================================================================
# SetupPage  (/setup) — guía visual de conexión
# =============================================================================

SETUP_TITLE = "Cómo conectar WooDash"
SETUP_SUBTITLE = "Sigue estos pasos para conectar tu tienda WooCommerce"
SETUP_TOOLTIP_BACK = "Volver al inicio"
SETUP_BUTTON_GO_LOGIN = "Ir a conectar"

SETUP_STEP1_TITLE = "Entra en tu WordPress"
SETUP_STEP1_BODY = (
    "Abre el panel de administración de tu tienda WordPress.\n"
    "Normalmente la dirección es:\n"
    "https://tutienda.com/wp-admin"
)

SETUP_STEP2_TITLE = "Ve a la configuración de WooCommerce"
SETUP_STEP2_BODY = (
    "En el menú lateral busca:\n"
    "WooCommerce → Ajustes → Avanzado → API REST"
)

SETUP_STEP3_TITLE = "Crea una clave API"
SETUP_STEP3_BODY = (
    "Pulsa en «Añadir clave».\n\n"
    "Rellena los campos:\n"
    "• Descripción: WooDash (o el nombre que quieras)\n"
    "• Usuario: tu usuario administrador\n"
    "• Permisos: Lectura\n\n"
    "Pulsa «Generar clave API»."
)

SETUP_STEP4_TITLE = "Guarda las claves"
SETUP_STEP4_BODY = (
    "WooCommerce te mostrará dos claves:\n\n"
    "• Consumer Key — empieza por ck_...\n"
    "• Consumer Secret — empieza por cs_...\n\n"
    "También verás un código QR. Puedes escanearlo con la "
    "cámara del móvil y pegar el texto directamente en WooDash."
)

SETUP_STEP5_TITLE = "Conecta en WooDash"
SETUP_STEP5_BODY = (
    "Vuelve a WooDash e introduce:\n\n"
    "• URL de la tienda: https://tutienda.com\n"
    "• Pega el QR en el campo «QR de WooCommerce»\n\n"
    "O si prefieres introducirlo manualmente, usa los campos "
    "«API Key» y «API Secret» de la sección inferior."
)

SETUP_NOTE_TITLE = "Importante"
SETUP_NOTE_BODY = (
    "Guarda las claves en un lugar seguro. WooCommerce solo "
    "las muestra una vez. Si las pierdes tendrás que generar unas nuevas."
)

# =============================================================================
# AppDrawer — menú lateral de navegación
# =============================================================================

DRAWER_SECTION_NAV = "Navegación"
DRAWER_SECTION_TOOLS = "Herramientas"
DRAWER_SECTION_SUPPORT = "Soporte"

DRAWER_ITEM_DASHBOARD = "Dashboard"
DRAWER_ITEM_ANALYTICS = "Analíticas"
DRAWER_ITEM_PRODUCTS = "Productos"
DRAWER_ITEM_ORDERS = "Pedidos"
DRAWER_ITEM_GEMINI = "Gemini AI"
DRAWER_ITEM_GEMINI_SOON = "Próximamente"
DRAWER_ITEM_HELP = "Ayuda"

DRAWER_TOOLTIP_OPEN = "Menú de navegación"

# =============================================================================
# Errores genéricos
# =============================================================================

ERROR_NO_CONNECTION = "Sin conexión con WooCommerce. Vuelve a iniciar sesión."
ERROR_NETWORK = "Error de red. Comprueba tu conexión a internet."
ERROR_GENERIC = "Ha ocurrido un error inesperado. Inténtalo de nuevo."

# Errores de conexión amigables
ERROR_FRIENDLY_NO_INTERNET = "Sin conexión a internet. Comprueba tu WiFi o datos móviles."
ERROR_FRIENDLY_TIMEOUT = "La tienda tarda demasiado en responder. Inténtalo de nuevo."
ERROR_FRIENDLY_SSL = "Error de seguridad con la tienda. Comprueba que la URL empieza por https://"
ERROR_FRIENDLY_WRONG_CREDENTIALS = "Usuario o contraseña incorrectos. Revisa la Consumer Key y el Consumer Secret en WooCommerce."
ERROR_FRIENDLY_NOT_FOUND = "No se encontró la tienda. Comprueba que la URL es correcta."
ERROR_FRIENDLY_SERVER = "La tienda ha devuelto un error. Puede estar en mantenimiento."
ERROR_FRIENDLY_FORBIDDEN = "Sin permisos. Asegúrate de que las claves API tienen permiso de lectura."
ERROR_FRIENDLY_PARSE = "La tienda ha devuelto una respuesta inesperada. Comprueba que es una tienda WooCommerce."
