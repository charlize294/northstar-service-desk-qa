import json
import logging
import time
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Callable
from contextlib import suppress
from typing import Any, Protocol

from redis.asyncio import Redis

logger = logging.getLogger(__name__)


class Cache(ABC):
    """Async JSON cache boundary used by HTTP routes and infrastructure adapters."""

    @abstractmethod
    async def get(self, namespace: str, key: str) -> Any | None:
        """Return a decoded JSON value, or ``None`` when the key is absent."""

    @abstractmethod
    async def set(
        self,
        namespace: str,
        key: str,
        value: Any,
        *,
        ttl_seconds: int = 60,
    ) -> None:
        """Store a JSON-serializable value in a namespace."""

    @abstractmethod
    async def invalidate(self, namespace: str) -> None:
        """Remove all keys in one namespace without affecting other data."""

    @abstractmethod
    async def close(self) -> None:
        """Release any resources owned by the cache."""


class MemoryCache(Cache):
    """Process-local cache for demo, test, and Redis fallback profiles."""

    def __init__(self) -> None:
        self._values: dict[str, tuple[str, float]] = {}

    @staticmethod
    def _key(namespace: str, key: str) -> str:
        return f"{namespace}:{key}"

    async def get(self, namespace: str, key: str) -> Any | None:
        cache_key = self._key(namespace, key)
        entry = self._values.get(cache_key)
        if entry is None:
            return None
        payload, expires_at = entry
        if time.monotonic() >= expires_at:
            self._values.pop(cache_key, None)
            return None
        return json.loads(payload)

    async def set(
        self,
        namespace: str,
        key: str,
        value: Any,
        *,
        ttl_seconds: int = 60,
    ) -> None:
        self._values[self._key(namespace, key)] = (
            json.dumps(value),
            time.monotonic() + ttl_seconds,
        )

    async def invalidate(self, namespace: str) -> None:
        prefix = f"{namespace}:"
        for key in [key for key in self._values if key.startswith(prefix)]:
            del self._values[key]

    async def close(self) -> None:
        self._values.clear()


class RedisClient(Protocol):
    async def ping(self) -> Any: ...

    async def get(self, key: str) -> str | bytes | None: ...

    async def set(
        self,
        key: str,
        value: str,
        *,
        ex: int | None = None,
    ) -> Any: ...

    def scan_iter(self, *, match: str) -> AsyncIterator[str | bytes]: ...

    async def delete(self, *keys: str | bytes) -> int: ...

    async def aclose(self) -> None: ...


class RedisCache(Cache):
    """Redis-backed JSON cache with namespace-scoped invalidation."""

    def __init__(self, client: RedisClient, *, key_prefix: str = "qafusion") -> None:
        self._client = client
        self._key_prefix = key_prefix

    def _key(self, namespace: str, key: str) -> str:
        return f"{self._key_prefix}:{namespace}:{key}"

    async def get(self, namespace: str, key: str) -> Any | None:
        payload = await self._client.get(self._key(namespace, key))
        if payload is None:
            return None
        if isinstance(payload, bytes):
            payload = payload.decode("utf-8")
        return json.loads(payload)

    async def set(
        self,
        namespace: str,
        key: str,
        value: Any,
        *,
        ttl_seconds: int = 60,
    ) -> None:
        await self._client.set(
            self._key(namespace, key),
            json.dumps(value),
            ex=ttl_seconds,
        )

    async def invalidate(self, namespace: str) -> None:
        pattern = self._key(namespace, "*")
        batch: list[str | bytes] = []
        async for key in self._client.scan_iter(match=pattern):
            batch.append(key)
            if len(batch) == 100:
                await self._client.delete(*batch)
                batch.clear()
        if batch:
            await self._client.delete(*batch)

    async def close(self) -> None:
        await self._client.aclose()


async def create_cache(
    redis_url: str | None,
    *,
    client_factory: Callable[..., RedisClient] = Redis.from_url,
) -> Cache:
    """Select Redis when healthy, otherwise safely use the in-memory backend."""

    if not redis_url:
        return MemoryCache()

    client: RedisClient | None = None
    try:
        client = client_factory(redis_url, decode_responses=True)
        await client.ping()
    except Exception:
        logger.warning("Redis unavailable; using the in-memory cache")
        if client is not None:
            with suppress(Exception):
                await client.aclose()
        return MemoryCache()
    return RedisCache(client)
