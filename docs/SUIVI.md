# Suivi EVEX

Derniere mise a jour: 03/12/2026 (Africa/Lome)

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
| Phase 2 - P1-11 webhooks entrants | orchestrateur | FAIT HORS PREUVE POSTGRESQL/QOSPAY | Backend cible paiements/logs 25/25; suite complete 166/166 dont 1 ignore; check/migrations OK | HMAC lie au timestamp et event ID, anti-rejeu durable, reference/montant/devise fournisseur verifies avant confirmation. Concurrence PostgreSQL et webhook QosPay sandbox restent NON VERIFIES. |
| Phase 2 - confidentialite des logs reservation | orchestrateur | FAIT POUR LE FLUX BOOKING | Backend regression 32/32; test interdit nom/e-mail/telephone dans les logs | Requete/reponse completes retirees; seuls action, identifiants techniques, statut et compteurs sont journalises. Revue globale des logs fournisseurs encore a poursuivre. |
| Phase 2 - hook Git post-commit | orchestrateur | FAIT / SYNTAXE NON VERIFIEE | Opt-in present; masquage d'echec absent | Aucun push par defaut; `EVEX_AUTO_PUSH=1` requis. Aucun commit ni push execute. Shell indisponible pour `sh -n`. |
| Phase 2 - P1-03 verrou siege 5+2 minutes | orchestrateur | FAIT HORS ORCHESTRATION PERIODIQUE | Backend cible 28/28; check/migrations OK | GET siege sans mutation; purge a la tentative et commande planifiable; extension configurable de 2 minutes appliquee une seule fois apres initiation fournisseur. Celery reste absent. |
| Phase 2 - P1-06 fermeture reservation | orchestrateur | FAIT PAR DEFAUT GLOBAL | Backend cible 21/21; check/migrations OK | Politique centralisee et configurable a 30 minutes, appliquee aux canaux Booking et paiement mobile. Surcharge par compagnie reste a modeliser. |
| Phase 2 - deploiement et healthchecks | orchestrateur | FAIT HORS BUILD IMAGE | Backend cible 8/8; `check --deploy` production simulee OK; JSON/YAML OK | Liveness sans DB, readiness avec DB, Docker non-root et collectstatic bloquant; Render/Railway utilisent readiness. Docker Desktop arrete: build/check image NON VERIFIE. |
| Phase 2 - portee ESLint | orchestrateur | FAIT | `npm run lint`: SUCCES, 0 erreur et 9 avertissements Fast Refresh | Environnements, backend, builds et artefacts exclus de facon ciblee. Aucune regle desactivee; les 424 erreurs applicatives initiales ont ete corrigees. |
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
- Cette etape initiale ne couvrait pas encore l'anti-rejeu persistant ni l'Outbox; ils ont ete ajoutes et verifies dans les sections ulterieures. Aucun appel fournisseur reel n'a ete effectue.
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

## Préparation au déploiement du 30/11/2026

