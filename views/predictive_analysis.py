import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix, roc_curve, precision_recall_curve
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from queries.statistical_analysis import get_statistical_records
from components.charts import section_heading
from components.kpi_cards import kpi_card

NUMERIC_FEATURES = ["tenure", "MonthlyCharges"]
CATEGORICAL_FEATURES = [
    "gender", "SeniorCitizen", "Partner", "Dependents", "PhoneService",
    "MultipleLines", "InternetService", "OnlineSecurity", "OnlineBackup",
    "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies",
    "Contract", "PaperlessBilling", "PaymentMethod",
]
TARGET = "Churn"


@st.cache_data(show_spinner=False)
def _load_model_data():
    data = get_statistical_records().copy()
    data = data[data[TARGET].isin(["Yes", "No"])].copy()
    data[TARGET] = data[TARGET].map({"No": 0, "Yes": 1})
    for col in NUMERIC_FEATURES:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    # Ticket counts are excluded until their timestamps are verified.
    # TotalCharges is excluded from the primary model because it overlaps
    # strongly with tenure and MonthlyCharges.
    return data[NUMERIC_FEATURES + CATEGORICAL_FEATURES + [TARGET]]


def _build_pipeline():
    numeric = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    prep = ColumnTransformer([
        ("numeric", numeric, NUMERIC_FEATURES),
        ("categorical", categorical, CATEGORICAL_FEATURES),
    ])
    return Pipeline([
        ("preprocess", prep),
        ("model", LogisticRegression(max_iter=2000, solver="lbfgs")),
    ])


def render_predictive_analysis():
    section_heading(
        "Customer Churn Prediction",
        "A logistic-regression baseline trained on a stratified training sample and evaluated on customers held out from training.",
    )
    data = _load_model_data().dropna(subset=[TARGET]).copy()
    if data.empty or data[TARGET].nunique() != 2:
        st.error("The customer data does not contain both churn outcomes. Prediction cannot proceed.")
        return

    X = data.drop(columns=[TARGET])
    y = data[TARGET].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )
    model = _build_pipeline()
    with st.spinner("Training and evaluating the logistic-regression baseline..."):
        model.fit(X_train, y_train)
        probabilities = model.predict_proba(X_test)[:, 1]

    threshold = st.slider(
        "Churn alert threshold", min_value=0.10, max_value=0.90,
        value=0.50, step=0.05,
        help="A customer is flagged when predicted churn probability is at least this value.",
    )
    predictions = (probabilities >= threshold).astype(int)
    accuracy = accuracy_score(y_test, predictions)
    precision = precision_score(y_test, predictions, zero_division=0)
    recall = recall_score(y_test, predictions, zero_division=0)
    f1 = f1_score(y_test, predictions, zero_division=0)
    auc = roc_auc_score(y_test, probabilities)
    pr_auc = average_precision_score(y_test, probabilities)

    cards = [
        ("ROC-AUC", f"{auc:.3f}", "Ranking / discrimination", "◎", "#4F78D1", "#EAF0FF"),
        ("PR-AUC", f"{pr_auc:.3f}", "Precision-recall performance", "⌁", "#A58AE4", "#F0EBFC"),
        ("Recall", f"{recall:.1%}", "Churners correctly flagged", "↗", "#DC6B79", "#FCECEF"),
        ("Precision", f"{precision:.1%}", "Alerts that are churners", "✓", "#42A783", "#E7F6EF"),
    ]
    columns = st.columns(4)
    for column, card in zip(columns, cards):
        with column:
            kpi_card(*card)

    st.caption(
        f"Training customers: {len(X_train):,} · Test customers: {len(X_test):,} · "
        f"Threshold: {threshold:.2f} · Accuracy: {accuracy:.1%} · F1: {f1:.3f}"
    )

    metrics_tab, threshold_tab, method_tab = st.tabs([
        "Model performance", "Threshold & confusion matrix", "Model design & limitations"
    ])
    with metrics_tab:
        section_heading("How well does the model separate the groups?", "ROC-AUC and PR-AUC use predicted probabilities, not the selected alert threshold.")
        fpr, tpr, _ = roc_curve(y_test, probabilities)
        roc_fig = go.Figure()
        roc_fig.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines", name=f"Logistic regression (AUC {auc:.3f})"))
        roc_fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="No-skill reference", line=dict(dash="dash")))
        roc_fig.update_layout(xaxis_title="False positive rate", yaxis_title="True positive rate", height=380)
        st.plotly_chart(roc_fig, width="stretch")
        precision_curve, recall_curve, _ = precision_recall_curve(y_test, probabilities)
        pr_fig = go.Figure(go.Scatter(x=recall_curve, y=precision_curve, mode="lines", name=f"PR curve (AP {pr_auc:.3f})"))
        pr_fig.update_layout(xaxis_title="Recall", yaxis_title="Precision", height=380)
        st.plotly_chart(pr_fig, width="stretch")
        st.info("Compare these results with a simple baseline. A high score does not prove equal performance on future customers.")

    with threshold_tab:
        section_heading("What happens when the alert threshold changes?", "Lower thresholds usually catch more churners but can create more false alarms.")
        matrix = confusion_matrix(y_test, predictions, labels=[0, 1])
        cm = pd.DataFrame(matrix, index=["Actual retained", "Actual churned"], columns=["Predicted retained", "Predicted churned"])
        st.dataframe(cm, width="stretch")
        st.markdown(
            f"- **True churners flagged:** {matrix[1,1]:,}\n"
            f"- **Churners missed:** {matrix[1,0]:,}\n"
            f"- **Retained customers incorrectly flagged:** {matrix[0,1]:,}\n"
            f"- **Precision:** {precision:.1%} · **Recall:** {recall:.1%} · **F1:** {f1:.3f}"
        )

    with method_tab:
        section_heading("What went into this model?", "Preprocessing is fitted inside the training pipeline, so test data does not influence imputation, scaling or category encoding.")
        st.markdown(
            """
            **Model:** logistic regression.

            **Target:** Churn (Yes = 1, No = 0).

            **Inputs:** tenure, MonthlyCharges, demographics, phone/internet services, add-ons, contract, billing and payment method.

            **Validation:** stratified 75% training / 25% held-out test split with a fixed random seed.

            **Leakage safeguards:** customer ID is excluded; preprocessing is fitted only on training data; support-ticket counts are excluded until their timestamps are verified; cumulative TotalCharges is excluded from the primary model because it overlaps strongly with tenure and monthly charges.

            **Limitations:** this is a single hold-out baseline, not time-based validation. The dataset is a customer snapshot, so it does not prove features were available before a real future churn event. The threshold is illustrative and should be selected using business costs. No causal conclusions should be drawn.
            """
        )
