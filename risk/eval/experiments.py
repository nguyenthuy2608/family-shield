"""Fill the `result` column of reports/experiments.csv for a run (keep / revert / baseline)."""
import csv
import sys
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "reports" / "experiments.csv"


def set_result(run_id: str, result: str) -> None:
    rows = list(csv.DictReader(PATH.open(encoding="utf-8")))
    hit = [r for r in rows if r["run_id"] == run_id]
    if not hit:
        raise SystemExit(f"run {run_id} not found")
    hit[0]["result"] = result
    with PATH.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    set_result(sys.argv[1], sys.argv[2])
