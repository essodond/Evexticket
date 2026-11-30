# Rapport d'audit EVEX - phases 0 et 1

Date : 27/11/2026 (Africa/Lome)
Référence : `docs/EVEX_REFERENCE.md`, addendum v2.1 prioritaire
Périmètre : dépôt complet, sans modification du code applicatif

## Résumé exécutif

L'existant est un monolithe Django/DRF fonctionnel sur plusieurs parcours, avec un frontend React et une application Expo. Il ne respecte toutefois pas encore les garanties essentielles de la référence v2.1.

L'audit retient **11 constats P0 vérifiés par l'orchestrateur** : billets contrôlables sans paiement, frais EVEX erronés, remboursements déclarés sans restitution, permissions compagnie/agence excessives, brute force PIN, trois expositions de données, suppression physique d'historiques et migration irréversible de téléphones.

Les écarts P1 structurants concernent le billet/QR, la réservation groupée, les règles d'annulation, PostgreSQL, l'idempotence, l'Outbox, Celery/Redis, OAuth partenaires, les tests de concurrence et le déploiement. Les modules notifications, support, conformité juridique, CI/CD, supervision, sauvegardes et charge sont absents ou partiels.

**Conclusion de phase 1 : non prêt pour une mise en production financière.** Aucun accès production ni appel fournisseur réel n'a été effectué. Les tests de concurrence PostgreSQL et la capacité de 1 000 utilisateurs restent `NON VÉRIFIÉS`.

## Méthode et état initial

- La référence de 2 240 lignes a été lue intégralement. Le PDF v2.1 de 67 pages a été inspecté, notamment son annexe de décisions et les transitions proposées.
- Sept audits indépendants ont couvert architecture, sécurité, réservations, finance, intégrations, clients et exploitation.
- Tout P0 remonté a été relu par l'orchestrateur dans la chaîne endpoint/permission/service/modèle concernée avant rétention.
- Aucun auditeur n'a modifié de fichier. Les seuls ajouts de cette phase sont les profils `.codex/agents`, `AGENTS.md`, `docs/SUIVI.md` et les livrables `docs/audit`.
- Au début de l'audit, aucun fichier suivi n'était modifié. De nombreux artefacts non suivis préexistaient ; ils ont été laissés intacts.

Versions observées : Python 3.12.14, Node 22.23.4, npm 10.9.9, Git 2.47.1, Django 5.1.4, DRF 3.15.2, React 18.3.1, Vite 5.4, Expo 57 et React Native 0.86.3.

## P0 vérifiés

### P0-01 - Billet valide et revenus sans paiement

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** `backend/transport/serializers.py:1019-1026` force `Booking.status='confirmed'`; `backend/guichet/views.py:1008-1027` valide tout `Booking` confirmé. Le mobile désactive le paiement par défaut tout en ciblant l'API réelle (`react-native-reference/app.config.js:3-11`) et ouvre immédiatement le billet (`PaymentScreen.tsx:146-182`). Ces bookings alimentent les rapports (`backend/transport/platform_admin.py:253-340`).
- **Impact :** transport gratuit, siège occupé, perte financière et chiffre d'affaires fictif.
- **Correction proposée :** création `pending`, aucun billet avant confirmation financière idempotente ; toute simulation doit être isolée d'une API réelle.

### P0-02 - Frais EVEX à 300 au lieu de 500 XOF

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** valeur par défaut 300 dans `backend/transport/models/base.py:71-105`, utilisée par le mobile backend (`reservation_service.py:105-129`) et le guichet (`backend/guichet/views.py:826-852`). Le client mobile recalcule également 300 (`react-native-reference/src/screens/PaymentScreen.tsx:69-76,201-208,301-310`).
- **Impact :** sous-facturation de 200 XOF par billet et duplication d'une règle financière côté client.
- **Correction proposée :** audit de configuration, valeur 500 côté backend dans une fonction unique, snapshots historiques immuables ; le client affiche seulement le montant serveur.

