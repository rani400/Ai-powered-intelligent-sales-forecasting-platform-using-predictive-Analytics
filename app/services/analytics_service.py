"""Module 6: Sales Analytics, Predictive Pipeline Forecasting, Kanban & Follow-Up Engine."""
from collections import defaultdict
from datetime import datetime, timezone
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.ml.evaluate import model_status
from app.ml.predict import predict
from app.models import (
    CompanyInsight,
    CRMSyncLog,
    Lead,
    LeadScore,
    OutreachCampaign,
    SalesAnalytics,
    SalesInteraction,
)
from app.schemas.analytics import (
    AnalyticsOverview,
    FollowUpRecommendation,
    ForecastPoint,
    IndustryMetric,
    KanbanCard,
    ScoreBucket,
    StageMetric,
)
from app.services import conversation_service, intelligence_service, outreach_service, scoring_service
from app.services.recommendation_service import recommend
from app.services.scoring_service import score_factors

STAGES = ('New', 'Contacted', 'Qualified', 'Converted')

SIZE_DEAL_VALUES = {
    '1-10': 8500.0,
    '11-50': 24000.0,
    '51-200': 55000.0,
    '201-500': 115000.0,
    '500+': 240000.0,
}


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def estimate_deal_value(company_size: str | None) -> float:
    return SIZE_DEAL_VALUES.get((company_size or '').strip(), 20000.0)


def _channel_and_timing(lead: Lead, priority: str) -> tuple[str, str]:
    if lead.lead_status == 'Converted':
        return 'Account Handoff + Kickoff Call', 'Within 48 hours'
    if lead.lead_status == 'Qualified':
        return 'Executive Call + Tailored Proposal Email', 'Today (High Intent)'
    if lead.lead_status == 'Contacted':
        return 'Follow-Up Email + LinkedIn Touchpoint', 'Within 24 hours' if priority == 'High' else 'In 2 business days'
    if priority == 'High':
        return 'Personalized Intro Email + Discovery Call', 'Within 12 hours'
    return 'Automated Nurture Email + Profile Enrichment', 'In 3–5 business days'


