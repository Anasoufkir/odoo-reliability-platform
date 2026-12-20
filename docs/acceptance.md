# Critères d'acceptation / Acceptance criteria

Une case n'est cochée qu'avec une preuve (capture, log de pipeline ou
chronométrage) rangée dans `docs/evidence/` et liée ici.
A box is ticked only with a proof stored in `docs/evidence/` and linked here.

| # | Critère | Exigences | Comment le prouver | Preuve | Statut |
|---|---|---|---|---|---|
| 1 | `make up` sur un VPS vierge livre l'ERP en HTTPS en moins de 2 h, sans intervention | TF-01, AN-02 | `time make up` + capture de `https://erp.anasoufkir.com` | | [ ] |
| 2 | Second passage de `site.yml` : 0 changement | AN-06 | récapitulatif Ansible `changed=0` | | [ ] |
| 3 | `make release VERSION=x` en moins de 1 h, coupure < 5 min | AN-03 | `/var/log/erp-release.log` (total, downtime) + blackbox | | [ ] |
| 4 | `make rollback` restaure la version et la base précédentes | AN-04 | `current_version` avant/après, comptage d'une table modifiée | | [ ] |
| 5 | Une MR modifiant `k8s/` est déployée par ArgoCD sans commande manuelle | K8-04 | capture ArgoCD (sync automatique) + lien MR | | [ ] |
| 6 | Le pipeline d'une MR affiche le `terraform plan` en commentaire ; `apply` manuel | CI-01, CI-03 | capture du commentaire + job `apply-demo-vps` manuel | | [ ] |
| 7 | Dashboard SLO (SLI, budget, burn rate) ; alerte burn rate pendant un chaos | OB-04, OB-05 | capture du dashboard + notification Alertmanager | | [ ] |
| 8 | 5 scénarios chaos ; bonne cause en < 5 min pour au moins 4 sur 5 | AI-07, AI-08 | `benchmark.csv` + tableau de `chaos/README.md` | Partielle : démo locale, 3 scénarios sur 5 ([benchmark](../incidents/benchmark.csv), [tableau](../chaos/README.md#local-docker-runs-2026-12-20)) ; VPS à faire | [ ] |
| 9 | Chaque diagnostic cite des lignes de log réelles ; aucune action automatique | AI-05 | rapports `incidents/*.md` ; code `aiops/guardrails.py` | | [ ] |
| 10 | Trivy et gitleaks au vert ; aucun secret dans l'historique | SE-04 | jobs CI `trivy-*`, `gitleaks` | [CI GitHub du 20/12/2026](https://github.com/Anasoufkir/odoo-reliability-platform/actions/runs/50696650706) : jobs `security` et `image` au vert, 0 CRITICAL | [x] |
| 11 | Restauration hebdomadaire testée et visible dans Grafana | BK-02 | panneau « Restore test » + métrique `erp_backup_restore_test_success` | | [ ] |
| 12 | PRA chronométré < 2 h, consigné | BK-03 | tableau de `docs/pra.md` | | [ ] |
| 13 | `make aws-up` puis `make aws-down` sans ressource orpheline | TF-07 | sortie du destroy + `aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=odoo-reliability-platform` vide | | [ ] |
| 14 | Un post-mortem complet pour un incident simulé | docs | `docs/postmortems/` rempli avec les vraies données | | [ ] |

## Contrôles automatiques déjà en place / automated checks

- Lint et tests : `make lint test` (et pipelines GitLab / GitHub).
- Règles Prometheus : `make test-rules` (tests unitaires promtool).
- AIOps : 32 tests pytest hors ligne (aucun appel LLM).
