# EVEX
# DOCUMENT DE RÉFÉRENCE FONCTIONNEL, TECHNIQUE ET ARCHITECTURAL

**Projet :** EVEX — Plateforme de réservation de billets de transport interurbain
**Marché initial :** Togo
**Ambition :** Déploiement régional progressif
**Devise de lancement :** XOF — Franc CFA
**Version :** 2.0 — Spécification détaillée
**Statut :** Référence de conception pour l'audit et le développement
**Public cible :** Développeurs, architectes, agents IA, responsables techniques et équipe EVEX.

---

# PARTIE I — VISION ET PRINCIPES FONDAMENTAUX

## 1. Présentation du projet

EVEX est une plateforme numérique de réservation de billets de transport interurbain.

Elle permet aux voyageurs de :
- Rechercher des voyages disponibles.
- Consulter les informations d'un voyage.
- Choisir leurs sièges.
- Réserver un ou plusieurs billets.
- Payer leur réservation.
- Recevoir leurs billets électroniques.
- Présenter un QR Code pour le contrôle.
- Consulter leurs réservations et leurs voyages.
- Annuler une réservation conformément aux conditions applicables.
- Suivre les modifications importantes de leur voyage.
- Contacter l'assistance EVEX.

Elle permet aux compagnies de transport de :
- Gérer leurs voyages.
- Gérer leurs agences.
- Enregistrer leurs employés.
- Créer les comptes de leurs collaborateurs autorisés.
- Gérer les réservations et les billets selon leurs permissions.
- Contrôler les billets.
- Consulter leurs statistiques.
- Suivre leurs opérations financières.
- Connecter leurs systèmes de gestion existants à EVEX.

L'administration EVEX permet de :
- Gérer les compagnies.
- Vérifier les documents administratifs.
- Approuver ou suspendre une compagnie.
- Gérer les comptes globaux.
- Superviser les réservations.
- Suivre les paiements, remboursements et reversements.
- Consulter les revenus EVEX.
- Gérer les intégrations.
- Gérer le support.
- Superviser la sécurité et l'exploitation.

## 2. Vision technique

EVEX doit être conçu pour commencer avec le marché togolais, sans enfermer son architecture dans les seules contraintes de ce marché.

Objectifs :
- Une plateforme stable et maintenable.
- Une architecture simple à exploiter.
- Une isolation stricte des compagnies.
- Une bonne gestion des opérations financières.
- Une capacité cible de 1 000 utilisateurs simultanés.
- Une évolution possible vers plusieurs pays.
- Une possibilité d'extraction de certains modules en services indépendants si la croissance le justifie.

Il ne faut pas confondre évolutivité et complexité.

EVEX ne doit pas commencer avec une architecture distribuée inutilement complexe. Il doit d'abord disposer d'un cœur métier fiable, cohérent et bien séparé.

## 3. Principes non négociables

1. PostgreSQL constitue la source de vérité des données métier EVEX.
2. Django centralise les règles métier.
3. Le frontend ne décide jamais seul d'une règle financière ou d'une permission.
4. Les données de chaque compagnie sont isolées.
5. Une opération financière ne doit jamais être exécutée deux fois.
6. Un siège ne doit jamais produire deux billets valides.
7. Les événements externes peuvent être reçus plusieurs fois : leur traitement doit être idempotent.
8. Les opérations importantes doivent être historisées.
9. Une erreur ne doit jamais être masquée pour donner l'impression qu'une opération a réussi.
10. Une fonctionnalité déjà correctement développée doit être conservée.
11. Les migrations doivent préserver les données.
12. Aucun agent IA ne doit créer de commit Git : l'utilisateur est seul autorisé à créer les commits.

---

# PARTIE II — ARCHITECTURE GÉNÉRALE

# 4. Architecture retenue : monolithe modulaire Django

## 4.1 Décision

L'architecture de référence pour le cœur EVEX est un **monolithe modulaire Django**, avec PostgreSQL et une API REST commune au frontend Web et à l'application mobile.

Technologies validées :

| Couche | Technologie |
|---|---|
| Frontend Web | React + TypeScript |
| Backend métier | Django |
| API REST | Django REST Framework |
| Base de données | PostgreSQL |
| Application mobile | React Native + Expo |
| Tâches asynchrones | Celery |
| Broker / cache | Redis |
| Tâches planifiées | Cron ou Celery Beat |
| Documentation API | OpenAPI |

Le choix du monolithe modulaire ne signifie pas que tout le code doit être placé dans une seule application Django.

Le projet doit être découpé en applications métier indépendantes dans leurs responsabilités, mais exécutées au sein d'un même backend.

## 4.2 Pourquoi ne pas commencer par des microservices ?

Les microservices impliquent notamment :
- Plusieurs services à déployer.
- Plusieurs configurations.
- Des communications réseau entre services.
- Des mécanismes de découverte et de surveillance.
- Des problèmes de cohérence distribuée.
- Des stratégies de reprise plus complexes.
- Une gestion plus difficile des transactions traversant plusieurs services.

Or EVEX possède des opérations fortement liées :
- Réservation et sièges.
- Réservation et paiement.
- Paiement et émission du billet.
- Annulation et libération du siège.
- Remboursement et comptabilité.
- Modification du voyage et réponse des passagers.

Dans la première version, ces opérations bénéficient d'une base de données commune et de transactions PostgreSQL.

Le monolithe modulaire permet donc :
- De simplifier le développement.
- De réduire les coûts d'infrastructure.
- De limiter les communications réseau inutiles.
- De conserver une logique métier centralisée.
- De tester plus facilement les transactions.
- De déployer le backend comme une unité cohérente.
- De séparer les responsabilités sans multiplier les services.

## 4.3 Pourquoi le monolithe doit être modulaire ?

Un monolithe mal organisé peut devenir difficile à maintenir.

Il faut donc établir des frontières explicites entre les modules.

Chaque module possède :
- Une responsabilité métier précise.
- Ses propres modèles lorsque nécessaire.
- Ses propres services métier.
- Ses propres serializers.
- Ses propres vues et endpoints.
- Ses propres permissions.
- Ses propres tests.

Un module ne doit pas accéder directement aux détails internes d'un autre module lorsque cela peut être évité.

Les interactions doivent passer par des services métier, des fonctions publiques de module ou des événements internes.

## 4.4 Diagramme général d'architecture

```mermaid
flowchart TB
    CLIENT["Voyageurs"]
    COMPANY["Compagnies de transport"]
    ADMIN["Administration EVEX"]

    WEB["Application Web<br/>React + TypeScript"]
    MOBILE["Application mobile<br/>React Native + Expo"]
    DASH["Interfaces de gestion"]

    API["API REST<br/>Django REST Framework"]

    subgraph CORE["BACKEND EVEX — MONOLITHE MODULAIRE DJANGO"]
        ACC["Accounts"]
        COMP["Companies"]
        TRANS["Transport"]
        TRIPS["Trips"]
        BOOK["Bookings"]
        PAY["Payments"]
        TICK["Tickets"]
        NOTIF["Notifications"]
        INTEG["Integrations"]
        FIN["Finance"]
        SUPPORT["Support"]
        AUDIT["Audit"]
        REV["Reviews"]
    end

    DB[("PostgreSQL<br/>Source de vérité")]
    REDIS[("Redis")]
    CELERY["Celery Workers"]
    SCHED["Celery Beat / Cron"]

    PROVIDERS["Fournisseurs de paiement"]
    PARTNERS["Systèmes des compagnies"]
    SMS["Fournisseurs SMS / E-mail / Push"]

    CLIENT --> WEB
    CLIENT --> MOBILE
    COMPANY --> DASH
    ADMIN --> DASH

    WEB --> API
    MOBILE --> API
    DASH --> API

    API --> ACC
    API --> COMP
    API --> TRANS
    API --> TRIPS
    API --> BOOK
    API --> PAY
    API --> TICK
    API --> INTEG
    API --> SUPPORT

    ACC --> DB
    COMP --> DB
    TRANS --> DB
    TRIPS --> DB
    BOOK --> DB
    PAY --> DB
    TICK --> DB
    NOTIF --> DB
    INTEG --> DB
    FIN --> DB
    SUPPORT --> DB
    AUDIT --> DB

    API --> REDIS
    REDIS --> CELERY
    SCHED --> CELERY

    CELERY --> PROVIDERS
    CELERY --> PARTNERS
    CELERY --> SMS
```

