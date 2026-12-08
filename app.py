
import streamlit as st
import duckdb
import plotly.express as px
import plotly.graph_objects as go

from src.paths import DUCKDB_FILE, validate_duckdb_file


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="PwC | Telecom Customer Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# 2. DESIGN SYSTEM
# =========================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background:
            radial-gradient(circle at 90% 5%, rgba(224, 216, 255, 0.35), transparent 25%),
            radial-gradient(circle at 5% 85%, rgba(255, 226, 211, 0.30), transparent 25%),
            #F6F7FB;
    }

    .block-container {
        max-width: 1700px;
        padding: 2rem 2.2rem 3rem 2.2rem;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #FFFFFF 0%, #F8F7FC 100%);
        border-right: 1px solid #E9E8F1;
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
        color: #25243A;
        font-size: 21px;
        font-weight: 800;
        letter-spacing: -0.7px;
    }

    .brand-subtitle {
        color: #858397;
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
        color: #24243A;
        font-size: 31px;
        font-weight: 800;
        letter-spacing: -1.2px;
        margin: 0;
    }

    .page-subtitle {
        color: #85869A;
        font-size: 13px;
        margin-top: 6px;
        margin-bottom: 24px;
    }

    .section-title {
        color: #29283D;
        font-size: 18px;
        font-weight: 750;
        margin-bottom: 3px;
    }

    .section-caption {
        color: #9292A3;
        font-size: 12px;
        margin-bottom: 15px;
    }

    .kpi-card {
        background: rgba(255, 255, 255, 0.88);
        border: 1px solid rgba(224, 224, 237, 0.9);
        border-radius: 17px;
        padding: 18px 19px;
        min-height: 135px;
        box-shadow: 0 7px 24px rgba(40, 38, 75, 0.045);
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
        color: #77788D;
        font-size: 12px;
        font-weight: 600;
    }

    .kpi-value {
        color: #28273D;
        font-size: 27px;
        font-weight: 800;
        letter-spacing: -0.9px;
        line-height: 1.2;
    }

    .kpi-description {
        color: #9999A9;
        font-size: 10px;
        margin-top: 7px;
    }

    .panel {
        background: rgba(255, 255, 255, 0.90);
        border: 1px solid #E8E8F0;
        border-radius: 18px;
        padding: 18px 20px 12px 20px;
        box-shadow: 0 7px 24px rgba(40, 38, 75, 0.04);
    }

    .profile-footer {
        border-top: 1px solid #ECEBF2;
        margin-top: 30px;
        padding-top: 17px;
        color: #9292A3;
        font-size: 11px;
    }

    div[data-testid="stSelectbox"] > div > div {
        border-radius: 10px;
        border-color: #E5E4ED;
        background: white;
    }

    div[data-testid="stPlotlyChart"] {
        border-radius: 12px;
    }

    h1, h2, h3 {
        color: #29283D;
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


# =========================================================
# 3. DATABASE CONNECTION
# =========================================================

validate_duckdb_file()


@st.cache_resource
def get_connection():
    return duckdb.connect(
        str(DUCKDB_FILE),
        read_only=True
    )


con = get_connection()


def run_query(sql, params=None):
    if params is None:
        params = []

    return con.execute(sql, params).df()


# =========================================================
# 4. FILTERS
# =========================================================

def get_filter_options(column):
    allowed_columns = {
        "InternetService",
        "Contract",
        "gender",
        "PaymentMethod",
    }

    if column not in allowed_columns:
        raise ValueError("Invalid filter column.")

    result = run_query(
        f"""
        SELECT DISTINCT "{column}"
        FROM customers
        ORDER BY 1
        """
    )

    return result.iloc[:, 0].dropna().tolist()


def build_filters():
    conditions = []
    params = []

    if selected_service != "All":
        conditions.append("InternetService = ?")
        params.append(selected_service)

    if selected_contract != "All":
        conditions.append("Contract = ?")
        params.append(selected_contract)

    if selected_customer_type == "Senior citizens":
        conditions.append("SeniorCitizen = 1")

    elif selected_customer_type == "Non-senior citizens":
        conditions.append("SeniorCitizen = 0")

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    return where_clause, params


# =========================================================
# 5. SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:

    st.markdown(
        """
        <div class="brand">
            <div class="brand-title">◈ PwC Telecom</div>
            <div class="brand-subtitle">Customer Analytics</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio(
        "NAVIGATION",
        [
            "Overview",
            "Demographics",
            "Services",
            "Contracts",
            "Financials",
            "Churn Analysis",
        ],
        label_visibility="collapsed",
    )

    st.markdown(
        """
        <div class="profile-footer">
            <strong style="color:#343349;">Tabish Khan &nbsp; Data Analyst</strong>
            <br>
            Customer Analytics Project
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# 6. HEADER AND GLOBAL FILTERS
# =========================================================

page_descriptions = {
    "Overview": "A complete view of your telecom customer base.",
    "Demographics": "Understand who your customers are.",
    "Services": "Explore customer subscriptions and service adoption.",
    "Contracts": "Understand customer contract preferences.",
    "Financials": "Explore monthly charges and customer value.",
    "Churn Analysis": "Explore customer retention and churn patterns.",
}

st.markdown(
    f"""
    <div class="page-eyebrow">CUSTOMER INTELLIGENCE / {page.upper()}</div>
    <div class="page-title">{page if page != "Overview" else "Customer Overview"}</div>
    <div class="page-subtitle">{page_descriptions[page]}</div>
    """,
    unsafe_allow_html=True,
)

filter_col1, filter_col2, filter_col3 = st.columns([1, 1, 1])

with filter_col1:
    service_options = ["All"] + get_filter_options("InternetService")
    selected_service = st.selectbox(
        "Internet Service",
        service_options,
    )

with filter_col2:
    contract_options = ["All"] + get_filter_options("Contract")
    selected_contract = st.selectbox(
        "Contract Type",
        contract_options,
    )

with filter_col3:
    selected_customer_type = st.selectbox(
        "Customer Segment",
        [
            "All customers",
            "Senior citizens",
            "Non-senior citizens",
        ],
    )

where_clause, filter_params = build_filters()


# =========================================================
# 7. REUSABLE DISPLAY FUNCTIONS
# =========================================================

def section_heading(title, caption):
    st.markdown(
        f"""
        <div class="section-title">{title}</div>
        <div class="section-caption">{caption}</div>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(label, value, description, icon, accent, background):
    st.markdown(
        f"""
        <div class="kpi-card"
             style="--accent:{accent}; --accent-bg:{background};">
            <div class="kpi-top">
                <div class="kpi-icon">{icon}</div>
                <div class="kpi-label">{label}</div>
            </div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-description">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def display_chart(fig, height=300):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=15, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Inter",
            color="#77788D",
            size=11,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
        ),
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False},
    )


