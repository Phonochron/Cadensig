"""Check the archived CMU Shift.r timing identities using aggregate counts only."""

import csv
import hashlib
import io
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def main():
    project = yaml.safe_load((ROOT / "configs/project.yaml").read_bytes())
    dataset = project["dataset"]
    lock = json.loads((ROOT / "configs/evaluation_lock.json").read_bytes())
    raw = (ROOT / dataset["path"]).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != dataset["sha256"] or digest != lock["dataset_sha256"]:
        raise ValueError("CMU CSV does not match the archived dataset.")
    csv_rows = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    if csv_rows.fieldnames != [
        "subject",
        "sessionIndex",
        "rep",
        *lock["feature_names"],
    ]:
        raise ValueError("CMU CSV does not match the archived feature schema.")

    chords = [("five", "Shift.r"), ("Shift.r", "o")]
    maximum = dict.fromkeys(chords, 0.0)
    count = 0
    for row in csv_rows:
        count += 1
        for left, right in chords:
            dd = float(row[f"DD.{left}.{right}"])
            hold = float(row[f"H.{left}"])
            ud = float(row[f"UD.{left}.{right}"])
            maximum[left, right] = max(maximum[left, right], abs(dd - hold - ud))

    if count != dataset["expected"]["rows"]:
        raise ValueError("Unexpected number of CMU rows.")
    tolerance = dataset["timing_tolerance_seconds"]
    for (left, right), residual in maximum.items():
        if residual > tolerance:
            raise ValueError(
                f"Timing residual exceeds R2 tolerance for {left} to {right}."
            )
        print(
            f"{left} to {right}: {count:,} rows, maximum |DD - H - UD|={residual:.3e} s"
        )
    print("Computed columns do not identify the underlying Shift or R event edges.")


if __name__ == "__main__":
    main()
