output "dashboard_urls" {
  description = "Provisioned dashboards."
  value       = module.grafana.dashboard_urls
}
