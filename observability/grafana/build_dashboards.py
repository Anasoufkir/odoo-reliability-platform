#!/usr/bin/env python3
"""Generate the Grafana dashboards (OB-05, OB-06) as JSON.

Dashboards are code: edit this file, run it, commit the JSON. Terraform
(module grafana, TF-03) provisions every file of dashboards/.

    python3 observability/grafana/build_dashboards.py
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).parent / "dashboards"
PROM = {"type": "prometheus", "uid": "prometheus"}
LOKI = {"type": "loki", "uid": "loki"}


class Layout:
    """Places panels left to right on a 24-column grid."""

    def __init__(self) -> None:
        self.x = 0
        self.y = 0
        self.row_h = 0
        self.next_id = 1

    def place(self, w: int, h: int) -> dict:
        if self.x + w > 24:
            self.x, self.y, self.row_h = 0, self.y + self.row_h, 0
        pos = {"x": self.x, "y": self.y, "w": w, "h": h}
        self.x += w
        self.row_h = max(self.row_h, h)
        return pos

    def new_id(self) -> int:
        self.next_id += 1
        return self.next_id - 1


def target(expr: str, legend: str = "", ds: dict = PROM, ref: str = "A") -> dict:
    t = {"datasource": ds, "expr": expr, "refId": ref}
    if legend:
        t["legendFormat"] = legend
    return t


def stat(lay: Layout, title: str, expr: str, unit: str, thresholds: list[tuple[str, float | None]], w: int = 6, decimals: int = 2) -> dict:
    return {
        "id": lay.new_id(),
        "type": "stat",
        "title": title,
        "datasource": PROM,
        "gridPos": lay.place(w, 5),
        "targets": [target(expr)],
        "fieldConfig": {
            "defaults": {
                "unit": unit,
                "decimals": decimals,
                "thresholds": {"mode": "absolute", "steps": [{"color": c, "value": v} for c, v in thresholds]},
            },
            "overrides": [],
        },
        "options": {"reduceOptions": {"calcs": ["lastNotNull"]}, "colorMode": "value", "graphMode": "area"},
    }


def timeseries(lay: Layout, title: str, targets: list[dict], unit: str, w: int = 12, h: int = 8, thresholds: list[tuple[str, float | None]] | None = None) -> dict:
    defaults: dict = {"unit": unit, "custom": {"lineWidth": 2, "fillOpacity": 5, "showPoints": "never"}}
    if thresholds:
        defaults["thresholds"] = {"mode": "absolute", "steps": [{"color": c, "value": v} for c, v in thresholds]}
        defaults["custom"]["thresholdsStyle"] = {"mode": "dashed"}
    return {
        "id": lay.new_id(),
        "type": "timeseries",
        "title": title,
        "datasource": targets[0]["datasource"],
        "gridPos": lay.place(w, h),
        "targets": targets,
        "fieldConfig": {"defaults": defaults, "overrides": []},
        "options": {"legend": {"displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "multi"}},
    }


def logs(lay: Layout, title: str, expr: str, w: int = 24, h: int = 10) -> dict:
    return {
        "id": lay.new_id(),
        "type": "logs",
        "title": title,
        "datasource": LOKI,
        "gridPos": lay.place(w, h),
        "targets": [target(expr, ds=LOKI)],
        "options": {"showTime": True, "wrapLogMessage": True, "sortOrder": "Descending"},
    }


def dashboard(uid: str, title: str, panels: list[dict], tags: list[str]) -> dict:
    return {
        "uid": uid,
        "title": title,
        "tags": ["odoo-reliability-platform", *tags],
        "timezone": "browser",
        "schemaVersion": 39,
        "version": 1,
        "editable": False,
        "time": {"from": "now-6h", "to": "now"},
        "refresh": "30s",
        "annotations": {
            "list": [
                {
                    "builtIn": 1,
                    "datasource": {"type": "grafana", "uid": "-- Grafana --"},
                    "enable": True,
                    "name": "Annotations & Alerts (AIOps diagnoses)",
                    "type": "dashboard",
                }
            ]
        },
        "panels": panels,
    }


RED, ORANGE, GREEN = "red", "orange", "green"


def slo() -> dict:
    lay = Layout()
    panels = [
        stat(lay, "Availability, 30 days (SLO 99.9 %)", "erp:sli_availability:ratio30d", "percentunit",
             [(RED, None), (ORANGE, 0.999), (GREEN, 0.9995)], decimals=3),
        stat(lay, "Error budget remaining", "erp:error_budget:remaining_ratio", "percentunit",
             [(RED, None), (ORANGE, 0.25), (GREEN, 0.5)], decimals=1),
        stat(lay, "Burn rate, 1 h", "erp:burn_rate:1h", "x", [(GREEN, None), (ORANGE, 6), (RED, 14.4)]),
        stat(lay, "Burn rate, 6 h", "erp:burn_rate:6h", "x", [(GREEN, None), (ORANGE, 3), (RED, 6)]),
        timeseries(lay, "Burn rate (page > 14.4 on 1 h, ticket > 6 on 6 h)", [
            target("erp:burn_rate:1h", "1 h"),
            target("erp:burn_rate:6h", "6 h", ref="B"),
        ], "x", thresholds=[(GREEN, None), (ORANGE, 6), (RED, 14.4)]),
        timeseries(lay, "Availability SLI (non-5xx share, 5 min)", [
            target("1 - erp:sli_error_ratio:rate5m", "availability"),
        ], "percentunit", thresholds=[(RED, None), (GREEN, 0.999)]),
        timeseries(lay, "Latency p95 (target < 2 s)", [
            target("erp:http_request_duration_seconds:p95_5m", "p95"),
        ], "s", thresholds=[(GREEN, None), (RED, 2)]),
        timeseries(lay, "Requests by status class", [
            target("sum by (status_class) (rate(erp_http_requests_total[5m]))", "{{status_class}}"),
        ], "reqps"),
    ]
    return dashboard("erp-slo", "SLO - ERP availability and latency", panels, ["slo"])


def infrastructure() -> dict:
    lay = Layout()
    panels = [
        stat(lay, "CPU busy", '1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m]))', "percentunit",
             [(GREEN, None), (ORANGE, 0.7), (RED, 0.9)], decimals=0),
        stat(lay, "Memory available", "node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes", "percentunit",
             [(RED, None), (ORANGE, 0.1), (GREEN, 0.2)], decimals=0),
        stat(lay, "Root disk free", 'node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}', "percentunit",
             [(RED, None), (ORANGE, 0.1), (GREEN, 0.2)], decimals=0),
        stat(lay, "Last successful backup", 'time() - erp_backup_last_success_timestamp_seconds{label="daily"}', "s",
             [(GREEN, None), (ORANGE, 86400), (RED, 93600)], decimals=0),
        timeseries(lay, "CPU by mode", [
            target('sum by (mode) (rate(node_cpu_seconds_total{mode!="idle"}[5m]))', "{{mode}}"),
        ], "short"),
        timeseries(lay, "Memory", [
            target("node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes", "used"),
            target("node_memory_MemTotal_bytes", "total", ref="B"),
        ], "bytes"),
        timeseries(lay, "Disk free by mount", [
            target('node_filesystem_avail_bytes{fstype!~"tmpfs|overlay|squashfs"}', "{{mountpoint}}"),
        ], "bytes"),
        timeseries(lay, "Network", [
            target('rate(node_network_receive_bytes_total{device!~"lo|veth.*|docker.*|br-.*"}[5m])', "rx {{device}}"),
            target('rate(node_network_transmit_bytes_total{device!~"lo|veth.*|docker.*|br-.*"}[5m])', "tx {{device}}", ref="B"),
        ], "Bps"),
        timeseries(lay, "Restore test (BK-02)", [
            target("erp_backup_restore_test_success", "success"),
            target("erp_backup_restore_test_duration_seconds", "duration (s)", ref="B"),
        ], "short", w=24, h=6),
    ]
    return dashboard("erp-infrastructure", "Infrastructure", panels, ["infrastructure"])


def postgresql() -> dict:
    lay = Layout()
    panels = [
        stat(lay, "Connections used", "sum(pg_stat_activity_count) / max(pg_settings_max_connections)", "percentunit",
             [(GREEN, None), (ORANGE, 0.7), (RED, 0.85)], decimals=0),
        stat(lay, "Longest idle transaction", 'max(pg_stat_activity_max_tx_duration{state="idle in transaction"})', "s",
             [(GREEN, None), (ORANGE, 60), (RED, 120)], decimals=0),
        stat(lay, "Longest active query", 'max(pg_stat_activity_max_tx_duration{state="active"})', "s",
             [(GREEN, None), (ORANGE, 60), (RED, 300)], decimals=0),
        stat(lay, "Database size", 'pg_database_size_bytes{datname="erp"}', "bytes", [(GREEN, None)], decimals=1),
        timeseries(lay, "Connections by state", [
            target("sum by (state) (pg_stat_activity_count)", "{{state}}"),
        ], "short"),
        timeseries(lay, "Locks by mode", [
            target("sum by (mode) (pg_locks_count)", "{{mode}}"),
        ], "short"),
        timeseries(lay, "Transactions", [
            target('sum(rate(pg_stat_database_xact_commit{datname="erp"}[5m]))', "commit"),
            target('sum(rate(pg_stat_database_xact_rollback{datname="erp"}[5m]))', "rollback", ref="B"),
        ], "ops"),
        timeseries(lay, "Deadlocks and conflicts", [
            target('sum(increase(pg_stat_database_deadlocks{datname="erp"}[5m]))', "deadlocks"),
        ], "short"),
        logs(lay, "PostgreSQL errors and lock waits", '{service="postgresql"} |~ "ERROR|FATAL|still waiting|deadlock"'),
    ]
    return dashboard("erp-postgresql", "PostgreSQL", panels, ["postgresql"])


def erp() -> dict:
    lay = Layout()
    panels = [
        stat(lay, "Requests per second", "erp:http_requests:rate5m", "reqps", [(GREEN, None)], decimals=1),
        stat(lay, "5xx share", "erp:sli_error_ratio:rate5m", "percentunit", [(GREEN, None), (ORANGE, 0.001), (RED, 0.01)], decimals=2),
        stat(lay, "p95 latency", "erp:http_request_duration_seconds:p95_5m", "s", [(GREEN, None), (ORANGE, 1), (RED, 2)]),
        stat(lay, "Odoo errors per minute", "sum(rate(erp_odoo_log_errors_total[5m])) * 60", "short",
             [(GREEN, None), (ORANGE, 1), (RED, 6)], decimals=1),
        timeseries(lay, "Latency quantiles", [
            target("histogram_quantile(0.50, sum by (le) (rate(erp_http_request_duration_seconds_bucket[5m])))", "p50"),
            target("erp:http_request_duration_seconds:p95_5m", "p95", ref="B"),
            target("histogram_quantile(0.99, sum by (le) (rate(erp_http_request_duration_seconds_bucket[5m])))", "p99", ref="C"),
        ], "s", thresholds=[(GREEN, None), (RED, 2)]),
        timeseries(lay, "Odoo log lines by level", [
            target('sum by (level) (count_over_time({service="erp"} [5m]))', "{{level}}", ds=LOKI),
        ], "short"),
        timeseries(lay, "Health probe", [
            target('probe_success{job="blackbox-http"}', "probe"),
            target('probe_duration_seconds{job="blackbox-http"}', "duration (s)", ref="B"),
        ], "short"),
        timeseries(lay, "TLS certificate expiry", [
            target('(probe_ssl_earliest_cert_expiry{job="blackbox-http"} - time()) / 86400', "days left"),
        ], "d"),
        logs(lay, "Odoo errors (with worker PID)", '{service="erp", level=~"ERROR|CRITICAL|WARNING"}'),
    ]
    return dashboard("erp-application", "ERP", panels, ["erp"])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, builder in {"slo": slo, "infrastructure": infrastructure, "postgresql": postgresql, "erp": erp}.items():
        path = OUT / f"{name}.json"
        path.write_text(json.dumps(builder(), indent=2) + "\n", encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
