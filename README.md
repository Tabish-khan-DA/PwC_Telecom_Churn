# PwC Telecom Customer Churn Analysis

An end-to-end customer analytics and churn-classification portfolio project built with Python, SQL/DuckDB, statistical analysis, machine learning and Streamlit.

## Project objective

Explore a telecom customer dataset, understand how customer and service characteristics are associated with the recorded churn outcome, build and evaluate classification models, and communicate the findings through an interactive dashboard.

**Important scope:** the available data is a customer-level snapshot. The model classifies the recorded churn label. It has not been validated as a future early-warning model because a reliable prediction timestamp and the availability time of every predictor are not established.

## Analytical workflow

1. **Data preparation and validation** — inspect the customer-level data, types, missingness, categories and data quality.
2. **Exploratory analysis** — profile customers, services, contracts, charges and churn.
3. **Statistical analysis** — assess categorical associations, numerical group differences, count variables, correlations, adjusted associations, effect sizes, uncertainty and multiple-testing corrections.
4. **Predictive modelling** — compare a Dummy baseline, Logistic Regression, CatBoost and XGBoost where installed; use a stratified train/test split and cross-validation on training data; tune the selected model using Average Precision.
5. **Model evaluation** — review ROC-AUC, Average Precision, precision, recall, F1, balanced accuracy, confusion matrix and permutation importance.
6. **Model validation and experiments (Notebook 05)** — load the saved baseline without retraining it; verify the original split and predictions; inspect false positives/false negatives, tenure and contract segments, threshold trade-offs and probability calibration; fit only the additional ticket-count and TotalCharges experiments.
7. **Interactive application** — Streamlit loads the exported CatBoost model and metadata. It does not train a model when the dashboard is opened.

## Key modelling decisions

- **Target:** `Churn`, mapped to No = 0 and Yes = 1.
- **Primary features (18):** `tenure`, `MonthlyCharges`, and 16 categorical demographic, service, contract and billing fields.
- **Excluded identifier:** `customerID` is not a substantive predictor.
- **Ticket counts:** `numAdminTickets` and `numTechTickets` are analysed statistically in Notebook 03. Their timing relative to churn is unverified, so they remain outside the primary model. Notebook 04 adds controlled sensitivity experiments to quantify whether they change retrospective classification scores. Those results must not be interpreted as leakage-free or operationally valid until ticket timestamps and the prediction cut-off are verified.
- **TotalCharges:** excluded from the primary model because it is cumulative and overlaps with tenure and MonthlyCharges. A separate sensitivity comparison is provided.
- **Validation:** a stratified 75/25 split with seed 42; five-fold stratified cross-validation and hyperparameter search use the training partition. The held-out test set is not used to tune model parameters.
- **Model selection:** Average Precision is the provisional cross-validation selection metric because churn is the positive class and is less common than retention. Other metrics remain important; the best AP model is not necessarily the best model for every business objective.
- **Threshold:** 0.50 is a baseline, not an operational recommendation. The correct trade-off depends on the relative costs of missed churners and unnecessary alerts.

## Current baseline result

The last exported baseline artifact recorded these held-out test metrics (re-run Notebook 04 to refresh them):

| Metric | Result |
|---|---:|
| Accuracy | 80.12% |
| Balanced accuracy | 70.67% |
| Precision | 66.48% |
| Recall | 50.54% |
| F1-score | 57.42% |
| ROC-AUC | 0.8479 |
| Average Precision | 0.6564 |

The model distinguishes churners from retained customers reasonably well by ranking (ROC-AUC 0.8479), but at the 0.50 threshold it identifies only about half of the observed churners (recall 50.54%). Accuracy alone would hide this limitation.

The cross-validation comparison recorded mean Average Precision of approximately 0.674 for CatBoost, 0.668 for XGBoost, and 0.659 for Logistic Regression. Logistic Regression had higher mean recall and F1 in the reported comparison. The differences are modest and do not establish statistical superiority.

