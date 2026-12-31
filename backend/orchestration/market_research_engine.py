"""Global Market & Product Launch Research Engine led by RND-008 -> Executive Director (H01)."""

from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.approvals.service import create_approval_request
from backend.models.commercial import Product
from backend.models.enterprise import MemoryEntry
from backend.models.governance import AuditLog, Notification
from backend.models.workforce import Agent, AgentSchedule

MARKET_OPPORTUNITY_CATALOG: list[dict[str, Any]] = [
    {
        "code": "AI_VOICE_CALLING",
        "title": "Enterprise AI Voice & Multi-Calling SaaS",
        "product_type": "AI Voice Agent SaaS",
        "demand_score": 93,
        "yoy_growth_pct": "68% YoY",
        "global_market_scenario": (
            "Exploding global demand across India, UAE, USA & UK for multilingual inbound/outbound AI voice agents "
            "handling lead qualification, clinic/property appointment booking, and payment reminders 24x7."
        ),
        "target_markets": ["India (B2B SMB / Real Estate / Clinics)", "USA", "UK", "UAE"],
        "scope_summary": (
            "Multi-tenant Hindi/English AI Voice & WhatsApp follow-up agent platform. Can be sold as standalone SaaS "
            "plus managed enterprise implementation without altering external legacy projects."
        ),
        "mvp_build_cost_inr": 45000.0,
        "monthly_running_cost_inr": 18000.0,
        "gtm_launch_budget_inr": 20000.0,
        "total_initial_investment_inr": 83000.0,
        "fits_rks_budget": True,
        "recommended_pricing": "₹9,999–₹29,999/mo per tenant (or $149–$499/mo global) + per-minute voice pass-through",
        "revenue_scenarios": {
            "month_3_mrr_inr": 120000.0,
            "month_6_mrr_inr": 420000.0,
            "month_12_mrr_inr": 1250000.0,
            "break_even_months": 2.5,
        },
        "growth_playbook": [
            "Package 3 vertical call scripts first: B2B SaaS demo booking, Clinic reminders, Real Estate inbound callback.",
            "Publish live interactive Hindi/English voice demos via LinkedIn & RKS Media Studio short reels.",
            "Reuse existing FastAPI + n8n webhook + Twilio/Exotel telephony adapter with mandatory DND/TRAI consent logging.",
            "Offer 14-day paid pilot (₹15,000 setup) converting into annual SaaS retainers.",
        ],
        "risk_and_compliance": "Requires TRAI/DLT/TCPA outbound consent opt-in, call recording disclosure, and voice latency monitoring.",
        "verdict": "GO_HIGH_PRIORITY",
    },
    {
        "code": "FABRIC_BI_COPILOT",
        "title": "Microsoft Fabric & Power BI Migration Copilot SaaS",
        "product_type": "Enterprise Data / BI Software",
        "demand_score": 91,
        "yoy_growth_pct": "54% YoY",
        "global_market_scenario": (
            "Mid-market and enterprise teams globally are migrating legacy SQL Server/SSIS/SSRS workloads to Microsoft Fabric "
            "and OneLake, creating acute demand for automated RDL/SSIS assessment and DAX/Medallion accelerators."
        ),
        "target_markets": ["USA", "UK", "India Enterprise", "Europe"],
        "scope_summary": (
            "AI SaaS + Consulting Accelerator that parses SSRS RDL/SQL schemas, estimates Fabric capacity/cost, "
            "and drafts Power BI semantic models directly monetizing RKS's core Data/BI engineering DNA."
        ),
        "mvp_build_cost_inr": 30000.0,
        "monthly_running_cost_inr": 12000.0,
        "gtm_launch_budget_inr": 15000.0,
        "total_initial_investment_inr": 57000.0,
        "fits_rks_budget": True,
        "recommended_pricing": "$299–$999/mo SaaS workspace or ₹2.5L–₹8L bundled migration package",
        "revenue_scenarios": {
            "month_3_mrr_inr": 180000.0,
            "month_6_mrr_inr": 550000.0,
            "month_12_mrr_inr": 1600000.0,
            "break_even_months": 1.8,
        },
        "growth_playbook": [
            "Launch free SSRS RDL / SQL Schema Migration Readiness Grader on web to capture global CIO/Data Lead emails.",
            "Feed leads straight into RKS SAL-002..SAL-011 Sales-to-Quotation funnel.",
            "Combine software subscription with high-margin implementation retainers led by DAT pod.",
            "Publish Microsoft Fabric benchmark case studies and SEO guides targeting US/UK CTO buyers.",
        ],
        "risk_and_compliance": "Zero regulatory friction; strict tenant data isolation & NDA schema redaction required.",
        "verdict": "GO_TOP_RKS_FIT",
    },
    {
        "code": "WHATSAPP_CRM_SMB",
        "title": "Bilingual WhatsApp + AI CRM Automation SaaS for SMBs",
        "product_type": "SaaS Platform",
        "demand_score": 89,
        "yoy_growth_pct": "49% YoY",
        "global_market_scenario": (
            "Millions of Indian, Middle East, and SEA SMBs operate entirely on WhatsApp and need instant Hindi/English "
            "lead capture, follow-ups, quotation PDFs, and GST payment reminders."
        ),
        "target_markets": ["India Tier-1/2", "UAE", "UK SMB", "Singapore"],
        "scope_summary": (
            "Productized lightweight spin-off of RKS's Quotation PDF + WhatsApp Writer + CRM follow-up workflows."
        ),
        "mvp_build_cost_inr": 25000.0,
        "monthly_running_cost_inr": 14000.0,
        "gtm_launch_budget_inr": 18000.0,
        "total_initial_investment_inr": 57000.0,
        "fits_rks_budget": True,
        "recommended_pricing": "₹1,999–₹5,999/mo per business (or $49/mo global)",
        "revenue_scenarios": {
            "month_3_mrr_inr": 90000.0,
            "month_6_mrr_inr": 320000.0,
            "month_12_mrr_inr": 950000.0,
            "break_even_months": 2.2,
        },
        "growth_playbook": [
            "Bundle ready-made n8n templates + GST invoice/quotation generator via official WhatsApp Cloud API.",
            "Acquire customers through 30s Hindi+English demo reels and CA/GST consultant channel partnerships.",
            "Drive viral footer branding ('Powered by RKS AI') on every client PDF quotation.",
            "Upsell custom AI agents once SMBs reach 500+ monthly leads.",
        ],
        "risk_and_compliance": "Must use official WhatsApp Business Cloud API templates (strict opt-in; never unofficial scrapers).",
        "verdict": "GO_HIGH_PRIORITY",
    },
    {
        "code": "ASTRO_AI_SAAS",
        "title": "Astro AI & Personalized Daily Guidance Consumer SaaS",
        "product_type": "Consumer AI SaaS / App",
        "demand_score": 86,
        "yoy_growth_pct": "62% YoY",
        "global_market_scenario": (
            "Consumer AI astrology, Vedic Kundali + Tarot + life coaching apps have massive viral traction across India & global NRI markets "
            "because repeat daily engagement drives low-CAC micro-subscriptions."
        ),
        "target_markets": ["India D2C", "USA/UK/Canada NRI", "Global English/Hindi"],
        "scope_summary": (
            "Deterministic astronomical ephemeris calculation engine paired with conversational multilingual AI + voice/chat Q&A."
        ),
        "mvp_build_cost_inr": 40000.0,
        "monthly_running_cost_inr": 20000.0,
        "gtm_launch_budget_inr": 30000.0,
        "total_initial_investment_inr": 90000.0,
        "fits_rks_budget": True,
        "recommended_pricing": "₹199–₹499/mo subscription or ₹49/question credit packs ($4.99–$14.99/mo NRI)",
        "revenue_scenarios": {
            "month_3_mrr_inr": 75000.0,
            "month_6_mrr_inr": 350000.0,
            "month_12_mrr_inr": 1100000.0,
            "break_even_months": 3.5,
        },
        "growth_playbook": [
            "Launch mobile-responsive PWA + WhatsApp bot with free first birth-chart insight to trigger word-of-mouth.",
            "Run automated short-form regional reels generated via RKS AI Media Studio 2.0.",
            "Monetize NRI audience in USD/GBP tiers (5x higher ARPU than India D2C).",
            "Maintain clear entertainment/advisory disclaimers and zero medical/financial promises.",
        ],
        "risk_and_compliance": "Requires clear disclaimer (non-medical/non-financial entertainment/guidance) and app-store content compliance.",
        "verdict": "PILOT_FAST_D2C",
    },
    {
        "code": "ALGO_TRADING_COPILOT",
        "title": "AI Algo Trading Strategy Builder, Backtester & Signal Copilot",
        "product_type": "FinTech AI SaaS",
        "demand_score": 88,
        "yoy_growth_pct": "51% YoY",
        "global_market_scenario": (
            "Retail & prop quant traders globally seek plain-English-to-strategy code generation, backtesting, paper trading, and risk analytics. "
            "HOWEVER live automated order execution & advisory tips face strict SEBI (India) and SEC/FINRA (US) regulations."
        ),
        "target_markets": ["India (Educational/Backtest SaaS)", "USA", "Global Retail Quants"],
        "scope_summary": (
            "Position safely as a **Quantitative Backtesting, Paper-Trading & Broker API Workflow Software Tool** (NOT registered investment advice or guaranteed-return tips)."
        ),
        "mvp_build_cost_inr": 65000.0,
        "monthly_running_cost_inr": 25000.0,
        "gtm_launch_budget_inr": 25000.0,
        "total_initial_investment_inr": 115000.0,
        "fits_rks_budget": False,
        "recommended_pricing": "₹1,499–₹4,999/mo software tool subscription ($29–$79/mo global)",
        "revenue_scenarios": {
            "month_3_mrr_inr": 60000.0,
            "month_6_mrr_inr": 280000.0,
            "month_12_mrr_inr": 850000.0,
            "break_even_months": 4.8,
        },
        "growth_playbook": [
            "Launch STRICTLY as DIY Strategy Backtesting & Paper-Trading Software first to avoid SEBI RA/IA violation.",
            "Integrate user-owned broker API keys (Zerodha Kite / Dhan / Alpaca) cleanly inside user workspace.",
            "Grow through quantitative YouTube tutorials, open strategy templates, and backtest performance leaderboards.",
            "Obtain legal/SEBI counsel sign-off BEFORE adding any curated signals or copy-trading features.",
        ],
        "risk_and_compliance": "HIGH REGULATORY GATE: SEBI / SEC strictly regulate automated tips, RIA advisory, and algo execution; legal sign-off mandatory prior to commercial launch.",
        "verdict": "CONDITIONAL_LEGAL_GATE",
    },
    {
        "code": "AI_COMPANION_PERSONA",
        "title": "Conversational AI Companion / Roleplay & Language Coaching SaaS",
        "product_type": "Consumer AI / Voice Companion",
        "demand_score": 84,
        "yoy_growth_pct": "59% YoY",
        "global_market_scenario": (
            "Global market shows high willingness to pay for emotional companion, study-buddy, and spoken-English/language tutor AI apps. "
            "However, B2C companion apps face intense Apple/Google store moderation, NSFW/safety liability, and high voice/LLM token burn."
        ),
        "target_markets": ["Global", "USA/UK", "India Youth & Upskilling"],
        "scope_summary": (
            "Recommend pivoting consumer demand toward a **Safe Spoken-English, Interview Coach & Wellness AI Companion** rather than unrestricted romantic/NSFW bots, avoiding app-store bans & reputational risk to RKS Global AI."
        ),
        "mvp_build_cost_inr": 55000.0,
        "monthly_running_cost_inr": 28000.0,
        "gtm_launch_budget_inr": 35000.0,
        "total_initial_investment_inr": 118000.0,
        "fits_rks_budget": False,
        "recommended_pricing": "₹399–₹999/mo subscription ($9.99–$19.99/mo)",
        "revenue_scenarios": {
            "month_3_mrr_inr": 50000.0,
            "month_6_mrr_inr": 240000.0,
            "month_12_mrr_inr": 720000.0,
            "break_even_months": 5.2,
        },
        "growth_playbook": [
            "Focus positioning on Daily Spoken English / Confidence / Career Companion to keep B2B enterprise brand reputation clean.",
            "Cap daily free voice minutes strictly so GPU/LLM token costs never erode gross margin.",
            "Use tiered streak gamification and viral shareable speaking-score cards.",
        ],
        "risk_and_compliance": "MODERATE/HIGH BRAND & SAFETY RISK: Age verification, strict safety guardrails, privacy/DPDP compliance & app-store policies required.",
        "verdict": "REPOSITION_SAFE_NICHE",
    },
    {
        "code": "MEDIA_REELS_SAAS",
        "title": "Faceless AI Video & Business Reels Automation SaaS",
        "product_type": "Creator & Agency SaaS",
        "demand_score": 87,
        "yoy_growth_pct": "57% YoY",
        "global_market_scenario": (
            "Marketing agencies, coaches, and SaaS founders buy automated script-to-voiceover-to-short-video generation pipelines to post daily across Instagram, YouTube Shorts, and LinkedIn."
        ),
        "target_markets": ["Global Creators", "Marketing Agencies", "India/US SMBs"],
        "scope_summary": (
            "Monetizes RKS AI Media Studio 2.0 directly as a self-serve B2B/creator credit SaaS without rebuilding FFmpeg rendering logic."
        ),
        "mvp_build_cost_inr": 22000.0,
        "monthly_running_cost_inr": 12000.0,
        "gtm_launch_budget_inr": 15000.0,
        "total_initial_investment_inr": 49000.0,
        "fits_rks_budget": True,
        "recommended_pricing": "₹1,499–₹4,999/mo (or $19–$79/mo global)",
        "revenue_scenarios": {
            "month_3_mrr_inr": 110000.0,
            "month_6_mrr_inr": 380000.0,
            "month_12_mrr_inr": 1050000.0,
            "break_even_months": 1.6,
        },
        "growth_playbook": [
            "Reuse existing RKS AI Media Studio 2.0 REST rendering API + multi-shot storyboard workflow.",
            "Target digital marketing agencies needing 30–90 reels/month per client.",
            "Launch affiliate program offering 20% recurring commission to social media freelancers.",
        ],
        "risk_and_compliance": "Low risk; ensure licensed stock audio/visual assets and clear watermark/AI content disclosure.",
        "verdict": "GO_FASTEST_LAUNCH",
    },
]


