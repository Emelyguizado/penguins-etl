# penguins-etl

A containerized ETL (Extract, Transform, Load) pipeline for the Palmer Penguins dataset.
DS 2022 Intro to Computing, Data Project 1 (University of Virginia).

## Purpose

The pipeline reads raw penguin measurements, cleans them, and writes a summary of the
average body mass (in kilograms) and the number of penguins for each species on each island.

- **Extract:** read `data/penguins.csv` and check that the required columns
  (`species`, `island`, `body_mass_g`) exist.
- **Transform:** convert `body_mass_g` to a number, remove duplicate rows, reject rows with a
  missing or invalid body mass, convert grams to kilograms, then group by species and island.
- **Load:** write the summary to `output/summary.csv`.

The pipeline runs in a Docker container, so it gives the same result on any computer that has Docker.

## Architecture

![Architecture diagram: data/penguins.csv on the host flows into the Docker container through Extract, Transform, and Load, and the summary is written back to output/summary.csv on the host](assets/architecture.svg)

## Data source

**Palmer Penguins** by Allison Horst, Alison Hill, and Kristen Gorman, released under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (public domain).

- Source file: [github.com/allisonhorst/palmerpenguins](https://github.com/allisonhorst/palmerpenguins)
  (`inst/extdata/penguins.csv`), saved in this repository as `data/penguins.csv`.
- Format: CSV, 344 rows, 8 columns (`species`, `island`, `bill_length_mm`, `bill_depth_mm`,
  `flipper_length_mm`, `body_mass_g`, `sex`, `year`).
- The data was collected by Dr. Kristen Gorman and the Palmer Station Long Term Ecological
  Research (LTER) Program, Antarctica.

## Requirements

- **Docker only.** You do not need Python, pandas, or pytest on your computer. The image contains them.
- No environment variables, accounts, or API keys are necessary.

## Quick start (no build)

The image is published on the GitHub Container Registry for `linux/amd64` and `linux/arm64`.
Docker downloads it automatically:

```bash
mkdir -p output
docker run --rm -v "$(pwd)/output:/app/output" ghcr.io/emelyguizado/penguins-etl:1.0.0
```

The result is in `output/summary.csv`. The dataset is built into the image, so a data mount is not necessary.

## Build, run, and test

Run these commands from the root folder of the repository.

**Build the image:**

```bash
docker build -t penguins-etl .
```

**Run the full pipeline** (the output folder is mounted from the host, so the result persists
after the container exits):

```bash
docker run --rm -v "$(pwd)/data:/app/data" -v "$(pwd)/output:/app/output" penguins-etl
```

**Run the pipeline on the 7-row sample file** (`tests/sample_penguins.csv`):

```bash
docker run --rm -v "$(pwd)/output:/app/output" penguins-etl \
  python -m src.pipeline --input tests/sample_penguins.csv --output output/sample_summary.csv
```

**Run all tests in the container:**

```bash
docker run --rm penguins-etl python -m pytest -v
```

The command exits with status `0` if all tests pass, and with a non-zero status if a test fails.
To see the status, type `echo $?` after the command.

> **Windows (PowerShell):** use `${PWD}` instead of `$(pwd)`.

## Configuration

| Setting | Default | How to change it |
|---|---|---|
| Input file | `data/penguins.csv` | `--input PATH` |
| Output file | `output/summary.csv` | `--output PATH` |
| Input mount (optional) | `./data` → `/app/data` | `-v "$(pwd)/data:/app/data"` |
| Output mount (required to keep the result) | `./output` → `/app/output` | `-v "$(pwd)/output:/app/output"` |

The input CSV must have the columns `species`, `island`, and `body_mass_g`. If a column is
missing, the pipeline stops with an error.

## Output

The pipeline writes **`output/summary.csv`** on the host. It has one row for each species and island:

| Column | Meaning |
|---|---|
| `species` | Penguin species |
| `island` | Island in the Palmer Archipelago |
| `avg_body_mass_kg` | Average body mass in kilograms (3 decimals) |
| `penguin_count` | Number of valid penguins in the group |

**Expected output** (the same as `expected/summary.csv`):

```csv
species,island,avg_body_mass_kg,penguin_count
Adelie,Biscoe,3.71,44
Adelie,Dream,3.688,56
Adelie,Torgersen,3.706,51
Chinstrap,Dream,3.733,68
Gentoo,Biscoe,5.076,123
```

**Expected terminal output:**

```text
Run metrics
  Records read:        344
  Duplicates removed:  0
  Records rejected:    2 (missing or invalid body_mass_g)
  Valid records:       342
  Records written:     5 (summary rows)
  Elapsed time:        0.008 s
Saved summary to output/summary.csv
```

The elapsed time changes for each run.

## Tests

`tests/test_pipeline.py` has 7 pytest tests. They use `tests/sample_penguins.csv`, which has
7 rows: 4 valid penguins, 1 exact duplicate, 1 row with a missing body mass (`NA`), and
1 row with an invalid body mass (`abc`).

| Test | What it checks |
|---|---|
| `test_extract_reads_all_rows_and_fields` | Extract reads all 7 rows and the required columns. |
| `test_extract_rejects_file_missing_required_columns` | Extract gives an error if `body_mass_g` is missing. |
| `test_transform_computes_correct_kg_averages` | Duplicates are removed, and the kg averages and counts are correct. |
| `test_missing_and_invalid_body_mass_are_rejected` | The `NA` row and the `abc` row are rejected. |
| `test_load_writes_expected_fields_and_values` | Load writes the correct columns and values. |
| `test_complete_pipeline_produces_expected_summary` | The full pipeline gives the exact expected summary. |
| `test_run_pipeline_reports_correct_metrics` | The run metrics are correct. |

## Extra credit

| Item | Evidence |
|---|---|
| **Run metrics:** records read, rejected, and written, and the elapsed time | Printed by every run (see [Output](#output)). Tested by `test_run_pipeline_reports_correct_metrics`. |
| **Published image:** `ghcr.io/emelyguizado/penguins-etl:1.0.0` (also `:latest`), for `linux/amd64` and `linux/arm64` | See [Quick start](#quick-start-no-build). |
| **AWS EC2 run:** the published image ran on an Amazon Linux 2023 `t3.micro` (`x86_64`) instance | [`evidence/ec2-run.txt`](evidence/ec2-run.txt) (full terminal output, including the tests), [`evidence/ec2-summary.csv`](evidence/ec2-summary.csv) (the result file from EC2), and the screenshots below |

The multi-platform image was built and published with:

```bash
docker buildx build --platform linux/amd64,linux/arm64 \
  -t ghcr.io/emelyguizado/penguins-etl:1.0.0 \
  -t ghcr.io/emelyguizado/penguins-etl:latest --push .
```

**EC2 run (terminal):**

![Terminal on the EC2 instance: docker run from ghcr.io, run metrics, and output/summary.csv](evidence/ec2-run.png)

**EC2 instance (AWS console):**

![AWS console: instance i-0451b015c370cb968, t3.micro, Running](evidence/ec2-console.png)

## Project structure

```text
penguins-etl/
├── Dockerfile             # Recipe for the container image
├── .dockerignore          # Files that are not copied into the image
├── requirements.txt       # Pinned package versions (pandas, pytest)
├── src/
│   ├── __init__.py
│   └── pipeline.py        # extract(), clean(), summarize(), transform(), load(), run_pipeline()
├── tests/
│   ├── sample_penguins.csv
│   └── test_pipeline.py   # 7 pytest tests
├── data/penguins.csv      # Input data
├── expected/summary.csv   # Expected output for the full dataset
├── output/                # Results are written here (ignored by Git)
├── assets/architecture.svg
└── evidence/              # EC2 run evidence
```

## Credits

**Data**

- Horst AM, Hill AP, Gorman KB (2020). *palmerpenguins: Palmer Archipelago (Antarctica)
  penguin data.* R package version 0.1.0. <https://allisonhorst.github.io/palmerpenguins/>.
  doi: [10.5281/zenodo.3960218](https://doi.org/10.5281/zenodo.3960218). License: CC0 1.0.
- Original data: Gorman KB, Williams TD, Fraser WR (2014). Ecological sexual dimorphism and
  environmental variability within a community of Antarctic penguins (genus *Pygoscelis*).
  *PLoS ONE* 9(3): e90081. <https://doi.org/10.1371/journal.pone.0090081>.
  Palmer Station Antarctica LTER.

**Code and tools**

- [pandas](https://pandas.pydata.org/) (BSD 3-Clause License): data loading and transformation.
- [pytest](https://docs.pytest.org/) (MIT License): automated tests.
- [Docker Official Image `python:3.14-slim`](https://hub.docker.com/_/python): container base image.
- Development was assisted by Claude Code (Anthropic).

## License

The code in this repository is released under the [MIT License](LICENSE).
The data is released under CC0 1.0 by its authors.