- CI GitHub ajoutée avec PostgreSQL 16 et Redis 7.4 : `manage.py check --deploy`, contrôle des migrations, migrations et suite backend sur PostgreSQL; tests, build, typecheck mobile et lint côté clients.
- Celery 5.7.0 et redis-py 8.2.0 intégrés. Le worker libère les sièges expirés; Beat déclenche cette tâche chaque minute et l'outbox toutes les dix secondes. `manage.py test transport.test_tasks transport.test_reservation_expiry --noinput` : SUCCÈS, 5/5 en 3,604 s.
- Outbox transactionnelle `payments.OutboxEvent` ajoutée : événement de paiement sans PII, verrouillage, traitement atomique, reprise exponentielle et limite de dix tentatives. `manage.py test payments.test_outbox transport.test_tasks transport.test_mobile_payment_tickets --noinput` : SUCCÈS, 19/19 en 22,441 s.
- API compatible `/api/v1/` et schéma `/api/v1/openapi.json` réservé au staff hors DEBUG. `manage.py test togotrans_api.test_api_v1 --noinput` : SUCCÈS, 3/3 en 0,287 s. Les anciennes URLs `/api/` sont conservées pendant la transition.
- Déploiement documenté dans `docs/DEPLOIEMENT.md`; processus web/worker/beat déclarés pour Procfile et Render. Scripts PostgreSQL de sauvegarde SHA-256 et de restauration dédiée ajoutés, ainsi qu'un scénario k6 paramétrable jusqu'à 1 000 VU.
- Régression backend complète : `manage.py test --noinput` : SUCCÈS, 162 tests en 375,324 s, 1 test PostgreSQL ignoré sous SQLite. `manage.py check` et `manage.py makemigrations --check --dry-run` : SUCCÈS.
- Web : `npm test -- --run` : SUCCÈS, 31/31 en 25,39 s; `npm run build` : SUCCÈS en 29,62 s avec avertissement sur un chunk de 1 492,73 kB. Mobile : `npm --prefix react-native-reference exec tsc -- --noEmit` : SUCCÈS.
- `npm run lint` : SUCCÈS, 0 erreur et 9 avertissements Fast Refresh non bloquants. Les 424 erreurs initiales ont été corrigées sans désactiver de règle; les dépendances de hooks à impact comportemental ont aussi été corrigées.
- Le web n'invente plus de QR à partir de données locales, ni dans la liste des billets ni après paiement : seul le `qr_payload` HMAC retourné par Django est rendu; son absence produit un état explicite `QR indisponible`.
- La création web d'un voyage programmé envoie désormais le champ `trip` exigé par `ScheduledTripSerializer`, au lieu d'un objet trajet étendu avec `trip_id`. `npx vitest run src/components/AddTripModal.test.tsx` : SUCCÈS, 2/2.
- Validation clients finale : `npm test -- --run` : SUCCÈS, 31/31 en 41,87 s; `npm run build` : SUCCÈS en 47,20 s avec avertissement chunk principal 1 492,54 kB; `npm --prefix react-native-reference exec tsc -- --noEmit` : SUCCÈS.
- Validation backend finale ciblée : `manage.py check` et `makemigrations --check --dry-run` : SUCCÈS; `manage.py test togotrans_api.test_api_v1 payments.test_outbox transport.test_tasks transport.test_mobile_payment_tickets --noinput` : SUCCÈS, 22/22 en 52,817 s. `manage.py check --deploy` avec environnement de validation hors DEBUG : SUCCÈS, 0 problème.
- YAML CI/Render et scripts PowerShell : syntaxe validée. Inspection Celery : tâches découvertes, mais connexion au broker ÉCHEC car aucun Redis local n'écoute sur `127.0.0.1:6379`.
- NON VÉRIFIÉ : concurrence transactionnelle PostgreSQL, restauration réelle d'un dump, charge k6, construction Docker (daemon arrêté), déploiement de préproduction et webhooks QosPay sandbox. Ces validations exigent une infrastructure et/ou des identifiants externes; O1 à O4 restent ouverts.
- Le démarrage hors DEBUG refuse désormais une `SECRET_KEY` vide ou inférieure à 50 caractères. `manage.py check --deploy` : SUCCÈS, aucun avertissement; tests ciblés production/API/outbox/tâches : SUCCÈS, 6/6 en 3,433 s.

## Validation finale du dépôt du 01/12/2026

- Les confirmations de paiement exigent désormais une correspondance exacte de la référence fournisseur, du montant décimal et de la devise `XOF`; valeur absente ou incohérente renvoie 409 et conserve la réservation en attente. `manage.py test transport.test_mobile_payment_tickets --noinput` : SUCCÈS, 19/19 en 27,359 s.
- Les logs console Django sont structurés en JSON avec horodatage UTC, niveau, logger, message, `request_id` éventuel et exception. `manage.py test togotrans_api.test_json_logging payments.tests transport.test_mobile_payment_tickets --noinput` : SUCCÈS, 25/25 en 38,062 s; `manage.py check` : SUCCÈS.
- Régression backend complète sous SQLite : `manage.py check`, `manage.py makemigrations --check --dry-run`, puis `manage.py test --noinput` : SUCCÈS, 166/166 en 281,542 s, dont 1 test transactionnel PostgreSQL ignoré. `python -m pip check` : aucune dépendance cassée.
- Dépendances web de production et de développement mises à niveau, notamment React Router 7.18.7, jsPDF 4.2.1, Vite 8.4.0 et Vitest 5.1.2. `npm audit --audit-level=high` : 0 vulnérabilité; `npm test -- --run` : SUCCÈS, 31/31; `npm run build` : SUCCÈS en 17,26 s; `npm run lint` : 0 erreur et 9 avertissements; typechecks web et mobile : SUCCÈS.
- CI renforcée par `pip check`, audit npm de production et typecheck web. `ci.yml` est un YAML valide; les deux scripts k6 passent `node --check`; `git diff --check` : SUCCÈS avec avertissements de fins de ligne seulement.
- `docs/EXPLOITATION.md` définit les alertes, seuils initiaux, diagnostics et preuves d'ouverture. `scripts/load/k6_public_flows.js` couvre readiness, villes, partenaires et voyages programmés sans réservation ni paiement réel.
- NON VÉRIFIÉ : exécution CI distante, concurrence transactionnelle PostgreSQL, Redis/Celery réels, restauration d'un dump, charge k6, construction Docker, alertes hébergeur, préproduction et QosPay sandbox. O1 à O4 restent ouverts.