def display_panel_chart(title, caption, fig, height=300):
    with st.container(border=True):
        section_heading(title, caption)
        display_chart(fig, height)


# =========================================================
# 8. KPI DATA
# =========================================================

@st.cache_data(show_spinner=False)
def get_kpis(where, params):
    sql = f"""
        SELECT
            COUNT(*) AS total_customers,

            COUNT(*) FILTER (
                WHERE Churn = 'Yes'
            ) AS churned_customers,

            COUNT(*) FILTER (
                WHERE Churn = 'No'
            ) AS retained_customers,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE Churn = 'Yes'
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS churn_rate,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE Churn = 'No'
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS retention_rate,

            SUM(MonthlyCharges) AS monthly_charges,

            AVG(MonthlyCharges) AS avg_monthly_charge,

            AVG(tenure) AS avg_tenure

        FROM customers
        {where}
    """

    return run_query(sql, list(params)).iloc[0].to_dict()


# =========================================================
# 9. OVERVIEW PAGE
# =========================================================

if page == "Overview":

    kpis = get_kpis(where_clause, tuple(filter_params))

    st.markdown("###")

    section_heading(
        "Customer Performance",
        "Eight key indicators summarising the selected customer population.",
    )

    first_row = st.columns(4)

    cards = [
        (
            "Total Customers",
            f"{int(kpis['total_customers']):,}",
            "Total customer base",
            "♙",
            "#4F78D1",
            "#EAF0FF",
        ),
        (
            "Churned Customers",
            f"{int(kpis['churned_customers']):,}",
            "Customers who left",
            "↘",
            "#DC6B79",
            "#FCECEF",
        ),
        (
            "Churn Rate",
            f"{kpis['churn_rate']:.1f}%",
            "Share of total customers",
            "↗",
            "#E58B45",
            "#FFF1E4",
        ),
        (
            "Retained Customers",
            f"{int(kpis['retained_customers']):,}",
            "Customers who stayed",
            "✓",
            "#42A783",
            "#E7F6EF",
        ),
        (
            "Retention Rate",
            f"{kpis['retention_rate']:.1f}%",
            "Share of total customers",
            "◇",
            "#8069C7",
            "#F0ECFC",
        ),
        (
            "Monthly Charges",
            f"${kpis['monthly_charges']:,.0f}",
            "Sum of monthly charges",
            "$",
            "#4F78D1",
            "#EAF0FF",
        ),
        (
            "Average Monthly Charge",
            f"${kpis['avg_monthly_charge']:,.2f}",
            "Average per customer",
            "▤",
            "#8069C7",
            "#F0ECFC",
        ),
        (
            "Average Tenure",
            f"{kpis['avg_tenure']:.1f} months",
            "Average customer tenure",
            "◷",
            "#5B9BBF",
            "#E9F5FA",
        ),
    ]

    for i, card in enumerate(cards):
        row_index = i // 4
        col_index = i % 4

        if row_index == 0:
            with first_row[col_index]:
                kpi_card(*card)
        else:
            if col_index == 0:
                second_row = st.columns(4)

            with second_row[col_index]:
                kpi_card(*card)

    st.markdown("###")

    # Customer demographics and senior citizens

    gender_data = run_query(
        f"""
        SELECT gender, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY gender
        ORDER BY gender
        """,
        filter_params,
    )

    senior_data = run_query(
        f"""
        SELECT
            gender,
            CASE
                WHEN SeniorCitizen = 1 THEN 'Senior'
                ELSE 'Non-senior'
            END AS customer_group,
            COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY gender, customer_group
        ORDER BY gender, customer_group
        """,
        filter_params,
    )

    left, right = st.columns(2)

    with left:
        gender_fig = px.pie(
            gender_data,
            names="gender",
            values="customers",
            hole=0.68,
            color_discrete_sequence=["#6586D8", "#A58AE4"],
        )

        gender_fig.update_traces(
            textposition="inside",
            textinfo="percent",
            hole=0.68,
        )

        display_panel_chart(
            "Customer Demographics",
            "Gender distribution",
            gender_fig,
        )

    with right:
        senior_fig = px.bar(
            senior_data,
            x="gender",
            y="customers",
            color="customer_group",
            barmode="group",
            color_discrete_map={
                "Senior": "#E89A68",
                "Non-senior": "#718DD8",
            },
        )

        display_panel_chart(
            "Senior Citizens by Gender",
            "Customer count by gender and age group",
            senior_fig,
        )

    # Service and contract charts

    service_data = run_query(
        f"""
        SELECT InternetService, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY InternetService
        ORDER BY customers DESC
        """,
        filter_params,
    )

    contract_data = run_query(
        f"""
        SELECT Contract, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY Contract
        ORDER BY customers DESC
        """,
        filter_params,
    )

    left, right = st.columns(2)

    with left:
        service_fig = px.bar(
            service_data,
            x="customers",
            y="InternetService",
            orientation="h",
            color="InternetService",
            color_discrete_sequence=[
                "#6B85D6",
                "#A58AE4",
                "#E8A06C",
            ],
        )

        service_fig.update_layout(showlegend=False)

        display_panel_chart(
            "Internet Service Mix",
            "Customer distribution across internet services",
            service_fig,
        )

    with right:
        contract_fig = px.pie(
            contract_data,
            names="Contract",
            values="customers",
            hole=0.62,
            color_discrete_sequence=[
                "#6586D8",
                "#A58AE4",
                "#E8A06C",
            ],
        )

        display_panel_chart(
            "Contract Distribution",
            "Customer contract preferences",
            contract_fig,
        )


