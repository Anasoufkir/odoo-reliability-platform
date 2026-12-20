# Fiche entretien : Sécurité (SE-01 à SE-05)

## Choix

- SSH par clé, root interdit, fail2ban sshd et nginx, UFW + pare-feu OVHcloud, seuls 22/80/443 ouverts.
- TLS Let's Encrypt, en-têtes de sécurité, scans Trivy et gitleaks, checkov avec exceptions justifiées.
- OIDC GitLab et GitHub vers AWS, rôle plan en lecture seule, rôle apply limité à `main`.

## Alternatives écartées

- Bastion ou VPN : hors budget pour un VPS unique ; SSH limité par CIDR au niveau du pare-feu OVHcloud.

## Difficultés rencontrées

- L'utilisateur IAM de sauvegarde du VPS est la seule clé longue durée : droits Put/Get sur `vps/*` uniquement.
- La liste des versions EKS de checkov est périmée (s'arrête à 1.28) : exception documentée.

## Chiffres obtenus

- Rapport d'exposition (`make exposure-report`) : ports trouvés à consigner.
- CVE critiques non justifiées : à mesurer (objectif 0).

Ne jamais citer un chiffre qui n'a pas été mesuré.

## Questions probables

- Pourquoi deux pare-feu ?
- Comment détectez-vous un secret commité par erreur ?
- Que contient la politique de confiance du rôle OIDC ?
