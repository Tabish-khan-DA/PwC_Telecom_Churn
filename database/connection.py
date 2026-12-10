
import streamlit as st
import duckdb

from src.paths import DUCKDB_FILE, validate_duckdb_file


@st.cache_resource
def get_connection():
    """
    Create and cache a read-only connection to the project DuckDB database.
    """

    validate_duckdb_file()

    connection = duckdb.connect(
        database=str(DUCKDB_FILE),
        read_only=True
    )

    return connection


def run_query(sql, params=None):
    """
    Execute a SQL query and return the result as a Pandas DataFrame.

    Parameters
    ----------
    sql : str
        SQL query to execute.

    params : list or tuple, optional
        Parameters passed safely to the SQL query.
    """

    if params is None:
        params = []

    connection = get_connection()

    result = connection.execute(
        sql,
        params
    ).df()

    return result