### P0-03 - Remboursement déclaré sans restitution financière

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** `backend/transport/ticketing.py:323-443` passe directement les états à `refunded/rembourse`; l'API admet que la restitution reste à confirmer (`backend/guichet/views.py:1153-1176`). Le dashboard additionne `montant_total`, frais compris (`backend/transport/platform_admin.py:703-710`). Aucun `Refund`/tentative/preuve fournisseur n'existe.
- **Impact :** faux état terminal, remboursement potentiellement non versé, reporting erroné et violation des frais non remboursables.
- **Correction proposée :** `Refund` traçable avec montant transport, états, tentatives idempotentes et preuve ; O1 reste non tranché.

### P0-04 - Une compagnie peut annuler sa suspension et modifier la commission EVEX

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** les mises à jour sont ouvertes à tout authentifié (`backend/transport/views.py:1253-1258`), puis autorisées à l'admin propriétaire (`:1276-1291`). `is_active` et `commission_rate` sont modifiables (`backend/transport/serializers.py:220-237`). La suspension plateforme ne révoque pas les jetons (`backend/transport/platform_admin.py:497-515`).
- **Impact :** contournement d'une suspension et manipulation du partage financier.
- **Correction proposée :** serializers séparés, champs plateforme en lecture seule, contrôle systématique de compagnie active et révocation des sessions.

### P0-05 - Isolation agence et permissions métier non appliquées

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** `IsAgentGuichet` vérifie uniquement l'existence et l'activité de l'agent (`backend/guichet/permissions.py:20-26`); agence et guichet sont facultatifs (`backend/guichet/models.py:8-28`). Tout agent actif peut lister et exécuter `cancel/refund/update` à l'échelle compagnie (`backend/guichet/views.py:1133-1176`, `backend/transport/ticketing.py:230-248,323-443`).
- **Impact :** consultation de PII et opérations financières non autorisées hors périmètre agence/rôle.
- **Correction proposée :** permissions distinctes par opération, rôle, compagnie active, agence et guichet, filtrées dès l'ORM.

### P0-06 - Comptes administrateurs exposés entre compagnies

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** `CompanyViewSet` liste toutes les compagnies pour tout utilisateur authentifié (`backend/transport/views.py:1248-1274`). `CompanySerializer` imbrique `admin_user/admins`, et `UserSerializer` expose identité, e-mail et flags (`backend/transport/serializers.py:158-170,220-237`).
- **Impact :** fuite inter-compagnies et énumération de comptes privilégiés.
- **Correction proposée :** serializer public minimal et queryset de gestion limité au périmètre autorisé.

### P0-07 - Données de transaction accessibles anonymement

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** `/api/payments/status/` est `AllowAny`, sans authentification (`backend/payments/views.py:43-75`), et retourne téléphone, montant, prénom, nom, statut et réponse fournisseur (`backend/payments/serializers.py:45-64`).
- **Impact :** accès non autorisé à des données personnelles/financières et appels fournisseur déclenchables par une référence connue.
- **Correction proposée :** authentification, contrôle de propriété/périmètre et réponse minimale sans PII.

### P0-08 - Noms de passagers publiés dans les avis

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** l'endpoint public compagnie (`backend/transport/partner_views.py:162-175`) renvoie `review.booking.passenger_name` (`:85-105`), affiché intégralement par le mobile (`react-native-reference/src/screens/CompanyDetailsScreen.tsx:599-618`).
- **Impact :** fuite publique de donnée personnelle issue d'une réservation.
- **Correction proposée :** pseudonyme/initiale côté serveur et test anonyme interdisant nom, téléphone et e-mail.

### P0-09 - Authentification PIN brute-forçable et PIN initial prévisible

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** PIN limité à quatre chiffres (`backend/transport/serializers.py:116-119`), endpoints `AllowAny` sans throttle global (`backend/transport/views.py:148-219,272-415`, `backend/togotrans_api/settings.py:208-226`) et PIN initial `1234` pour tout utilisateur créé (`backend/transport/models/user.py:31-39`).
- **Impact :** prise de compte dans un espace de seulement 10 000 valeurs.
- **Correction proposée :** throttling IP+identifiant, verrouillage progressif, journalisation, suppression du PIN par défaut et enrôlement sûr.

