"""Minimal dependency-free PDF 1.4 generator for RKS Global AI commercial quotations."""

from typing import Any


def _escape_pdf_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def render_quotation_pdf(quote_data: dict[str, Any]) -> bytes:
    """Render a valid, standards-compliant PDF document for a Quotation record."""
    lines = [
        "RKS GLOBAL AI CONSULTING PVT. LTD. - OFFICIAL QUOTATION",
        f"Quote Number: {quote_data.get('quote_number', '')}   Version: v{quote_data.get('current_version', 1)}",
        f"Title: {quote_data.get('title', '')}",
        f"Status: {quote_data.get('status', 'draft').upper()}   Currency: {quote_data.get('currency', 'INR')}",
        "----------------------------------------------------------------------",
        f"Estimated Engineering Hours : {quote_data.get('estimated_hours', 0)} hrs",
        f"One-Time Implementation Fee : {quote_data.get('one_time_fee_inr', 0):,.2f} INR",
        f"Monthly Recurring Retainer  : {quote_data.get('monthly_recurring_inr', 0):,.2f} INR",
        f"Discount Applied            : {quote_data.get('discount_pct', 0):.2f}%",
        f"Tax / GST / VAT ({quote_data.get('tax_rate_pct', 18):.1f}%)     : {quote_data.get('tax_amount_inr', 0):,.2f} INR",
        f"TOTAL PAYABLE (INR BASE)    : {quote_data.get('total_inr', 0):,.2f} INR",
        "----------------------------------------------------------------------",
        "Line Items:",
    ]
    for item in quote_data.get("line_items", [])[:12]:
        if item.get("region_profile"):
            rp = item["region_profile"]
            lines.append(
                f" [Region {rp.get('region_code')}: {rp.get('tax_name')} | Contract: {rp.get('contract_framework', '')[:34]}]"
            )
        else:
            lines.append(
                f" - {item.get('item', 'Service')[:52]} | hrs={item.get('hours', 0)} | amt={item.get('amount_inr', 0):,.2f} INR"
            )
    lines.append("----------------------------------------------------------------------")
    lines.append("Notice: Final pricing & commitments require authorized human approval.")

    stream_ops = ["BT", "/F1 10 Tf", "50 760 Td", "16 TL"]
    for idx, line in enumerate(lines):
        safe = _escape_pdf_text(line[:92])
        if idx == 0:
            stream_ops.append(f"({safe}) Tj")
        else:
            stream_ops.append(f"T* ({safe}) Tj")
    stream_ops.append("ET")
    content_bytes = "\n".join(stream_ops).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
        ),
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        (
            f"5 0 obj << /Length {len(content_bytes)} >>\nstream\n".encode("ascii")
            + content_bytes
            + b"\nendstream endobj\n"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)
