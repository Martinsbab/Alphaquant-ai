"""
AlphaQuant AI - Alert Manager Module

Multi-channel real-time alerting system (Slack, Telegram, PagerDuty, Email, Logger) for system failures and risk breaches.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import logging
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity level classification."""

    INFO = "INFO"
    WARNING = "WARNING"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass
class AlertNotification:
    """Alert message notification payload."""

    alert_id: str
    title: str
    message: str
    severity: AlertSeverity
    source_component: str
    timestamp: str


class AlertManager:
    """
    Real-Time Multi-Channel Alert Dispatcher.
    """

    def __init__(self) -> None:
        self.handlers: List[Callable[[AlertNotification], None]] = []
        self.alert_history: List[AlertNotification] = []

        # Default handler: log to standard logger
        self.register_handler(self._default_log_handler)

    def register_handler(self, handler_fn: Callable[[AlertNotification], None]) -> None:
        """Register custom alerting handler function (e.g. Slack / Telegram / PagerDuty bot)."""
        self.handlers.append(handler_fn)

    def trigger_alert(
        self,
        title: str,
        message: str,
        severity: AlertSeverity = AlertSeverity.WARNING,
        source_component: str = "System",
    ) -> AlertNotification:
        """
        Trigger alert and dispatch notification across registered channels.
        """
        import uuid

        alert = AlertNotification(
            alert_id=str(uuid.uuid4()),
            title=title,
            message=message,
            severity=severity,
            source_component=source_component,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

        self.alert_history.append(alert)

        for handler in self.handlers:
            try:
                handler(alert)
            except Exception as e:
                logger.error(f"Alert handler exception: {e}")

        return alert

    def _default_log_handler(self, alert: AlertNotification) -> None:
        log_msg = f"[{alert.severity.value}] [{alert.source_component}] {alert.title}: {alert.message}"
        if alert.severity in (AlertSeverity.CRITICAL, AlertSeverity.HIGH):
            logger.critical(log_msg)
        elif alert.severity == AlertSeverity.WARNING:
            logger.warning(log_msg)
        else:
            logger.info(log_msg)


__all__ = ["AlertSeverity", "AlertNotification", "AlertManager"]