Le diagramme représente les responsabilités principales. Il ne signifie pas que chaque module doit posséder son propre serveur ou sa propre base de données.

## 4.5 Organisation en couches

Organisation logique recommandée pour chaque application métier :

```mermaid
flowchart TB
    HTTP["Requête HTTP"]
    VIEW["Views / ViewSets"]
    SERIAL["Serializers"]
    PERM["Permissions"]
    SERVICE["Services métier"]
    MODEL["Models"]
    ORM["Django ORM"]
    DB[("PostgreSQL")]

    HTTP --> VIEW
    VIEW --> SERIAL
    VIEW --> PERM
    VIEW --> SERVICE
    SERVICE --> MODEL
    MODEL --> ORM
    ORM --> DB
```

### Views

Responsabilités :
- Recevoir les requêtes.
- Identifier l'utilisateur.
- Appeler les validations.
- Vérifier les permissions.
- Appeler les services métier.
- Retourner les réponses HTTP.

Une View ne doit pas contenir une longue logique métier.

### Serializers

Responsabilités :
- Valider les données entrantes.
- Vérifier les formats.
- Transformer les données.
- Contrôler les champs exposés.
- Éviter les champs sensibles.

Un Serializer ne doit pas devenir le lieu principal des calculs financiers ou des opérations complexes.

### Services

Responsabilités :
- Appliquer les règles métier.
- Gérer les transitions d'état.
- Coordonner les opérations.
- Définir les frontières transactionnelles.
- Appeler les autres modules via leurs interfaces.
- Déclencher les événements nécessaires.

Les opérations critiques doivent être regroupées dans des services métier clairement identifiés.

### Models

Responsabilités :
- Définir les entités.
- Définir les relations.
- Appliquer les contraintes de données.
- Exprimer les états et propriétés propres aux entités.

Les contraintes importantes doivent également être protégées en base de données, et pas uniquement par le code Python.

### Repositories

Ne pas créer systématiquement une couche Repository.

L'ORM Django suffit dans la majorité des cas.

Une abstraction supplémentaire est acceptable si elle apporte une réelle valeur, notamment pour des requêtes complexes ou une dépendance externe.

## 4.6 Architecture physique et processus d'exécution

Le backend logique peut être déployé en plusieurs processus :

- Processus API Django.
- Workers Celery.
- Processus Celery Beat ou planificateur.
- PostgreSQL.
- Redis.

Ces processus appartiennent au même système EVEX. Leur séparation sert à répartir la charge, pas à transformer le cœur métier en microservices.

```mermaid
flowchart LR
    LB["Load Balancer / Reverse Proxy"]
    API1["Django API 1"]
    API2["Django API 2"]
    WORKER1["Celery Worker 1"]
    WORKER2["Celery Worker 2"]
    BEAT["Celery Beat"]
    REDIS[("Redis")]
    DB[("PostgreSQL")]

    LB --> API1
    LB --> API2
    API1 --> DB
    API2 --> DB
    API1 --> REDIS
    API2 --> REDIS
    REDIS --> WORKER1
    REDIS --> WORKER2
    BEAT --> REDIS
    WORKER1 --> DB
    WORKER2 --> DB
```

Les workers peuvent être dimensionnés indépendamment des processus API.

Les tâches de longue durée ne doivent pas bloquer les requêtes HTTP.

## 4.7 Évolution future

La séparation modulaire doit rendre possible une extraction future de certaines responsabilités.

Exemples :
- Module d'intégrations partenaires.
- Traitement de notifications.
- Traitement financier.
- Analyse et reporting.

Cette extraction n'est pas une obligation de la V1.

Elle ne doit être envisagée que lorsqu'un besoin réel de charge, de disponibilité, de déploiement ou d'isolation la justifie.

**Important :** une architecture Spring Boot dédiée aux intégrations avait été envisagée auparavant. Elle ne constitue pas le choix de base validé pour le cœur de la V1. Le point de départ actuel reste le monolithe modulaire Django. Une éventuelle extraction vers Spring Boot devra faire l'objet d'une décision technique distincte et d'une migration maîtrisée. Le système externe ne doit jamais accéder directement aux tables Django.

---

# PARTIE III — MODULES ET FRONTIÈRES MÉTIER

# 5. Cartographie des modules

## 5.1 Diagramme des modules

```mermaid
flowchart TB
    ACC["accounts"]
    COMP["companies"]
    TRANS["transport"]
    TRIPS["trips"]
    BOOK["bookings"]
    PAY["payments"]
    TICK["tickets"]
    NOTIF["notifications"]
    INTEG["integrations"]
    FIN["finance"]
    SUP["support"]
    AUD["audit"]
    REV["reviews"]

    ACC --> COMP
    COMP --> TRANS
    COMP --> TRIPS
    TRIPS --> BOOK
    BOOK --> PAY
    PAY --> TICK
    BOOK --> TICK

    BOOK --> NOTIF
    PAY --> NOTIF
    TICK --> NOTIF
    TRIPS --> NOTIF

    INTEG --> TRIPS
    INTEG --> BOOK
    INTEG --> PAY
    INTEG --> TICK

    PAY --> FIN
    FIN --> AUD
    BOOK --> AUD
    PAY --> AUD
    COMP --> AUD
    SUP --> AUD
    ACC --> AUD
```

Les flèches représentent des relations fonctionnelles et non une autorisation d'importer librement les modèles de tous les autres modules.

## 5.2 Module accounts

Responsabilités :
- Authentification.
- Gestion des utilisateurs.
- Sessions.
- Jetons.
- Rôles.
- Permissions.
- Désactivation des comptes.
- Révocation des accès.
- Préférences utilisateurs.

Ce module ne doit pas porter la logique des compagnies ou des réservations.

Il fournit l'identité et les permissions des utilisateurs aux autres modules.

## 5.3 Module companies

Responsabilités :
- Fiches compagnies.
- Documents administratifs.
- Validation par EVEX.
- Suspension et réactivation.
- Profil de la compagnie.
- Isolation des données par compagnie.

Il constitue la référence de l'identité des compagnies.

## 5.4 Module transport

Responsabilités :
- Gestion des bus déjà présente.
- Gestion des sièges et configurations de véhicules si elles existent.
- Personnel.
- Affectations.
- Agences.

Ne pas refondre arbitrairement la gestion actuelle des bus.

Ne pas ajouter de rattachement obligatoire bus-agence.

## 5.5 Module trips

Responsabilités :
- Création des voyages.
- Publication.
- Horaires.
- Disponibilités.
- Statuts opérationnels.
- Fermeture et réouverture des réservations.
- Modifications.
- Annulations complètes de départ.

Les voyages sont isolés par compagnie.

## 5.6 Module bookings

