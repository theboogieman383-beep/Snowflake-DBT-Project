"""
================================================================================
scripts/load_inside_airbnb_to_snowflake.py  -  the "E" and "L" of ELT
================================================================================
WHAT THIS SCRIPT DOES
    It copies the four CSV files in data/raw/ into Snowflake tables in the RAW
    schema, completely unchanged. dbt then transforms those tables.

        Extract + Load  ->  this script       (files -> RAW tables)
        Transform       ->  dbt               (RAW -> STAGING -> ... -> ANALYTICS)

    dbt cannot load files from your laptop. It only transforms data that is
    already inside the warehouse. That is why this script has to exist.

THE STEPS
    1. Read the Snowflake login details from profiles.yml.
    2. Run setup/snowflake_setup.sql (database, warehouse, schemas, stage, format).
    3. For each file:
         a. PUT        upload the file into a Snowflake internal stage
         b. CREATE     build a RAW table whose columns match the file's header
         c. COPY INTO  load the staged file into that table

HOW TO RUN IT
    python scripts/load_inside_airbnb_to_snowflake.py
    (run_pipeline.py runs it for you as step 1.)
================================================================================
"""

from __future__ import annotations
import csv
import gzip
import re
from pathlib import Path
import snowflake.connector
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROFILES_FILE = PROJECT_ROOT / "profiles.yml"
SETUP_SQL_FILE = PROJECT_ROOT / "setup" / "snowflake_setup.sql"
PROFILE_NAME = "airbnb_snowflake"

FILES_TO_LOAD = {
    "LISTINGS": RAW_DATA_DIR / "listings.csv.gz",
    "CALENDAR": RAW_DATA_DIR / "calendar.csv.gz",
    "REVIEWS": RAW_DATA_DIR / "reviews.csv.gz",
    "NEIGHBOURHOODS": RAW_DATA_DIR / "neighbourhoods.csv",
}

STAGE_NAME = "@RAW.INSIDE_AIRBNB_STAGE"
FILE_FORMAT_NAME = "RAW.INSIDE_AIRBNB_CSV_FORMAT"


def load_snowflake_settings() -> dict:
    """Read profiles.yml and return the connection settings of the active target."""
    if not PROFILES_FILE.exists():
        raise SystemExit(
            "Missing profiles.yml\n"
            "Copy profiles.yml.example to profiles.yml and fill in your Snowflake values."
        )
    profiles = yaml.safe_load(PROFILES_FILE.read_text(encoding="utf-8"))
    profile = profiles[PROFILE_NAME]
    settings = profile["outputs"][profile["target"]]
    for key in ("account", "user", "password"):
        value = str(settings.get(key, "")).strip()
        if not value or value.lower().startswith("your_"):
            raise SystemExit(f"Update profiles.yml: the value for '{key}' is missing.")
    return settings


def connect(settings: dict):
    """Open and return a connection to Snowflake."""
    return snowflake.connector.connect(
        account=settings["account"],
        user=settings["user"],
        password=settings["password"],
        role=settings.get("role", "ACCOUNTADMIN"),
    )


def run_setup_sql(connection) -> None:
    """Run every statement in setup/snowflake_setup.sql."""
    setup_sql = SETUP_SQL_FILE.read_text(encoding="utf-8")
    connection.execute_string(setup_sql)


def read_header(local_file: Path) -> list[str]:
    """Return the column names found in the first line of a CSV or CSV.GZ file."""
    opener = gzip.open if local_file.suffix == ".gz" else open
    with opener(local_file, "rt", encoding="utf-8", newline="") as file:
        return next(csv.reader(file))


def to_column_name(csv_column: str) -> str:
    """Turn a CSV header such as 'host id' into a safe Snowflake column name."""
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", csv_column.strip()).upper()
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        raise ValueError(f"Cannot create a column name from: {csv_column!r}")
    return f'"{cleaned}"'


def load_file(cursor, table_name: str, local_file: Path) -> int:
    """Upload one file, rebuild its RAW table, load it, and return the row count."""
    if not local_file.exists():
        raise SystemExit(f"Missing data file: {local_file}")

    cursor.execute(f"PUT 'file://{local_file.as_posix()}' {STAGE_NAME} AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
    columns = ",\n    ".join(f"{to_column_name(name)} varchar" for name in read_header(local_file))
    cursor.execute(f"CREATE OR REPLACE TABLE RAW.{table_name} (\n    {columns}\n)")
    cursor.execute(
        f"""
        COPY INTO RAW.{table_name}
        FROM {STAGE_NAME}/{local_file.name}
        FILE_FORMAT = (FORMAT_NAME = {FILE_FORMAT_NAME})
        ON_ERROR = 'ABORT_STATEMENT'
        """
    )
    cursor.execute(f"SELECT COUNT(*) FROM RAW.{table_name}")
    return cursor.fetchone()[0]


def main() -> None:
    """Run the whole load: settings, connection, setup, then every file."""
    settings = load_snowflake_settings()
    with connect(settings) as connection:
        print("Creating Snowflake objects from setup/snowflake_setup.sql ...")
        run_setup_sql(connection)
        with connection.cursor() as cursor:
            for table_name, local_file in FILES_TO_LOAD.items():
                print(f"Loading {local_file.name} into RAW.{table_name} ...", flush=True)
                row_count = load_file(cursor, table_name, local_file)
                print(f"  loaded {row_count:,} rows")
    print("Snowflake RAW load complete.")


if __name__ == "__main__":
    main()
