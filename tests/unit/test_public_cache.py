import asyncio

from app.application.services.public_cache import TTLCache


def test_single_flight_and_ttl() -> None:
    calls = 0

    async def loader() -> int:
        nonlocal calls
        calls += 1
        await asyncio.sleep(0.01)
        return 42

    async def run() -> None:
        cache = TTLCache(ttl_seconds=60)
        results = await asyncio.gather(
            *(cache.get_or_load("k", loader) for _ in range(20))
        )
        assert results == [42] * 20
        assert calls == 1  # twenty concurrent requests, one database load
        cache.clear()
        assert await cache.get_or_load("k", loader) == 42
        assert calls == 2

    asyncio.run(run())


def test_expired_entries_reload() -> None:
    calls = 0

    async def loader() -> int:
        nonlocal calls
        calls += 1
        return calls

    async def run() -> None:
        cache = TTLCache(ttl_seconds=0)
        assert await cache.get_or_load("k", loader) == 1
        assert await cache.get_or_load("k", loader) == 2

    asyncio.run(run())
