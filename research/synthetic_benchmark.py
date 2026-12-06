"""Deterministic synthetic-only benchmark to smoke-test the research model pipeline.

This is a software validation fixture, NOT a human dataset or thesis result.
No real participant data is read, downloaded, stored, or inferred.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GroupShuffleSplit, GridSearchCV, StratifiedGroupKFold

from research.feature_engineering import FEATURES, prepare_samples
from research.model_lab import model_specs

SEED = 2026
PARTICIPANTS = 150
DAYS_PER_PARTICIPANT = 16


def make_synthetic_cohort(
    participants: int = PARTICIPANTS,
    days: int = DAYS_PER_PARTICIPANT,
    seed: int = SEED,
) -> pd.DataFrame:
    """Create simulated daily rows with an explicit synthetic provenance flag."""
    if participants < 30 or days < 8:
        raise ValueError("Use at least 30 simulated participants and 8 days.")
    rng = np.random.default_rng(seed)
    rows: list[dict] = []
    start = pd.Timestamp("2026-01-01")
    for person in range(participants):
        participant_id = f"SYNTHETIC-{person + 1:04d}"
        person_effect = float(rng.normal(0, 0.30))
        mood = int(np.clip(np.rint(3 + person_effect + rng.normal(0, 0.45)), 1, 5))
        for day_index in range(days):
            stress = int(np.clip(np.rint(rng.normal(3.0, 1.0)), 1, 5))
            sleep = float(np.clip(rng.normal(7.1 - 0.32 * (stress - 3), 0.9), 3.5, 10.0))
            exercise = int(np.clip(np.rint(rng.gamma(2.0, 13.0)), 0, 120))
            date = start + pd.Timedelta(days=day_index)
            rows.append({
                "participant_id": participant_id,
                "date": date.date().isoformat(),
                "mood": mood,
                "sleep_hours": round(sleep, 2),
                "exercise_min": exercise,
                "stress": stress,
                "synthetic": True,
            })
            if day_index < days - 1:
                simulated_next = (
                    3.0
                    + 0.50 * (mood - 3)
                    + 0.22 * (sleep - 7)
                    + 0.006 * (exercise - 20)
                    - 0.27 * (stress - 3)
                    + person_effect
                    + rng.normal(0, 0.78)
                )
                mood = int(np.clip(np.rint(simulated_next), 1, 5))
    return pd.DataFrame(rows)


def run_benchmark() -> dict:
    raw = make_synthetic_cohort()
    if not raw["synthetic"].all():
        raise AssertionError("Synthetic benchmark must contain only synthetic rows.")
    pairs = prepare_samples(raw)
    participant_ids = pairs["participant_id"].drop_duplicates().to_numpy()
    train_idx, test_idx = next(
        GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42).split(
            pairs[FEATURES], pairs["target"], groups=pairs["participant_id"]
        )
    )
    train, test = pairs.iloc[train_idx].copy(), pairs.iloc[test_idx].copy()
    if set(train["participant_id"]) & set(test["participant_id"]):
        raise AssertionError("Participant leakage detected.")
    if train["target"].nunique() < 3 or test["target"].nunique() < 3:
        raise ValueError("Synthetic fixture must contain at least three target classes in each split.")

    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    majority = int(train["target"].mode().iloc[0])
    baseline = np.full(len(test), majority, dtype=int)
    results = {}
    for name, (pipeline, parameters) in model_specs().items():
        search = GridSearchCV(
            pipeline,
            parameters,
            cv=cv,
            scoring="f1_macro",
            n_jobs=1,
            error_score="raise",
        )
        search.fit(train[FEATURES], train["target"], groups=train["participant_id"])
        model = search.best_estimator_
        predicted = model.predict(test[FEATURES])
        one_row = test[FEATURES].iloc[[0]]
        started = perf_counter()
        for _ in range(30):
            model.predict(one_row)
        latency_ms = (perf_counter() - started) * 1000 / 30
        results[name] = {
            "accuracy": round(float(accuracy_score(test["target"], predicted)), 4),
            "macro_f1": round(float(f1_score(test["target"], predicted, average="macro", zero_division=0)), 4),
            "five_fold_group_cv_macro_f1": round(float(search.best_score_), 4),
            "single_row_inference_ms": round(float(latency_ms), 3),
            "majority_baseline_accuracy": round(float(accuracy_score(test["target"], baseline)), 4),
            "best_parameters": search.best_params_,
        }

    return {
        "status": "completed_synthetic_pipeline_smoke_test",
        "research_result": False,
        "data_origin": "fully_simulated_synthetic_fixture",
        "warning": (
            "These metrics only verify that the code pipeline executes on simulated data. "
            "They are NOT real-user results, NOT clinical performance, and must NOT be reported "
            "as thesis model accuracy or used to select a production model."
        ),
        "seed": SEED,
        "raw_synthetic_records": int(len(raw)),
        "simulated_participants": int(raw["participant_id"].nunique()),
        "days_per_simulated_participant": DAYS_PER_PARTICIPANT,
        "consecutive_next_day_pairs": int(len(pairs)),
        "train_participants": int(train["participant_id"].nunique()),
        "test_participants": int(test["participant_id"].nunique()),
        "train_pairs": int(len(train)),
        "test_pairs": int(len(test)),
        "participant_overlap": int(len(set(train["participant_id"]) & set(test["participant_id"]))),
        "features": FEATURES,
        "target": "next_calendar_day_mood_1_to_5",
        "split": "80/20 participant-group holdout; test participants never appear in training",
        "cross_validation": "5-fold StratifiedGroupKFold grouped by participant",
        "models": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = run_benchmark()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "research_result": report["research_result"],
        "raw_synthetic_records": report["raw_synthetic_records"],
        "simulated_participants": report["simulated_participants"],
        "test_participants": report["test_participants"],
        "participant_overlap": report["participant_overlap"],
        "models": report["models"],
        "warning": report["warning"],
    }, indent=2))


if __name__ == "__main__":
    main()
