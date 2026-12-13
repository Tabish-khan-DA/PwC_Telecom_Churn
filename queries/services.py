import streamlit as st

from database.connection import run_query


@st.cache_data(show_spinner=False)
def get_retained_service_records():
    """Return service attributes for retained customers only."""

    sql = """
        SELECT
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
    """
    return run_query(sql)
