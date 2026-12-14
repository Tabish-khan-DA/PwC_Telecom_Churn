import streamlit as st

from database.connection import run_query


@st.cache_data(show_spinner=False)
def get_statistical_records():
    """Return the full customer population for statistical analysis."""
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
            TRY_CAST(NULLIF(TRIM(CAST(TotalCharges AS VARCHAR)), '') AS DOUBLE) AS TotalCharges,
            numAdminTickets,
            numTechTickets
        FROM customers
    """
    return run_query(sql)
