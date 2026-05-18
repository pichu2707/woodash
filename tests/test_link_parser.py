"""
Tests unitarios para services/link_parser.py.

Cubre:
- parse_connection_link(): casos válidos, errores de formato,
  parámetros faltantes, scheme/host incorrectos.
- build_connection_link(): genera el link correcto y es reversible.
"""

from __future__ import annotations

import pytest

from services.link_parser import LinkParseError, build_connection_link, parse_connection_link
from services.woocommerce_service import WooCredentials

# ---------------------------------------------------------------------------
# parse_connection_link — casos válidos
# ---------------------------------------------------------------------------


class TestParseConnectionLinkValid:
    def test_full_valid_link(self) -> None:
        """Parsea un link completo y bien formado."""
        link = "woodash://connect?url=https://tienda.com&key=ck_abc123&secret=cs_xyz456"
        result = parse_connection_link(link)
        assert result.credentials.url == "https://tienda.com"
        assert result.credentials.consumer_key == "ck_abc123"
        assert result.credentials.consumer_secret == "cs_xyz456"

    def test_strips_whitespace(self) -> None:
        """Ignora espacios al inicio y al final del link."""
        link = "  woodash://connect?url=https://t.com&key=ck_k&secret=cs_s  "
        result = parse_connection_link(link)
        assert result.credentials.url == "https://t.com"

    def test_http_url_accepted(self) -> None:
        """Acepta URLs con http:// además de https://."""
        link = "woodash://connect?url=http://tienda-local.com&key=ck_k&secret=cs_s"
        result = parse_connection_link(link)
        assert result.credentials.url == "http://tienda-local.com"

    def test_connect_prefix_auto_added(self) -> None:
        """Añade el scheme si el usuario pegó solo 'connect?...'."""
        link = "connect?url=https://t.com&key=ck_k&secret=cs_s"
        result = parse_connection_link(link)
        assert result.credentials.url == "https://t.com"

    def test_returns_parsed_link_with_credentials(self) -> None:
        """El resultado contiene un objeto WooCredentials."""
        link = "woodash://connect?url=https://t.com&key=ck_k&secret=cs_s"
        result = parse_connection_link(link)
        assert isinstance(result.credentials, WooCredentials)


# ---------------------------------------------------------------------------
# parse_connection_link — casos de error
# ---------------------------------------------------------------------------


class TestParseConnectionLinkErrors:
    def test_empty_string_raises(self) -> None:
        """Un string vacío lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="vacío"):
            parse_connection_link("")

    def test_whitespace_only_raises(self) -> None:
        """Un string solo con espacios lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="vacío"):
            parse_connection_link("   ")

    def test_wrong_scheme_raises(self) -> None:
        """Un scheme distinto de 'woodash' lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="Scheme incorrecto"):
            parse_connection_link("https://connect?url=https://t.com&key=ck_k&secret=cs_s")

    def test_wrong_host_raises(self) -> None:
        """Un host distinto de 'connect' lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="Acción desconocida"):
            parse_connection_link("woodash://other?url=https://t.com&key=ck_k&secret=cs_s")

    def test_missing_url_raises(self) -> None:
        """Falta el parámetro 'url' lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="url"):
            parse_connection_link("woodash://connect?key=ck_k&secret=cs_s")

    def test_missing_key_raises(self) -> None:
        """Falta el parámetro 'key' lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="key"):
            parse_connection_link("woodash://connect?url=https://t.com&secret=cs_s")

    def test_missing_secret_raises(self) -> None:
        """Falta el parámetro 'secret' lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="secret"):
            parse_connection_link("woodash://connect?url=https://t.com&key=ck_k")

    def test_url_without_http_raises(self) -> None:
        """Una URL sin http:// ni https:// lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="http"):
            parse_connection_link("woodash://connect?url=tienda.com&key=ck_k&secret=cs_s")

    def test_key_without_ck_prefix_raises(self) -> None:
        """Una Consumer Key sin prefijo 'ck_' lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="ck_"):
            parse_connection_link(
                "woodash://connect?url=https://t.com&key=invalid_key&secret=cs_s"
            )

    def test_secret_without_cs_prefix_raises(self) -> None:
        """Un Consumer Secret sin prefijo 'cs_' lanza LinkParseError."""
        with pytest.raises(LinkParseError, match="cs_"):
            parse_connection_link(
                "woodash://connect?url=https://t.com&key=ck_k&secret=invalid_secret"
            )


# ---------------------------------------------------------------------------
# build_connection_link
# ---------------------------------------------------------------------------


class TestBuildConnectionLink:
    def test_builds_correct_scheme(self) -> None:
        """El link generado empieza con woodash://connect."""
        creds = WooCredentials("https://t.com", "ck_x", "cs_y")
        link = build_connection_link(creds)
        assert link.startswith("woodash://connect?")

    def test_contains_all_params(self) -> None:
        """El link contiene los tres parámetros."""
        creds = WooCredentials("https://t.com", "ck_x", "cs_y")
        link = build_connection_link(creds)
        assert "url=" in link
        assert "key=" in link
        assert "secret=" in link

    def test_roundtrip_parse_build(self) -> None:
        """build -> parse es una operación reversible."""
        original = WooCredentials("https://tienda.com", "ck_abc123", "cs_xyz456")
        link = build_connection_link(original)
        restored = parse_connection_link(link).credentials
        assert restored == original

    def test_url_is_encoded(self) -> None:
        """Las URLs con caracteres especiales se encodean correctamente."""
        creds = WooCredentials("https://tienda.com/shop?ref=1", "ck_x", "cs_y")
        link = build_connection_link(creds)
        # El link parseado debe recuperar la URL original
        restored = parse_connection_link(link).credentials
        assert restored.url == "https://tienda.com/shop?ref=1"
