import streamlit as st

from queries.descriptive import (
    get_overview_kpis,
    get_retained_customer_metrics,
)

from components.kpi_cards import kpi_card
from components.charts import section_heading


def render_overview():

    # -----------------------------------------------------
    # Customer Performance
    # All customers: retained + churned
    # -----------------------------------------------------

    kpis = get_overview_kpis()

    section_heading(
        "Customer Performance",
        "Overall customer population, financial and ticket summary.",
    )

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
            "Churned / total customers",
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
            "Retained / total customers",
            "◇",
            "#8069C7",
            "#F0ECFC",
        ),
        (
            "Admin Tickets",
            f"{int(kpis['admin_tickets']):,}",
            "Total administrative tickets",
            "▤",
            "#4F78D1",
            "#EAF0FF",
        ),
        (
            "Tech Tickets",
            f"{int(kpis['tech_tickets']):,}",
            "Total technical tickets",
            "⚙",
            "#5B9BBF",
            "#E9F5FA",
        ),
        (
            "Total Charges",
            f"{kpis['total_charges']:,.2f}",
            "Total customer charges",
            "₹",
            "#42A783",
            "#E7F6EF",
        ),
        (
            "Median Monthly Charges",
            f"{kpis['median_monthly_charges']:,.2f}",
            "Median monthly charge",
            "◈",
            "#8069C7",
            "#F0ECFC",
        ),
        (
            "Median Tenure",
            f"{kpis['median_tenure']:,.0f}",
            "Median tenure in months",
            "⌛",
            "#E58B45",
            "#FFF1E4",
        ),
    ]

    # 5 columns × 2 rows
    for row_start in range(0, len(cards), 5):
        columns = st.columns(5)

        for column, card in zip(
            columns,
            cards[row_start:row_start + 5],
        ):
            with column:
                kpi_card(*card)

    # -----------------------------------------------------
    # Retained Customer Analysis
    # Churned customers excluded
    # -----------------------------------------------------

    retained = get_retained_customer_metrics()

    section_heading(
        "Retained Customer Analysis",
        "Service counts and support tickets for retained customers only.",
    )

    retained_cards = [
        (
            "Multiple Lines",
            f"{retained['multiple_lines']:,}",
            "Retained customers",
            "▤",
            "#4F78D1",
            "#EAF0FF",
        ),
        (
            "DSL",
            f"{retained['dsl']:,}",
            "Retained customers",
            "◈",
            "#8069C7",
            "#F0ECFC",
        ),
        (
            "Fiber Optic",
            f"{retained['fiber_optic']:,}",
            "Retained customers",
            "◉",
            "#5B9BBF",
            "#E9F5FA",
        ),
        (
            "Phone Service",
            f"{retained['phone_service']:,}",
            "Retained customers",
            "☎",
            "#42A783",
            "#E7F6EF",
        ),
        (
            "Streaming TV",
            f"{retained['streaming_tv']:,}",
            "Retained customers",
            "▣",
            "#E58B45",
            "#FFF1E4",
        ),
        (
            "Streaming Movies",
            f"{retained['streaming_movies']:,}",
            "Retained customers",
            "▶",
            "#DC6B79",
            "#FCECEF",
        ),
        (
            "Online Security",
            f"{retained['online_security']:,}",
            "Retained customers",
            "◆",
            "#42A783",
            "#E7F6EF",
        ),
        (
            "Online Backup",
            f"{retained['online_backup']:,}",
            "Retained customers",
            "☁",
            "#4F78D1",
            "#EAF0FF",
        ),
        (
            "Device Protection",
            f"{retained['device_protection']:,}",
            "Retained customers",
            "◇",
            "#8069C7",
            "#F0ECFC",
        ),
        (
            "Tech Support",
            f"{retained['tech_support']:,}",
            "Retained customers",
            "⚙",
            "#5B9BBF",
            "#E9F5FA",
        ),
        (
            "Admin Tickets",
            f"{retained['admin_tickets']:,}",
            "Retained customers",
            "▤",
            "#E58B45",
            "#FFF1E4",
        ),
        (
            "Tech Tickets",
            f"{retained['tech_tickets']:,}",
            "Retained customers",
            "⚙",
            "#DC6B79",
            "#FCECEF",
        ),
    ]

    for row_start in range(0, len(retained_cards), 6):
        columns = st.columns(6)

        for column, card in zip(
            columns,
            retained_cards[row_start:row_start + 6],
        ):
            with column:
                kpi_card(*card)