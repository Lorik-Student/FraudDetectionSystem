"""Train, evaluate, and save the selected Logistic Regression baseline."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .dataset_producer import read_rows, to_event
from .fraud_model import MODEL_FEATURES
from .schemas.feature_schema import FEATURE_COLUMNS

RANDOM_STATE = 42
TEST_SIZE = 0.2
VALIDATION_SIZE_WITHIN_TRAINING = 0.125


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_training_data(csv_path: Path) -> tuple[np.ndarray, np.ndarray, int, int]:
    feature_rows = []
    labels = []
    source_rows = rejected_rows = 0
    for row_number, row in read_rows(csv_path):
        source_rows += 1
        try:
            event = to_event(row, row_number)
        except (KeyError, TypeError, ValueError, OverflowError):
            rejected_rows += 1
            continue
        feature_rows.append(
            [event["amount"], *(event["features"][name] for name in FEATURE_COLUMNS)]
        )
        labels.append(int(event["actual_is_fraud"]))

    if not labels or len(set(labels)) != 2:
        raise ValueError("training data must contain valid rows from both classes")
    return (
        np.asarray(feature_rows, dtype=np.float64),
        np.asarray(labels, dtype=np.int8),
        source_rows,
        rejected_rows,
    )


def new_pipeline():
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=RANDOM_STATE,
        ),
    )


def train_and_evaluate(
    csv_path: Path,
    artifact_path: Path,
    report_path: Path,
) -> dict:
    features, labels, source_rows, rejected_rows = load_training_data(csv_path)
    train_validation_x, test_x, train_validation_y, test_y = train_test_split(
        features,
        labels,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=labels,
    )
    train_x, validation_x, train_y, validation_y = train_test_split(
        train_validation_x,
        train_validation_y,
        test_size=VALIDATION_SIZE_WITHIN_TRAINING,
        random_state=RANDOM_STATE + 1,
        stratify=train_validation_y,
    )

    evaluation_model = new_pipeline()
    evaluation_model.fit(train_x, train_y)
    validation_probability = evaluation_model.predict_proba(validation_x)[:, 1]
    validation_precision, validation_recall, thresholds = precision_recall_curve(
        validation_y, validation_probability
    )
    validation_f1 = (
        2 * validation_precision[:-1] * validation_recall[:-1]
        / (validation_precision[:-1] + validation_recall[:-1] + 1e-12)
    )
    best_f1_index = int(np.flatnonzero(validation_f1 == validation_f1.max())[-1])
    threshold = float(thresholds[best_f1_index])

    fraud_probability = evaluation_model.predict_proba(test_x)[:, 1]
    predictions = fraud_probability >= threshold
    default_predictions = fraud_probability >= 0.5
    matrix = confusion_matrix(test_y, predictions, labels=[0, 1])
    default_matrix = confusion_matrix(test_y, default_predictions, labels=[0, 1])
    report = {
        "source": "OpenML 1597 (ULB / Worldline)",
        "source_sha256": sha256_file(csv_path),
        "scikit_learn_version": sklearn.__version__,
        "model": "StandardScaler + LogisticRegression(class_weight=balanced)",
        "features": list(MODEL_FEATURES),
        "source_rows": source_rows,
        "valid_rows": len(labels),
        "rejected_rows": rejected_rows,
        "class_counts": {str(label): count for label, count in sorted(Counter(labels).items())},
        "split": {
            "method": "stratified 70/10/20 train/validation/test split",
            "test_size": TEST_SIZE,
            "random_state": RANDOM_STATE,
            "validation_random_state": RANDOM_STATE + 1,
            "train_rows": len(train_y),
            "validation_rows": len(validation_y),
            "test_rows": len(test_y),
            "test_fraud_rows": int(test_y.sum()),
        },
        "threshold_selection": {
            "method": "maximize fraud-class F1 on validation set",
            "threshold": threshold,
            "validation_rows": len(validation_y),
            "validation_fraud_rows": int(validation_y.sum()),
            "validation_f1": float(validation_f1[best_f1_index]),
        },
        "test_metrics_at_default_threshold_0_5": {
            "fraud_precision": float(
                precision_score(test_y, default_predictions, zero_division=0)
            ),
            "fraud_recall": float(
                recall_score(test_y, default_predictions, zero_division=0)
            ),
            "confusion_matrix_tn_fp_fn_tp": default_matrix.ravel().astype(int).tolist(),
        },
        "metrics": {
            "fraud_precision": float(precision_score(test_y, predictions, zero_division=0)),
            "fraud_recall": float(recall_score(test_y, predictions, zero_division=0)),
            "fraud_f1": float(f1_score(test_y, predictions, zero_division=0)),
            "average_precision": float(average_precision_score(test_y, fraud_probability)),
            "roc_auc": float(roc_auc_score(test_y, fraud_probability)),
            "confusion_matrix_tn_fp_fn_tp": matrix.ravel().astype(int).tolist(),
        },
    }

    final_model = new_pipeline()
    final_model.fit(features, labels)
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "pipeline": final_model,
            "features": list(MODEL_FEATURES),
        "threshold": threshold,
            "source_sha256": report["source_sha256"],
            "scikit_learn_version": sklearn.__version__,
        },
        artifact_path,
        compress=3,
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, nargs="?", default=Path("data/raw/creditcard.csv"))
    parser.add_argument(
        "--artifact", type=Path, default=Path("model_artifacts/fraud_logistic_regression.joblib")
    )
    parser.add_argument(
        "--report", type=Path, default=Path("docs/model-evaluation.json")
    )
    arguments = parser.parse_args()
    report = train_and_evaluate(arguments.csv_path, arguments.artifact, arguments.report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
