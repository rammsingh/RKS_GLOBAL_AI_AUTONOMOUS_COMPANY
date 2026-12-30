"""Zero-Cost Deterministic Sitemap & On-Page SEO / AEO Auditor (SSRF-Guarded)."""

from __future__ import annotations

import html as html_lib
import re
from typing import Any
from urllib.parse import urlparse

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from backend.orchestration.memory_service import store_memory_entry
from backend.security.ssrf import validate_outbound_url

_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_META_DESC_RE = re.compile(
    r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']*)["\']',
    re.IGNORECASE,
)
_META_DESC_ALT_RE = re.compile(
    r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*name=["\']description["\']',
    re.IGNORECASE,
)
_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.IGNORECASE | re.DOTALL)
_CANONICAL_RE = re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]*>', re.IGNORECASE)
_JSONLD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
_OG_TITLE_RE = re.compile(r'<meta[^>]+property=["\']og:title["\']', re.IGNORECASE)
_VIEWPORT_RE = re.compile(r'<meta[^>]+name=["\']viewport["\']', re.IGNORECASE)
_SITEMAP_LOC_RE = re.compile(r"<loc>\s*(https?://[^<\s]+)\s*</loc>", re.IGNORECASE)


def _strip_tags(raw: str) -> str:
    cleaned = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", html_lib.unescape(cleaned)).strip()


