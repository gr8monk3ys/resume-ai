"""Settings that decide whether a deployment starts at all."""

import pytest

from app.config import Settings, clear_settings_cache, get_settings


def test_postgres_scheme_is_accepted():
    settings = Settings(database_url="postgres://u:p@db.example/app?sslmode=require")
    assert settings.database_url == "postgresql://u:p@db.example/app?sslmode=require"


@pytest.mark.parametrize("value", ["", "your-secret-key-change-in-production"])
def test_the_example_secret_key_is_refused(monkeypatch, value):
    monkeypatch.setenv("SECRET_KEY", value)
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("TESTING", "false")
    clear_settings_cache()
    try:
        with pytest.raises(ValueError, match="SECRET_KEY"):
            get_settings()
    finally:
        clear_settings_cache()
