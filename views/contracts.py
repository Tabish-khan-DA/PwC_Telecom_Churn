
import streamlit as st
import plotly.express as px

from queries.descriptive import (
    get_paperless_distribution,
    get_payment_distribution,
)

from components.charts import section_heading, display_chart


def display_panel_chart(title, caption, fig, height=320):
    with st.container(border=True):
        section_heading(title, caption)
        display_chart(fig, height)


def render_contracts():

    section_heading(
        "Contracts and Billing",
        "Explore customer contract preferences, billing choices and payment methods.",
    )

    paperless_data = get_paperless_distribution()
    payment_data = get_payment_distribution()

    st.markdown("###")

    left, right = st.columns(2)

    with left:
        fig = px.pie(
            paperless_data,
            names="PaperlessBilling",
            values="customers",
            hole=0.65,
            color_discrete_sequence=[
                "#6586D8",
                "#A58AE4",
            ],
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent+label",
        )

        display_panel_chart(
            "Paperless Billing",
            "Customers using paperless and traditional billing.",
            fig,
        )

    with right:
        fig = px.bar(
            payment_data,
            x="customers",
            y="PaymentMethod",
            orientation="h",
            color="PaymentMethod",
            color_discrete_sequence=[
                "#6586D8",
                "#A58AE4",
                "#E8A06C",
                "#42A783",
            ],
        )

        fig.update_layout(
            showlegend=False,
            yaxis={"categoryorder": "total ascending"},
        )

        display_panel_chart(
            "Payment Methods",
            "Customer distribution across payment methods.",
            fig,
            height=360,
        )

    st.markdown("###")

    section_heading(
        "Billing Summary",
        "Customer counts and percentages for each billing choice.",
    )

    total_customers = int(paperless_data["customers"].sum())

    summary = paperless_data.copy()

    summary["percentage"] = (
        summary["customers"] / total_customers * 100
    ).round(2)

    st.dataframe(
        summary,
        use_container_width=True,
        hide_index=True,
    )

    with st.expander("View payment method data"):

        st.dataframe(
            payment_data,
            use_container_width=True,
            hide_index=True,
        )
