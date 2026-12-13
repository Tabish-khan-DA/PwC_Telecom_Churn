import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from queries.services import get_retained_service_records
from components.charts import section_heading
from components.kpi_cards import kpi_card


SERVICE_COLUMNS = {
    "PhoneService": "Phone Service",
    "MultipleLines": "Multiple Lines",
    "InternetService": "Internet Service",
    "OnlineSecurity": "Online Security",
    "OnlineBackup": "Online Backup",
    "DeviceProtection": "Device Protection",
    "TechSupport": "Tech Support",
    "StreamingTV": "Streaming TV",
    "StreamingMovies": "Streaming Movies",
}

INTERNET_ADD_ONS = [
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]

SERVICE_COLORS = [
    "#6586D8",
    "#A58AE4",
    "#42A783",
    "#E8A06C",
    "#5B9BBF",
    "#C47D9B",
    "#8A9BC7",
    "#70A99A",
    "#D29A62",
]


def display_panel_chart(title, caption, fig, height=370):
    with st.container(border=True):
        section_heading(title, caption)
        fig.update_layout(
            height=height,
            margin=dict(l=15, r=25, t=20, b=45),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#77788D", size=11),
        )
        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False},
        )


def render_services():
    section_heading(
        "Service Analysis",
        "A detailed view of service adoption, customer service bundles and subscription patterns among retained customers only.",
    )

    # -----------------------------------------------------
    # LOAD RETAINED CUSTOMERS AND BUILD SERVICE FLAGS
    # -----------------------------------------------------

    service_data = get_retained_service_records().copy()
    total_retained = len(service_data)

    if total_retained == 0:
        st.warning("No retained customer records were returned.")
        return

    # A service is counted only when its value indicates an active subscription.
    service_flags = pd.DataFrame(index=service_data.index)
    service_flags["Phone Service"] = service_data["PhoneService"].eq("Yes")
    service_flags["Multiple Lines"] = service_data["MultipleLines"].eq("Yes")
    service_flags["Internet Service"] = service_data["InternetService"].isin(["DSL", "Fiber optic"])

    for column in INTERNET_ADD_ONS:
        service_flags[SERVICE_COLUMNS[column]] = service_data[column].eq("Yes")

    service_order = list(SERVICE_COLUMNS.values())
    service_flags = service_flags[service_order]
    active_service_count = service_flags.sum(axis=1)

    # -----------------------------------------------------
    # EXECUTIVE SERVICE SNAPSHOT
    # -----------------------------------------------------

    adoption_counts = service_flags.sum().sort_values(ascending=False)
    adoption_pct = (adoption_counts / total_retained * 100).round(2)

    most_popular_service = str(adoption_counts.idxmax())
    average_services = float(active_service_count.mean())
    customers_with_internet = int(service_data["InternetService"].isin(["DSL", "Fiber optic"]).sum())
    customers_with_phone = int(service_data["PhoneService"].eq("Yes").sum())

    st.markdown("### Service Portfolio Snapshot")
    kpi_columns = st.columns(4)

    kpi_definitions = [
        (
            "Retained Customers",
            f"{total_retained:,}",
            "Customer base included in this page",
            "♙",
            "#6586D8",
            "#EAF0FF",
        ),
        (
            "Average Services per Customer",
            f"{average_services:.2f}",
            "Average number of active services",
            "▦",
            "#A58AE4",
            "#F1ECFF",
        ),
        (
            "Most Subscribed Service",
            most_popular_service,
            f"{int(adoption_counts.max()):,} customers · {adoption_pct[most_popular_service]:.1f}%",
            "★",
            "#42A783",
            "#E8F6F0",
        ),
        (
            "Customers with Internet",
            f"{customers_with_internet:,}",
            f"{customers_with_internet / total_retained * 100:.1f}% of retained customers",
            "⌁",
            "#E8A06C",
            "#FFF1E7",
        ),
    ]

    for column, definition in zip(kpi_columns, kpi_definitions):
        with column:
            kpi_card(*definition)

    st.caption(
        f"Phone service: {customers_with_phone:,} customers "
        f"({customers_with_phone / total_retained * 100:.1f}% of retained customers). "
        "All percentages on this page use retained customers as the denominator unless stated otherwise."
    )

    st.markdown("###")

    # -----------------------------------------------------
    # SERVICE ADOPTION
    # -----------------------------------------------------

    adoption_df = pd.DataFrame({
        "Service": adoption_counts.index,
        "Customers": adoption_counts.values,
        "Retained customer share (%)": adoption_pct.loc[adoption_counts.index].values,
    })

    adoption_chart = px.bar(
        adoption_df,
        x="Customers",
        y="Service",
        orientation="h",
        text="Customers",
        custom_data=["Retained customer share (%)"],
        color="Service",
        color_discrete_sequence=SERVICE_COLORS,
        category_orders={"Service": service_order},
    )
    adoption_chart.update_traces(
        texttemplate="%{x:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Service: %{y}<br>"
            "Subscribed retained customers: %{x:,}<br>"
            "Share of all retained customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    adoption_chart.update_layout(
        showlegend=False,
        xaxis_title="Retained customers subscribed",
        yaxis_title=None,
        xaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
        yaxis=dict(showgrid=False, autorange="reversed"),
    )
    display_panel_chart(
        "Service Adoption Across Retained Customers",
        "How many retained customers subscribe to each of the nine services? Bars show customer counts; hover for the percentage of all retained customers.",
        adoption_chart,
        height=440,
    )

    # -----------------------------------------------------
    # NUMBER OF SERVICES PER CUSTOMER
    # -----------------------------------------------------

    service_count_df = (
        active_service_count.value_counts()
        .reindex(range(len(service_order) + 1), fill_value=0)
        .rename_axis("Number of active services")
        .reset_index(name="Customers")
    )
    service_count_df["Customer share (%)"] = (
        service_count_df["Customers"] / total_retained * 100
    ).round(2)

    service_count_chart = px.bar(
        service_count_df,
        x="Number of active services",
        y="Customers",
        text="Customers",
        custom_data=["Customer share (%)"],
        color_discrete_sequence=["#6586D8"],
    )
    service_count_chart.update_traces(
        texttemplate="%{y:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Active services per customer: %{x}<br>"
            "Retained customers: %{y:,}<br>"
            "Share of retained customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    service_count_chart.update_layout(
        xaxis=dict(dtick=1, title="Number of active services", showgrid=False),
        yaxis=dict(title="Retained customers", tickformat=",.0f", showgrid=True, zeroline=False),
    )
    display_panel_chart(
        "How Many Services Does Each Customer Have?",
        "Distribution of retained customers by the number of active services they subscribe to.",
        service_count_chart,
        height=370,
    )

    # -----------------------------------------------------
    # MOST COMMON SERVICE COMBINATIONS
    # -----------------------------------------------------

    combination_labels = service_flags.apply(
        lambda row: " + ".join(row.index[row.values].tolist()) if row.any() else "No listed services",
        axis=1,
    )
    combination_df = (
        combination_labels.value_counts()
        .head(12)
        .rename_axis("Service combination")
        .reset_index(name="Customers")
    )
    combination_df["Customer share (%)"] = (
        combination_df["Customers"] / total_retained * 100
    ).round(2)

    combination_chart = px.bar(
        combination_df.sort_values("Customers"),
        x="Customers",
        y="Service combination",
        orientation="h",
        text="Customers",
        custom_data=["Customer share (%)"],
        color_discrete_sequence=["#42A783"],
    )
    combination_chart.update_traces(
        texttemplate="%{x:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Combination: %{y}<br>"
            "Retained customers: %{x:,}<br>"
            "Share of retained customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    combination_chart.update_layout(
        xaxis=dict(title="Retained customers", tickformat=",.0f", showgrid=True, zeroline=False),
        yaxis=dict(title=None, showgrid=False),
    )
    display_panel_chart(
        "Most Common Service Combinations",
        "The 12 most common exact combinations of active services among retained customers. Each customer is assigned to one combination.",
        combination_chart,
        height=520,
    )

    # -----------------------------------------------------
    # INTERNET SERVICE MIX
    # -----------------------------------------------------

    internet_df = (
        service_data["InternetService"]
        .value_counts(dropna=False)
        .rename_axis("Internet service type")
        .reset_index(name="Customers")
    )
    internet_df["Customer share (%)"] = (
        internet_df["Customers"] / total_retained * 100
    ).round(2)

    internet_chart = px.bar(
        internet_df,
        x="Internet service type",
        y="Customers",
        color="Internet service type",
        text="Customers",
        custom_data=["Customer share (%)"],
        color_discrete_map={
            "DSL": "#6586D8",
            "Fiber optic": "#A58AE4",
            "No": "#E8A06C",
        },
    )
    internet_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Internet service: %{x}<br>"
            "Retained customers: %{y:,}<br>"
            "Share of all retained customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    internet_chart.update_layout(
        showlegend=False,
        xaxis_title="Internet service type",
        yaxis_title="Retained customers",
        yaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
    )

    # Internet add-on adoption by internet type, using each internet group as denominator.
    internet_customers = service_data[
        service_data["InternetService"].isin(["DSL", "Fiber optic"])
    ].copy()
    addon_rows = []
    for internet_type in ["DSL", "Fiber optic"]:
        group = internet_customers[internet_customers["InternetService"] == internet_type]
        denominator = len(group)
        for column in INTERNET_ADD_ONS:
            count = int(group[column].eq("Yes").sum())
            addon_rows.append({
                "Internet type": internet_type,
                "Service": SERVICE_COLUMNS[column],
                "Customers": count,
                "Within internet type (%)": round(100 * count / denominator, 2) if denominator else 0,
            })
    addon_df = pd.DataFrame(addon_rows)

    addon_chart = px.bar(
        addon_df,
        x="Within internet type (%)",
        y="Service",
        color="Internet type",
        orientation="h",
        barmode="group",
        custom_data=["Customers"],
        category_orders={"Service": [SERVICE_COLUMNS[c] for c in INTERNET_ADD_ONS]},
        color_discrete_map={"DSL": "#6586D8", "Fiber optic": "#A58AE4"},
    )
    addon_chart.update_traces(
        hovertemplate=(
            "Service: %{y}<br>"
            "Internet type: %{fullData.name}<br>"
            "Adoption within this internet type: %{x:.2f}%<br>"
            "Subscribed customers: %{customdata[0]:,}"
            "<extra></extra>"
        )
    )
    addon_chart.update_layout(
        xaxis=dict(title="Share of customers within internet type (%)", ticksuffix="%", showgrid=True, zeroline=False),
        yaxis=dict(title=None, showgrid=False),
    )

    left, right = st.columns(2)
    with left:
        display_panel_chart(
            "Internet Service Mix",
            "Retained customers by DSL, Fiber optic and no internet service. Percentages use all retained customers.",
            internet_chart,
            height=370,
        )
    with right:
        display_panel_chart(
            "Internet Add-on Adoption: DSL vs Fiber",
            "Compare security, backup, protection, support and streaming adoption. The percentage denominator is customers within each internet type.",
            addon_chart,
            height=430,
        )

    # -----------------------------------------------------
    # PHONE SERVICE AND MULTIPLE LINES
    # -----------------------------------------------------

    phone_df = pd.DataFrame([
        {
            "Phone category": "Phone service",
            "Status": "Yes" if value == "Yes" else "No",
            "Customers": int((service_data["PhoneService"] == value).sum()),
        }
        for value in ["Yes", "No"]
    ])
    multiple_lines_df = (
        service_data["MultipleLines"]
        .value_counts(dropna=False)
        .rename_axis("Multiple lines status")
        .reset_index(name="Customers")
    )
    multiple_lines_df["Customer share (%)"] = (
        multiple_lines_df["Customers"] / total_retained * 100
    ).round(2)

    phone_chart = px.bar(
        multiple_lines_df,
        x="Multiple lines status",
        y="Customers",
        color="Multiple lines status",
        text="Customers",
        custom_data=["Customer share (%)"],
        color_discrete_sequence=["#6586D8", "#A58AE4", "#E8A06C"],
    )
    phone_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "Multiple lines: %{x}<br>"
            "Retained customers: %{y:,}<br>"
            "Share of all retained customers: %{customdata[0]:.2f}%"
            "<extra></extra>"
        ),
    )
    phone_chart.update_layout(
        showlegend=False,
        xaxis_title="Multiple lines status",
        yaxis_title="Retained customers",
        yaxis=dict(tickformat=",.0f", showgrid=True, zeroline=False),
    )
    display_panel_chart(
        "Multiple Lines Breakdown",
        "Shows customers with multiple lines, one line, and customers without phone service. 'No phone service' is not counted as a subscribed multiple-line service.",
        phone_chart,
        height=350,
    )

    # -----------------------------------------------------
    # SERVICE PAIR CO-OCCURRENCE
    # -----------------------------------------------------

    pair_counts = service_flags.astype(int).T.dot(service_flags.astype(int))
    pair_pct = pair_counts / total_retained * 100

    pair_chart = go.Figure(
        data=go.Heatmap(
            z=pair_pct.values,
            x=pair_pct.columns.tolist(),
            y=pair_pct.index.tolist(),
            colorscale=[
                [0, "#F3F4FA"],
                [0.5, "#A58AE4"],
                [1, "#42A783"],
            ],
            customdata=pair_counts.values,
            colorbar=dict(title="Retained<br>customers (%)"),
            hovertemplate=(
                "%{y} + %{x}<br>"
                "Customers subscribing to both: %{customdata:,}<br>"
                "Share of all retained customers: %{z:.2f}%"
                "<extra></extra>"
            ),
        )
    )
    pair_chart.update_layout(
        xaxis=dict(title=None, tickangle=-35, side="bottom"),
        yaxis=dict(title=None, autorange="reversed"),
    )
    display_panel_chart(
        "Which Services Are Used Together?",
        "Each cell shows the percentage of all retained customers who subscribe to both services. The diagonal shows adoption of each service on its own.",
        pair_chart,
        height=560,
    )

    # -----------------------------------------------------
    # DETAILED TABLES
    # -----------------------------------------------------

    with st.expander("Detailed service adoption data"):
        st.dataframe(adoption_df, width="stretch", hide_index=True)

    with st.expander("Service count distribution"):
        st.dataframe(service_count_df, width="stretch", hide_index=True)

    with st.expander("Top service combinations"):
        st.dataframe(combination_df, width="stretch", hide_index=True)

    with st.expander("Internet add-on adoption by internet type"):
        st.dataframe(addon_df, width="stretch", hide_index=True)

    with st.expander("Service pair counts and percentages"):
        st.dataframe(pair_counts, width="stretch")
        st.dataframe(pair_pct.round(2), width="stretch")

    st.info(
        "Scope: all calculations on this page use retained customers only (Churn = 'No'). "
        "Internet Service is counted as subscribed for DSL or Fiber optic. "
        "Add-on services are counted only when their value is 'Yes'. "
        "No churn rates, churn comparisons or churn explanations are calculated here."
    )
