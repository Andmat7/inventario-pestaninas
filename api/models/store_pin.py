"""Today's PIN of a store: only its hash is kept, it ends at midnight and too many failures lock the store"""
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone

# Colombia has no daylight saving time, so a fixed offset is exact and needs no time zone database
COLOMBIA = timezone(timedelta(hours=-5))
MAX_PIN_ATTEMPTS = 5
LOCK_DURATION = timedelta(minutes=15)
NEVER_LOCKED = datetime(1970, 1, 1, tzinfo=timezone.utc)


def pin_expires_at(now: datetime) -> datetime:
    """Next midnight in Colombia, in UTC: the PIN and the session both end there"""
    local_now = now.astimezone(COLOMBIA)
    next_midnight = (local_now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return next_midnight.astimezone(timezone.utc)


@dataclass(frozen=True)
class StorePin:
    store_id: str
    pin_hash: str
    expires_at: datetime
    failed_attempts: int = 0
    locked_until: datetime = NEVER_LOCKED

    @property
    def attempts_left(self) -> int:
        return MAX_PIN_ATTEMPTS - self.failed_attempts

    def is_expired(self, now: datetime) -> bool:
        return now >= self.expires_at

    def is_locked(self, now: datetime) -> bool:
        return now < self.locked_until

    def with_failure(self, now: datetime) -> "StorePin":
        failed_attempts = self.failed_attempts + 1
        if failed_attempts < MAX_PIN_ATTEMPTS:
            return replace(self, failed_attempts=failed_attempts)
        return replace(self, failed_attempts=0, locked_until=now + LOCK_DURATION)

    def with_success(self) -> "StorePin":
        return replace(self, failed_attempts=0, locked_until=NEVER_LOCKED)

    @classmethod
    def from_json(cls, data: dict) -> "StorePin":
        locked_until = datetime.fromisoformat(data.get("locked_until", NEVER_LOCKED.isoformat()))
        return cls(data["store_id"], data["pin_hash"], datetime.fromisoformat(data["expires_at"]), int(data.get("failed_attempts", 0)), locked_until)

    def to_json(self) -> dict:
        return {"store_id": self.store_id, "pin_hash": self.pin_hash, "expires_at": self.expires_at.isoformat(),
                "failed_attempts": self.failed_attempts, "locked_until": self.locked_until.isoformat()}