### P0-10 - Suppression physique des historiques métier et financiers

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** l'action routeur `hard_delete` supprime bookings, voyages programmés, arrêts, trajets et compagnie (`backend/transport/views.py:1321-1370`), avec cascades possibles sur paiements. Elle exige un superutilisateur et son mot de passe, mais reste contraire à la conservation et aux migrations non destructives.
- **Impact :** perte d'historique financier, commercial et de preuve d'audit.
- **Correction proposée :** retirer ce parcours ; suspension, archivage et anonymisation contrôlée avec relations financières protégées.

### P0-11 - Migration de téléphone irréversible exécutée au démarrage

- **Classement :** `IMPLEMENTED_INCORRECTLY`.
- **Preuve :** `backend/transport/migrations/0006_phone_unique.py:4-33` remplace les téléphones invalides/dupliqués par `NULL`; le reverse est vide (`:67-71`). `backend/start.sh:7-16` exécute migrations et données à chaque démarrage, tandis que `backend/Procfile:1-2` définit aussi une phase release.
- **Impact :** perte irréversible de coordonnées et concurrence de migrations au déploiement.
- **Correction proposée :** ne jamais modifier/supprimer la migration ; étape release unique, sauvegarde vérifiée, audit des données et migration additive de régularisation.

## P1 - fonctions critiques absentes ou incorrectes

| ID | Classement | Preuve principale | Impact | Correction proposée |
|---|---|---|---|---|
| P1-01 Billet/QR | `IMPLEMENTED_INCORRECTLY` | Formats divergents dans `ConfirmationPage.tsx:16-24`, `MyTicketsPage.tsx:287-296`, `TicketScreen.tsx:71-81`; scanner `backend/guichet/views.py:942-1044` non atomique | Billets payés non scannables, QR forgeables, double contrôle | Jeton opaque hashé, contrat unique, transition atomique et contrainte SQL |
| P1-02 Réservation groupée | `NOT_IMPLEMENTED` | `Booking` mono-passager/siège (`backend/transport/models/base.py:232-264`); clients à sélection unique | Aucun groupe ni annulation individuelle | Ajouter `BookingPassenger`, `BookingSeat`, `Ticket` après contrat OpenAPI |
| P1-03 Verrou 5+2 min | `IMPLEMENTED_INCORRECTLY` | expiration appelée depuis `GET /sieges` (`backend/transport/views.py:2293-2301`); aucune extension unique | sièges bloqués ou paiement légitime refusé | purge planifiée et à la tentative, extension tracée après initiation réelle |
| P1-04 Double siège | `IMPLEMENTED_PARTIALLY` / `NON VÉRIFIÉ` | verrous de voyage présents, mais aucune garantie SQL transversale ni test PostgreSQL | course possible entre canaux | allocation canonique, contrainte adaptée aux segments, test concurrent réel |
| P1-05 Voyage/modifications | `IMPLEMENTED_INCORRECTLY` | serializer expose prix/route/arrêts (`backend/transport/serializers.py:314-327,432-455`); pas d'historique | modification après vente sans réponse client | service unique et entités `TripModification/TripCancellation`; O4 bloqué |
| P1-06 Fermeture réservation | `IMPLEMENTED_INCORRECTLY` | seuil d'une heure codé en dur (`backend/transport/views.py:1610-1621,1944-1959`) | écart au défaut 30 min configurable | politique centrale par compagnie et historique |
| P1-07 Annulation/remboursement | `NOT_IMPLEMENTED` | aucune règle 48 h/12 h ni snapshot dans `backend/transport/ticketing.py:323-443` | montants faux, billet utilisé annulable sur flux legacy | service transactionnel et fonction de calcul transport uniquement |
| P1-08 Base cible | `IMPLEMENTED_INCORRECTLY` | SQLite par défaut, CockroachDB au déploiement (`settings.py:125-152`, `render.yaml:10-15`) | garanties différentes de PostgreSQL | PostgreSQL staging/prod, migration planifiée si données existantes |
| P1-09 Outbox/Celery/Redis | `NOT_IMPLEMENTED` | absents de `backend/requirements.txt` et du code | événements/retries non durables | Outbox PostgreSQL, dispatcher Celery, Redis et consommateurs idempotents |
| P1-10 Paiement canonique | `IMPLEMENTED_INCORRECTLY` | `transport.Payment`, `payments.Transaction` et `Reservation` se chevauchent | rapprochement et idempotence fragiles | désigner agrégat canonique et migrer additivement |
| P1-11 Webhooks entrants | `IMPLEMENTED_INCORRECTLY` | HMAC accepte si secret absent (`qos_service.py:165-174`); webhook legacy sans signature (`payments/views.py:78-157`) | rejeu et événement non durable | fail-closed hors sandbox, timestamp, anti-rejeu, événement unique, montant/devise |
| P1-12 Idempotence | `IMPLEMENTED_PARTIALLY` | confirmation verrouillée mais références Qos non uniques (`models/base.py:558-560`) | effets financiers répétés ou ambiguës | tentatives fournisseur, contraintes uniques, hash de payload |
| P1-13 Reversements | `NOT_IMPLEMENTED` / `BLOCKED O1` | ledger local seulement (`reservation_service.py:200-232`), aucun worker/retry | dû compagnie non traité | config désactivée par défaut, worker et historique après décision O1 |
| P1-14 OAuth et webhooks sortants | `NOT_IMPLEMENTED` / `BLOCKED O2` | aucun modèle intégration/OAuth/abonnement/webhook | partenaires impossibles | OAuth Client Credentials, scopes, Outbox/HMAC et retry v2.1; O2 sans défaut actif |
| P1-15 RBAC et sessions | `NOT_IMPLEMENTED` / `IMPLEMENTED_PARTIALLY` | rôle unique calculé (`serializers.py:197-204`), jetons DRF permanents (`views.py:212-227`) | multi-rôles et révocation incomplets | associations multi-rôles, profils, jetons expirables/rotatifs |
| P1-16 Déploiement | `IMPLEMENTED_INCORRECTLY` | erreurs masquées dans `start.sh:19-21` et `Dockerfile:20-21`, double mécanisme migrate | instance servie malgré échec | phase release unique bloquante, readiness/liveness |
| P1-17 Sauvegarde/DR | `NOT_IMPLEMENTED` | aucun WAL, restauration ou bascule suivi | RPO/RTO non démontrés | sauvegarde séparée, WAL, restauration et reprise testées |
| P1-18 Concurrence | `NOT_IMPLEMENTED` | aucun test PostgreSQL des cinq scénarios | risques critiques non reproduits | `TransactionTestCase`/harness PostgreSQL pour les cinq courses |
| P1-19 Mobile | `IMPLEMENTED_INCORRECTLY` | typecheck : sept erreurs dans assistant, splash, ticket et secure storage | build mobile non fiable | aligner imports Expo 57 et corriger types, sans dépendance spéculative |

