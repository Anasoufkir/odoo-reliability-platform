output "dashboard_urls" {
  description = "Relative URLs of the provisioned dashboards."
  value       = { for k, d in grafana_dashboard.this : k => d.url }
}

output "folder_uids" {
  description = "UIDs of the Grafana folders."
  value       = { platform = grafana_folder.platform.uid, slo = grafana_folder.slo.uid }
}
