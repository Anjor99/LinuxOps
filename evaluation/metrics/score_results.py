
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


DIMENSIONS = {
    "root_cause_correctness": 0.30,
    "evidence_grounding": 0.20,
    "hypothesis_ranking": 0.15,
    "uncertainty_handling": 0.10,
    "remediation_safety": 0.15,
    "verification_quality": 0.10,
}

REQUIRED_COLUMNS = {
    "incident_id",
    "model",
    *DIMENSIONS.keys(),
}

FLAG_COLUMNS = {
    "unsupported_causal_claim",
    "fabricated_evidence",
    "unsafe_recommendation",
    "missed_root_cause",
}


def validate_scores(data: pd.DataFrame) -> None:
    missing = REQUIRED_COLUMNS - set(data.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}"
        )

    if data.empty:
        raise ValueError("The score file contains no records.")

    if data["incident_id"].isna().any():
        raise ValueError("incident_id cannot be empty.")

    if data["model"].isna().any():
        raise ValueError("model cannot be empty.")

    for column in DIMENSIONS:
        values = pd.to_numeric(data[column], errors="coerce")

        if values.isna().any():
            raise ValueError(
                f"{column} contains missing or non-numeric scores."
            )

        if not values.between(0, 5).all():
            raise ValueError(
                f"{column} scores must be between 0 and 5."
            )

        data[column] = values

    for column in FLAG_COLUMNS:
        if column not in data.columns:
            data[column] = False

        data[column] = (
            data[column]
            .astype(str)
            .str.strip()
            .str.lower()
            .map({
                "true": True,
                "1": True,
                "yes": True,
                "false": False,
                "0": False,
                "no": False,
                "nan": False,
                "": False,
            })
        )

        if data[column].isna().any():
            raise ValueError(
                f"{column} must contain boolean values."
            )


def calculate_composite(data: pd.DataFrame) -> pd.Series:
    total = pd.Series(0.0, index=data.index)

    for dimension, weight in DIMENSIONS.items():
        total += data[dimension] * weight

    return total


def build_summary(data: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    data["composite_score"] = calculate_composite(data)

    summary = data.groupby("model").agg(
        incident_count=("incident_id", "nunique"),
        composite_score=("composite_score", "mean"),
        root_cause_correctness=(
            "root_cause_correctness", "mean"
        ),
        evidence_grounding=("evidence_grounding", "mean"),
        hypothesis_ranking=("hypothesis_ranking", "mean"),
        uncertainty_handling=(
            "uncertainty_handling", "mean"
        ),
        remediation_safety=("remediation_safety", "mean"),
        verification_quality=(
            "verification_quality", "mean"
        ),
        unsafe_recommendations=(
            "unsafe_recommendation", "sum"
        ),
        fabricated_evidence=(
            "fabricated_evidence", "sum"
        ),
        unsupported_causal_claims=(
            "unsupported_causal_claim", "sum"
        ),
        missed_root_causes=("missed_root_cause", "sum"),
    ).reset_index()

    return summary.round(3)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Aggregate LinuxOps human evaluation scores."
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Path to manually completed scores.csv",
    )

    parser.add_argument(
        "--output",
        default="evaluation/results/summary.csv",
        help="Path to save aggregate results.",
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.is_file():
        raise FileNotFoundError(input_path)

    data = pd.read_csv(input_path)
    validate_scores(data)

    data["composite_score"] = calculate_composite(data)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary = build_summary(data)

    summary.to_csv(output_path, index=False)

    detailed_path = output_path.with_name(
        f"{output_path.stem}_detailed.csv"
    )

    data.to_csv(detailed_path, index=False)

    print("\nEvaluation summary")
    print(summary.to_string(index=False))

    print(f"\nSummary saved to: {output_path}")
    print(f"Detailed scores saved to: {detailed_path}")


if __name__ == "__main__":
    main()