# =========================================================
# 10. DEMOGRAPHICS PAGE
# =========================================================

elif page == "Demographics":

    section_heading(
        "Customer Demographics",
        "Explore gender, age group, partner status and dependents.",
    )

    gender_data = run_query(
        f"""
        SELECT gender, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY gender
        """,
        filter_params,
    )

    senior_data = run_query(
        f"""
        SELECT
            gender,
            CASE WHEN SeniorCitizen = 1
                 THEN 'Senior'
                 ELSE 'Non-senior'
            END AS customer_group,
            COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY gender, customer_group
        """,
        filter_params,
    )

    partner_data = run_query(
        f"""
        SELECT Partner, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY Partner
        """,
        filter_params,
    )

    dependent_data = run_query(
        f"""
        SELECT Dependents, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY Dependents
        """,
        filter_params,
    )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.pie(
            gender_data,
            names="gender",
            values="customers",
            hole=0.65,
            color_discrete_sequence=["#6586D8", "#A58AE4"],
        )

        display_panel_chart(
            "Gender Distribution",
            "Male and female customers",
            fig,
        )

    with col2:
        fig = px.bar(
            senior_data,
            x="gender",
            y="customers",
            color="customer_group",
            barmode="group",
            color_discrete_sequence=["#E89A68", "#718DD8"],
        )

        display_panel_chart(
            "Senior Citizens by Gender",
            "Senior and non-senior customer groups",
            fig,
        )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.pie(
            partner_data,
            names="Partner",
            values="customers",
            hole=0.65,
            color_discrete_sequence=["#A58AE4", "#6586D8"],
        )

        display_panel_chart(
            "Partner Status",
            "Customers with and without partners",
            fig,
        )

    with col2:
        fig = px.pie(
            dependent_data,
            names="Dependents",
            values="customers",
            hole=0.65,
            color_discrete_sequence=["#E89A68", "#6586D8"],
        )

        display_panel_chart(
            "Dependents",
            "Customers with and without dependents",
            fig,
        )


