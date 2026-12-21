"""Load the trained fraud model and score dataset-compatible events."""

import os
from pathlib import Path
from typing import Any

import joblib

from .schemas.feature_schema import FEATURE_COLUMNS

MODEL_FEATURES = ("Amount", *FEATURE_COLUMNS)
MODEL_PATH = Path("model_artifacts/fraud_logistic_regression.joblib")


class FraudDetector:
    def __init__(self, artifact: dict[str, Any]) -> None:
        if tuple(artifact.get("features", ())) != MODEL_FEATURES:
            raise ValueError("fraud model feature schema does not match the application")
        self.pipeline = artifact["pipeline"]
        self.threshold = float(artifact["threshold"])

    @classmethod
    def load(cls, path: Path | None = None) -> "FraudDetector":
        model_path = path or Path(os.getenv("FRAUD_MODEL_PATH", str(MODEL_PATH)))
        return cls(joblib.load(model_path))

    def predict(self, amount: float, features: dict[str, float] | None) -> bool | None:
        score = self.score(amount, features)
        return None if score is None else bool(score >= self.threshold)

    def score(self, amount: float, features: dict[str, float] | None) -> float | None:
        if features is None:
            return None
        row = [[amount, *(features[name] for name in FEATURE_COLUMNS)]]
        return float(self.pipeline.predict_proba(row)[0][1])
