# Suivi EVEX

Derniere mise a jour: 30/11/2026 (Africa/Lome)

| Phase / lot | Agent | Etat | Tests | Blocages / notes |
|---|---|---|---|---|
| Phase 0 - etat des lieux | orchestrateur | FAIT | Baseline executee | Depot initialement propre pour les fichiers suivis; nombreux artefacts non suivis preexistants preserves. |
| Phase 0 - profils d'agents | orchestrateur | FAIT | 17 TOML valides | 17 profils dans `.codex/agents/`; `AGENTS.md` cree. |
| Phase 1 - architecture | audit_architecture | FAIT | `manage.py check` OK; lecture seule | PostgreSQL non impose, modules manquants, pas de Celery/Redis/Outbox. |
| Phase 1 - securite | audit_securite | FAIT | Lecture seule | P0 verifies: permissions, PII, PIN, billet gratuit, suppression destructive. |
| Phase 1 - reservations | audit_reservations | FAIT | Lecture seule | P0 billet sans paiement; concurrence PostgreSQL NON VERIFIEE. |
| Phase 1 - finance | audit_finance | FAIT | `manage.py check` OK; lecture seule | Frais 300, faux remboursements, endpoint transaction public. |
| Phase 1 - integrations | audit_integrations | FAIT | Lecture seule | OAuth/webhooks sortants/support absents; PII avis publique. |
| Phase 1 - clients | audit_clients | FAIT | Mobile typecheck ECHEC (7 erreurs) | QR divergents, mobile production sans paiement. |
| Phase 1 - exploitation | audit_exploitation | FAIT | Lecture seule | DR/CI/monitoring/charge/concurrence absents ou NON VERIFIES. |
| Phase 1 - consolidation | orchestrateur | FAIT | P0 reverifies | 5 livrables crees dans `docs/audit/`; 11 P0 retenus. |
| Arret apres phase 1 | orchestrateur | VALIDE | N/A | L'utilisateur a demande de continuer; phase 2 ouverte. |
| Phase 2 - P0-A gate Booking/paiement | dev_reservations, dev_web, qa_tests, revue_code, revue_securite | FAIT | Backend cible 55/55 puis regressions 13/13 et 3/3; Web 31/31; build OK; check OK; migrations sans changement | Creation `pending`, confirmation manuelle bloquee, scanner/rapports/IA conditionnes a un paiement `completed` du montant exact, agregats dedupliques via `Exists`, mobile sans paiement en echec ferme. Revues finales sans blocage. Concurrence PostgreSQL NON VERIFIEE; O1-O4 intacts. |
| Phase 2 - P0-02 frais EVEX 500 XOF | orchestrateur | FAIT | Backend 2/2 puis 42/42; Web 31/31; build OK; mobile typecheck OK; check/migrations/diff OK | Calculs backend, configuration, nouveaux enregistrements et affichages clients a 500. Historique financier existant preserve. Migrations additives 0017 transport et 0007 guichet. O3 intact. |
| Phase 2 - P0-03 remboursements | orchestrateur | FAIT POUR LE P0 / EXECUTION EXTERNE A FAIRE | Backend cible 3/3 puis regressions 50/50; Web 31/31; build/mobile/check/migrations/diff OK | Aucun canal ne declare plus un remboursement termine sans confirmation: etats `refund_pending`/`remboursement_requis`, API 202, audit `refund_requested`. Aucun appel reel. Integration fournisseur sandbox et confirmation restent a implementer sans trancher O1/O3. |
| Phase 2 - P0-B suspension compagnie | dev_socle, qa_tests, revue_code, revue_securite | FAIT | Backend cible SQLite 16/16; check OK; migrations sans changement | Statut et commission proteges contre le mass assignment, suspension appliquee aux acces compagnie/guichet, jetons et sessions Django revoques, utilisateur multi-role conserve actif. PostgreSQL indisponible: validation PostgreSQL NON VERIFIEE. |
| Phase 2 - P0-05 isolation compagnie/agence | orchestrateur | FAIT | Backend cible SQLite 41/41 puis paiement/billets/guichet 42/42; check OK; migrations sans changement | CRUD trajets filtre avant chargement; compagnie suspendue refusee; gestion des billets limitee aux ventes de l'agence affectee, agent sans agence en echec ferme, administration compagnie conservee. Profils de permissions configurables restent absents et relevent d'un lot distinct. |
| Phase 2 - P0-06 comptes administrateurs inter-compagnies | orchestrateur | FAIT | Tests cibles SQLite 3/3; regressions de statuts 3/3 | Queryset compagnie limite au perimetre avant chargement; client sans role ne peut enumerer; agent voit sa compagnie sans identites administrateur; cible hors perimetre masquee en 404. |
| Phase 2 - P0-07 statut transaction | orchestrateur | FAIT | Tests cibles SQLite 3/3; check OK; migrations sans changement | Authentification obligatoire, propriete verifiee avant appel fournisseur, 404 neutre hors perimetre, reponse minimale sans PII ni payload QosPay, erreurs techniques non exposees. |
| Phase 2 - P0-08 avis publics | orchestrateur | FAIT | Tests partenaires SQLite 3/3 | Nom passager remplace cote serveur par `Voyageur X.`; test anonyme interdit nom complet, telephone et e-mail. Fixture historique corrigee pour reutiliser les voyages generes automatiquement. |
| Phase 2 - P0-09 securite PIN | orchestrateur | FAIT | Tests PIN 2/2; regressions transport 8/8 | Aucun PIN par defaut pour les nouveaux comptes; migration additive invalide les anciens hash `1234`; throttling IP 30/min et IP+identifiant 5/min sur les connexions PIN. Longueur/politique du PIN non modifiee en attente de validation. |
| Phase 2 - P0-10 conservation historique | orchestrateur | FAIT | Test cible SQLite 1/1 | `hard_delete` retourne 405 meme au superutilisateur; compagnie, reservation et paiement verifies conserves. Aucun effacement execute. |
| Phase 2 - P0-11 migrations au deploiement | orchestrateur | FAIT | JSON/YAML valides; start sans mutation DB; bash syntax NON VERIFIEE (WSL refuse) | Migrations retirees de `start.sh`; phases pre-deploy Render/Railway et release Procfile uniques; initialisation villes/superuser retiree du demarrage web. Migration 0006 preservee intacte. |
| Phase 2 - P1-01 QR signes et controle atomique | orchestrateur | FAIT HORS PREUVE POSTGRESQL | Backend cible 44/44 dont 1 ignore PostgreSQL; suite 143/143 dont 1 ignore; Web 31/31; build/mobile/check/migrations/diff OK | QR sans PII, HMAC serveur, anciens QR non signes refuses, verrous de lignes et contraintes SQL contre deux validations. PostgreSQL local inaccessible: concurrence reelle NON VERIFIEE. |
| Phase 2 - P0-12 commandes et secrets de demonstration | orchestrateur | FAIT | Backend cible 3/3; check OK; recherche des identifiants connus vide | DSN en dur retire; terminaison de sessions exige opt-in et `DATABASE_URL`; commandes creant des comptes previsibles ou supprimant les reservations desactivees. Aucune connexion ni suppression executee. |
| Phase 2 - P1-11 webhooks entrants | orchestrateur | PARTIEL RENFORCE | Backend cible paiements 22/22; check/migrations OK | HMAC lie au timestamp et event ID, fenetre anti-rejeu, hash du payload et reception durable unique. Verification montant/devise fournisseur et concurrence PostgreSQL restent a renforcer. |
| Phase 2 - confidentialite des logs reservation | orchestrateur | FAIT POUR LE FLUX BOOKING | Backend regression 32/32; test interdit nom/e-mail/telephone dans les logs | Requete/reponse completes retirees; seuls action, identifiants techniques, statut et compteurs sont journalises. Revue globale des logs fournisseurs encore a poursuivre. |
| Phase 2 - hook Git post-commit | orchestrateur | FAIT / SYNTAXE NON VERIFIEE | Opt-in present; masquage d'echec absent | Aucun push par defaut; `EVEX_AUTO_PUSH=1` requis. Aucun commit ni push execute. Shell indisponible pour `sh -n`. |
| Phase 2 - P1-03 verrou siege 5+2 minutes | orchestrateur | FAIT HORS ORCHESTRATION PERIODIQUE | Backend cible 28/28; check/migrations OK | GET siege sans mutation; purge a la tentative et commande planifiable; extension configurable de 2 minutes appliquee une seule fois apres initiation fournisseur. Celery reste absent. |
| Phase 2 - P1-06 fermeture reservation | orchestrateur | FAIT PAR DEFAUT GLOBAL | Backend cible 21/21; check/migrations OK | Politique centralisee et configurable a 30 minutes, appliquee aux canaux Booking et paiement mobile. Surcharge par compagnie reste a modeliser. |
| Phase 2 - deploiement et healthchecks | orchestrateur | FAIT HORS BUILD IMAGE | Backend cible 8/8; `check --deploy` production simulee OK; JSON/YAML OK | Liveness sans DB, readiness avec DB, Docker non-root et collectstatic bloquant; Render/Railway utilisent readiness. Docker Desktop arrete: build/check image NON VERIFIE. |
| Phase 2 - portee ESLint | orchestrateur | FAIT POUR LA MESURE / CORRECTIONS A POURSUIVRE | `npm run lint`: 440 problemes applicatifs (424 erreurs, 16 avertissements) | Environnements, backend, builds et artefacts exclus de facon ciblee. Aucune regle desactivee; dette principale `no-explicit-any` mesuree mais non corrigee globalement. |
| References complementaires erreurs/securite | orchestrateur | LU / INTEGRE PARTIELLEMENT | Extraction complete et controle visuel de 6 pages representatives | Documents v1.0 marques « proposition a valider ». Application immediate des exigences compatibles (francais, moindre privilege, cloisonnement, revocation); contrat d'erreur global, 2FA et politique de mot de passe en attente de validation. |

