
import streamlit as st

from components.sidebar import render_sidebar

from views.overview import render_overview
from views.demographics import render_demographics
from views.services import render_services
from views.contracts import render_contracts
from views.financials import render_financials
from views.churn import render_churn
from views.statistical_analysis import render_statistical_analysis
from views.predictive_analysis import render_predictive_analysis


# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="PwC | Telecom Customer Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ---------------------------------------------------------
# DESIGN SYSTEM
# ---------------------------------------------------------

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background: var(--background-color);
    }

    .block-container {
        max-width: 1700px;
        padding: 2rem 2.2rem 3rem 2.2rem;
    }

    [data-testid="stSidebar"] {
        background: var(--secondary-background-color);
        border-right: 1px solid var(--secondary-background-color);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.5rem;
    }

    .brand {
        padding: 8px 8px 24px 8px;
        border-bottom: 1px solid #ECEBF2;
        margin-bottom: 22px;
    }

    .brand-title {
        color: var(--text-color);
        font-size: 21px;
        font-weight: 800;
        letter-spacing: -0.7px;
    }

    .brand-subtitle {
        color: var(--text-color);
        font-size: 11px;
        margin-top: 3px;
        letter-spacing: 1px;
        text-transform: uppercase;
    }

    .page-eyebrow {
        color: #E87536;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 7px;
    }

    .page-title {
        color: var(--text-color);
        font-size: 31px;
        font-weight: 800;
        letter-spacing: -1.2px;
        margin: 0;
        text-align: center;
    }

    .page-subtitle {
        color: var(--text-color);
        font-size: 13px;
        margin-top: 6px;
        margin-bottom: 24px;
        text-align: center;
    }

    .section-title {
        color: var(--text-color);
        font-size: 18px;
        font-weight: 750;
        margin-bottom: 3px;
    }

    .section-caption {
        color: var(--text-color);
        font-size: 12px;
        margin-bottom: 15px;
    }

    .kpi-card {
        background: var(--secondary-background-color);
        border: 1px solid var(--secondary-background-color);
        border-radius: 17px;
        height: 130px;
        min-height: 130px;
        padding: 18px 19px;
        box-shadow: 0 7px 24px rgba(40,38,75,0.045);
        position: relative;
        overflow: hidden;
    }

    .kpi-card:after {
        content: "";
        position: absolute;
        width: 95px;
        height: 95px;
        border-radius: 50%;
        right: -30px;
        bottom: -45px;
        background: var(--accent-bg);
        opacity: 0.65;
    }

    .kpi-top {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 14px;
    }

    .kpi-icon {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 34px;
        height: 34px;
        border-radius: 11px;
        background: var(--accent-bg);
        color: var(--accent);
        font-size: 17px;
    }

    .kpi-label {
        color: var(--text-color);
        font-size: 12px;
        font-weight: 600;
    }

    .kpi-value {
        color: var(--text-color);
        font-size: 27px;
        font-weight: 800;
        letter-spacing: -0.9px;
        line-height: 1.2;
    }

    .kpi-description {
        color: var(--text-color);
        font-size: 10px;
        margin-top: 7px;
    }

    .profile-footer {
        border-top: 1px solid var(--secondary-background-color);
        margin-top: 30px;
        padding: 18px 8px 8px 8px;
        color: var(--text-color);
        font-size: 11px;
    }

    .profile-name {
        color: var(--text-color);
        font-size: 16px;
        font-weight: 800;
        letter-spacing: -0.3px;
        margin-bottom: 5px;
    }

    .profile-role {
        color: var(--text-color);
        font-size: 11px;
        line-height: 1.6;
        margin-bottom: 13px;
    }

    .profile-links {
        display: flex;
        flex-direction: column;
        gap: 9px;
    }

    .profile-links a {
        color: #E87536;
        font-size: 12px;
        font-weight: 650;
        text-decoration: none;
    }

    .profile-links a:hover {
        text-decoration: underline;
    }

    div[data-testid="stSelectbox"] > div > div {
        border-radius: 10px;
        border-color: var(--secondary-background-color);
        background: var(--background-color);
    }

    div[data-testid="stPlotlyChart"] {
        border-radius: 12px;
    }

    h1, h2, h3 {
        color: var(--text-color);
    }

    @media (max-width: 900px) {
        .block-container {
            padding: 1rem;
        }

        .page-title {
            font-size: 25px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# NAVIGATION
# ---------------------------------------------------------

page = render_sidebar()


# ---------------------------------------------------------
# PROJECT BRANDING
# ---------------------------------------------------------

brand_col, _ = st.columns([1, 11])
with brand_col:
    st.image("assets/pwc_logo.svg", width=92)


# ---------------------------------------------------------
# PAGE HEADER
# ---------------------------------------------------------

page_descriptions = {
    "Overview": "A complete view of your telecom customer base.",
    "Demographics": "Understand who your customers are.(Retained Only)",
    "Services": "Explore customer subscriptions and service adoption.(Retained Only)",
    "Contracts": "Explore contract distribution and retained-customer demographics.(Retained Only)",
    "Financials": "Explore monthly charges and customer value.(Retained Only)",
    "Churn Analysis": "Explore customer retention and churn patterns.",
    "Statistical Analysis": "Explore statistical relationships and significance.",
    "Predictive Analysis": "Explore customer churn prediction models.",
}

page_titles = {
    "Overview": "Customer Overview",
    "Demographics": "Customer Demographics",
    "Services": "Service Analysis",
    "Contracts": "Contract Analysis",
    "Financials": "Financial Analysis",
    "Churn Analysis": "Churn Analysis",
    "Statistical Analysis": "Statistical Analysis",
    "Predictive Analysis": "Predictive Analysis",
}

st.markdown(
    f"""
    <div class="page-eyebrow">
        CUSTOMER INTELLIGENCE / {page.upper()}
    </div>
    <div class="page-title">
        {page_titles.get(page, page)}
    </div>
    <div class="page-subtitle">
        {page_descriptions.get(page, "")}
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# PAGE ROUTING
# ---------------------------------------------------------

page_functions = {
    "Overview": render_overview,
    "Demographics": render_demographics,
    "Services": render_services,
    "Contracts": render_contracts,
    "Financials": render_financials,
    "Churn Analysis": render_churn,
}

if page in page_functions:
    page_functions[page]()

elif page == "Statistical Analysis":
    render_statistical_analysis()

elif page == "Predictive Analysis":
    render_predictive_analysis()