Responsabilités :
- Réservations groupées.
- Passagers.
- Sélection des sièges.
- Verrouillage.
- Expiration.
- Confirmation.
- Annulation.
- Gestion des réponses aux modifications de voyage.

Ce module ne doit pas exécuter directement les appels réseau des fournisseurs de paiement.

Il communique avec payments à travers des interfaces métier.

## 5.7 Module payments

Responsabilités :
- Tentatives de paiement.
- Fournisseurs.
- Initialisation des paiements.
- Confirmation.
- Webhooks entrants.
- Vérification des transactions.
- Idempotence.
- État des paiements.

Il ne doit pas confondre paiement du client, frais EVEX et reversement à la compagnie.

## 5.8 Module tickets

Responsabilités :
- Émission des billets individuels.
- QR Codes.
- Jetons.
- Vérification.
- Contrôle.
- Annulation des billets.
- Historique des contrôles.

Le billet n'est émis qu'après confirmation financière valide et confirmation de la réservation.

## 5.9 Module notifications

Responsabilités :
- Templates.
- SMS.
- E-mails.
- Push.
- Préférences.
- Historique.
- Tentatives.
- État de livraison.

Il ne décide pas seul si une notification métier doit être envoyée. Les événements métier et les règles de notification déterminent les envois.

## 5.10 Module integrations

Responsabilités :
- Systèmes externes des compagnies.
- Credentials OAuth.
- Scopes.
- Sandbox.
- Production.
- Abonnements aux événements.
- Webhooks entrants et sortants.
- Synchronisation.
- Journalisation.
- Relance.
- Suspension et révocation.

Il ne doit pas devenir propriétaire des réservations, paiements ou billets EVEX.

Il communique avec les modules métier via leurs interfaces.

## 5.11 Module finance

Responsabilités :
- Revenus EVEX.
- Montants dus aux compagnies.
- Reversements.
- Remboursements et rapprochements financiers.
- Régularisations.
- Rapports.
- Clôtures mensuelles.
- Justificatifs.

Les événements financiers doivent être traçables et ne doivent pas être recalculés arbitrairement à partir de données commerciales modifiées ultérieurement.

## 5.12 Module support

Responsabilités :
- Tickets.
- Catégories.
- Priorités.
- Attribution.
- Messages.
- Pièces jointes.
- Délais de première réponse.
- Historique.
- Clôture.

## 5.13 Module audit

Responsabilités :
- Journaliser les actions sensibles.
- Conserver l'auteur.
- Conserver la date.
- Conserver l'objet concerné.
- Conserver l'état précédent et le nouvel état lorsque pertinent.
- Conserver le motif.
- Rendre les événements consultables par les personnes autorisées.

Le journal d'audit ne doit pas être modifiable librement par les compagnies.

## 5.14 Module reviews

Responsabilités :
- Avis et évaluations si la fonctionnalité est activée.
- Association d'un avis à un voyage ou une expérience éligible.
- Modération.
- Prévention des avis frauduleux.

Ne pas permettre à un utilisateur de créer un avis sans satisfaire les règles d'éligibilité définies par EVEX.

---

# PARTIE IV — DONNÉES ET MODÈLE CONCEPTUEL

# 6. Principes de conception des données

PostgreSQL est la source de vérité.

Les règles métier essentielles doivent être protégées à plusieurs niveaux :
- Validation applicative.
- Services métier.
- Contraintes SQL.
- Transactions.
- Verrouillages adaptés.

Une validation dans le frontend ne suffit jamais.

## 6.1 Modèle conceptuel simplifié

Le diagramme suivant présente les principales relations métier. Il ne remplace pas l'inspection des modèles Django existants.

```mermaid
erDiagram
    COMPANY ||--o{ AGENCY : owns
    COMPANY ||--o{ COMPANY_EMPLOYEE : employs
    COMPANY ||--o{ COMPANY_USER : authorizes
    COMPANY ||--o{ TRIP : operates
    AGENCY ||--o{ COMPANY_EMPLOYEE : assigns

    TRIP ||--o{ BOOKING : receives
    BOOKING ||--o{ BOOKING_SEAT : contains
    BOOKING ||--o{ BOOKING_PASSENGER : contains
    BOOKING ||--o{ PAYMENT : has
    BOOKING_SEAT ||--o| TICKET : generates

    PAYMENT ||--o{ PAYMENT_WEBHOOK_EVENT : receives
    PAYMENT ||--o{ REFUND : may_have

    COMPANY ||--o{ INTEGRATION_SYSTEM : connects
    INTEGRATION_SYSTEM ||--o{ WEBHOOK_SUBSCRIPTION : configures
    INTEGRATION_SYSTEM ||--o{ OUTBOUND_WEBHOOK : receives

    USER ||--o{ SUPPORT_TICKET : creates
    SUPPORT_TICKET ||--o{ SUPPORT_MESSAGE : contains
    SUPPORT_TICKET ||--o{ SUPPORT_ATTACHMENT : contains

    USER ||--o{ AUDIT_EVENT : performs
```

## 6.2 Principales entités

### Company
Identité et état de la compagnie.

### Agency
Agence appartenant à une compagnie.

### CompanyEmployee
Fiche de personnel sans obligation de compte EVEX.

### CompanyUser
Association entre un utilisateur EVEX et une compagnie.

### Trip
Voyage exploité par une compagnie.

### Booking
Réservation groupée.

### BookingPassenger
Personne transportée dans le cadre d'une réservation.

### BookingSeat
Siège réservé pour un passager.

### Payment
Tentative ou transaction de paiement.

### Ticket
Billet individuel avec QR Code.

### Refund
Demande et résultat d'un remboursement.

### TripModification
Modification historisée d'un voyage.

### TripCancellation
Annulation complète d'un départ.

### IntegrationSystem
Système externe appartenant à une compagnie.

### PaymentWebhookEvent
Événement de paiement reçu.

### Notification
Notification métier.

### SupportTicket
Demande d'assistance.

### AuditEvent
Événement d'audit.

## 6.3 Identifiants et références

Les entités importantes doivent posséder des identifiants stables.

Les références visibles par les utilisateurs doivent être uniques et non prédictibles lorsque leur exposition présente un risque.

Les références ne doivent jamais remplacer les contrôles de permission.

## 6.4 Données financières historiques

Un montant financier enregistré dans une opération confirmée ne doit pas changer parce qu'un prix ou un frais de configuration est modifié ultérieurement.

Enregistrer des snapshots lorsque nécessaire :
- Prix transport.
- Frais EVEX.
- Devise.
- Conditions de remboursement.
- Montants réellement payés.
- Montants remboursés.
- Montants dus à la compagnie.

## 6.5 États métier

Chaque entité ayant un cycle de vie doit posséder des états clairement définis.

Les transitions doivent être contrôlées par des services métier.

Ne pas permettre de passer arbitrairement de n'importe quel état à n'importe quel autre.

Exemple :
- Un billet CANCELLED ne doit pas devenir USED.
- Un remboursement COMPLETED ne doit pas être exécuté une deuxième fois.
- Une réservation expirée ne doit pas être confirmée sans vérification des sièges.
- Un paiement déjà confirmé ne doit pas être confirmé une deuxième fois avec un effet financier supplémentaire.

---

# PARTIE V — AUTHENTIFICATION, COMPAGNIES ET AUTORISATIONS

# 7. Gestion des utilisateurs et des rôles

## 7.1 Séparation entre utilisateur et employé

Un employé est une personne enregistrée par la compagnie.

Un utilisateur EVEX est une personne disposant d'un compte permettant d'accéder à la plateforme.

