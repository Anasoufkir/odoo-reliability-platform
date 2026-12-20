# Odoo Reliability Platform

[Français](#français) · [English](#english)

---

## Français

**Une plateforme qui déploie, exploite et diagnostique un ERP open source (Odoo 18 + PostgreSQL 16) en production, pour montrer à une équipe d'exploitation ce qu'une chaîne DevOps/SRE complète apporte : installation en une commande, mises en production sûres, SLO, sauvegardes testées et diagnostic d'incident assisté par IA.**

Projet vitrine personnel. Aucun code, nom ou donnée de client réel.

![Incident de verrou injecté, vu dans Grafana puis diagnostiqué par le module AIOps](docs/img/demo-lock-incident.gif)

### Architecture

```mermaid
flowchart LR
  user([Utilisateurs]) -->|HTTPS| nginx[Nginx + Let's Encrypt]
  nginx --> odoo[Odoo 18]
  odoo --> pg[(PostgreSQL 16)]
  alloy[Alloy] --> loki[(Loki)]
  alloy --> prom[Prometheus]
  prom --> am[Alertmanager]
  am -->|webhook| aiops[AIOps]
  aiops --> loki
  aiops --> prom
  aiops --> pg
  aiops -->|contexte anonymisé| llm[[LLM]]
  pg -->|dumps chiffrés| s3[(S3)]
  gitlab[GitLab CI] --> argocd[ArgoCD sur k3s]
  gitlab -->|OIDC| aws[Variante AWS]
```

Détails : [docs/architecture.md](docs/architecture.md) (schéma complet et décisions ADR).

### Résultats

Les objectifs viennent du cahier des charges. La colonne « mesuré » est remplie uniquement à partir de mesures réelles (preuves dans [docs/acceptance.md](docs/acceptance.md)).

| Indicateur | Objectif | Mesuré |
|---|---|---|
| Environnement complet depuis une machine vierge | < 2 h, une commande | à mesurer (nécessite le VPS) |
| Montée de version | < 1 h | à mesurer (nécessite le VPS) |
| Coupure pendant une mise en production | < 5 min | à mesurer (nécessite le VPS) |
| Disponibilité (SLO) | 99,9 % sur 30 jours | à mesurer (30 jours sur le VPS) |
| Diagnostic AIOps | bonne cause en < 5 min, 4 scénarios sur 5 | **4/5 justes, 15 à 72 s** (démo locale, 3 scénarios) ¹ |
| PRA complet chronométré | < 2 h | à mesurer (nécessite le VPS et AWS) |
| Vulnérabilités critiques non justifiées | 0 | **0** (Trivy, code et image, [CI du 20/12/2026](https://github.com/Anasoufkir/odoo-reliability-platform/actions/runs/50696650706)) ² |
| Coût mensuel (VPS + LLM) | < 30 € | à mesurer (facture du premier mois) |

¹ Démo locale Docker, moteur `rules`, 20/12/2026 : lock, connections et module-error, mesurés depuis le début du scénario ([benchmark](incidents/benchmark.csv), [détail](chaos/README.md#local-docker-runs-2026-12-20)). Le seul raté (module-error) date d'avant le correctif `4a0ee86` ; l'essai suivant est juste. disk-full et cert-expired se testent sur le VPS.
² `trivy fs` (vulnérabilités, secrets, mauvaises configurations) et `trivy image` sur l'image ERP, sévérité CRITICAL ; gitleaks sur tout l'historique : aucun secret. Une seule exception, justifiée dans le code : la sortie Internet des instances applicatives AWS, limitée aux ports 80, 443 et 587 (AWS-0104).

### En images

Captures prises pendant de vraies exécutions de la [démo locale](docs/local-demo.md) (Docker, moteur `rules`). Les durées visibles sur ces captures viennent d'essais de démonstration, pas du tableau ci-dessus.

| | |
|---|---|
| **Verrou injecté** : connexions, verrous et requête bloquée dans le dashboard PostgreSQL ![](docs/img/demo-grafana-postgresql-lock.png) | **Diagnostic AIOps** : la cause et la ligne de log réelle citée ![](docs/img/demo-aiops-lock.png) |
| **Module cassé** : pic d'erreurs Odoo dans le dashboard ERP ![](docs/img/demo-grafana-erp-errors.png) | **Diagnostic AIOps** du module cassé ![](docs/img/demo-aiops-module-error.png) |
| **Rapport d'incident** : chaîne de PID et actions recommandées, jamais exécutées ![](docs/img/demo-aiops-report.png) | **L'ERP** : Odoo 18 dans la stack locale ![](docs/img/demo-odoo-apps.png) |

Vos propres captures du 20/12/2026 : [docs/local-demo.md](docs/local-demo.md#captures).

<!-- GIF VPS à venir : alerte Alertmanager -> diagnostic (docs/media/demo.gif) -->

### Lancer la démo

Prérequis : un VPS OVHcloud Ubuntu 24.04, un jeton API OVHcloud, un projet GitLab (state Terraform), Terraform, Ansible et `make`. Configuration : `.env` (depuis `.env.example`), `terraform/envs/demo-vps/terraform.tfvars` et le coffre Ansible (`ansible/inventories/vps/vault.example.yml`).

```bash
make up
make chaos-lock
make aiops-diagnose
```

`make help` liste toutes les cibles (release, rollback, restore, chaos, AWS).

**VPS qui héberge déjà d'autres services** : passez `shared_host: true`, lancez `make preflight` (lecture seule) et suivez [docs/shared-vps.md](docs/shared-vps.md) avant `make up`.

**Sans VPS**, tout tourne en local avec Docker ([docs/local-demo.md](docs/local-demo.md)) :

```bash
make local-up
make local-chaos-lock
make local-diagnose SCENARIO=lock
```

### Ce qui est dans le dépôt

| Brique | Dossier | Exigences |
|---|---|---|
| Infrastructure as code | `terraform/` | TF-01 à TF-07 |
| Configuration et mises en production | `ansible/` | AN-01 à AN-07 |
| Image, Kubernetes, GitOps | `docker/`, `k8s/` | K8-01 à K8-06 |
| CI/CD | `.gitlab-ci.yml`, `.github/` | CI-01 à CI-05 |
| Observabilité, SLO | `observability/` | OB-01 à OB-07 |
| AIOps | `aiops/` | AI-01 à AI-08 |
| Incidents reproductibles | `chaos/` | AI-07 |
| Sauvegardes, PRA | `ansible/roles/backup`, `docs/pra.md` | BK-01 à BK-03 |

### Documentation

- [Architecture et ADR](docs/architecture.md)
- [SLO, error budget, politique de gel](docs/slo.md)
- [PRA et chronométrage](docs/pra.md)
- [Runbooks (un par alerte)](docs/runbooks/README.md)
- [Post-mortems](docs/postmortems/)
- [CI/CD et variables](docs/ci.md) · [Sécurité](docs/security.md)
- [Scénarios chaos et résultats](chaos/README.md)
- [Critères d'acceptation](docs/acceptance.md) · [Fiches entretien](docs/interview/README.md)
- Vidéo de démonstration : à venir

### Écarts assumés par rapport au cahier des charges

Odoo 18 au lieu de 17 (image officielle 17 plus publiée), Grafana Alloy au lieu de Promtail (fin de vie), verrou S3 natif au lieu de DynamoDB (déprécié), VPS existant référencé par défaut (commander un VPS est facturé). Justifications dans les [ADR](docs/architecture.md#decisions-adr).

---

## English

**A platform that deploys, operates and diagnoses an open source ERP (Odoo 18 + PostgreSQL 16) in production, to show an operations team what a full DevOps/SRE chain brings: one-command setup, safe releases, SLOs, tested backups and AI-assisted incident diagnosis.**

Personal showcase project. No real customer code, name or data.

![Injected lock incident, seen in Grafana then diagnosed by the AIOps module](docs/img/demo-lock-incident.gif)

### Architecture

See the diagram above and [docs/architecture.md](docs/architecture.md).

### Results

Targets come from the project brief. The "measured" column is filled only from real measurements (proofs in [docs/acceptance.md](docs/acceptance.md)).

| Indicator | Target | Measured |
|---|---|---|
| Full environment from a blank machine | < 2 h, one command | to be measured (needs the VPS) |
| ERP version upgrade | < 1 h | to be measured (needs the VPS) |
| Downtime during a release | < 5 min | to be measured (needs the VPS) |
| Availability (SLO) | 99.9 % over 30 days | to be measured (30 days on the VPS) |
| AIOps diagnosis | right cause in < 5 min, 4 scenarios out of 5 | **4/5 right, 15 to 72 s** (local demo, 3 scenarios) ¹ |
| Timed full disaster recovery | < 2 h | to be measured (needs the VPS and AWS) |
| Unjustified critical vulnerabilities | 0 | **0** (Trivy, code and image, [CI of 2026-12-20](https://github.com/Anasoufkir/odoo-reliability-platform/actions/runs/50696650706)) ² |
| Monthly cost (VPS + LLM) | < 30 EUR | to be measured (first month's bill) |

¹ Local Docker demo, `rules` engine, 2026-12-20: lock, connections and module-error, timed from the scenario start ([benchmark](incidents/benchmark.csv), [details](chaos/README.md#local-docker-runs-2026-12-20)). The only miss (module-error) predates fix `4a0ee86`; the next run is right. disk-full and cert-expired run on the VPS.
² `trivy fs` (vulnerabilities, secrets, misconfigurations) and `trivy image` on the ERP image, CRITICAL severity; gitleaks over the whole history: no secret. One exception, justified in the code: Internet egress of the AWS app instances, limited to ports 80, 443 and 587 (AWS-0104).

### Screenshots

Taken during real runs of the [local demo](docs/local-demo.md) (Docker, `rules` engine). Durations on these screenshots come from demo runs, not from the table above.

| | |
|---|---|
| **Injected lock**: connections, locks and blocked query in the PostgreSQL dashboard ![](docs/img/demo-grafana-postgresql-lock.png) | **AIOps diagnosis**: the cause and the real log line it cites ![](docs/img/demo-aiops-lock.png) |
| **Broken module**: Odoo error spike in the ERP dashboard ![](docs/img/demo-grafana-erp-errors.png) | **AIOps diagnosis** of the broken module ![](docs/img/demo-aiops-module-error.png) |
| **Incident report**: PID chain and recommended actions, never executed ![](docs/img/demo-aiops-report.png) | **The ERP**: Odoo 18 in the local stack ![](docs/img/demo-odoo-apps.png) |

### Run the demo

Prerequisites: an OVHcloud VPS on Ubuntu 24.04, an OVHcloud API token, a GitLab project (Terraform state), Terraform, Ansible and `make`. Configure `.env` (from `.env.example`), `terraform/envs/demo-vps/terraform.tfvars` and the Ansible Vault (`ansible/inventories/vps/vault.example.yml`).

```bash
make up
make chaos-lock
make aiops-diagnose
```

**VPS already running other services**: set `shared_host: true`, run `make preflight` (read-only) and follow [docs/shared-vps.md](docs/shared-vps.md) before `make up`.

Without a VPS, everything runs locally with Docker: `make local-up`, `make local-chaos-lock`, `make local-diagnose SCENARIO=lock` ([docs/local-demo.md](docs/local-demo.md)).

### How the AIOps module works

1. Triggered by an Alertmanager webhook or `aiops diagnose --since 15m`.
2. Collects the incident window from Loki (Odoo, PostgreSQL, Nginx), Prometheus and `pg_stat_activity` / `pg_blocking_pids`.
3. Correlates each Odoo worker, PostgreSQL backend and error by PID (`application_name = odoo-<pid>`).
4. Sends a reduced, anonymised context to the LLM with a versioned prompt; the answer must follow a JSON schema.
5. Guardrails: every piece of evidence must quote a real log line verbatim, otherwise it is dropped and the confidence lowered; destructive commands are flagged; nothing is executed.
6. Writes the report to the alert channel, a Grafana annotation and `incidents/`. A rules engine answers when the LLM is disabled or out of budget.

### Development

```bash
make lint
make test
```

### License

[MIT](LICENSE)
