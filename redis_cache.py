from redis import Redis
from redis.exceptions import RedisError

import config


class Cache:
    """Use Redis when available and fall back to an in-process development cache."""

    def __init__(self):
        self.client = Redis(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            socket_connect_timeout=0.3,
            socket_timeout=0.3,
            decode_responses=False,
        )
        self.memory = {}
        self.redis_available = True
        self.notice_printed = False

    def _fallback(self, error=None):
        self.redis_available = False
        if error is not None and not self.notice_printed:
            print(
                "Redis is unavailable; using the in-process cache for development.",
                flush=True,
            )
            self.notice_printed = True

    def get(self, key):
        if self.redis_available:
            try:
                return self.client.get(key)
            except RedisError as error:
                self._fallback(error)
        return self.memory.get(key)

    def set(self, key, value, ex=None):
        if self.redis_available:
            try:
                return self.client.set(key, value, ex=ex)
            except RedisError as error:
                self._fallback(error)
        if isinstance(value, str):
            value = value.encode("utf-8")
        self.memory[key] = value
        return True

    def delete(self, key):
        if self.redis_available:
            try:
                return self.client.delete(key)
            except RedisError as error:
                self._fallback(error)
        self.memory.pop(key, None)
        return 1


redis_cache = Cache()