def _synthesize_custom_topic_report(
    topic: str,
    product_type: str,
    target_budget_inr: float,
    target_market: str,
) -> dict[str, Any]:
    """Match known benchmarks or construct a realistic budget-aware analysis for any custom topic."""
    q = topic.strip().lower()
    domain_matchers: list[tuple[str, tuple[str, ...]]] = [
        ("ALGO_TRADING_COPILOT", ("algo", "trading", "quant", "stock", "nifty", "forex")),
        ("ASTRO_AI_SAAS", ("astro", "kundali", "horoscope", "tarot", "vastu")),
        ("AI_COMPANION_PERSONA", ("girlfriend", "boyfriend", "companion", "persona", "spoken-english", "spoken english")),
        ("AI_VOICE_CALLING", ("voice", "multi-calling", "multi calling", "calling", "telecalling", "cold call")),
        ("FABRIC_BI_COPILOT", ("fabric", "power bi", "powerbi", "ssrs", "onelake", "lakehouse")),
        ("WHATSAPP_CRM_SMB", ("whatsapp", "smb crm")),
        ("MEDIA_REELS_SAAS", ("reel", "faceless video", "media studio", "short video")),
    ]
    matched_code: str | None = None
    for code, tokens in domain_matchers:
        if any(tok in q for tok in tokens):
            matched_code = code
            break
    if matched_code:
        item = next((i for i in MARKET_OPPORTUNITY_CATALOG if i["code"] == matched_code), None)
        if item:
            cloned = dict(item)
            cloned["topic_queried"] = topic.strip()
            cloned["fits_rks_budget"] = cloned["total_initial_investment_inr"] <= max(target_budget_inr, 95000.0)
            return cloned

    slug = re.sub(r"[^A-Z0-9]+", "_", topic.strip().upper()).strip("_")[:28] or "CUSTOM_AI_SAAS"
    mvp_cost = round(min(max(target_budget_inr * 0.45, 25000.0), 65000.0), 2)
    monthly_run = round(min(max(target_budget_inr * 0.2, 12000.0), 28000.0), 2)
    gtm_cost = round(min(max(target_budget_inr * 0.25, 15000.0), 30000.0), 2)
    total_init = round(mvp_cost + monthly_run + gtm_cost, 2)
    return {
        "code": f"CUSTOM_{slug}",
        "title": f"{topic.strip()} ({product_type})",
        "topic_queried": topic.strip(),
        "product_type": product_type,
        "demand_score": 82,
        "yoy_growth_pct": "42%–55% Est. Category Growth",
        "global_market_scenario": (
            f"Global demand benchmark for '{topic.strip()}' across {target_market}: customers increasingly prefer automated, "
            "API-first AI workflows over manual software, rewarding narrow vertical MVPs with fast onboarding."
        ),
        "target_markets": [target_market, "India", "USA", "UK"],
        "scope_summary": (
            f"Scoped lean MVP for '{topic.strip()}' built on RKS shared FastAPI + Next.js + pgvector + n8n core "
            "to keep upfront engineering & cloud overhead strictly within budget."
        ),
        "mvp_build_cost_inr": mvp_cost,
        "monthly_running_cost_inr": monthly_run,
        "gtm_launch_budget_inr": gtm_cost,
        "total_initial_investment_inr": total_init,
        "fits_rks_budget": total_init <= target_budget_inr,
        "recommended_pricing": "₹2,499–₹9,999/mo SMB tier or $79–$299/mo global B2B SaaS tier",
        "revenue_scenarios": {
            "month_3_mrr_inr": 85000.0,
            "month_6_mrr_inr": 290000.0,
            "month_12_mrr_inr": 900000.0,
            "break_even_months": round(total_init / 45000.0, 1),
        },
        "growth_playbook": [
            f"Validate '{topic.strip()}' with 10 paid design-partner interviews via SAL-002..SAL-009 before full build.",
            "Publish SEO/AEO problem-solution landing page + automated demo video via RKS Media Studio.",
            "Launch 14-day guided pilot turning early adopters into recurring monthly retainers.",
            "Reinvest initial MRR into paid LinkedIn/Google search & agentic automation.",
        ],
        "risk_and_compliance": "Verify data privacy (DPDP/GDPR), API rate-limit unit economics, and any domain licensing prior to launch.",
        "verdict": "PILOT_WITH_10_CUSTOMERS",
    }


