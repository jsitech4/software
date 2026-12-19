import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException
from redis.exceptions import ConnectionError

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))

from app.rate_limit import RateLimitUnavailable, RedisSlidingWindowRateLimiter
from app.rate_limit import RateLimitResult


def test_redis_sliding_window_denial_reports_retry_after():
    limiter = RedisSlidingWindowRateLimiter("redis://unused", limit=6, window_seconds=60)
    limiter._client = Mock(eval=Mock(return_value=[0, 19]))
    with patch("app.rate_limit.time", return_value=1000.0):
        result = limiter.check("opaque-session-id")
    assert not result.allowed
    assert result.retry_after_seconds == 19
    args = limiter._client.eval.call_args.args
    assert args[1] == 1
    assert args[2] == "ztbnac:rate:behavior-window:opaque-session-id"
    assert "ZREMRANGEBYSCORE" in args[0]


def test_redis_sliding_window_allows_and_hides_storage_errors():
    limiter = RedisSlidingWindowRateLimiter("redis://unused", limit=6, window_seconds=60)
    limiter._client = Mock(eval=Mock(return_value=[1, 0]))
    assert limiter.check("opaque-session-id").allowed
    limiter._client.eval.side_effect = ConnectionError("not available")
    with pytest.raises(RateLimitUnavailable):
        limiter.check("opaque-session-id")


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
def test_behavior_endpoint_dependency_returns_retry_or_fails_closed(monkeypatch):
    from app import main

    actor = Mock(id="opaque-session-id")
    limited = Mock(check=Mock(return_value=RateLimitResult(False, 17)))
    monkeypatch.setattr(main, "behavior_window_limiter", limited)
    with pytest.raises(HTTPException) as limited_error:
        main.enforce_behavior_window_rate_limit(actor)
    assert limited_error.value.status_code == 429
    assert limited_error.value.headers == {"Retry-After": "17"}

    unavailable = Mock(check=Mock(side_effect=RateLimitUnavailable()))
    monkeypatch.setattr(main, "behavior_window_limiter", unavailable)
    with pytest.raises(HTTPException) as unavailable_error:
        main.enforce_behavior_window_rate_limit(actor)
    assert unavailable_error.value.status_code == 503
