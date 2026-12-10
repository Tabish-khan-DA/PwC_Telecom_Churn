
import streamlit as st
import plotly.express as px

from queries.descriptive import (
    get_churn_distribution,
    get_churn_by_contract,
    get_churn_by_internet_service,
)

from components.charts import section_heading, display_chart


def display_panel_chart(title, caption, fig, height=330):
    with st.container(border=True):
        section_heading(title, caption)
        display_chart(fig, height)


def render_churn():

    section_heading(
        "Churn Analysis",
        "Understand customer departures and how churn varies across service and contract categories.",
    )

    # -----------------------------------------------------
    # Overall churn distribution
    # -----------------------------------------------------

    churn_data = get_churn_distribution()

    total_customers = int(churn_data["customers"].sum())

    churned_customers = int(
        churn_data.loc[
            churn_data["Churn"] == "Yes",
            "customers",
        ].sum()
    )

    retained_customers = int(
        churn_data.loc[
            churn_data["Churn"] == "No",
            "customers",
        ].sum()
    )

    churn_rate = (
        churned_customers / total_customers * 100
        if total_customers else 0
    )

    retention_rate = (
        retained_customers / total_customers * 100
        if total_customers else 0
    )

    st.markdown("###")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Total Customers",
            f"{total_customers:,}",
        )

    with col2:
        st.metric(
            "Churn Rate",
            f"{churn_rate:.2f}%",
        )

    with col3:
        st.metric(
            "Retention Rate",
            f"{retention_rate:.2f}%",
        )

    st.markdown("###")

    fig = px.pie(
        churn_data,
        names="Churn",
        values="customers",
        hole=0.65,
        color="Churn",
        color_discrete_map={
            "Yes": "#DC6B79",
            "No": "#42A783",
        },
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
    )

    display_panel_chart(
        "Overall Churn Distribution",
        "Comparison of customers who left and customers who stayed.",
        fig,
    )

    st.markdown("###")

    # -----------------------------------------------------
    # Churn by contract
    # -----------------------------------------------------

    contract_data = get_churn_by_contract()

    fig = px.bar(
        contract_data,
        x="Contract",
        y="churn_rate",
        color="Contract",
        text_auto=".1f",
        color_discrete_sequence=[
            "#6586D8",
            "#A58AE4",
            "#E8A06C",
        ],
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="Contract Type",
        yaxis_title="Churn Rate (%)",
    )

    display_panel_chart(
        "Churn Rate by Contract",
        "Percentage of customers who churned within each contract category.",
        fig,
    )

    # -----------------------------------------------------
    # Churn by internet service
    # -----------------------------------------------------

    internet_data = get_churn_by_internet_service()

    fig = px.bar(
        internet_data,
        x="InternetService",
        y="churn_rate",
        color="InternetService",
        text_auto=".1f",
        color_discrete_sequence=[
            "#6586D8",
            "#A58AE4",
            "#E8A06C",
        ],
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="Internet Service",
        yaxis_title="Churn Rate (%)",
    )

    display_panel_chart(
        "Churn Rate by Internet Service",
        "Percentage of customers who churned within each internet service category.",
        fig,
    )

    # -----------------------------------------------------
    # Supporting data
    # -----------------------------------------------------

    with st.expander("View churn distribution data"):
        st.dataframe(
            churn_data,
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("View churn by contract data"):
        st.dataframe(
            contract_data,
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("View churn by internet service data"):
        st.dataframe(
            internet_data,
            use_container_width=True,
            hide_index=True,
        )
