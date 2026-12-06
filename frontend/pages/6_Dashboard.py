"""Module 6: Executive Predictive Sales Analytics, Kanban Pipeline & Follow-Up Recommendations."""
import altair as alt
import pandas as pd
import streamlit as st

from frontend.components.api import ApiError, call
from frontend.components.style import hero, kpi_card

hero(
    'Predictive Sales Analytics & Pipeline Command Center',
    'Monitor live conversion forecasts, weighted pipeline value, Kanban deal progression, and AI-prioritized follow-ups.',
    badge='Module 6 · Executive Analytics & Forecasting',
)

# Top Action Bar
act_left, act_seed, act_snap, act_refresh = st.columns([3.5, 1.5, 1.5, 1.0])
with act_left:
    role = st.session_state.get('user_role', 'Admin')
    st.caption(f'Active RBAC Role: **{role}** · Real-time metrics computed from SQLAlchemy & ML pipeline')
with act_seed:
    if st.button('⚡ Load Demo Pipeline', use_container_width=True, help='Seed sample prospects across all 6 modules'):
        try:
            res = call('POST', '/api/analytics/seed-demo')
            st.success(res['message'])
            st.rerun()
        except ApiError as exc:
            st.error(str(exc))
with act_snap:
    if st.button('📸 Save KPI Snapshot', type='primary', use_container_width=True):
        try:
            call('POST', '/api/analytics/snapshot', json={'snapshot_label': 'Executive Dashboard Snapshot'})
            st.success('Analytics snapshot saved to database.')
        except ApiError as exc:
            st.error(str(exc))
with act_refresh:
    if st.button('🔄 Refresh', use_container_width=True):
        st.rerun()

try:
    overview = call('GET', '/api/analytics/overview')
except ApiError as exc:
    st.error(str(exc))
    st.stop()

if overview['total_leads'] == 0:
    st.info(
        'Your pipeline is currently empty. Click **⚡ Load Demo Pipeline** above to populate 10 realistic '
        'prospects with ML scores, outreach drafts, meeting summaries, and CRM logs—or add leads in **Lead Management**.'
    )
    st.stop()

# ==============================================================================
# Executive KPI Ribbon (5 Modern Cards)
# ==============================================================================
k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    kpi_card(
        'Weighted Pipeline',
        f"${overview['weighted_pipeline_value']:,.0f}",
        f"Total Gross: ${overview['pipeline_value']:,.0f}",
        accent='#0F766E',
    )
with k2:
    kpi_card(
        'Conversion Rate',
        f"{overview['conversion_rate']:.1f}%",
        f"{overview['converted_leads']} won · {overview['predicted_conversions']:.1f} ML forecast",
        accent='#176F8E',
    )
with k3:
    kpi_card(
        'Avg Priority Score',
        f"{overview['avg_lead_score']:.1f} / 100",
        f"Avg Win Prob: {overview['avg_conversion_probability']*100:.1f}%",
        accent='#2563EB',
    )
with k4:
    kpi_card(
        'Avg Response Time',
        f"{overview['avg_response_time_hours']:.1f} hrs",
        f"{overview['total_outreach_drafts']} drafts · {overview['total_interactions']} calls",
        accent='#D97706',
    )
with k5:
    kpi_card(
        'Avg Sales Cycle',
        f"{overview['avg_sales_cycle_days']:.1f} days",
        f"{overview['qualified_leads']} qualified · {overview['total_crm_syncs']} CRM syncs",
        accent='#7C3AED',
    )

st.write('')

tab_analytics, tab_kanban, tab_followup = st.tabs([
    '📈 Predictive Analytics & Forecasting',
    '🗂️ Sales Pipeline (Kanban View)',
    '⚡ Automated Follow-Up Recommendations',
])