def compute_overview(db: Session) -> AnalyticsOverview:
    leads = db.scalars(select(Lead).order_by(Lead.lead_id.asc())).all()
    total_leads = len(leads)
    active_leads_list = [l for l in leads if l.is_active]
    active_leads = len(active_leads_list)
    qualified_leads = sum(1 for l in active_leads_list if l.lead_status == 'Qualified')
    converted_leads = sum(1 for l in active_leads_list if l.lead_status == 'Converted')
    conversion_rate = round((converted_leads / active_leads) * 100.0, 2) if active_leads else 0.0

    # Batch-fetch latest scores and insights to avoid N+1 queries
    all_scores = db.scalars(
        select(LeadScore).order_by(LeadScore.created_at.desc(), LeadScore.score_id.desc())
    ).all()
    latest_score_map: dict[int, LeadScore] = {}
    for s in all_scores:
        if s.lead_id not in latest_score_map:
            latest_score_map[s.lead_id] = s

    insight_lead_ids = set(db.scalars(select(CompanyInsight.lead_id).distinct()).all())

    # Fetch first outreach/interaction per lead for response-time calculation
    first_outreach: dict[int, datetime] = {}
    for lid, c_at in db.execute(
        select(OutreachCampaign.lead_id, func.min(OutreachCampaign.created_at)).group_by(OutreachCampaign.lead_id)
    ).all():
        first_outreach[lid] = _to_utc(c_at)

    for lid, i_at in db.execute(
        select(SalesInteraction.lead_id, func.min(SalesInteraction.created_at)).group_by(SalesInteraction.lead_id)
    ).all():
        dt = _to_utc(i_at)
        if lid not in first_outreach or (dt and dt < first_outreach[lid]):
            first_outreach[lid] = dt

    total_outreach = db.scalar(select(func.count()).select_from(OutreachCampaign)) or 0
    total_interactions = db.scalar(select(func.count()).select_from(SalesInteraction)) or 0
    total_crm_syncs = db.scalar(select(func.count()).select_from(CRMSyncLog)) or 0

    stage_buckets: dict[str, list[KanbanCard]] = {st: [] for st in STAGES}
    stage_stats: dict[str, dict] = {st: {'count': 0, 'val': 0.0, 'wval': 0.0, 'probs': []} for st in STAGES}
    industry_stats: dict[str, dict] = defaultdict(lambda: {'count': 0, 'val': 0.0, 'wval': 0.0, 'scores': [], 'probs': []})
    score_bands = {'Critical': 0, 'High': 0, 'Medium': 0, 'Low': 0}

    follow_ups: list[FollowUpRecommendation] = []
    response_deltas_hours: list[float] = []
    cycle_days_list: list[float] = []
    all_score_vals: list[float] = []
    all_prob_vals: list[float] = []

    now_utc = datetime.now(timezone.utc)

    for lead in active_leads_list:
        deal_val = estimate_deal_value(lead.company_size)
        saved = latest_score_map.get(lead.lead_id)
        if saved is not None:
            l_score = float(saved.score)
            p_band = saved.priority_band
            prob = float(saved.conversion_probability if saved.conversion_probability is not None else 0.0)
            pred_mode = saved.prediction_mode
            rec_action = saved.recommended_action
            rec_reason = saved.recommendation_reason
            rec_priority = saved.recommendation_priority
            rec_goal = saved.suggested_outreach_goal
        else:
            l_score, p_band, _ = score_factors(lead, lead.lead_id in insight_lead_ids)
            prob, pred_mode, _ = predict(lead)
            rec = recommend(lead, l_score, prob)
            rec_action = rec['recommended_action']
            rec_reason = rec['recommendation_reason']
            rec_priority = rec['recommendation_priority']
            rec_goal = rec['suggested_outreach_goal']

        weighted_val = round(deal_val * prob, 2)
        all_score_vals.append(l_score)
        all_prob_vals.append(prob)
        score_bands[p_band] = score_bands.get(p_band, 0) + 1

        st_key = lead.lead_status if lead.lead_status in stage_stats else 'New'
        stage_stats[st_key]['count'] += 1
        stage_stats[st_key]['val'] += deal_val
        stage_stats[st_key]['wval'] += weighted_val
        stage_stats[st_key]['probs'].append(prob)

        ind_key = (lead.industry or 'Unspecified').strip() or 'Unspecified'
        industry_stats[ind_key]['count'] += 1
        industry_stats[ind_key]['val'] += deal_val
        industry_stats[ind_key]['wval'] += weighted_val
        industry_stats[ind_key]['scores'].append(l_score)
        industry_stats[ind_key]['probs'].append(prob)

        stage_buckets[st_key].append(
            KanbanCard(
                lead_id=lead.lead_id,
                company_name=lead.company_name,
                contact_name=lead.contact_name,
                industry=lead.industry,
                lead_status=st_key,
                company_size=lead.company_size,
                engagement_score=float(lead.engagement_score),
                estimated_value=deal_val,
                lead_score=l_score,
                priority_band=p_band,
                conversion_probability=prob,
                prediction_mode=pred_mode,
                recommended_action=rec_action,
                suggested_outreach_goal=rec_goal,
            )
        )

        channel_mix, timing = _channel_and_timing(lead, rec_priority)
        follow_ups.append(
            FollowUpRecommendation(
                lead_id=lead.lead_id,
                company_name=lead.company_name,
                contact_name=lead.contact_name,
                industry=lead.industry,
                lead_status=st_key,
                lead_score=l_score,
                conversion_probability=prob,
                priority=rec_priority,
                recommended_action=rec_action,
                reason=rec_reason,
                channel_mix=channel_mix,
                timing=timing,
                suggested_outreach_goal=rec_goal,
                estimated_value=deal_val,
            )
        )

        c_at = _to_utc(lead.created_at)
        u_at = _to_utc(lead.updated_at)
        if c_at and lead.lead_id in first_outreach and first_outreach[lead.lead_id]:
            delta_h = max(0.2, (first_outreach[lead.lead_id] - c_at).total_seconds() / 3600.0)
            response_deltas_hours.append(delta_h)
        if c_at and lead.lead_status in ('Qualified', 'Converted') and u_at:
            days = max(1.0, (u_at - c_at).total_seconds() / 86400.0)
            cycle_days_list.append(days)
        elif c_at:
            days = max(1.0, (now_utc - c_at).total_seconds() / 86400.0)
            cycle_days_list.append(days)

    pipeline_value = round(sum(s['val'] for s in stage_stats.values()), 2)
    weighted_pipeline_value = round(sum(s['wval'] for s in stage_stats.values()), 2)
    predicted_conversions = round(sum(all_prob_vals), 2)
    avg_lead_score = round(sum(all_score_vals) / len(all_score_vals), 2) if all_score_vals else 0.0
    avg_conversion_prob = round(sum(all_prob_vals) / len(all_prob_vals), 4) if all_prob_vals else 0.0
    avg_response_hours = round(sum(response_deltas_hours) / len(response_deltas_hours), 2) if response_deltas_hours else 4.2
    avg_cycle_days = round(sum(cycle_days_list) / len(cycle_days_list), 1) if cycle_days_list else 14.0

    stage_funnel = [
        StageMetric(
            stage=st,
            count=stage_stats[st]['count'],
            pipeline_value=round(stage_stats[st]['val'], 2),
            weighted_value=round(stage_stats[st]['wval'], 2),
            avg_probability=round(sum(stage_stats[st]['probs']) / len(stage_stats[st]['probs']), 4)
            if stage_stats[st]['probs']
            else 0.0,
        )
        for st in STAGES
    ]

    industry_metrics = sorted(
        [
            IndustryMetric(
                industry=ind,
                count=d['count'],
                pipeline_value=round(d['val'], 2),
                weighted_value=round(d['wval'], 2),
                avg_score=round(sum(d['scores']) / len(d['scores']), 2),
                avg_probability=round(sum(d['probs']) / len(d['probs']), 4),
            )
            for ind, d in industry_stats.items()
        ],
        key=lambda x: x.weighted_value,
        reverse=True,
    )

    score_distribution = [
        ScoreBucket(band=b, count=score_bands.get(b, 0))
        for b in ('Critical', 'High', 'Medium', 'Low')
    ]

    for st in stage_buckets:
        stage_buckets[st].sort(key=lambda c: (c.lead_score, c.conversion_probability), reverse=True)

    priority_rank = {'High': 0, 'Medium': 1, 'Low': 2}
    follow_ups.sort(
        key=lambda r: (priority_rank.get(r.priority, 3), -r.conversion_probability, -r.lead_score)
    )

    # Predictive 6-month trajectory derived from current weighted pipeline
    base_monthly = max(weighted_pipeline_value / 3.0, 15000.0) if active_leads else 0.0
    multipliers = [0.72, 0.85, 1.0, 1.14, 1.29, 1.46]
    months = ['Month 1 (Current)', 'Month 2', 'Month 3', 'Month 4', 'Month 5', 'Month 6']
    forecast_series = [
        ForecastPoint(
            period=m,
            baseline_pipeline=round(base_monthly * (0.88 + 0.04 * idx), 2),
            predicted_revenue=round(base_monthly * mult, 2),
            optimistic_revenue=round(base_monthly * mult * 1.22, 2),
            expected_conversions=round(predicted_conversions * (0.25 + 0.15 * idx), 2),
        )
        for idx, (m, mult) in enumerate(zip(months, multipliers))
    ]

    return AnalyticsOverview(
        total_leads=total_leads,
        active_leads=active_leads,
        qualified_leads=qualified_leads,
        converted_leads=converted_leads,
        conversion_rate=conversion_rate,
        pipeline_value=pipeline_value,
        weighted_pipeline_value=weighted_pipeline_value,
        predicted_conversions=predicted_conversions,
        avg_response_time_hours=avg_response_hours,
        avg_sales_cycle_days=avg_cycle_days,
        avg_lead_score=avg_lead_score,
        avg_conversion_probability=avg_conversion_prob,
        total_outreach_drafts=total_outreach,
        total_interactions=total_interactions,
        total_crm_syncs=total_crm_syncs,
        stage_funnel=stage_funnel,
        industry_metrics=industry_metrics,
        score_distribution=score_distribution,
        kanban_pipeline=stage_buckets,
        follow_up_recommendations=follow_ups,
        forecast_series=forecast_series,
        model_status=model_status(),
        methodology_note=(
            'Pipeline value uses deterministic company-size tier estimates weighted by ML/heuristic conversion probability. '
            'Forecasting curves project synthetic demonstration pipeline growth and are not audited financial revenue guarantees.'
        ),
    )


