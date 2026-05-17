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

# =============================================================================
# LoginPage  (/))
# =============================================================================

LOGIN_TITLE = "Conexión WooCommerce"
LOGIN_FIELD_URL = "URL de la tienda"
LOGIN_FIELD_KEY = "API Key"
LOGIN_FIELD_SECRET = "API Secret"
LOGIN_BUTTON = "Conectar"
LOGIN_SUCCESS = "¡Conexión exitosa!"
LOGIN_ERROR_EMPTY = "Por favor, completa todos los campos."
LOGIN_ERROR_CONNECTION = "No se pudo conectar. Comprueba la URL y las credenciales."

# -- Conexión rápida por link --------------------------------------------------
LOGIN_LINK_SECTION_TITLE = "Conexión rápida"
LOGIN_LINK_SECTION_SUBTITLE = (
    "Pega el link que te generó WordPress o que recibiste por correo."
)
LOGIN_LINK_FIELD_HINT = "woodash://connect?url=...&key=...&secret=..."
LOGIN_LINK_BUTTON = "Conectar con link"
LOGIN_LINK_SUCCESS = "Link válido. Conectando…"
LOGIN_LINK_ERROR_FORMAT = "El link no tiene el formato correcto."
LOGIN_LINK_ERROR_EMPTY = "Pega el link antes de continuar."

LOGIN_DIVIDER_MANUAL = "o introduce los datos manualmente"

# -- Compartir link (para mostrar el link propio) -----------------------------
LOGIN_SHARE_TITLE = "Compartir conexión"
LOGIN_SHARE_SUBTITLE = "Copia este link para conectar otro dispositivo."
LOGIN_SHARE_COPY_BUTTON = "Copiar link"
LOGIN_SHARE_COPIED = "Link copiado al portapapeles."

# =============================================================================
# DataPage  (/data)
# =============================================================================

DATA_TITLE = "Datos de Productos"
DATA_FILTER_DATE_LABEL = "Fechas:"
DATA_FILTER_DATE_FROM = "Desde"
DATA_FILTER_DATE_TO = "Hasta"
DATA_FILTER_PRICE_LABEL = "Precio:"
DATA_FILTER_PRICE_FROM = "Precio desde"
DATA_FILTER_PRICE_TO = "Precio hasta"
DATA_FILTER_PARENT_LABEL = "Filtrar por:"
DATA_FILTER_PARENT_ALL = "Todos los productos"
DATA_FILTER_PARENT_PLACEHOLDER = "Producto padre"
DATA_TABLE_COL_ID = "ID"
DATA_TABLE_COL_NAME = "Producto"
DATA_TABLE_COL_TYPE = "Tipo"
DATA_TABLE_COL_PRICE = "Precio"
DATA_TABLE_COL_DATE = "Fecha"
DATA_TOOLTIP_ANALYTICS = "Ver Análisis"

# =============================================================================
# AnalyticsPage  (/analytics)
# =============================================================================

ANALYTICS_TITLE = "Análisis de Ventas"
ANALYTICS_TOOLTIP_DATA = "Ver Datos"
ANALYTICS_CHART_PRICES = "Distribución de Precios"
ANALYTICS_CHART_TYPES = "Tipos de Productos"
ANALYTICS_CHART_DAILY = "Productos por Día"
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
# Errores genéricos
# =============================================================================

ERROR_NO_CONNECTION = "Sin conexión con WooCommerce. Vuelve a iniciar sesión."
ERROR_NETWORK = "Error de red. Comprueba tu conexión a internet."
ERROR_GENERIC = "Ha ocurrido un error inesperado."
