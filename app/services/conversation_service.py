"""Module 5: Conversation Intelligence & Meeting Summarization Service."""
from datetime import datetime, timezone
import re
from typing import Any
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.lead import Lead
from app.models.sales_interaction import SalesInteraction
from app.models.crm_sync_log import CRMSyncLog
from app.models.outreach_campaign import OutreachCampaign
from app.schemas.conversation import ActivityItem, InteractionCreate, InteractionRead


SAMPLE_TRANSCRIPTS = [
    {
        "title": "Discovery Call: Cloud Analytics Migration",
        "interaction_type": "Discovery Call",
        "transcript": (
            "Sales Rep: Thanks for meeting today, Alex. Could you walk me through your current challenges with sales reporting?\n"
            "Alex (Lead): Right now our pipeline data is scattered across three CRM instances and Google Sheets. "
            "Our forecasting accuracy is under 60%, and leadership is asking for weekly consolidated reports with real-time deal stage tracking.\n"
            "Sales Rep: Understood. What is the timeline for fixing this?\n"
            "Alex: We need a validated solution before Q1 budgeting closes in six weeks. "
            "We have a confirmed budget of $45,000 for automation and pipeline intelligence, but SOC2 compliance and single sign-on are mandatory.\n"
            "Sales Rep: That fits our standard deployment timeline. I can send over our security audit documentation by tomorrow morning.\n"
            "Alex: Excellent. If that passes review, let's schedule a 30-minute technical architecture deep dive with our CTO on Thursday."
        )
    },
    {
        "title": "Product Demo: AI Outreach & Automated Scoring",
        "interaction_type": "Product Demo",
        "transcript": (
            "Sales Rep: In this section of the demo, notice how SalesGenie computes an explainable 0-100 priority score based on company size and engagement.\n"
            "Sarah (VP Sales): This scoring breakdown is exactly what our BDRs need. Currently reps waste 40% of their day guessing which leads to call.\n"
            "Sales Rep: You can also draft personalised outreach emails tailored to the prospect's industry in professional or concise tones.\n"
            "Sarah: Love the email generator. My only concern is CRM sync—can it push new contacts and update lifecycle stages in our HubSpot instance without manual data entry?\n"
            "Sales Rep: Absolutely. We support bidirectional sync for contacts, activities, and deal stages with automatic deduplication.\n"
            "Sarah: Perfect. Please share a proposal covering 15 user seats and standard onboarding by Friday."
        )
    },
    {
        "title": "Pricing & Implementation Review",
        "interaction_type": "Negotiation",
        "transcript": (
            "Sales Rep: Marcus, thanks for reviewing the initial proposal. How is the team feeling about the terms?\n"
            "Marcus (Procurement): The feature set is a great fit, but the upfront implementation fee is 15% higher than our approved project cap.\n"
            "Sales Rep: If we structure this as an annual agreement with quarterly billing, we can bundle the onboarding support into the platform license.\n"
            "Marcus: That would keep us within policy. Can you update the SOW with revised payment milestones and SLA guarantees by Wednesday?\n"
            "Sales Rep: Yes, I will revise the agreement and loop in legal for redline approval today.\n"
            "Marcus: If legal approves by Friday, we are ready to sign and target kickoff for November 15th."
        )
    }
]


def summarize_transcript(transcript: str, lead_name: str = "the prospect", company: str = "the client company") -> dict[str, Any]:
    """Analyze conversation transcript to produce summary, key points, action items, and sentiment."""
    text_lower = transcript.lower()

    # 1. Executive Summary
    pain_points = []
    if "scattered" in text_lower or "manual" in text_lower or "sheets" in text_lower:
        pain_points.append("fragmented data and manual reporting overhead")
    if "forecast" in text_lower or "accuracy" in text_lower:
        pain_points.append("low sales forecasting accuracy and visibility")
    if "budget" in text_lower or "cost" in text_lower or "pricing" in text_lower:
        pain_points.append("budget alignment and procurement milestone review")
    if "compliance" in text_lower or "security" in text_lower or "soc2" in text_lower:
        pain_points.append("security compliance and technical architecture approval")
    if not pain_points:
        pain_points.append("optimising pipeline performance and sales qualification workflows")

    summary = (
        f"Conducted sales discussion with {lead_name} representing {company}. "
        f"Primary focus centered on addressing {', '.join(pain_points)}. "
        f"Stakeholders indicated clear project urgency and defined next evaluation milestones."
    )

    # 2. Key Discussion Points
    key_points = []
    lines = [l.strip() for l in transcript.split("\n") if l.strip()]
    for line in lines:
        if any(term in line.lower() for term in ["timeline", "budget", "need", "challenge", "concern", "accurate", "sync", "proposal", "soc2", "fee", "agreement"]):
            # Format as clean bullet point
            cleaned = re.sub(r'^[A-Za-z0-9 _()-]+:\s*', '', line)
            if len(cleaned) > 25 and len(cleaned) < 220:
                key_points.append(cleaned)
    if len(key_points) < 3:
        key_points = [
            f"Evaluated current operational bottleneck and pipeline visibility across {company}.",
            "Reviewed qualification scoring criteria, CRM integration requirements, and security compliance.",
            "Discussed commercial scope, implementation timeframe, and procurement sign-off process."
        ]
    else:
        key_points = key_points[:5]

    # 3. Action Items Extraction
    action_items = []
    if "security" in text_lower or "soc2" in text_lower:
        action_items.append({"task": "Deliver SOC2 security audit documentation and SSO integration specs", "owner": "Sales Team", "priority": "High", "due": "Within 24 Hours"})
    if "demo" in text_lower or "architecture" in text_lower or "technical" in text_lower:
        action_items.append({"task": "Coordinate technical deep-dive call with CTO / Engineering Lead", "owner": "Sales Engineer", "priority": "High", "due": "Thursday"})
    if "proposal" in text_lower or "sow" in text_lower or "pricing" in text_lower or "seats" in text_lower:
        action_items.append({"task": "Generate revised SOW proposal with quarterly milestones and SLA terms", "owner": "Account Executive", "priority": "High", "due": "Wednesday"})
    if "hubspot" in text_lower or "salesforce" in text_lower or "crm" in text_lower:
        action_items.append({"task": "Verify CRM sync mapping fields for contacts, activities, and pipeline stages", "owner": "Integration Team", "priority": "Medium", "due": "Friday"})
    
    if not action_items:
        action_items = [
            {"task": f"Send comprehensive follow-up email and product collateral to {lead_name}", "owner": "Sales Rep", "priority": "High", "due": "Today"},
            {"task": "Schedule 15-minute qualification review to finalize technical requirements", "owner": "Account Executive", "priority": "Medium", "due": "Next Week"}
        ]

    # 4. Sentiment Analysis
    positive_words = ["excellent", "love", "great", "perfect", "ready", "interested", "promising", "agreed"]
    hesitant_words = ["concern", "higher", "cap", "risk", "delay", "challenge", "scattered", "over"]
    
    pos_score = sum(1 for w in positive_words if w in text_lower)
    hes_score = sum(1 for w in hesitant_words if w in text_lower)

    if pos_score > hes_score + 1:
        sentiment = "Positive"
    elif hes_score > pos_score:
        sentiment = "Hesitant"
    elif "objection" in text_lower or "cannot" in text_lower:
        sentiment = "Objections Raised"
    else:
        sentiment = "Neutral"

    return {
        "executive_summary": summary,
        "key_discussion_points": key_points,
        "action_items": action_items,
        "sentiment": sentiment
    }


