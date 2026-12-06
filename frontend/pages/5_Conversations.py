"""Module 5: Conversation Intelligence, Meeting Summaries, CRM Sync, and Activity Feed."""
from datetime import datetime
import streamlit as st
import pandas as pd

from frontend.components.api import call, lead_picker, ApiError
from frontend.components.style import hero

hero('Conversation Intelligence & CRM Integration',
     'Extract structured meeting insights, synchronize with Salesforce/HubSpot, and monitor pipeline activity.')

lead = lead_picker('conversations_lead')

tab_convo, tab_crm, tab_feed = st.tabs([
    '🎙️ Meeting & Call Intelligence',
    '🔄 CRM Sync & Field Mapping',
    '🕒 Recent Activity Feed'
])

# ==============================================================================
# TAB 1: Meeting & Call Intelligence
# ==============================================================================
with tab_convo:
    st.subheader('Meeting Summarization & Action Extraction')
    st.write(f"Prospect: **{lead['company_name']}** · Contact: **{lead.get('contact_name') or 'N/A'}**")

    # Load sample transcripts
    samples = []
    try:
        samples = call('GET', '/api/conversations/samples')
    except Exception:
        samples = []

    c_sample, c_type = st.columns([2, 1])
    sample_titles = ['-- Select a pre-loaded sample transcript --'] + [s['title'] for s in samples]
    with c_sample:
        selected_sample_title = st.selectbox('Quick-load sample call transcript', sample_titles, index=1 if samples else 0)
    with c_type:
        default_type = "Discovery Call"
        if selected_sample_title != '-- Select a pre-loaded sample transcript --':
            matched = next((s for s in samples if s['title'] == selected_sample_title), None)
            if matched:
                default_type = matched.get('interaction_type', 'Discovery Call')
        meeting_type = st.selectbox('Interaction type', ['Discovery Call', 'Product Demo', 'Technical Deep-Dive', 'Negotiation', 'Follow-Up'],
                                    index=['Discovery Call', 'Product Demo', 'Technical Deep-Dive', 'Negotiation', 'Follow-Up'].index(default_type) if default_type in ['Discovery Call', 'Product Demo', 'Technical Deep-Dive', 'Negotiation', 'Follow-Up'] else 0)

    title_input = st.text_input('Meeting title', value=selected_sample_title if selected_sample_title != '-- Select a pre-loaded sample transcript --' else f"Discussion with {lead['company_name']}")

    default_text = ""
    if selected_sample_title != '-- Select a pre-loaded sample transcript --':
        matched = next((s for s in samples if s['title'] == selected_sample_title), None)
        if matched:
            default_text = matched['transcript']

    raw_text = st.text_area('Call notes or transcript', value=default_text, height=220,
                            placeholder='Paste customer call notes, transcript lines, or discussion points here...')

    btn_summarize = st.button('Analyze & Save Conversation', type='primary', use_container_width=True)

    if btn_summarize:
        if not raw_text.strip():
            st.error('Please enter or select a transcript before generating a summary.')
        else:
            with st.spinner('Extracting key points, action items, and customer sentiment…'):
                try:
                    payload = {
                        'lead_id': lead['lead_id'],
                        'title': title_input.strip() or f"Call with {lead['company_name']}",
                        'interaction_type': meeting_type,
                        'raw_transcript': raw_text.strip()
                    }
                    res = call('POST', '/api/conversations/summarize', json=payload)
                    st.success('Conversation analyzed and logged to database.')

                    st.markdown('### Executive Summary')
                    st.info(res['executive_summary'])

                    m1, m2 = st.columns([1, 2])
                    sentiment_colors = {
                        'Positive': '🟢 Positive',
                        'Neutral': '🔵 Neutral',
                        'Hesitant': '🟡 Hesitant',
                        'Objections Raised': '🔴 Objections Raised'
                    }
                    m1.metric('Customer Sentiment', sentiment_colors.get(res['sentiment'], res['sentiment']))
                    m2.metric('Interaction Type', res['interaction_type'])

                    c_points, c_actions = st.columns(2)
                    with c_points:
                        st.markdown('#### 📌 Key Discussion Points')
                        for pt in res['key_discussion_points']:
                            st.markdown(f"• {pt}")

                    with c_actions:
                        st.markdown('#### ⚡ Action Items & Next Steps')
                        for item in res['action_items']:
                            p_badge = "🔴 High" if item.get('priority') == 'High' else "🟡 Medium"
                            st.markdown(f"**[{p_badge}]** {item['task']}")
                            st.caption(f"Owner: {item.get('owner', 'Sales Rep')} · Due: {item.get('due', 'TBD')}")
                except Exception as exc:
                    st.error(f"Error analyzing conversation: {exc}")

    # Show previous interactions for this lead
    with st.expander('📜 Interaction History for this Prospect', expanded=False):
        try:
            prev_interactions = call('GET', f"/api/conversations/lead/{lead['lead_id']}")
            if prev_interactions:
                for item in prev_interactions:
                    st.markdown(f"**{item['title']}** ({item['interaction_type']}) — *{item['sentiment']}*")
                    st.write(item['executive_summary'])
                    st.caption(f"Logged at: {item['created_at']}")
                    st.divider()
            else:
                st.info('No prior interactions recorded for this lead.')
        except Exception as exc:
            st.warning(f"Could not load history: {exc}")


