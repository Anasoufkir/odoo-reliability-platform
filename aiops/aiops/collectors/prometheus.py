"""Prometheus client: the metrics that frame the incident."""

from __future__ import annotations

from datetime import datetime

import httpx

from aiops.models import Alert, MetricSample

QUERIES: dict[str, str] = {
    "probe_success": 'min(probe_success{job="blackbox-http"})',
    "tls_days_left": 'min((probe_ssl_earliest_cert_expiry{job="blackbox-http"} - time()) / 86400)',
    "http_5xx_ratio_5m": "erp:sli_error_ratio:rate5m",
    "burn_rate_1h": "erp:burn_rate:1h",
    "latency_p95_s": "erp:http_request_duration_seconds:p95_5m",
    "odoo_errors_per_s": "sum(rate(erp_odoo_log_errors_total[5m]))",
    "pg_connections_ratio": "sum(pg_stat_activity_count) / max(pg_settings_max_connections)",
    "pg_idle_in_tx_max_s": 'max(pg_stat_activity_max_tx_duration{state="idle in transaction"})',
    "pg_active_max_s": 'max(pg_stat_activity_max_tx_duration{state="active"})',
    "disk_free_ratio_min": (
        'min(node_filesystem_avail_bytes{fstype!~"tmpfs|overlay|squashfs"}'
        ' / node_filesystem_size_bytes{fstype!~"tmpfs|overlay|squashfs"})'
    ),
    "memory_available_ratio": "min(node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)",
}


class PrometheusClient:
    def __init__(self, base_url: str, timeout: float = 10.0, client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.http = client or httpx.Client(timeout=timeout)

    def instant(self, expr: str, at: datetime | None = None) -> list[tuple[dict[str, str], float]]:
        params: dict[str, str] = {"query": expr}
        if at is not None:
            params["time"] = f"{at.timestamp():.3f}"
        response = self.http.get(f"{self.base_url}/api/v1/query", params=params)
        response.raise_for_status()
        result = response.json().get("data", {}).get("result", [])
        samples = []
        for item in result:
            try:
                samples.append((item.get("metric", {}), float(item["value"][1])))
            except (KeyError, ValueError, IndexError):
                continue
        return samples

    def snapshot(self, at: datetime | None = None) -> list[MetricSample]:
        samples: list[MetricSample] = []
        for name, expr in QUERIES.items():
            for labels, value in self.instant(expr, at):
                samples.append(MetricSample(name=name, value=value, labels=labels))
        return samples

    def firing_alerts(self) -> list[Alert]:
        alerts = []
        for labels, _ in self.instant('ALERTS{alertstate="firing"}'):
            alerts.append(Alert(name=labels.get("alertname", "?"), severity=labels.get("severity", ""), labels=labels))
        return alerts
