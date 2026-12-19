import math

FEATURE_COLUMNS = tuple(f"V{number}" for number in range(1, 29))


def validate_feature_map(features: dict[str, float] | None) -> dict[str, float] | None:
    if features is None:
        return None
    if set(features) != set(FEATURE_COLUMNS):
        raise ValueError("features must contain exactly V1 through V28")
    if any(not math.isfinite(value) for value in features.values()):
        raise ValueError("features must contain finite values")
    return features
