# PwC Telecom Customer Churn Analysis

An end-to-end customer analytics and churn-classification portfolio project built with Python, SQL/DuckDB, statistical analysis, machine learning and Streamlit.

## Project objective

Explore a telecom customer dataset, understand how customer and service characteristics are associated with the recorded churn outcome, build and evaluate classification models, and communicate the findings through an interactive dashboard.

**Important scope:** this project evaluates classification of the recorded churn label on a stratified random hold-out sample. It has not yet been validated as a future-period early-warning model. A random split does not establish how well the model will perform when predicting churn for genuinely future customers.

## Analytical workflow

1. **Data preparation and validation** — inspect the customer-level data, types, missingness, categories and data quality.
2. **Exploratory analysis** — profile customers, services, contracts, charges and churn.
3. **Statistical analysis** — assess categorical associations, numerical group differences, count variables, correlations, adjusted associations, effect sizes, uncertainty and multiple-testing corrections.
4. **Baseline predictive modelling (Notebook 04)** — compare a Dummy baseline, Logistic Regression, CatBoost and XGBoost where installed; use a stratified train/test split and cross-validation on training data; select and tune the baseline using Average Precision.
5. **Model validation and controlled experiments (Notebook 05)** — verify the saved baseline split and predictions, inspect diagnostic segments and threshold trade-offs, and compare additional feature sets using the same split and cross-validation design.
6. **Promotion** — promote the technical-ticket-only candidate after it improved both mean cross-validation Average Precision and held-out test Average Precision versus the original baseline.
7. **Interactive application** — Streamlit loads the promoted CatBoost model and its metadata. It does not train a model when the dashboard is opened.

## Key modelling decisions

- **Target:** `Churn`, mapped to No = 0 and Yes = 1.
- **Original baseline features (18):** `tenure`, `MonthlyCharges`, and 16 categorical demographic, service, contract and billing fields.
- **Promoted feature set (19):** the original 18 baseline features plus `numTechTickets`.
- **Excluded identifier:** `customerID` is not a substantive predictor.
- **Ticket-count experiment:** Notebook 05 compared the baseline with `numTechTickets`, `numAdminTickets`, both ticket fields, `TotalCharges`, and selected combinations. The technical-ticket-only candidate was the one recommended for promotion by the project's pre-defined rule: it improved both mean cross-validation Average Precision and held-out test Average Precision. `numAdminTickets` was not included in the promoted model.
- **Ticket timing:** the project analysis treats ticket counts as recorded before churn. That alone does not prove that the feature will be available at every real-world prediction cut-off. A deployment use case still needs a clearly defined prediction date and ticket-count observation window.
- **TotalCharges:** excluded from the promoted model. It is cumulative and overlaps with tenure and MonthlyCharges; it was evaluated as a separate experiment.
- **Validation design:** a stratified 75/25 split with seed 42; five-fold stratified cross-validation and hyperparameter search use the training partition. The held-out test set is not used to tune model parameters.
- **Model selection:** Average Precision is the primary comparison metric because churn is the positive class and is less common than retention. Other metrics remain important; the best AP model is not necessarily best for every business objective.
- **Threshold:** 0.50 is the reported classification threshold, not an operational recommendation. The correct trade-off depends on the relative costs of missed churners and unnecessary alerts.

## Promoted model results

The promoted model is a CatBoost classifier trained with the 19-feature set: the original 18 baseline features plus `numTechTickets`. The promotion cell fits this candidate once on the existing training partition and evaluates it on the unchanged held-out test partition. It does not repeat the experiments or cross-validation.

| Metric | Original baseline | Promoted model |
|---|---:|---:|
| Accuracy | 80.12% | 86.26% |
| Balanced accuracy | 70.67% | 80.39% |
| Precision | 66.48% | 77.51% |
| Recall | 50.54% | 67.88% |
| F1-score | 57.42% | 72.37% |
| ROC-AUC | 0.8479 | 0.9359 |
| Average Precision | 0.6564 | 0.8456 |