# ==============================================================================
# TAB 1: Predictive Analytics & Forecasting
# ==============================================================================
with tab_analytics:
    c_forecast, c_funnel = st.columns([1.35, 1], gap='large')

    with c_forecast:
        st.subheader('6-Month Predictive Revenue Trajectory')
        st.caption('Projected weighted pipeline revenue combining deal value tiers and ML conversion probabilities.')
        f_df = pd.DataFrame(overview['forecast_series'])
        f_long = f_df.melt(
            id_vars=['period'],
            value_vars=['baseline_pipeline', 'predicted_revenue', 'optimistic_revenue'],
            var_name='Scenario',
            value_name='Revenue',
        )
        scenario_labels = {
            'baseline_pipeline': 'Baseline Pipeline',
            'predicted_revenue': 'ML Predicted Forecast',
            'optimistic_revenue': 'Upside Scenario',
        }
        f_long['Scenario'] = f_long['Scenario'].map(scenario_labels)

        forecast_chart = (
            alt.Chart(f_long)
            .mark_line(point=True, strokeWidth=3)
            .encode(
                x=alt.X('period:N', sort=None, title='Forecast Horizon'),
                y=alt.Y('Revenue:Q', title='Projected Revenue ($)', axis=alt.Axis(format='$,.0f')),
                color=alt.Color(
                    'Scenario:N',
                    scale=alt.Scale(
                        domain=['Baseline Pipeline', 'ML Predicted Forecast', 'Upside Scenario'],
                        range=['#94A3B8', '#0F766E', '#2563EB'],
                    ),
                    legend=alt.Legend(orient='top'),
                ),
                tooltip=['period:N', 'Scenario:N', alt.Tooltip('Revenue:Q', format='$,.0f')],
            )
            .properties(height=320)
        )
        st.altair_chart(forecast_chart, use_container_width=True)

    with c_funnel:
        st.subheader('Pipeline Funnel by Stage')
        st.caption('Active prospect count and ML-weighted value across lifecycle stages.')
        stage_df = pd.DataFrame(overview['stage_funnel'])
        stage_order = ['New', 'Contacted', 'Qualified', 'Converted']
        funnel_chart = (
            alt.Chart(stage_df)
            .mark_bar(cornerRadiusEnd=6, height=34)
            .encode(
                x=alt.X('weighted_value:Q', title='Weighted Value ($)', axis=alt.Axis(format='$,.0f')),
                y=alt.Y('stage:N', sort=stage_order, title='Stage'),
                color=alt.Color(
                    'stage:N',
                    scale=alt.Scale(
                        domain=stage_order,
                        range=['#64748B', '#F59E0B', '#0EA5E9', '#10B981'],
                    ),
                    legend=None,
                ),
                tooltip=[
                    'stage:N',
                    'count:Q',
                    alt.Tooltip('pipeline_value:Q', title='Gross Value', format='$,.0f'),
                    alt.Tooltip('weighted_value:Q', title='Weighted Value', format='$,.0f'),
                    alt.Tooltip('avg_probability:Q', title='Avg Win Prob', format='.1%'),
                ],
            )
            .properties(height=320)
        )
        st.altair_chart(funnel_chart, use_container_width=True)

    st.divider()
    c_ind, c_dist = st.columns([1.35, 1], gap='large')

    with c_ind:
        st.subheader('Industry Pipeline & Win-Probability Matrix')
        ind_df = pd.DataFrame(overview['industry_metrics'])
        if not ind_df.empty:
            ind_chart = (
                alt.Chart(ind_df)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
                .encode(
                    x=alt.X('industry:N', sort='-y', title='Industry'),
                    y=alt.Y('weighted_value:Q', title='Weighted Pipeline ($)', axis=alt.Axis(format='$,.0f')),
                    color=alt.Color(
                        'avg_score:Q',
                        title='Avg Score',
                        scale=alt.Scale(scheme='tealblues'),
                    ),
                    tooltip=[
                        'industry:N',
                        'count:Q',
                        alt.Tooltip('pipeline_value:Q', title='Gross Value', format='$,.0f'),
                        alt.Tooltip('weighted_value:Q', title='Weighted Value', format='$,.0f'),
                        alt.Tooltip('avg_score:Q', title='Avg Score', format='.1f'),
                        alt.Tooltip('avg_probability:Q', title='Avg Win Prob', format='.1%'),
                    ],
                )
                .properties(height=300)
            )
            st.altair_chart(ind_chart, use_container_width=True)

    with c_dist:
        st.subheader('Priority Tier Mix & ML Model Health')
        dist_df = pd.DataFrame(overview['score_distribution'])
        donut = (
            alt.Chart(dist_df)
            .mark_arc(innerRadius=55, outerRadius=105)
            .encode(
                theta=alt.Theta('count:Q'),
                color=alt.Color(
                    'band:N',
                    scale=alt.Scale(
                        domain=['Critical', 'High', 'Medium', 'Low'],
                        range=['#DC2626', '#F59E0B', '#0284C7', '#94A3B8'],
                    ),
                    legend=alt.Legend(orient='right'),
                ),
                tooltip=['band:N', 'count:Q'],
            )
            .properties(height=210)
        )
        st.altair_chart(donut, use_container_width=True)

        m_stat = overview['model_status']
        if m_stat.get('available') and m_stat.get('metrics'):
            mets = m_stat['metrics']
            st.markdown(
                f"<span class='pill pill-success'>ML Active: {m_stat['model_version']}</span> "
                f"&nbsp; Accuracy: **{mets['accuracy']*100:.1f}%** · ROC-AUC: **{mets['roc_auc']:.2f}** · F1: **{mets['f1']:.2f}**",
                unsafe_allow_html=True,
            )
        else:
            st.caption(f"Mode: {m_stat.get('mode', 'heuristic')} — {m_stat.get('notice', '')}")

    st.caption(overview['methodology_note'])

    with st.expander('📚 Historical Analytics Snapshots (`sales_analytics`)', expanded=False):
        try:
            snaps = call('GET', '/api/analytics/snapshots?limit=15')
            if snaps:
                snap_df = pd.DataFrame([
                    {
                        'ID': s['analytics_id'],
                        'Snapshot': s['snapshot_label'],
                        'Total Leads': s['total_leads'],
                        'Conv. Rate (%)': s['conversion_rate'],
                        'Gross Pipeline ($)': round(s['pipeline_value'], 2),
                        'Weighted Pipeline ($)': round(s['weighted_pipeline_value'], 2),
                        'Avg Score': s['avg_lead_score'],
                        'Recorded (UTC)': s['created_at'][:19].replace('T', ' '),
                    }
                    for s in snaps
                ])
                st.dataframe(snap_df, use_container_width=True, hide_index=True)
            else:
                st.info('No snapshots stored yet. Click **📸 Save KPI Snapshot** above.')
        except ApiError as exc:
            st.warning(str(exc))