## P2/P3 - compléments importants

| Domaine | Classement | Preuve / impact | Correction proposée |
|---|---|---|---|
| Notifications | `IMPLEMENTED_PARTIALLY` | modèle interne sans livraison, canal, tentatives, template ou token (`backend/transport/models/base.py:406-436`) | livraisons asynchrones et préférences `DISCREET/FULL/DISABLED` |
| Support | `NOT_IMPLEMENTED` | aucun ticket/message/pièce jointe ; interfaces « à venir » | module support, stockage privé, MIME/taille/antivirus et SLA |
| Avis | `NEEDS_REVIEW` / `NOT_IMPLEMENTED` | avis possible avant voyage réel, aucune modération (`partner_views.py:107-144`, `models/base.py:373-400`) | décider l'éligibilité et ajouter modération sans second modèle |
| Contrat clients | `IMPLEMENTED_PARTIALLY` | chemins manuscrits divergents (`src/services/api.ts:840-850`) | OpenAPI v1 fixé puis tests/génération de contrat |
| Carte de sièges web | `IMPLEMENTED_INCORRECTLY` | le fallback invente les premiers sièges occupés (`BookingPage.tsx:123-145`) | ne pas déduire des numéros depuis un compteur |
| Confidentialité/CGU/cookies | `NOT_IMPLEMENTED` | boutons sans action (`LandingPage.tsx:904-911`) | documents validés, consentement et anonymisation |
| Logs/PII | `IMPLEMENTED_INCORRECTLY` | requêtes/réponses réservation complètes dans les logs (`views.py:1602-1627`) | logs structurés et redaction |
| CI/CD | `NOT_IMPLEMENTED` | aucun pipeline suivi | pipeline bloquant tests/lint/sécurité/build/staging |
| Monitoring | `NOT_IMPLEMENTED` | console seulement (`settings.py:184-200`) | métriques, traces, agrégation et alertes |
| Charge 1 000 utilisateurs | `NOT_IMPLEMENTED` / `NON VÉRIFIÉ` | aucun k6 ni mesure | scénarios et rapport RPS/P95/P99/erreurs/ressources |
| Qualité web | `IMPLEMENTED_INCORRECTLY` | ESLint parcourt `.venv` et trouve aussi des erreurs applicatives | exclusions ciblées puis correction réelle, sans désactiver les règles |
| Dépendances Python | `NEEDS_REVIEW` | Django 5.1.4 vs `requirements-payments.txt` >=5.2 | une source verrouillée ou environnement distinct documenté |
| Auto-push Git | `IMPLEMENTED_INCORRECTLY` | `.husky/post-commit:1-7` pousse automatiquement et masque l'échec | supprimer ou rendre explicitement opt-in |
| Conteneur | `IMPLEMENTED_PARTIALLY` | pas d'utilisateur non-root ni `HEALTHCHECK` | utilisateur dédié et healthcheck |
| Marqueurs de diff UI | `IMPLEMENTED_INCORRECTLY` P3 | `ConfirmationPage.tsx:211-212` affiche `-` et `+` | retirer les marqueurs |

