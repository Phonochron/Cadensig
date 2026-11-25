"""Aggregate the saved R5 B0 results without returning trial-level data."""

import csv

import numpy as np

from app.schemas import Attempt, Evidence, Interval, SubjectErrors
from app.services.inference import verified_bytes


def load_evidence(directory, hashes, identities, threshold):
    def rows(name):
        raw = verified_bytes(directory / name, hashes[name])
        return csv.DictReader(raw.decode("utf-8").splitlines())

    scores = {"genuine": [], "impostor": []}
    hard_cases = {}
    errors = {identity: SubjectErrors(identity=identity) for identity in identities}
    for row in rows("B0_test_trials.csv"):
        claimed, probe = row["claimed_subject"], row["probe_subject"]
        genuine = claimed == probe
        scenario = "genuine" if genuine else "impostor"
        score = float(row["similarity"])
        accepted = score >= threshold
        if (
            not -1 <= score <= 1
            or float(row["threshold"]) != threshold
            or row["accepted"] != str(accepted)
            or row["genuine"] != str(int(genuine))
            or claimed not in errors
            or probe not in errors
        ):
            raise ValueError("Invalid B0 evidence row")
        scores[scenario].append(score)
        counts = errors[claimed]
        if genuine:
            counts.genuine_trials += 1
            counts.false_rejects += not accepted
        else:
            counts.impostor_trials += 1
            counts.false_accepts += accepted

        # The largest margin gives a stable replay across CPU and GPU.
        if accepted != genuine:
            kind = "false_reject" if genuine else "false_accept"
            margin = abs(score - threshold)
            if kind not in hard_cases or margin > hard_cases[kind][0]:
                hard_cases[kind] = (
                    margin,
                    Attempt(
                        claimed=claimed,
                        probe=probe,
                        scenario=scenario,
                        session=int(row["probe_session"]),
                        repetition=int(row["probe_rep"]),
                    ),
                )

    if any(
        (row.genuine_trials, row.impostor_trials) != (200, 1400)
        for row in errors.values()
    ):
        raise ValueError("Incomplete B0 trial population")
    metric_names = {"roc_auc", "far", "frr"}
    intervals = {
        row["metric"]: Interval(lower=float(row["lower"]), upper=float(row["upper"]))
        for row in rows("subject_bootstrap_summary.csv")
        if row["model"] == "B0" and row["metric"] in metric_names
    }
    if intervals.keys() != metric_names:
        raise ValueError("Incomplete B0 confidence intervals")
    return Evidence(
        genuine_bins=np.histogram(scores["genuine"], bins=20, range=(-1, 1))[
            0
        ].tolist(),
        impostor_bins=np.histogram(scores["impostor"], bins=20, range=(-1, 1))[
            0
        ].tolist(),
        intervals=intervals,
        subject_errors=list(errors.values()),
        hard_cases={kind: attempt for kind, (_, attempt) in hard_cases.items()},
    )