Permutation importance in the baseline run was led by tenure (0.1705 AP decrease) and Contract (0.0866), followed by TechSupport (0.0256), MonthlyCharges (0.0211) and OnlineSecurity (0.0170). Importance describes model reliance, not causation.

## Repository layout

- `notebooks/` — sequential analysis and modelling notebooks.
- `src/` — shared project paths and utilities.
- `views/` — Streamlit dashboard pages.
- `components/` — reusable dashboard components.
- `data/` — raw and processed data locations (data files may be excluded from version control).
- `models/` — locally exported model and metadata artifacts.
- `reports/` — analysis outputs and figures.
- `sql/` — SQL queries.

## Run locally

Use a Python environment compatible with the dependencies in `requirements.txt`.

```bash
git clone https://github.com/Tabish-khan-DA/PwC_Telecom_Churn.git
cd PwC_Telecom_Churn
python -m venv .venv
```

Activate the environment, then install project dependencies:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**macOS / Linux**
```bash
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Place the source dataset and/or the prepared DuckDB database in the paths expected by `src/paths.py`. The raw workbook is expected at `data/raw/02 Churn-Dataset.xlsx`; the analytical notebooks and dashboard currently read the processed DuckDB database at `data/processed/descriptive_analysis/descriptive_analysis.duckdb`. Data files are not bundled here; ensure you have the right to use and redistribute any data you place in the repository.

Run the Streamlit app:

```bash
streamlit run app.py
```

## Predictive modelling workflow

### Rebuild the baseline model (only when needed)

1. Open `notebooks/04_predictive_analysis.ipynb`.
2. Run all cells from top to bottom. This compares models, tunes the selected candidate and evaluates the primary 18-feature baseline.
3. Execute the model-export cell and confirm that `models/catboost_churn.cbm` and `models/catboost_churn_metadata.json` are saved.

### Run validation and experiments (routine follow-up)

1. Open `notebooks/05_model_validation_and_experiments.ipynb`.
2. Run all cells from top to bottom. It loads the saved baseline and verifies that the reconstructed test labels and model probabilities match the Notebook 04 manifest.
3. It does **not** retrain or retune the baseline. It fits only the three additional feature-set experiments that require training.
4. It appends diagnostic results to the existing model manifest for Streamlit. If Notebook 04 is rerun later, run Notebook 05 again to regenerate those diagnostics.
5. Restart or refresh Streamlit. The app reads the saved model and manifest; it does not train a model when opened.

**Routine:** when the baseline has not changed, run Notebook 05 and then open Streamlit. Run Notebook 04 only when rebuilding or deliberately changing the baseline model.

The model artifact and metadata may be large and are generated locally. If they are not tracked in Git, each user must run the notebook before opening the predictive dashboard.

## Limitations and responsible interpretation

- This is an observational dataset; associations are not causal explanations.
- Snapshot classification is not the same as forecasting future churn.
- Ticket-count timing is unknown. Ticket-augmented results are leakage-sensitive retrospective comparisons only.
- TotalCharges is cumulative and should not be interpreted as monthly revenue, profit or cash collected.
- A single random split does not establish performance over time or on another telecom population.
- Threshold selection requires business costs and capacity constraints.
- Calibration on one held-out sample does not guarantee calibrated probabilities in production.
- No intervention effect has been measured. Model predictions do not prove that contacting a customer will prevent churn.
- Before operational deployment, verify feature availability at the prediction time, run future-period validation, assess subgroup performance, review privacy and fairness requirements, and monitor drift and calibration.

## Data provenance

The notebooks describe the source as the PwC telecom churn customer dataset with 7,043 records and 23 columns. Add the exact original download/source URL, licence and attribution terms here once confirmed from the dataset file or its download record. Do not assume that the ability to download a dataset grants redistribution rights.

## Project status

The repository contains separate baseline-training and validation/experimentation workflows. Notebook 05 must be executed locally against the project DuckDB database to generate fresh diagnostic and feature-sensitivity results and update the model manifest. Ticket-feature results remain retrospective sensitivity comparisons until feature timing is verified.
