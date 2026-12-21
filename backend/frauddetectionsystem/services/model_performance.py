"""Read the real held-out evaluation report generated during model training."""

import json
import os
from pathlib import Path
from typing import Any


def load_model_performance() -> dict[str, Any]:
    report_path = Path(
        os.getenv("MODEL_REPORT_PATH", "docs/model-evaluation.json")
    )
    with report_path.open(encoding="utf-8") as report_file:
        return json.load(report_file)
