import hashlib
import json

import numpy as np
import pytest
import torch

from app.services.inference import verified_bytes


@pytest.mark.r5
def test_original_b0(r5_bench, r5_root):
    bench = r5_bench
    lock = json.loads((r5_root / "configs/evaluation_lock.json").read_bytes())
    spec = lock["models"]["B0"]
    assert lock["primary_model"] == spec["run_id"] == bench.info.model == "B0_seed42"
    expected = {
        "checkpoint": "b230dc53c967b67df07be254a2ed7e223dae3a162eb87fb76b0e7308cb663331",
        "scaler": "7a42afaaa2daad5bf47647785a8a1a13a262bc895259a65760800461454bb32f",
    }
    for key, sha in expected.items():
        entry = spec["files"][key]
        assert (
            entry["sha256"]
            == sha
            == hashlib.sha256((r5_root / entry["path"]).read_bytes()).hexdigest()
        )
    assert bench.info.threshold == spec["validation_threshold"] == 0.6374485492706299
    model = bench.engine.model
    assert all(not m.training for m in model.modules())
    assert all(not p.requires_grad for p in model.parameters())
    assert [
        (m.in_features, m.out_features)
        for m in model.encoder
        if isinstance(m, torch.nn.Linear)
    ] == [(31, 64), (64, 32), (32, 16)]
    assert bench.engine.scaler.n_samples_seen_ == 14000
    with pytest.raises(ValueError):
        verified_bytes(r5_root / "configs/evaluation_lock.json", "0" * 64)


@pytest.mark.parametrize(
    "values", [np.zeros((1, 30)), np.full((1, 31), np.nan), np.full((1, 31), np.inf)]
)
def test_invalid_input(bench, values):
    with pytest.raises(ValueError):
        bench.engine.encode(values)
