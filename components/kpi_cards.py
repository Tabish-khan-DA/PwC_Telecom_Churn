
import streamlit as st


def kpi_card(label, value, description, icon, accent, background):

    html = f"""
    <div class="kpi-card"
         style="--accent:{accent}; --accent-bg:{background};">

        <div class="kpi-top">
            <div class="kpi-icon">{icon}</div>
            <div class="kpi-label">{label}</div>
        </div>

        <div class="kpi-value">{value}</div>

        <div class="kpi-description">{description}</div>

    </div>
    """

    st.html(html)
