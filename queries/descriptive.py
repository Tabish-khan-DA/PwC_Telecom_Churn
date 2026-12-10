
import streamlit as st

from database.connection import run_query


# ---------------------------------------------------------
# Shared query helper
# ---------------------------------------------------------

def _run_filtered_query(sql, where_clause="", params=()):
    """
    Execute a descriptive SQL query with optional filters.

    Inserts optional filters before GROUP BY, ORDER BY,
    HAVING or LIMIT clauses.
    """

    sql = sql.strip().rstrip(";")
    where_clause = where_clause.strip()

    if where_clause:
        # Remove an optional leading WHERE or AND.
        if where_clause.upper().startswith("WHERE "):
            where_clause = where_clause[6:].strip()
        elif where_clause.upper().startswith("AND "):
            where_clause = where_clause[4:].strip()

        # Find the position where filtering must be inserted.
        upper_sql = sql.upper()
        positions = [
            upper_sql.find(keyword)
            for keyword in ("GROUP BY", "ORDER BY", "HAVING", "LIMIT")
            if upper_sql.find(keyword) != -1
        ]

        if positions:
            insert_position = min(positions)
            main_sql = sql[:insert_position].rstrip()
            remaining_sql = sql[insert_position:].lstrip()
        else:
            main_sql = sql
            remaining_sql = ""

        if "WHERE" in main_sql.upper():
            main_sql += f" AND ({where_clause})"
        else:
            main_sql += f" WHERE ({where_clause})"

        sql = f"{main_sql} {remaining_sql}".strip()

    return run_query(sql, list(params))


# ---------------------------------------------------------
# General KPIs
# ---------------------------------------------------------

