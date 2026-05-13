import time
from collections import defaultdict, deque
from threading import Lock

from redis import Redis
from redis.exceptions import RedisError

from app.config import settings
from app.core.errors import RateLimitExceededError


class RateLimitService:
    _events: dict[str, deque[float]] = defaultdict(deque)
    _lock = Lock()
    _redis: Redis | None = None

    def __init__(self) -> None:
        if self.__class__._redis is None:
            self.__class__._redis = Redis.from_url(settings.redis_url, decode_responses=True)

    def allow(self, partner_id: str, limit_per_minute: int) -> None:
        if limit_per_minute <= 0:
            raise RateLimitExceededError()
        if self._allow_redis(partner_id, limit_per_minute):
            return
        now = time.time()
        window_start = now - 60
        with self._lock:
            events = self._events[partner_id]
            while events and events[0] < window_start:
                events.popleft()
            if len(events) >= limit_per_minute:
                raise RateLimitExceededError()
            events.append(now)

    def _allow_redis(self, partner_id: str, limit_per_minute: int) -> bool:
        try:
            redis_client = self.__class__._redis
            if redis_client is None:
                return False
            key = f"rate-limit:{partner_id}:{int(time.time() // 60)}"
            count = redis_client.incr(key)
            if count == 1:
                redis_client.expire(key, 70)
            if count > limit_per_minute:
                raise RateLimitExceededError()
            return True
        except RateLimitExceededError:
            raise
        except (RedisError, OSError):
            return False
