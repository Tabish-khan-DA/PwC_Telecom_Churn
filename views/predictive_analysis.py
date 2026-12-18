import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from catboost import CatBoostClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score,
    confusion_matrix, f1_score, precision_recall_curve, precision_score,
    recall_score, roc_auc_score, roc_curve,
)
from sklearn.model_selection import train_test_split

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
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "Churn"
SEED = 42
TEST_SIZE = 0.25
DEFAULT_THRESHOLD = 0.50

# Best configuration selected by Notebook 04 RandomizedSearchCV.
CATBOOST_PARAMS = {
    "iterations": 450, "depth": 4, "learning_rate": 0.05,
    "l2_leaf_reg": 7, "loss_function": "Logloss", "eval_metric": "AUC",
    "random_seed": SEED, "verbose": False,
    "allow_writing_files": False, "thread_count": 4,
}

# Recorded five-fold CV means from Notebook 04, using training data only.
CV_RESULTS = pd.DataFrame([
    ["CatBoost", 0.8031, 0.7093, 0.6713, 0.5092, 0.5784, 0.8468, 0.6739],
    ["XGBoost", 0.7993, 0.7094, 0.6539, 0.5178, 0.5778, 0.8431, 0.6682],
    ["Logistic Regression", 0.8040, 0.7197, 0.6608, 0.5399, 0.5936, 0.8428, 0.6592],
    ["Dummy baseline", 0.7346, 0.5000, 0.0000, 0.0000, 0.0000, 0.5000, 0.2654],
], columns=[
    "Model", "Accuracy", "Balanced accuracy", "Precision",
    "Recall", "F1", "ROC-AUC", "Average precision",
])


@st.cache_data(show_spinner=False)
def _load_model_data():
    data = get_statistical_records().copy()
    data = data[data[TARGET].isin(["Yes", "No"])].copy()
    for column in data.select_dtypes(include=["object", "string"]).columns:
        data[column] = data[column].map(
            lambda value: value.strip() if isinstance(value, str) else value
        )
    for column in NUMERIC_FEATURES:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    for column in CATEGORICAL_FEATURES:
        data[column] = (
            data[column].astype("string").str.strip()
            .replace("", pd.NA).fillna("[Missing]").astype(str)
        )
    data[TARGET] = data[TARGET].map({"No": 0, "Yes": 1}).astype(int)
    return data[FEATURES + [TARGET]]


@st.cache_resource(show_spinner=False)
def _fit_model_bundle(data):
    X = data[FEATURES].copy()
    y = data[TARGET].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=SEED, stratify=y
    )
    model = CatBoostClassifier(**CATBOOST_PARAMS)
    model.fit(X_train, y_train, cat_features=CATEGORICAL_FEATURES)
    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= DEFAULT_THRESHOLD).astype(int)
    metrics = {
        "Accuracy": accuracy_score(y_test, predictions),
        "Balanced accuracy": balanced_accuracy_score(y_test, predictions),
        "Precision": precision_score(y_test, predictions, zero_division=0),
        "Recall": recall_score(y_test, predictions, zero_division=0),
        "F1-score": f1_score(y_test, predictions, zero_division=0),
        "ROC-AUC": roc_auc_score(y_test, probabilities),
        "Average precision": average_precision_score(y_test, probabilities),
    }
    matrix = confusion_matrix(y_test, predictions, labels=[0, 1])
    perm = permutation_importance(
        model, X_test, y_test, scoring="average_precision",
        n_repeats=10, random_state=SEED, n_jobs=1,
    )
    importance = pd.DataFrame({
        "Feature": FEATURES,
        "Importance mean": perm.importances_mean,
        "Importance std": perm.importances_std,
    }).sort_values("Importance mean", ascending=False)
    return {
        "model": model, "X_train": X_train, "X_test": X_test,
        "y_train": y_train, "y_test": y_test,
        "probabilities": probabilities, "metrics": metrics,
        "matrix": matrix, "importance": importance,
    }


def _plot(fig, height=380):
    fig.update_layout(
        height=height, margin=dict(l=15, r=25, t=35, b=45),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=11),
        legend=dict(orientation="h", y=1.08, x=0),
    )
    st.plotly_chart(fig, width="stretch")


def _show_kpis(cards):
    columns = st.columns(len(cards))
    for column, card in zip(columns, cards):
        with column:
            kpi_card(*card)


