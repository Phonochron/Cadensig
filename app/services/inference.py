"""Frozen B0 encoder and fitted scaler, CPU inference only."""
import hashlib
import io
import json

import numpy as np
import torch
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.nn import functional as F


def verified_bytes(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Integrity check failed for {path.name}")
    return raw


class Encoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(31, 64), nn.ReLU(), nn.Dropout(0),
            nn.Linear(64, 32), nn.ReLU(), nn.Dropout(0), nn.Linear(32, 16),
        )

    def forward(self, x):
        return F.normalize(self.encoder(x), dim=1, eps=1e-12)


class Inference:
    def __init__(self, root, spec, features, train_count):
        files = spec["files"]
        ck = files["checkpoint"]
        ckpt = torch.load(io.BytesIO(verified_bytes(root / ck["path"], ck["sha256"])),
                          weights_only=True, map_location="cpu")
        self.model = Encoder()
        self.model.load_state_dict(ckpt["state_dict"], strict=True)
        self.model.requires_grad_(False).eval()
        if not all(p.isfinite().all() for p in self.model.parameters()):
            raise ValueError("Invalid checkpoint weights")
        entry = files["scaler"]
        saved = json.loads(verified_bytes(root / entry["path"], entry["sha256"]))
        if (saved["class"] != "StandardScaler" or saved["feature_names"] != features
                or saved["n_samples_seen"] != train_count or len(features) != 31):
            raise ValueError("Incompatible fitted scaler")
        self.scaler = StandardScaler()
        for key in ("mean", "var", "scale"):
            vec = np.asarray(saved[key], dtype=np.float64)
            if vec.shape != (31,) or not np.isfinite(vec).all():
                raise ValueError("Invalid scaler parameters")
            setattr(self.scaler, key + "_", vec)
        if (self.scaler.scale_ <= 0).any() or (self.scaler.var_ < 0).any():
            raise ValueError("Invalid scaler variance")
        self.scaler.n_features_in_ = len(features)
        self.scaler.n_samples_seen_ = np.int64(train_count)

    @torch.inference_mode()
    def encode(self, values):
        if values.ndim != 2 or values.shape[1] != 31 or not np.isfinite(values).all():
            raise ValueError("Expected finite rows of 31 ordered features")
        scaled = torch.from_numpy(self.scaler.transform(values).astype(np.float32))
        embeddings = self.model(scaled)
        norms = torch.linalg.vector_norm(embeddings, dim=1)
        if not torch.allclose(norms, torch.ones_like(norms), atol=1e-6):
            raise ValueError("Invalid probe embedding")
        return embeddings