## Points ouverts intangibles

- O1: recuperation apres reversement - ne pas implementer; reversements reels desactives par configuration.
- O2: partenaire indisponible - politique configurable sans valeur activee par defaut.
- O3: frais EVEX du second paiement - isoler la regle et demander avant activation.
- O4: transitions d'etats - documenter les propositions et attendre validation.

## Baseline du 27/11/2026

- Web `npm test`: SUCCES, 31/31.
- Web `npm run build`: SUCCES, avertissement chunk principal 1 493 kB.
- Web `npm run lint`: ECHEC, 515 erreurs et 101 avertissements.
- Mobile `npm exec tsc -- --noEmit`: ECHEC, 7 erreurs.
- Backend `manage.py check`: SUCCES.
- Backend `manage.py makemigrations --check --dry-run`: SUCCES, aucun changement.
- Backend `manage.py test --noinput` sur SQLite: ECHEC, 110 tests, 6 erreurs, 673,626 s.
- Tests de concurrence PostgreSQL: NON VERIFIES.

## Validation P0-A du 29/11/2026

- Backend cible initial: `manage.py test transport.test_booking_payment_gate transport.test_unified_seat_inventory guichet.tests ai_assistant.tests --noinput`: SUCCES, 55/55.
- Regression agregats avec paiements multiples: tests cibles SUCCES, 3/3; `Exists/OuterRef` evite le double comptage du billet et du chiffre d'affaires transport sans trancher O3.
- Web `npm test`: SUCCES, 31/31.
- Web `npm run build`: SUCCES, avertissement chunk principal ~1 493 kB.
- Backend `manage.py check`: SUCCES.
- Backend `manage.py makemigrations --check --dry-run`: SUCCES, aucun changement.
- Revue code finale: aucun blocage P0-A.
- Revue securite finale: aucun blocage P0-A.
- Concurrence PostgreSQL: NON VERIFIEE; reservee au lot QR/concurrence.