def _format_research_markdown(report: dict[str, Any]) -> str:
    rev = report["revenue_scenarios"]
    lines = [
        f"# Global Market & Product Opportunity Brief: {report['title']}",
        f"- **Opportunity Code:** `{report['code']}` | **Type:** {report['product_type']} | **Verdict:** `{report['verdict']}`",
        f"- **Assigned Research Agent:** `RND-008` -> **Supervisor:** `H01` (Founder / Executive Director)",
        f"- **Demand Score:** {report['demand_score']}/100 ({report['yoy_growth_pct']}) | **Fits Budget:** {'YES' if report['fits_rks_budget'] else 'CONDITIONAL / HIGHER CAPITAL'}",
        f"- **Note:** Planning benchmark intelligence model (₹0.00 AI cost unless live web/LLM search enabled). Not guaranteed revenue.",
        "",
        "## 1. World-Level Market Scenario & Scope",
        report["global_market_scenario"],
        f"- **Target Geographies:** {', '.join(report['target_markets'])}",
        f"- **Product Scope:** {report['scope_summary']}",
        "",
        "## 2. Investment Required (INR)",
        f"- **Lean MVP Build Cost:** ₹{report['mvp_build_cost_inr']:,.0f}",
        f"- **Monthly Infra / AI Running Cost:** ₹{report['monthly_running_cost_inr']:,.0f}/mo",
        f"- **Initial GTM / Marketing Launch:** ₹{report['gtm_launch_budget_inr']:,.0f}",
        f"- **Total Launch Capital Needed:** ₹{report['total_initial_investment_inr']:,.0f}",
        "",
        "## 3. Pricing & Revenue Projection Scenarios",
        f"- **Pricing Model:** {report['recommended_pricing']}",
        f"- **Month 3 Scenario MRR:** ₹{rev['month_3_mrr_inr']:,.0f}/mo",
        f"- **Month 6 Scenario MRR:** ₹{rev['month_6_mrr_inr']:,.0f}/mo",
        f"- **Month 12 Scenario MRR:** ₹{rev['month_12_mrr_inr']:,.0f}/mo (Est. Break-even: {rev['break_even_months']} months)",
        "",
        "## 4. How RKS Can Grow This Product",
        *[f"{idx + 1}. {step}" for idx, step in enumerate(report["growth_playbook"])],
        "",
        "## 5. Risks, Legal & Compliance Gate",
        report["risk_and_compliance"],
    ]
    return "\n".join(lines)


