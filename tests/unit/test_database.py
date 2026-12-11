"""Unit tests for the SQLite database layer (uses a temp DB)."""

import pytest

from backend.app import database


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_PATH", db_file)
    database.init_db()
    return db_file


def _pred(**overrides):
    base = {
        "dataset_id": None,
        "src_ip": "10.0.0.1",
        "dst_ip": "10.0.0.2",
        "proto": "tcp",
        "attack_class": 4,
        "attack_name": "ddos",
        "confidence": 0.97,
        "ood_score": 0.9,
        "decision": "LABEL",
        "reason": "test",
    }
    base.update(overrides)
    return base


def test_init_creates_tables(temp_db):
    assert temp_db.exists()


def test_insert_and_get_prediction(temp_db):
    pid = database.insert_prediction(_pred())
    rec = database.get_prediction(pid)
    assert rec["attack_name"] == "ddos"
    assert rec["decision"] == "LABEL"
    assert rec["confidence"] == pytest.approx(0.97)


def test_get_missing_prediction(temp_db):
    assert database.get_prediction(9999) is None


def test_list_predictions_pagination(temp_db):
    for i in range(10):
        database.insert_prediction(_pred(attack_name=f"c{i}"))
    page1 = database.list_predictions(page=1, page_size=4)
    page2 = database.list_predictions(page=2, page_size=4)
    assert page1["total"] == 10
    assert len(page1["items"]) == 4
    assert page1["pages"] == 3
    assert page1["items"][0]["id"] != page2["items"][0]["id"]


def test_list_predictions_filters(temp_db):
    database.insert_prediction(_pred(decision="LABEL", attack_name="ddos"))
    database.insert_prediction(_pred(decision="REJECT", attack_name="unknown"))
    database.insert_prediction(_pred(decision="REJECT", attack_name="ddos"))

    only_reject = database.list_predictions(decision="reject")
    assert only_reject["total"] == 2

    reject_ddos = database.list_predictions(decision="REJECT", attack_name="ddos")
    assert reject_ddos["total"] == 1
    assert reject_ddos["items"][0]["decision"] == "REJECT"


def test_dataset_records(temp_db):
    did = database.insert_dataset("file.csv", 100, 44)
    ds = database.get_dataset(did)
    assert ds["filename"] == "file.csv"
    assert ds["n_rows"] == 100
    assert len(database.list_datasets()) == 1


def test_dashboard_aggregates(temp_db):
    did = database.insert_dataset("f.csv", 10, 44)
    database.insert_predictions(
        [_pred(dataset_id=did, decision="LABEL"), _pred(dataset_id=did, decision="REJECT")]
    )
    summary = database.dashboard_summary()
    assert summary["total_predictions"] == 2
    assert summary["decision_counts"]["LABEL"] == 1
    assert summary["decision_counts"]["REJECT"] == 1
    assert summary["total_datasets"] == 1

    assert len(database.decision_distribution()) == 2
    assert len(database.attack_distribution()) >= 1
    assert len(database.timeline()) >= 1
