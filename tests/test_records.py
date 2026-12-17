"""End-to-end tests for the /records endpoints."""

import pytest


def test_missing_token_is_rejected(client):
    assert client.get("/records", headers={"X-Token": ""}).status_code == 401


def test_wrong_token_is_rejected(client):
    assert client.get("/records", headers={"X-Token": "nope"}).status_code == 401


def test_create_then_get(client, record):
    created = client.post("/records", json=record)
    assert created.status_code == 201
    body = created.json()
    assert body["id"] > 0
    assert {k: body[k] for k in record} == record

    fetched = client.get(f"/records/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == body


def test_list_returns_all_records(client, record):
    assert client.get("/records").json() == []
    client.post("/records", json=record)
    client.post("/records", json={**record, "title": "Salary", "type": "income"})
    assert len(client.get("/records").json()) == 2


def test_delete(client, record):
    record_id = client.post("/records", json=record).json()["id"]
    assert client.delete(f"/records/{record_id}").status_code == 200
    assert client.get(f"/records/{record_id}").status_code == 404
    assert client.delete(f"/records/{record_id}").status_code == 404


def test_unknown_id_is_404(client):
    assert client.get("/records/999").status_code == 404


def test_id_beyond_64_bits_is_422_not_500(client):
    assert client.get(f"/records/{2**63}").status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"amount": 0},
        {"amount": -5},
        {"amount": "45.50"},
        {"amount": True},
        {"type": "transfer"},
        {"title": "ab"},
        {"category": ""},
        {"date": "15.12.2026"},
        {"date": 1765756800},
    ],
)
def test_invalid_body_is_422(client, record, change):
    assert client.post("/records", json={**record, **change}).status_code == 422


def test_infinite_amount_is_422_not_500(client, record):
    # 1e999 parses as infinity; the API must answer 422, not crash on JSON output.
    raw = (
        '{"title": "Big", "amount": 1e999, "type": "income",'
        ' "date": "2026-12-15", "category": "x"}'
    )
    response = client.post(
        "/records", content=raw, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