@st.cache_data(show_spinner=False)
def get_kpis(where_clause="", params=()):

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

            SUM(MonthlyCharges) AS monthly_charges,

            AVG(MonthlyCharges) AS avg_monthly_charge,

            AVG(tenure) AS avg_tenure

        FROM customers
    """

    result = _run_filtered_query(sql, where_clause, params)

    return result.iloc[0].to_dict()


# ---------------------------------------------------------
# Overview queries
# ---------------------------------------------------------

def get_gender_distribution(where_clause="", params=()):

    sql = """
        SELECT
            gender,
            COUNT(*) AS customers
        FROM customers
        WHERE Churn = 'No'
        GROUP BY gender
        ORDER BY gender
    """

    return _run_filtered_query(sql, where_clause, params)


def get_senior_distribution(where_clause="", params=()):

    sql = """
        SELECT
            gender,
            CASE
                WHEN SeniorCitizen = 1 THEN 'Senior'
                ELSE 'Non-senior'
            END AS customer_group,
            COUNT(*) AS customers
        FROM customers
        WHERE Churn = 'No'
        GROUP BY gender, customer_group
        ORDER BY gender, customer_group
    """

    return _run_filtered_query(sql, where_clause, params)


def get_internet_distribution(where_clause="", params=()):

    sql = """
        SELECT
            InternetService,
            COUNT(*) AS customers
        FROM customers
        GROUP BY InternetService
        ORDER BY customers DESC
    """

    return _run_filtered_query(sql, where_clause, params)


def get_contract_distribution(where_clause="", params=()):

    sql = """
        SELECT
            Contract,
            COUNT(*) AS customers
        FROM customers
        GROUP BY Contract
        ORDER BY customers DESC
    """

    return _run_filtered_query(sql, where_clause, params)


# ---------------------------------------------------------
# Demographics queries
# Retained customers only
# ---------------------------------------------------------

def get_partner_distribution(where_clause="", params=()):

    sql = """
        SELECT
            Partner,
            COUNT(*) AS customers
        FROM customers
        WHERE Churn = 'No'
        GROUP BY Partner
    """

    return _run_filtered_query(sql, where_clause, params)


def get_dependents_distribution(where_clause="", params=()):

    sql = """
        SELECT
            Dependents,
            COUNT(*) AS customers
        FROM customers
        WHERE Churn = 'No'
        GROUP BY Dependents
    """

    return _run_filtered_query(sql, where_clause, params)


# ---------------------------------------------------------
# Services queries
# ---------------------------------------------------------

def get_service_records(where_clause="", params=()):

    sql = """
        SELECT
            PhoneService,
            MultipleLines,
            OnlineSecurity,
            OnlineBackup,
            DeviceProtection,
            TechSupport,
            StreamingTV,
            StreamingMovies
        FROM customers
    """

    return _run_filtered_query(sql, where_clause, params)


# ---------------------------------------------------------
# Contracts queries
# ---------------------------------------------------------

def get_paperless_distribution(where_clause="", params=()):

    sql = """
        SELECT
            PaperlessBilling,
            COUNT(*) AS customers
        FROM customers
        GROUP BY PaperlessBilling
    """

    return _run_filtered_query(sql, where_clause, params)


def get_payment_distribution(where_clause="", params=()):

    sql = """
        SELECT
            PaymentMethod,
            COUNT(*) AS customers
        FROM customers
        GROUP BY PaymentMethod
        ORDER BY customers DESC
    """

    return _run_filtered_query(sql, where_clause, params)


# ---------------------------------------------------------
# Financial queries
# ---------------------------------------------------------

def get_financial_kpis(where_clause="", params=()):

    sql = """
        SELECT
            SUM(MonthlyCharges) AS total_monthly_charges,
            AVG(MonthlyCharges) AS average_monthly_charge,
            MIN(MonthlyCharges) AS minimum_monthly_charge,
            MAX(MonthlyCharges) AS maximum_monthly_charge,
            AVG(TotalCharges) AS average_total_charges
        FROM customers
    """

    result = _run_filtered_query(sql, where_clause, params)

    return result.iloc[0].to_dict()


def get_monthly_charge_distribution(where_clause="", params=()):

    sql = """
        SELECT
            ROUND(MonthlyCharges, 0) AS charge_band,
            COUNT(*) AS customers
        FROM customers
        GROUP BY charge_band
        ORDER BY charge_band
    """

    return _run_filtered_query(sql, where_clause, params)


def get_charge_by_contract(where_clause="", params=()):

    sql = """
        SELECT
            Contract,
            AVG(MonthlyCharges) AS average_charge
        FROM customers
        GROUP BY Contract
        ORDER BY average_charge DESC
    """

    return _run_filtered_query(sql, where_clause, params)


# ---------------------------------------------------------
# Churn queries
# ---------------------------------------------------------

def get_churn_distribution(where_clause="", params=()):

    sql = """
        SELECT
            Churn,
            COUNT(*) AS customers
        FROM customers
        GROUP BY Churn
    """

    return _run_filtered_query(sql, where_clause, params)


def get_churn_by_contract(where_clause="", params=()):

    sql = """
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
        GROUP BY Contract
        ORDER BY churn_rate DESC
    """

    return _run_filtered_query(sql, where_clause, params)


def get_churn_by_internet_service(where_clause="", params=()):

    sql = """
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
        GROUP BY InternetService
        ORDER BY churn_rate DESC
    """

    return _run_filtered_query(sql, where_clause, params)


# ---------------------------------------------------------
# Overview page queries
# ---------------------------------------------------------

@st.cache_data(show_spinner=False)
def get_overview_kpis():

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

# ---------------------------------------------------------
# Demographics queries
# Retained customers only
# ---------------------------------------------------------

@st.cache_data(show_spinner=False)
def get_demographics_kpis():

    sql = """
        SELECT
            COUNT(*) FILTER (
                WHERE gender = 'Male'
            ) AS male_customers,

            COUNT(*) FILTER (
                WHERE gender = 'Female'
            ) AS female_customers,

            COUNT(*) FILTER (
                WHERE SeniorCitizen = 1
            ) AS senior_customers,

            COUNT(*) FILTER (
                WHERE Partner = 'Yes'
            ) AS customers_with_partners,

            COUNT(*) FILTER (
                WHERE Dependents = 'Yes'
            ) AS customers_with_dependents

        FROM customers
        WHERE Churn = 'No'
    """

    result = run_query(sql)

    return result.iloc[0].to_dict()


@st.cache_data(show_spinner=False)
def get_demographics_distributions():

    gender_sql = """
        SELECT
            CASE
                WHEN SeniorCitizen = 1 THEN 'Senior'
                ELSE 'Non-senior'
            END AS customer_group,
            gender,
            COUNT(*) AS customers
        FROM customers
        WHERE Churn = 'No'
        GROUP BY customer_group, gender
        ORDER BY customer_group, gender
    """

    partner_sql = """
        SELECT
            CASE
                WHEN SeniorCitizen = 1 THEN 'Senior'
                ELSE 'Non-senior'
            END AS customer_group,
            Partner,
            COUNT(*) AS customers
        FROM customers
        WHERE Churn = 'No'
        GROUP BY customer_group, Partner
        ORDER BY customer_group, Partner
    """

    dependents_sql = """
        SELECT
            CASE
                WHEN SeniorCitizen = 1 THEN 'Senior'
                ELSE 'Non-senior'
            END AS customer_group,
            Dependents,
            COUNT(*) AS customers
        FROM customers
        WHERE Churn = 'No'
        GROUP BY customer_group, Dependents
        ORDER BY customer_group, Dependents
    """

    return {
        "gender": run_query(gender_sql),
        "partner": run_query(partner_sql),
        "dependents": run_query(dependents_sql),
    }
# ---------------------------------------------------------
# Demographics — selectable customer group analysis
# Retained customers only
# ---------------------------------------------------------

@st.cache_data(show_spinner=False)
def get_demographics_segment_analysis(selected_groups):

    group_conditions = {
        "Male": "gender = 'Male'",
        "Female": "gender = 'Female'",
        "Senior Male": "gender = 'Male' AND SeniorCitizen = 1",
        "Senior Female": "gender = 'Female' AND SeniorCitizen = 1",
    }

    selected_groups = tuple(selected_groups or ["All"])

    if "All" in selected_groups:
        demographic_filter = ""
    else:
        conditions = [
            group_conditions[group]
            for group in selected_groups
            if group in group_conditions
        ]

        demographic_filter = (
            " AND (" + " OR ".join(conditions) + ")"
            if conditions
            else " AND 1 = 0"
        )

    sql = f"""
        SELECT
            COUNT(*) AS total_customers,

            COUNT(*) FILTER (
                WHERE Partner = 'Yes'
            ) AS partner_yes,

            COUNT(*) FILTER (
                WHERE Partner = 'No'
            ) AS partner_no,

            COUNT(*) FILTER (
                WHERE Dependents = 'Yes'
            ) AS dependents_yes,

            COUNT(*) FILTER (
                WHERE Dependents = 'No'
            ) AS dependents_no

        FROM customers

        WHERE Churn = 'No'
        {demographic_filter}
    """

    result = run_query(sql)

    return result.iloc[0].to_dict()