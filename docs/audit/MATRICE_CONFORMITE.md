# Matrice de conformité EVEX v2.1

Date : 27/11/2026 (Africa/Lome)

> Cette matrice est la photographie de l'audit initial du 27/11/2026. Elle n'est pas un état de livraison courant; les corrections et preuves postérieures sont consolidées dans `docs/SUIVI.md`.

| Référence | Exigence | Statut | Priorité | Preuve synthétique |
|---|---|---|---|---|
| §3, §4 | Monolithe Django/DRF | `IMPLEMENTED_PARTIALLY` | P2 | Monolithe réel, mais responsabilités concentrées dans `transport` |
| §4 | PostgreSQL source de vérité | `IMPLEMENTED_INCORRECTLY` | P1 | SQLite par défaut, CockroachDB au déploiement |
| §4 | Celery/Redis/tâches planifiées | `NOT_IMPLEMENTED` | P1 | aucune dépendance/processus |
| §5 | Frontières métier | `IMPLEMENTED_INCORRECTLY` | P1 | quatre apps, imports circulaires transport/guichet |
| §6 | Entités conceptuelles | `IMPLEMENTED_PARTIALLY` | P1 | passagers/sièges groupés, Ticket, Refund, intégrations et support absents |
| §6 | Snapshots financiers | `IMPLEMENTED_PARTIALLY` | P1 | snapshots dans `Reservation`, incohérents ailleurs |
| §7.2 addendum | Multi-rôles | `NOT_IMPLEMENTED` | P1 | rôle unique calculé par priorité |
| §7.3 | Profils de permissions | `NOT_IMPLEMENTED` | P0 | agent actif dispose d'actions compagnie étendues |
| §7.4 | Isolation compagnie | `IMPLEMENTED_INCORRECTLY` | P0 | comptes admins exposés à tout authentifié |
| §7.5 | Périmètre agence | `IMPLEMENTED_INCORRECTLY` | P0 | agence/guichet facultatifs, actions non filtrées |
| §8.2-8.3 | Modification voyage contrôlée/historisée | `IMPLEMENTED_INCORRECTLY` | P1 | prix/route/arrêts modifiables, pas de `TripModification` |
| §8.4 | Statuts voyage | `BLOCKED` | P1 | statuts absents ; transitions O4 non validées |
| §8.5 | fermeture 30 min configurable | `IMPLEMENTED_INCORRECTLY` | P1 | une heure codée en dur |
| §9.1 | Réservation groupée | `NOT_IMPLEMENTED` | P1 | modèles et clients mono-passager/siège |
| §9.2 | Verrou 5 minutes | `IMPLEMENTED_PARTIALLY` | P1 | verrou présent, expiration dépend d'un GET |
| §9.3 | Extension unique 2 minutes | `NOT_IMPLEMENTED` | P1 | aucun champ/service |
| §9.5 | Billet après paiement | `IMPLEMENTED_INCORRECTLY` | P0 | `Booking` confirmé sans paiement |
| §9.6 addendum | Paiement tardif | `IMPLEMENTED_PARTIALLY` | P1 | état rapprochement présent, remboursement non réel |
| §9.7 addendum | Double paiement | `BLOCKED` | P1 | non modélisé ; règle O3 non tranchée |
| §9.8-9.11 | Annulation/modification | `IMPLEMENTED_INCORRECTLY` | P1 | pas de snapshots, règles temporelles ni entités dédiées |
| §9.9 addendum | 90/50/0 %, frais 500 non remboursables | `NOT_IMPLEMENTED` | P0 | remboursement direct du total, frais par défaut 300 |
| §10 | Ticket individuel/QR opaque | `NOT_IMPLEMENTED` | P1 | pas de `Ticket`, QR contenant PII/identifiants |
| §10.2 | Contrôle atomique | `IMPLEMENTED_INCORRECTLY` | P1 | vérification puis création sans verrou/contrainte |
| §11.2 | Tentatives fournisseur | `IMPLEMENTED_PARTIALLY` | P1 | pas de modèle de tentative ni unicité fournisseur |
| §11.3 | Webhook entrant sécurisé/durable | `IMPLEMENTED_INCORRECTLY` | P1 | HMAC fail-open, anti-rejeu/stockage durable absents |
| §11.4 | Idempotence globale | `IMPLEMENTED_PARTIALLY` | P1 | confirmation protégée, autres opérations non couvertes |
| §11.5 | Transactional Outbox | `NOT_IMPLEMENTED` | P1 | aucun modèle/dispatcher |
| §12.1 addendum | Frais EVEX 500 XOF | `IMPLEMENTED_INCORRECTLY` | P0 | configuration et client à 300 |
| §12.2 | Tableau de bord fiable | `IMPLEMENTED_INCORRECTLY` | P0 | bookings gratuits et faux remboursements comptés |
| §12.3 | Reversements 5 min/retries | `BLOCKED` / `NOT_IMPLEMENTED` | P1 | ledger local seulement ; O1 ouvert |
| §12.4 | Remboursements avec tentatives | `NOT_IMPLEMENTED` | P0 | statut terminal sans restitution |
| §12.5 | Rapprochement | `IMPLEMENTED_PARTIALLY` | P1 | état seulement, aucun dossier/preuve/résolution |
| §12.6-12.8 | Rapports/clôture/justificatifs | `NOT_IMPLEMENTED` | P1 | agrégations dynamiques/CSV seulement |
| §13.1 | API `/api/v1/` et OpenAPI | `IMPLEMENTED_INCORRECTLY` | P1 | `/api/` non versionnée, clients manuscrits divergents |
| §13.2-13.3 | OAuth systèmes partenaires | `NOT_IMPLEMENTED` | P1 | aucune entité, scope ou credential |
| §13.4-13.6 | Synchronisation sièges/O2 | `BLOCKED` | P1 | mécanisme absent ; O2 non tranché |
| §13.7-13.9 addendum | Webhooks sortants et 5 tentatives | `NOT_IMPLEMENTED` | P1 | aucun abonnement, Outbox, HMAC ou retry |
| §14 | Notifications multicanal | `IMPLEMENTED_PARTIALLY` | P2 | notification interne sans livraison/état/tentative |
| §15 | Support et pièces jointes | `NOT_IMPLEMENTED` | P2 | aucune entité persistante |
| §16.1 | Auth et anti-brute-force | `IMPLEMENTED_INCORRECTLY` | P0 | PIN 4 chiffres, défaut 1234, aucun throttle |
| §16.2 | Autorisation backend | `IMPLEMENTED_INCORRECTLY` | P0 | auto-réactivation/commission et permissions agent |
| §16.3 | Protection API | `IMPLEMENTED_PARTIALLY` | P1 | HSTS/cookies présents ; CSP/throttling incomplets |
| §16.4 | Webhooks | `IMPLEMENTED_PARTIALLY` | P1 | statut fournisseur revérifié, contrôles complets absents |
| §16.5 | Secrets | `IMPLEMENTED_PARTIALLY` | P2 | pas de secret suivi confirmé ; script de tokens/logs à risque |
| §17 | Confidentialité/anonymisation | `IMPLEMENTED_INCORRECTLY` | P0 | noms d'avis et données transaction publiques |
| §17.1-17.3 | Cookies/confidentialité/CGU-CGV | `NOT_IMPLEMENTED` | P2 | boutons sans parcours/documents validés |
| §18 | Environnements séparés | `IMPLEMENTED_INCORRECTLY` | P2 | service unique, build web force production |
| §18.2-18.3 | 1 000 utilisateurs et charge | `NON VÉRIFIÉ` | P2 | aucun k6 ni mesure |
| §18.4-18.5 | Sauvegarde, RTO/RPO | `NOT_IMPLEMENTED` | P1 | aucun WAL/restauration/bascule prouvé |
| §18.6-18.7 | Monitoring/logs | `NOT_IMPLEMENTED` | P2 | console seulement, logs PII |
| §19 | CI/CD bloquante | `NOT_IMPLEMENTED` | P2 | aucun pipeline suivi |
| §19.1-19.2 | Migrations/rollback | `IMPLEMENTED_INCORRECTLY` | P0 | migration téléphone irréversible, migrate au démarrage |
| §20.1-20.2 | Tests unitaires/intégration | `IMPLEMENTED_PARTIALLY` | P2 | suites existantes mais baseline backend en échec |
| §20.3 | Concurrence PostgreSQL | `NOT_IMPLEMENTED` / `NON VÉRIFIÉ` | P1 | aucun des cinq scénarios exécuté |
| Clients web | Parcours de base | `IMPLEMENTED_PARTIALLY` | P1 | tests web passent, QR/annulation/contrats divergent |
| Client mobile | Compilation/typecheck | `IMPLEMENTED_INCORRECTLY` | P1 | 7 erreurs TypeScript/imports |

## Synthèse par statut

- `IMPLEMENTED_CORRECTLY` : quelques contrôles ciblés seulement (prix serveur, certains verrous, HSTS/cookies, tests web).
- `IMPLEMENTED_PARTIALLY` : architecture monolithique, inventaire siège, paiement mobile, notifications, audit, plusieurs contrôles d'accès.
- `IMPLEMENTED_INCORRECTLY` : tous les P0 et plusieurs règles critiques.
- `NOT_IMPLEMENTED` : réservation groupée, Ticket/QR opaque, Outbox, intégrations, support, DR, charge et plusieurs modules de référence.
- `BLOCKED` : O1, O2, O3 et O4 uniquement dans leurs branches.
- `NEEDS_REVIEW` : données historiques, dépendances, éligibilité des avis et infrastructure hors dépôt.
