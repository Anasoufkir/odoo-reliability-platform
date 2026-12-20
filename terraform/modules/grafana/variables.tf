variable "prometheus_url" {
  description = "Prometheus URL as seen from Grafana."
  type        = string
  default     = "http://prometheus:9090"
}

variable "loki_url" {
  description = "Loki URL as seen from Grafana."
  type        = string
  default     = "http://loki:3100"
}

variable "alertmanager_url" {
  description = "Alertmanager URL as seen from Grafana."
  type        = string
  default     = "http://alertmanager:9093"
}

variable "dashboards_dir" {
  description = "Directory holding the dashboard JSON files (one file per dashboard)."
  type        = string
}

variable "env" {
  description = "Environment label (demo-vps, demo-aws)."
  type        = string
  default     = "demo-vps"
}
