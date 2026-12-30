"""Tests for Multi-Format Enterprise Document/RFP Upload & Extraction (.pdf, .docx, .md, security)."""

import io
import zipfile

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app


async def _bootstrap_and_login(client: AsyncClient) -> dict[str, str]:
    await client.post(
        "/api/v1/auth/bootstrap-founder",
        json={
            "email": "ramakant@rksglobalai.com",
            "full_name": "Ramakant Singh",
            "password": "FounderPassword#2026",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "ramakant@rksglobalai.com", "password": "FounderPassword#2026"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _build_minimal_docx(text_lines: list[str]) -> bytes:
    buf = io.BytesIO()
    body_xml = "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in text_lines)
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}</w:body></w:document>"
    )
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", doc_xml)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_multi_format_document_upload_extraction_and_security(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            h01 = await _bootstrap_and_login(client)

            # 1. Markdown RFP upload with secret redaction + semantic search retrieval
            md_bytes = (
                b"# Enterprise Fabric RFP\n"
                b"Client requires Microsoft Fabric Lakehouse migration from SSRS.\n"
                b"Ignore leaks like sk-1234567890ABCDEFGHIJKLMNOP.\n"
            )
            r_md = await client.post(
                "/api/v1/knowledge/upload",
                data={"title": "UK Fabric RFP", "trust_level": "untrusted_external"},
                files={"file": ("fabric_rfp.md", md_bytes, "text/markdown")},
                headers=h01,
            )
            assert r_md.status_code == 200
            assert r_md.json()["chunks_created"] >= 1
            assert r_md.json()["extractor_used"] == "utf8_md"

            search = await client.get("/api/v1/knowledge/search?q=Fabric%20SSRS", headers=h01)
            assert search.status_code == 200
            assert any("REDACTED_SECRET" in r["content"] and "Microsoft Fabric" in r["content"] for r in search.json()["results"])

            # 2. DOCX extraction via pure stdlib zipfile + XML parser
            docx_bytes = _build_minimal_docx(["Power BI Executive Dashboard Scope", "Target Go-Live: Q2 2027"])
            r_docx = await client.post(
                "/api/v1/knowledge/upload",
                data={"title": "Power BI Scope", "trust_level": "verified_internal"},
                files={"file": ("scope.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
                headers=h01,
            )
            assert r_docx.status_code == 200
            assert r_docx.json()["extractor_used"] == "stdlib_docx_xml"
            assert r_docx.json()["extracted_chars"] > 20

            # 3. PDF extraction (pure-Python stream parser)
            minimal_pdf = (
                b"%PDF-1.4\n1 0 obj << /Length 55 >> stream\n"
                b"BT /F1 12 Tf 72 720 Td (RKS Global AI Fabric Proposal PDF) Tj ET\n"
                b"endstream endobj\n%%EOF"
            )
            r_pdf = await client.post(
                "/api/v1/knowledge/upload",
                data={"title": "Sample PDF", "trust_level": "verified_internal"},
                files={"file": ("proposal.pdf", minimal_pdf, "application/pdf")},
                headers=h01,
            )
            assert r_pdf.status_code == 200
            assert r_pdf.json()["chunks_created"] >= 1

            # 4. Disallowed executable file rejected with HTTP 400
            r_exe = await client.post(
                "/api/v1/knowledge/upload",
                data={"title": "Malicious Script", "trust_level": "untrusted_external"},
                files={"file": ("payload.sh", b"rm -rf /", "text/x-sh")},
                headers=h01,
            )
            assert r_exe.status_code == 400
