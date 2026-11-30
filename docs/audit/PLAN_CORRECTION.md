# Plan de correction proposé

Date : 27/11/2026 (Africa/Lome)

Statut : proposition issue de l'audit. **Aucune correction applicative ne doit commencer avant validation utilisateur.**

## Principes d'exécution

- Un lot suit toujours : test reproducteur, correction minimale, tests, revue code, revue sécurité.
- Un seul agent modifie à la fois migrations, settings, URLs racine, dépendances et OpenAPI.
- Les migrations sont additives, précédées d'un audit de données et accompagnées d'une stratégie de retour.
- Le contrat OpenAPI v1 est fixé avant le travail parallèle backend/web/mobile.
- O1 à O4 restent bloquants pour les seules règles concernées.

## Lot 0 - confinement immédiat des P0

Objectif : empêcher perte financière, accès non autorisé, fuite de données et destruction d'historique.

1. Faire échouer fermé le flux `Booking` de développement : création `pending`, aucune confirmation utilisateur, aucun billet contrôlable sans paiement vérifié.
2. Séparer les serializers publics, compagnie et plateforme ; rendre `is_active` et `commission_rate` non modifiables par un administrateur compagnie ; révoquer les sessions lors d'une suspension.
3. Appliquer permissions métier, compagnie active, agence et guichet à toutes les listes/actions de billets ; séparer vente, contrôle, modification, annulation et remboursement.
4. Retirer les comptes administrateurs de l'API publique/authentifiée des compagnies et pseudonymiser les auteurs d'avis publics.
5. Ajouter throttling/verrouillage progressif des connexions PIN, supprimer le PIN initial prévisible et définir un enrôlement sûr.
6. Neutraliser la suppression physique de compagnie au profit de suspension/archivage/anonymisation conservant finance et audit.
7. Corriger le frais EVEX par défaut à 500 XOF après audit des configurations et préserver les snapshots historiques.
8. Ne jamais marquer un remboursement `COMPLETED/remboursé` sans preuve fournisseur ; distinguer demandé, en cours, confirmé et échoué. Les 500 XOF restent non remboursables selon v2.1.
9. Protéger `/api/payments/status/` par propriété/secret opaque et limiter la réponse ; supprimer les PII et réponses fournisseur inutiles.
10. Préserver la migration `0006_phone_unique`, inventorier les pertes éventuelles et préparer une régularisation additive fondée sur sauvegarde/preuve.

Critères : tests d'autorisation négatifs, aucun billet gratuit, aucune PII publique, aucun faux état financier, tests ciblés réussis. Les actions financières restent simulées/sandbox.

Risques : données historiques déjà incohérentes, clients mobiles anciens, sessions existantes, références publiques déjà diffusées.

## Lot 1 - contrat, PostgreSQL et socle d'identité

Dépend de : lot 0.

1. Inventorier les données des trois flux de réservation et deux flux de paiement.
2. Fixer `/api/v1/` et publier un OpenAPI correspondant aux comportements réels puis cibles.
3. Imposer PostgreSQL en intégration/staging/production ; définir clairement la place de SQLite pour les contrôles non transactionnels seulement.
4. Introduire associations multi-rôles, profils de permissions, périmètres compagnie/agence et révocation de jetons.
5. Remplacer les jetons DRF permanents par des jetons expirables, rotatifs et révocables.
6. Unifier la source de dépendances et corriger la portée ESLint pour exclure environnements, builds et dépendances.

Critères : contrat versionné, tests d'isolation inter-compagnie/agence, migrations sur copie de données, rollback documenté, CI reproductible.

## Lot 2 - cœur réservation, billet et paiement

Dépend de : lots 0 et 1 ; O3 pour le seul frais du double paiement ; O4 pour les transitions finales.

