"""
================================================================================
run_pipeline.py  -  run the WHOLE project with one command
================================================================================
USAGE
    python run_pipeline.py                  run everything
    python run_pipeline.py --full-refresh   also rebuild incremental tables from zero
    python run_pipeline.py --dashboard      run everything, then open the dashboard

WHAT IT RUNS, IN ORDER
    Step 1  python scripts/load_inside_airbnb_to_snowflake.py
                Create the Snowflake objects and load the CSV files into RAW.
    Step 2  dbt debug --connection
                Check that dbt can read its config files and log in to Snowflake.
    Step 3  dbt run
                Build every model: staging views, intermediate views, mart tables.
    Step 4  dbt test
                Run every data quality test against what was just built.
    Step 5  dbt docs generate
                Build the documentation website files in target/.
    Step 6  streamlit run dashboard/streamlit_app.py     (only with --dashboard)

    If any step fails, the script stops immediately, so a broken load can never
    be followed by a "successful" dbt run on bad data.

THE dbt COMMANDS EXPLAINED
    dbt debug           A health check. Verifies dbt_project.yml, profiles.yml
                        and the connection. Always the first thing to try when
                        something does not work.
                        Plain "dbt debug" also checks that Git is installed and
                        reports an error when it is not, even though this
                        project never uses Git. Adding --connection skips that
                        one check, so the pipeline also runs on a computer
                        without Git (common on a new Windows machine).
    dbt run             Compiles every model (fills in the Jinja) and executes
                        it in Snowflake in dependency order. Creates the views
                        and tables.
    dbt test            Runs all generic tests (from the .yml files) and all
                        singular tests (from the tests/ folder).
    dbt docs generate   Writes manifest.json and catalog.json into target/.
                        View the site afterwards with:  dbt docs serve
    dbt build           (not used here) run + test together, model by model.
                        The steps are kept separate in this script so each one
                        is easy to see while learning.

    --profiles-dir .    Tells dbt to use the profiles.yml in the current folder
                        ("."). Without the flag dbt looks in the current folder
                        first and then in ~/.dbt/ in your home folder. The flag
                        makes the choice explicit.

WORKS ON MAC, LINUX AND WINDOWS
    The script never types the location of dbt by hand, because it differs:
    on Mac it is the file "dbt" in the folder ".venv/bin", on Windows it is
    the file "dbt.exe" in the folder ".venv/Scripts". The script asks Python
    where the tools are instead. See tool() below.
================================================================================
"""

from __future__ import annotations
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
BIN_DIR = Path(sys.executable).parent
PROFILES_FLAG = ["--profiles-dir", "."]


def tool(name: str) -> str:
    """Return the full path of a command-line tool such as dbt or streamlit."""
    path = shutil.which(name, path=str(BIN_DIR))
    if path is None:
        path = shutil.which(name)
    if path is None:
        raise SystemExit(
            f"Could not find '{name}'.\n"
            "Activate the virtual environment and install the requirements first:\n"
            "    Mac:      source .venv/bin/activate\n"
            "    Windows:  .venv\\Scripts\\activate\n"
            "    Both:     pip install -r requirements.txt"
        )
    return path


def run_step(title: str, command: list[str]) -> None:
    """Print a header, run one command, and stop the pipeline if it fails."""
    line = "=" * 78
    print(f"\n{line}\n{title}\n{line}", flush=True)
    print("$ " + " ".join(command), flush=True)
    started = time.time()
    result = subprocess.run(command, cwd=PROJECT_ROOT)
    if result.returncode != 0:
        raise SystemExit(f"\nFAILED: {title} (exit code {result.returncode}). Pipeline stopped.")
    print(f"Finished in {time.time() - started:.0f} seconds.", flush=True)


def parse_args() -> argparse.Namespace:
    """Define and read the command-line options."""
    parser = argparse.ArgumentParser(description="Run the Airbnb Snowflake + dbt pipeline end to end.")
    parser.add_argument(
        "--full-refresh",
        action="store_true",
        help="Drop and rebuild incremental models from zero (dbt run --full-refresh).",
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Start the Streamlit dashboard after the pipeline succeeds.",
    )
    return parser.parse_args()


def main() -> None:
    """Run every step of the pipeline in order."""
    args = parse_args()
    python = sys.executable
    dbt = tool("dbt")
    pipeline_started = time.time()

    run_step(
        "STEP 1 of 5  Load raw CSV files into Snowflake (RAW schema)",
        [python, "scripts/load_inside_airbnb_to_snowflake.py"],
    )
    run_step(
        "STEP 2 of 5  dbt debug  (check configuration and connection)",
        [dbt, "debug", "--connection", *PROFILES_FLAG],
    )

    dbt_run = [dbt, "run", *PROFILES_FLAG]
    if args.full_refresh:
        dbt_run.append("--full-refresh")
    run_step("STEP 3 of 5  dbt run  (build staging, intermediate and mart models)", dbt_run)

    run_step(
        "STEP 4 of 5  dbt test  (run data quality tests)",
        [dbt, "test", *PROFILES_FLAG],
    )
    run_step(
        "STEP 5 of 5  dbt docs generate  (build the documentation site)",
        [dbt, "docs", "generate", *PROFILES_FLAG],
    )

    print("\n" + "=" * 78)
    print(f"PIPELINE COMPLETED SUCCESSFULLY in {time.time() - pipeline_started:.0f} seconds")
    print("=" * 78)

    if args.dashboard:
        run_step(
            "STEP 6  Streamlit dashboard  (press Ctrl+C to stop)",
            [tool("streamlit"), "run", "dashboard/streamlit_app.py"],
        )
    else:
        print("Next steps:")
        print("  streamlit run dashboard/streamlit_app.py     open the dashboard")
        print("  dbt docs serve --profiles-dir .              browse the docs and lineage graph")


if __name__ == "__main__":
    main()
