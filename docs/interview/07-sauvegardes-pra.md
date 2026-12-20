# Fiche entretien : Sauvegardes et PRA (BK-01 à BK-03)

## Choix

- `pg_dump -Fc` quotidien + filestore, sommes SHA-256, chiffrement age, copie S3 (SSE-KMS), rétention 7 jours.
- Test de restauration hebdomadaire dans un conteneur PostgreSQL jetable sans réseau, résultat en métrique Prometheus.
- PRA : réinstallation, `make up`, restauration depuis S3, chronométré dans `docs/pra.md`.

## Alternatives écartées

- pgBackRest + WAL : meilleur RPO, mais plus complexe ; RPO de 24 h accepté pour la démo.
- Snapshots du VPS seuls : ne prouvent pas que la base se restaure.

## Difficultés rencontrées

- Le seau de sauvegarde doit survivre à `aws-down` : pile `aws-shared` séparée (ADR-004).
- La clé age privée ne doit jamais être sur le serveur : restauration S3 avec une identité temporaire.

## Chiffres obtenus

- Durée d'une sauvegarde, d'un test de restauration et du PRA complet : à mesurer.

Ne jamais citer un chiffre qui n'a pas été mesuré.

## Questions probables

- Quels sont votre RPO et votre RTO ?
- Comment savez-vous qu'une sauvegarde est restaurable ?
- Où est stockée la clé de déchiffrement ?
