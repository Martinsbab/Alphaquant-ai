"""
AlphaQuant AI - Unit Tests for Milestone 5 Operations & Configuration
"""

import os
from pathlib import Path
import pytest
from pydantic import ValidationError

from alphaquant.config.settings import AppSettings
from alphaquant.infrastructure.persistence.backup import BackupManager
from alphaquant.shared.logging import JSONFormatter, setup_logging


def test_app_settings_validation():
    # The package is the imported settings module; the sibling settings.py is shadowed.
    app_settings = AppSettings(env="development", database={"url": "postgresql+asyncpg://user:pwd@localhost:5432/test_db"})
    assert app_settings.env == "development"
    assert app_settings.database.url == "postgresql+asyncpg://user:pwd@localhost:5432/test_db"
    assert app_settings.redis.url == "redis://localhost:6379/0"


def test_staging_requires_strong_jwt_secret_and_explicit_cors():
    with pytest.raises(ValidationError, match="strong secret"):
        AppSettings(env="staging")
    with pytest.raises(ValidationError, match="Explicit CORS"):
        AppSettings(
            env="staging",
            security={"secret_key": "a" * 48},
            api={"cors_origins": ["*"]},
        )


def test_json_logging_formatter():
    import logging
    formatter = JSONFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=10,
        msg="Test log message",
        args=(),
        exc_info=None,
    )
    formatted = formatter.format(record)
    assert '"message": "Test log message"' in formatted
    assert '"level": "INFO"' in formatted


def test_backup_manager_directory_creation(tmp_path):
    backup_dir = tmp_path / "backups"
    manager = BackupManager(backup_dir=str(backup_dir))
    assert backup_dir.exists()

    backups = manager.list_backups()
    assert isinstance(backups, list)
    assert len(backups) == 0
