# Fiche entretien : Observabilité et SLO (OB-01 à OB-07)

## Choix

- Prometheus, Alertmanager, Loki, Grafana, Alloy ; dashboards SLO, Infrastructure, PostgreSQL, ERP en code (TF-03).
- SLI disponibilité (non 5xx) et latence (p95 < 2 s) calculés depuis le log JSON Nginx.
- SLO 99,9 % sur 30 jours, alertes burn rate multi-fenêtres 1 h / 6 h, chaque alerte a un runbook.

## Alternatives écartées

- Promtail : fin de vie le 2 mars 2026, remplacé par Alloy (ADR-007).
- Alertes sur seuils bruts d'erreurs : bruyantes, remplacées par le burn rate.

## Difficultés rencontrées

- Le SLI côté serveur ne voit pas une poignée de main TLS refusée : la sonde blackbox couvre ce cas.
- Cardinalité du label `pid` dans Loki : acceptable sur un VPS, à revoir sur une flotte (ADR-008).

## Chiffres obtenus

- Disponibilité et budget restant sur 30 jours : à mesurer.
- Délai entre le début d'un incident et l'alerte : à mesurer.

Ne jamais citer un chiffre qui n'a pas été mesuré.

## Questions probables

- Pourquoi deux fenêtres par alerte burn rate ?
- Que signifie un burn rate de 14,4 ?
- Comment testez-vous vos règles d'alerte ? (promtool test rules)