# ==============================================================================
# TAB 2: CRM Sync & Field Mapping
# ==============================================================================
with tab_crm:
    st.subheader('Salesforce & HubSpot CRM Synchronization')
    st.caption('Bidirectional field mapping for contacts, activities, and pipeline stages.')

    provider_choice = st.radio('Select CRM target', ['Salesforce', 'HubSpot'], horizontal=True)
    provider_key = provider_choice.lower()

    col_map, col_preview = st.columns([1, 1])

    with col_map:
        st.markdown('#### Field Mapping Specification')
        try:
            mapping_info = call('GET', f"/api/crm/mappings/{provider_key}")
            st.write(f"**Target CRM Object:** `{mapping_info['target_object']}`")

            table_rows = []
            for f in mapping_info['fields']:
                table_rows.append({
                    'Local Source': f['source'],
                    'CRM Destination': f['destination'],
                    'Required': '✅' if f.get('required') else '—'
                })
            st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

            st.caption(f"Excluded from CRM push: {', '.join(mapping_info.get('not_synced', []))}")
        except Exception as exc:
            st.error(f"Failed to fetch CRM mappings: {exc}")

    with col_preview:
        st.markdown('#### Outbound Payload Preview')
        try:
            preview_data = call('GET', f"/api/crm/preview/{provider_key}/{lead['lead_id']}")
            st.write(f"**Operation:** `{preview_data['operation']}`")
            st.json(preview_data['payload'])
        except Exception as exc:
            st.warning(f"Cannot generate preview: {exc}")

    st.divider()
    st.markdown('#### Sync Execution')

    c_mode, c_exec = st.columns([2, 1])
    with c_mode:
        sync_mode = st.radio('Sync mode', ['Dry-Run (Safe Validation)', 'Live Push to CRM'], horizontal=True)
        if sync_mode == 'Live Push to CRM':
            admin_key = st.text_input('X-CRM-Admin-Key', type='password', help='Required for authenticated writes')
        else:
            admin_key = ""

    with c_exec:
        st.write("")
        st.write("")
        trigger_sync = st.button('Execute CRM Sync', type='primary', use_container_width=True)

    if trigger_sync:
        with st.spinner(f"Processing {provider_choice} sync…"):
            try:
                headers = {}
                is_dry = (sync_mode == 'Dry-Run (Safe Validation)')
                if not is_dry:
                    headers['X-CRM-Admin-Key'] = admin_key

                sync_payload = {
                    'dry_run': is_dry,
                    'confirm_live': not is_dry
                }
                res = call('POST', f"/api/crm/sync/{provider_key}/{lead['lead_id']}",
                           json=sync_payload, headers=headers)

                if res['status'] == 'dry_run':
                    st.success(f"✅ Dry-run sync successful! Payload verified for {provider_choice}.")
                    st.write(res['message'])
                else:
                    st.success(f"🚀 Record synced to {provider_choice}! Remote ID: `{res.get('remote_id')}`")
                    st.write(res['message'])
            except Exception as exc:
                st.error(f"Sync failed: {exc}")

    st.markdown('#### Recent CRM Synchronization Logs')
    try:
        logs = call('GET', f"/api/crm/logs?limit=15")
        if logs:
            log_display = []
            for l in logs:
                log_display.append({
                    'Time': l['created_at'][:19].replace('T', ' ') if l.get('created_at') else '',
                    'Lead #': l['lead_id'],
                    'Provider': l['provider'].title(),
                    'Status': l['status'].upper(),
                    'Remote ID': l.get('remote_id') or 'N/A',
                    'Details': l['message']
                })
            st.dataframe(pd.DataFrame(log_display), use_container_width=True, hide_index=True)
        else:
            st.info('No CRM sync attempts logged yet.')
    except Exception as exc:
        st.caption(f"Logs unavailable: {exc}")


# ==============================================================================
# TAB 3: Recent Activity Feed
# ==============================================================================
with tab_feed:
    st.subheader('Pipeline Activity Feed & Timeline')
    st.caption('Unified audit trail of calls, outreach emails, and CRM updates across all accounts.')

    c_filter, c_refresh = st.columns([3, 1])
    with c_filter:
        feed_filter = st.selectbox('Filter by activity type', ['All Activities', 'Meeting Summaries', 'CRM Syncs', 'Outreach Drafts'])
    with c_refresh:
        st.write("")
        st.button('Refresh Feed', use_container_width=True)

    try:
        activities = call('GET', '/api/conversations/recent?limit=40')
        if activities:
            type_mapping = {
                'Meeting Summaries': 'meeting_summary',
                'CRM Syncs': 'crm_sync',
                'Outreach Drafts': 'outreach_draft'
            }
            selected_type = type_mapping.get(feed_filter)

            filtered = [a for a in activities if selected_type is None or a['activity_type'] == selected_type]

            st.write(f"Showing **{len(filtered)}** events:")

            icon_map = {
                'meeting_summary': '🎙️',
                'crm_sync': '🔄',
                'outreach_draft': '✉️'
            }

            for act in filtered:
                icon = icon_map.get(act['activity_type'], '◈')
                time_str = act['created_at'][:19].replace('T', ' ') if act.get('created_at') else ''
                with st.container():
                    col_icon, col_content = st.columns([1, 15])
                    with col_icon:
                        st.markdown(f"### {icon}")
                    with col_content:
                        st.markdown(f"**{act['title']}** · `{act['company_name']}` · *{act['status']}*")
                        st.write(act['description'])
                        st.caption(f"Recorded: {time_str}")
                    st.divider()
        else:
            st.info('No pipeline activities recorded yet. Complete an outreach draft, meeting summary, or CRM sync to see events.')
    except Exception as exc:
        st.error(f"Error loading activity feed: {exc}")

