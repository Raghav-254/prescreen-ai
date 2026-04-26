"""Thin Bolna HTTP client.

Wrapper around Bolna's outbound-call endpoint. Named field shapes and exact
endpoint paths may need a small tweak once verified against Bolna's live API
docs; the intent and call site stay stable.

Exposes a `VoiceProvider` protocol per design_doc §3.2 N30 so a second
provider (Vapi, Retell) can be swapped in by writing a new adapter.
"""
from __future__ import annotations

from typing import Any, Protocol

import httpx

from app.config import settings
from app.logging import get_logger

log = get_logger("bolna")


class VoiceProviderError(Exception):
    """Raised when the voice provider rejects or fails to place a call."""


class VoiceProvider(Protocol):
    async def place_call(self, phone: str, context: dict[str, Any]) -> str:
        """Place an outbound call. Returns the provider's call_id."""
        ...


class BolnaClient:
    def __init__(
        self,
        api_key: str | None = None,
        agent_id: str | None = None,
        api_base: str | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.api_key = api_key or settings.bolna_api_key
        self.agent_id = agent_id or settings.bolna_agent_id
        self.api_base = (api_base or settings.bolna_api_base).rstrip("/")
        self.timeout = timeout

    def _require_credentials(self) -> None:
        if not self.api_key:
            raise VoiceProviderError(
                "BOLNA_API_KEY is not configured. Set it in .env before triggering calls."
            )
        if not self.agent_id:
            raise VoiceProviderError(
                "BOLNA_AGENT_ID is not configured. Set it in .env before triggering calls."
            )

    async def place_call(self, phone: str, context: dict[str, Any]) -> str:
        self._require_credentials()

        payload = {
            "agent_id": self.agent_id,
            "recipient_phone_number": phone,
            "user_data": context,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        url = f"{self.api_base}/call"

        log.info("bolna.place_call.attempt", url=url, agent_id=self.agent_id)

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload, headers=headers)
        except httpx.RequestError as exc:
            log.error("bolna.place_call.network_error", error=str(exc))
            raise VoiceProviderError(f"Bolna network error: {exc}") from exc

        if response.status_code >= 400:
            log.error(
                "bolna.place_call.http_error",
                status=response.status_code,
                body=response.text[:500],
            )
            raise VoiceProviderError(
                f"Bolna returned {response.status_code}: {response.text[:200]}"
            )

        data: dict[str, Any] = response.json()
        # Bolna's documented field is `execution_id`; keep fallbacks in case their response
        # shape varies across account types.
        call_id = (
            data.get("execution_id")
            or data.get("id")
            or data.get("call_id")
            or (data.get("data") or {}).get("execution_id")
            or (data.get("data") or {}).get("call_id")
        )
        if not call_id:
            log.error("bolna.place_call.missing_execution_id", body=data)
            raise VoiceProviderError(f"Bolna response missing execution_id: {data}")

        log.info("bolna.place_call.success", execution_id=call_id)
        return str(call_id)


def get_voice_provider() -> VoiceProvider:
    """Factory hook. Swap to Vapi/Retell by returning a different adapter here."""
    return BolnaClient()