## Configuration de test LAN du 02/12/2026

- Mobile configuré sur `http://192.168.1.64:8000/api/v1`; `app.config.js` normalise aussi les surcharges qui ne contiennent que l'hôte afin que tous les services, dont le paiement, utilisent `/api/v1`.
- Base SQLite locale migrée avec `manage.py migrate --noinput`. Serveur Django lancé sur `0.0.0.0:8000`; contrôles réseau : `/health/live/`, `/api/v1/cities/` et `/api/v1/partners/` retournent 200.
- Dépendances Expo synchronisées et Metro lancé en mode LAN. Le manifeste Android expose l'API attendue et le bundle Android est compilé avec succès : HTTP 200, 10 341 292 octets.
- À corriger hors de cette configuration réseau : le typecheck mobile signale des incompatibilités de types existantes après synchronisation Expo; `npm audit --omit=dev` signale 26 vulnérabilités transitives, dont certaines exigent une mise à niveau majeure de React Navigation/Expo. Aucun `npm audit fix --force` n'a été appliqué.

## Migration mobile Expo SDK 58 du 03/12/2026

- Migration incrémentale officielle vers Expo 58.1.1, React Native 0.88.1 et React 19.3.0; modules Expo alignés par `expo install --fix`. React Navigation passe en 7.5.2, Bottom Tabs 7.22.0 et Native Stack 7.21.1.
- Adaptations Strict TypeScript API RN 0.88 : instances `ScrollView`, refs `ViewShot`, props StatusBar/Swipeable, types de navigation imbriquée, Viewability FlatList et contrats de réponses mobiles. `npm exec tsc -- --noEmit` : SUCCÈS, 0 erreur.
- `expo install --check` : dépendances à jour. `npm ls` : aucune dépendance invalide. `npm audit --omit=dev --audit-level=high` : aucun niveau haut ou critique; trois alertes modérées restent dans `@expo/fingerprint`, dont la correction automatique proposée rétrograderait Expo vers 52 et n'a pas été appliquée.
- Expo Doctor : 19/20. Les schémas, dépendances, configuration et icône passent; le seul contrôle restant concerne trois fichiers `.expo` suivis historiquement et désormais supprimés/ignorés, qui ne disparaîtront de l'index qu'au prochain commit utilisateur.
- Nouvelle icône carrée PNG `assets/app-icon-sdk58.png`, créée à partir du logo EVEX existant et référencée pour iOS/Android. La configuration dynamique consomme maintenant correctement `app.json`.
- Validation LAN iOS : API Django 200, manifeste `exposdk:58.0.0`, API `http://192.168.1.64:8000/api/v1`, hôte Metro `192.168.1.64:8081`; bundle iOS HTTP 200, 10 781 208 octets.

## Correctifs d'exécution mobile du 03/12/2026

- `ReanimatedSwipeable` utilise désormais `dragOffsetFromRight={-18}`, conforme au contrat non positif de `react-native-gesture-handler` 3.3.0.
- Les routes publiques de connexion, inscription, villes, partenaires et consultation des trajets n'envoient plus le token local. Un token périmé ne peut donc plus transformer une route `AllowAny` en réponse 403.
- La restauration de session supprime le token et le profil local après un refus 401/403 de `/me/`; une panne réseau conserve seulement le cache hors ligne. Les refus attendus sont journalisés comme avertissements, sans masquer l'exception.
- `npm exec tsc -- --noEmit` : SUCCÈS, code 0. Validation LAN : `/api/v1/cities/` HTTP 200, manifeste `exposdk:58.0.0` via `192.168.1.64:8081`, bundle iOS HTTP 200 (10 781 881 octets). `manage.py check` : SUCCÈS, 0 problème.

