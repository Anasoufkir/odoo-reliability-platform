# TF-03 / OB-06: datasources, folders, dashboards and Grafana-managed
# alert rules declared as code. Prometheus alerting rules stay in
# observability/prometheus/rules (evaluated by Prometheus itself).

resource "grafana_folder" "platform" {
  title = "Odoo Reliability Platform"
  uid   = "odoo-reliability-platform"
}

resource "grafana_folder" "slo" {
  title = "SLO"
  uid   = "erp-ops-slo"
}

resource "grafana_data_source" "prometheus" {
  type       = "prometheus"
  name       = "Prometheus"
  uid        = "prometheus"
  url        = var.prometheus_url
  is_default = true

  json_data_encoded = jsonencode({
    httpMethod   = "POST"
    timeInterval = "15s"
  })
}

resource "grafana_data_source" "loki" {
  type = "loki"
  name = "Loki"
  uid  = "loki"
  url  = var.loki_url

  json_data_encoded = jsonencode({
    maxLines = 1000
  })

  # Grafana makes the first data source of an organisation the default one.
  # Creating Prometheus first keeps is_default stable (no drift on replan).
  depends_on = [grafana_data_source.prometheus]
}

resource "grafana_data_source" "alertmanager" {
  type = "alertmanager"
  name = "Alertmanager"
  uid  = "alertmanager"
  url  = var.alertmanager_url

  json_data_encoded = jsonencode({
    implementation = "prometheus"
  })

  # Grafana makes the first data source of an organisation the default one.
  # Creating Prometheus first keeps is_default stable (no drift on replan).
  depends_on = [grafana_data_source.prometheus]
}

locals {
  dashboard_files = fileset(var.dashboards_dir, "*.json")
}

resource "grafana_dashboard" "this" {
  for_each = local.dashboard_files

  folder      = startswith(each.value, "slo") ? grafana_folder.slo.uid : grafana_folder.platform.uid
  config_json = file("${var.dashboards_dir}/${each.value}")
  overwrite   = true

  depends_on = [grafana_data_source.prometheus, grafana_data_source.loki]
}

# BK-02: the weekly restore test result is visible and alerted in Grafana.
resource "grafana_rule_group" "backup" {
  name             = "backup"
  folder_uid       = grafana_folder.platform.uid
  interval_seconds = 300

  rule {
    name      = "BackupRestoreTestStale"
    condition = "C"
    for       = "10m"

    labels = {
      severity = "warning"
      env      = var.env
    }

    annotations = {
      summary     = "No successful restore test in the last 8 days"
      runbook_url = "docs/runbooks/backup-restore-test.md"
    }

    data {
      ref_id         = "A"
      datasource_uid = grafana_data_source.prometheus.uid

      relative_time_range {
        from = 600
        to   = 0
      }

      model = jsonencode({
        refId = "A"
        expr  = "time() - max(erp_backup_restore_test_last_success_timestamp_seconds)"
      })
    }

    data {
      ref_id         = "C"
      datasource_uid = "__expr__"

      relative_time_range {
        from = 0
        to   = 0
      }

      model = jsonencode({
        refId      = "C"
        type       = "threshold"
        expression = "A"
        conditions = [{
          evaluator = { type = "gt", params = [691200] }
        }]
      })
    }
  }
}