Un employé peut ne pas avoir de compte.

Exemples :
- Chauffeur : fiche employé seulement.
- Convoyeur : fiche employé seulement.
- Mécanicien : fiche employé seulement.
- Agent de guichet : fiche employé et compte.
- Responsable agence : fiche employé et compte.
- Administrateur compagnie : fiche employé et compte.

## 7.2 Rôles

Rôles prévus :
- Administrateur compagnie.
- Responsable agence.
- Agent de guichet.
- Agent de contrôle de billets.

Un utilisateur peut disposer de plusieurs rôles si la conception des comptes le permet. La règle exacte de cumul doit être vérifiée et clarifiée dans l'implémentation avant de la considérer comme une décision métier définitivement validée.

## 7.3 Permissions personnalisées

L'administrateur compagnie peut :
- Créer des profils de permissions.
- Affecter des permissions.
- Retirer des permissions.
- Modifier les profils de ses collaborateurs.

Il ne peut pas attribuer des permissions globales EVEX.

Le backend doit contrôler chaque permission au moment de l'opération.

## 7.4 Isolation multi-compagnie

Toute requête doit être limitée au périmètre de la compagnie de l'utilisateur.

Exemple :

Un agent de la compagnie A ne peut pas :
- Lire les voyages de la compagnie B.
- Modifier ses réservations.
- Télécharger ses exports.
- Consulter ses statistiques.
- Lire ses intégrations.
- Consulter ses documents.

Les contrôles doivent être appliqués dans les requêtes ORM et les services métier, pas uniquement dans l'interface.

## 7.5 Périmètre agence

Un agent de guichet est rattaché à une agence unique.

Il ne peut consulter et gérer que les opérations autorisées de cette agence.

Un responsable peut être affecté à une agence précise. Plusieurs responsables peuvent exister pour la même agence.

---

# PARTIE VI — VOYAGES, RÉSERVATIONS ET BILLETS

# 8. Gestion des voyages

## 8.1 Création et publication

Une compagnie crée un voyage et définit les informations nécessaires à son exploitation.

Le voyage doit être consultable selon les règles de publication et de disponibilité.

Les voyages passés ou complets peuvent être masqués dans les vues d'accueil conformément aux règles d'affichage déjà présentes.

La recherche doit cependant conserver les règles de consultation prévues par EVEX et ne pas masquer arbitrairement les résultats.

## 8.2 Modifications autorisées

Une compagnie peut modifier :
- Heure de départ.
- Heure d'arrivée.

Même après publication et présence de réservations.

Les changements sont historisés.

Les clients concernés sont informés des modifications importantes et peuvent :
- Accepter.
- Demander l'annulation avec remboursement intégral du prix du transport.

## 8.3 Modifications interdites

Après publication :
- Pas de changement d'itinéraire.
- Pas de changement des arrêts intermédiaires.
- Pas de changement du prix du transport.

Le remplacement du bus après réservation n'est pas un cas d'usage retenu.

## 8.4 Statuts opérationnels

| Statut | Signification |
|---|---|
| SCHEDULED | Programmé |
| BOARDING | Embarquement |
| IN_PROGRESS | En cours |
| ARRIVED | Arrivé |
| DELAYED | Retardé |
| CANCELLED | Annulé |

Seuls les utilisateurs EVEX autorisés peuvent modifier les statuts.

Aucun compte chauffeur ou convoyeur n'est requis.

Les simples changements de statut ne génèrent pas de notifications automatiques aux clients.

## 8.5 Fermeture des réservations

La compagnie peut fermer manuellement les réservations avant le départ.

Elle peut également les rouvrir avant le départ.

L'opération est historisée.

Fermeture automatique par défaut : 30 minutes avant le départ.

Le délai peut être configuré par compagnie.

Les billets déjà confirmés restent valides.

# 9. Réservation groupée

## 9.1 Modèle retenu

Une réservation peut contenir plusieurs passagers et plusieurs sièges.

Modèle logique :

```mermaid
flowchart TB
    B["Booking"]
    P1["Passenger 1"]
    P2["Passenger 2"]
    P3["Passenger 3"]
    S1["Seat 1"]
    S2["Seat 2"]
    S3["Seat 3"]
    PAY["Payment"]

    B --> P1
    B --> P2
    B --> P3
    B --> S1
    B --> S2
    B --> S3
    B --> PAY
```

Chaque passager peut ne pas posséder de compte EVEX.

Le paiement est intégral : aucun paiement partiel.

Le téléphone du réservataire est obligatoire.

Le téléphone des passagers est facultatif et peut être partagé.

## 9.2 Verrouillage des sièges

Durée : 5 minutes.

Objectifs :
- Empêcher deux réservations EVEX concurrentes du même siège.
- Empêcher une vente externe concurrente lorsqu'une intégration permet le verrouillage.
- Libérer les sièges en cas d'échec ou d'expiration.

Le verrouillage doit posséder :
- Un identifiant unique.
- Une date de création.
- Une date d'expiration.
- Un état.
- Une référence à la réservation ou à l'opération concernée.

## 9.3 Extension du verrouillage

Lorsque le paiement a réellement été initié avant expiration, une extension contrôlée de 2 minutes est possible une seule fois.

Elle ne doit pas être déclenchée simplement parce que l'utilisateur a ouvert une page de paiement.

## 9.4 Flux de réservation

```mermaid
sequenceDiagram
    actor Client
    participant Web as Frontend
    participant API as Django API
    participant Booking as Booking Service
    participant DB as PostgreSQL
    participant Payment as Payment Provider

    Client->>Web: Choisir voyage et sièges
    Web->>API: Demande de réservation
    API->>Booking: Valider la demande
    Booking->>DB: Vérifier disponibilité et verrouiller
    DB-->>Booking: Verrouillage confirmé
    Booking-->>API: Réservation temporaire
    API-->>Web: Référence et expiration
    Client->>Web: Choisir fournisseur
    Web->>API: Initialiser paiement
    API->>Payment: Demande de paiement
    Payment-->>API: Réponse d'initialisation
    API-->>Web: Instructions de paiement
```

Le schéma ne signifie pas que la transaction PostgreSQL reste ouverte pendant l'appel fournisseur. Le verrouillage est enregistré puis la transaction est terminée avant l'appel externe.

## 9.5 Paiement confirmé

```mermaid
sequenceDiagram
    participant Provider as Fournisseur
    participant API as Webhook API
    participant DB as PostgreSQL
    participant Worker as Celery Worker
    participant Booking as Booking Service
    participant Ticket as Ticket Service

    Provider->>API: Webhook paiement
    API->>DB: Vérifier et enregistrer l'événement
    API-->>Provider: Accusé de réception
    DB-->>Worker: Événement à traiter
    Worker->>DB: Vérifier idempotence
    Worker->>Booking: Confirmer réservation
    Booking->>DB: Vérifier sièges et état
    Booking->>DB: Confirmer réservation
    Worker->>Ticket: Émettre billets
    Ticket->>DB: Créer billets individuels
    Worker->>DB: Enregistrer événements Outbox
```

## 9.6 Paiement tardif

Si un paiement est confirmé après expiration du verrouillage :
1. Vérifier l'état réel du paiement.
2. Vérifier la disponibilité de tous les sièges.
3. Réactiver si tous les sièges sont encore disponibles.
4. Sinon déclencher un remboursement intégral.

Ne jamais émettre des billets pour des sièges qui ne sont plus disponibles.

## 9.7 Paiements multiples

La première confirmation valide conserve la réservation.