## Charge critique de préproduction du 03/12/2026

- Ajout de `scripts/load/k6_staging_critical_flows.js` : lectures authentifiées billets/réservations et statistiques compagnie, puis scénarios mutatifs opt-in pour réservation, paiement sandbox, webhook HMAC et scan de QR jetables.
- Le garde partagé `staging_guard.js` refuse les hôtes EVEX de production, exige `LOAD_TEST_ACK=EVEX_STAGING_ONLY` et impose un identifiant de campagne à toute mutation. Paiement, webhook et QR restent désactivés sans variables explicites; aucun appel fournisseur ni scan n'a été exécuté.
- CI complétée par l'auto-contrôle du garde et `node --check` sur les trois scripts k6. `node scripts/load/staging_guard.selfcheck.mjs` et les trois contrôles de syntaxe : SUCCÈS. YAML CI : SUCCÈS. `npm run lint` : SUCCÈS, 0 erreur et 9 avertissements Fast Refresh existants.
- Exécution k6 réelle : NON VÉRIFIÉE, car k6 n'est pas installé localement et aucune préproduction dédiée avec fixtures jetables n'est disponible dans cette session.

## Intégrité des sauvegardes du 03/12/2026

- `backup_postgres.ps1` refuse désormais un dump absent ou vide. `verify_postgres_restore.ps1` vérifie obligatoirement le manifeste SHA-256 avant tout appel à `pg_restore` et exige `EVEX_DEDICATED_RESTORE_DATABASE` pour confirmer une base cible dédiée.
- Le mode `-VerifyOnly` permet un contrôle d'intégrité sans toucher à PostgreSQL. L'auto-test `backup_hash.selfcheck.ps1` valide une somme correcte et le rejet d'une somme incorrecte; le script de restauration échoue fermé si le manifeste manque.
- Auto-test SHA-256, analyse syntaxique des quatre scripts PowerShell, rejet sans manifeste et YAML CI : SUCCÈS. Restauration PostgreSQL réelle : NON VÉRIFIÉE, aucune base dédiée ni dump réel n'étant disponibles dans cette session.

## Bootstrap administrateur et guides de déploiement du 03/12/2026

- Le `Procfile` exécute uniquement les migrations pendant la phase release; la création automatique de superutilisateur a été retirée. `create_superuser.py` est désormais désactivé sans `EVEX_ALLOW_SUPERUSER_BOOTSTRAP=1` et exige identifiant, e-mail et mot de passe explicites; la procédure recommandée reste `manage.py createsuperuser` ponctuellement.
- Le code dormant `transport/models.py` ne contient plus de PIN `1234`; l'introspection confirme que Django charge le paquet actif `transport/models/`, qui créait déjà les profils avec `pin=None`. Les anciens guides Render/Railway ont été alignés et quatre copies d'un secret QosPay d'apparence réelle ont été remplacées par des placeholders de coffre.
- `manage.py test togotrans_api.test_deployment_bootstrap transport.test_pin_security togotrans_api.test_health togotrans_api.test_production_settings --noinput` : SUCCÈS, 9/9 en 3,396 s. `manage.py check` et `makemigrations --check --dry-run` : SUCCÈS, aucun changement.
- `start.sh` et le conteneur utilisent désormais le même démarrage Gunicorn avec `${PORT:-8000}`; le Dockerfile conserve l'utilisateur non-root et son healthcheck. Six tests statiques verrouillent Procfile, Render, Railway, Docker et l'absence de mutation DB/compte au démarrage : SUCCÈS, 6/6 en 0,224 s. Construction de l'image : NON VÉRIFIÉE, daemon Docker indisponible.
- La CI possède maintenant un job `container` bloquant : construction de `backend/Dockerfile`, démarrage réel, vérification de `/health/live/` et contrôle que l'UID du processus n'est pas `0`. Structure YAML et présence des jobs `backend`, `container`, `clients` : SUCCÈS. Exécution locale/distante de l'image : NON VÉRIFIÉE; `docker version` échoue car le daemon Docker Desktop n'est pas démarré.

## CORS et CSRF de production du 03/12/2026

