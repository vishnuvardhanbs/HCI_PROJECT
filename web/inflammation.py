"""Exploratory association between counts and clinician-recorded inflammation."""

import csv
import math
from functools import lru_cache
from pathlib import Path

from sklearn.linear_model import LogisticRegression

POSITIVE_GRADES = {"0.5+", "1+", "2+", "3+", "4+"}
DEFAULT_REFERENCE = Path(__file__).resolve().parents[2] / "datasets" / "dataset5_42_eyes_2022.csv"


@lru_cache(maxsize=2)
def fit_reference(path, modified_ns):
    """Fit one predictor, log(1 + count), with L2 regularization."""
    rows = {}
    with path.open(newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            eye = row["eye"].strip()
            grade = row["doctor_grade"].strip()
            count = int(row["machine_count"])
            if not eye or grade not in POSITIVE_GRADES | {"0"} or count < 0:
                raise ValueError("Invalid eye ID, grade, or count in the reference CSV.")
            observation = (count, int(grade in POSITIVE_GRADES))
            if eye in rows and rows[eye] != observation:
                raise ValueError("Conflicting observations for an eye in the reference CSV.")
            rows[eye] = observation

    counts, labels = zip(*rows.values())
    model = LogisticRegression(solver="lbfgs")
    model.fit([[math.log1p(count)] for count in counts], labels)
    return model, min(counts), max(counts), len(rows), sum(labels)


def reference_score(cell_count, path=DEFAULT_REFERENCE):
    try:
        model, minimum, maximum, eyes, positives = fit_reference(
            path, path.stat().st_mtime_ns
        )
    except (OSError, ValueError, KeyError, csv.Error):
        return {"reason": "The reference count-and-grade data are unavailable or invalid."}

    if not minimum <= cell_count <= maximum:
        return {"reason": f"Count is outside the reference data range ({minimum}–{maximum})."}

    probability = model.predict_proba([[math.log1p(cell_count)]])[0, 1]
    return {"probability": float(probability), "reference_eyes": eyes, "positive_eyes": positives}
