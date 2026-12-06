"""Six-page app shell covering Modules 1–6 (Milestones 1–4)."""
import streamlit as st
from frontend.components.api import call, ApiError
from frontend.components.style import apply_style

st.set_page_config(
    page_title='SalesGenie AI · Predictive Sales Platform',
    page_icon='◈',
    layout='wide',
    initial_sidebar_state='expanded',
)
apply_style()

with st.sidebar:
    st.markdown('### ◈ SalesGenie AI')
    st.caption('Predictive Sales Intelligence · Modules 1–6')

    roles = ['Admin', 'Sales Manager', 'Sales Rep', 'Viewer']
    if 'user_role' not in st.session_state:
        st.session_state['user_role'] = 'Admin'
    st.session_state['user_role'] = st.selectbox(
        'Workspace Role (RBAC)',
        roles,
        index=roles.index(st.session_state['user_role']),
        help='Demonstrates Role-Based Access Control across API mutations.',
    )

    try:
        health = call('GET', '/health')
        st.caption(f"🟢 API Online · {health.get('active_modules', 6)} Active Modules")
    except ApiError:
        st.caption('🔴 Backend offline — start run_backend.bat')

    st.divider()

nav = st.navigation([
    st.Page('pages/6_Dashboard.py', title='Sales Dashboard', icon=':material/dashboard:', default=True),
    st.Page('pages/1_Lead_Management.py', title='Lead Management', icon=':material/contacts:'),
    st.Page('pages/2_Lead_Intelligence.py', title='Lead Intelligence', icon=':material/psychology:'),
    st.Page('pages/3_AI_Outreach.py', title='AI Outreach', icon=':material/mail:'),
    st.Page('pages/4_Lead_Scoring.py', title='Lead Scoring', icon=':material/insights:'),
    st.Page('pages/5_Conversations.py', title='Conversations & CRM', icon=':material/forum:'),
])
nav.run()
