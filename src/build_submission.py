from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment


FEATURES = [f"f{i}" for i in range(1, 24)]
REQUIRED_COLUMNS = ["id", *FEATURES]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the Round 1 customer profitability submission."
    )
    parser.add_argument("--data", type=Path, required=True, help="Path to data.csv")
    parser.add_argument(
        "--template",
        type=Path,
        required=True,
        help="Path to r1_submission_template.xlsx",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("outputs/final_submission.xlsx"),
        help="Output Excel workbook path",
    )
    parser.add_argument(
        "--predictions",
        type=Path,
        default=Path("outputs/final_predictions.csv"),
        help="Output predictions CSV path",
    )
    parser.add_argument(
        "--validation",
        type=Path,
        default=Path("outputs/validation_summary.csv"),
        help="Output validation summary CSV path",
    )
    return parser.parse_args()


def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig")
    if list(df.columns) != REQUIRED_COLUMNS:
        raise ValueError(f"Unexpected columns: {list(df.columns)}")
    if not df["id"].is_unique:
        raise ValueError("The id column must be unique.")
    return df


def impute_for_scoring(df: pd.DataFrame) -> pd.DataFrame:
    x = df.copy()
    for column in FEATURES:
        if column == "f11":
            x[column] = x[column].fillna(x[column].median())
        else:
            x[column] = x[column].fillna(0)
    return x


def raw_profitability_score(x: pd.DataFrame) -> pd.Series:
    spend_terms = 1.05 * (
        0.025 * x["f5"]
        + 0.021 * x["f6"]
        + 0.023 * x["f7"]
        + 0.024 * x["f8"]
        + 0.027 * x["f9"]
        + 0.026 * x["f10"]
    )
    benefit_costs = 40 * x["f13"] + x["f14"] + 15 * x["f15"] + x["f16"]
    return (
        0.295 * x["f1"]
        + spend_terms
        - 14000 * x["f11"]
        - 400 * x["f2"]
        - 3000 * x["f3"]
        - benefit_costs
    )


def rescale_0_1000(score: pd.Series) -> np.ndarray:
    values = score.to_numpy(dtype=float)
    min_score = values.min()
    max_score = values.max()
    if max_score == min_score:
        raise ValueError("Cannot rescale a constant score.")
    return 1000 * (values - min_score) / (max_score - min_score)


def build_predictions(df: pd.DataFrame) -> pd.DataFrame:
    x = impute_for_scoring(df)
    score = raw_profitability_score(x)
    return pd.DataFrame(
        {
            "ID": df["id"].astype(int),
            "Prediction": np.round(rescale_0_1000(score), 10),
            "raw_score": score,
        }
    )


def framework_text() -> dict[str, str]:
    equation = (
        "Score = 0.295*f1 + 1.05*(0.025*f5 + 0.021*f6 + 0.023*f7 "
        "+ 0.024*f8 + 0.027*f9 + 0.026*f10) - 14000*f11 - 400*f2 "
        "- 3000*f3 - (40*f13 + f14 + 15*f15 + f16). Prediction is a "
        "monotonic 0-1000 rescale of Score."
    )
    return {
        "Variables Used": (
            "f1, f2, f3, f5, f6, f7, f8, f9, f10, f11, f13, f14, f15, f16. "
            "Identifier id is used only to map predictions back to customers."
        ),
        "Profitability Equation": equation,
        "Prediction Logic": (
            "All customers are scored with the same profitability equation. "
            "Higher predictions indicate higher estimated issuer profitability."
        ),
        "Variable Selection Logic": (
            "The selected variables map directly to issuer economics: revolve "
            "balance, transaction spend, risk, cancellation behavior, collection "
            "friction, and explicit benefit costs."
        ),
        "Coefficient/Weight Derivation": (
            "Weights were calibrated through business-prior reasoning and "
            "leaderboard-guided sensitivity tests around spend, revolve, risk, "
            "collection, and benefit-cost terms."
        ),
        "Feature Transformations": (
            "Only existing variables are used. Missing spend, monetary, and "
            "benefit values are treated as 0. Missing f11 risk is median-imputed. "
            "The final prediction is a monotonic rescale of the raw score."
        ),
        "Business Logic": (
            "A profitable premier cardmember should generate high spend and "
            "revolve economics while avoiding elevated risk, cancellation, "
            "collection friction, and benefit cost disproportionate to revenue."
        ),
        "Assumptions": (
            "The hidden profitability target is assumed to reflect issuer "
            "economics over the last 12 months. No external data, supervised "
            "labels, synthetic rows, interaction features, ratios, or "
            "identifier-derived variables are used."
        ),
        "Validation Approach": (
            "Validation used top-quintile profile checks, stability checks from "
            "local coefficient perturbations, and public leaderboard feedback "
            "from constrained candidate submissions."
        ),
        "Additional Notes (Optional)": (
            "The framework is intentionally transparent: every term corresponds "
            "to revenue, cost, risk, or retention economics, and the final scale "
            "preserves the exact profitability ranking."
        ),
    }


