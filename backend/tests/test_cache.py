from unittest.mock import AsyncMock

import pytest

from app import cache


async def test_fetches_directly_when_redis_unavailable(monkeypatch):
    monkeypatch.setattr(cache, "redis_client", None)
    fetch = AsyncMock(return_value={"a": 1})
    assert await cache.get_cached_or_fetch("k", fetch) == {"a": 1}
    fetch.assert_awaited_once()


async def test_returns_cached_value_without_fetching(monkeypatch):
    client = AsyncMock()
    client.get.return_value = '{"a": 2}'
    monkeypatch.setattr(cache, "redis_client", client)
    fetch = AsyncMock()
    assert await cache.get_cached_or_fetch("k", fetch) == {"a": 2}
    fetch.assert_not_awaited()


async def test_cache_miss_fetches_and_stores(monkeypatch):
    client = AsyncMock()
    client.get.return_value = None
    monkeypatch.setattr(cache, "redis_client", client)
    fetch = AsyncMock(return_value=[1, 2])
    assert await cache.get_cached_or_fetch("k", fetch, ttl_seconds=60) == [1, 2]
    client.setex.assert_awaited_once_with("k", 60, "[1, 2]")


async def test_redis_errors_degrade_to_fetch(monkeypatch):
    client = AsyncMock()
    client.get.side_effect = ConnectionError("down")
    client.setex.side_effect = ConnectionError("down")
    monkeypatch.setattr(cache, "redis_client", client)
    fetch = AsyncMock(return_value="fresh")
    assert await cache.get_cached_or_fetch("k", fetch) == "fresh"


async def test_none_results_are_not_cached(monkeypatch):
    client = AsyncMock()
    client.get.return_value = None
    monkeypatch.setattr(cache, "redis_client", client)
    await cache.get_cached_or_fetch("k", AsyncMock(return_value=None))
    client.setex.assert_not_awaited()


async def test_invalidate_deletes_matching_keys(monkeypatch):
    client = AsyncMock()
    client.keys.return_value = ["startups:page:1", "startups:page:2"]
    monkeypatch.setattr(cache, "redis_client", client)
    await cache.invalidate_cache("startups:page:*")
    client.delete.assert_awaited_once_with("startups:page:1", "startups:page:2")


async def test_invalidate_noop_without_redis(monkeypatch):
    monkeypatch.setattr(cache, "redis_client", None)
    await cache.invalidate_cache("x:*")
