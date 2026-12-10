
import streamlit as st
import plotly.express as px
from queries.demographics import (
    get_demographics_summary,
    get_demographics_segment_analysis,
)
from queries.contracts import get_contract_demographics


# ---------------------------------------------------------
# REUSABLE KPI CARD
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# SECTION HEADING
# ---------------------------------------------------------

def section_heading(title, caption):

    st.markdown(
        f"""
        <div class="section-title">{title}</div>
        <div class="section-caption">{caption}</div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------
# CHART DISPLAY
# ---------------------------------------------------------

def display_chart(fig, height=280, show_legend=True):

    fig.update_layout(
        height=height,
        margin=dict(l=15, r=30, t=15, b=55 if show_legend else 25),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Inter",
            color="#77788D",
            size=11,
        ),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.18,
            xanchor="center",
            x=0.5,
            font=dict(size=10),
            title_text="",
        ),
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False},
    )


# ---------------------------------------------------------
# GENDER BAR CHART
# ---------------------------------------------------------

def gender_chart(data):

    fig = px.bar(
        data,
        x="customers",
        y="gender",
        orientation="h",
        color="gender",
        text="customers",
        color_discrete_map={
            "Male": "#6586D8",
            "Female": "#A58AE4",
        },
        category_orders={
            "gender": ["Male", "Female"],
        },
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        texttemplate="%{x:,}",
        hovertemplate=(
            "%{y}<br>Customers: %{x:,}"
            "<extra></extra>"
        ),
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title=None,
        yaxis_title=None,
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(120, 125, 145, 0.14)",
            zeroline=False,
            tickformat=",d",
        ),
        yaxis=dict(
            categoryorder="array",
            categoryarray=["Female", "Male"],
            showgrid=False,
            ticks="",
        ),
    )

    return fig


# ---------------------------------------------------------
# PARTNER / DEPENDENTS DONUT CHART
# ---------------------------------------------------------

def status_chart(data, column):

    fig = px.pie(
        data,
        names=column,
        values="customers",
        hole=0.62,
        color=column,
        color_discrete_map={
            "Yes": "#6CA98D",
            "No": "#E59A68",
        },
    )

    fig.update_traces(
        textposition="inside",
        textinfo="label+percent",
        hovertemplate=(
            "%{label}<br>"
            "Customers: %{value:,}<br>"
            "Share: %{percent}"
            "<extra></extra>"
        ),
    )

    return fig


# ---------------------------------------------------------
# CHART PANEL
# ---------------------------------------------------------

def display_panel_chart(title, caption, fig):

    with st.container(border=True):

        section_heading(title, caption)

        display_chart(fig, show_legend=(fig.data[0].type == "pie"))


# ---------------------------------------------------------
# MAIN DEMOGRAPHICS PAGE
# ---------------------------------------------------------

def render_demographics():

    # -----------------------------------------------------
    # LOAD DATA
    # -----------------------------------------------------

    summary = get_demographics_summary()

    def segment_row(name):
        return summary.loc[summary["segment"] == name].iloc[0]

    male = segment_row("Male")
    female = segment_row("Female")
    senior_male = segment_row("Senior Male")
    senior_female = segment_row("Senior Female")
    senior = segment_row("Senior")
    non_senior = segment_row("Non-senior")

    kpis = {
        "male_customers": male["total_customers"],
        "female_customers": female["total_customers"],
        "senior_customers": senior["total_customers"],
        "customers_with_partners": male["with_partners"] + female["with_partners"],
        "customers_with_dependents": male["with_dependents"] + female["with_dependents"],
    }

    gender_data = __import__("pandas").DataFrame([
        {"customer_group": "Overall", "gender": "Male", "customers": male["total_customers"]},
        {"customer_group": "Overall", "gender": "Female", "customers": female["total_customers"]},
        {"customer_group": "Senior", "gender": "Male", "customers": senior_male["total_customers"]},
        {"customer_group": "Senior", "gender": "Female", "customers": senior_female["total_customers"]},
        {"customer_group": "Non-senior", "gender": "Male", "customers": male["total_customers"] - senior_male["total_customers"]},
        {"customer_group": "Non-senior", "gender": "Female", "customers": female["total_customers"] - senior_female["total_customers"]},
    ])

    partner_data = __import__("pandas").DataFrame([
        {"customer_group": group, "Partner": status, "customers": count}
        for group, yes_count, total in [
            ("Overall", male["with_partners"] + female["with_partners"], male["total_customers"] + female["total_customers"]),
            ("Senior", senior["with_partners"], senior["total_customers"]),
            ("Non-senior", non_senior["with_partners"], non_senior["total_customers"]),
        ]
        for status, count in [("Yes", yes_count), ("No", total - yes_count)]
    ])

    dependents_data = __import__("pandas").DataFrame([
        {"customer_group": group, "Dependents": status, "customers": count}
        for group, yes_count, total in [
            ("Overall", male["with_dependents"] + female["with_dependents"], male["total_customers"] + female["total_customers"]),
            ("Senior", senior["with_dependents"], senior["total_customers"]),
            ("Non-senior", non_senior["with_dependents"], non_senior["total_customers"]),
        ]
        for status, count in [("Yes", yes_count), ("No", total - yes_count)]
    ])

    # -----------------------------------------------------
    # ROW 1 — CUSTOMER KPIs
    # -----------------------------------------------------

    section_heading(
        "Customer Profile",
        "Demographic indicators for retained customers.",
    )

    kpi_columns = st.columns(5)

    kpi_cards = [
        (
            "Male Customers",
            f"{int(kpis['male_customers']):,}",
            "Retained male customers",
            "♂",
            "#4F78D1",
            "#EAF0FF",
        ),
        (
            "Female Customers",
            f"{int(kpis['female_customers']):,}",
            "Retained female customers",
            "♀",
            "#8069C7",
            "#F0ECFC",
        ),
        (
            "Senior Citizens",
            f"{int(kpis['senior_customers']):,}",
            "Retained senior customers",
            "◷",
            "#E58B45",
            "#FFF1E4",
        ),
        (
            "Customers with Partners",
            f"{int(kpis['customers_with_partners']):,}",
            "Partner status: Yes",
            "♡",
            "#42A783",
            "#E7F6EF",
        ),
        (
            "Customers with Dependents",
            f"{int(kpis['customers_with_dependents']):,}",
            "Dependents status: Yes",
            "⌂",
            "#5B9BBF",
            "#E9F5FA",
        ),
    ]

    for column, card in zip(kpi_columns, kpi_cards):

        with column:
            kpi_card(*card)

    st.markdown("###")

    # -----------------------------------------------------
    # DEMOGRAPHICS BY CONTRACT TYPE
    # -----------------------------------------------------

    contract_demographics = get_contract_demographics()

    contract_chart = px.bar(
        contract_demographics,
        x="customers",
        y="segment",
        color="Contract",
        orientation="h",
        barmode="group",
        text="customers",
        custom_data=["population_pct"],
        category_orders={
            "Contract": [
                "Month-to-month",
                "One year",
                "Two year",
            ],
            "segment": [
                "Male",
                "Female",
                "Senior male",
                "Senior female",
                "Non-senior male",
                "Non-senior female",
                "Senior",
                "Non-senior",
            ],
        },
        color_discrete_map={
            "Month-to-month": "#6586D8",
            "One year": "#A58AE4",
            "Two year": "#42A783",
        },
    )

    contract_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Segment: %{y}<br>"
            "Contract: %{fullData.name}<br>"
            "Retained customers: %{x:,}<br>"
            "Share of contract customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )

    contract_chart.update_layout(
        xaxis_title="Retained customers",
        yaxis_title=None,
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(120, 125, 145, 0.14)",
            zeroline=False,
            tickformat=",d",
        ),
        yaxis=dict(
            categoryorder="array",
            categoryarray=[
                "Non-senior",
                "Senior",
                "Non-senior female",
                "Non-senior male",
                "Senior female",
                "Senior male",
                "Female",
                "Male",
            ],
            showgrid=False,
            ticks="",
        ),
    )

    with st.container(border=True):
        section_heading(
            "Demographics by Contract Type",
            "Retained customer counts across all eight demographic segments. Percentages are calculated within each contract type.",
        )
        display_chart(contract_chart, height=430, show_legend=True)

    # -----------------------------------------------------
    # OVERALL DEMOGRAPHIC DISTRIBUTION — ALL EIGHT SEGMENTS
    # -----------------------------------------------------

    total_retained = male["total_customers"] + female["total_customers"]

    demographic_data = __import__("pandas").DataFrame([
        {
            "segment": "Male",
            "customers": male["total_customers"],
            "population_pct": male["population_pct"],
        },
        {
            "segment": "Female",
            "customers": female["total_customers"],
            "population_pct": female["population_pct"],
        },
        {
            "segment": "Senior male",
            "customers": senior_male["total_customers"],
            "population_pct": senior_male["population_pct"],
        },
        {
            "segment": "Senior female",
            "customers": senior_female["total_customers"],
            "population_pct": senior_female["population_pct"],
        },
        {
            "segment": "Non-senior male",
            "customers": male["total_customers"] - senior_male["total_customers"],
            "population_pct": round(
                100 * (male["total_customers"] - senior_male["total_customers"])
                / total_retained, 2
            ) if total_retained else 0,
        },
        {
            "segment": "Non-senior female",
            "customers": female["total_customers"] - senior_female["total_customers"],
            "population_pct": round(
                100 * (female["total_customers"] - senior_female["total_customers"])
                / total_retained, 2
            ) if total_retained else 0,
        },
        {
            "segment": "Senior",
            "customers": senior["total_customers"],
            "population_pct": senior["population_pct"],
        },
        {
            "segment": "Non-senior",
            "customers": non_senior["total_customers"],
            "population_pct": non_senior["population_pct"],
        },
    ])

    demographic_order = [
        "Male",
        "Female",
        "Senior male",
        "Senior female",
        "Non-senior male",
        "Non-senior female",
        "Senior",
        "Non-senior",
    ]

    demographic_chart = px.bar(
        demographic_data,
        x="customers",
        y="segment",
        orientation="h",
        color="segment",
        text="customers",
        custom_data=["population_pct"],
        category_orders={"segment": demographic_order},
        color_discrete_map={
            "Male": "#6586D8",
            "Female": "#A58AE4",
            "Senior male": "#E58B45",
            "Senior female": "#D77A9B",
            "Non-senior male": "#42A783",
            "Non-senior female": "#69B7A1",
            "Senior": "#C47D42",
            "Non-senior": "#8A9BC7",
        },
    )

    demographic_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        texttemplate="%{x:,}",
        hovertemplate=(
            "%{y}<br>"
            "Retained customers: %{x:,}<br>"
            "Share of all retained customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )

    demographic_chart.update_layout(
        showlegend=False,
        xaxis_title="Retained customers",
        yaxis_title=None,
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(120, 125, 145, 0.14)",
            zeroline=False,
            tickformat=",d",
        ),
        yaxis=dict(
            categoryorder="array",
            categoryarray=list(reversed(demographic_order)),
            showgrid=False,
            ticks="",
        ),
    )

    with st.container(border=True):
        section_heading(
            "Overall Customer Demographics",
            "Retained customer counts across all eight demographic segments. Hover over each bar to see its percentage of all retained customers.",
        )
        display_chart(demographic_chart, height=390, show_legend=False)

    # -----------------------------------------------------
    # PREPARE OVERALL DISTRIBUTIONS
    # -----------------------------------------------------

    overall_gender = (
        gender_data
        .groupby("gender", as_index=False)["customers"]
        .sum()
    )

    overall_partner = (
        partner_data
        .groupby("Partner", as_index=False)["customers"]
        .sum()
    )

    overall_dependents = (
        dependents_data
        .groupby("Dependents", as_index=False)["customers"]
        .sum()
    )

    # -----------------------------------------------------
    # ROW 2 — ALL RETAINED CUSTOMERS
    # -----------------------------------------------------

    section_heading(
        "Overall Customer Demographics",
        "Gender, partner and dependent distribution across all retained customers.",
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        display_panel_chart(
            "Gender Distribution",
            "Male vs female across all retained customers.",
            gender_chart(overall_gender),
        )

    with col2:
        display_panel_chart(
            "Partner Status",
            "Customers with and without partners.",
            status_chart(overall_partner, "Partner"),
        )

    with col3:
        display_panel_chart(
            "Dependent Status",
            "Customers with and without dependents.",
            status_chart(overall_dependents, "Dependents"),
        )

    st.markdown("###")

    # -----------------------------------------------------
    # ROW 3 — SENIOR CUSTOMERS
    # -----------------------------------------------------

    section_heading(
        "Senior Customer Demographics",
        "Demographic distribution among retained senior customers.",
    )

    senior_gender = gender_data[
        gender_data["customer_group"] == "Senior"
    ][["gender", "customers"]]

    senior_partner = partner_data[
        partner_data["customer_group"] == "Senior"
    ][["Partner", "customers"]]

    senior_dependents = dependents_data[
        dependents_data["customer_group"] == "Senior"
    ][["Dependents", "customers"]]

    col1, col2, col3 = st.columns(3)

    with col1:
        display_panel_chart(
            "Senior Customers by Gender",
            "Senior male vs senior female customers.",
            gender_chart(senior_gender),
        )

    with col2:
        display_panel_chart(
            "Senior Partner Status",
            "Partner Yes vs No among senior customers.",
            status_chart(senior_partner, "Partner"),
        )

    with col3:
        display_panel_chart(
            "Senior Dependent Status",
            "Dependents Yes vs No among senior customers.",
            status_chart(senior_dependents, "Dependents"),
        )

    st.markdown("###")

    # -----------------------------------------------------
    # ROW 4 — NON-SENIOR CUSTOMERS
    # -----------------------------------------------------

    section_heading(
        "Non-senior Customer Demographics",
        "Demographic distribution among retained non-senior customers.",
    )

    non_senior_gender = gender_data[
        gender_data["customer_group"] == "Non-senior"
    ][["gender", "customers"]]

    non_senior_partner = partner_data[
        partner_data["customer_group"] == "Non-senior"
    ][["Partner", "customers"]]

    non_senior_dependents = dependents_data[
        dependents_data["customer_group"] == "Non-senior"
    ][["Dependents", "customers"]]

    col1, col2, col3 = st.columns(3)

    with col1:
        display_panel_chart(
            "Non-senior Customers by Gender",
            "Non-senior male vs non-senior female customers.",
            gender_chart(non_senior_gender),
        )

    with col2:
        display_panel_chart(
            "Non-senior Partner Status",
            "Partner Yes vs No among non-senior customers.",
            status_chart(non_senior_partner, "Partner"),
        )

    with col3:
        display_panel_chart(
            "Non-senior Dependent Status",
            "Dependents Yes vs No among non-senior customers.",
            status_chart(non_senior_dependents, "Dependents"),
        )
    
    # -----------------------------------------------------
    # ROW 5 — PARTNER AND DEPENDENTS ANALYSIS
    # -----------------------------------------------------

    status_colors = {
        "Yes": "#6CA98D",
        "No": "#E59A68",
    }
    st.markdown("### Partner and Dependents Analysis")

    st.caption(
        "Analyse partner and dependent status across selected "
        "customer groups."
    )

    selected_groups = st.multiselect(
        "Select Customer Groups",
        options=[
            "Male",
            "Female",
            "Senior Male",
            "Senior Female",
        ],
        default=[],
        key="demographics_segment_selector",
    )

    if not selected_groups:
        st.info("Select at least one customer group.")
    else:

        segment_data = get_demographics_segment_analysis(
            selected_groups
        )

        # Total selected customers

        st.metric(
            label="Total Selected Customers",
            value=f"{int(segment_data['total_customers']):,}",
        )

        col1, col2 = st.columns(2)

        # Partner status

        with col1:

            partner_fig = px.pie(
                names=["Yes", "No"],
                values=[
                    segment_data["partner_yes"],
                    segment_data["partner_no"],
                ],
                hole=0.62,
                color=["Yes", "No"],
                color_discrete_map=status_colors,
            )

            partner_fig.update_traces(
                textposition="inside",
                textinfo="label+value+percent",
                hovertemplate=(
                    "%{label}<br>"
                    "Customers: %{value:,}<br>"
                    "Share: %{percent}"
                    "<extra></extra>"
                ),
            )

            with st.container(border=True):
                st.markdown("**Partner Status**")
                st.caption(
                    "Customers with and without a partner."
                )
                display_chart(partner_fig)

        # Dependents status

        with col2:

            dependents_fig = px.pie(
                names=["Yes", "No"],
                values=[
                    segment_data["dependents_yes"],
                    segment_data["dependents_no"],
                ],
                hole=0.62,
                color=["Yes", "No"],
                color_discrete_map=status_colors,
            )

            dependents_fig.update_traces(
                textposition="inside",
                textinfo="label+value+percent",
                hovertemplate=(
                    "%{label}<br>"
                    "Customers: %{value:,}<br>"
                    "Share: %{percent}"
                    "<extra></extra>"
                ),
            )

            with st.container(border=True):
                st.markdown("**Dependents Status**")
                st.caption(
                    "Customers with and without dependents."
                )
                display_chart(dependents_fig)

    # -----------------------------------------------------
    # DETAILED DEMOGRAPHICS SUMMARY
    # -----------------------------------------------------

    with st.expander("View demographic distribution data"):

        st.dataframe(
            summary,
            use_container_width=True,
            hide_index=True,
        )