Tout paiement supplémentaire confirmé pour cette réservation :
- Ne génère pas de nouveaux billets.
- Est identifié comme paiement excédentaire.
- Déclenche un remboursement intégral.

## 9.8 Annulations

Annulation individuelle ou totale.

Lorsqu'une annulation est validée :
- Le billet concerné est annulé.
- Le siège est libéré immédiatement.
- Le remboursement est géré séparément.
- Un échec de remboursement ne réactive pas le billet.

## 9.9 Remboursement

Calcul sur le prix du transport uniquement.

| Moment de l'annulation | Remboursement |
|---|---:|
| Strictement plus de 48 heures avant départ | 90 % |
| Plus de 12 heures et jusqu'à 48 heures | 50 % |
| 12 heures ou moins | 0 % |
| Annulation par la compagnie | 100 % |

Les frais EVEX ne sont pas inclus dans le remboursement prévu par cette politique.

Les conditions applicables sont enregistrées au moment de l'achat.

Le remboursement est adressé au payeur initial.

## 9.10 Annulation complète d'un départ

Entité métier : TripCancellation.

Elle permet d'identifier l'annulation globale d'un voyage et de traiter les billets concernés.

## 9.11 Modification d'un voyage

Entité métier : TripModification.

Réponses :
- PENDING.
- ACCEPTED.
- REFUND_REQUESTED.

Une demande de remboursement après modification du voyage entraîne le remboursement intégral du prix du transport selon la règle validée.

# 10. Billets et QR Codes

Chaque passager/siège produit un billet individuel.

Statuts :
- VALID.
- USED.
- CANCELLED.

Le QR Code contient un jeton aléatoire non prédictible.

Stocker le hash du jeton lorsque cela est possible.

Ne pas inclure de données personnelles directement dans le QR Code.

## 10.1 Contrôle en ligne

La vérification s'effectue par l'API EVEX.

Le fonctionnement hors ligne n'est pas retenu pour la V1.

## 10.2 Contrôle atomique

Un billet valide ne peut être utilisé qu'une seule fois.

Le passage de VALID à USED doit être atomique.

Deux contrôleurs ne doivent pas pouvoir valider simultanément le même billet.

Chaque contrôle est historisé.

---

# PARTIE VII — PAIEMENTS ET FINANCE

# 11. Architecture des paiements

## 11.1 Séparation des responsabilités

Il faut distinguer :

1. Paiement du voyageur.
2. Revenu du transport revenant à la compagnie.
3. Frais de service EVEX.
4. Reversement à la compagnie.
5. Remboursement au voyageur.
6. Frais facturés par le fournisseur de paiement.

Ces éléments ne doivent pas être confondus dans un seul champ montant.

## 11.2 Fournisseurs de paiement

Le client choisit le fournisseur.

Un fournisseur indisponible apparaît désactivé.

Un message explicatif est affiché en cas de sélection.

Après échec, le client peut choisir un autre fournisseur sans recommencer la réservation.

Une seule tentative active à la fois.

Avant une nouvelle tentative en cas d'incertitude, vérifier le statut auprès du fournisseur.

## 11.3 Webhooks entrants

Sécurité :
- HMAC lorsque disponible.
- Vérification API fournisseur lorsque nécessaire.
- Vérification timestamp.
- Anti-rejeu.
- Vérification référence.
- Vérification montant.
- Vérification devise.
- Vérification fournisseur.
- Vérification réservation.

Les événements doivent être enregistrés durablement avant de répondre comme s'ils avaient été pris en charge.

Si PostgreSQL est indisponible et qu'aucune réception durable n'est possible, ne pas retourner un accusé de réception mensonger.

## 11.4 Idempotence

Une clé d'idempotence identifie une opération unique.

Si la même clé est reçue avec le même contenu, le système retourne le résultat déjà enregistré.

Si la même clé est réutilisée avec un contenu différent, l'opération est rejetée.

Ajouter des contraintes d'unicité en base.

L'idempotence doit couvrir :
- Initialisation.
- Confirmation.
- Webhooks.
- Émission de billets.
- Remboursement.
- Reversement.
- Synchronisation externe.

## 11.5 Transactional Outbox

Les événements critiques doivent être écrits dans la même transaction que l'opération métier.

Exemple :
- Paiement confirmé.
- Réservation confirmée.
- Billet émis.
- Remboursement confirmé.

Le dispatcher transmet ensuite l'événement aux consommateurs.

Les consommateurs doivent être idempotents.

```mermaid
flowchart LR
    SERVICE["Service métier"]
    DB[("PostgreSQL")]
    OUTBOX["Outbox"]
    DISPATCH["Dispatcher"]
    REDIS[("Redis")]
    WORKER["Celery Worker"]
    EXTERNAL["Service externe"]

    SERVICE --> DB
    SERVICE --> OUTBOX
    OUTBOX --> DB
    DB --> DISPATCH
    DISPATCH --> REDIS
    REDIS --> WORKER
    WORKER --> EXTERNAL
```

Redis n'est pas la source de vérité de l'événement. L'événement reste enregistré en PostgreSQL jusqu'à traitement.

# 12. Finance EVEX

## 12.1 Revenus EVEX

Le revenu EVEX est calculé à partir des frais de service générés par les billets.

Frais de service de référence : 500 XOF par billet.

Les frais API des fournisseurs ne sont pas déduits du calcul de revenu EVEX demandé.

Les rapports distinguent :
- Chiffre d'affaires transport.
- Frais EVEX.
- Remboursements.
- Reversements.
- Montants nets.

## 12.2 Tableau de bord global

L'administrateur EVEX peut consulter :
- Revenus par compagnie.
- Revenus par agence.
- Revenus par période.
- Revenus totaux.
- Remboursements.
- Paiements échoués.
- Paiements en attente.

## 12.3 Reversements

Dès confirmation d'un paiement de billet, le montant dû à la compagnie devient éligible au reversement.

Le traitement des reversements est effectué par tâches planifiées toutes les 5 minutes.

L'objectif est de réduire les appels API inutiles.

Les opérations ne doivent pas être répétées si leur état est incertain.

### Politique de retry

- Trois tentatives maximum.
- Une tentative toutes les 5 minutes.
- Après trois échecs : statut FAILED.
- Notification automatique à l'administrateur EVEX.
- Montant toujours enregistré comme dû.
- Historique conservé.
- Relance manuelle possible.

Avant toute relance après un timeout ou une réponse ambiguë, vérifier le statut réel chez le fournisseur.

## 12.4 Remboursements

Remboursements normaux : automatiques.

Cas particuliers : validation manuelle selon les règles EVEX.

Trois tentatives espacées de 5 minutes.

Après trois échecs :
- Statut FAILED.
- Notification à l'administrateur.
- Montant dû conservé.
- Historique conservé.
- Relance manuelle possible.

## 12.5 Rapprochement

Comparer les transactions EVEX aux informations des fournisseurs.

Détecter :
- Paiements manquants.
- Paiements en double.
- Différences de montant.
- Transactions en attente.
- Remboursements non confirmés.
- Reversements non confirmés.

L'administrateur peut consulter et résoudre les écarts.

## 12.6 Rapports mensuels

Génération automatique d'un rapport mensuel par compagnie.

Contenu :
- Nombre de billets.
- Chiffre d'affaires transport.
- Frais EVEX.
- Montants reversés.
- Remboursements.
- Solde restant dû.

Exports PDF et Excel.

## 12.7 Clôture mensuelle

À la fin du mois :
- Rapport final.
- Archivage.
- Version figée.
- Consultation ultérieure.
- Export.

