import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
sys.path.insert(0, os.path.dirname(__file__))


@pytest.fixture
def db():
    from fakes import FakeSupabase

    return FakeSupabase()


@pytest.fixture
def llm():
    from fakes import FakeLLM

    return FakeLLM()


@pytest.fixture
def client(db, llm, monkeypatch):
    from fastapi.testclient import TestClient

    from fakes import install

    from app import cache
    from app.main import app

    install(db, llm, monkeypatch.setattr)
    monkeypatch.setattr(cache, "redis_client", None)
    with TestClient(app) as test_client:
        yield test_client