def build_validation_summary(df: pd.DataFrame, predictions: pd.DataFrame) -> pd.DataFrame:
    x = impute_for_scoring(df)
    top_mask = predictions["raw_score"] >= predictions["raw_score"].quantile(0.8)
    rows = []
    for feature in FEATURES:
        rows.append(
            {
                "feature": feature,
                "missing_pct": round(df[feature].isna().mean() * 100, 4),
                "population_mean": x[feature].mean(),
                "top20_mean": x.loc[top_mask, feature].mean(),
                "population_median": x[feature].median(),
                "top20_median": x.loc[top_mask, feature].median(),
            }
        )
    return pd.DataFrame(rows)


def write_workbook(template: Path, output: Path, predictions: pd.DataFrame) -> None:
    workbook = load_workbook(template)
    sheet = workbook["Predictions"]
    sheet.cell(row=1, column=1, value="ID")
    sheet.cell(row=1, column=2, value="Prediction")
    for row_number, (identifier, value) in enumerate(
        predictions[["ID", "Prediction"]].itertuples(index=False, name=None),
        start=2,
    ):
        sheet.cell(row=row_number, column=1, value=int(identifier))
        sheet.cell(row=row_number, column=2, value=float(value))

    framework_sheet = workbook["Profitability Framework"]
    section_rows = {
        framework_sheet.cell(row=row, column=1).value: row
        for row in range(1, framework_sheet.max_row + 1)
    }
    for section, response in framework_text().items():
        row = section_rows.get(section)
        if row is None:
            continue
        cell = framework_sheet.cell(row=row, column=2, value=response)
        cell.alignment = Alignment(wrap_text=True, vertical="top")

    framework_sheet.column_dimensions["A"].width = 34
    framework_sheet.column_dimensions["B"].width = 120
    for row in range(1, framework_sheet.max_row + 1):
        framework_sheet.row_dimensions[row].height = 90

    output.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output)


def main() -> None:
    args = parse_args()
    df = load_data(args.data)
    predictions = build_predictions(df)

    args.predictions.parent.mkdir(parents=True, exist_ok=True)
    args.validation.parent.mkdir(parents=True, exist_ok=True)
    predictions[["ID", "Prediction"]].to_csv(args.predictions, index=False)
    build_validation_summary(df, predictions).to_csv(args.validation, index=False)
    write_workbook(args.template, args.output, predictions)

    top_count = int((predictions["raw_score"] >= predictions["raw_score"].quantile(0.8)).sum())
    print(f"Rows scored: {len(predictions):,}")
    print(f"Top-20 rows: {top_count:,}")
    print(f"Wrote predictions: {args.predictions}")
    print(f"Wrote validation: {args.validation}")
    print(f"Wrote workbook: {args.output}")


if __name__ == "__main__":
    main()
