"""Load the car insurance data into SQLite and run the SQL files."""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_CSV = ROOT / "data" / "dataCar.csv"
SQL_DIR = ROOT / "sql"

COLUMNS = ["veh_value", "exposure", "clm", "numclaims", "claimcst0",
           "veh_body", "veh_age", "gender", "area", "agecat"]


def read_raw(path=DATA_CSV) -> pd.DataFrame:
    """Read the CSV, keep the 10 rating columns and add a policy id."""
    df = pd.read_csv(path)
    df = df[COLUMNS].copy()
    df.insert(0, "policy_id", range(1, len(df) + 1))
    return df


def build_database(df: pd.DataFrame, db_path=":memory:") -> sqlite3.Connection:
    """Create the policies table from schema.sql and insert the rows."""
    con = sqlite3.connect(db_path)
    con.executescript((SQL_DIR / "schema.sql").read_text())
    df.to_sql("policies", con, if_exists="append", index=False)
    con.commit()
    return con


def named_queries(sql_file: str) -> dict:
    """Split a .sql file into {name: query} using '-- name: x' markers."""
    text = (SQL_DIR / sql_file).read_text()
    parts = re.split(r"^-- name:\s*", text, flags=re.MULTILINE)[1:]
    queries = {}
    for part in parts:
        first_line, _, body = part.partition("\n")
        name = first_line.split()[0]
        queries[name] = body.strip()
    return queries


def run_quality_checks(con) -> dict:
    """Return {check_name: count}. Checks other than the flags should be 0."""
    return {name: con.execute(q).fetchone()[0]
            for name, q in named_queries("quality_checks.sql").items()}


def run_analysis(con) -> dict:
    """Return {query_name: DataFrame} for every query in analysis.sql."""
    return {name: pd.read_sql_query(q, con)
            for name, q in named_queries("analysis.sql").items()}
