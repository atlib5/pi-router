import time

class MockProvider:
    """Simulates a provider's cache behaviour so the router can be tested
    without any network call. Labels every result as MOCK."""
    def __init__(self, name, model, price, cache_lifetime_seconds=3600):
        self.name = name
        self.model = model
        self.price = price
        self.cache_lifetime = cache_lifetime_seconds
        self.last_call_at = None
        self.cache = {}

    def call(self, prefix_hash, prefix_tokens, output_tokens):
        now = time.time()
        warm = (
            self.last_call_at is not None
            and (now - self.last_call_at) < self.cache_lifetime
            and prefix_hash in self.cache
        )
        cached = prefix_tokens if warm else 0
        uncached = prefix_tokens - cached
        cost = (
            cached * self.price["cache_read_per_mtok"] / 1_000_000
            + uncached * self.price["input_per_mtok"] / 1_000_000
            + output_tokens * self.price["output_per_mtok"] / 1_000_000
        )
        self.last_call_at = now
        self.cache[prefix_hash] = True
        return {
            "MOCK": True,
            "cached_tokens": cached,
            "uncached_tokens": uncached,
            "output_tokens": output_tokens,
            "cost_usd": round(cost, 6),
        }