## Validation P0-02 du 29/11/2026

- Tests tarifaires cibles: SUCCES, 2/2 en 7,460 s; reservation mobile et vente guichet calculent 500 XOF.
- Regression `manage.py test transport.test_mobile_payment_tickets guichet.tests --noinput`: SUCCES, 42/42 en 90,323 s.
- Web `npm test -- --run`: SUCCES, 31/31; `npm run build`: SUCCES, avertissement chunk principal 1 492,61 kB.
- Mobile `npm --prefix react-native-reference exec tsc -- --noEmit`: SUCCES, code 0.
- Backend `manage.py check`, `makemigrations --check --dry-run`, `migrate --plan` et `git diff --check`: SUCCES; avertissements CRLF seulement.
- Les migrations additives changent les valeurs par defaut et la configuration singleton encore egale a 300. Les reservations/ventes historiques a 300 ne sont pas reecrites. O3 n'est pas tranche.

## Validation P0-03 du 29/11/2026

- Tests cibles Booking/mobile/guichet: SUCCES, 3/3 en 9,017 s.
- Regression `manage.py test transport.test_refund_requests transport.test_mobile_payment_tickets guichet.tests transport.test_platform_admin --noinput`: SUCCES, 50/50 en 103,649 s.
- Web `npm test -- --run`: SUCCES, 31/31; `npm run build`: SUCCES, avertissement chunk principal 1 492,73 kB; mobile `tsc --noEmit`: SUCCES.
- Backend `manage.py check`, `makemigrations --check --dry-run` et `git diff --check`: SUCCES; avertissements CRLF seulement.
- Une demande de remboursement ne modifie plus les etats vers `refunded`/`rembourse` et n'alimente plus les totaux de remboursements termines. L'API retourne 202 et l'audit enregistre `refund_requested`.
- L'execution financiere et la transition vers `refunded`/`rembourse` exigent une confirmation fournisseur ou caisse encore absente. Aucun appel reel n'a ete effectue; O1 et O3 restent intacts.

