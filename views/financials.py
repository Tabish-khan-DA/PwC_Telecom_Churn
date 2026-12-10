
import streamlit as st
import plotly.express as px

from queries.descriptive import (
    get_financial_kpis,
    get_monthly_charge_distribution,
    get_charge_by_contract,
)

from components.charts import section_heading, display_chart


def display_panel_chart(title, caption, fig, height=330):
    with st.container(border=True):
        section_heading(title, caption)
        display_chart(fig, height)


def render_financials():

    # -----------------------------------------------------
    # Financial KPIs
    # -----------------------------------------------------

    financial_kpis = get_financial_kpis()

    section_heading(
        "Financial Analysis",
        "Explore customer charges and revenue-related characteristics.",
    )

    st.markdown("###")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Monthly Charges",
            f"${financial_kpis['total_monthly_charges']:,.0f}",
        )

    with col2:
        st.metric(
            "Average Monthly Charge",
            f"${financial_kpis['average_monthly_charge']:,.2f}",
        )

    with col3:
        st.metric(
            "Minimum Monthly Charge",
            f"${financial_kpis['minimum_monthly_charge']:,.2f}",
        )

    with col4:
        st.metric(
            "Maximum Monthly Charge",
            f"${financial_kpis['maximum_monthly_charge']:,.2f}",
        )

    st.markdown("###")

    # -----------------------------------------------------
    # Monthly charge distribution
    # -----------------------------------------------------

    charge_data = get_monthly_charge_distribution()

    fig = px.histogram(
        charge_data,
        x="charge_band",
        y="customers",
        histfunc="sum",
        nbins=30,
        color_discrete_sequence=["#6586D8"],
    )

    fig.update_layout(
        xaxis_title="Monthly Charge ($)",
        yaxis_title="Number of Customers",
        bargap=0.08,
    )

    display_panel_chart(
        "Monthly Charge Distribution",
        "Number of customers across monthly charge levels.",
        fig,
        height=380,
    )

    st.markdown("###")

    # -----------------------------------------------------
    # Average charge by contract
    # -----------------------------------------------------

    contract_data = get_charge_by_contract()

    fig = px.bar(
        contract_data,
        x="Contract",
        y="average_charge",
        color="Contract",
        text_auto=".2f",
        color_discrete_sequence=[
            "#6586D8",
            "#A58AE4",
            "#E8A06C",
        ],
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="Contract Type",
        yaxis_title="Average Monthly Charge ($)",
    )

    display_panel_chart(
        "Average Monthly Charge by Contract",
        "Comparison of average monthly charges across contract types.",
        fig,
        height=350,
    )

    # -----------------------------------------------------
    # Financial data table
    # -----------------------------------------------------

    with st.expander("View monthly charge distribution data"):

        st.dataframe(
            charge_data,
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("View contract charge comparison"):

        st.dataframe(
            contract_data,
            use_container_width=True,
            hide_index=True,
        )
