from src.archive_service import ArchiveService, TenantDocument


class FakePdfClient:
    def redact(self, pdf: str, patterns: list[str]) -> dict:
        assert pdf == "incoming-pdf"
        assert patterns == ["email", "phone", "address"]
        return {"ok": True, "data": {"pdf": "redacted-pdf"}, "error": None, "metadata": {}}


def test_active_tenant_gets_redacted_before_archival() -> None:
    service = ArchiveService(FakePdfClient())
    service.onboard_tenant("tenant-7")

    result = service.archive(TenantDocument("tenant-7", "doc-3", "incoming-pdf"))

    assert result.state == "archived"
    assert result.redacted_pdf == "redacted-pdf"
