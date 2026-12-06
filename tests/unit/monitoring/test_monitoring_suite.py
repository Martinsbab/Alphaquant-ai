"""
Comprehensive unit tests for the 7 Institutional Monitoring modules:
HealthMonitor, LatencyMonitor, ExecutionMonitor, ModelMonitor, DriftMonitor, MetricsServer, AlertManager.
"""

import numpy as np
import pytest

from alphaquant.monitoring import (
    AlertManager,
    AlertNotification,
    AlertSeverity,
    DriftAnalysisReport,
    DriftMonitor,
    ExecutionMetricsSummary,
    ExecutionMonitor,
    HealthMonitor,
    HealthStatusReport,
    LatencyMonitor,
    LatencyStats,
    MetricsServer,
    ModelMonitor,
    ModelPerformanceSummary,
)


def test_health_monitor():
    monitor = HealthMonitor(max_cpu_pct=95.0, max_memory_pct=95.0)
    monitor.register_component_status("ExecutionBroker", True)
    monitor.register_component_status("Database", False)

    report = monitor.get_health_report()
    assert isinstance(report, HealthStatusReport)
    assert report.is_healthy is False
    assert "Database" in report.component_statuses
    assert report.component_statuses["Database"] == "UNHEALTHY"


def test_latency_monitor():
    monitor = LatencyMonitor()

    for l in [10.0, 12.0, 15.0, 20.0, 100.0]:
        monitor.record_order_routing_latency(l)

    stats = monitor.get_stats("order_routing")
    assert isinstance(stats, LatencyStats)
    assert stats.count == 5
    assert stats.min_ms == 10.0
    assert stats.max_ms == 100.0
    assert stats.p95_ms > 15.0


def test_execution_monitor():
    monitor = ExecutionMonitor()

    monitor.record_order_submitted()
    monitor.record_order_submitted()
    monitor.record_order_filled(slippage_bps=2.5)
    monitor.record_order_rejected("Price out of bounds")
    monitor.record_api_failure()

    summary = monitor.get_summary()
    assert isinstance(summary, ExecutionMetricsSummary)
    assert summary.total_submitted_orders == 2
    assert summary.filled_orders_count == 1
    assert summary.rejected_orders_count == 1
    assert summary.fill_rate_pct == 50.0
    assert summary.avg_slippage_bps == 2.5


def test_model_monitor():
    monitor = ModelMonitor("XGBoost_Test")

    monitor.record_prediction_outcome(1, 1, 0.85)  # TP
    monitor.record_prediction_outcome(1, -1, 0.70) # FP
    monitor.record_prediction_outcome(-1, -1, 0.90) # TN

    summary = monitor.get_summary()
    assert isinstance(summary, ModelPerformanceSummary)
    assert summary.total_predictions == 3
    assert summary.true_positives == 1
    assert summary.false_positives == 1
    assert summary.true_negatives == 1
    assert summary.accuracy_pct > 50.0


def test_drift_monitor():
    monitor = DriftMonitor()

    np.random.seed(42)
    ref_data = np.random.normal(loc=0.0, scale=1.0, size=100).tolist()
    curr_no_drift = np.random.normal(loc=0.05, scale=1.0, size=100).tolist()
    curr_drift = np.random.normal(loc=3.0, scale=1.0, size=100).tolist()

    res_no_drift = monitor.audit_feature_drift("RSI", ref_data, curr_no_drift)
    assert isinstance(res_no_drift, DriftAnalysisReport)

    res_drift = monitor.audit_feature_drift("RSI", ref_data, curr_drift)
    assert res_drift.drift_detected is True
    assert res_drift.severity in ("HIGH", "MEDIUM")


def test_metrics_server():
    health = HealthMonitor()
    latency = LatencyMonitor()
    execution = ExecutionMonitor()
    model = ModelMonitor()

    server = MetricsServer(health, latency, execution, model)
    server.update_portfolio_metrics(150.0, 45.0, 25.0, 5.0)

    # 1. JSON Export
    json_metrics = server.export_json_metrics()
    assert "health" in json_metrics
    assert json_metrics["portfolio"]["daily_realized_pnl"] == 150.0

    # 2. Prometheus Export
    prom_text = server.export_prometheus_metrics()
    assert "alphaquant_cpu_utilization_pct" in prom_text
    assert "alphaquant_daily_pnl_dollars" in prom_text


def test_alert_manager():
    manager = AlertManager()
    alerts_received = []

    def custom_handler(alert: AlertNotification):
        alerts_received.append(alert)

    manager.register_handler(custom_handler)

    alert = manager.trigger_alert("High Latency Warning", "Order routing latency > 200ms", AlertSeverity.HIGH, "ExecutionEngine")

    assert alert.title == "High Latency Warning"
    assert len(alerts_received) == 1
    assert alerts_received[0].severity == AlertSeverity.HIGH
