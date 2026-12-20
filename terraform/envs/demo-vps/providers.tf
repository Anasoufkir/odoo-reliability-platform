# Credentials come from OVH_ENDPOINT, OVH_APPLICATION_KEY,
# OVH_APPLICATION_SECRET and OVH_CONSUMER_KEY environment variables.
provider "ovh" {
  endpoint = var.ovh_endpoint
}
