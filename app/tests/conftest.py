import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
import torch
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.inference import Encoder


def write_json(root, name, data):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(data).encode("utf-8")
    path.write_bytes(encoded)
    return {"path": name, "sha256": hashlib.sha256(encoded).hexdigest()}


@pytest.fixture(scope="session")
def synthetic_root(tmp_path_factory):
    """Build a tiny deterministic encoder and invented timings in pytest's temp directory."""
    root = tmp_path_factory.mktemp("benchmark")
    identities = [f"s{number:03d}" for number in range(3, 11)]
    features = [f"synthetic_{index}" for index in range(31)]
    dataset_hash = "0" * 64

    model = Encoder()
    with torch.no_grad():
        for parameter in model.parameters():
            parameter.zero_()
        for layer in (0, 3, 6):
            model.encoder[layer].weight[:8, :8] = torch.eye(8)
    checkpoint = root / "synthetic.pt"
    torch.save({"state_dict": model.state_dict()}, checkpoint)

    scaler = write_json(
        root,
        "scaler.json",
        {
            "class": "StandardScaler",
            "feature_names": features,
            "n_samples_seen": 16,
            "mean": [0] * 31,
            "scale": [1] * 31,
            "var": [1] * 31,
        },
    )
    split = write_json(
        root,
        "configs/split_manifest.json",
        {"subjects": {"test": identities}, "observation_counts": {"train": 16}},
    )
    test_path = root / "test_unscaled.npz"
    # Every subject has a distinct unit-vector embedding, with disjoint session windows.
    np.savez_compressed(
        test_path,
        features=np.repeat(np.eye(8, 31), 400, axis=0),
        feature_names=features,
        dataset_sha256=dataset_hash,
        subject=np.repeat(identities, 400),
        sessionIndex=np.tile(np.repeat(np.arange(1, 9), 50), 8),
        rep=np.tile(np.arange(1, 51), 64),
        above_2s=np.zeros(3200, dtype=bool),
        above_5s=np.zeros(3200, dtype=bool),
    )
    lock = write_json(
        root,
        "configs/evaluation_lock.json",
        {
            "primary_model": "B0_seed42",
            "models": {
                "B0": {
                    "run_id": "B0_seed42",
                    "validation_threshold": 0.5,
                    "files": {
                        "checkpoint": {
                            "path": checkpoint.name,
                            "sha256": hashlib.sha256(
                                checkpoint.read_bytes()
                            ).hexdigest(),
                        },
                        "scaler": scaler,
                    },
                }
            },
            "split_manifest": split,
            "feature_names": features,
            "dataset_sha256": dataset_hash,
            "test_use": {"path": test_path.name},
        },
    )
    summary = write_json(
        root,
        "summary.json",
        {
            "evaluation_lock_sha256": lock["sha256"],
            "test_npz_sha256": hashlib.sha256(test_path.read_bytes()).hexdigest(),
            "test_metrics": {"B0": {"roc_auc": 1.0, "far": 0.0, "frr": 0.0}},
        },
    )
    write_json(root, "configs/benchmark.json", summary)
    return root


@pytest.fixture(scope="session")
def client(synthetic_root):
    with TestClient(create_app(synthetic_root), base_url="http://localhost") as session:
        assert session.get("/api/health").json()["ready"]
        yield session


@pytest.fixture(scope="session")
def bench(client):
    return client.app.state.benchmark


@pytest.fixture(scope="session")
def r5_root():
    return Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def r5_client(r5_root):
    with TestClient(create_app(r5_root), base_url="http://localhost") as session:
        assert session.get("/api/health").json()["ready"], (
            "Restore the original local R5 artifacts."
        )
        yield session


@pytest.fixture(scope="session")
def r5_bench(r5_client):
    return r5_client.app.state.benchmark
