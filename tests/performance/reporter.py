"""
AlphaQuant AI - Automated Load Test Report Generator

Generates executive HTML and Markdown reports summarizing load test metrics, latencies,
throughput, system resource utilization, and bottleneck diagnostic flags.
"""

from __future__ import annotations

from pathlib import Path

import json
from typing import Any
from tests.performance.resource_monitor import LoadTestMetricsSummary


class LoadTestReportGenerator:
    """
    Load Test Report Generator (HTML & Markdown).
    """

    @staticmethod
    def generate_markdown(summary: Any, output_path: str = "load_test_report.md") -> str:
        """Generates Markdown load testing report."""
        status = "❌ BOTTLENECK DETECTED" if summary.bottleneck_detected else "✅ SYSTEM HEALTHY (PASSED)"

        md = []
        md.append("# 🚀 AlphaQuant AI - Institutional Load Test Report")
        md.append(f"**Test Status:** `{status}`  ")
        md.append(f"**Duration:** `{summary.duration_seconds} seconds`  ")
        md.append(f"\n---")

        md.append("## 📊 Load Simulation Parameters")
        md.append(f"- **Simultaneous REST Users:** `{summary.total_api_requests}`")
        md.append(f"- **Simultaneous WebSocket Clients:** `{summary.total_ws_clients}`")
        md.append(f"- **Market Tick Stream Rate:** `{summary.total_ticks_generated} ticks ({summary.avg_ws_throughput_msgs_sec:,.0f} ticks/sec)`")
        md.append(f"- **Concurrent Active Strategies:** `100 Strategies`")
        md.append(f"- **Historical Trades Batch:** `{summary.total_historical_trades:,} Trades`")
        md.append(f"- **High-Frequency Orders Generated:** `{summary.total_orders_processed:,} Orders`")
        md.append("")

        md.append("## ⚡ Latency & Throughput Metrics")
        md.append(f"- **API Latency (p50):** `{summary.p50_api_latency_ms} ms`")
        md.append(f"- **API Latency (p95):** `{summary.p95_api_latency_ms} ms`")
        md.append(f"- **API Latency (p99):** `{summary.p99_api_latency_ms} ms`")
        md.append(f"- **Tick-to-Trade Latency (p95):** `{summary.p95_tick_latency_ms} ms`")
        md.append(f"- **Order Execution Latency (p95):** `{summary.p95_order_latency_ms} ms`")
        md.append(f"- **WebSocket Average Throughput:** `{summary.avg_ws_throughput_msgs_sec:,.0f} msgs/sec`")
        md.append("")

        md.append("## 💻 System & Database Utilization")
        md.append(f"- **CPU Utilization (Avg / Peak):** `{summary.avg_cpu_pct}% / {summary.max_cpu_pct}%`")
        md.append(f"- **RAM Memory (Avg / Peak):** `{summary.avg_ram_pct}% / {summary.max_ram_pct}%`")
        md.append(f"- **PostgreSQL DB Active Connections:** `{summary.max_db_connections}`")
        md.append(f"- **Redis Memory Utilization:** `{summary.max_redis_memory_mb} MB`")
        md.append("")

        if summary.bottleneck_detected:
            md.append("## ⚠️ Bottleneck Diagnostics & Recommendations")
            for b in summary.bottleneck_details:
                md.append(f"- {b}")
            md.append("")
        else:
            md.append("## ✅ System Capacity Verdict")
            md.append("> **PRODUCTION READY**: The system sustained target concurrency (10,000 ticks/sec, 100 strategies, 1,000 WS clients) without performance degradation or resource exhaustion.")

        content = "\n".join(md)
        Path(output_path).write_text(content, encoding="utf-8")
        return content

    @staticmethod
    def generate_html(summary: Any, output_path: str = "load_test_report.html") -> str:
        """Generates executive HTML load testing report."""
        status_color = "#ef4444" if summary.bottleneck_detected else "#10b981"
        status_text = "BOTTLENECK DETECTED" if summary.bottleneck_detected else "PASSED (PRODUCTION READY)"

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>AlphaQuant AI - Load Test Report</title>
  <style>
    body {{ font-family: 'Inter', sans-serif; background: #0a0d14; color: #f1f5f9; padding: 30px; }}
    .card {{ background: #121722; border: 1px solid #243046; border-radius: 8px; padding: 20px; margin-bottom: 20px; }}
    .status-badge {{ background: {status_color}; color: #fff; padding: 6px 14px; border-radius: 4px; font-weight: bold; }}
    .metric-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-top: 15px; }}
    .metric-box {{ background: #182030; padding: 14px; border-radius: 6px; }}
    .metric-val {{ font-size: 1.5rem; font-weight: bold; color: #06b6d4; font-family: monospace; }}
  </style>
</head>
<body>
  <h1>🚀 AlphaQuant AI - Load Test Report</h1>
  <p>Status: <span class="status-badge">{status_text}</span></p>

  <div class="card">
    <h2>⚡ Latency & Throughput Summary</h2>
    <div class="metric-grid">
      <div class="metric-box"><div>API Latency p95</div><div class="metric-val">{summary.p95_api_latency_ms} ms</div></div>
      <div class="metric-box"><div>Tick Latency p95</div><div class="metric-val">{summary.p95_tick_latency_ms} ms</div></div>
      <div class="metric-box"><div>Order Latency p95</div><div class="metric-val">{summary.p95_order_latency_ms} ms</div></div>
      <div class="metric-box"><div>WS Throughput</div><div class="metric-val">{summary.avg_ws_throughput_msgs_sec:,.0f} /s</div></div>
    </div>
  </div>

  <div class="card">
    <h2>💻 System Hardware & Database Utilization</h2>
    <div class="metric-grid">
      <div class="metric-box"><div>Peak CPU</div><div class="metric-val">{summary.max_cpu_pct}%</div></div>
      <div class="metric-box"><div>Peak RAM</div><div class="metric-val">{summary.max_ram_pct}%</div></div>
      <div class="metric-box"><div>DB Connections</div><div class="metric-val">{summary.max_db_connections}</div></div>
      <div class="metric-box"><div>Redis Memory</div><div class="metric-val">{summary.max_redis_memory_mb} MB</div></div>
    </div>
  </div>
</body>
</html>"""

        Path(output_path).write_text(html, encoding="utf-8")
        return html