- Les origines localhost, HTTP et les regex génériques `*.evex-tg.com` sont désormais limitées à `DEBUG=True`. En production, les valeurs par défaut sont une liste HTTPS fermée; `CORS_ALLOW_ALL=True` ou toute origine CORS HTTP provoque un échec de démarrage explicite.
- `CORS_ALLOWED_ORIGINS` et `CSRF_TRUSTED_ORIGINS` sont configurables par environnement; l'ancienne variable Render `CORS_EXTRA_ORIGINS` reste compatible mais subit le même contrôle HTTPS. Tous les guides Render/Railway recommandent désormais `CORS_ALLOW_ALL=False` et des origines exactes.
- `manage.py test togotrans_api.test_production_settings togotrans_api.test_deployment_bootstrap togotrans_api.test_health --noinput` : SUCCÈS, 13/13 en 11,959 s. `manage.py check --deploy` avec environnement de production simulé : SUCCÈS, 0 problème. `git diff --check` : SUCCÈS.

## Cycle de vie des tokens du 03/12/2026

- L'authentification DRF utilise désormais `ExpiringTokenAuthentication` avec `AUTH_TOKEN_TTL_SECONDS=86400` configurable. Un token expiré est rejeté en 401 puis supprimé; les connexions renouvellent un token expiré et exposent `expires_at`.
- `/api/v1/token/refresh/` effectue une rotation atomique : l'ancienne clé est révoquée avant l'émission de la nouvelle. Les révocations existantes lors d'une suspension compagnie restent appliquées. Aucun JWT ni dépendance supplémentaire n'a été introduit.
- `manage.py test transport.test_token_lifecycle --noinput` : SUCCÈS, 4/4 en 9,651 s (connexion, inscription, expiration/révocation et rotation). `manage.py test transport.test_company_suspension --noinput` : SUCCÈS, 10/10 en 99,949 s. `manage.py check`, migrations à sec et `git diff --check` : SUCCÈS.
- Régression backend complète après alignement des deux assertions historiques `403` vers le statut d'authentification `401` : `manage.py test --noinput` : SUCCÈS, 179 tests en 401,613 s, dont 1 test transactionnel PostgreSQL ignoré sous SQLite.

## Revalidation clients et CI du 03/12/2026

- Web `npm test -- --run` : SUCCÈS, 31/31 en 30,33 s; `npm run build` : SUCCÈS en 8,17 s avec avertissement de chunk principal à 1 511,32 kB; `npm run lint` : SUCCÈS, 0 erreur et 9 avertissements Fast Refresh; `npx tsc --noEmit` : SUCCÈS.
- Mobile `npm exec tsc -- --noEmit` : SUCCÈS. `npm audit --omit=dev --audit-level=high` retourne uniquement 3 alertes modérées transitives via `@expo/fingerprint`; `npm audit fix --force` proposerait une rétrogradation cassante vers Expo 52 et n'est pas appliqué.
- Audit web de production : `npm audit --omit=dev --audit-level=high` : SUCCÈS, 0 vulnérabilité. Python `pip check` : SUCCÈS, aucune dépendance cassée.
- Le job CI clients installe maintenant explicitement les dépendances du sous-projet mobile avec `npm ci --prefix react-native-reference` et audite aussi ses dépendances de production avant le typecheck. Analyse YAML : SUCCÈS (`CI_YAML_OK`). Exécution CI distante : NON VÉRIFIÉE.
- La première exécution propre de `npm ci --prefix react-native-reference` a détecté un lockfile désynchronisé après Expo 58. `npm install` a régénéré uniquement le graphe verrouillé; la seconde exécution `npm ci --prefix react-native-reference` : SUCCÈS, 607 paquets installés et 608 audités. Après cette installation propre, `npm ls --all` et `npm exec tsc -- --noEmit` : SUCCÈS; `expo install --check` indique les dépendances à jour avec sa table locale (réseau Expo désactivé, validation distante NON VÉRIFIÉE).
- Le client web stocke désormais réellement le token DRF dans `sessionStorage` et supprime tout ancien token persistant de `localStorage`; la fermeture du navigateur termine donc la session web comme annoncé. Test ciblé : SUCCÈS, 2/2; suite web complète : SUCCÈS, 33/33 en 26,05 s; typecheck et build : SUCCÈS.
