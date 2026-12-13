import streamlit as st

from database.connection import run_query


@st.cache_data(show_spinner=False)
def get_churn_rate_records():
    """Return the full-population fields needed to calculate segment churn rates."""

    sql = """
        SELECT
            Churn,
            gender,
            SeniorCitizen,
            Partner,
            Dependents,
            tenure,
            PhoneService,
            MultipleLines,
            InternetService,
            OnlineSecurity,
            OnlineBackup,
            DeviceProtection,
            TechSupport,
            StreamingTV,
            StreamingMovies,
            Contract,
            PaperlessBilling,
            PaymentMethod,
            MonthlyCharges,
            TRY_CAST(NULLIF(TRIM(CAST(TotalCharges AS VARCHAR)), '') AS DOUBLE) AS TotalCharges
        FROM customers
    """
    return run_query(sql)


@st.cache_data(show_spinner=False)
def get_churned_customer_records():
    """Return customer-level records for churned customers only."""

    sql = """
        SELECT
            gender,
            SeniorCitizen,
            Partner,
            Dependents,
            tenure,
            PhoneService,
            MultipleLines,
            InternetService,
            OnlineSecurity,
            OnlineBackup,
            DeviceProtection,
            TechSupport,
            StreamingTV,
            StreamingMovies,
            Contract,
            PaperlessBilling,
            PaymentMethod,
            MonthlyCharges,
            TRY_CAST(NULLIF(TRIM(CAST(TotalCharges AS VARCHAR)), '') AS DOUBLE) AS TotalCharges
        FROM customers
        WHERE Churn = 'Yes'
    """
    return run_query(sql)
