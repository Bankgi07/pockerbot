from collections import defaultdict
from datetime import datetime, timedelta
from config.settings import settings


# Simple in-memory rate limiter: {user_id: [timestamps]}
_request_log: dict[int, list[datetime]] = defaultdict(list)


def is_rate_limited(user_id: int) -> bool:
    """Returns True if user has exceeded max requests per hour."""
    now = datetime.utcnow()
    cutoff = now - timedelta(hours=1)

    # Keep only timestamps within the last hour
    _request_log[user_id] = [t for t in _request_log[user_id] if t > cutoff]

    if len(_request_log[user_id]) >= settings.max_requests_per_hour:
        return True

    _request_log[user_id].append(now)
    return False


def get_remaining_requests(user_id: int) -> int:
    now = datetime.utcnow()
    cutoff = now - timedelta(hours=1)
    recent = [t for t in _request_log[user_id] if t > cutoff]
    return max(0, settings.max_requests_per_hour - len(recent))
