
from pathlib import Path

# --------------------------------------------------
# PROJECT ROOT
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent


# --------------------------------------------------
# PROJECT DIRECTORIES
# --------------------------------------------------

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

DESCRIPTIVE_ANALYSIS_DIR = PROCESSED_DATA_DIR / "descriptive_analysis"

NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
MODELS_DIR = PROJECT_ROOT / "models"
CATBOOST_MODEL_FILE = MODELS_DIR / "catboost_churn.cbm"
CATBOOST_METADATA_FILE = MODELS_DIR / "catboost_churn_metadata.json"

REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

SQL_DIR = PROJECT_ROOT / "sql"
TESTS_DIR = PROJECT_ROOT / "tests"


# --------------------------------------------------
# DATASET FILES
# --------------------------------------------------

RAW_DATA_FILE = RAW_DATA_DIR / "02 Churn-Dataset.xlsx"


# --------------------------------------------------
# DATABASE FILES
# --------------------------------------------------

DUCKDB_FILE = DESCRIPTIVE_ANALYSIS_DIR / "descriptive_analysis.duckdb"


# --------------------------------------------------
# VALIDATION FUNCTIONS
# --------------------------------------------------

def validate_raw_data_file():
    if not RAW_DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {RAW_DATA_FILE}\n"
            "Please place the original Excel file inside data/raw/."
        )


def validate_duckdb_file():
    if not DUCKDB_FILE.exists():
        raise FileNotFoundError(
            f"DuckDB database not found: {DUCKDB_FILE}\n"
            "Please create the database before running the application."
        )