def save_snapshot(db: Session, label: str = 'Pipeline Snapshot') -> SalesAnalytics:
    overview = compute_overview(db)
    snapshot = SalesAnalytics(
        snapshot_label=label,
        total_leads=overview.total_leads,
        active_leads=overview.active_leads,
        qualified_leads=overview.qualified_leads,
        converted_leads=overview.converted_leads,
        conversion_rate=overview.conversion_rate,
        pipeline_value=overview.pipeline_value,
        weighted_pipeline_value=overview.weighted_pipeline_value,
        avg_response_time_hours=overview.avg_response_time_hours,
        avg_sales_cycle_days=overview.avg_sales_cycle_days,
        avg_lead_score=overview.avg_lead_score,
        avg_conversion_probability=overview.avg_conversion_probability,
        stage_breakdown={s.stage: s.model_dump() for s in overview.stage_funnel},
        industry_breakdown={i.industry: i.model_dump() for i in overview.industry_metrics},
    )
    db.add(snapshot)
    db.commit()
    db.refresh(snapshot)
    return snapshot


def list_snapshots(db: Session, limit: int = 30) -> list[SalesAnalytics]:
    return db.scalars(
        select(SalesAnalytics).order_by(desc(SalesAnalytics.created_at), desc(SalesAnalytics.analytics_id)).limit(limit)
    ).all()


