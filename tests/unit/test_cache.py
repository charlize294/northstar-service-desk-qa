from collections.abc import AsyncIterator
from fnmatch import fnmatch

import pytest

from app.services.cache import MemoryCache, RedisCache, create_cache


class FakeRedis:
    def __init__(self, *, ping_error: Exception | None = None) -> None:
        self.values: dict[str, str] = {}
        self.ping_error = ping_error
        self.closed = False

    async def ping(self) -> bool:
        if self.ping_error is not None:
            raise self.ping_error
        return True

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def set(self, key: str, value: str, *, ex: int | None = None) -> bool:
        self.values[key] = value
        return True

    async def scan_iter(self, *, match: str) -> AsyncIterator[str]:
        for key in list(self.values):
            if fnmatch(key, match):
                yield key

    async def delete(self, *keys: str) -> int:
        deleted = 0
        for key in keys:
            deleted += self.values.pop(key, None) is not None
        return deleted

    async def aclose(self) -> None:
        self.closed = True


@pytest.mark.asyncio
async def test_memory_cache_round_trips_json_values() -> None:
    cache = MemoryCache()
    original = {"tickets": [{"id": 7, "labels": ["vip", "vpn"]}]}

    await cache.set("ticket-list", "customer:3", original)
    cached = await cache.get("ticket-list", "customer:3")

    assert cached == original
    assert cached is not original


@pytest.mark.asyncio
async def test_memory_cache_expires_values_at_the_requested_ttl(monkeypatch) -> None:
    now = [100.0]
    monkeypatch.setattr("app.services.cache.time.monotonic", lambda: now[0])
    cache = MemoryCache()

    await cache.set("tickets", "1", {"id": 1}, ttl_seconds=5)
    assert await cache.get("tickets", "1") == {"id": 1}

    now[0] = 105.0
    assert await cache.get("tickets", "1") is None


@pytest.mark.asyncio
async def test_memory_cache_does_not_retain_values_with_non_positive_ttl() -> None:
    cache = MemoryCache()

    await cache.set("tickets", "1", {"id": 1}, ttl_seconds=0)

    assert await cache.get("tickets", "1") is None


@pytest.mark.asyncio
async def test_memory_cache_invalidates_only_the_requested_namespace() -> None:
    cache = MemoryCache()
    await cache.set("ticket-list", "queue", [1, 2])
    await cache.set("ticket-detail", "1", {"id": 1})

    await cache.invalidate("ticket-list")

    assert await cache.get("ticket-list", "queue") is None
    assert await cache.get("ticket-detail", "1") == {"id": 1}


@pytest.mark.asyncio
async def test_redis_cache_round_trips_json_and_invalidates_namespace() -> None:
    client = FakeRedis()
    cache = RedisCache(client, key_prefix="test")
    await cache.set("ticket-list", "agent", [{"id": 4}])
    await cache.set("ticket-detail", "4", {"id": 4})

    assert await cache.get("ticket-list", "agent") == [{"id": 4}]

    await cache.invalidate("ticket-list")

    assert await cache.get("ticket-list", "agent") is None
    assert await cache.get("ticket-detail", "4") == {"id": 4}


@pytest.mark.asyncio
async def test_create_cache_selects_memory_when_redis_is_not_configured() -> None:
    cache = await create_cache(None)

    assert isinstance(cache, MemoryCache)


@pytest.mark.asyncio
async def test_create_cache_selects_redis_when_connection_is_healthy() -> None:
    client = FakeRedis()
    calls: list[tuple[str, bool]] = []

    def factory(url: str, *, decode_responses: bool) -> FakeRedis:
        calls.append((url, decode_responses))
        return client

    cache = await create_cache("redis://cache:6379/0", client_factory=factory)

    assert isinstance(cache, RedisCache)
    assert calls == [("redis://cache:6379/0", True)]


@pytest.mark.asyncio
async def test_create_cache_falls_back_to_memory_when_redis_is_unavailable() -> None:
    client = FakeRedis(ping_error=ConnectionError("redis unavailable"))

    cache = await create_cache(
        "redis://cache:6379/0",
        client_factory=lambda _url, **_kwargs: client,
    )

    assert isinstance(cache, MemoryCache)
    assert client.closed is True