Les corrections postérieures sont enregistrées en régularisations séparées.

Un rapport clôturé ne doit pas être réécrit.

## 12.8 Documents financiers

Générer :
- Relevés de reversements.
- Justificatifs de reversements.

Conserver les références, dates, montants, fournisseur et états.

## 12.9 Audit financier

Tracer :
- Reversements.
- Remboursements.
- Régularisations.
- Validations.
- Relances.

Informations :
- Auteur ou système.
- Date et heure.
- Référence.
- Ancien état.
- Nouvel état.
- Motif.
- Résultat.

Les permissions existantes s'appliquent aux actions sensibles.

---

# PARTIE VIII — INTÉGRATIONS PARTENAIRES

# 13. Objectif du module

Certaines compagnies possèdent déjà des systèmes de gestion, applications mobiles ou logiciels de réservation.

EVEX doit permettre à ces systèmes de communiquer avec la plateforme sans imposer une migration immédiate vers les outils EVEX.

Le module integrations assure cette communication.

## 13.1 Versionnement API

API communes au départ :

`/api/v1/`

Permissions publiques et partenaires distinctes.

Ajouts compatibles dans la version existante.

Changement incompatible : nouvelle version.

Période de transition avant retrait d'une version.

Documentation OpenAPI.

## 13.2 OAuth 2.0

Utiliser OAuth 2.0 Client Credentials pour les systèmes partenaires.

Chaque système possède :
- client_id.
- client_secret.
- Access tokens.
- Scopes.
- Statut.
- Environnement.

Exemples de scopes :
- bookings:read
- tickets:verify
- trips:read
- trips:write
- payments:read

Les secrets sont protégés, rotatifs et révocables.

## 13.3 Plusieurs systèmes par compagnie

Une compagnie peut connecter plusieurs systèmes.

Chaque système dispose de permissions propres.

Un système peut être suspendu sans suspendre les autres.

L'isolation des compagnies s'applique aux intégrations.

## 13.4 Synchronisation des sièges

Architecture hybride :
- Webhooks temps réel lorsque disponibles.
- API de consultation.
- Synchronisation périodique de contrôle.

Les ventes externes sont communiquées à EVEX.

Les réservations EVEX sont communiquées aux systèmes compagnies.

Le verrouillage doit être propagé dans les deux sens lorsque le système le permet.

Durée du verrouillage : 5 minutes.

Identifiant unique et expiration synchronisée.

Si paiement échoue ou expire, libérer le siège.

## 13.5 Conflits de réservation

La première opération valide conserve le siège.

L'autre opération est rejetée ou signalée en conflit.

Aucun double billet ne doit être créé.

Ne jamais maintenir une transaction PostgreSQL ouverte pendant une attente réseau.

## 13.6 Système externe indisponible

Décision non tranchée :

A. Refuser la réservation tant que la disponibilité externe n'est pas vérifiée.

B. Utiliser la dernière disponibilité connue avec risque de double réservation.

L'agent doit concevoir les mécanismes permettant de gérer cette situation, mais ne doit pas choisir silencieusement la politique métier.

## 13.7 Webhooks sortants

Événements EVEX vers les systèmes compagnies.

Sécurité :
- HTTPS.
- Signature HMAC.
- event_id unique.
- Timestamp.
- Anti-rejeu.
- Idempotence.
- Retries.
- Logs.
- Replay manuel.
- Isolation compagnie.

Ne transmettre que les champs nécessaires.

Aucune donnée bancaire ou aucun secret de paiement.

## 13.8 Événements

Liste contrôlée par EVEX :
- booking.created
- booking.confirmed
- booking.cancelled
- payment.succeeded
- ticket.issued
- ticket.cancelled
- trip.modified
- trip.cancelled
- refund.completed

Les compagnies peuvent sélectionner les événements auxquels chaque système s'abonne.

Plusieurs systèmes peuvent recevoir le même événement.

Les compagnies ne créent pas leurs propres types d'événements.

## 13.9 Retry des webhooks sortants

Cinq tentatives progressives.

Conserver :
- Date.
- État.
- Réponse.
- Erreur.
- Tentative.
- Prochaine tentative.
- Historique des relances.

## 13.10 Environnements

Deux environnements :
- Sandbox.
- Production.

Séparer :
- Clés.
- Secrets.
- Endpoints.
- Abonnements.
- Journaux.
- Données.

Une intégration doit être testée et validée par EVEX avant activation en production.

Statuts :
- DRAFT.
- TESTING.
- PENDING_APPROVAL.
- APPROVED.
- ACTIVE.
- REJECTED.
- SUSPENDED.
- REVOKED.

---

# PARTIE IX — NOTIFICATIONS

# 14. Architecture

Canaux :
- SMS.
- E-mail.
- Push.

Entités logiques :
- Notification.
- NotificationDelivery.
- NotificationTemplate.
- DeviceToken.
- NotificationPreference.

Les envois sont asynchrones.

L'historique doit permettre de distinguer :
- Création.
- Envoi.
- Acceptation par fournisseur.
- Livraison.
- Échec.

SENT signifie accepté par le fournisseur.

DELIVERED signifie effectivement livré lorsque cette information est disponible.

## 14.1 Destinataires

Selon l'événement :
- Réservataire.
- Passager.
- Payeur initial.

Éviter les doublons lorsque plusieurs passagers partagent un même numéro.

## 14.2 Retry

Délais progressifs :
- 1 minute.
- 5 minutes.
- 15 minutes.
- 30 minutes.

Maximum 5 tentatives.

## 14.3 Push

Préférences :
- DISCREET.
- FULL.
- DISABLED.

Preview discrète par défaut.

Ne jamais inclure le jeton secret du QR Code dans une notification.

## 14.4 Événements sans notification

Les changements simples de statut opérationnel ne déclenchent pas de notification.

Les notifications liées à réservation, paiement, billet, annulation et modification importante restent prévues.

---

# PARTIE X — SUPPORT ET ASSISTANCE

# 15. Système de tickets

Le support est accessible aux clients et aux compagnies.

Catégories :
- Réservation.
- Billet.
- Paiement.
- Annulation.
- Remboursement.
- Problème technique.
- Compte.
- Intégration API.
- Autre.

Chaque ticket comprend :
- Référence unique.
- Catégorie.
- Description.
- Pièces jointes.
- Priorité.
- Statut.
- Agent responsable.
- Historique des échanges.

## 15.1 Statuts

- OPEN.
- IN_PROGRESS.
- WAITING.
- RESOLVED.
- CLOSED.

## 15.2 Priorités

- LOW.
- NORMAL.
- HIGH.
- CRITICAL.

## 15.3 Attribution

L'administrateur EVEX attribue manuellement les tickets.

Il peut réattribuer un ticket.

Les changements d'attribution sont historisés.

## 15.4 Horaires

Support disponible 24 heures sur 24 et 7 jours sur 7.

## 15.5 Délais de première réponse

| Priorité | Délai |
|---|---:|
| CRITICAL | 15 minutes |
| HIGH | 1 heure |
| NORMAL | 24 heures |
| LOW | 48 heures |

Les délais sont des objectifs de première réponse et non de résolution.

## 15.6 Notifications

Le demandeur reçoit une notification uniquement lorsqu'un agent répond.

Pas de notification automatique pour :
- Création.
- Attribution.
- Changement de statut.
- Résolution.
- Fermeture.

## 15.7 Pièces jointes

Autoriser :
- Images.
- Captures d'écran.
- PDF.
- Autres formats autorisés.

Contrôles :
- Taille.
- Type MIME réel.
- Extension.
- Antivirus.
- Accès protégé.
- Stockage sécurisé.

