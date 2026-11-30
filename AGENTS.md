# EVEX - consignes aux agents

- Lire `docs/EVEX_REFERENCE.md` en entier; l'addendum v2.1 prevaut. Relire `docs/SUIVI.md` au debut de chaque session.
- Aucun commit, push, amend, rebase, stash, reset, checkout destructif ou clean. Preserver les changements existants, les donnees et toutes les migrations.
- Stack imposee: Django/DRF, PostgreSQL, Celery, Redis, React/TypeScript, React Native/Expo et OpenAPI; monolithe modulaire, sans microservices.
- Aucun acces production, aucune transaction reelle et aucun secret dans le code, les logs ou les rapports. Fournisseurs externes en sandbox ou simules.
- Ne pas trancher O1 a O4. Ne pas masquer une erreur, affaiblir un controle ou desactiver un test.
- Reutiliser l'existant, eviter doublons et reecritures globales. Un seul agent modifie a la fois migrations, settings, URLs racine, dependances ou OpenAPI.
- Toute affirmation de succes cite la commande executee et son resultat; sinon indiquer `NON VERIFIE`.

Commandes principales:

- Web: `npm test`, `npm run lint`, `npm run build`.
- Backend: `cd backend; ..\.venv\Scripts\python.exe manage.py check`; `cd backend; ..\.venv\Scripts\python.exe manage.py test`.
- Migrations: `cd backend; ..\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run`.
- Mobile (typecheck): `npm --prefix react-native-reference exec tsc -- --noEmit`.
- Les tests de concurrence et transactionnels critiques s'executent sur PostgreSQL, jamais SQLite.
