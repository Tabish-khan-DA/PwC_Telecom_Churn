import streamlit as st

from database.connection import run_query


@st.cache_data(show_spinner=False)
def get_demographics_summary():
    """Return retained-customer counts and percentages for agreed segments."""

    sql = """
        WITH retained AS (
            SELECT gender, SeniorCitizen, Partner, Dependents
            FROM customers
            WHERE Churn = 'No'
        ),
        segments AS (
            SELECT 'Male' AS segment, COUNT(*) AS total_customers,
                   COUNT(*) FILTER (WHERE Partner = 'Yes') AS with_partners,
                   COUNT(*) FILTER (WHERE Dependents = 'Yes') AS with_dependents
            FROM retained WHERE gender = 'Male'

            UNION ALL
            SELECT 'Female', COUNT(*),
                   COUNT(*) FILTER (WHERE Partner = 'Yes'),
                   COUNT(*) FILTER (WHERE Dependents = 'Yes')
            FROM retained WHERE gender = 'Female'

            UNION ALL
            SELECT 'Senior Male', COUNT(*),
                   COUNT(*) FILTER (WHERE Partner = 'Yes'),
                   COUNT(*) FILTER (WHERE Dependents = 'Yes')
            FROM retained WHERE gender = 'Male' AND SeniorCitizen = 1

            UNION ALL
            SELECT 'Senior Female', COUNT(*),
                   COUNT(*) FILTER (WHERE Partner = 'Yes'),
                   COUNT(*) FILTER (WHERE Dependents = 'Yes')
            FROM retained WHERE gender = 'Female' AND SeniorCitizen = 1

            UNION ALL
            SELECT 'Senior', COUNT(*),
                   COUNT(*) FILTER (WHERE Partner = 'Yes'),
                   COUNT(*) FILTER (WHERE Dependents = 'Yes')
            FROM retained WHERE SeniorCitizen = 1

            UNION ALL
            SELECT 'Non-senior', COUNT(*),
                   COUNT(*) FILTER (WHERE Partner = 'Yes'),
                   COUNT(*) FILTER (WHERE Dependents = 'Yes')
            FROM retained WHERE SeniorCitizen = 0
        )
        SELECT
            segment,
            total_customers,
            ROUND(100.0 * total_customers /
                NULLIF((SELECT COUNT(*) FROM retained), 0), 2) AS population_pct,
            with_partners,
            ROUND(100.0 * with_partners /
                NULLIF(total_customers, 0), 2) AS partner_pct,
            with_dependents,
            ROUND(100.0 * with_dependents /
                NULLIF(total_customers, 0), 2) AS dependent_pct
        FROM segments
        ORDER BY CASE segment
            WHEN 'Male' THEN 1
            WHEN 'Female' THEN 2
            WHEN 'Senior Male' THEN 3
            WHEN 'Senior Female' THEN 4
            WHEN 'Senior' THEN 5
            WHEN 'Non-senior' THEN 6
        END
    """
    return run_query(sql)


@st.cache_data(show_spinner=False)
def get_demographics_segment_analysis(selected_groups):
    """Aggregate selected retained-customer groups without double-counting."""

    group_conditions = {
        "Male": "gender = 'Male'",
        "Female": "gender = 'Female'",
        "Senior Male": "gender = 'Male' AND SeniorCitizen = 1",
        "Senior Female": "gender = 'Female' AND SeniorCitizen = 1",
    }
    conditions = [
        group_conditions[group]
        for group in tuple(selected_groups or [])
        if group in group_conditions
    ]
    demographic_filter = (
        " AND (" + " OR ".join(conditions) + ")"
        if conditions else " AND 1 = 0"
    )

    sql = f"""
        SELECT
            COUNT(*) AS total_customers,
            COUNT(*) FILTER (WHERE Partner = 'Yes') AS partner_yes,
            COUNT(*) FILTER (WHERE Partner = 'No') AS partner_no,
            COUNT(*) FILTER (WHERE Dependents = 'Yes') AS dependents_yes,
            COUNT(*) FILTER (WHERE Dependents = 'No') AS dependents_no
        FROM customers
        WHERE Churn = 'No'
        {demographic_filter}
    """
    result = run_query(sql)
    return result.iloc[0].to_dict()