## 15.8 Clôture

L'agent peut clôturer le ticket.

L'administrateur peut intervenir.

La réouverture automatique n'est pas une règle métier validée : ne pas l'imposer sans besoin constaté.

---

# PARTIE XI — SÉCURITÉ

# 16. Principes

La sécurité doit être appliquée à toutes les couches.

## 16.1 Authentification

- Vérification des identifiants.
- Gestion sûre des sessions.
- Durées de vie maîtrisées des jetons.
- Révocation.
- Désactivation des comptes.
- Protection contre la force brute.

## 16.2 Autorisation

RBAC avec permissions précises.

Isolation compagnie et agence.

Contrôles côté backend.

Aucune confiance dans les seuls contrôles frontend.

## 16.3 Protection API

Prévoir :
- HTTPS.
- Rate Limiting.
- Validation stricte.
- Protection contre injection SQL.
- Protection XSS.
- Protection CSRF lorsque applicable.
- CORS restrictif.
- CSP.
- Gestion des erreurs.
- Journalisation.
- Protection contre les abus.

CORS n'est pas un mécanisme d'authentification et ne protège pas contre les faux webhooks.

## 16.4 Webhooks

Vérifier :
- Signature.
- Horodatage.
- Rejeu.
- Source lorsque cela est pertinent.
- Référence.
- Montant.
- Devise.
- Idempotence.

Ne jamais accepter un paiement sur la seule base d'un JSON reçu sans vérification.

## 16.5 Secrets

Aucun secret dans le dépôt.

Séparer les secrets par environnement.

Protéger :
- Clés fournisseurs.
- Secrets OAuth.
- Clés HMAC.
- Credentials PostgreSQL.
- Credentials Redis.

Rotation et révocation.

Ne jamais exposer les secrets dans les logs.

## 16.6 Tests de sécurité

Tester :
- Force brute.
- Injection SQL.
- XSS.
- CSRF.
- Fuite inter-compagnie.
- Accès non autorisés.
- Faux webhooks.
- Rejeu.
- Double réservation.
- Double paiement.
- Accès aux pièces jointes.
- Manipulation des montants.

Les vulnérabilités critiques doivent être corrigées avant production.

---

# PARTIE XII — DONNÉES PERSONNELLES ET DOCUMENTS JURIDIQUES

# 17. Conservation et confidentialité

Les historiques sont conservés indéfiniment selon la décision métier retenue.

Cette règle ne dispense pas EVEX de respecter les obligations légales applicables.

Lorsqu'une suppression de compte est autorisée :
- Anonymiser ou supprimer les données personnelles identifiantes lorsque cela est permis.
- Conserver les éléments financiers et historiques nécessaires.
- Conserver les statistiques anonymisées.
- Journaliser l'opération.

## 17.1 Cookies

Prévoir :
- Cookies essentiels.
- Cookies statistiques.
- Cookies publicitaires et de suivi.

Fonctions :
- Tout accepter.
- Tout refuser.
- Personnaliser.
- Modifier ultérieurement.

Les cookies non essentiels ne sont activés qu'après consentement.

## 17.2 Politique de confidentialité

Accessible depuis le site et l'application.

Expliquer :
- Données collectées.
- Finalités.
- Conservation.
- Partage.
- Sécurité.
- Droits.
- Contact.

## 17.3 CGU et CGV

Deux documents distincts.

CGU :
- Utilisation.
- Comptes.
- Obligations.
- Responsabilités.
- Comportements interdits.

CGV :
- Réservation.
- Paiement.
- Frais EVEX.
- Annulation.
- Remboursement.
- Modification du voyage.

Les documents sont accessibles avant la réservation et acceptés selon les modalités applicables.

Les textes définitifs doivent faire l'objet d'une validation juridique adaptée au pays de commercialisation.

---

# PARTIE XIII — INFRASTRUCTURE ET EXPLOITATION

# 18. Environnements

Trois environnements :
- Development.
- Staging.
- Production.

Séparation des bases, secrets, clés et configurations.

Aucune transaction réelle de production dans les environnements de test.

## 18.1 Déploiement

Déployer :
- API Django.
- Workers Celery.
- Celery Beat ou planificateur.
- PostgreSQL.
- Redis.
- Frontend Web.
- Application mobile selon son cycle de publication.

## 18.2 Capacité cible

Objectif : 1 000 utilisateurs simultanés.

Ne pas prétendre qu'une configuration fixe garantit cette capacité.

Elle doit être vérifiée par des tests de charge.

Le dimensionnement doit prendre en compte :
- Nombre de requêtes par seconde.
- Temps de réponse.
- Requêtes SQL.
- Verrouillages.
- Nombre de connexions PostgreSQL.
- Tâches Celery.
- Temps d'appel fournisseurs.
- Taille des réponses.
- Cache.

## 18.3 Tests de charge

Utiliser un outil de test de charge adapté, par exemple k6.

Scénarios :
- Recherche de voyages.
- Consultation des disponibilités.
- Réservation.
- Verrouillage concurrent des sièges.
- Initialisation paiement.
- Réception de webhooks.
- Consultation de billets.
- Vérification QR.
- Consultation des statistiques.

Mesurer :
- Latence moyenne.
- P95.
- P99.
- Erreurs.
- Débit.
- CPU.
- RAM.
- Connexions DB.
- Temps des requêtes SQL.

## 18.4 Sauvegardes

Sauvegarde automatique quotidienne de la base de données.

Stockage séparé du serveur principal.

Les sauvegardes doivent être :
- Protégées.
- Vérifiées.
- Historisées.
- Restaurables.

Politique :
- Sauvegardes quotidiennes : 30 jours.
- Sauvegardes mensuelles : conservation à plus long terme.

## 18.5 Disaster Recovery

Objectifs validés :
- RTO : 2 heures.
- RPO : 5 minutes.

RTO : durée maximale visée pour rétablir le service.

RPO : quantité maximale de données qu'on accepte de perdre, exprimée en durée.

Prévoir :
- Sauvegardes PostgreSQL.
- Archivage continu WAL.
- Infrastructure de secours.
- Procédure de basculement.
- Surveillance.
- Tests de restauration.
- Tests de reprise.

Ces objectifs doivent être démontrés par des tests. Une simple sauvegarde quotidienne ne suffit pas à garantir un RPO de 5 minutes.

## 18.6 Monitoring

Surveiller :
- Site.
- API.
- PostgreSQL.
- Redis.
- Celery.
- Tâches planifiées.
- CPU.
- RAM.
- Disque.
- Erreurs.
- Latence.
- Services externes.

## 18.7 Logs

Logs centralisés :
- Django.
- Celery.
- PostgreSQL.
- Paiements.
- Intégrations.
- Frontend lorsque pertinent.

Informations utiles :
- Date.
- Niveau.
- Module.
- Référence de requête.
- Référence métier.
- Erreur.
- Contexte non sensible.

Ne jamais enregistrer les mots de passe, secrets ou jetons sensibles.

---

# PARTIE XIV — CI/CD ET QUALITÉ

# 19. Pipeline

À chaque modification :
1. Tests.
2. Lint.
3. Analyse de qualité.
4. Analyse des dépendances.
5. Analyse de sécurité.
6. Build.
7. Déploiement staging.
8. Validation.
9. Production.

Un contrôle bloquant en échec empêche la progression.

## 19.1 Migrations

Avant toute migration :
- Examiner les données.
- Examiner les contraintes.
- Identifier les dépendances.
- Prévoir une stratégie de retour.

