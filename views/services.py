
import streamlit as st
import plotly.express as px
import pandas as pd

from queries.descriptive import get_service_records
from components.charts import section_heading, display_chart


SERVICE_COLUMNS = {
    "PhoneService": "Phone Service",
    "MultipleLines": "Multiple Lines",
    "OnlineSecurity": "Online Security",
    "OnlineBackup": "Online Backup",
    "DeviceProtection": "Device Protection",
    "TechSupport": "Tech Support",
    "StreamingTV": "Streaming TV",
    "StreamingMovies": "Streaming Movies",
}


def display_panel_chart(title, caption, fig, height=380):
    with st.container(border=True):
        section_heading(title, caption)
        display_chart(fig, height)


def render_services():

    section_heading(
        "Service Analysis",
        "Explore which services customers subscribe to and how widely each service is adopted.",
    )

    service_data = get_service_records()

    # Convert service columns into a chart-friendly structure.
    service_summary = []

    for column, label in SERVICE_COLUMNS.items():

        counts = service_data[column].value_counts(dropna=False)

        for category, customers in counts.items():

            service_summary.append({
                "Service": label,
                "Status": str(category),
                "Customers": int(customers),
            })

    summary_df = pd.DataFrame(service_summary)

    st.markdown("###")

    # -----------------------------------------------------
    # Service adoption overview
    # -----------------------------------------------------

    section_heading(
        "Service Distribution",
        "Customer counts by service and subscription status.",
    )

    fig = px.bar(
        summary_df,
        x="Customers",
        y="Service",
        color="Status",
        orientation="h",
        barmode="stack",
        color_discrete_sequence=[
            "#6586D8",
            "#A58AE4",
            "#E8A06C",
            "#42A783",
        ],
    )

    fig.update_layout(
        yaxis={"categoryorder": "total ascending"},
    )

    display_panel_chart(
        "Customer Service Breakdown",
        "Each bar represents the customer distribution for one service.",
        fig,
        height=430,
    )

    st.markdown("###")

    # -----------------------------------------------------
    # Service-level customer counts
    # -----------------------------------------------------

    section_heading(
        "Individual Service Breakdown",
        "Select a service to inspect its customer distribution.",
    )

    selected_service = st.selectbox(
        "Select service",
        options=list(SERVICE_COLUMNS.keys()),
        format_func=lambda value: SERVICE_COLUMNS[value],
    )

    selected_counts = (
        service_data[selected_service]
        .value_counts(dropna=False)
        .rename_axis("Status")
        .reset_index(name="Customers")
    )

    fig = px.bar(
        selected_counts,
        x="Status",
        y="Customers",
        color="Status",
        text="Customers",
        color_discrete_sequence=[
            "#6586D8",
            "#A58AE4",
            "#E8A06C",
            "#42A783",
        ],
    )

    fig.update_traces(
        textposition="outside",
    )

    fig.update_layout(
        showlegend=False,
    )

    display_panel_chart(
        SERVICE_COLUMNS[selected_service],
        "Number of customers in each subscription status.",
        fig,
        height=330,
    )

    # -----------------------------------------------------
    # Detailed service summary
    # -----------------------------------------------------

    with st.expander("View service distribution data"):

        st.dataframe(
            summary_df,
            use_container_width=True,
            hide_index=True,
        )
