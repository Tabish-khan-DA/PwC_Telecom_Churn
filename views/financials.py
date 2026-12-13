import streamlit as st
import plotly.express as px

from queries.financials import (
    get_financial_kpis,
    get_charges_by_contract,
    get_billing_method_analysis,
    get_monthly_charge_distribution,
    get_billing_preference_analysis,
    get_tenure_billing_analysis,
)
from components.charts import section_heading
from components.kpi_cards import kpi_card


CONTRACT_ORDER = ["Month-to-month", "One year", "Two year"]
CONTRACT_COLORS = {
    "Month-to-month": "#6586D8",
    "One year": "#A58AE4",
    "Two year": "#42A783",
}


def display_panel_chart(title, caption, fig, height=360):
    with st.container(border=True):
        section_heading(title, caption)
        fig.update_layout(
            height=height,
            margin=dict(l=15, r=25, t=20, b=45),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#77788D", size=11),
        )
        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False},
        )


def render_financials():
    section_heading(
        "Financial Analysis",
        "Management view of recurring monthly charges, cumulative billed charges, customer billing mix and charge concentration.",
    )

    # -----------------------------------------------------
    # LOAD PRE-AGGREGATED FINANCIAL DATA
    # -----------------------------------------------------

    kpis = get_financial_kpis()
    contract_data = get_charges_by_contract()
    payment_data = get_billing_method_analysis()
    charge_distribution = get_monthly_charge_distribution()
    paperless_data = get_billing_preference_analysis()
    tenure_data = get_tenure_billing_analysis()

    # -----------------------------------------------------
    # EXECUTIVE FINANCIAL SNAPSHOT
    # -----------------------------------------------------

    st.markdown("### Executive Financial Snapshot")
    kpi_columns = st.columns(4)

    kpi_definitions = [
        (
            "Recurring Monthly Charges",
            f"${float(kpis['total_monthly_charges'] or 0):,.0f}",
            "Total monthly charges from retained customers",
            "↻",
            "#6586D8",
            "#EAF0FF",
        ),
        (
            "Average Monthly Charge",
            f"${float(kpis['average_monthly_charge'] or 0):,.2f}",
            "Average per retained customer",
            "▣",
            "#A58AE4",
            "#F1ECFF",
        ),
        (
            "Cumulative Billed Charges",
            f"${float(kpis['total_billed_charges'] or 0):,.0f}",
            "Recorded lifetime charges for retained customers",
            "◇",
            "#42A783",
            "#E8F6F0",
        ),
        (
            "Median Lifetime Billed",
            f"${float(kpis['median_lifetime_billed'] or 0):,.2f}",
            "Median TotalCharges per retained customer",
            "◷",
            "#E8A06C",
            "#FFF1E7",
        ),
    ]

    for column, definition in zip(kpi_columns, kpi_definitions):
        with column:
            kpi_card(*definition)

    st.caption(
        f"Retained customers: {int(kpis['total_customers']):,} · "
        f"Records without a usable TotalCharges value: {int(kpis['missing_total_charges']):,}"
    )

    st.markdown("###")

    # -----------------------------------------------------
    # RECURRING CHARGES AND CUMULATIVE BILLING BY CONTRACT
    # -----------------------------------------------------

    st.markdown("### Charge Portfolio by Contract")

    left, right = st.columns(2)

    with left:
        monthly_contract_chart = px.bar(
            contract_data,
            x="monthly_charges",
            y="Contract",
            color="Contract",
            orientation="h",
            text="monthly_charges",
            custom_data=["monthly_charge_share_pct", "customers", "average_monthly_charge"],
            category_orders={"Contract": CONTRACT_ORDER},
            color_discrete_map=CONTRACT_COLORS,
        )
        monthly_contract_chart.update_traces(
            texttemplate="$%{x:,.0f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "Contract: %{y}<br>"
                "Recurring monthly charges: $%{x:,.2f}<br>"
                "Share of monthly charge portfolio: %{customdata[0]:.2f}%<br>"
                "Customers: %{customdata[1]:,}<br>"
                "Average monthly charge: $%{customdata[2]:,.2f}"
                "<extra></extra>"
            ),
        )
        monthly_contract_chart.update_layout(
            showlegend=False,
            xaxis_title="Sum of monthly charges ($)",
            yaxis_title=None,
            xaxis=dict(tickprefix="$", tickformat=",.0f", showgrid=True, zeroline=False),
            yaxis=dict(showgrid=False, autorange="reversed"),
        )
        display_panel_chart(
            "Recurring Monthly Charges by Contract",
            "Sum of customer monthly charges by contract. Hover to see each contract's share of the full monthly charge portfolio.",
            monthly_contract_chart,
            height=350,
        )

    with right:
        lifetime_contract_chart = px.bar(
            contract_data,
            x="total_billed_charges",
            y="Contract",
            color="Contract",
            orientation="h",
            text="total_billed_charges",
            custom_data=["total_billed_share_pct", "customers"],
            category_orders={"Contract": CONTRACT_ORDER},
            color_discrete_map=CONTRACT_COLORS,
        )
        lifetime_contract_chart.update_traces(
            texttemplate="$%{x:,.0f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "Contract: %{y}<br>"
                "Cumulative billed charges: $%{x:,.2f}<br>"
                "Share of total billed charges: %{customdata[0]:.2f}%<br>"
                "Customers: %{customdata[1]:,}"
                "<extra></extra>"
            ),
        )
        lifetime_contract_chart.update_layout(
            showlegend=False,
            xaxis_title="Sum of TotalCharges ($)",
            yaxis_title=None,
            xaxis=dict(tickprefix="$", tickformat=",.0f", showgrid=True, zeroline=False),
            yaxis=dict(showgrid=False, autorange="reversed"),
        )
        display_panel_chart(
            "Cumulative Billed Charges by Contract",
            "Sum of recorded lifetime TotalCharges by contract. This is cumulative billing, not a monthly revenue measure.",
            lifetime_contract_chart,
            height=350,
        )

    st.markdown("###")

    # -----------------------------------------------------
    # MONTHLY CHARGE DISTRIBUTION
    # -----------------------------------------------------

    distribution_chart = px.bar(
        charge_distribution,
        x="charge_band",
        y="customers",
        custom_data=["band_upper_bound", "customer_share_pct"],
        color_discrete_sequence=["#6586D8"],
    )
    distribution_chart.update_traces(
        hovertemplate=(
            "Monthly charge band: $%{x:,.0f}–$%{customdata[0]:,.0f}<br>"
            "Customers: %{y:,}<br>"
            "Share of all customers: %{customdata[1]:.2f}%"
            "<extra></extra>"
        )
    )
    distribution_chart.update_layout(
        xaxis_title="Monthly charge band ($)",
        yaxis_title="Number of customers",
        xaxis=dict(tickprefix="$", tickformat=",.0f", showgrid=False),
        yaxis=dict(showgrid=True, zeroline=False),
    )
    display_panel_chart(
        "Monthly Charge Distribution",
        "Customer concentration across $10 monthly-charge bands. Use this to identify the most common billing levels and the spread of customer charges.",
        distribution_chart,
        height=390,
    )

    st.markdown("###")

    # -----------------------------------------------------
    # PAYMENT METHOD AND BILLING PREFERENCE
    # -----------------------------------------------------

    st.markdown("### Billing Method and Collection Profile")
    left, right = st.columns(2)

    with left:
        payment_chart = px.bar(
            payment_data,
            x="customers",
            y="PaymentMethod",
            orientation="h",
            text="customers",
            custom_data=["customer_share_pct", "monthly_charges", "monthly_charge_share_pct", "average_monthly_charge"],
            color_discrete_sequence=["#A58AE4"],
        )
        payment_chart.update_traces(
            texttemplate="%{x:,.0f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "Payment method: %{y}<br>"
                "Customers: %{x:,}<br>"
                "Share of customers: %{customdata[0]:.2f}%<br>"
                "Recurring monthly charges: $%{customdata[1]:,.2f}<br>"
                "Share of monthly charge portfolio: %{customdata[2]:.2f}%<br>"
                "Average monthly charge: $%{customdata[3]:,.2f}"
                "<extra></extra>"
            ),
        )
        payment_chart.update_layout(
            xaxis_title="Customers",
            yaxis_title=None,
            xaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
            yaxis=dict(showgrid=False, autorange="reversed"),
        )
        display_panel_chart(
            "Payment Method Breakdown",
            "Customer count and recurring-charge contribution by payment method.",
            payment_chart,
            height=380,
        )

    with right:
        paperless_chart = px.bar(
            paperless_data,
            x="PaperlessBilling",
            y="customers",
            color="PaperlessBilling",
            text="customers",
            custom_data=["customer_share_pct", "monthly_charges", "monthly_charge_share_pct"],
            color_discrete_map={"Yes": "#42A783", "No": "#E8A06C"},
        )
        paperless_chart.update_traces(
            texttemplate="%{y:,.0f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "Paperless billing: %{x}<br>"
                "Customers: %{y:,}<br>"
                "Share of customers: %{customdata[0]:.2f}%<br>"
                "Recurring monthly charges: $%{customdata[1]:,.2f}<br>"
                "Share of monthly charge portfolio: %{customdata[2]:.2f}%"
                "<extra></extra>"
            ),
        )
        paperless_chart.update_layout(
            showlegend=False,
            xaxis_title="Paperless billing",
            yaxis_title="Customers",
            yaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
        )
        display_panel_chart(
            "Paperless Billing Profile",
            "Compare customer volume and recurring-charge contribution for paperless and paper billing.",
            paperless_chart,
            height=380,
        )

    st.markdown("###")

    # -----------------------------------------------------
    # CUMULATIVE BILLING BY TENURE COHORT
    # -----------------------------------------------------

    tenure_chart = px.bar(
        tenure_data,
        x="tenure_band",
        y="total_billed_charges",
        color="tenure_band",
        text="total_billed_charges",
        custom_data=["customers", "customer_share_pct", "total_billed_share_pct", "average_billed_per_customer"],
        color_discrete_sequence=["#6586D8", "#A58AE4", "#42A783", "#E8A06C"],
    )
    tenure_chart.update_traces(
        texttemplate="$%{y:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Tenure: %{x}<br>"
            "Cumulative billed charges: $%{y:,.2f}<br>"
            "Customers: %{customdata[0]:,}<br>"
            "Share of customers: %{customdata[1]:.2f}%<br>"
            "Share of total billed charges: %{customdata[2]:.2f}%<br>"
            "Average billed per customer: $%{customdata[3]:,.2f}"
            "<extra></extra>"
        ),
    )
    tenure_chart.update_layout(
        showlegend=False,
        xaxis_title="Customer tenure",
        yaxis_title="Cumulative billed charges ($)",
        yaxis=dict(tickprefix="$", tickformat=",.0f", showgrid=True, zeroline=False),
    )
    display_panel_chart(
        "Cumulative Billed Charges by Customer Tenure",
        "Compare lifetime billed charges across tenure cohorts. Longer-tenure groups naturally have had more time to accumulate charges; this is not a like-for-like monthly comparison.",
        tenure_chart,
        height=390,
    )

    # -----------------------------------------------------
    # MANAGEMENT DETAIL TABLES
    # -----------------------------------------------------

    st.markdown("### Management Detail")

    with st.expander("Contract-level financial detail"):
        st.dataframe(contract_data, width="stretch", hide_index=True)

    with st.expander("Payment method detail"):
        st.dataframe(payment_data, width="stretch", hide_index=True)

    with st.expander("Monthly charge distribution detail"):
        st.dataframe(charge_distribution, width="stretch", hide_index=True)

    with st.expander("Paperless billing detail"):
        st.dataframe(paperless_data, width="stretch", hide_index=True)

    with st.expander("Tenure cohort billing detail"):
        st.dataframe(tenure_data, width="stretch", hide_index=True)

    st.info(
        "Interpretation note: MonthlyCharges represents the sum of current customer monthly charges, "
        "not verified cash collections or accounting revenue. TotalCharges is cumulative billed "
        "charges recorded for each customer. The dataset does not contain operating costs, "
        "acquisition costs, payment failures, taxes or margins, so profitability cannot be calculated."
    )
