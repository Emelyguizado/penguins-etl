"""Automated tests for the Palmer Penguins ETL pipeline.

The sample file tests/sample_penguins.csv has 7 rows:
  - 4 valid penguins (2 Adelie, 2 Gentoo)
  - 1 exact duplicate (Adelie, 3800 g)
  - 1 row with a missing body mass (NA)
  - 1 row with an invalid body mass ("abc", Chinstrap)
"""

from pathlib import Path

import pandas as pd
import pytest

from src.pipeline import clean, extract, load, run_pipeline, transform

SAMPLE = Path(__file__).parent / "sample_penguins.csv"


def test_extract_reads_all_rows_and_fields():
    """Extraction: the 7-row sample loads with all rows and required columns."""
    df = extract(SAMPLE)
    assert len(df) == 7
    for col in ["species", "island", "body_mass_g"]:
        assert col in df.columns
    assert df.loc[0, "species"] == "Adelie"


def test_extract_rejects_file_missing_required_columns(tmp_path):
    """Extraction (bonus): a file without body_mass_g raises a clear error."""
    bad_file = tmp_path / "bad.csv"
    bad_file.write_text("species,island\nAdelie,Torgersen\n")
    with pytest.raises(ValueError):
        extract(bad_file)


def test_transform_computes_correct_kg_averages():
    """Transformation: duplicates removed, grams -> kg, correct averages and counts."""
    summary = transform(extract(SAMPLE))
    adelie = summary[summary["species"] == "Adelie"].iloc[0]
    gentoo = summary[summary["species"] == "Gentoo"].iloc[0]

    # (3750 + 3800) / 2 = 3775 g = 3.775 kg; the duplicate 3800 row is counted once
    assert adelie["avg_body_mass_kg"] == pytest.approx(3.775)
    assert adelie["penguin_count"] == 2
    # (4500 + 5700) / 2 = 5100 g = 5.1 kg
    assert gentoo["avg_body_mass_kg"] == pytest.approx(5.1)
    assert gentoo["penguin_count"] == 2


def test_missing_and_invalid_body_mass_are_rejected():
    """Invalid/missing data: the NA row and the "abc" row are both rejected."""
    cleaned = clean(extract(SAMPLE))
    # 7 rows - 1 duplicate - 1 missing - 1 invalid = 4
    assert len(cleaned) == 4
    assert cleaned["body_mass_g"].isna().sum() == 0
    assert "Chinstrap" not in cleaned["species"].values


def test_load_writes_expected_fields_and_values(tmp_path):
    """Loading: the saved CSV has the expected columns and values."""
    df = pd.DataFrame(
        {"species": ["Adelie"], "island": ["Dream"],
         "avg_body_mass_kg": [3.688], "penguin_count": [56]}
    )
    out_file = tmp_path / "out" / "summary.csv"
    load(df, out_file)

    assert out_file.exists()
    saved = pd.read_csv(out_file)
    assert list(saved.columns) == ["species", "island", "avg_body_mass_kg", "penguin_count"]
    assert saved.loc[0, "penguin_count"] == 56
    assert saved.loc[0, "avg_body_mass_kg"] == pytest.approx(3.688)


def test_complete_pipeline_produces_expected_summary(tmp_path):
    """Complete pipeline: sample in -> exactly the expected 2-row summary out."""
    out_file = tmp_path / "summary.csv"
    run_pipeline(SAMPLE, out_file)

    actual = pd.read_csv(out_file)
    expected = pd.DataFrame(
        {"species": ["Adelie", "Gentoo"], "island": ["Torgersen", "Biscoe"],
         "avg_body_mass_kg": [3.775, 5.1], "penguin_count": [2, 2]}
    )
    pd.testing.assert_frame_equal(actual, expected)


def test_run_pipeline_reports_correct_metrics(tmp_path):
    """Run metrics (extra credit): counts match the 7-row sample file."""
    metrics = run_pipeline(SAMPLE, tmp_path / "summary.csv")

    assert metrics["records_read"] == 7
    assert metrics["duplicates_removed"] == 1
    assert metrics["records_rejected"] == 2  # the NA row and the "abc" row
    assert metrics["valid_records"] == 4
    assert metrics["records_written"] == 2  # Adelie/Torgersen and Gentoo/Biscoe
    assert metrics["elapsed_seconds"] >= 0
