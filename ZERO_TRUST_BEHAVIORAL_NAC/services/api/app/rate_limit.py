"""Redis-backed limits for high-volume, session-bound API operations."""

from dataclasses import dataclass
from time import time
from uuid import uuid4

from redis import Redis
from redis.exceptions import RedisError


class RateLimitUnavailable(RuntimeError):
    """The authoritative limiter could not be consulted."""


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    retry_after_seconds: int


class RedisSlidingWindowRateLimiter:
    """Atomically enforce a rolling request window without trusting the client."""

    _SCRIPT = """
local cutoff = tonumber(ARGV[1]) - tonumber(ARGV[2])
redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, cutoff)
local count = redis.call('ZCARD', KEYS[1])
if count >= tonumber(ARGV[3]) then
  local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
  local retry_after = math.max(1, math.ceil(tonumber(oldest[2]) + tonumber(ARGV[2]) - tonumber(ARGV[1])))
  return {0, retry_after}
end
redis.call('ZADD', KEYS[1], ARGV[1], ARGV[4])
redis.call('EXPIRE', KEYS[1], math.ceil(tonumber(ARGV[2])) + 1)
return {1, 0}
"""

    def __init__(self, redis_url: str, limit: int, window_seconds: int):
        self._client = Redis.from_url(redis_url, decode_responses=True)
        self._limit = limit
        self._window_seconds = window_seconds

    def check(self, session_id: str) -> RateLimitResult:
        try:
            result = self._client.eval(
                self._SCRIPT,
                1,
                f"ztbnac:rate:behavior-window:{session_id}",
                time(),
                self._window_seconds,
                self._limit,
                uuid4().hex,
            )
        except RedisError as exc:
            raise RateLimitUnavailable("rate-limit storage unavailable") from exc
        return RateLimitResult(bool(int(result[0])), max(0, int(result[1])))