1. Ajouter par migration additive `BookingPassenger`, `BookingSeat` et `Ticket`, sans supprimer les historiques existants.
2. Centraliser l'allocation de siège pour les trois canaux avec verrou PostgreSQL et garantie SQL compatible avec les segments.
3. Implémenter verrou 5 minutes, expiration indépendante des GET et extension unique 2 minutes seulement après initiation réelle.
4. Remplacer tous les QR par un jeton opaque aléatoire, hashé côté serveur, et un contrôle atomique unique.
5. Centraliser fermeture à 30 minutes configurable, modifications autorisées, annulation et snapshots financiers.
6. Créer paiement canonique, tentatives fournisseur, événement webhook durable, idempotence et `Refund` traçable.
7. Écrire Outbox dans la transaction métier, puis dispatcher de façon idempotente.

Tests PostgreSQL obligatoires : deux clients sur le même siège, deux paiements, deux contrôles QR, deux annulations et deux workers sur le même événement.

## Lot 3 - finance et intégrations

Dépend de : lot 2 ; O1, O2 et O3 restent explicitement bloquants pour leurs branches.

1. Séparer transport, frais EVEX, frais fournisseur, remboursement et montant dû compagnie par snapshots immuables.
2. Garder les reversements externes désactivés par configuration tant que O1 n'est pas décidé.
3. Ajouter rapprochement, régularisations, clôture mensuelle figée et justificatifs.
4. Ajouter systèmes partenaires OAuth Client Credentials, scopes, environnements, rotation/révocation et isolation.
5. Ajouter webhooks sortants HMAC via Outbox : immédiat, +1 min, +5 min, +30 min, +2 h, puis échec et replay manuel.
6. Représenter O2 par une configuration sans défaut actif et interdire l'activation production.

Critères : idempotence démontrée, montants limites 48 h/12 h, réconciliation, aucun accès réseau dans transaction DB.

## Lot 4 - notifications, support, clients web/mobile

Dépend de : OpenAPI fixé et lots 1 à 3.

1. Conserver `Notification` comme événement métier et ajouter livraisons, canaux, tentatives, fournisseurs, templates, préférences et tokens appareil.
2. Ajouter support, messages, attribution, SLA et stockage privé des pièces jointes avec MIME réel/taille/antivirus.
3. Finaliser la politique d'éligibilité/modération des avis.
4. Aligner web et mobile sur le contrat, supprimer tous modes de simulation dirigés vers une API réelle, normaliser erreurs et QR.
5. Corriger le typecheck mobile et les erreurs lint applicatives sans réécriture globale.
6. Ajouter CGU, CGV, confidentialité et consentement cookies après validation juridique.

Critères : tests composants et contrats, accessibilité de base, erreurs explicites, aucun calcul financier décisif côté client.

## Lot 5 - exploitation et validation globale

Dépend de : lots précédents.

1. CI bloquante : tests, lint, qualité, dépendances, sécurité et build.
2. Celery/Redis, tâches planifiées, logs structurés sans PII/secrets, métriques et alertes.
3. Sauvegardes quotidiennes, archivage WAL pour RPO 5 minutes, restauration et bascule testées pour RTO 2 heures.
4. k6 sur recherche, disponibilité, réservation, paiement, webhooks, billets, QR et statistiques.
5. Migration sur copie de données et répétition des cinq tests de concurrence PostgreSQL.

La cible de 1 000 utilisateurs simultanés ne sera déclarée atteinte qu'avec mesures réelles (débit, latence P95/P99, erreurs, CPU, RAM, connexions et temps SQL).

## Ordre d'agents proposé après validation

| Lot | Développement | QA / revue |
|---|---|---|
| 0 | `dev_socle`, `dev_reservations`, `dev_finance` sur fichiers disjoints | `qa_tests`, `revue_code`, `revue_securite` |
| 1 | `dev_socle`, puis propriétaire unique OpenAPI/config | `qa_tests`, `revue_securite` |
| 2 | `dev_reservations`, `dev_finance` après contrat fixé | `qa_tests`, `revue_code`, `revue_securite` |
| 3 | `dev_finance`, `dev_integrations` | `qa_tests`, `revue_securite` |
| 4 | `dev_integrations`, `dev_web`, `dev_mobile` | `qa_tests`, `revue_code` |
| 5 | `dev_devops` | `qa_tests`, `revue_securite` |
