# GRAFANA_URL (https://erp.anasoufkir.com/grafana/) and GRAFANA_AUTH
# (service account token, or admin:password) come from the environment.
# Datasource URLs are local to the VPS: every component uses the host
# network and listens on 127.0.0.1.
provider "grafana" {}