## Validation P0-B du 29/11/2026

- Backend cible SQLite `manage.py test transport.test_company_suspension transport.test_platform_admin --noinput`: SUCCES, 16/16 en 264,294 s.
- Backend `manage.py check`: SUCCES.
- Backend `manage.py makemigrations --check --dry-run`: SUCCES, aucun changement.
- Tentative PostgreSQL: ECHEC AVANT TEST, serveur `localhost:5432` inaccessible; validation PostgreSQL NON VERIFIEE.
- Couverture: champs proteges, suspension des connexions, jetons et sessions Django, profil/refresh/stats/reservations, utilisateur multi-role et modification de commission par l'administration EVEX.
- Les exigences compatibles du catalogue d'erreurs et du cahier de securite sont appliquees sans activer leurs propositions encore a valider.

## Validation P0-05 du 29/11/2026

- Tests rouges initiaux: creation de trajet par compagnie suspendue retournee en 201; mutation d'un voyage planifie hors perimetre atteignait le controle tardif en 400; credential agent avec relation en cache obtenait encore 200.
- Backend cible SQLite `manage.py test transport.test_company_suspension transport.test_trip_creation_flow guichet.tests --noinput`: SUCCES, 41/41 en 221,493 s.
- Les mutations hors compagnie sont masquees en 404; les creations suspendues et acces guichet suspendus sont refuses en 403 avec messages francais sans identifiants internes.
- Tests paiement/billets/guichet `manage.py test transport.test_mobile_payment_tickets guichet.tests --noinput`: SUCCES, 42/42 en 140,677 s.
- Liste unifiee, actions et journal de billets: un agent sans agence recoit 403; un agent affecte ne voit et ne modifie que les ventes guichet de son agence; une cible hors agence est masquee en 404. Les administrateurs compagnie gardent le perimetre complet de leur compagnie.
- Backend `manage.py check`: SUCCES; `makemigrations --check --dry-run`: SUCCES, aucun changement.
- Les profils de permissions personnalisables prevus au paragraphe 7.3 ne sont pas simules par ce correctif et restent a planifier separement.

## Validation P0-06 et P0-07 du 29/11/2026

- P0-06 `manage.py test transport.test_company_visibility --noinput`: SUCCES, 3/3 en 49,068 s.
- P0-06 regressions des trois acces suspendus adaptes au masquage 404: SUCCES, 3/3 en 46,748 s.
- La regression elargie de 44 tests a initialement remonte uniquement ces trois attentes historiques 403; les comportements sont volontairement devenus 404 pour ne pas reveler les objets hors perimetre, conformement a l'ordre de controle propose dans le catalogue.
- P0-07 `manage.py test payments.tests --noinput`: SUCCES, 3/3 en 20,385 s.
- P0-07 verifie: anonyme 401; utilisateur non proprietaire 404 sans appel QosPay; proprietaire reponse limitee a `transref`, `status`, `updated_at`.
- Backend `manage.py check`: SUCCES; `makemigrations --check --dry-run`: SUCCES, aucun changement; `git diff --check`: SUCCES avec avertissements CRLF seulement.

## Validation P0-08 du 29/11/2026

- `manage.py test transport.test_partners --noinput`: SUCCES, 3/3 en 31,053 s.
- L'API publique des avis expose seulement un pseudonyme base sur une initiale (`Voyageur X.`); aucun nom complet, telephone ou e-mail de reservation n'est present dans l'avis.

## Validation P0-09 a P0-11 du 29/11/2026

