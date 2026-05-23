"""
Servicio de integración con Google Gemini AI.

Encapsula toda la comunicación con la API de Gemini.
Recibe los datos de la tienda WooCommerce y los transforma
en contexto para que Gemini pueda responder preguntas sobre ventas.

Uso
---
    service = GeminiService(api_key="AIza...")
    response = await service.analyze(store_context)
    response = await service.chat(store_context, "¿Cuál es mi producto más vendido?")
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Any

log = logging.getLogger("woodash")

_MODEL = "gemini-2.0-flash"

_SYSTEM_PROMPT = """Eres un asistente experto en análisis de ventas para tiendas WooCommerce.
Tienes acceso a los datos reales de la tienda del usuario.
Responde siempre en español, de forma clara y concisa.
Usa datos concretos cuando los tengas disponibles.
Si detectas tendencias positivas o negativas, indícalas con claridad.
No inventes datos que no estén en el contexto proporcionado.
Cuando hagas listas, usa viñetas o números para que sea fácil de leer en móvil."""


# ---------------------------------------------------------------------------
# Contexto de la tienda
# ---------------------------------------------------------------------------


@dataclass
class StoreContext:
    """
    Datos de la tienda que se envían a Gemini como contexto.

    Attributes:
        today_total: Importe de ventas hoy.
        today_orders: Número de pedidos hoy.
        week_total: Importe de ventas esta semana.
        week_orders: Número de pedidos esta semana.
        month_total: Importe de ventas este mes.
        month_orders: Número de pedidos este mes.
        prev_day_total: Importe de ventas ayer.
        prev_week_total: Importe de ventas semana anterior.
        prev_month_total: Importe de ventas mes anterior.
        top_products: Lista de (nombre, unidades) top 5 productos.
        orders_by_status: Diccionario {estado: (num_pedidos, importe)}.
        store_url: URL de la tienda.
        today: Fecha de hoy.
    """

    today_total: float = 0.0
    today_orders: int = 0
    week_total: float = 0.0
    week_orders: int = 0
    month_total: float = 0.0
    month_orders: int = 0
    prev_day_total: float = 0.0
    prev_week_total: float = 0.0
    prev_month_total: float = 0.0
    top_products: list[tuple[str, int]] = field(default_factory=list)
    orders_by_status: dict[str, tuple[int, float]] = field(default_factory=dict)
    store_url: str = ""
    today: date = field(default_factory=date.today)

    def to_prompt(self) -> str:
        """Serializa el contexto a texto para el prompt de Gemini."""

        def _pct(current: float, previous: float) -> str:
            if previous == 0:
                return "sin datos del período anterior"
            pct = ((current - previous) / previous) * 100
            sign = "+" if pct >= 0 else ""
            return f"{sign}{pct:.1f}% vs período anterior"

        lines = [
            f"DATOS DE LA TIENDA — {self.today.strftime('%d/%m/%Y')}",
            f"URL: {self.store_url or 'no disponible'}",
            "",
            "VENTAS:",
            f"- Hoy: {self.today_total:.2f}€ ({self.today_orders} pedidos) — {_pct(self.today_total, self.prev_day_total)}",
            f"- Esta semana: {self.week_total:.2f}€ ({self.week_orders} pedidos) — {_pct(self.week_total, self.prev_week_total)}",
            f"- Este mes: {self.month_total:.2f}€ ({self.month_orders} pedidos) — {_pct(self.month_total, self.prev_month_total)}",
        ]

        if self.top_products:
            lines += ["", "TOP PRODUCTOS MÁS VENDIDOS (este mes):"]
            for i, (name, qty) in enumerate(self.top_products[:5], 1):
                lines.append(f"{i}. {name} — {qty} unidades")

        if self.orders_by_status:
            lines += ["", "PEDIDOS POR ESTADO (últimos 30 días):"]
            for status, (count, total) in self.orders_by_status.items():
                lines.append(f"- {status}: {count} pedidos ({total:.2f}€)")

        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Excepciones
# ---------------------------------------------------------------------------


class GeminiError(Exception):
    """Error en la comunicación con la API de Gemini."""


class GeminiAuthError(GeminiError):
    """API Key inválida o sin permisos."""


# ---------------------------------------------------------------------------
# Servicio
# ---------------------------------------------------------------------------


class GeminiService:
    """
    Cliente de la API de Gemini para análisis de ventas.

    Args:
        api_key: API Key de Google Generative AI.
    """

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key
        self._history: list[Any] = []

    @classmethod
    def validate_key_format(cls, api_key: str) -> bool:
        """Valida el formato básico de una API Key de Gemini."""
        key = api_key.strip()
        return len(key) > 20 and key.startswith("AIza")

    def clear_history(self) -> None:
        """Limpia el historial de conversación."""
        self._history = []

    async def analyze(self, context: StoreContext) -> str:
        """
        Genera un análisis automático de los datos de la tienda.

        Args:
            context: Datos actuales de la tienda.

        Returns:
            Análisis en texto natural en español.

        Raises:
            GeminiAuthError: Si la API Key es inválida.
            GeminiError: Si hay un error en la comunicación.
        """
        prompt = (
            f"{context.to_prompt()}\n\n"
            "Analiza estos datos de ventas y dame:\n"
            "1. Un resumen ejecutivo de la situación actual\n"
            "2. Las tendencias más destacadas (positivas y negativas)\n"
            "3. Los productos con mejor y peor rendimiento\n"
            "4. Una recomendación concreta para mejorar las ventas"
        )
        return await self._send(prompt, context)

    async def chat(self, context: StoreContext, question: str) -> str:
        """
        Responde una pregunta del usuario sobre sus datos de ventas.

        Mantiene el historial de conversación para dar respuestas coherentes.

        Args:
            context: Datos actuales de la tienda.
            question: Pregunta del usuario.

        Returns:
            Respuesta de Gemini en español.

        Raises:
            GeminiAuthError: Si la API Key es inválida.
            GeminiError: Si hay un error en la comunicación.
        """
        return await self._send(question, context)

    async def _send(self, message: str, context: StoreContext) -> str:
        """Envía un mensaje a Gemini y devuelve la respuesta."""
        try:
            from google import genai
            from google.genai import types
        except ImportError:
            raise GeminiError(
                "La librería google-genai no está instalada. "
                "Ejecuta: uv add google-genai"
            )

        try:
            def _call() -> str:
                client = genai.Client(api_key=self._api_key)

                # Construir historial con contexto en el primer mensaje
                if not self._history:
                    self._history = [
                        types.Content(
                            role="user",
                            parts=[types.Part(text=f"Aquí están los datos de mi tienda:\n\n{context.to_prompt()}")],
                        ),
                        types.Content(
                            role="model",
                            parts=[types.Part(text="Perfecto, tengo todos los datos de tu tienda. ¿En qué puedo ayudarte?")],
                        ),
                    ]

                # Añadir mensaje actual al historial
                self._history.append(
                    types.Content(
                        role="user",
                        parts=[types.Part(text=message)],
                    )
                )

                response = client.models.generate_content(
                    model=_MODEL,
                    contents=self._history,
                    config=types.GenerateContentConfig(
                        system_instruction=_SYSTEM_PROMPT,
                    ),
                )

                reply = response.text

                # Guardar respuesta en historial
                self._history.append(
                    types.Content(
                        role="model",
                        parts=[types.Part(text=reply)],
                    )
                )

                return reply

            return await asyncio.to_thread(_call)

        except Exception as exc:
            err = str(exc).lower()
            log.error(f"GeminiService._send error: {type(exc).__name__}: {exc}")
            if "api_key" in err or "api key" in err or "invalid" in err or "401" in err or "permission" in err:
                raise GeminiAuthError(
                    "API Key inválida. Comprueba que la has copiado correctamente desde aistudio.google.com"
                )
            if "quota" in err or "429" in err or "resource_exhausted" in err:
                raise GeminiError("Has alcanzado el límite de uso de la API. Inténtalo en unos minutos.")
            if "network" in err or "connection" in err or "timeout" in err:
                raise GeminiError("Error de red al conectar con Gemini. Comprueba tu conexión a internet.")
            raise GeminiError(f"Error al comunicarse con Gemini: {exc}")
