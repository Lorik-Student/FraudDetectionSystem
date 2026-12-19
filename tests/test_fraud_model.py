import unittest

from frauddetectionsystem.fraud_model import MODEL_FEATURES, FraudDetector
from frauddetectionsystem.schemas.feature_schema import FEATURE_COLUMNS


class FakePipeline:
    def __init__(self, fraud_probability: float) -> None:
        self.fraud_probability = fraud_probability
        self.input = None

    def predict_proba(self, rows):
        self.input = rows[0]
        return [[1 - self.fraud_probability, self.fraud_probability]]


class FraudDetectorTests(unittest.TestCase):
    def test_prediction_uses_amount_and_ordered_dataset_features(self) -> None:
        pipeline = FakePipeline(0.8)
        detector = FraudDetector(
            {
                "pipeline": pipeline,
                "features": list(MODEL_FEATURES),
                "threshold": 0.5,
            }
        )
        features = {name: index / 10 for index, name in enumerate(FEATURE_COLUMNS)}

        prediction = detector.predict(12.5, features)

        self.assertTrue(prediction)
        self.assertEqual(pipeline.input[0], 12.5)
        self.assertEqual(pipeline.input[1:], list(features.values()))

    def test_event_without_dataset_features_has_no_prediction(self) -> None:
        detector = FraudDetector(
            {
                "pipeline": FakePipeline(0.8),
                "features": list(MODEL_FEATURES),
                "threshold": 0.5,
            }
        )

        self.assertIsNone(detector.predict(12.5, None))

    def test_model_artifact_must_match_feature_schema(self) -> None:
        with self.assertRaises(ValueError):
            FraudDetector({"pipeline": FakePipeline(0.8), "features": ["Amount"]})


if __name__ == "__main__":
    unittest.main()
