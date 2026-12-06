"""Load a fixed benchmark bundle from a private Vercel Blob store."""
import hashlib
import io
import os
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urlparse

FILES = (
    "artifacts/metrics/R5_final/evaluation_summary.json",
    "artifacts/metrics/R5_final/B0_test_trials.csv",
    "artifacts/metrics/R5_final/subject_bootstrap_summary.csv",
    "artifacts/models/B0_seed42/best.pt",
    "artifacts/models/B0_seed42/scaler.json",
    "data/processed/test_unscaled.npz",
)


def prepare_root(root):
    url = os.environ.get("CADENSIG_BENCHMARK_BLOB_URL")
    if not url:
        return root
    token = os.environ.get("BLOB_READ_WRITE_TOKEN")
    expected = os.environ.get("CADENSIG_BENCHMARK_BLOB_SHA256", "")
    parsed = urlparse(url)
    if (not token or len(expected) != 64 or parsed.scheme != "https"
            or not parsed.hostname or not parsed.hostname.endswith(".private.blob.vercel-storage.com")
            or parsed.username or parsed.password or parsed.port or parsed.query or parsed.fragment):
        raise ValueError("Invalid private benchmark configuration")
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read(5_000_001)
    if len(raw) > 5_000_000 or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Private benchmark bundle failed integrity check")
    target = Path(tempfile.mkdtemp(prefix="cadensig-benchmark-"))
    shutil.copytree(root / "configs", target / "configs")
    with zipfile.ZipFile(io.BytesIO(raw)) as bundle:
        if set(bundle.namelist()) != set(FILES) or sum(x.file_size for x in bundle.infolist()) > 10_000_000:
            raise ValueError("Unexpected benchmark bundle contents")
        for name in FILES:
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(bundle.read(name))
    return target
