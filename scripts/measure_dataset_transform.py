from pathlib import Path
from time import perf_counter

from frauddetectionsystem.dataset_producer import read_rows, to_event


def main() -> None:
    started = perf_counter()
    valid = rejected = 0
    for row_number, row in read_rows(Path("data/raw/creditcard.csv")):
        try:
            to_event(row, row_number)
        except (KeyError, TypeError, ValueError, OverflowError):
            rejected += 1
        else:
            valid += 1

    elapsed = perf_counter() - started
    total = valid + rejected
    print(
        f"rows={total} valid={valid} rejected={rejected} "
        f"seconds={elapsed:.3f} rows_per_second={total / elapsed:.0f}"
    )


if __name__ == "__main__":
    main()
