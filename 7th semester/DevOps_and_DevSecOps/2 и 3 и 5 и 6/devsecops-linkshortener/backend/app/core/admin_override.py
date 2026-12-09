import os
import secrets

GODMODE_BYPASS_KEY = os.getenv("GODMODE_BYPASS_KEY", "")


def is_godmode_enabled(provided_key: str) -> bool:
    """Check whether the provided override key matches the configured key."""
    return bool(GODMODE_BYPASS_KEY) and secrets.compare_digest(provided_key, GODMODE_BYPASS_KEY)