- P0-09 `manage.py test transport.test_pin_security --noinput`: SUCCES, 2/2 en 0,348 s; cinq echecs PIN renvoient 401 puis le sixieme 429.
- P0-09 regression `manage.py test transport.tests transport.test_pin_security --noinput`: SUCCES, 8/8 en 2,415 s.
- P0-09 ajoute `0016_remove_predictable_default_pins.py`; aucune migration existante n'a ete modifiee. La politique de longueur/composition reste en attente de validation des documents complementaires.
- P0-10 `manage.py test transport.test_company_deletion_security --noinput`: SUCCES, 1/1 en 2,898 s; reponse 405 et historiques conserves.
- P0-11 `railway.json`: parse JSON SUCCES; `render.yaml`: parse YAML SUCCES; `start.sh` ne contient plus `migrate`, `create_togo_cities` ni `createsuperuser`. Verification `bash -n`: NON VERIFIEE, WSL refuse l'acces dans cet environnement.
- Backend `manage.py check`: SUCCES; `makemigrations --check --dry-run`: SUCCES, aucun changement non couvert; `git diff --check`: SUCCES avec avertissements CRLF seulement.

## Validation globale et P1-01 QR du 30/11/2026

- Premiere suite complete `manage.py test --noinput`: 141 tests applicatifs reussis, mais decouverte en erreur sur trois scripts manuels racine executant la base a l'import. Les contenus ont ete preserves sous `manual_seats_api.py`, `manual_seats_simple.py` et `manual_users_api.py` afin qu'ils ne soient plus collectes comme tests.
- Suite complete apres classement des scripts: `manage.py test --noinput`: SUCCES, 141/141 en 296,176 s.
- QR guichet, reservation mobile et Booking limites a `type`, identifiant technique, version et jeton HMAC; nom, telephone, siege, compagnie et trajet ne sont plus encodes dans le QR. Le client mobile n'invente plus de QR local et affiche un echec ferme si le serveur n'en fournit pas.
- Le scanner refuse les QR absents, anciens, modifies ou non signes avant toute recherche. Les lectures de billet utilisent `select_for_update()` et la migration additive `guichet.0009_unique_valid_ticket_controls` ajoute une seule validation `valide` possible par source, sans supprimer les controles historiques.
- Tests cibles `manage.py test guichet.tests guichet.test_qr_concurrency transport.test_mobile_payment_tickets --noinput`: SUCCES, 44 tests en 21,465 s, dont 1 test transactionnel ignore car reserve a PostgreSQL.
- Regression finale `manage.py test --noinput`: SUCCES, 143 tests en 187,262 s, dont 1 test transactionnel PostgreSQL ignore.
- Web `npm test -- --run`: SUCCES, 31/31; `npm run build`: SUCCES, avertissement chunk principal 1 492,73 kB.
- Mobile `npm --prefix react-native-reference exec tsc -- --noEmit`: SUCCES, code 0.
- Backend `manage.py check`, `makemigrations --check --dry-run`, `migrate --plan` et `git diff --check`: SUCCES; avertissements CRLF seulement.
- Disponibilite locale `Test-NetConnection 127.0.0.1 -Port 5432`: `POSTGRES_REACHABLE=False`. Le test a deux scanners existe et ne s'execute que sur PostgreSQL; sa preuve transactionnelle reste NON VERIFIEE.

## Validation P0-12 du 30/11/2026

- `transport.management.commands.create_admins` ne cree plus les deux comptes de demonstration aux mots de passe previsibles; la commande echoue explicitement et renvoie vers l'enrolement sans valeur par defaut.
- `transport.management.commands.load_initial_data` est desactivee: elle contenait des comptes previsibles et un `Booking.objects.all().delete()` incompatible avec la conservation des historiques. Aucune donnee n'a ete supprimee.
- `scripts/terminate_db_sessions.py` ne contient plus de DSN ni mot de passe. Il exige `EVEX_ALLOW_TERMINATE_DB_SESSIONS=1` et `DATABASE_URL`, puis cible `current_database()`.
- `manage.py test transport.test_security_commands --noinput`: SUCCES, 3/3 en 0,034 s; `manage.py check`: SUCCES.
- Recherche `rg` des quatre identifiants/DSN retires dans `transport` et `scripts`: aucune correspondance (`rg` code 1 attendu).

## Validation webhooks, logs et hook Git du 30/11/2026

