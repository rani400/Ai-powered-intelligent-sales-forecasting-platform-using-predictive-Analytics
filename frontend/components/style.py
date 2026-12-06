import streamlit as st

CSS = '''
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], [data-testid="stApp"] {
    font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
}

.stApp {
    background: #F4F7FB;
    color: #16243B;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0D1B2A 0%, #15293E 100%);
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}

[data-testid="stSidebar"] * {
    color: #E2E8F0 !important;
}

[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] * {
    color: #16243B !important;
}

[data-testid="stSidebarNavLink"][aria-current="page"] {
    background: linear-gradient(90deg, #0F766E 0%, #176F8E 100%);
    border-radius: 10px;
    font-weight: 700;
}

[data-testid="stSidebarNavLink"]:hover {
    background: rgba(255, 255, 255, 0.08);
    border-radius: 10px;
}

.block-container {
    max-width: 1320px;
    padding-top: 1.8rem;
    padding-bottom: 3rem;
}

h1, h2, h3, h4 {
    letter-spacing: -0.025em;
    color: #0F1E36;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 14px 18px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}

[data-testid="stMetricLabel"] {
    font-weight: 600;
    color: #475569;
}

[data-testid="stForm"], [data-testid="stExpander"] {
    border: 1px solid #E2E8F0;
    background: #FFFFFF;
    border-radius: 14px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}

.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #0F766E 0%, #176F8E 100%);
    border: none;
    border-radius: 9px;
    font-weight: 600;
    color: #FFFFFF;
    box-shadow: 0 3px 10px rgba(15, 118, 110, 0.22);
}

.stButton > button {
    border-radius: 9px;
    font-weight: 600;
}

[data-testid="stDataFrame"] {
    background: #FFFFFF;
    border-radius: 12px;
    border: 1px solid #E2E8F0;
}

.hero {
    padding: 1.45rem 1.75rem;
    background: linear-gradient(115deg, #0F172A 0%, #133B5C 55%, #0F766E 100%);
    border-radius: 16px;
    margin-bottom: 1.4rem;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12);
    border: 1px solid rgba(255, 255, 255, 0.1);
}

.hero-badge {
    display: inline-block;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    background: rgba(20, 184, 166, 0.22);
    border: 1px solid rgba(94, 234, 212, 0.45);
    color: #99F6E4;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin-bottom: 0.55rem;
}

.hero h1 {
    color: #FFFFFF !important;
    margin: 0;
    font-size: 1.95rem;
    font-weight: 800;
}

.hero p {
    color: #CBD5E1;
    margin: 0.45rem 0 0 0;
    font-size: 0.96rem;
}

.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 4px solid #0F766E;
    border-radius: 14px;
    padding: 1rem 1.15rem;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
    height: 100%;
}

.kpi-label {
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #64748B;
    margin-bottom: 0.35rem;
}

.kpi-value {
    font-size: 1.65rem;
    font-weight: 800;
    color: #0F172A;
    line-height: 1.15;
}

.kpi-sub {
    font-size: 0.8rem;
    color: #0F766E;
    font-weight: 600;
    margin-top: 0.35rem;
}

.section-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 1.1rem 1.25rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    margin-bottom: 1rem;
}

.kanban-header {
    padding: 0.65rem 0.9rem;
    border-radius: 10px;
    font-weight: 700;
    font-size: 0.92rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.75rem;
}

.kanban-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 4px solid #176F8E;
    border-radius: 11px;
    padding: 0.85rem 0.95rem;
    margin-bottom: 0.6rem;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
}

.pill {
    display: inline-block;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    background: #E0F2FE;
    color: #0369A1;
    font-size: 0.75rem;
    font-weight: 700;
}

.pill-critical { background: #FEE2E2; color: #B91C1C; }
.pill-high { background: #FEF3C7; color: #B45309; }
.pill-medium { background: #E0F2FE; color: #0369A1; }
.pill-low { background: #F1F5F9; color: #475569; }
.pill-success { background: #DCFCE7; color: #15803D; }

section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] {
    padding-top: 1.1rem;
}
</style>
'''


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title: str, description: str, badge: str = 'SalesGenie AI · Predictive Platform'):
    st.markdown(
        f'<div class="hero">'
        f'<div class="hero-badge">{badge}</div>'
        f'<h1>{title}</h1>'
        f'<p>{description}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, subtext: str, accent: str = '#0F766E'):
    st.markdown(
        f'<div class="kpi-card" style="border-top-color:{accent};">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-sub" style="color:{accent};">{subtext}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
