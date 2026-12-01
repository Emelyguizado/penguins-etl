"""ETL pipeline for the Palmer Penguins dataset.

Extract:   read the raw penguins CSV.
Transform: fix data types, remove duplicates, reject rows with no body mass,
           convert grams to kilograms, and average mass by species and island.
Load:      write the summary to a CSV file.
"""

import argparse
import time
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ["species", "island", "body_mass_g"]


def extract(input_path):
    """Read the penguins CSV and return it as a DataFrame."""
    df = pd.read_csv(input_path)
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Input file is missing columns: {missing}")
    return df


def clean(df):
    """Fix types, remove duplicates, reject rows with no body mass, add kg column."""
    cleaned = df.copy()
    # Invalid values (e.g. "abc") become NaN so they get rejected below
    cleaned["body_mass_g"] = pd.to_numeric(cleaned["body_mass_g"], errors="coerce")
    cleaned = cleaned.drop_duplicates()
    cleaned = cleaned.dropna(subset=["body_mass_g"])
    cleaned["body_mass_kg"] = cleaned["body_mass_g"] / 1000
    return cleaned


def summarize(df):
    """Average body mass (kg) and penguin count by species and island."""
    summary = df.groupby(["species", "island"], as_index=False).agg(
        avg_body_mass_kg=("body_mass_kg", "mean"),
        penguin_count=("body_mass_kg", "count"),
    )
    summary["avg_body_mass_kg"] = summary["avg_body_mass_kg"].round(3)
    return summary


def transform(df):
    """Run all transformation steps: clean, then summarize."""
    return summarize(clean(df))


def load(df, output_path):
    """Save the DataFrame to CSV, creating the output folder if needed."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return output_path


def run_pipeline(input_path, output_path):
    """Run extract -> transform -> load and return the run metrics as a dict."""
    # perf_counter() is a clock for short time intervals.
    start = time.perf_counter()

    raw = extract(input_path)
    # Call clean() and summarize() separately (not transform()),
    # so that we can count the rows after each step.
    cleaned = clean(raw)
    summary = summarize(cleaned)
    saved = load(summary, output_path)

    elapsed = time.perf_counter() - start

    # Rows that clean() removed = duplicates + rows with a missing/invalid body mass.
    records_read = len(raw)
    duplicates = int(raw.duplicated().sum())
    removed = records_read - len(cleaned)
    return {
        "output_path": saved,
        "records_read": records_read,
        "duplicates_removed": duplicates,
        "records_rejected": removed - duplicates,
        "valid_records": len(cleaned),
        "records_written": len(summary),  # rows in the summary CSV
        "elapsed_seconds": elapsed,
    }


def print_metrics(metrics):
    """Print the run metrics in a readable table."""
    print("Run metrics")
    print(f"  Records read:        {metrics['records_read']}")
    print(f"  Duplicates removed:  {metrics['duplicates_removed']}")
    print(f"  Records rejected:    {metrics['records_rejected']} (missing or invalid body_mass_g)")
    print(f"  Valid records:       {metrics['valid_records']}")
    print(f"  Records written:     {metrics['records_written']} (summary rows)")
    print(f"  Elapsed time:        {metrics['elapsed_seconds']:.3f} s")


def main():
    parser = argparse.ArgumentParser(description="Palmer Penguins ETL pipeline")
    parser.add_argument("--input", default="data/penguins.csv", help="input CSV path")
    parser.add_argument("--output", default="output/summary.csv", help="output CSV path")
    args = parser.parse_args()

    metrics = run_pipeline(args.input, args.output)
    print_metrics(metrics)
    print(f"Saved summary to {metrics['output_path']}")


if __name__ == "__main__":
    main()
