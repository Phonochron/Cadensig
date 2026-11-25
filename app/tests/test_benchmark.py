import csv
import json

import numpy as np
import pytest
import torch

from app.schemas import Attempt
from app.services.inference import verified_bytes

pytestmark = pytest.mark.r5


def test_reference_population(r5_bench, r5_root):
    bench = r5_bench
    with np.load(
        r5_root / "data/processed/test_unscaled.npz", allow_pickle=False
    ) as data:
        ids, sessions, reps = (data[k] for k in ("subject", "sessionIndex", "rep"))
        assert len(bench.identities) == 8
        assert len(bench.probes) == 1600
        assert set(bench.probes) == set(
            zip(ids[sessions >= 5], sessions[sessions >= 5], reps[sessions >= 5])
        )
        for name, reference in bench.references.items():
            enrolled = data["features"][(ids == name) & (sessions <= 4)]
            assert len(enrolled) == 200
            enc = bench.engine.encode(enrolled).mean(dim=0)
            torch.testing.assert_close(reference, enc / enc.norm(), rtol=0, atol=1e-6)
            assert abs(float(reference.norm()) - 1) < 1e-6


def test_frozen_trials(r5_bench, r5_root):
    bench = r5_bench
    directory = r5_root / "artifacts/metrics/R5_final"
    summary = json.loads((directory / "evaluation_summary.json").read_bytes())
    name = "B0_test_trials.csv"
    raw = verified_bytes(directory / name, summary["artifact_sha256"][name])
    rows = list(csv.DictReader(raw.decode("utf-8").splitlines()))
    assert len(rows) == 12_800
    # Fixed stride covers both labels. Include the closest score to stress the decision boundary.
    selection = rows[::127] + [
        min(rows, key=lambda r: abs(float(r["similarity"]) - bench.info.threshold))
    ]
    differences = []
    switches = 0
    for row in selection:
        genuine = row["claimed_subject"] == row["probe_subject"]
        req = Attempt(
            claimed=row["claimed_subject"],
            probe=row["probe_subject"],
            session=int(row["probe_session"]),
            repetition=int(row["probe_rep"]),
            scenario="genuine" if genuine else "impostor",
        )
        result = bench.verify(req)
        differences.append(abs(result.similarity - float(row["similarity"])))
        switches += result.accepted != (row["accepted"] == "True")
        assert result.genuine == genuine
        assert result.correct == (result.accepted == genuine)
        assert bench.verify(req) == result
    print(
        f"{len(selection)} frozen trials, max score delta {max(differences):.12g}, decision changes {switches}"
    )
    assert max(differences) <= 1e-6 and switches == 0


def test_archived_evidence_and_hard_cases(r5_client, r5_root):
    response = r5_client.get("/api/benchmark/summary")
    assert response.status_code == 200
    evidence = response.json()
    assert sum(evidence["genuine_bins"]) == 1600
    assert sum(evidence["impostor_bins"]) == 11_200
    assert sum(row["false_accepts"] for row in evidence["subject_errors"]) == 1591
    assert sum(row["false_rejects"] for row in evidence["subject_errors"]) == 129
    assert evidence["intervals"]["far"]["lower"] == pytest.approx(0.08598214)

    trials = r5_root / "artifacts/metrics/R5_final/B0_test_trials.csv"
    with trials.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert set(evidence["hard_cases"]) == {"false_accept", "false_reject"}
    for kind, attempt in evidence["hard_cases"].items():
        original = next(
            row
            for row in rows
            if (
                row["claimed_subject"],
                row["probe_subject"],
                int(row["probe_session"]),
                int(row["probe_rep"]),
            )
            == (
                attempt["claimed"],
                attempt["probe"],
                attempt["session"],
                attempt["repetition"],
            )
        )
        result = r5_client.post("/api/benchmark/verify", json=attempt)
        assert result.status_code == 200
        replay = result.json()
        assert original["error_type"] == kind
        assert not replay["correct"]
        assert replay["accepted"] == (kind == "false_accept")
        assert replay["similarity"] == pytest.approx(
            float(original["similarity"]), abs=1e-6
        )
        print(kind, attempt, replay["similarity"])
