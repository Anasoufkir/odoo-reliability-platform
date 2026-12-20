# Brouillons de posts LinkedIn (un par jalon)

Chaque post : une capture, un enseignement technique, le lien GitHub.
Les valeurs entre crochets sont à remplacer par vos mesures réelles ;
ne publiez pas un post tant qu'un crochet reste vide.

## J1 - Socle : un ERP en HTTPS depuis un VPS vierge

> Premier jalon de mon projet Odoo Reliability Platform : `make up` sur un VPS vierge livre un Odoo en HTTPS en [durée mesurée].
> Terraform référence le VPS OVHcloud, son DNS et son pare-feu ; Ansible installe le reste.
> Enseignement : le pare-feu réseau OVHcloud est sans état. Sans règle pour les réponses TCP établies, le serveur ne peut plus rien télécharger.
> Code : https://github.com/Anasoufkir/odoo-reliability-platform
> #DevOps #Terraform #Ansible

## J2 - Mises en production et sauvegardes

> Une montée de version de l'ERP en [durée] avec [coupure mesurée] de coupure : sauvegarde, page de maintenance, mise à jour des modules, test de fumée, et retour arrière automatique si le test échoue.
> Chaque semaine, la sauvegarde est restaurée dans un conteneur jetable et le résultat part dans Prometheus.
> Enseignement : une sauvegarde jamais restaurée n'est pas une sauvegarde.
> #SRE #PostgreSQL #Ansible

## J3 - Observabilité et SLO

> Mon ERP a maintenant un SLO : 99,9 % de requêtes sans erreur 5xx sur 30 jours, soit environ 43 minutes de budget d'erreur.
> Les alertes ne se déclenchent plus sur un seuil d'erreurs mais sur la vitesse de consommation du budget (fenêtres 1 h et 6 h).
> Enseignement : un SLI calculé depuis les logs Nginx ne voit pas une poignée de main TLS refusée. La sonde externe reste indispensable.
> #SRE #Prometheus #Grafana

## J4 - AIOps : diagnostic d'incident corrélé par PID

> J'ai lancé 5 incidents reproductibles sur mon ERP (verrou, disque plein, connexions saturées, module cassé, certificat expiré).
> Le module AIOps a trouvé la bonne cause pour [x]/5 scénarios, en [temps médian] en moyenne.
> Il relie chaque erreur Odoo au backend PostgreSQL par PID et cite les lignes de log. Il recommande, il n'exécute rien.
> Enseignement : vérifier chaque citation du LLM contre le contexte envoyé supprime les preuves inventées.
> #AIOps #LLM #SRE

## J5 - Kubernetes et GitOps

> Même image, deuxième cible : k3s + Helm + ArgoCD. Une merge request qui change `k8s/` est déployée sans `kubectl`, en [délai mesuré] après le merge.
> Enseignement : un HPA avec un volume RWO ne passe pas à l'échelle sur plusieurs nœuds. Il faut le savoir avant de promettre de l'élasticité.
> #Kubernetes #ArgoCD #GitOps

## J6 - Variante AWS, PRA et bilan

> Variante AWS (VPC, EC2, RDS, S3, IAM) créée puis détruite pour chaque démo, sans clé AWS dans la CI grâce à OIDC. Coût d'une démo : [montant mesuré].
> PRA chronométré : reconstruction complète en [durée mesurée].
> Bilan du projet et post-mortem de l'incident simulé dans le dépôt.
> #AWS #Terraform #DisasterRecovery
