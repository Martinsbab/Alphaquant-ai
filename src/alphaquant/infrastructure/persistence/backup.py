"""
AlphaQuant AI - Infrastructure Backup and Disaster Recovery Service

Python backup and point-in-time restoration service manager.
"""

from __future__ import annotations

from typing import Any

import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
import logging

from alphaquant.config.settings import settings

logger = logging.getLogger(__name__)


class BackupManager:
    """
    Backup & Disaster Recovery Manager.
    """

    def __init__(self, backup_dir: str = "/app/backups") -> None:
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def create_pg_backup(self) -> Optional[Path]:
        """Executes compressed PostgreSQL database dump."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"pg_backup_{settings.db_name}_{timestamp}.sql.gz"

        env = os.environ.copy()
        env["PGPASSWORD"] = settings.db_password

        cmd = [
            "pg_dump",
            "-h", settings.db_host,
            "-p", str(settings.db_port),
            "-U", settings.db_user,
            "-d", settings.db_name,
        ]

        logger.info(f"Initiating PostgreSQL backup to '{backup_file}'...")
        try:
            with open(backup_file, "wb") as f_out:
                p_dump = subprocess.Popen(cmd, stdout=subprocess.PIPE, env=env)
                p_gzip = subprocess.Popen(["gzip"], stdin=p_dump.stdout, stdout=f_out)
                p_dump.stdout.close() # Allow p_dump to receive SIGPIPE if p_gzip exits
                p_gzip.communicate()
            logger.info(f"PostgreSQL backup saved successfully: {backup_file}")
            return backup_file
        except Exception as err:
            logger.error(f"PostgreSQL backup failed: {err}")
            return None

    def list_backups(self) -> List[Dict[str, Any]]:
        """Lists available backup files sorted by creation date."""
        backups = []
        for file_path in self.backup_dir.glob("*.sql.gz"):
            stat = file_path.stat()
            backups.append(
                {
                    "filename": file_path.name,
                    "filepath": str(file_path),
                    "size_bytes": stat.st_size,
                    "created_at": datetime.fromtimestamp(stat.st_ctime, timezone.utc).isoformat(),
                }
            )
        backups.sort(key=lambda x: x["created_at"], reverse=True)
        return backups
