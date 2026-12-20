# ArgoCD (K8-04)

`apps/` is an app-of-apps tree: the Ansible role `k3s` installs ArgoCD and one
root Application pointing to `k8s/argocd/apps`. From then on every change goes
through a merge request on this repository; no `kubectl apply` by hand.

| Application | Source | Wave |
| --- | --- | --- |
| cert-manager | jetstack chart | 0 |
| monitoring | kube-prometheus-stack | 0 |
| loki | grafana/loki (single binary) | 0 |
| platform | `k8s/platform` (ClusterIssuer) | 1 |
| erp-secrets | `k8s/secrets/demo` (SealedSecrets) | 1 |
| alloy | grafana/alloy | 1 |
| erp | `k8s/charts/erp` | 2 |
