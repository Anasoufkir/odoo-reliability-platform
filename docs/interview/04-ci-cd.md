# Fiche entretien : CI/CD GitLab et miroir GitHub (CI-01 à CI-05)

## Choix

- MR : lint, tests, build, scan, `terraform plan` en commentaire ; branche principale : image promue, tag mis à jour dans `k8s/`, release Ansible.
- `apply` uniquement manuel depuis le plan revu (CI-03) ; AWS via OIDC, sans clé longue durée (SE-05).
- Jeton OVHcloud en lecture seule pour les plans des MR, jeton en écriture protégé pour l'apply.

## Alternatives écartées

- Kaniko : projet archivé ; build Docker-in-Docker avec cache.
- Actions GitHub tierces (trivy-action) : écartées après la compromission des tags en mars 2026.

## Difficultés rencontrées

- Les variables protégées ne sont pas disponibles dans les MR : d'où les deux jetons OVHcloud.
- Éviter la boucle infinie du commit de mise à jour du tag : `[skip ci]` et règle `workflow`.

## Chiffres obtenus

- Durée moyenne du pipeline MR : à mesurer.
- Taux de jobs verts sur la branche principale : à mesurer (objectif 100 %).

Ne jamais citer un chiffre qui n'a pas été mesuré.

## Questions probables

- Pourquoi OIDC plutôt qu'une clé IAM dans les variables CI ?
- Comment empêcher un apply d'un plan périmé ?
- Que contrôle la quality gate SonarCloud ?