def create_interaction(db: Session, payload: InteractionCreate) -> InteractionRead:
    lead = db.query(Lead).filter(Lead.lead_id == payload.lead_id).first()
    lead_name = getattr(lead, "contact_name", "the prospect") or "the prospect"
    company_name = getattr(lead, "company_name", "the organization") or "the organization"

    analysis = summarize_transcript(payload.raw_transcript, lead_name=lead_name, company=company_name)

    interaction = SalesInteraction(
        lead_id=payload.lead_id,
        interaction_type=payload.interaction_type,
        title=payload.title,
        raw_transcript=payload.raw_transcript,
        executive_summary=analysis["executive_summary"],
        key_discussion_points=analysis["key_discussion_points"],
        action_items=analysis["action_items"],
        sentiment=analysis["sentiment"],
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return InteractionRead.model_validate(interaction)


def get_interactions_by_lead(db: Session, lead_id: int) -> list[InteractionRead]:
    records = (
        db.query(SalesInteraction)
        .filter(SalesInteraction.lead_id == lead_id)
        .order_by(desc(SalesInteraction.created_at))
        .all()
    )
    return [InteractionRead.model_validate(r) for r in records]


def get_recent_activity_feed(db: Session, limit: int = 40) -> list[ActivityItem]:
    """Aggregate conversations, CRM syncs, and outreach campaigns into a chronological activity feed."""
    activities: list[ActivityItem] = []

    # 1. Interactions
    interactions = (
        db.query(SalesInteraction, Lead.company_name)
        .join(Lead, SalesInteraction.lead_id == Lead.lead_id)
        .order_by(desc(SalesInteraction.created_at))
        .limit(limit)
        .all()
    )
    for inter, comp_name in interactions:
        activities.append(ActivityItem(
            activity_id=f"interaction_{inter.interaction_id}",
            activity_type="meeting_summary",
            lead_id=inter.lead_id,
            company_name=comp_name,
            title=f"{inter.interaction_type}: {inter.title}",
            description=inter.executive_summary,
            status=inter.sentiment,
            created_at=inter.created_at
        ))

    # 2. CRM Sync Logs
    logs = (
        db.query(CRMSyncLog, Lead.company_name)
        .join(Lead, CRMSyncLog.lead_id == Lead.lead_id)
        .order_by(desc(CRMSyncLog.created_at))
        .limit(limit)
        .all()
    )
    for log, comp_name in logs:
        activities.append(ActivityItem(
            activity_id=f"crm_sync_{log.log_id}",
            activity_type="crm_sync",
            lead_id=log.lead_id,
            company_name=comp_name,
            title=f"CRM Sync ({log.provider.title()}) — {log.operation.replace('_', ' ').title()}",
            description=log.message or f"Sync status: {log.status}. Remote ID: {log.remote_id or 'N/A'}",
            status=log.status.upper(),
            created_at=log.created_at
        ))

    # 3. Outreach Campaigns
    campaigns = (
        db.query(OutreachCampaign, Lead.company_name)
        .join(Lead, OutreachCampaign.lead_id == Lead.lead_id)
        .order_by(desc(OutreachCampaign.created_at))
        .limit(limit)
        .all()
    )
    for camp, comp_name in campaigns:
        activities.append(ActivityItem(
            activity_id=f"outreach_{camp.campaign_id}",
            activity_type="outreach_draft",
            lead_id=camp.lead_id,
            company_name=comp_name,
            title=f"Outreach Draft: {camp.email_subject}",
            description=f"Tone: {camp.tone.title()} | Goal: {camp.communication_goal}",
            status=camp.campaign_status,
            created_at=camp.created_at
        ))

    activities.sort(key=lambda x: x.created_at, reverse=True)
    return activities[:limit]