# =========================================================
# 11. SERVICES PAGE
# =========================================================

elif page == "Services":

    section_heading(
        "Service Analysis",
        "Explore internet, telephone and additional service adoption.",
    )

    service_columns = [
        "PhoneService",
        "MultipleLines",
        "OnlineSecurity",
        "OnlineBackup",
        "DeviceProtection",
        "TechSupport",
        "StreamingTV",
        "StreamingMovies",
    ]

    service_data = run_query(
        f"""
        SELECT
            {", ".join(f'"{column}"' for column in service_columns)}
        FROM customers
        {where_clause}
        """,
        filter_params,
    )

    internet_data = run_query(
        f"""
        SELECT InternetService, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY InternetService
        ORDER BY customers DESC
        """,
        filter_params,
    )

    internet_fig = px.pie(
        internet_data,
        names="InternetService",
        values="customers",
        hole=0.65,
        color_discrete_sequence=["#6586D8", "#A58AE4", "#E89A68"],
    )

    add_on_records = []

    for column in service_columns:
        counts = service_data[column].value_counts()

        yes_count = int(counts.get("Yes", 0))
        no_count = int(counts.get("No", 0))

        add_on_records.append({
            "Service": column,
            "Yes": yes_count,
            "No": no_count,
        })

    import pandas as pd

    add_on_data = pd.DataFrame(add_on_records)

    left, right = st.columns(2)

    with left:
        display_panel_chart(
            "Internet Service Distribution",
            "DSL, Fiber Optic and no internet service",
            internet_fig,
        )

    with right:
        fig = px.bar(
            add_on_data,
            x="Yes",
            y="Service",
            orientation="h",
            color_discrete_sequence=["#6D8BD9"],
        )

        display_panel_chart(
            "Additional Service Adoption",
            "Number of customers subscribed to each service",
            fig,
        )

    st.markdown("###")

    with st.container(border=True):
        section_heading(
            "Service Breakdown",
            "Customer counts for each service category.",
        )

        st.dataframe(
            add_on_data,
            use_container_width=True,
            hide_index=True,
        )


