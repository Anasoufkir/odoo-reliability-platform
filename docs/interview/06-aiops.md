# Fiche entretien : AIOps (AI-01 à AI-08)

## Choix

- Déclenché par le webhook Alertmanager ou `aiops diagnose --since 15m`.
- Collecte Loki, Prometheus, `pg_stat_activity` et `pg_blocking_pids` ; corrélation worker Odoo, backend PostgreSQL, erreur par PID (`application_name = odoo-<pid>`).
- Contexte réduit et anonymisé, prompt versionné, réponse JSON imposée par schéma ; garde-fous : citation verbatim obligatoire, sinon confiance faible ; aucune action exécutée.
- Moteur de règles toujours actif ; LLM plafonné (appels par jour et budget mensuel en USD).

## Alternatives écartées

- Agent qui exécute des corrections : interdit par le cahier des charges et risqué en production.
- Envoyer les logs bruts au LLM : coût, fuite de données, bruit.

## Difficultés rencontrées

- Un LLM peut inventer une ligne de log : chaque preuve est vérifiée contre le contexte envoyé, les preuves inventées sont supprimées.
- Rattacher la ligne PostgreSQL `still waiting` à la ligne `DETAIL: Process holding the lock` par PID de backend.

## Chiffres obtenus

- Scénarios correctement diagnostiqués sur 5 et temps de diagnostic : à mesurer (`benchmark.csv`).
- Coût LLM mensuel réel : à mesurer (fichier de budget).

Ne jamais citer un chiffre qui n'a pas été mesuré.

## Questions probables

- Comment empêchez-vous les hallucinations ?
- Que se passe-t-il quand le budget LLM est épuisé ?
- Quelles données sont anonymisées et pourquoi ?
