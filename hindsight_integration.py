"""Small, UI-independent adapter for Reality Check's Hindsight memory bank."""

from __future__ import annotations

from typing import Any

from hindsight_client import Hindsight


class HindsightOperationError(RuntimeError):
    """A Hindsight API request failed."""


class HindsightUnavailable(HindsightOperationError):
    """The Hindsight API could not be reached before the request timed out."""


class HindsightDecisionMemory:
    def __init__(
        self,
        base_url: str,
        bank_id: str,
        timeout: float = 20.0,
        *,
        client: Any | None = None,
    ) -> None:
        if not base_url.strip():
            raise ValueError("base_url must not be empty")
        if not bank_id.strip():
            raise ValueError("bank_id must not be empty")
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")
        self.bank_id = bank_id
        self._client = client or Hindsight(base_url=base_url, timeout=timeout)

    def create_bank(self, name: str, mission: str) -> Any:
        try:
            return self._client.create_bank(
                bank_id=self.bank_id,
                name=name,
                mission=mission,
            )
        except Exception as exc:
            raise self._wrap("create bank", exc) from exc

    def verify_bank(self) -> Any:
        try:
            return self._client.get_bank_config(bank_id=self.bank_id)
        except Exception as exc:
            raise self._wrap("verify bank", exc) from exc

    def retain_decision(
        self,
        content: str,
        *,
        document_id: str,
        metadata: dict[str, str] | None = None,
    ) -> Any:
        if not content or not content.strip():
            raise ValueError("decision content must not be empty")
        if not document_id or not document_id.strip():
            raise ValueError("document_id must not be empty")
        try:
            return self.retain_event(content, document_id=document_id, metadata=metadata)
        except Exception as exc:
            raise self._wrap("retain decision", exc) from exc

    def retain_event(
        self,
        content: str,
        *,
        document_id: str,
        metadata: dict[str, str] | None = None,
    ) -> Any:
        """Retain a labelled decision or outcome event through the 1.3.2 client."""
        if not content or not content.strip():
            raise ValueError("memory content must not be empty")
        if not document_id or not document_id.strip():
            raise ValueError("document_id must not be empty")
        try:
            return self._client.retain(
                bank_id=self.bank_id,
                content=content,
                document_id=document_id,
                metadata=metadata,
            )
        except Exception as exc:
            raise self._wrap("retain event", exc) from exc

    def recall_decisions(self, query: str, budget: str = "mid") -> Any:
        if not query or not query.strip():
            raise ValueError("query must not be empty")
        try:
            return self._client.recall(
                bank_id=self.bank_id,
                query=query,
                budget=budget,
                include_chunks=True,
            )
        except Exception as exc:
            raise self._wrap("recall decisions", exc) from exc

    def close(self) -> None:
        self._client.close()

    @staticmethod
    def _wrap(operation: str, exc: Exception) -> HindsightOperationError:
        kind = type(exc).__name__.lower()
        message = f"Hindsight {operation} failed ({type(exc).__name__})"
        if "timeout" in kind or "connection" in kind or "maxretry" in kind:
            return HindsightUnavailable(message)
        return HindsightOperationError(message)
