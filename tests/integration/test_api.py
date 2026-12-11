"""Integration tests for the FastAPI backend (TestClient + real models,
isolated temp DB)."""

import io

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app import database
from backend.app.main import app


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    # Isolate the DB before app startup runs init_db()
    db_file = tmp_path_factory.mktemp("db") / "test.db"
    database.DB_PATH = db_file
    with TestClient(app) as c:
        yield c


def _raw_row(n=1):
    df = pd.read_csv("train_test_network.csv", nrows=n)
    return df.drop(columns=["label", "type"])


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["ood_loaded"] is True


def test_model_info(client):
    r = client.get("/api/model/info")
    assert r.status_code == 200
    body = r.json()
    assert body["n_features"] == 40
    assert "ood_threshold" in body["thresholds"]


def test_model_metrics(client):
    r = client.get("/api/model/metrics")
    assert r.status_code == 200
    body = r.json()
    assert body["classification"]["accuracy"] > 0.9
    assert body["ood"]["auroc"] > 0.9


def test_predict_single(client):
    df = _raw_row(1)
    features = df.iloc[0].where(pd.notna(df.iloc[0]), None).to_dict()
    features = {
        k: (v.item() if hasattr(v, "item") else v) for k, v in features.items()
    }
    r = client.post("/api/predict", json={"features": features})
    assert r.status_code == 200
    body = r.json()
    assert body["decision"] in ("LABEL", "ABSTAIN", "REJECT")
    assert 0 <= body["ood_score"] <= 1
    assert body["prediction_id"] is not None


def test_predict_batch(client):
    df = _raw_row(30)
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    r = client.post(
        "/api/predict/batch",
        files={"file": ("batch.csv", buf, "text/csv")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["n_rows"] == 30
    assert sum(body["decision_counts"].values()) == 30
    assert len(body["results"]) == 30


def test_predict_batch_rejects_non_csv(client):
    r = client.post(
        "/api/predict/batch",
        files={"file": ("bad.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert r.status_code == 400


def test_dataset_upload_and_info(client):
    df = _raw_row(10)
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    r = client.post(
        "/api/dataset/upload",
        files={"file": ("upload.csv", buf, "text/csv")},
    )
    assert r.status_code == 200
    assert r.json()["n_rows"] == 10

    info = client.get("/api/dataset/info")
    assert info.status_code == 200
    assert len(info.json()["datasets"]) >= 1


def test_history_and_filters(client):
    # After batch + single predictions, history should have records
    r = client.get("/api/history?page=1&page_size=5")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 30
    assert len(body["items"]) <= 5

    r2 = client.get("/api/history", params={"decision": "REJECT", "page_size": 5})
    assert all(i["decision"] == "REJECT" for i in r2.json()["items"])

    if body["items"]:
        rid = body["items"][0]["id"]
        r3 = client.get(f"/api/history/{rid}")
        assert r3.status_code == 200
        assert r3.json()["id"] == rid


def test_dashboard_endpoints(client):
    for ep in [
        "/api/dashboard/summary",
        "/api/dashboard/attack-distribution",
        "/api/dashboard/device-distribution",
        "/api/dashboard/decision-distribution",
        "/api/dashboard/timeline",
    ]:
        r = client.get(ep)
        assert r.status_code == 200, ep

    summary = client.get("/api/dashboard/summary").json()
    assert summary["total_predictions"] >= 30
