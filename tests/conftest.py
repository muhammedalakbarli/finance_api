"""Shared fixtures: every test gets a fresh SQLite file and a client."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
from main import app  # noqa: E402

TOKEN = "test-token"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "test.db")
    monkeypatch.setenv("API_TOKEN", TOKEN)
    with TestClient(app, headers={"X-Token": TOKEN}) as c:
        yield c


@pytest.fixture
def record():
    return {
        "title": "Weekly groceries",
        "amount": 45.5,
        "type": "expense",
        "date": "2026-12-15",
        "category": "food",
    }
