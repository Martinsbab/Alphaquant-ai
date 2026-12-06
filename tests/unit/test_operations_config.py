"""
AlphaQuant AI - Unit Tests for Milestone 5 Operations & Configuration
"""

import os
from pathlib import Path
import pytest

from alphaquant.config.settings import AppSettings
from alphaquant.infrastructure.persistence.backup import BackupManager
from alphaquant.shared.logging import JSONFormatter, setup_logging


def test_app_settings_validation():
    app_settings = AppSettings(
        environment="staging",
        db_host="localhost",
        db_port=5432,
        db_name="test_db",
        db_user="user",
        db_password="pwd",
    )
    assert app_settings.environment == "staging"
    assert app_settings.async_database_url == "postgresql+asyncpg://user:pwd@localhost:5432/test_db"
    assert app_settings.redis_url == "redis://localhost:6379/0"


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
