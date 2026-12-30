"""Zero-Bloat Multi-Format Enterprise Document & RFP Extractor (.pdf, .docx, .md, .txt, .csv, .html)."""

from __future__ import annotations

import html as html_lib
import io
import os
import re
from typing import Any
import xml.etree.ElementTree as ET
import zipfile
import zlib

from backend.orchestration.memory_service import redact_sensitive_text
from backend.security.prompt_defense import isolate_untrusted_content

ALLOWED_DOC_EXTENSIONS = {".pdf", ".docx", ".md", ".txt", ".csv", ".json", ".html", ".htm"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB hard cap
_MAX_DOCX_XML_BYTES = 10 * 1024 * 1024


def _extract_docx_bytes(raw_bytes: bytes) -> tuple[str, str]:
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        if "word/document.xml" not in zf.namelist():
            raise ValueError("Invalid DOCX archive: missing word/document.xml")
        info = zf.getinfo("word/document.xml")
        if info.file_size > _MAX_DOCX_XML_BYTES:
            raise ValueError("DOCX uncompressed XML exceeds safety limit")
        xml_bytes = zf.read("word/document.xml")

    root = ET.fromstring(xml_bytes)
    paragraphs: list[str] = []
    for elem in root.iter():
        if elem.tag.endswith("}p"):
            runs = [t.text for t in elem.iter() if t.tag.endswith("}t") and t.text]
            line = "".join(runs).strip()
            if line:
                paragraphs.append(line)
    return "\n".join(paragraphs), "stdlib_docx_xml"


def _extract_pdf_bytes(raw_bytes: bytes) -> tuple[str, str]:
    # Optional pypdf / docling adapter when installed in staging/prod
    try:
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(io.BytesIO(raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        joined = "\n".join(p.strip() for p in pages if p.strip())
        if joined:
            return joined, "pypdf"
    except ImportError:
        pass
    except Exception:
        pass

    # Pure-Python deterministic PDF stream & Tj/TJ text extractor fallback (₹0 dependency)
    chunks: list[str] = []
    raw_streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", raw_bytes, flags=re.DOTALL)
    candidates: list[bytes] = [raw_bytes]
    for st in raw_streams:
        candidates.append(st)
        try:
            candidates.append(zlib.decompress(st))
        except Exception:
            pass

    for blob in candidates:
        for block in re.findall(rb"BT(.*?)ET", blob, flags=re.DOTALL):
            for lit in re.findall(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", block):
                try:
                    decoded = lit.decode("latin-1", "ignore")
                    decoded = decoded.replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\")
                    cleaned = " ".join(decoded.split())
                    if cleaned and len(cleaned) >= 2:
                        chunks.append(cleaned)
                except Exception:
                    continue

    text = "\n".join(dict.fromkeys(chunks))
    if not text.strip():
        raise ValueError("Unable to extract searchable text from PDF (install pypdf/docling for scanned PDFs).")
    return text, "pure_python_pdf_stream"


def extract_document_text(
    filename: str,
    raw_bytes: bytes,
    trust_level: str = "untrusted_external",
) -> dict[str, Any]:
    """Validate extension & size, extract text/markdown safely, redact secrets, and isolate untrusted inputs."""
    if not raw_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise OverflowError(f"File exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MB safety limit.")

    ext = os.path.splitext((filename or "").strip().lower())[1]
    if ext not in ALLOWED_DOC_EXTENSIONS:
        raise ValueError(f"Unsupported file extension '{ext or 'none'}'. Allowed: {sorted(ALLOWED_DOC_EXTENSIONS)}")

    if ext == ".docx":
        extracted, extractor = _extract_docx_bytes(raw_bytes)
    elif ext == ".pdf":
        extracted, extractor = _extract_pdf_bytes(raw_bytes)
    elif ext in {".html", ".htm"}:
        decoded = raw_bytes.decode("utf-8", "replace")
        no_scripts = re.sub(r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>", " ", decoded, flags=re.IGNORECASE | re.DOTALL)
        stripped = re.sub(r"<[^>]+>", "\n", no_scripts)
        lines = [html_lib.unescape(" ".join(ln.split())) for ln in stripped.splitlines()]
        extracted = "\n".join(ln for ln in lines if ln)
        extractor = "html_text_stripper"
    else:
        extracted = raw_bytes.decode("utf-8", "replace").strip()
        extractor = f"utf8_{ext.lstrip('.')}"

    if not extracted.strip():
        raise ValueError("No readable text content extracted from uploaded file.")

    safe_text = redact_sensitive_text(extracted)
    if trust_level == "untrusted_external":
        safe_text = isolate_untrusted_content(safe_text, source=f"upload:{os.path.basename(filename)}")

    return {
        "text": safe_text,
        "extracted_chars": len(safe_text),
        "extractor_used": extractor,
        "extension": ext,
    }
