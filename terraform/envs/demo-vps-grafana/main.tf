module "grafana" {
  source = "../../modules/grafana"

  dashboards_dir   = "${path.root}/../../../observability/grafana/dashboards"
  prometheus_url   = "http://127.0.0.1:9090"
  loki_url         = "http://127.0.0.1:3100"
  alertmanager_url = "http://127.0.0.1:9093"
  env              = "demo-vps"
}
