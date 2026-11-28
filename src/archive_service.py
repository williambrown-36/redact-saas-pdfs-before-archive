"""Tenant document archival with PII redaction."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class TenantDocument:
    tenant_id: str
    document_id: str
    pdf: str


@dataclass(frozen=True)
class ArchiveResult:
    tenant_id: str
    document_id: str
    state: str
    redacted_pdf: str


class InfraiPdfClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def redact(self, pdf: str, patterns: list[str]) -> dict[str, Any]:
        body = {"pdf": pdf, "patterns": patterns}
        return self._request("POST", "/v1/pdf/redact", body)

    def _request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        raw = json.dumps(body).encode("utf-8")
        for attempt in range(3):
            request = Request(
                self.base_url + path,
                data=raw,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method=method,
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    payload = json.loads(response.read().decode("utf-8"))
                    return self._decode(payload, status)
            except HTTPError as error:
                payload = json.loads(error.read().decode("utf-8"))
                if isinstance(payload, dict) and payload.get("ok") is False:
                    if error.code == 429 and attempt < 2:
                        delay = error.headers.get("Retry-After")
                        time.sleep(float(delay) if delay else 2**attempt)
                        continue
                    return self._decode(payload, error.code)
                if error.code >= 500 and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise
            except URLError:
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
        raise RuntimeError("request retry budget exhausted")

    @staticmethod
    def _decode(payload: Any, status: int) -> dict[str, Any]:
        if not isinstance(payload, dict) or not payload.get("ok"):
            error = payload.get("error", {}) if isinstance(payload, dict) else {}
            raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
        return payload


class ArchiveService:
    PII_PATTERNS = ["email", "phone", "address"]

    def __init__(self, client: InfraiPdfClient):
        self.client = client
        self.lifecycle: dict[str, str] = {}

    def onboard_tenant(self, tenant_id: str) -> None:
        self.lifecycle[tenant_id] = "active"

    def archive(self, document: TenantDocument) -> ArchiveResult:
        if self.lifecycle.get(document.tenant_id) != "active":
            raise ValueError("tenant must be active before archival")
        response = self.client.redact(document.pdf, self.PII_PATTERNS)
        redacted_pdf = response["data"]["pdf"]
        return ArchiveResult(document.tenant_id, document.document_id, "archived", redacted_pdf)

    def rollback_tenant(self, tenant_id: str) -> None:
        self.lifecycle[tenant_id] = "rollback_pending"


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    service = ArchiveService(InfraiPdfClient(key))
    service.onboard_tenant("acme")
    result = service.archive(TenantDocument("acme", "contract-2026-01", "data:application/pdf;base64,JVBERi0xLjQ="))
    print(json.dumps(result.__dict__, indent=2))


if __name__ == "__main__":
    main()