Promoted model confusion matrix at the 0.50 threshold (rows = actual class [No churn, Churn]; columns = predicted class [No churn, Churn]):

| | Predicted No churn | Predicted Churn |
|---|---:|---:|
| Actual No churn | 1,202 | 92 |
| Actual Churn | 150 | 317 |

On this held-out random test sample, the promoted model identifies more of the recorded churners than the baseline and produces fewer false positives. These are results from one split, not a guarantee of future-period or production performance. The experiment's promotion rule is a practical model-selection rule; it is not a formal statistical significance test.

## Repository layout

- `notebooks/` — sequential analysis, baseline modelling, validation and experiment notebooks.
- `src/` — shared project paths and utilities.
- `views/` — Streamlit dashboard pages.
- `components/` — reusable dashboard components.
- `data/` — raw and processed data locations (data files may be excluded from version control).
- `models/` — locally generated model and metadata artifacts; these artifacts are not currently committed to the repository.
- `queries/` — SQL queries.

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

## Rebuild the model artifacts

The model binaries and metadata are generated locally and are not currently stored in GitHub. A fresh clone must generate them before the predictive dashboard can load the promoted model.

1. Prepare the source data and DuckDB database at the paths configured in `src/paths.py`.
2. Run the baseline-training notebook (Notebook 04) from top to bottom and export the original baseline artifacts:
   - `models/catboost_churn.cbm`
   - `models/catboost_churn_metadata.json`
3. Run `notebooks/05_model_validation_and_experiments.ipynb` from top to bottom. It loads and verifies the saved baseline and runs the controlled feature experiments.
4. Execute the final model-promotion cell in Notebook 05. It verifies that the technical-ticket-only experiment is the selected winner, fits the 19-feature promoted model on the existing training partition, evaluates it on the held-out test partition, and saves:
   - `models/catboost_churn_promoted.cbm`
   - `models/catboost_churn_promoted_metadata.json`
5. Start or restart Streamlit. The predictive analysis page loads the promoted 19-feature artifact; it does not train a model when the app opens.

The original 18-feature baseline artifact is retained as the comparison/backup model. The Streamlit predictive analysis page uses the promoted artifact. Do not substitute one artifact for the other by renaming files: their feature schemas differ.

## Run the Streamlit app

```bash
streamlit run app.py
```

## Limitations and responsible interpretation

- This is an observational dataset; associations are not causal explanations.
- Classification of a recorded churn label is not the same as forecasting future churn.
- A single random split does not establish performance over time or on another telecom population. Future-period validation remains an important next step.
- Ticket counts are included in the promoted model based on the project experiment and the understanding that they were recorded before churn. Before operational use, verify that the counts are available at the intended prediction cut-off and define the observation window.
- `TotalCharges` is cumulative and should not be interpreted as monthly revenue, profit or cash collected.
- Threshold selection requires business costs and capacity constraints. Review precision and recall alongside the confusion matrix rather than relying on accuracy alone.
- Calibration on one held-out sample does not guarantee calibrated probabilities in production.
- No intervention effect has been measured. Model predictions do not prove that contacting a customer will prevent churn.
- Before operational deployment, run future-period validation, assess subgroup performance, review privacy and fairness requirements, and monitor drift and calibration.

## Data provenance

The notebooks describe the source as the PwC telecom churn customer dataset with 7,043 records and 23 columns. Add the exact original download/source URL, licence and attribution terms here once confirmed from the dataset file or its download record. Do not assume that the ability to download a dataset grants redistribution rights.

## Project status

The original baseline and the promoted 19-feature model are separate artifacts. Notebook 05 contains the controlled experiments and the promotion workflow. The promoted model and metadata are generated locally and must be present under `models/` for the predictive dashboard to run. The next major validation improvement is testing on a genuinely later time period, once suitable dated data is available.