def analyze_html_seo(html_text: str, page_url: str = "") -> dict[str, Any]:
    """Run deterministic on-page SEO + AI Overviews (AEO) checks for INR 0.00 AI cost."""
    src = html_text or ""
    title_match = _TITLE_RE.search(src)
    title = _strip_tags(title_match.group(1)) if title_match else ""

    desc_match = _META_DESC_RE.search(src) or _META_DESC_ALT_RE.search(src)
    meta_desc = _strip_tags(desc_match.group(1)) if desc_match else ""

    h1_list = [_strip_tags(m) for m in _H1_RE.findall(src) if _strip_tags(m)]
    has_canonical = bool(_CANONICAL_RE.search(src))
    jsonld_blocks = [b.strip() for b in _JSONLD_RE.findall(src) if b.strip()]
    has_og = bool(_OG_TITLE_RE.search(src))
    has_viewport = bool(_VIEWPORT_RE.search(src))

    visible_text = _strip_tags(re.sub(r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>", " ", src, flags=re.IGNORECASE | re.DOTALL))
    word_count = len(visible_text.split()) if visible_text else 0

    score = 0
    issues: list[dict[str, str]] = []
    recommendations: list[str] = []

    if 30 <= len(title) <= 65:
        score += 20
    elif title:
        score += 10
        issues.append({"severity": "medium", "code": "TITLE_LENGTH", "detail": f"Title length is {len(title)} chars (target 30-65)."})
        recommendations.append("Adjust <title> to 30-65 characters with primary consulting keyword + brand.")
    else:
        issues.append({"severity": "high", "code": "MISSING_TITLE", "detail": "Missing <title> tag."})
        recommendations.append("Add a concise 50-60 character <title> tag.")

    if 70 <= len(meta_desc) <= 160:
        score += 15
    elif meta_desc:
        score += 7
        issues.append({"severity": "low", "code": "META_DESC_LENGTH", "detail": f"Meta description is {len(meta_desc)} chars (target 70-160)."})
    else:
        issues.append({"severity": "high", "code": "MISSING_META_DESC", "detail": "Missing <meta name='description'>."})
        recommendations.append("Add a 120-155 char meta description summarizing offer value and CTA.")

    if len(h1_list) == 1:
        score += 15
    elif len(h1_list) > 1:
        score += 8
        issues.append({"severity": "medium", "code": "MULTIPLE_H1", "detail": f"Found {len(h1_list)} H1 tags; keep exactly 1 primary H1."})
    else:
        issues.append({"severity": "high", "code": "MISSING_H1", "detail": "Missing primary <h1> heading."})
        recommendations.append("Add one clear <h1> matching search intent.")

    if has_canonical:
        score += 15
    else:
        issues.append({"severity": "medium", "code": "MISSING_CANONICAL", "detail": "Missing rel='canonical' link tag."})
        recommendations.append("Add <link rel='canonical'> to prevent duplicate URL indexing.")

    if jsonld_blocks:
        score += 20
    else:
        issues.append({"severity": "high", "code": "MISSING_JSONLD_AEO", "detail": "Missing application/ld+json schema for AI Overviews & Perplexity."})
        recommendations.append("Add Organization / Service / FAQPage JSON-LD structured data for AI-search citation readiness.")

    if has_og and has_viewport:
        score += 10
    else:
        issues.append({"severity": "low", "code": "MISSING_OG_OR_VIEWPORT", "detail": "Missing OpenGraph og:title or mobile viewport meta."})

    if word_count >= 250:
        score += 5
    else:
        issues.append({"severity": "low", "code": "THIN_CONTENT", "detail": f"Only {word_count} visible words detected (recommend >= 250 for service landing pages)."})

    return {
        "url": page_url,
        "seo_score": min(100, score),
        "checks": {
            "title": title[:120],
            "title_length": len(title),
            "meta_description_length": len(meta_desc),
            "h1_count": len(h1_list),
            "has_canonical": has_canonical,
            "jsonld_schema_count": len(jsonld_blocks),
            "has_og_title": has_og,
            "has_viewport": has_viewport,
            "word_count": word_count,
        },
        "issues": issues,
        "recommendations": recommendations,
    }


def extract_sitemap_urls(xml_text: str, limit: int = 10) -> list[str]:
    """Extract bounded public URLs from a sitemap.xml document."""
    urls: list[str] = []
    for raw_url in _SITEMAP_LOC_RE.findall(xml_text or ""):
        try:
            safe = validate_outbound_url(raw_url.strip())
            urls.append(safe)
            if len(urls) >= limit:
                break
        except (ValueError, PermissionError):
            continue
    return urls


async def audit_seo_zero_cost(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    url: str | None = None,
    html_content: str | None = None,
    save_to_memory: bool = True,
) -> dict[str, Any]:
    """Run an SSRF-safe deterministic SEO/sitemap audit at INR 0.00 AI cost."""
    page_reports: list[dict[str, Any]] = []
    sitemap_urls: list[str] = []

    if html_content and html_content.strip():
        safe_label = ""
        if url and url.strip():
            safe_label = validate_outbound_url(url.strip())
        if "<urlset" in html_content.lower() or "<sitemapindex" in html_content.lower():
            sitemap_urls = extract_sitemap_urls(html_content, limit=10)
        else:
            page_reports.append(analyze_html_seo(html_content, page_url=safe_label or "inline-html"))
    elif url and url.strip():
        target = validate_outbound_url(url.strip())
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=False) as client:
            resp = await client.get(target, headers={"User-Agent": "RKS-SEO-Auditor/1.0"})
            resp.raise_for_status()
            body = resp.text
        if target.lower().endswith(".xml") or "<urlset" in body.lower():
            sitemap_urls = extract_sitemap_urls(body, limit=5)
            async with httpx.AsyncClient(timeout=12.0, follow_redirects=False) as client:
                for sm_url in sitemap_urls:
                    try:
                        p_resp = await client.get(sm_url, headers={"User-Agent": "RKS-SEO-Auditor/1.0"})
                        if p_resp.status_code == 200:
                            page_reports.append(analyze_html_seo(p_resp.text, page_url=sm_url))
                    except Exception:
                        continue
        else:
            page_reports.append(analyze_html_seo(body, page_url=target))
    else:
        raise ValueError("Provide either 'url' or 'html_content' to run SEO audit.")

    avg_score = round(sum(r["seo_score"] for r in page_reports) / len(page_reports), 1) if page_reports else 0.0
    primary = page_reports[0] if page_reports else None

    memory_id = None
    if save_to_memory and primary:
        host = urlparse(primary["url"]).netloc or "inline-page"
        issue_codes = ", ".join(i["code"] for i in primary["issues"]) or "NONE"
        mem = await store_memory_entry(
            db=db,
            tenant_id=tenant_id,
            title=f"SEO Audit: {host}",
            raw_text=f"URL={primary['url']} Score={primary['seo_score']}/100 Issues={issue_codes}",
            layer="L3_KNOWLEDGE",
            partition="seo_audit",
            access_scope="internal",
            provenance={"source_type": "seo_auditor", "user_id": actor_user_id},
            confidence_score=0.85,
            sync_to_knowledge_base=False,
        )
        memory_id = mem.get("id")
        await db.commit()

    return {
        "llm_cost_inr": 0.0,
        "pages_audited": len(page_reports),
        "sitemap_urls_discovered": sitemap_urls,
        "average_seo_score": avg_score,
        "primary_report": primary,
        "reports": page_reports,
        "memory_entry_id": memory_id,
    }