Ne jamais supprimer les migrations existantes pour simplifier le projet.

Ne jamais réinitialiser une base de production.

Toute migration destructive doit faire l'objet d'une stratégie de préservation des données.

## 19.2 Rollback

Un rollback du code ne doit pas annuler les paiements déjà effectués.

Les migrations doivent être conçues pour rester compatibles avec la stratégie de déploiement et de retour arrière.

## 19.3 Git

Règle absolue :
- Aucun agent IA ne crée de commit.
- Aucun commit automatique.
- Aucun amend.
- Aucun rebase visant à réécrire des commits.
- Aucun push distant sans demande explicite.

L'utilisateur est le seul à créer les commits.

---

# PARTIE XV — PLAN DE TESTS ET ACCEPTATION

# 20. Tests obligatoires

## 20.1 Tests unitaires

Tester chaque service métier :
- Calcul des montants.
- Transitions de statuts.
- Règles de remboursement.
- Permissions.
- Expiration.
- Idempotence.

## 20.2 Tests d'intégration

Tester :
- Django/PostgreSQL.
- Django/Redis.
- Django/Celery.
- Paiements.
- Notifications.
- Webhooks.
- Systèmes partenaires.

## 20.3 Tests de concurrence

Tester :
- Deux clients sur le même siège.
- Deux paiements simultanés.
- Deux contrôles du même QR Code.
- Deux annulations simultanées.
- Deux workers traitant le même événement.

## 20.4 Tests de non-régression

Vérifier que les fonctionnalités existantes continuent de fonctionner après chaque modification.

## 20.5 Critères d'acceptation

Une fonctionnalité est terminée uniquement si :
- Son comportement est conforme.
- Ses permissions sont correctes.
- Les erreurs sont gérées.
- Les tests sont exécutés.
- Les données sont cohérentes.
- La documentation est à jour.
- Aucun défaut critique connu ne reste non traité.

---

# PARTIE XVI — POINTS EN ATTENTE ET LIMITES DE DÉCISION

# 21. Décisions non tranchées

## 21.1 Indisponibilité du système partenaire

Deux options restent ouvertes :

A. Refuser la réservation si la disponibilité externe ne peut pas être vérifiée.

B. Utiliser la dernière disponibilité connue, avec un risque de conflit.

L'agent doit présenter les conséquences et ne pas activer arbitrairement l'une des deux.

## 21.2 Cumul des rôles

Le RBAC et la personnalisation des permissions sont validés.

La règle exacte du cumul de plusieurs rôles sur un compte doit être vérifiée avant de devenir une contrainte définitive.

## 21.3 Capacité réelle de l'infrastructure

La cible de 1 000 utilisateurs simultanés est un objectif de performance.

Elle doit être validée par des tests et un dimensionnement réel.

## 21.4 Contraintes juridiques

La conservation indéfinie des historiques doit être conciliée avec les obligations applicables de protection des données.

Les CGU, CGV et la politique de confidentialité doivent être juridiquement validées avant leur mise en production.

---

# PARTIE XVII — DIRECTIVES DE DÉVELOPPEMENT

# 22. Méthode de développement

L'agent IA doit procéder en plusieurs étapes :

1. Audit intégral du dépôt.
2. Matrice de conformité.
3. Identification des problèmes.
4. Plan de correction.
5. Corrections fondamentales.
6. Développement des fonctionnalités absentes.
7. Tests.
8. Documentation.
9. Rapport final.

Ne pas commencer par une réécriture globale.

Ne pas créer de doublons de modèles, d'endpoints ou de services.

Ne pas supposer que les anciennes fonctionnalités sont correctes simplement parce qu'elles existent.

Ne pas supposer qu'elles sont incorrectes simplement parce que leur code est ancien.

Examiner les comportements réels.

## 22.1 Classification

Chaque fonctionnalité doit être classée :

- IMPLEMENTED_CORRECTLY.
- IMPLEMENTED_PARTIALLY.
- IMPLEMENTED_INCORRECTLY.
- NOT_IMPLEMENTED.
- BLOCKED.
- NEEDS_REVIEW.

## 22.2 Priorisation

Priorité P0 :
- Fuites de données.
- Accès non autorisés.
- Double paiement.
- Double réservation.
- Perte financière.
- Corruption des données.

Priorité P1 :
- Réservation.
- Paiement.
- Billets.
- Remboursements.
- Reversements.
- Intégrations critiques.

Priorité P2 :
- Gestion compagnie.
- Agences.
- Personnel.
- Statistiques.
- Support.
- Notifications.

Priorité P3 :
- Améliorations ergonomiques.
- Optimisations secondaires.
- Fonctionnalités non critiques.

## 22.3 Livrables

Le travail doit produire :
- Rapport d'audit.
- Matrice de conformité.
- Diagramme d'architecture réel.
- Diagramme des modules.
- Schéma des données.
- Plan de correction.
- Code corrigé.
- Nouvelles fonctionnalités.
- Tests.
- Documentation.
- Rapport final des tâches réalisées.

---

# CONCLUSION

EVEX doit être développé comme un système métier fiable, pas comme une simple application de réservation.

La priorité est de construire un cœur transactionnel solide, une isolation stricte des compagnies, une gestion financière traçable et des intégrations partenaires sécurisées.

Le monolithe modulaire Django est l'architecture de départ retenue parce qu'il permet de garder une logique métier cohérente, des transactions simples à maîtriser et un coût d'exploitation raisonnable, tout en préparant une évolution future.

Toute évolution doit préserver les règles métier validées et les données existantes.

**Ce document constitue la référence de conception pour l'audit, la correction et le développement d'EVEX.**
---

# ADDENDUM v2.1 — Décisions du 26/11/2026

En cas de contradiction avec le texte ci-dessus, cet addendum prévaut.

## Décidé
- Le tableau de remboursement (§ 9.9) est maintenu.
- La part du prix du transport retenue après remboursement revient entièrement à la compagnie.
- Les frais EVEX (500 XOF par billet) ne sont jamais remboursables après prélèvement, quelle que soit l'annulation.
- Paiement tardif sans siège disponible (§ 9.6) : rembourser le prix du billet, pas les 500 XOF.
- Un compte peut avoir plusieurs rôles.
- Webhooks sortants (§ 13.9) : 5 tentatives. Immédiate, puis 1 min, 5 min, 30 min et 2 h après la précédente. Ensuite : échec et relance manuelle.

## Ouvert : ne pas trancher
- O1. Récupération d'un montant déjà reversé à la compagnie quand le voyageur est remboursé.
- O2. Système partenaire indisponible (§ 13.6).
- O3. Double paiement (§ 9.7) : les 500 XOF du second paiement sont-ils remboursés ?
- O4. Transitions d'états : les tableaux ci-dessous sont des propositions non validées.

## Transitions proposées (non validées)
- Voyage : SCHEDULED > BOARDING, DELAYED, CANCELLED ; DELAYED > BOARDING, CANCELLED ; BOARDING > IN_PROGRESS, DELAYED, CANCELLED ; IN_PROGRESS > ARRIVED.
- Intégration : DRAFT > TESTING > PENDING_APPROVAL > APPROVED ou REJECTED ; REJECTED > DRAFT ; APPROVED > ACTIVE ; ACTIVE > SUSPENDED ou REVOKED ; SUSPENDED > ACTIVE ou REVOKED.
- Ticket d'assistance : OPEN > IN_PROGRESS > WAITING ou RESOLVED ; WAITING > IN_PROGRESS ; RESOLVED > CLOSED ou IN_PROGRESS (reprise manuelle).