# =========================================================
# 12. CONTRACTS PAGE
# =========================================================

elif page == "Contracts":

    section_heading(
        "Contract Analysis",
        "Understand the distribution of customer contract types.",
    )

    contract_data = run_query(
        f"""
        SELECT Contract, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY Contract
        ORDER BY customers DESC
        """,
        filter_params,
    )

    paperless_data = run_query(
        f"""
        SELECT PaperlessBilling, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY PaperlessBilling
        """,
        filter_params,
    )

    payment_data = run_query(
        f"""
        SELECT PaymentMethod, COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY PaymentMethod
        ORDER BY customers DESC
        """,
        filter_params,
    )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.pie(
            contract_data,
            names="Contract",
            values="customers",
            hole=0.65,
            color_discrete_sequence=["#6586D8", "#A58AE4", "#E89A68"],
        )

        display_panel_chart(
            "Contract Distribution",
            "Month-to-month, one-year and two-year contracts",
            fig,
        )

    with col2:
        fig = px.bar(
            payment_data,
            x="customers",
            y="PaymentMethod",
            orientation="h",
            color_discrete_sequence=["#718DD8"],
        )

        display_panel_chart(
            "Payment Method",
            "Customer count by payment method",
            fig,
        )

    fig = px.pie(
        paperless_data,
        names="PaperlessBilling",
        values="customers",
        hole=0.65,
        color_discrete_sequence=["#A58AE4", "#6586D8"],
    )

    display_panel_chart(
        "Paperless Billing",
        "Customers using paperless billing",
        fig,
    )


# =========================================================
# 13. FINANCIALS PAGE
# =========================================================

elif page == "Financials":

    section_heading(
        "Financial Overview",
        "Explore monthly charges and customer charge patterns.",
    )

    financial_data = run_query(
        f"""
        SELECT
            SUM(MonthlyCharges) AS total_monthly_charges,
            AVG(MonthlyCharges) AS average_monthly_charge,
            MIN(MonthlyCharges) AS minimum_monthly_charge,
            MAX(MonthlyCharges) AS maximum_monthly_charge,
            AVG(TotalCharges) AS average_total_charges
        FROM customers
        {where_clause}
        """,
        filter_params,
    ).iloc[0]

    col1, col2, col3 = st.columns(3)

    with col1:
        kpi_card(
            "Total Monthly Charges",
            f"${financial_data['total_monthly_charges']:,.0f}",
            "Sum of monthly charges",
            "$",
            "#4F78D1",
            "#EAF0FF",
        )

    with col2:
        kpi_card(
            "Average Monthly Charge",
            f"${financial_data['average_monthly_charge']:,.2f}",
            "Average per customer",
            "▤",
            "#8069C7",
            "#F0ECFC",
        )

    with col3:
        kpi_card(
            "Average Total Charges",
            f"${financial_data['average_total_charges']:,.2f}",
            "Average recorded total charges",
            "◷",
            "#42A783",
            "#E7F6EF",
        )

    charge_data = run_query(
        f"""
        SELECT
            ROUND(MonthlyCharges, 0) AS charge_band,
            COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY charge_band
        ORDER BY charge_band
        """,
        filter_params,
    )

    fig = px.histogram(
        charge_data,
        x="charge_band",
        y="customers",
        nbins=30,
        color_discrete_sequence=["#718DD8"],
    )

    display_panel_chart(
        "Monthly Charge Distribution",
        "Customer distribution by monthly charge amount",
        fig,
    )

    charge_by_contract = run_query(
        f"""
        SELECT
            Contract,
            AVG(MonthlyCharges) AS average_charge
        FROM customers
        {where_clause}
        GROUP BY Contract
        ORDER BY average_charge DESC
        """,
        filter_params,
    )

    fig = px.bar(
        charge_by_contract,
        x="Contract",
        y="average_charge",
        color_discrete_sequence=["#A58AE4"],
    )

    display_panel_chart(
        "Average Monthly Charge by Contract",
        "Average monthly charge for each contract type",
        fig,
    )

    st.caption(
        "Monthly charges represent recurring customer charges, "
        "not verified cash collections or accounting revenue."
    )


