import streamlit as st

from database.connection import run_query


@st.cache_data(show_spinner=False)
def get_financial_kpis():
    """Portfolio-level recurring and cumulative billed-charge metrics."""

    sql = """
        WITH customer_charges AS (
            SELECT
                MonthlyCharges,
                TRY_CAST(NULLIF(TRIM(CAST(TotalCharges AS VARCHAR)), '') AS DOUBLE) AS total_charges
            FROM customers
            WHERE Churn = 'No'
        )
        SELECT
            COUNT(*) AS total_customers,
            SUM(MonthlyCharges) AS total_monthly_charges,
            AVG(MonthlyCharges) AS average_monthly_charge,
            MEDIAN(MonthlyCharges) AS median_monthly_charge,
            MIN(MonthlyCharges) AS minimum_monthly_charge,
            MAX(MonthlyCharges) AS maximum_monthly_charge,
            SUM(total_charges) AS total_billed_charges,
            AVG(total_charges) AS average_lifetime_billed,
            MEDIAN(total_charges) AS median_lifetime_billed,
            COUNT(*) FILTER (WHERE total_charges IS NULL) AS missing_total_charges
        FROM customer_charges
    """
    return run_query(sql).iloc[0].to_dict()


@st.cache_data(show_spinner=False)
def get_charges_by_contract():
    """Recurring and cumulative billed-charge contribution by contract."""

    sql = """
        WITH base AS (
            SELECT
                Contract,
                MonthlyCharges,
                TRY_CAST(NULLIF(TRIM(CAST(TotalCharges AS VARCHAR)), '') AS DOUBLE) AS total_charges
            FROM customers
            WHERE Churn = 'No'
        ),
        totals AS (
            SELECT
                SUM(MonthlyCharges) AS portfolio_monthly_charges,
                SUM(total_charges) AS portfolio_total_charges
            FROM base
        )
        SELECT
            b.Contract,
            COUNT(*) AS customers,
            SUM(b.MonthlyCharges) AS monthly_charges,
            AVG(b.MonthlyCharges) AS average_monthly_charge,
            SUM(b.total_charges) AS total_billed_charges,
            ROUND(100.0 * SUM(b.MonthlyCharges) / NULLIF(t.portfolio_monthly_charges, 0), 2) AS monthly_charge_share_pct,
            ROUND(100.0 * SUM(b.total_charges) / NULLIF(t.portfolio_total_charges, 0), 2) AS total_billed_share_pct
        FROM base b
        CROSS JOIN totals t
        GROUP BY b.Contract, t.portfolio_monthly_charges, t.portfolio_total_charges
        ORDER BY CASE b.Contract
            WHEN 'Month-to-month' THEN 1
            WHEN 'One year' THEN 2
            WHEN 'Two year' THEN 3
            ELSE 4
        END
    """
    return run_query(sql)


@st.cache_data(show_spinner=False)
def get_billing_method_analysis():
    """Customer and charge distribution by payment method."""

    sql = """
        WITH base AS (
            SELECT PaymentMethod, MonthlyCharges
            FROM customers
            WHERE Churn = 'No'
        ),
        totals AS (
            SELECT COUNT(*) AS portfolio_customers, SUM(MonthlyCharges) AS portfolio_monthly_charges
            FROM base
        )
        SELECT
            b.PaymentMethod,
            COUNT(*) AS customers,
            SUM(b.MonthlyCharges) AS monthly_charges,
            AVG(b.MonthlyCharges) AS average_monthly_charge,
            ROUND(100.0 * COUNT(*) / NULLIF(t.portfolio_customers, 0), 2) AS customer_share_pct,
            ROUND(100.0 * SUM(b.MonthlyCharges) / NULLIF(t.portfolio_monthly_charges, 0), 2) AS monthly_charge_share_pct
        FROM base b
        CROSS JOIN totals t
        GROUP BY b.PaymentMethod, t.portfolio_customers, t.portfolio_monthly_charges
        ORDER BY monthly_charges DESC
    """
    return run_query(sql)


