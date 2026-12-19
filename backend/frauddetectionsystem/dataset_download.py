"""Download OpenML 1597 and convert its ARFF file to the pipeline CSV."""

import csv
import re
import shutil
from pathlib import Path
from urllib.request import urlopen

SOURCE_URL = "https://openml.org/data/v1/download/1673544/creditcard.arff"


def convert_arff(source_path: Path, csv_path: Path) -> int:
    columns: list[str] = []
    row_count = 0
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    with source_path.open(encoding="utf-8") as source, csv_path.open(
        "w", newline="", encoding="utf-8"
    ) as output:
        writer = csv.writer(output)
        in_data = False
        for line in source:
            line = line.strip()
            if not line or line.startswith("%"):
                continue
            if not in_data:
                if match := re.match(
                    r"@attribute\s+(?:'([^']+)'|\"([^\"]+)\"|(\S+))\s+",
                    line,
                    re.IGNORECASE,
                ):
                    columns.append(next(group for group in match.groups() if group))
                elif line.lower() == "@data":
                    if not columns:
                        raise ValueError("ARFF file has no attributes")
                    writer.writerow(columns)
                    in_data = True
                continue

            row = next(csv.reader([line]))
            if len(row) != len(columns):
                raise ValueError(f"ARFF row {row_count + 1} has an unexpected column count")
            row = [
                value[1:-1]
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\""
                else value
                for value in row
            ]
            writer.writerow(row)
            row_count += 1

    if not in_data or row_count == 0:
        raise ValueError("ARFF file has no data rows")
    return row_count


def download_dataset(csv_path: Path) -> int:
    arff_path = csv_path.with_suffix(".arff")
    arff_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urlopen(SOURCE_URL, timeout=60) as response, arff_path.open("wb") as output:
            shutil.copyfileobj(response, output)
        return convert_arff(arff_path, csv_path)
    finally:
        arff_path.unlink(missing_ok=True)


if __name__ == "__main__":
    path = Path("data/raw/creditcard.csv")
    count = download_dataset(path)
    print(f"Downloaded and converted {count} source rows to {path}.")
