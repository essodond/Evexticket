# Déploiement EVEX

## Processus requis

- API Django/Gunicorn : `gunicorn togotrans_api.wsgi:application`.
- Worker : `celery -A togotrans_api worker --loglevel=INFO`.
- Planificateur unique : `celery -A togotrans_api beat --loglevel=INFO`.
- PostgreSQL constitue la source de vérité; Redis transporte uniquement les tâches.

## Contrôles avant ouverture

1. Définir `SECRET_KEY`, `DATABASE_URL`, `DATABASE_ENGINE=django.db.backends.postgresql`, `REDIS_URL`, les hôtes/CORS et les secrets QosPay dans le coffre du fournisseur.
2. Exécuter `python manage.py check --deploy`, `python manage.py makemigrations --check --dry-run`, puis `python manage.py migrate --no-input`.
3. Vérifier `/health/live/`, `/health/ready/` et `celery -A togotrans_api inspect ping`.
4. Exécuter les tests CI sur PostgreSQL et Redis, puis les scénarios k6 de préproduction.
5. Créer une sauvegarde et restaurer celle-ci dans une base PostgreSQL vide dédiée; ne jamais tester une restauration sur la production.
6. Brancher et tester les alertes du runbook `docs/EXPLOITATION.md`.

La phase release ne crée jamais de compte administrateur. Le premier superutilisateur est créé ponctuellement par un opérateur autorisé avec `python manage.py createsuperuser`; aucun identifiant administrateur ne doit rester dans les variables permanentes du service.

Définir aussi `AUTH_TOKEN_TTL_SECONDS` (valeur de référence actuelle : `86400`, soit 24 heures). Les tokens expirés sont révoqués à leur prochaine utilisation; `/api/v1/token/refresh/` remplace atomiquement le token courant et doit être appelé avant son expiration si le client veut prolonger la session.

## Sauvegarde et restauration

`scripts/backup_postgres.ps1` produit un dump PostgreSQL au format custom et son SHA-256. `scripts/verify_postgres_restore.ps1` refuse une sauvegarde sans manifeste ou dont la somme diffère, puis restaure uniquement après l'accusé explicite `EVEX_DEDICATED_RESTORE_DATABASE` et vérifie la table des migrations. La rétention, le chiffrement et le stockage hors site sont configurés chez l'hébergeur.

```powershell
.\scripts\verify_postgres_restore.ps1 `
  -BackupPath 'D:\backups\evex-20261203.dump' `
  -RestoreDatabaseUrl $env:EVEX_RESTORE_DATABASE_URL `
  -SafetyAcknowledgement EVEX_DEDICATED_RESTORE_DATABASE
```

Pour vérifier seulement l'intégrité du fichier, utiliser `-VerifyOnly` sans URL de base. Ne jamais passer une URL de production à ce script.

## Charge

Exemples préproduction :

- disponibilité seule : `k6 run -e BASE_URL=https://staging.example -e TARGET_VUS=1000 scripts/load/k6_readiness.js`;
- parcours publics : `k6 run -e BASE_URL=https://staging.example -e TARGET_VUS=1000 scripts/load/k6_public_flows.js`.

Les seuils exigent moins de 1 % d'échecs et un p95 inférieur à une seconde. Les parcours authentifiés, la réservation, le paiement et le scan QR nécessitent des identités et données dédiées de préproduction; ils ne doivent pas viser la production. Ces scénarios ne prouvent pas la capacité cible tant qu'ils n'ont pas été exécutés contre une infrastructure représentative.

Le scénario `scripts/load/k6_staging_critical_flows.js` couvre les lectures authentifiées des billets/réservations et, sur activation explicite, les statistiques compagnie, la création de réservations, l'initialisation de paiements sandbox, les webhooks signés et le contrôle de QR jetables. Il refuse les domaines EVEX de production et exige toujours `LOAD_TEST_ACK=EVEX_STAGING_ONLY`.

Préparer une base de préproduction réinitialisable, un token voyageur, des voyages dédiés avec assez de sièges et, selon les flux activés, un token guichet, des références de paiement sandbox et un QR unique par VU. Exemple de lecture seule :

```powershell
$env:BASE_URL='https://staging.example'
$env:LOAD_TEST_ACK='EVEX_STAGING_ONLY'
$env:AUTH_TOKEN='<token-voyageur-de-test>'
k6 run scripts/load/k6_staging_critical_flows.js
```

Les mutations restent désactivées par défaut. Les activer séparément avec `ENABLE_RESERVATION_LOAD`, `ENABLE_PAYMENT_LOAD`, `ENABLE_WEBHOOK_LOAD` ou `ENABLE_QR_LOAD`, puis fournir `LOAD_TEST_RUN_ID` et les variables exigées par le message d'erreur. `PAYMENT_TRIP_ID` doit pointer vers un fournisseur QosPay sandbox/simulé; `QR_PAYLOADS_JSON` doit contenir des billets jetables dédiés, car un scan valide consomme le billet.

## Retour arrière

Les migrations EVEX sont additives. En cas d'échec, arrêter le nouveau déploiement et réactiver l'image applicative précédente compatible avec le schéma. Une restauration de base n'est utilisée qu'après validation explicite du responsable d'exploitation.
