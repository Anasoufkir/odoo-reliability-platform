# Fiche entretien : Terraform (TF-01 à TF-07)

## Choix

- Modules `vps-node`, `aws-env`, `eks`, `grafana` ; un dossier par environnement qui appelle les modules (TF-04).
- State : backend HTTP GitLab pour le VPS, S3 avec `use_lockfile` pour AWS (ADR-005).
- Le VPS existant est référencé par défaut : commander un VPS est facturé et `destroy` le résilierait (ADR-001).
- Tests hors ligne avec `terraform test` et un provider mocké ; fmt, validate, tflint, checkov en CI.

## Alternatives écartées

- Terragrunt : inutile pour 2 environnements, une couche de plus à expliquer.
- OpenTofu : compatible, mais la stack imposée est Terraform ; le passage reste possible.
- DynamoDB pour le verrou : déprécié depuis Terraform 1.11.

## Difficultés rencontrées

- Le pare-feu OVHcloud est sans état, IPv4 seulement, 20 règles : il faut autoriser explicitement les réponses TCP établies, DNS et NTP, puis tout refuser (règle 19).
- `terraform test` en mode `plan` ne peut pas évaluer les valeurs calculées : passage en `apply` sur provider mocké.

## Chiffres obtenus

- Durée de `make up` sur VPS vierge : à mesurer.
- Durée `aws-up` / `aws-down` et coût d'une démo AWS : à mesurer.

Ne jamais citer un chiffre qui n'a pas été mesuré.

## Questions probables

- Pourquoi deux backends de state différents ?
- Comment évitez-vous qu'un `destroy` supprime les sauvegardes ? (ADR-004)
- Que fait `prevent_destroy` et quelle est sa limite ?