async def get_market_research_dashboard(db: AsyncSession, tenant_id: str) -> dict[str, Any]:
    """Return RND-008 assignment state, saved market research briefs, and global opportunity radar."""
    rnd8 = await db.scalar(
        select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == "RND-008")
    )
    sched = None
    if rnd8:
        sched = await db.scalar(select(AgentSchedule).where(AgentSchedule.agent_id == rnd8.id))

    entries = (
        await db.scalars(
            select(MemoryEntry)
            .where(
                MemoryEntry.tenant_id == tenant_id,
                MemoryEntry.partition == "market_product_research",
                MemoryEntry.is_active.is_(True),
                MemoryEntry.deleted_at.is_(None),
            )
            .order_by(desc(MemoryEntry.created_at))
            .limit(30)
        )
    ).all()

    saved_reports: list[dict[str, Any]] = []
    for entry in entries:
        try:
            payload = json.loads(entry.raw_text)
        except Exception:
            payload = {"title": entry.title, "summary_markdown": entry.summary_text}
        payload["report_id"] = entry.id
        payload["created_at"] = entry.created_at.isoformat() if entry.created_at else None
        payload["decision_status"] = (entry.provenance_json or {}).get(
            "decision_status", "awaiting_director_decision"
        )
        payload["decision_comment"] = (entry.provenance_json or {}).get("decision_comment", "")
        payload["decided_by"] = (entry.provenance_json or {}).get("decided_by", "")
        payload["linked_product_code"] = (entry.provenance_json or {}).get("linked_product_code")
        payload["linked_approval_id"] = (entry.provenance_json or {}).get("linked_approval_id")
        saved_reports.append(payload)

    return {
        "assigned_agent": {
            "agent_code": rnd8.agent_code if rnd8 else "RND-008",
            "name": rnd8.name if rnd8 else "Global Market & Product Research Agent",
            "department_code": rnd8.department_code if rnd8 else "RND",
            "supervisor_seat_code": rnd8.supervisor_seat_code if rnd8 else "H01",
            "manager_agent_code": rnd8.manager_agent_code if rnd8 else "MGT-001",
            "execution_type": rnd8.execution_type if rnd8 else "scheduled",
            "monthly_budget_inr": rnd8.monthly_budget_inr if rnd8 else 150.0,
            "schedule_enabled": bool(sched.is_enabled) if sched else False,
            "status": rnd8.status if rnd8 else "idle",
        },
        "saved_reports": saved_reports,
        "global_radar_catalog": MARKET_OPPORTUNITY_CATALOG,
    }


