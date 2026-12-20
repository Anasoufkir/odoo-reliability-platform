# Module `eks` (K8-06, optional)

Minimal EKS cluster (API authentication mode, KMS-encrypted secrets, audit
logs, spot managed node group) reusing the `aws-env` VPC. The same Helm
chart and ArgoCD applications as k3s apply unchanged.

Disabled by default: set `enable_eks = true` in `envs/demo-aws`, test once,
record the result in `docs/architecture.md`, then `make aws-down`.
