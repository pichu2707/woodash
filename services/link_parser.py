"""
Módulo de parseo de links de conexión rápida de WooDash.

Interpreta el formato ``woodash://connect?url=...&key=...&secret=...``
que WordPress, un plugin o un correo electrónico pueden generar para
que el administrador de la tienda lo comparta con la app sin tener que
copiar tres campos manualmente.

Formato del link
----------------
    woodash://connect?url=<URL_TIENDA>&key=<CONSUMER_KEY>&secret=<CONSUMER_SECRET>

Ejemplo
-------
    woodash://connect?url=https://mitienda.com&key=ck_abc123&secret=cs_xyz456

El scheme ``woodash://`` es el identificador de la app. Los parámetros
son siempre los mismos tres y todos son obligatorios.

Generación en WordPress (PHP)
-----------------------------
Snippet mínimo para añadir en ``functions.php`` o en un plugin:

    function woodash_connection_link() {
        $url    = get_site_url();
        $key    = 'ck_TU_CONSUMER_KEY';
        $secret = 'cs_TU_CONSUMER_SECRET';
        return 'woodash://connect'
            . '?url='    . urlencode($url)
            . '&key='    . urlencode($key)
            . '&secret=' . urlencode($secret);
    }

Seguridad
---------
El link contiene las credenciales en texto plano. Medidas recomendadas:
- Compartir solo por canales cifrados (email con TLS, mensaje privado).
- Usar credenciales con permiso de **solo lectura** en WooCommerce.
- No publicar el link en lugares públicos.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

from services.woocommerce_service import WooCredentials

# Scheme registrado para la app
_WOODASH_SCHEME = "woodash"
_WOODASH_HOST = "connect"


@dataclass(frozen=True)
class ParsedLink:
    """
    Resultado del parseo de un link de conexión rápida.

    Attributes:
        credentials: Credenciales extraídas del link, listas para usar
                     en ``WooCommerceService.connect``.
    """

    credentials: WooCredentials


class LinkParseError(ValueError):
    """
    Se lanza cuando el link no tiene el formato esperado o faltan parámetros.

    Hereda de ``ValueError`` para que el llamador pueda capturarla junto
    con otros errores de validación de entrada.
    """


def parse_connection_link(raw: str) -> ParsedLink:
    """
    Parsea un link de conexión rápida y devuelve las credenciales.

    Acepta el link con o sin espacios en los extremos y con o sin
    el prefijo ``woodash://`` escrito por el usuario a mano.

    Args:
        raw: Texto bruto pegado por el usuario. Se limpia automáticamente.

    Returns:
        ``ParsedLink`` con las credenciales extraídas.

    Raises:
        LinkParseError: Si el scheme no es ``woodash``, el host no es
            ``connect``, o falta alguno de los tres parámetros obligatorios
            (``url``, ``key``, ``secret``).

    Examples:
        >>> result = parse_connection_link(
        ...     "woodash://connect?url=https://tienda.com&key=ck_x&secret=cs_y"
        ... )
        >>> result.credentials.url
        'https://tienda.com'
    """
    link = raw.strip()

    if not link:
        raise LinkParseError("El link está vacío.")

    # Añadir scheme si el usuario pegó solo la parte de query
    if link.startswith("connect?"):
        link = f"{_WOODASH_SCHEME}://{link}"

    try:
        parsed = urlparse(link)
    except Exception as exc:
        raise LinkParseError(f"No se pudo interpretar el link: {exc}") from exc

    # Validar scheme
    if parsed.scheme.lower() != _WOODASH_SCHEME:
        raise LinkParseError(
            f"Scheme incorrecto: «{parsed.scheme}». "
            f"El link debe empezar por «{_WOODASH_SCHEME}://»."
        )

    # Validar host (acción)
    if parsed.netloc.lower() != _WOODASH_HOST:
        raise LinkParseError(
            f"Acción desconocida: «{parsed.netloc}». Se esperaba «{_WOODASH_HOST}»."
        )

    # Extraer parámetros — parse_qs devuelve listas
    params = parse_qs(parsed.query, keep_blank_values=False)

    def _require(name: str) -> str:
        values = params.get(name)
        if not values or not values[0].strip():
            raise LinkParseError(f"Falta el parámetro obligatorio «{name}» en el link.")
        return values[0].strip()

    url = _require("url")
    key = _require("key")
    secret = _require("secret")

    # Validaciones básicas de formato
    if not url.startswith(("http://", "https://")):
        raise LinkParseError(
            f"La URL de la tienda debe empezar por http:// o https://. Recibido: «{url[:40]}»"
        )
    if not key.startswith("ck_"):
        raise LinkParseError(
            "La Consumer Key debe empezar por «ck_». "
            "Comprueba que el link fue generado desde WooCommerce."
        )
    if not secret.startswith("cs_"):
        raise LinkParseError(
            "El Consumer Secret debe empezar por «cs_». "
            "Comprueba que el link fue generado desde WooCommerce."
        )

    return ParsedLink(
        credentials=WooCredentials(
            url=url,
            consumer_key=key,
            consumer_secret=secret,
        )
    )


def parse_qr_text(raw: str) -> WooCredentials:
    """
    Parsea el texto del QR de WooCommerce con formato ``ck_...|cs_...``.

    WooCommerce genera un QR cuyo contenido es simplemente la Consumer Key
    y el Consumer Secret separados por ``|``, sin URL ni scheme adicional.

    Args:
        raw: Texto pegado por el usuario. Se limpia automáticamente.

    Returns:
        ``WooCredentials`` con ``consumer_key`` y ``consumer_secret`` rellenos.
        La URL se deja vacía — el usuario la introduce por separado.

    Raises:
        LinkParseError: Si el texto no contiene ``|``, o las partes no tienen
            el formato ``ck_...`` y ``cs_...`` esperado.

    Examples:
        >>> creds = parse_qr_text("ck_171288d2e854|cs_cf359ff02f48")
        >>> creds.consumer_key
        'ck_171288d2e854'
    """
    text = raw.strip()
    if not text:
        raise LinkParseError("El texto está vacío.")

    if "|" not in text:
        raise LinkParseError(
            "Formato de QR no reconocido. Se esperaba «ck_...|cs_...»."
        )

    parts = text.split("|", maxsplit=1)
    key = parts[0].strip()
    secret = parts[1].strip()

    if not key.startswith("ck_"):
        raise LinkParseError(
            f"La Consumer Key debe empezar por «ck_». Recibido: «{key[:20]}»"
        )
    if not secret.startswith("cs_"):
        raise LinkParseError(
            f"El Consumer Secret debe empezar por «cs_». Recibido: «{secret[:20]}»"
        )

    return WooCredentials(url="", consumer_key=key, consumer_secret=secret)


def build_connection_link(credentials: WooCredentials) -> str:
    """
    Genera un link de conexión rápida a partir de unas credenciales.

    Útil para que la app pueda mostrar su propio link y el usuario
    lo comparta con otro dispositivo.

    Args:
        credentials: Credenciales de la tienda WooCommerce.

    Returns:
        Link en formato ``woodash://connect?url=...&key=...&secret=...``.

    Example:
        >>> from services.woocommerce_service import WooCredentials
        >>> creds = WooCredentials("https://t.com", "ck_x", "cs_y")
        >>> build_connection_link(creds)
        'woodash://connect?url=https%3A%2F%2Ft.com&key=ck_x&secret=cs_y'
    """
    from urllib.parse import quote

    return (
        f"{_WOODASH_SCHEME}://{_WOODASH_HOST}"
        f"?url={quote(credentials.url, safe='')}"
        f"&key={quote(credentials.consumer_key, safe='')}"
        f"&secret={quote(credentials.consumer_secret, safe='')}"
    )