async def run_market_research(
    db: AsyncSession,
    *,
    tenant_id: str,
    actor_user_id: str,
    run_global_radar: bool = False,
    topic: str = "",
    product_type: str = "SaaS / AI Agent",
    target_budget_inr: float = 100000.0,
    target_market: str = "Global (India + USA + UK)",
) -> dict[str, Any]:
    """Execute RND-008 research scan or custom opportunity analysis and notify H01."""
    now_iso = datetime.now(timezone.utc).isoformat()
    if run_global_radar or not topic.strip():
        targets = [
            dict(item, fits_rks_budget=item["total_initial_investment_inr"] <= max(target_budget_inr, 95000.0))
            for item in MARKET_OPPORTUNITY_CATALOG[:4]
        ]
    else:
        targets = [
            _synthesize_custom_topic_report(
                topic=topic,
                product_type=product_type,
                target_budget_inr=target_budget_inr,
                target_market=target_market,
            )
        ]

    created_reports: list[dict[str, Any]] = []
    for rep in targets:
        rep["analysis_mode"] = "benchmark_intelligence_model"
        rep["analyzed_at"] = now_iso
        rep["analyzed_by_agent"] = "RND-008"
        rep["supervisor_seat"] = "H01"
        md = _format_research_markdown(rep)
        rep["summary_markdown"] = md

        raw_str = json.dumps(rep, ensure_ascii=False)
        chash = hashlib.sha256(f"{rep['code']}:{now_iso}:{raw_str[:120]}".encode("utf-8")).hexdigest()
        entry = MemoryEntry(
            tenant_id=tenant_id,
            layer="L3_KNOWLEDGE",
            partition="market_product_research",
            title=f"[RND-008] {rep['title']}",
            summary_text=md[:1500],
            raw_text=raw_str,
            content_hash=chash,
            version=1,
            is_active=True,
            access_scope="internal",
            provenance_json={
                "agent_code": "RND-008",
                "supervisor_seat_code": "H01",
                "requested_by_user_id": actor_user_id,
                "decision_status": "awaiting_director_decision",
                "analysis_mode": "benchmark_intelligence_model",
            },
            token_estimate=max(1, len(raw_str) // 4),
        )
        db.add(entry)
        await db.flush()
        created_reports.append({**rep, "report_id": entry.id, "decision_status": "awaiting_director_decision"})

    top = created_reports[0]
    db.add(
        Notification(
            tenant_id=tenant_id,
            seat_code="H01",
            channel="in_app",
            title=f"[RND-008 Research Brief for H01] {top['title']}",
            body=(
                f"Demand: {top['demand_score']}/100 ({top['yoy_growth_pct']}) | "
                f"Investment: ₹{top['total_initial_investment_inr']:,.0f} | "
                f"M12 Scenario: ₹{top['revenue_scenarios']['month_12_mrr_inr']:,.0f}/mo | Verdict: {top['verdict']}"
            ),
        )
    )
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="agent",
            actor_id="RND-008",
            action="market_research_completed",
            resource_type="memory_entry",
            resource_id=top["report_id"],
            metadata_json={
                "count": len(created_reports),
                "top_code": top["code"],
                "supervisor_seat": "H01",
                "requested_by": actor_user_id,
            },
        )
    )
    await db.commit()
    return {
        "status": "completed",
        "assigned_agent": "RND-008",
        "supervisor_seat": "H01",
        "reports_created": len(created_reports),
        "reports": created_reports,
    }


