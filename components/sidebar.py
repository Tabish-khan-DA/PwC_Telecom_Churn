
import streamlit as st


def render_sidebar():

    with st.sidebar:

        st.markdown(
            """
            <div class="brand">
                <div class="brand-title">◈ PwC Telecom</div>
                <div class="brand-subtitle">Customer Analytics</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        page = st.radio(
            "NAVIGATION",
            [
                "Overview",
                "Demographics",
                "Services",
                "Contracts",
                "Financials",
                "Churn Analysis",
                "Statistical Analysis",
                "Predictive Analysis",
            ],
            label_visibility="collapsed",
        )

        st.markdown(
            """
            <div class="profile-footer">
                <strong style="color:var(--text-color);">
                    Data Analyst
                </strong>
                <br>
                Customer Analytics Project
            </div>
            """,
            unsafe_allow_html=True,
        )

    return page
