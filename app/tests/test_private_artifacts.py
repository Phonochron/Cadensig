import hashlib
import io
import zipfile
from unittest.mock import patch

import pytest

from app.services.private_artifacts import FILES, prepare_root


def test_private_bundle_is_checked_before_use(tmp_path, monkeypatch):
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs" / "benchmark.json").write_text("{}")
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for path in FILES:
            archive.writestr(path, b"test")
    raw = data.getvalue()
    monkeypatch.setenv("CADENSIG_BENCHMARK_BLOB_URL", "https://test.private.blob.vercel-storage.com/test.zip")
    monkeypatch.setenv("BLOB_READ_WRITE_TOKEN", "test")
    monkeypatch.setenv("CADENSIG_BENCHMARK_BLOB_SHA256", hashlib.sha256(raw).hexdigest())
    with patch("app.services.private_artifacts.urllib.request.urlopen", return_value=io.BytesIO(raw)):
        result = prepare_root(tmp_path)
        assert (result / FILES[0]).read_bytes() == b"test"
    monkeypatch.setenv("CADENSIG_BENCHMARK_BLOB_SHA256", "0" * 64)
    with patch("app.services.private_artifacts.urllib.request.urlopen", return_value=io.BytesIO(raw)):
        with pytest.raises(ValueError, match="integrity"):
            prepare_root(tmp_path)
