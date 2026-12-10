import streamlit as st

from database.connection import run_query


@st.cache_data(show_spinner=False)
def get_contract_summary():
    """
    Return contract counts, tenure, and charge metrics for retained customers.
    Includes an overall retained-customer row for KPI calculations.
    """

    sql = """
        WITH retained AS (
            SELECT
                Contract,
                tenure,
                TRY_CAST(TotalCharges AS DOUBLE) AS total_charges,
                MonthlyCharges
            FROM customers
            WHERE Churn = 'No'
        ),
        contract_summary AS (
            SELECT
                Contract,
                COUNT(*) AS customers,
                ROUND(
                    100.0 * COUNT(*) /
                    NULLIF((SELECT COUNT(*) FROM retained), 0),
                    2
                ) AS retained_customer_pct,
                ROUND(AVG(tenure), 1) AS average_tenure,
                MEDIAN(tenure) AS median_tenure,
                SUM(total_charges) AS total_charges,
                MEDIAN(MonthlyCharges) AS median_monthly_charges
            FROM retained
            GROUP BY Contract
        )
        SELECT
            Contract,
            customers,
            retained_customer_pct,
            average_tenure,
            median_tenure,
            total_charges,
            median_monthly_charges
        FROM contract_summary

        UNION ALL

        SELECT
            'All retained' AS Contract,
            COUNT(*) AS customers,
            100.0 AS retained_customer_pct,
            ROUND(AVG(tenure), 1) AS average_tenure,
            MEDIAN(tenure) AS median_tenure,
            SUM(total_charges) AS total_charges,
            MEDIAN(MonthlyCharges) AS median_monthly_charges
        FROM retained
    """

    return run_query(sql)


@st.cache_data(show_spinner=False)
def get_contract_demographics():
    """
    Return eight demographic counts by contract for retained customers.
    Percentages use the total retained customers within each contract type.
    """

    sql = """
        WITH retained AS (
            SELECT Contract, gender, SeniorCitizen
            FROM customers
            WHERE Churn = 'No'
        ),
        contract_totals AS (
            SELECT Contract, COUNT(*) AS total_customers
            FROM retained
            GROUP BY Contract
        ),
        demographic_counts AS (
            SELECT Contract, 'Male' AS segment, COUNT(*) AS customers
            FROM retained
            WHERE gender = 'Male'
            GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Female', COUNT(*)
            FROM retained
            WHERE gender = 'Female'
            GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Senior male', COUNT(*)
            FROM retained
            WHERE gender = 'Male' AND SeniorCitizen = 1
            GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Senior female', COUNT(*)
            FROM retained
            WHERE gender = 'Female' AND SeniorCitizen = 1
            GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Non-senior male', COUNT(*)
            FROM retained
            WHERE gender = 'Male' AND SeniorCitizen = 0
            GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Non-senior female', COUNT(*)
            FROM retained
            WHERE gender = 'Female' AND SeniorCitizen = 0
            GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Senior', COUNT(*)
            FROM retained
            WHERE SeniorCitizen = 1
            GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Non-senior', COUNT(*)
            FROM retained
            WHERE SeniorCitizen = 0
            GROUP BY Contract
        )
        SELECT
            d.Contract,
            d.segment,
            d.customers,
            ROUND(
                100.0 * d.customers / NULLIF(t.total_customers, 0),
                2
            ) AS population_pct
        FROM demographic_counts d
        JOIN contract_totals t USING (Contract)
        ORDER BY
            CASE d.Contract
                WHEN 'Month-to-month' THEN 1
                WHEN 'One year' THEN 2
                WHEN 'Two year' THEN 3
                ELSE 4
            END,
            CASE d.segment
                WHEN 'Male' THEN 1
                WHEN 'Female' THEN 2
                WHEN 'Senior male' THEN 3
                WHEN 'Senior female' THEN 4
                WHEN 'Non-senior male' THEN 5
                WHEN 'Non-senior female' THEN 6
                WHEN 'Senior' THEN 7
                WHEN 'Non-senior' THEN 8
            END
    """
    return run_query(sql)

@st.cache_data(show_spinner=False)
def get_services_by_contract():
    """Return retained-customer service subscriptions and within-contract percentages."""

    sql = """
        WITH retained AS (
            SELECT
                Contract,
                PhoneService,
                MultipleLines,
                InternetService,
                OnlineSecurity,
                OnlineBackup,
                DeviceProtection,
                TechSupport,
                StreamingTV,
                StreamingMovies
            FROM customers
            WHERE Churn = 'No'
        ),
        contract_totals AS (
            SELECT Contract, COUNT(*) AS total_customers
            FROM retained
            GROUP BY Contract
        ),
        service_counts AS (
            SELECT Contract, 'Phone Service' AS Service, COUNT(*) AS customers
            FROM retained WHERE PhoneService = 'Yes' GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Multiple Lines', COUNT(*)
            FROM retained WHERE MultipleLines = 'Yes' GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Internet Service', COUNT(*)
            FROM retained
            WHERE InternetService IN ('DSL', 'Fiber optic')
            GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Online Security', COUNT(*)
            FROM retained WHERE OnlineSecurity = 'Yes' GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Online Backup', COUNT(*)
            FROM retained WHERE OnlineBackup = 'Yes' GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Device Protection', COUNT(*)
            FROM retained WHERE DeviceProtection = 'Yes' GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Tech Support', COUNT(*)
            FROM retained WHERE TechSupport = 'Yes' GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Streaming TV', COUNT(*)
            FROM retained WHERE StreamingTV = 'Yes' GROUP BY Contract

            UNION ALL
            SELECT Contract, 'Streaming Movies', COUNT(*)
            FROM retained WHERE StreamingMovies = 'Yes' GROUP BY Contract
        )
        SELECT
            s.Service,
            s.Contract,
            s.customers,
            ROUND(
                100.0 * s.customers / NULLIF(t.total_customers, 0),
                2
            ) AS population_pct
        FROM service_counts s
        JOIN contract_totals t USING (Contract)
        ORDER BY
            CASE s.Service
                WHEN 'Phone Service' THEN 1
                WHEN 'Multiple Lines' THEN 2
                WHEN 'Internet Service' THEN 3
                WHEN 'Online Security' THEN 4
                WHEN 'Online Backup' THEN 5
                WHEN 'Device Protection' THEN 6
                WHEN 'Tech Support' THEN 7
                WHEN 'Streaming TV' THEN 8
                WHEN 'Streaming Movies' THEN 9
            END,
            CASE s.Contract
                WHEN 'Month-to-month' THEN 1
                WHEN 'One year' THEN 2
                WHEN 'Two year' THEN 3
                ELSE 4
            END
    """

    return run_query(sql)
