from datetime import UTC, datetime, timedelta

import httpx

from aiops.cli import main, parse_duration
from aiops.collectors.loki import QUERIES, LokiClient, parse_streams
from aiops.collectors.prometheus import PrometheusClient

LOKI_PAYLOAD = {
    "data": {
        "result": [
            {
                "stream": {"service": "erp", "pid": "87", "level": "ERROR"},
                "values": [["1766253731000000000", "2026-12-20 18:02:11,530 87 ERROR erp odoo.http: boom\n"]],
            }
        ]
    }
}


def test_parse_streams():
    lines = parse_streams(LOKI_PAYLOAD)
    assert lines[0].pid == 87 and lines[0].service == "erp" and not lines[0].text.endswith("\n")


def test_loki_client_queries_every_service():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.params["query"])
        return httpx.Response(200, json=LOKI_PAYLOAD)

    client = LokiClient("http://loki", client=httpx.Client(transport=httpx.MockTransport(handler)))
    end = datetime(2026, 12, 20, 18, 5, tzinfo=UTC)
    lines = client.incident_logs(end - timedelta(minutes=15), end)
    assert len(seen) == len(QUERIES) and len(lines) == len(QUERIES)


def test_prometheus_snapshot_and_alerts():
    def handler(request: httpx.Request) -> httpx.Response:
        query = request.url.params["query"]
        if query.startswith("ALERTS"):
            result = [{"metric": {"alertname": "ErpDown", "severity": "page"}, "value": [0, "1"]}]
        else:
            result = [{"metric": {}, "value": [0, "0.5"]}]
        return httpx.Response(200, json={"data": {"result": result}})

    client = PrometheusClient("http://prom", client=httpx.Client(transport=httpx.MockTransport(handler)))
    samples = client.snapshot()
    assert all(s.value == 0.5 for s in samples) and len(samples) > 5
    assert client.firing_alerts()[0].name == "ErpDown"


def test_parse_duration():
    assert parse_duration("15m") == timedelta(minutes=15)
    assert parse_duration("2h") == timedelta(hours=2)


def test_cli_offline_diagnosis(settings, monkeypatch, capsys):
    monkeypatch.setenv("AIOPS_LOKI_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("AIOPS_PROMETHEUS_URL", "http://127.0.0.1:9")
    assert main(["diagnose", "--since", "5m", "--no-llm", "--no-notify", "--scenario", "lock"]) == 0
    out = capsys.readouterr().out
    assert "unknown" in out and '"scenario": "lock"' in out