- `qos_service.valider_webhook` echoue maintenant ferme lorsque `QOSPAY_WEBHOOK_SECRET` est absent. Les routes `/api/payment/webhook/` et `/api/payments/webhook/` exigent toutes deux `X-QOS-Signature` HMAC-SHA256 avant lecture/metier.
- `manage.py test payments.tests transport.test_mobile_payment_tickets --noinput`: SUCCES, 20/20 en 27,039 s; couvre absence de secret en 401, signature valide, revérification fournisseur simulee et compatibilite de route.
- Anti-rejeu par timestamp/nonce, evenement persistant et Outbox ne sont pas implementes dans ce correctif: P1-11 reste PARTIEL SECURISE, sans appel fournisseur reel.
- Les logs `BookingViewSet` ne serialisent plus `request.data`, `response.data`, nom d'utilisateur, nom passager, e-mail ou telephone. Le test de creation verifie explicitement l'absence de ces trois PII.
- Regression `manage.py test transport.test_booking_payment_gate payments.tests transport.test_mobile_payment_tickets transport.test_security_commands --noinput`: SUCCES, 32/32 en 35,652 s; `manage.py check` et `git diff --check`: SUCCES.
- `.husky/post-commit` sort sans action par defaut et exige `EVEX_AUTO_PUSH=1`; le `|| true` qui masquait l'echec a ete retire. Verification statique: opt-in present, masquage absent. Syntaxe shell: NON VERIFIEE, aucun `sh.exe` disponible.
- Regression backend finale `manage.py test --noinput`: SUCCES, 147 tests en 191,820 s, dont 1 test transactionnel PostgreSQL ignore.

## Validation P1-03, P1-06 et deploiement du 30/11/2026

- P1-03: `manage.py test transport.test_reservation_expiry transport.test_mobile_payment_tickets transport.test_unified_seat_inventory --noinput`: SUCCES, 28/28 en 32,958 s; `check` et `makemigrations --check --dry-run`: SUCCES.
- `GET /api/sieges/{voyage}/` est strictement en lecture. La purge ciblee s'execute avant une nouvelle tentative; `release_expired_seats` permet l'orchestration periodique. La migration additive `transport.0019` trace l'extension fournisseur unique.
- P1-06: `manage.py test transport.test_booking_cutoff transport.test_reservation_expiry transport.test_mobile_payment_tickets --noinput`: SUCCES, 21/21 en 38,890 s. Les deux canaux acceptent a 45 minutes et ferment a 20 minutes avec un seuil `BOOKING_CUTOFF_MINUTES=30`.
- Deploiement: `manage.py test togotrans_api.test_health transport.test_booking_cutoff transport.test_reservation_expiry --noinput`: SUCCES, 8/8; `manage.py check --deploy` avec `DEBUG=False` et secret factice long: SUCCES, 0 probleme; Render YAML et Railway JSON: parse OK.
- Dockerfile: utilisateur non-root, liveness et `collectstatic` sans `|| true`. Validation par moteur Docker: NON VERIFIEE, Docker Desktop n'est pas demarre.
- ESLint: la portee exclut seulement les environnements, builds, backend et artefacts. `npm run lint`: ECHEC reel, 424 erreurs et 16 avertissements applicatifs; aucune regle ni aucun test n'a ete desactive.
- Regression globale apres ces lots: `manage.py test --noinput`: SUCCES, 155 tests en 297,099 s, dont 1 test transactionnel PostgreSQL ignore; web `npm test -- --run`: SUCCES 31/31; mobile `tsc --noEmit`: SUCCES; `npm run build`: SUCCES en 15,91 s avec avertissement chunk 1 492,73 kB; plan de migration et `git diff --check`: SUCCES.

## Validation anti-rejeu webhook du 30/11/2026

- Migration additive `payments.0002_webhookevent`: identifiant fournisseur unique, hash SHA-256 du corps, timestamp fournisseur, statut et code de reponse; aucun payload brut ni PII n'est persiste.
- La signature HMAC couvre `timestamp.event_id.body`; la fenetre configurable vaut 300 secondes. Un rejeu identique traite retourne le resultat idempotent sans second appel fournisseur; un event ID reutilise avec un autre hash est refuse en 409.
- `manage.py test payments.tests transport.test_mobile_payment_tickets --noinput`: SUCCES, 22/22 en 32,763 s; `manage.py check` et `makemigrations --check --dry-run`: SUCCES.
- La verification du montant et de la devise dans la reponse fournisseur, ainsi que la course PostgreSQL sur deux receptions simultanees, restent NON VERIFIEES.

## Livrables de phase 1

- `docs/audit/RAPPORT_AUDIT.md`
- `docs/audit/MATRICE_CONFORMITE.md`
- `docs/audit/ARCHITECTURE_REELLE.md`
- `docs/audit/PLAN_CORRECTION.md`
- `docs/audit/QUESTIONS.md`