# =========================================================
# 14. CHURN ANALYSIS PAGE
# =========================================================

elif page == "Churn Analysis":

    section_heading(
        "Customer Churn",
        "Explore churn patterns across customer characteristics.",
    )

    churn_data = run_query(
        f"""
        SELECT
            Churn,
            COUNT(*) AS customers
        FROM customers
        {where_clause}
        GROUP BY Churn
        """,
        filter_params,
    )

    churn_by_contract = run_query(
        f"""
        SELECT
            Contract,
            COUNT(*) AS total_customers,
            COUNT(*) FILTER (
                WHERE Churn = 'Yes'
            ) AS churned_customers,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE Churn = 'Yes'
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS churn_rate
        FROM customers
        {where_clause}
        GROUP BY Contract
        ORDER BY churn_rate DESC
        """,
        filter_params,
    )

    churn_by_service = run_query(
        f"""
        SELECT
            InternetService,
            COUNT(*) AS total_customers,
            COUNT(*) FILTER (
                WHERE Churn = 'Yes'
            ) AS churned_customers,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE Churn = 'Yes'
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS churn_rate
        FROM customers
        {where_clause}
        GROUP BY InternetService
        ORDER BY churn_rate DESC
        """,
        filter_params,
    )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.pie(
            churn_data,
            names="Churn",
            values="customers",
            hole=0.65,
            color="Churn",
            color_discrete_map={
                "Yes": "#E47E82",
                "No": "#6CA98D",
            },
        )

        display_panel_chart(
            "Churn vs Retained",
            "Distribution of churn status",
            fig,
        )

    with col2:
        fig = px.bar(
            churn_by_contract,
            x="Contract",
            y="churn_rate",
            color_discrete_sequence=["#E59A68"],
        )

        display_panel_chart(
            "Churn Rate by Contract",
            "Percentage of customers who churned",
            fig,
        )

    fig = px.bar(
        churn_by_service,
        x="InternetService",
        y="churn_rate",
        color_discrete_sequence=["#718DD8"],
    )

    display_panel_chart(
        "Churn Rate by Internet Service",
        "Percentage of customers who churned in each service group",
        fig,
    )

    st.markdown("###")

    with st.container(border=True):
        section_heading(
            "Contract Churn Details",
            "Customer counts and churn rates by contract.",
        )

        st.dataframe(
            churn_by_contract,
            use_container_width=True,
            hide_index=True,
        )


# =========================================================
# 15. FOOTER
# =========================================================

st.markdown(
    """
    <div style="
        margin-top:35px;
        padding-top:16px;
        border-top:1px solid #E8E8F0;
        color:#9999A9;
        font-size:11px;
        text-align:center;
    ">
        PwC Telecom Customer Analytics &nbsp; | &nbsp;
        Customer Churn Analysis
    </div>
    """,
    unsafe_allow_html=True,
)
