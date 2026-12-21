# The Grafana URL and token come from GRAFANA_URL and GRAFANA_AUTH (see
# .env.example).

variable "prometheus_url" {
  description = "Prometheus as seen from Grafana (host network). Match prometheus_port in the Ansible inventory."
  type        = string
  default     = "http://127.0.0.1:9090"
}
