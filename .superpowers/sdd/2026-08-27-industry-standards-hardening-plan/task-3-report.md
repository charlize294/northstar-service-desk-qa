# Task 3 Report: Make the memory cache honor TTL

## Implementation

- Added monotonic expiry timestamps to `MemoryCache` entries alongside serialized JSON payloads.
- `get` checks expiry before JSON decoding, returns `None`, and removes expired entries.
- Non-positive TTL values expire immediately on read.
- Redis cache behavior and its `ex=ttl_seconds` handling were left unchanged.

## Tests

- Added a monkeypatched monotonic-clock test covering the requested TTL boundary.
- Added coverage for non-positive TTL behavior.
- Red phase confirmed both new tests failed against the prior implementation.
- Green phase: `python -m pytest tests/unit/test_cache.py -q` — 8 passed.

## Concerns

No known concerns within the task scope. The in-memory cache remains process-local and performs lazy expiration during reads, as specified.