## Éléments correctement ou utilement implémentés

- monolithe Django/DRF avec base commune ;
- vérification du prix billet côté serveur (`backend/transport/views.py:1991-2000`) ;
- confirmation mobile verrouillant réservation et siège et évitant un second crédit (`reservation_service.py:146-232`) ;
- revérification du statut fournisseur sur le nouveau webhook (`backend/transport/views.py:2178-2209`) ;
- unicité physique du modèle `Siege` par voyage/numéro ;
- isolation de plusieurs querysets utilisateur et compagnie, bien qu'incomplète ;
- `DEBUG=False` par défaut, HSTS/cookies sécurisés et absence de clé production tolérée (`settings.py:23-41,289-297`) ;
- tests web existants réussis et build web réussi ;
- protection de grands identifiants contre l'arrondi JavaScript.

## Baseline exécutée

| Commande | Résultat |
|---|---|
| `npm test` | **SUCCÈS** : 7 fichiers, 31 tests réussis |
| `npm run build` | **SUCCÈS** : build en 1 min 22 s ; avertissement chunk principal 1 493 kB |
| `npm run lint` | **ÉCHEC** : 616 problèmes, 515 erreurs, 101 avertissements ; inclut des environnements Python et des erreurs `src` |
| `npm exec tsc -- --noEmit` dans `react-native-reference` | **ÉCHEC** : 7 erreurs TypeScript/imports |
| `manage.py check` | **SUCCÈS** : 0 problème |
| `manage.py makemigrations --check --dry-run` | **SUCCÈS** : aucun changement détecté |
| `manage.py test --noinput` avec SQLite | **ÉCHEC** : 110 tests en 673,626 s, 6 erreurs |

Les six erreurs backend sont : trois modules racine exécutant la base à l'import avant création des tables (`test_seats_api`, `test_seats_simple`, `test_users_api`) et trois tests partenaires entrant en conflit avec l'unicité `(trip, date)` après génération automatique des voyages.

Le premier lancement web avec `--runInBand` a échoué car Vitest ne supporte pas cette option ; il n'a pas été compté. La commande exacte `npm test` a ensuite réussi.

## Non vérifié

- concurrence PostgreSQL : même siège, double paiement, double QR, double annulation, deux workers ;
- migrations sur copie représentative de données ;
- fournisseurs paiement/SMS, reversements et remboursements sandbox ;
- sauvegarde/restauration, RTO 2 h et RPO 5 min ;
- sécurité dynamique (force brute, anti-rejeu, XSS/CSRF) ;
- build mobile ;
- capacité de 1 000 utilisateurs simultanés.

## Arrêt obligatoire

La phase 1 est terminée. Conformément à la mission, aucune correction ni fonctionnalité de phase 2/3 n'a été commencée. Le travail attend la validation du `PLAN_CORRECTION.md` et les décisions/questions applicables.
