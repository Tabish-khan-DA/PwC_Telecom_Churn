import streamlit as st

from database.connection import run_query


@st.cache_data(show_spinner=False)
def get_overview_kpis():
    """Return overall customer and financial KPIs for the Overview page."""

    sql = """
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

            COALESCE(SUM(numAdminTickets), 0)
                AS admin_tickets,

            COALESCE(SUM(numTechTickets), 0)
                AS tech_tickets,

            COALESCE(SUM(TotalCharges), 0)
                AS total_charges,

            MEDIAN(MonthlyCharges)
                AS median_monthly_charges,

            MEDIAN(tenure)
                AS median_tenure

        FROM customers
    """

    result = run_query(sql)

    return result.iloc[0].to_dict()


@st.cache_data(show_spinner=False)
def get_retained_customer_metrics():
    """Return service and support-ticket counts for retained customers."""

    sql = """
        SELECT
            COUNT(*) FILTER (
                WHERE MultipleLines = 'Yes'
            ) AS multiple_lines,

            COUNT(*) FILTER (
                WHERE InternetService = 'DSL'
            ) AS dsl,

            COUNT(*) FILTER (
                WHERE InternetService = 'Fiber optic'
            ) AS fiber_optic,

            COUNT(*) FILTER (
                WHERE PhoneService = 'Yes'
            ) AS phone_service,

            COUNT(*) FILTER (
                WHERE StreamingTV = 'Yes'
            ) AS streaming_tv,

            COUNT(*) FILTER (
                WHERE StreamingMovies = 'Yes'
            ) AS streaming_movies,

            COUNT(*) FILTER (
                WHERE OnlineSecurity = 'Yes'
            ) AS online_security,

            COUNT(*) FILTER (
                WHERE OnlineBackup = 'Yes'
            ) AS online_backup,

            COUNT(*) FILTER (
                WHERE DeviceProtection = 'Yes'
            ) AS device_protection,

            COUNT(*) FILTER (
                WHERE TechSupport = 'Yes'
            ) AS tech_support,

            COALESCE(SUM(numAdminTickets), 0)
                AS admin_tickets,

            COALESCE(SUM(numTechTickets), 0)
                AS tech_tickets

        FROM customers
        WHERE Churn = 'No'
    """

    result = run_query(sql)

    return result.iloc[0].to_dict()
