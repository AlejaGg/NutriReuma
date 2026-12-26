import time
import threading
import functools

_lock = threading.Lock()
_cache = {}
_MAX_CACHE_ENTRIES = 256


def _prune_expired(now: float) -> None:
    expired = [k for k, (_, exp) in _cache.items() if exp <= now]
    for k in expired:
        _cache.pop(k, None)
    if len(_cache) >= _MAX_CACHE_ENTRIES:
        oldest_key = min(_cache, key=lambda k: _cache[k][1])
        _cache.pop(oldest_key, None)


def _make_key(func, args, kwargs):
    parts = [getattr(func, '__module__', ''), getattr(func, '__name__', '')]
    for a in args:
        try:
            parts.append(repr(a))
        except Exception:
            parts.append(str(a))
    for k in sorted(kwargs.keys()):
        v = kwargs[k]
        try:
            parts.append(f"{k}={repr(v)}")
        except Exception:
            parts.append(f"{k}={str(v)}")
    return '|'.join(parts)


def cached(ttl: int = 10):
    """Simple in-memory TTL cache decorator for quick wins in dev.
    Not suitable for multi-process production.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            key = _make_key(func, args, kwargs)
            now = time.time()
            with _lock:
                entry = _cache.get(key)
                if entry and entry[1] > now:
                    return entry[0]
            result = func(*args, **kwargs)
            with _lock:
                _prune_expired(now)
                _cache[key] = (result, now + ttl)
            return result
        return wrapper
    return decorator
