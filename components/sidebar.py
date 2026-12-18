import streamlit as st


def render_sidebar():
    with st.sidebar:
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
                <div class="profile-name">Tabish Khan</div>
                <div class="profile-role">Business Systems Analyst<br>Data Analyst</div>
                <div class="profile-links">
                    <a href="https://mtk-2ug.pages.dev/" target="_blank" rel="noopener noreferrer">Visit my website ↗</a>
                    <a href="https://www.linkedin.com/in/tabish-khan-da/" target="_blank" rel="noopener noreferrer">LinkedIn ↗</a>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    return page
