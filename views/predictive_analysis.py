import json

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from catboost import CatBoostClassifier
from sklearn.metrics import (
    confusion_matrix, f1_score, precision_recall_curve, precision_score,
    recall_score, roc_curve,
)

from src.paths import CATBOOST_METADATA_FILE, CATBOOST_MODEL_FILE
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
DEFAULT_THRESHOLD = 0.50  # Fallback only; the exported manifest is authoritative.


@st.cache_resource(show_spinner=False)
def _load_model_bundle(model_mtime_ns=None, metadata_mtime_ns=None):
    """Load the notebook-trained CatBoost artifact and its evaluation manifest."""
    if not CATBOOST_MODEL_FILE.exists() or not CATBOOST_METADATA_FILE.exists():
        raise FileNotFoundError(
            "The trained CatBoost artifacts are missing. Run Notebook 04 from "
            "top to bottom and execute its final model-export cell. Expected files: "
            f"{CATBOOST_MODEL_FILE} and {CATBOOST_METADATA_FILE}"
        )

    metadata = json.loads(CATBOOST_METADATA_FILE.read_text(encoding="utf-8"))
    if metadata.get("artifact_format") != "CatBoost native CBM":
        raise ValueError("The model metadata does not describe a native CatBoost CBM artifact.")
    if metadata.get("features") != FEATURES:
        raise ValueError(
            "The saved model feature schema does not match the Streamlit inference schema. "
            "Re-export the model from the current Notebook 04."
        )
    if metadata.get("categorical_features") != CATEGORICAL_FEATURES:
        raise ValueError("The saved categorical feature schema does not match this app.")

    actual = np.asarray(metadata.get("test_actual", []), dtype=int)
    probabilities = np.asarray(metadata.get("test_probabilities", []), dtype=float)
    if len(actual) == 0 or len(actual) != len(probabilities):
        raise ValueError("The saved held-out test labels and probabilities are missing or inconsistent.")

    model = CatBoostClassifier()
    model.load_model(str(CATBOOST_MODEL_FILE))

    metric_source = metadata.get("test_metrics", {})
    metrics = {
        "Accuracy": float(metric_source["Accuracy"]),
        "Balanced accuracy": float(metric_source["Balanced accuracy"]),
        "Precision": float(metric_source["Precision"]),
        "Recall": float(metric_source["Recall"]),
        "F1-score": float(metric_source["F1-score"]),
        "ROC-AUC": float(metric_source["ROC-AUC"]),
        "Average precision": float(metric_source["Average Precision"]),
    }

    cv_source = pd.DataFrame(metadata.get("cross_validation_results", []))
    cv_columns = {
        "accuracy_mean": "Accuracy",
        "balanced_accuracy_mean": "Balanced accuracy",
        "precision_mean": "Precision",
        "recall_mean": "Recall",
        "f1_mean": "F1",
        "roc_auc_mean": "ROC-AUC",
        "average_precision_mean": "Average precision",
        "accuracy_std": "Accuracy SD",
        "balanced_accuracy_std": "Balanced accuracy SD",
        "precision_std": "Precision SD",
        "recall_std": "Recall SD",
        "f1_std": "F1 SD",
        "roc_auc_std": "ROC-AUC SD",
        "average_precision_std": "Average precision SD",
    }
    missing_cv = [column for column in ["Model", *cv_columns] if column not in cv_source.columns]
    if missing_cv:
        raise ValueError(f"The saved cross-validation results are incomplete: {missing_cv}")
    cv_results = cv_source[["Model", *cv_columns]].rename(columns=cv_columns)

    importance = pd.DataFrame(metadata.get("permutation_importance", []))
    required_importance = {"Feature", "Importance mean", "Importance std"}
    if not required_importance.issubset(importance.columns):
        raise ValueError("The saved permutation-importance results are incomplete.")

    return {
        "model": model,
        "metadata": metadata,
        "metrics": metrics,
        "y_test": actual,
        "probabilities": probabilities,
        "matrix": confusion_matrix(actual, probabilities >= float(metadata.get("default_threshold", DEFAULT_THRESHOLD)), labels=[0, 1]),
        "default_threshold": float(metadata.get("default_threshold", DEFAULT_THRESHOLD)),
        "importance": importance.sort_values("Importance mean", ascending=False),
        "cv_results": cv_results,
        "training_rows": int(metadata["training_rows"]),
        "test_rows": int(metadata["test_rows"]),
        "category_options": metadata["category_options"],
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
        "The saved CatBoost model exported by Notebook 04, with its held-out evaluation and feature-importance results loaded from the model manifest.",
    )
    try:
        model_mtime = CATBOOST_MODEL_FILE.stat().st_mtime_ns if CATBOOST_MODEL_FILE.exists() else None
        metadata_mtime = CATBOOST_METADATA_FILE.stat().st_mtime_ns if CATBOOST_METADATA_FILE.exists() else None
        with st.spinner("Loading the saved CatBoost model and validation results..."):
            bundle = _load_model_bundle(model_mtime, metadata_mtime)
    except ImportError:
        st.error("CatBoost is required for this page. Install it in the project environment with: pip install catboost")
        return
    except Exception as error:
        st.error(f"Predictive analysis could not be loaded: {error}")
        st.info("Run Notebook 04 through its final export cell, then rerun this page. The app does not train models.")
        return

    model = bundle["model"]
    y_test = bundle["y_test"]
    probabilities = bundle["probabilities"]
    metrics = bundle["metrics"]
    importance = bundle["importance"]
    st.caption(
        f"Final model: CatBoost · Training customers: {bundle['training_rows']:,} · "
        f"Held-out test customers: {bundle['test_rows']:,} · Default threshold: {bundle['default_threshold']:.2f}"
    )

    overview_tab, performance_tab, diagnostics_tab, explain_tab, predict_tab, methods_tab = st.tabs([
        "Overview", "Model performance", "Validation diagnostics",
        "Feature importance", "Try a prediction", "Methodology",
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
            bundle["cv_results"].style.format({
                "Accuracy": "{:.1%}", "Balanced accuracy": "{:.1%}",
                "Precision": "{:.1%}", "Recall": "{:.1%}", "F1": "{:.1%}",
                "ROC-AUC": "{:.3f}", "Average precision": "{:.3f}",
                "Accuracy SD": "{:.1%}", "Balanced accuracy SD": "{:.1%}",
                "Precision SD": "{:.1%}", "Recall SD": "{:.1%}", "F1 SD": "{:.1%}",
                "ROC-AUC SD": "{:.3f}", "Average precision SD": "{:.3f}",
            }),
            hide_index=True, width="stretch",
        )
        st.caption("Saved Notebook 04 results: five-fold stratified cross-validation on the training partition.")
        tn, fp, fn, tp = bundle["matrix"].ravel()
        left, right = st.columns(2)
        with left:
            st.metric("Churners correctly identified", f"{tp:,}")
            st.metric("Actual churners missed", f"{fn:,}")
        with right:
            st.metric("Customers flagged for churn", f"{tp + fp:,}")
            st.metric("Flagged customers who churned", f"{metrics['Precision']:.1%}")
        st.info(
            "These metrics are loaded from the held-out test evaluation saved by Notebook 04. " 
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
            "Churn alert threshold", 0.10, 0.90, bundle["default_threshold"], 0.05,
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


    with diagnostics_tab:
        st.markdown("### Feature-set sensitivity experiments")
        sensitivity = pd.DataFrame(bundle["metadata"].get("feature_sensitivity_experiments", []))
        if sensitivity.empty:
            st.info(
                "Run Notebook 05 (Model Validation & Experiments) and its final manifest update cell to populate "
                "the ticket-count and TotalCharges sensitivity experiments."
            )
        else:
            st.dataframe(sensitivity, hide_index=True, width="stretch")
            st.warning(
                "Ticket-count experiments are retrospective sensitivity analyses only. "
                "Ticket timestamps and pre-outcome availability have not been verified."
            )

        st.markdown("### Threshold trade-offs")
        threshold_data = pd.DataFrame(bundle["metadata"].get("threshold_diagnostics", []))
        if threshold_data.empty:
            st.info("Threshold diagnostics are not yet present in the exported manifest.")
        else:
            st.caption(
                "These are held-out test-set diagnostics, not a procedure for selecting an "
                "operational threshold. Choose a threshold using validation data and documented business costs."
            )
            st.dataframe(
                threshold_data.style.format({
                    "Threshold": "{:.2f}", "Precision": "{:.1%}",
                    "Recall": "{:.1%}", "F1": "{:.3f}",
                }),
                hide_index=True, width="stretch",
            )

        st.markdown("### Probability calibration")
        calibration = bundle["metadata"].get("calibration_diagnostics", {})
        if calibration and calibration.get("mean_predicted_probability"):
            calibration_df = pd.DataFrame({
                "Mean predicted probability": calibration["mean_predicted_probability"],
                "Observed churn fraction": calibration["observed_churn_fraction"],
            })
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=[0, 1], y=[0, 1], mode="lines", name="Perfect calibration",
                line=dict(dash="dash", color="#888888"),
            ))
            fig.add_trace(go.Scatter(
                x=calibration_df["Mean predicted probability"],
                y=calibration_df["Observed churn fraction"],
                mode="lines+markers", name="Held-out test calibration",
            ))
            fig.update_layout(
                title="Calibration curve — held-out test set",
                xaxis_title="Mean predicted probability",
                yaxis_title="Observed churn fraction",
                xaxis=dict(range=[0, 1]), yaxis=dict(range=[0, 1]),
            )
            _plot(fig)
            st.metric("Brier score", f"{calibration['brier_score']:.4f}")
            st.caption("Single-split diagnostic; lower Brier score is better. Future-period validation is still required.")
        else:
            st.info("Calibration diagnostics are not yet present. Run Notebook 05 (Model Validation & Experiments).")

        st.markdown("### Error analysis")
        errors = bundle["metadata"].get("error_analysis", {})
        error_counts = pd.DataFrame(errors.get("error_counts", []))
        if error_counts.empty:
            st.info("Error-analysis summaries are not yet present in the exported manifest.")
        else:
            st.dataframe(error_counts, hide_index=True, width="stretch")
            tenure_errors = pd.DataFrame(errors.get("tenure_bands", []))
            if not tenure_errors.empty:
                st.markdown("**Errors by tenure band**")
                st.dataframe(tenure_errors, hide_index=True, width="stretch")
            contract_errors = pd.DataFrame(errors.get("contract_groups", []))
            if not contract_errors.empty:
                st.markdown("**Errors by contract**")
                st.dataframe(contract_errors, hide_index=True, width="stretch")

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
            "**Main finding:** tenure (0.1705 AP decrease) and Contract (0.0866) are the two "
            "strongest features by permutation importance, followed by TechSupport (0.0256), "
            "MonthlyCharges (0.0211) and OnlineSecurity (0.0170). These values measure model "
            "reliance on the held-out test set; they do not show direction or causation."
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
        options_by_feature = bundle["category_options"]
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
                    f"Predicted class at {bundle['default_threshold']:.2f}",
                    "Churn" if probability >= bundle["default_threshold"] else "Retained",
                )
            st.progress(probability)
            st.caption("A model-estimated probability is not a guarantee or a causal explanation.")

    with methods_tab:
        st.markdown("### Model configuration")
        best_params = bundle["metadata"]["best_parameters"]
        config = pd.DataFrame([
            ["Selected model", "CatBoost Classifier"],
            ["Iterations", best_params.get("classifier__iterations", "—")],
            ["Tree depth", best_params.get("classifier__depth", "—")],
            ["Learning rate", best_params.get("classifier__learning_rate", "—")],
            ["L2 leaf regularisation", best_params.get("classifier__l2_leaf_reg", "—")],
            ["Target mapping", "Churn: No = 0, Yes = 1"],
            ["Train/test split", f"75% / 25%, stratified ({bundle['training_rows']:,} / {bundle['test_rows']:,})"],
            ["Random seed", bundle["metadata"]["seed"]],
            ["Cross-validation", "5-fold stratified on training data"],
            ["Tuning objective", f"RandomizedSearchCV; Average Precision (best CV AP: {bundle['metadata']['best_cv_average_precision']:.3f})"],
        ], columns=["Setting", "Value"])
        st.dataframe(config, hide_index=True, width="stretch")
        st.markdown("### Feature design and safeguards")
        st.markdown(
            "- **Numerical inputs:** tenure and MonthlyCharges.\n"
            "- **Categorical inputs:** demographics, phone/internet services, add-ons, contract, billing and payment method.\n"
            "- **Excluded:** customerID (identifier), TotalCharges (cumulative and overlapping with tenure/MonthlyCharges), and support-ticket counts (timing not verified).\n"
            "- **Missing categories:** represented as [Missing]; CatBoost receives categorical columns directly.\n"
            "- **Evaluation:** the stratified test partition is held out from model comparison and hyperparameter tuning.\n"
            f"- **Threshold:** {bundle['default_threshold']:.2f} is the notebook's evaluation threshold, not a business-optimised threshold."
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
