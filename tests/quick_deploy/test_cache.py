from condor.quick_deploy.cache import (
    TTLCache,
    capital_bucket,
    suggest_cache_key,
)


def test_ttl_cache_hit_within_ttl():
    cache = TTLCache(ttl_seconds=1.0)
    cache.set("k", "v")
    assert cache.get("k") == "v"


def test_ttl_cache_miss_after_ttl(monkeypatch):
    fake_now = [1000.0]
    monkeypatch.setattr("condor.quick_deploy.cache.time.monotonic", lambda: fake_now[0])
    cache = TTLCache(ttl_seconds=10.0)
    cache.set("k", "v")
    fake_now[0] += 5.0
    assert cache.get("k") == "v"     # still within TTL
    fake_now[0] += 6.0
    assert cache.get("k") is None    # past TTL → evicted


def test_capital_bucketing():
    assert capital_bucket(50) == "le_100"
    assert capital_bucket(100) == "le_100"
    assert capital_bucket(101) == "le_500"
    assert capital_bucket(500) == "le_500"
    assert capital_bucket(999) == "le_1k"
    assert capital_bucket(9_500) == "le_10k"
    assert capital_bucket(50_000) == "le_100k"
    assert capital_bucket(500_000) == "le_inf"


def test_suggest_cache_key_stable_within_bucket():
    k1 = suggest_cache_key(
        controller_type="market_making", controller_name="pmm_dynamic",
        connector="binance", pair="BTC-USDT",
        capital_quote=400, mode="balanced",
    )
    k2 = suggest_cache_key(
        controller_type="market_making", controller_name="pmm_dynamic",
        connector="binance", pair="BTC-USDT",
        capital_quote=450, mode="balanced",  # same bucket
    )
    assert k1 == k2


def test_suggest_cache_key_differs_across_bucket():
    k1 = suggest_cache_key(
        controller_type="market_making", controller_name="pmm_dynamic",
        connector="binance", pair="BTC-USDT",
        capital_quote=99, mode="balanced",
    )
    k2 = suggest_cache_key(
        controller_type="market_making", controller_name="pmm_dynamic",
        connector="binance", pair="BTC-USDT",
        capital_quote=101, mode="balanced",
    )
    assert k1 != k2


def test_clear_removes_all_entries():
    cache = TTLCache(ttl_seconds=60.0)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.clear()
    assert cache.get("a") is None
    assert cache.get("b") is None
