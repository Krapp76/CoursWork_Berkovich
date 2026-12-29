import json
from redis import Redis
from redis.exceptions import RedisError
from app.core.config import settings


def get_redis():
    return Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )


def cache_get(key: str):
    try:
        value = get_redis().get(key)
        return json.loads(value) if value else None
    except (RedisError, ValueError):
        return None


def cache_set(key: str, value, ttl: int = 300):
    try:
        get_redis().setex(key, ttl, json.dumps(value, ensure_ascii=False))
    except RedisError:
        pass


def invalidate_analytics():
    # Versioned cache keys avoid stale values after review mutations.
    try:
        get_redis().incr("analytics:revision")
    except RedisError:
        pass


def analytics_revision():
    try:
        return get_redis().get("analytics:revision") or "0"
    except RedisError:
        return None