async def decide_market_research_opportunity(
    db: AsyncSession,
    *,
    tenant_id: str,
    report_id: str,
    decision: str,
    comment: str,
    decided_by_name: str,
    decided_by_user_id: str,
) -> dict[str, Any]:
    """Executive Director (H01 / Admin / VP) approves MVP launch track, holds, or rejects."""
    entry = await db.scalar(
        select(MemoryEntry).where(
            MemoryEntry.id == report_id,
            MemoryEntry.tenant_id == tenant_id,
            MemoryEntry.partition == "market_product_research",
            MemoryEntry.deleted_at.is_(None),
        )
    )
    if not entry:
        raise ValueError("Market research report not found")

    try:
        payload = json.loads(entry.raw_text)
    except Exception:
        payload = {"code": "RND_PRODUCT", "title": entry.title, "total_initial_investment_inr": 50000.0}

    prov = dict(entry.provenance_json or {})
    linked_product_code = prov.get("linked_product_code")
    linked_approval_id = prov.get("linked_approval_id")

    if decision == "approve_mvp_track":
        status_label = "approved_mvp_track"
        prod_code = f"PROD-{str(payload.get('code', 'RND'))[:28]}"
        existing_prod = await db.scalar(
            select(Product).where(Product.tenant_id == tenant_id, Product.code == prod_code)
        )
        if not existing_prod:
            db.add(
                Product(
                    tenant_id=tenant_id,
                    code=prod_code,
                    name=str(payload.get("title", entry.title))[:160],
                    category=str(payload.get("product_type", "AI SaaS"))[:64],
                    integration_mode="new_product_rnd_track",
                    pricing_model="saas_subscription",
                    status="evaluating",
                    roadmap_summary=str(payload.get("scope_summary", ""))[:500],
                    boundary_schema="isolated_product_tenant_id",
                )
            )
            await db.flush()
        linked_product_code = prod_code

        rnd8 = await db.scalar(
            select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == "RND-008")
        )
        if rnd8:
            approval = await create_approval_request(
                db=db,
                tenant_id=tenant_id,
                requesting_agent=rnd8,
                requested_action=f"Authorize MVP Build Track: {payload.get('title')} (Est. ₹{payload.get('total_initial_investment_inr', 0):,.0f})",
                action_category="product_launch_investment",
                business_reason=comment or f"Recommended by RND-008 and shortlisted by {decided_by_name} for Founder / Executive Director (H01) budget sign-off.",
                supporting_data={
                    "report_id": report_id,
                    "product_code": prod_code,
                    "investment_inr": payload.get("total_initial_investment_inr", 0),
                    "demand_score": payload.get("demand_score", 0),
                    "verdict": payload.get("verdict", ""),
                },
                estimated_cost_inr=float(payload.get("total_initial_investment_inr", 0.0)),
            )
            linked_approval_id = approval.id
    elif decision == "hold_monitor":
        status_label = "hold_monitor"
    else:
        status_label = "rejected"

    prov.update(
        {
            "decision_status": status_label,
            "decision_comment": comment,
            "decided_by": decided_by_name,
            "decided_by_user_id": decided_by_user_id,
            "decided_at": datetime.now(timezone.utc).isoformat(),
            "linked_product_code": linked_product_code,
            "linked_approval_id": linked_approval_id,
        }
    )
    entry.provenance_json = prov

    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=decided_by_user_id,
            action=f"market_research_{status_label}",
            resource_type="memory_entry",
            resource_id=entry.id,
            metadata_json={
                "decision": status_label,
                "linked_product_code": linked_product_code,
                "linked_approval_id": linked_approval_id,
                "comment": comment,
            },
        )
    )
    await db.commit()
    return {
        "status": status_label,
        "report_id": entry.id,
        "linked_product_code": linked_product_code,
        "linked_approval_id": linked_approval_id,
    }