DEMO_PROSPECTS = [
    ('Northstar Retail', 'Retail', 'Asha Menon', 'asha@northstar.example', '+91 9000000011', 'Qualified', '51-200', 84, 'Webinar', 'Evaluating inventory & demand forecasting automation.'),
    ('BrightLine Systems', 'Technology', 'Rohan Shah', 'rohan@brightline.example', '+91 9000000012', 'Contacted', '11-50', 68, 'Referral', 'Needs unified CRM pipeline tracking and outreach automation.'),
    ('Evergreen Health', 'Healthcare', 'Meera Rao', 'meera@evergreen.example', '+91 9000000013', 'Qualified', '201-500', 79, 'Partner', 'Requires SOC2 compliance and workflow analytics.'),
    ('MetroFab Works', 'Manufacturing', 'Arjun Iyer', 'arjun@metrofab.example', '+91 9000000014', 'New', '51-200', 52, 'Website', 'Looking into predictive lead scoring for regional distributors.'),
    ('BluePeak Finance', 'Finance', 'Kavya Nair', 'kavya@bluepeak.example', '+91 9000000015', 'Converted', '500+', 94, 'Executive Intro', 'Signed annual deployment for predictive revenue team.'),
    ('OpenPath Learning', 'Education', 'Dev Kumar', 'dev@openpath.example', '+91 9000000016', 'New', '1-10', 28, 'Inbound Form', 'Early exploratory inquiry for admissions team.'),
    ('Vertex Cloud AI', 'Technology', 'Vikram Patel', 'vikram@vertexcloud.example', '+91 9000000017', 'Qualified', '201-500', 88, 'Product Demo', 'Comparing HubSpot bidirectional sync & AI call summaries.'),
    ('Apex Logistics', 'Manufacturing', 'Priya Verma', 'priya@apexlogistics.example', '+91 9000000018', 'Contacted', '500+', 74, 'Trade Show', 'Requested ROI model and multi-region pipeline dashboard.'),
    ('ClearCare Clinics', 'Healthcare', 'Siddharth Rao', 'sid@clearcare.example', '+91 9000000019', 'Converted', '51-200', 91, 'Referral', 'Onboarded 20 seats with Salesforce integration.'),
    ('FinEdge Capital', 'Finance', 'Ananya Gupta', 'ananya@finedge.example', '+91 9000000020', 'Contacted', '201-500', 63, 'Outbound', 'Interested in compliance-ready outreach drafts.'),
]


