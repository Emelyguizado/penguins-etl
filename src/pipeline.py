"""ETL pipeline for the Palmer Penguins dataset.

Extract:   read the raw penguins CSV.
Transform: fix data types, remove duplicates, reject rows with no body mass,
           convert grams to kilograms, and average mass by species and island.
Load:      write the summary to a CSV file.
"""

import argparse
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
    """Run extract -> transform -> load and return the saved file path."""
    raw = extract(input_path)
    summary = transform(raw)
    return load(summary, output_path)


def main():
    parser = argparse.ArgumentParser(description="Palmer Penguins ETL pipeline")
    parser.add_argument("--input", default="data/penguins.csv", help="input CSV path")
    parser.add_argument("--output", default="output/summary.csv", help="output CSV path")
    args = parser.parse_args()

    saved = run_pipeline(args.input, args.output)
    print(f"Saved summary to {saved}")


if __name__ == "__main__":
    main()
