from shutil import copytree

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.mark.parametrize(
    ("scenario", "similarity"), [("genuine", 1.0), ("impostor", 0.0)]
)
def test_api(client, scenario, similarity):
    identities = client.get("/api/benchmark/identities").json()
    assert identities["samples_per_identity"] == 200
    assert len(identities["identities"]) == 8
    result = client.post(
        "/api/benchmark/verify",
        json={"claimed": identities["identities"][0], "scenario": scenario},
    )
    assert result.status_code == 200
    row = result.json()
    assert set(row) == {
        "claimed",
        "scenario",
        "probe",
        "session",
        "repetition",
        "similarity",
        "threshold",
        "accepted",
        "genuine",
        "correct",
        "model",
    }
    assert row["genuine"] == (row["claimed"] == row["probe"]) == (scenario == "genuine")
    assert row["similarity"] == pytest.approx(similarity, abs=1e-6)
    assert row["accepted"] == (
        row["similarity"] >= client.get("/api/model").json()["threshold"]
    )
    assert row["correct"]


@pytest.mark.parametrize(
    "invalid",
    [
        {"claimed": "s999"},
        {"session": 4},
        {"session": "5"},
        {"repetition": 51},
        {"genuine": True},
        {"features": [0] * 31},
        {"probe": "s004"},
        {"scenario": "live"},
    ],
)
def test_bad_request(client, invalid):
    payload = {"claimed": "s003", "scenario": "genuine", **invalid}
    assert client.post("/api/benchmark/verify", json=payload).status_code == 422


@pytest.mark.parametrize("failure", ["missing", "hash mismatch"])
def test_unavailable(tmp_path, synthetic_root, caplog, failure):
    if failure == "hash mismatch":
        copytree(synthetic_root, tmp_path, dirs_exist_ok=True)
        (tmp_path / "summary.json").write_text("{}", encoding="utf-8")

    with TestClient(create_app(tmp_path), base_url="http://localhost") as client:
        assert not client.get("/api/health").json()["ready"]
        assert client.get("/").status_code == 200
        responses = (
            client.get("/api/model"),
            client.get("/api/benchmark/identities"),
            client.post(
                "/api/benchmark/verify", json={"claimed": "s003", "scenario": "genuine"}
            ),
        )
        for response in responses:
            assert response.status_code == 503
            assert response.json() == {
                "detail": "Frozen artifacts unavailable. Check the local setup guide and restart."
            }
    assert any(
        record.exc_info for record in caplog.records if record.name == "app.main"
    )
    assert "Benchmark initialization failed" in caplog.text
    assert (
        "FileNotFoundError" if failure == "missing" else "Integrity check failed"
    ) in caplog.text


def test_local_boundary(client):
    assert (
        client.get("/api/health", headers={"Host": "remote.example"}).status_code == 400
    )
    for path in [
        "/configs/evaluation_lock.json",
        "/data/processed/test_unscaled.npz",
        "/api/live",
    ]:
        assert client.get(path).status_code == 404


def test_configured_host(monkeypatch, synthetic_root):
    monkeypatch.setenv("CADENSIG_ALLOWED_HOSTS", "demo.example")
    with TestClient(create_app(synthetic_root), base_url="http://demo.example") as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/health", headers={"Host": "other.example"}).status_code == 400


def test_missing_archived_evidence_keeps_verification_available(client):
    response = client.get("/api/benchmark/summary")
    assert response.status_code == 503
    assert response.json() == {"detail": "Archived benchmark evidence unavailable."}
    assert client.get("/api/health").json()["ready"]