def seed_demo_pipeline(db: Session) -> dict:
    """Populate a clean demonstration dataset across all 6 modules if leads are missing."""
    existing_emails = set(db.scalars(select(Lead.email).where(Lead.email.is_not(None))).all())
    created_leads: list[Lead] = []

    for company, ind, contact, email, phone, status, size, eng, source, notes in DEMO_PROSPECTS:
        if email.lower() in existing_emails:
            continue
        lead = Lead(
            company_name=company,
            industry=ind,
            contact_name=contact,
            email=email.lower(),
            phone=phone,
            lead_status=status,
            company_size=size,
            engagement_score=float(eng),
            source=source,
            notes=notes,
            is_active=True,
        )
        db.add(lead)
        db.flush()
        created_leads.append(lead)

    db.commit()
    for lead in created_leads:
        db.refresh(lead)
        intelligence_service.analyze(db, lead)
        scoring_service.compute(db, lead)

    # Add sample outreach drafts, meeting summaries, and CRM dry-run logs for top leads
    all_leads = db.scalars(select(Lead).order_by(Lead.lead_id.asc())).all()
    if all_leads and (db.scalar(select(func.count()).select_from(OutreachCampaign)) or 0) == 0:
        from app.schemas.outreach import OutreachCreate
        for lead in all_leads[:3]:
            outreach_service.generate(
                db,
                lead,
                OutreachCreate(
                    lead_id=lead.lead_id,
                    tone='Professional',
                    communication_goal='Discovery call',
                    email_length='Medium',
                ),
            )

    if all_leads and (db.scalar(select(func.count()).select_from(SalesInteraction)) or 0) == 0:
        from app.schemas.conversation import InteractionCreate
        for idx, sample in enumerate(conversation_service.SAMPLE_TRANSCRIPTS):
            target = all_leads[idx % len(all_leads)]
            conversation_service.create_interaction(
                db,
                InteractionCreate(
                    lead_id=target.lead_id,
                    title=sample['title'],
                    interaction_type=sample['interaction_type'],
                    raw_transcript=sample['transcript'],
                ),
            )

    if all_leads and (db.scalar(select(func.count()).select_from(CRMSyncLog)) or 0) == 0:
        for idx, target in enumerate(all_leads[:3]):
            provider = 'salesforce' if idx % 2 == 0 else 'hubspot'
            op_name = 'create' if provider == 'salesforce' else 'upsert_by_email'
            db.add(
                CRMSyncLog(
                    lead_id=target.lead_id,
                    provider=provider,
                    operation=op_name,
                    status='dry_run',
                    message=f'Demo dry-run sync validated for {provider.title()}',
                )
            )
        db.commit()

    if (db.scalar(select(func.count()).select_from(SalesAnalytics)) or 0) == 0:
        save_snapshot(db, label='Initial Demo Baseline')

    return {
        'inserted_leads': len(created_leads),
        'total_leads': len(all_leads),
        'message': 'Demo pipeline ready across Modules 1–6.',
    }
