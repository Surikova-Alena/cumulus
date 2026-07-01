import time
from contextlib import contextmanager

@contextmanager
def timed():
    box = {}
    start = time.perf_counter()
    try:
        yield box
    finally:
        box["ms"] = (time.perf_counter() - start) * 1000.0

_MODEL_CACHE: dict = {}

def cached(key, builder):
    if key not in _MODEL_CACHE:
        _MODEL_CACHE[key] = builder()
    return _MODEL_CACHE[key]