def render_predictive_analysis():
    section_heading(
        "Customer Churn Prediction",
        "The tuned CatBoost classifier from Notebook 04, evaluated with the same stratified hold-out design and feature set.",
    )
    try:
        data = _load_model_data()
        if data.empty or data[TARGET].nunique() != 2:
            st.error("The customer table does not contain both churn outcomes. Prediction cannot proceed.")
            return
        with st.spinner("Fitting tuned CatBoost and calculating test-set explanations..."):
            bundle = _fit_model_bundle(data)
    except ImportError:
        st.error("CatBoost is required for this page. Install it in the project environment with: pip install catboost")
        return
    except Exception as error:
        st.error(f"Predictive analysis could not be loaded: {error}")
        st.info("Check the DuckDB customers table and the Notebook 04 feature columns.")
        return

    model = bundle["model"]
    X_test = bundle["X_test"]
    y_test = bundle["y_test"]
    probabilities = bundle["probabilities"]
    metrics = bundle["metrics"]
    importance = bundle["importance"]
    st.caption(
        f"Final model: CatBoost · Training customers: {len(bundle['X_train']):,} · "
        f"Held-out test customers: {len(X_test):,} · Default threshold: 0.50"
    )

    overview_tab, performance_tab, explain_tab, predict_tab, methods_tab = st.tabs([
        "Overview", "Model performance", "Feature importance",
        "Try a prediction", "Methodology",
    ])

    with overview_tab:
        st.markdown("### Held-out test performance")
        _show_kpis([
            ("ROC-AUC", f"{metrics['ROC-AUC']:.3f}", "Ranking / discrimination", "◎", "#4F78D1", "#EAF0FF"),
            ("Average precision", f"{metrics['Average precision']:.3f}", "Precision–recall performance", "⌁", "#A58AE4", "#F0EBFC"),
            ("Churn recall", f"{metrics['Recall']:.1%}", "Share of actual churners identified", "↗", "#DC6B79", "#FCECEF"),
            ("Churn precision", f"{metrics['Precision']:.1%}", "Share of churn alerts that are churners", "✓", "#42A783", "#E7F6EF"),
        ])
        st.markdown("### Cross-validation model comparison")
        st.markdown(
            "CatBoost was selected for tuning because it had the highest mean cross-validated "
            "Average Precision. Logistic Regression remains a useful simpler benchmark: it had "
            "the strongest recall and F1 at the evaluated default threshold. These small score "
            "differences do not establish statistical superiority."
        )
        st.dataframe(
            CV_RESULTS.style.format({
                "Accuracy": "{:.1%}", "Balanced accuracy": "{:.1%}",
                "Precision": "{:.1%}", "Recall": "{:.1%}", "F1": "{:.1%}",
                "ROC-AUC": "{:.3f}", "Average precision": "{:.3f}",
            }),
            hide_index=True, width="stretch",
        )
        st.caption("Notebook 04 results: five-fold stratified cross-validation on the training partition.")
        tn, fp, fn, tp = bundle["matrix"].ravel()
        left, right = st.columns(2)
        with left:
            st.metric("Churners correctly identified", f"{tp:,}")
            st.metric("Actual churners missed", f"{fn:,}")
        with right:
            st.metric("Customers flagged for churn", f"{tp + fp:,}")
            st.metric("Flagged customers who churned", f"{metrics['Precision']:.1%}")
        st.info(
            "The source is a customer-level snapshot. It classifies the recorded churn outcome; "
            "the data does not establish that every predictor was measured before churn. This is "
            "not yet a validated early-warning forecast."
        )

    with performance_tab:
        st.markdown("### Held-out test metrics")
        metric_df = pd.DataFrame(
            [{"Metric": name, "Test score": score} for name, score in metrics.items()]
        )
        st.dataframe(
            metric_df.style.format({"Test score": "{:.3f}"}),
            hide_index=True, width="stretch",
        )
        left, right = st.columns(2)
        with left:
            fpr, tpr, _ = roc_curve(y_test, probabilities)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=fpr, y=tpr, mode="lines",
                name=f"CatBoost (AUC = {metrics['ROC-AUC']:.2f})",
                line=dict(color="#4F78D1", width=3),
            ))
            fig.add_trace(go.Scatter(
                x=[0, 1], y=[0, 1], mode="lines",
                name="No-skill reference", line=dict(color="#E58B45", dash="dash"),
            ))
            fig.update_layout(
                title="ROC curve — held-out test set",
                xaxis_title="False positive rate", yaxis_title="True positive rate",
                xaxis=dict(range=[0, 1]), yaxis=dict(range=[0, 1]),
            )
            _plot(fig)
        with right:
            pr_precision, pr_recall, _ = precision_recall_curve(y_test, probabilities)
            prevalence = float(y_test.mean())
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=pr_recall, y=pr_precision, mode="lines",
                name=f"CatBoost (AP = {metrics['Average precision']:.2f})",
                line=dict(color="#4F78D1", width=3),
            ))
            fig.add_hline(
                y=prevalence, line_dash="dash", line_color="#E58B45",
                annotation_text=f"Churn prevalence = {prevalence:.2f}",
            )
            fig.update_layout(
                title="Precision–recall curve — held-out test set",
                xaxis_title="Recall", yaxis_title="Precision",
                xaxis=dict(range=[0, 1]), yaxis=dict(range=[0, 1]),
            )
            _plot(fig)

        st.markdown("### Decision threshold and confusion matrix")
        threshold = st.slider(
            "Churn alert threshold", 0.10, 0.90, DEFAULT_THRESHOLD, 0.05,
            help="A customer is flagged when predicted churn probability is at least this value.",
            key="predictive_alert_threshold",
        )
        predicted = (probabilities >= threshold).astype(int)
        matrix = confusion_matrix(y_test, predicted, labels=[0, 1])
        tn, fp, fn, tp = matrix.ravel()
        p = precision_score(y_test, predicted, zero_division=0)
        r = recall_score(y_test, predicted, zero_division=0)
        f1 = f1_score(y_test, predicted, zero_division=0)
        fig = go.Figure(go.Heatmap(
            z=matrix, x=["Predicted retained", "Predicted churned"],
            y=["Actual retained", "Actual churned"], text=matrix,
            texttemplate="%{text:,}", colorscale="Blues", showscale=False,
            hovertemplate="%{y}<br>%{x}<br>Customers: %{z:,}<extra></extra>",
        ))
        fig.update_layout(
            title=f"Confusion matrix — threshold {threshold:.2f}",
            xaxis_title="Predicted label", yaxis_title="True label", height=390,
        )
        _plot(fig, 390)
        _show_kpis([
            ("Precision", f"{p:.1%}", "Flagged customers who churn", "✓", "#42A783", "#E7F6EF"),
            ("Recall", f"{r:.1%}", "Actual churners identified", "↗", "#DC6B79", "#FCECEF"),
            ("F1-score", f"{f1:.3f}", "Precision–recall balance", "◎", "#4F78D1", "#EAF0FF"),
            ("Customers flagged", f"{tp + fp:,}", "Retention team alert volume", "♙", "#A58AE4", "#F0EBFC"),
        ])
        st.markdown(
            f"**True negatives:** {tn:,} · **False positives:** {fp:,} · "
            f"**False negatives:** {fn:,} · **True positives:** {tp:,}"
        )
        st.caption("The slider changes class predictions, not predicted probabilities or ROC/PR curves.")

    with explain_tab:
        st.markdown("### Which features matter to CatBoost?")
        st.caption(
            "Permutation importance measures the decrease in test Average Precision when a "
            "feature is shuffled. It describes model reliance, not causation."
        )
        plot_df = importance.sort_values("Importance mean", ascending=True)
        fig = go.Figure(go.Bar(
            x=plot_df["Importance mean"], y=plot_df["Feature"], orientation="h",
            error_x=dict(type="data", array=plot_df["Importance std"], visible=True),
            marker_color="#6586D8",
            hovertemplate="%{y}<br>Mean importance: %{x:.4f}<extra></extra>",
        ))
        fig.add_vline(x=0, line_color="#7C7C8A", line_width=1)
        fig.update_layout(
            title="Permutation feature importance",
            xaxis_title="Decrease in Average Precision after shuffling",
            yaxis_title=None, height=650,
        )
        _plot(fig, 650)
        st.dataframe(
            importance.style.format({
                "Importance mean": "{:.4f}", "Importance std": "{:.4f}",
            }),
            hide_index=True, width="stretch",
        )
        st.markdown(
            "**Main finding:** tenure and Contract are the two leading predictors. TechSupport, "
            "MonthlyCharges and OnlineSecurity provide additional predictive information. "
            "Importance does not tell us whether a feature increases or decreases churn probability."
        )

    with predict_tab:
        st.markdown("### Explore a customer profile")
        st.caption(
            "Enter a hypothetical profile to see the fitted model's estimated probability of the "
            "recorded churn outcome. This is an educational demonstration, not a live operational decision."
        )
        defaults = {
            "gender": "Male", "SeniorCitizen": "0", "Partner": "No",
            "Dependents": "No", "PhoneService": "Yes", "MultipleLines": "No",
            "InternetService": "Fiber optic", "OnlineSecurity": "No",
            "OnlineBackup": "No", "DeviceProtection": "No", "TechSupport": "No",
            "StreamingTV": "No", "StreamingMovies": "No",
            "Contract": "Month-to-month", "PaperlessBilling": "Yes",
            "PaymentMethod": "Electronic check",
        }
        options_by_feature = {
            column: sorted(data[column].dropna().astype(str).unique().tolist())
            for column in CATEGORICAL_FEATURES
        }
        with st.form("churn_customer_profile"):
            left, right = st.columns(2)
            profile = {}
            with left:
                tenure = st.slider("Tenure (months)", 0, 72, 6)
                monthly_charges = st.number_input(
                    "Monthly charges", min_value=0.0, max_value=200.0,
                    value=80.0, step=1.0,
                )
                for column in CATEGORICAL_FEATURES[:8]:
                    options = options_by_feature[column]
                    default = defaults[column] if defaults[column] in options else options[0]
                    profile[column] = st.selectbox(
                        column, options, index=options.index(default), key=f"profile_{column}"
                    )
            with right:
                for column in CATEGORICAL_FEATURES[8:]:
                    options = options_by_feature[column]
                    default = defaults[column] if defaults[column] in options else options[0]
                    profile[column] = st.selectbox(
                        column, options, index=options.index(default), key=f"profile_{column}"
                    )
            submitted = st.form_submit_button("Estimate churn probability", type="primary")
        if submitted:
            customer = pd.DataFrame([{
                "tenure": tenure, "MonthlyCharges": monthly_charges, **profile,
            }], columns=FEATURES)
            probability = float(model.predict_proba(customer)[0, 1])
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Estimated churn probability", f"{probability:.1%}")
            with col2:
                st.metric(
                    "Predicted class at 0.50",
                    "Churn" if probability >= DEFAULT_THRESHOLD else "Retained",
                )
            st.progress(probability)
            st.caption("A model-estimated probability is not a guarantee or a causal explanation.")

    with methods_tab:
        st.markdown("### Model configuration")
        config = pd.DataFrame([
            ["Selected model", "CatBoost Classifier"],
            ["Iterations", CATBOOST_PARAMS["iterations"]],
            ["Tree depth", CATBOOST_PARAMS["depth"]],
            ["Learning rate", CATBOOST_PARAMS["learning_rate"]],
            ["L2 leaf regularisation", CATBOOST_PARAMS["l2_leaf_reg"]],
            ["Target mapping", "Churn: No = 0, Yes = 1"],
            ["Train/test split", "75% / 25%, stratified"],
            ["Random seed", SEED],
            ["Cross-validation", "5-fold stratified on training data"],
            ["Tuning objective", "RandomizedSearchCV; Average Precision"],
        ], columns=["Setting", "Value"])
        st.dataframe(config, hide_index=True, width="stretch")
        st.markdown("### Feature design and safeguards")
        st.markdown(
            "- **Numerical inputs:** tenure and MonthlyCharges.\n"
            "- **Categorical inputs:** demographics, phone/internet services, add-ons, contract, billing and payment method.\n"
            "- **Excluded:** customerID (identifier), TotalCharges (cumulative and overlapping with tenure/MonthlyCharges), and support-ticket counts (timing not verified).\n"
            "- **Missing categories:** represented as [Missing]; CatBoost receives categorical columns directly.\n"
            "- **Evaluation:** the stratified test partition is held out from model comparison and hyperparameter tuning.\n"
            "- **Threshold:** 0.50 is the notebook's initial evaluation threshold, not a business-optimised threshold."
        )
        st.markdown("### Interpretation and limitations")
        st.warning(
            "The dataset is a customer-level snapshot and does not establish when every predictor "
            "was measured relative to churn. The model classifies recorded churn status; it has not "
            "yet been validated as a future early-warning system using time-based data."
        )
        st.caption(
            "Feature importance and predicted probabilities describe patterns learned by this model. "
            "They do not establish causation or prove that a retention intervention will prevent churn."
        )
