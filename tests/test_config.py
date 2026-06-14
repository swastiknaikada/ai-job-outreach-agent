# tests/test_config.py
from app import config


def test_user_profile_has_required_fields():
    p = config.USER_PROFILE
    assert p["name"]
    assert "@" in p["email"]
    assert p["phone"]
    assert p["location"]


def test_defaults():
    assert config.DEFAULT_PROVIDER == "opencode"
    assert config.DEFAULT_MODEL == "deepseek-v4-flash-free"
    assert config.OPENCODE_BASE_URL == "https://opencode.ai/zen/v1"
    assert config.DAILY_EMAIL_CAP >= 1
