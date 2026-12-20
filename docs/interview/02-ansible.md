# Fiche entretien : Ansible (AN-01 à AN-07)

## Choix

- Rôles `common`, `docker`, `postgresql`, `nginx`, `erp`, `monitoring`, `monitoring_agents`, `backup`, `aiops`, `k3s`.
- Release avec sauvegarde préalable, page de maintenance, `-u all`, test de fumée et rollback automatique dans un bloc `rescue` (AN-03, AN-04).
- Secrets dans Ansible Vault ; Molecule sur le rôle `common` ; ansible-lint profil production.

## Alternatives écartées

- Odoo installé en paquet natif : rollback plus lent qu'un changement de tag d'image (ADR-006).
- AWX/Semaphore : surdimensionné pour un VPS ; la CI GitLab lance le playbook.

## Difficultés rencontrées

- Les ports publiés par Docker contournent UFW : tous les conteneurs écoutent sur 127.0.0.1 ou le réseau hôte.
- Précédence des variables : `group_vars` du playbook contre celles de l'inventaire, résolu par un fichier commun lié en `00-platform.yml`.

## Chiffres obtenus

- Durée d'une release et coupure mesurée (`/var/log/erp-release.log`) : à mesurer.
- Second passage de `site.yml` : nombre de changements à mesurer (objectif 0).

Ne jamais citer un chiffre qui n'a pas été mesuré.

## Questions probables

- Comment garantissez-vous l'idempotence ?
- Que se passe-t-il si le test de fumée échoue au milieu de la release ?
- Pourquoi `serial: 1` ?