@st.cache_data(show_spinner=False)
def get_monthly_charge_distribution():
    """Customer distribution across $10 monthly-charge bands."""

    sql = """
        WITH bands AS (
            SELECT
                FLOOR(MonthlyCharges / 10) * 10 AS charge_band,
                COUNT(*) AS customers
            FROM customers
            WHERE Churn = 'No'
            GROUP BY charge_band
        ),
        totals AS (
            SELECT SUM(customers) AS total_customers FROM bands
        )
        SELECT
            b.charge_band,
            b.charge_band + 10 AS band_upper_bound,
            b.customers,
            ROUND(100.0 * b.customers / NULLIF(t.total_customers, 0), 2) AS customer_share_pct
        FROM bands b
        CROSS JOIN totals t
        ORDER BY b.charge_band
    """
    return run_query(sql)


@st.cache_data(show_spinner=False)
def get_billing_preference_analysis():
    """Customer and recurring-charge distribution by paperless billing preference."""

    sql = """
        WITH base AS (
            SELECT PaperlessBilling, MonthlyCharges
            FROM customers
            WHERE Churn = 'No'
        ),
        totals AS (
            SELECT COUNT(*) AS portfolio_customers, SUM(MonthlyCharges) AS portfolio_monthly_charges
            FROM base
        )
        SELECT
            b.PaperlessBilling,
            COUNT(*) AS customers,
            SUM(b.MonthlyCharges) AS monthly_charges,
            ROUND(100.0 * COUNT(*) / NULLIF(t.portfolio_customers, 0), 2) AS customer_share_pct,
            ROUND(100.0 * SUM(b.MonthlyCharges) / NULLIF(t.portfolio_monthly_charges, 0), 2) AS monthly_charge_share_pct
        FROM base b
        CROSS JOIN totals t
        GROUP BY b.PaperlessBilling, t.portfolio_customers, t.portfolio_monthly_charges
        ORDER BY b.PaperlessBilling DESC
    """
    return run_query(sql)


@st.cache_data(show_spinner=False)
def get_tenure_billing_analysis():
    """Cumulative billed charges and customer mix across tenure bands."""

    sql = """
        WITH base AS (
            SELECT
                CASE
                    WHEN tenure BETWEEN 0 AND 12 THEN '0–12 months'
                    WHEN tenure BETWEEN 13 AND 24 THEN '13–24 months'
                    WHEN tenure BETWEEN 25 AND 48 THEN '25–48 months'
                    ELSE '49–72 months'
                END AS tenure_band,
                tenure,
                TRY_CAST(NULLIF(TRIM(CAST(TotalCharges AS VARCHAR)), '') AS DOUBLE) AS total_charges
            FROM customers
            WHERE Churn = 'No'
        ),
        totals AS (
            SELECT COUNT(*) AS portfolio_customers, SUM(total_charges) AS portfolio_total_charges
            FROM base
        )
        SELECT
            b.tenure_band,
            COUNT(*) AS customers,
            AVG(b.tenure) AS average_tenure_months,
            SUM(b.total_charges) AS total_billed_charges,
            AVG(b.total_charges) AS average_billed_per_customer,
            ROUND(100.0 * COUNT(*) / NULLIF(t.portfolio_customers, 0), 2) AS customer_share_pct,
            ROUND(100.0 * SUM(b.total_charges) / NULLIF(t.portfolio_total_charges, 0), 2) AS total_billed_share_pct
        FROM base b
        CROSS JOIN totals t
        GROUP BY b.tenure_band, t.portfolio_customers, t.portfolio_total_charges
        ORDER BY CASE b.tenure_band
            WHEN '0–12 months' THEN 1
            WHEN '13–24 months' THEN 2
            WHEN '25–48 months' THEN 3
            ELSE 4
        END
    """
    return run_query(sql)
