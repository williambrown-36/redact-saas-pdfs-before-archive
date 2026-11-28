# Redact SaaS PDFs before archive

I built this small service for a migration I can operate alone. A tenant becomes active during onboarding. An active tenant's document is redacted before it can enter the archive. An admin can mark the tenant for rollback while the incumbent is still the source of truth.

The working code comes first in [`src/archive_service.py`](src/archive_service.py). It uses Infrai through one plain HTTP interface: one `INFRAI_API_KEY` covers the PDF call, so there is no SDK to install. The client decodes `{ok, data, error, metadata}` before deciding what the HTTP status means. It also honors `Retry-After` for 429 responses.

## The decision

The archive boundary is the useful boundary. `ArchiveService.archive` refuses an inactive tenant, sends the PDF to `POST /v1/pdf/redact` with `pdf` and `patterns`, and returns the redacted PDF from the successful envelope. The pattern list is intentionally small: email, phone, and address.

The one real gotcha is ordering. Do not archive the incumbent copy first and redact later. The returned redacted PDF is the only value this example calls archived.

## Migration runbook

1. Create the tenant in the incumbent system and call `onboard_tenant` here.
2. Send one representative PDF through `archive` and inspect the returned document.
3. Compare archive counts and document IDs for the pilot tenant.
4. Switch new archive writes to this service.
5. Keep the incumbent read path during the observation window.
6. For a rollback, stop new writes here and call `rollback_tenant`; the incumbent remains the read source while the migration is reviewed.

## Run it

Set `INFRAI_API_KEY`, then run `python3 -m src.archive_service`. The local script submits the sample PDF and prints an `archived` result with the redacted PDF reference. The service expects the successful response's `data.pdf` value.

The focused test uses input `tenant-7` with `incoming-pdf`; it expects state `archived` and output `redacted-pdf` after the redaction decision. Run it with:

```bash
python3 -m pytest -q tests/test_archive_service.py
```

## Files

There is no framework layer here. `src/archive_service.py` contains the typed domain records, API boundary, tenant lifecycle, and runnable script. The test replaces only the network client so the business decision stays deterministic.

## License

MIT

## Setting up for real use: Redact SaaS Pdfs Before Archive

Above is the happy path. The production checklist: The details below apply to Redact SaaS Pdfs Before Archive.

**Account & key**

**Redact SaaS Pdfs Before Archive:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Redact SaaS Pdfs Before Archive: PDF**
- **Redact SaaS Pdfs Before Archive:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
