# Customer Profitability Scoring Framework

This project builds a transparent customer profitability ranking model for the American Express Campus Challenge 2026 Strategy Track, Round 1.

The goal is to score premium cardmembers by estimated issuer profitability using only the variables provided in the competition dataset. The final approach ranks customers using a sparse revenue-cost-risk equation built from spend, revolve balance, risk, cancellation, and benefit-utilization fields.

## What Is Included

- `src/build_submission.py`: reproducible scoring and Excel submission pipeline
- `docs/modeling_strategy.md`: business logic, assumptions, and validation approach
- `requirements.txt`: Python dependencies

Raw competition data, problem statements, templates, generated submissions, and leaderboard experiment files are intentionally excluded from GitHub.

## Method Summary

The model estimates profitability as:

```text
profitability = revenue proxies - risk costs - collection/cancellation costs - benefit costs
```

The final public-leaderboard candidate used existing fields only, with no external data, labels, interaction features, row additions, or identifier leakage. Scores are monotonic-rescaled to a `0-1000` prediction range after ranking, preserving the same customer order.

## Usage

Place the competition files locally at the project root:

```text
data.csv
r1_submission_template.xlsx
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Generate the submission workbook:

```bash
python src/build_submission.py \
  --data data.csv \
  --template r1_submission_template.xlsx \
  --output outputs/final_submission.xlsx \
  --predictions outputs/final_predictions.csv
```

The script writes:

- a two-column predictions CSV
- a completed Excel workbook matching the competition template
- a validation summary with top-quintile diagnostics

## Notes

This repository is for portfolio and reproducibility purposes. Competition-provided files are not redistributed.
