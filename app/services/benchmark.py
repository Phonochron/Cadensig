"""Read-only CMU benchmark session. Only verification metadata leaves the service."""

import hashlib
import io
import itertools
import json
import logging

import numpy as np
import torch
from torch.nn import functional as F

from app.schemas import ModelInfo, Result
from app.services.evidence import load_evidence
from app.services.inference import Inference, verified_bytes

logger = logging.getLogger(__name__)


class Benchmark:
    @torch.inference_mode()
    def __init__(self, root):
        source = json.loads((root / "configs/benchmark.json").read_bytes())
        summary_path = root / source["path"]
        summary = json.loads(verified_bytes(summary_path, source["sha256"]))
        raw = (
            (root / "configs/evaluation_lock.json").read_bytes().replace(b"\r\n", b"\n")
        )
        if hashlib.sha256(raw).hexdigest() != summary["evaluation_lock_sha256"]:
            raise ValueError("Evaluation lock mismatch")
        lock = json.loads(raw)
        spec = lock["models"]["B0"]
        if lock["primary_model"] != spec["run_id"] or spec["run_id"] != "B0_seed42":
            raise ValueError("Unexpected primary model")
        manifest = lock["split_manifest"]
        split = json.loads(verified_bytes(root / manifest["path"], manifest["sha256"]))
        self.identities = sorted(split["subjects"]["test"])
        self.engine = Inference(
            root, spec, lock["feature_names"], split["observation_counts"]["train"]
        )
        raw_npz = verified_bytes(
            root / lock["test_use"]["path"], summary["test_npz_sha256"]
        )
        with np.load(io.BytesIO(raw_npz), allow_pickle=False) as data:
            fields = {
                "features",
                "feature_names",
                "dataset_sha256",
                "subject",
                "sessionIndex",
                "rep",
                "above_2s",
                "above_5s",
            }
            if (
                set(data.files) != fields
                or data["dataset_sha256"].item() != lock["dataset_sha256"]
                or data["feature_names"].tolist() != lock["feature_names"]
            ):
                raise ValueError("Unexpected test schema or source")
            self.values = data["features"]
            ids, sessions, reps = (
                data[key] for key in ("subject", "sessionIndex", "rep")
            )
            if (
                self.values.shape != (3200, 31)
                or self.values.dtype != np.float64
                or not np.isfinite(self.values).all()
                or any(
                    data[k].shape != (3200,)
                    for k in fields - {"features", "feature_names", "dataset_sha256"}
                )
            ):
                raise ValueError("Invalid test arrays")
        keys = list(zip(ids, sessions, reps, strict=True))
        expected = set(itertools.product(self.identities, range(1, 9), range(1, 51)))
        if (
            len(self.identities) != 8
            or len(keys) != len(expected)
            or set(keys) != expected
        ):
            raise ValueError("Test membership or sample identifiers differ")
        self.probes = {key: i for i, key in enumerate(keys) if key[1] >= 5}
        self.references = {}
        for subject in self.identities:
            enrolled = self.values[(ids == subject) & (sessions <= 4)]
            embeddings = self.engine.encode(enrolled)
            mean = embeddings.mean(dim=0)
            if len(enrolled) != 200 or torch.linalg.vector_norm(mean) < 1e-8:
                raise ValueError("Invalid enrollment reference")
            self.references[subject] = F.normalize(mean, dim=0, eps=1e-12)
        metrics = summary["test_metrics"]["B0"]
        self.info = ModelInfo(
            model=spec["run_id"],
            threshold=spec["validation_threshold"],
            architecture="31 → 64 → 32 → 16",
            population=len(self.identities),
            roc_auc=metrics["roc_auc"],
            far=metrics["far"],
            frr=metrics["frr"],
            scope="Held-out CMU benchmark, fixed phrase and eight subjects.",
        )

        self.evidence = None
        if "artifact_sha256" in summary:
            try:
                self.evidence = load_evidence(
                    summary_path.parent,
                    summary["artifact_sha256"],
                    self.identities,
                    self.info.threshold,
                )
            except (OSError, ValueError, KeyError, TypeError) as exc:
                logger.warning("Benchmark evidence unavailable: %s", exc)

    @torch.inference_mode()
    def verify(self, attempt):
        claimed = attempt.claimed
        if claimed not in self.references:
            raise ValueError("Unknown claimed identity.")
        probe = attempt.probe
        if probe is None:
            probe = (
                claimed
                if attempt.scenario == "genuine"
                else next(s for s in self.identities if s != claimed)
            )
        key = probe, attempt.session, attempt.repetition
        if key not in self.probes:
            raise ValueError("Unknown verification probe.")
        genuine = claimed == probe
        if genuine != (attempt.scenario == "genuine"):
            raise ValueError("Probe identity does not match the chosen scenario.")
        idx = self.probes[key]
        embedding = self.engine.encode(self.values[idx : idx + 1])[0]
        score = float(torch.dot(embedding, self.references[claimed]).clamp(-1, 1))
        accepted = score >= self.info.threshold
        return Result(
            claimed=claimed,
            scenario=attempt.scenario,
            probe=probe,
            session=key[1],
            repetition=key[2],
            similarity=score,
            threshold=self.info.threshold,
            accepted=accepted,
            genuine=genuine,
            correct=accepted == genuine,
            model=self.info.model,
        )
