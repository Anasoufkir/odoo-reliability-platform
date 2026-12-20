# Fiche entretien : Image, k3s, Helm, ArgoCD (K8-01 à K8-06)

## Choix

- Image multi-stage basée sur `odoo:18.0`, utilisateur non root, HEALTHCHECK, scannée par Trivy.
- Chart Helm : Deployment, Service, Ingress Traefik + cert-manager, PVC, probes `/web/health` et `/ops/ready`, HPA.
- ArgoCD en app-of-apps, vagues de synchronisation (secrets, base, init, application) ; Sealed Secrets.

## Alternatives écartées

- SOPS : très bien aussi, mais Sealed Secrets évite de distribuer une clé de déchiffrement à la CI.
- ingress-nginx : Traefik est déjà fourni par k3s.

## Difficultés rencontrées

- Le HPA avec un PVC RWO ne fonctionne que sur un seul nœud : documenté, le filestore devrait aller sur un stockage objet en multi-nœud.
- L'initialisation de la base passe par un Job hook ArgoCD avant le Deployment.

## Chiffres obtenus

- Taille de l'image et nombre de CVE critiques : à mesurer.
- Délai entre le merge et le déploiement ArgoCD : à mesurer.

Ne jamais citer un chiffre qui n'a pas été mesuré.

## Questions probables

- Différence entre liveness et readiness pour Odoo ?
- Pourquoi un Job hook plutôt qu'un initContainer pour `-u all` ?
- Comment faites-vous une rotation de secret avec Sealed Secrets ?