# ==============================================================================
# TAB 2: Interactive Kanban Sales Pipeline
# ==============================================================================
with tab_kanban:
    st.subheader('Interactive Kanban Pipeline Board')
    st.caption('Drag-free stage progression: move any prospect across stages and auto-recalculate ML scores.')

    stages = ['New', 'Contacted', 'Qualified', 'Converted']
    stage_colors = {
        'New': ('#E2E8F0', '#334155', '#64748B'),
        'Contacted': ('#FEF3C7', '#92400E', '#F59E0B'),
        'Qualified': ('#E0F2FE', '#075985', '#0284C7'),
        'Converted': ('#DCFCE7', '#166534', '#10B981'),
    }
    cols = st.columns(4, gap='medium')

    for idx, stage_name in enumerate(stages):
        cards = overview['kanban_pipeline'].get(stage_name, [])
        bg, fg, border = stage_colors[stage_name]
        stage_total = sum(c['estimated_value'] for c in cards)

        with cols[idx]:
            st.markdown(
                f"<div class='kanban-header' style='background:{bg}; color:{fg}; border-left:4px solid {border};'>"
                f"<span>{stage_name} ({len(cards)})</span>"
                f"<span>${stage_total:,.0f}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )

            if not cards:
                st.caption('No prospects in this stage.')
                continue

            for card in cards:
                band_cls = {
                    'Critical': 'pill-critical',
                    'High': 'pill-high',
                    'Medium': 'pill-medium',
                    'Low': 'pill-low',
                }.get(card['priority_band'], 'pill-medium')

                st.markdown(
                    f"<div class='kanban-card' style='border-left-color:{border};'>"
                    f"<div style='font-weight:700; font-size:0.98rem; color:#0F172A;'>{card['company_name']}</div>"
                    f"<div style='font-size:0.8rem; color:#64748B; margin-bottom:0.45rem;'>"
                    f"{card.get('contact_name') or 'No contact'} · {card.get('industry') or 'General'}</div>"
                    f"<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:0.35rem;'>"
                    f"<span style='font-weight:700; color:#0F766E;'>${card['estimated_value']:,.0f}</span>"
                    f"<span class='pill {band_cls}'>{card['priority_band']} · {card['lead_score']:.0f}</span>"
                    f"</div>"
                    f"<div style='font-size:0.78rem; color:#475569;'>"
                    f"Win Prob: <b>{card['conversion_probability']*100:.1f}%</b> · Eng: {card['engagement_score']:.0f}/100"
                    f"</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

                next_stage = st.selectbox(
                    'Move stage',
                    stages,
                    index=stages.index(stage_name),
                    key=f"kanban_move_{card['lead_id']}",
                    label_visibility='collapsed',
                )
                if next_stage != stage_name:
                    try:
                        call(
                            'PATCH',
                            f"/api/analytics/pipeline/{card['lead_id']}/stage",
                            json={'lead_status': next_stage, 'recompute_score': True},
                        )
                        st.toast(f"Moved {card['company_name']} to {next_stage}")
                        st.rerun()
                    except ApiError as exc:
                        st.error(str(exc))

# ==============================================================================
# TAB 3: Automated Follow-Up Recommendations Panel
# ==============================================================================
with tab_followup:
    st.subheader('Automated Follow-Up Recommendations Queue')
    st.caption('Prioritized next-best-action queue ranked by urgency, ML win probability, and engagement signals.')

    f_col1, f_col2 = st.columns([1, 1])
    prio_filter = f_col1.selectbox('Filter by Priority', ['All', 'High', 'Medium', 'Low'])
    stage_filter = f_col2.selectbox('Filter by Stage', ['All', 'New', 'Contacted', 'Qualified', 'Converted'])

    recs = overview['follow_up_recommendations']
    filtered_recs = [
        r for r in recs
        if (prio_filter == 'All' or r['priority'] == prio_filter)
        and (stage_filter == 'All' or r['lead_status'] == stage_filter)
    ]

    if not filtered_recs:
        st.info('No follow-up recommendations match the selected filters.')
    else:
        for r in filtered_recs:
            prio_cls = {
                'High': 'pill-critical',
                'Medium': 'pill-high',
                'Low': 'pill-success',
            }.get(r['priority'], 'pill-medium')

            with st.container():
                left, mid, right = st.columns([2.2, 2.5, 1.3])
                with left:
                    st.markdown(f"#### {r['company_name']} · `{r['lead_status']}`")
                    st.caption(
                        f"Contact: {r.get('contact_name') or 'N/A'} · Industry: {r.get('industry') or 'General'} · "
                        f"Deal Est: **${r['estimated_value']:,.0f}**"
                    )
                    st.markdown(
                        f"<span class='pill {prio_cls}'>{r['priority']} Priority</span> "
                        f"&nbsp; Score: **{r['lead_score']:.0f}/100** · Win Prob: **{r['conversion_probability']*100:.1f}%**",
                        unsafe_allow_html=True,
                    )
                with mid:
                    st.markdown(f"**Next Action:** {r['recommended_action']}")
                    st.write(r['reason'])
                    st.caption(f"📡 **Channel Mix:** {r['channel_mix']} &nbsp;|&nbsp; ⏰ **Timing:** {r['timing']}")
                with right:
                    if st.button('✉️ Draft Email', key=f"jump_outreach_{r['lead_id']}", use_container_width=True):
                        st.session_state['jump_lead_id'] = r['lead_id']
                        st.switch_page('pages/3_AI_Outreach.py')
                    if st.button('🎙️ Log / Sync', key=f"jump_convo_{r['lead_id']}", use_container_width=True):
                        st.session_state['jump_lead_id'] = r['lead_id']
                        st.switch_page('pages/5_Conversations.py')
                st.divider()
