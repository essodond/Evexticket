# Architecture réelle EVEX

Date d'observation : 27/11/2026 (Africa/Lome)

Ce document décrit l'existant observé. Il ne valide pas sa conformité à la référence v2.1.

## Vue d'ensemble

```mermaid
flowchart TB
    WEB["Web React 18 / TypeScript / Vite"]
    MOBILE["Mobile React Native / Expo"]
    API["Django 5.1 / DRF 3.15<br/>routes /api/ non versionnées"]

    subgraph MONO["Monolithe Django réel"]
        TRANSPORT["transport<br/>compagnies, voyages, bookings, réservations,<br/>paiements legacy, notifications, avis, finance, audit"]
        GUICHET["guichet<br/>agences, agents, ventes, contrôles"]
        PAYMENTS["payments<br/>transaction fournisseur QosPay"]
        AI["ai_assistant<br/>copilote et rappels"]
    end

    DB[("Base via DATABASE_URL<br/>SQLite par défaut / CockroachDB déclaré au déploiement")]
    QOS["QosPay<br/>appels HTTP synchrones"]

    WEB --> API
    MOBILE --> API
    API --> TRANSPORT
    API --> GUICHET
    API --> PAYMENTS
    API --> AI
    TRANSPORT --> DB
    GUICHET --> DB
    PAYMENTS --> DB
    AI --> DB
    TRANSPORT --> QOS
    PAYMENTS --> QOS

    MISSING["Absents : Celery, Redis, Outbox,<br/>OAuth partenaires, webhooks sortants"]
    MONO -. écart v2.1 .-> MISSING
```

Observations :

- Le cœur reste un monolithe Django/DRF avec une base commune, ce qui est cohérent avec la décision d'architecture générale.
- Les responsabilités ne sont pas découpées selon les modules de référence. `transport` concentre l'essentiel du métier.
- Les routes sont sous `/api/`, et non sous `/api/v1/`.
- `backend/togotrans_api/settings.py:125-152` prévoit SQLite par défaut et CockroachDB selon l'URL ; `backend/render.yaml:10-13` déclare CockroachDB. PostgreSQL n'est donc pas la cible effectivement imposée.
- Aucun processus Celery, broker Redis ou dispatcher Outbox n'est présent.

## Dépendances entre modules réels

```mermaid
flowchart LR
    TRANSPORT["transport"]
    GUICHET["guichet"]
    PAYMENTS["payments"]
    AI["ai_assistant"]

    GUICHET -->|importe modèles| TRANSPORT
    TRANSPORT -->|platform_admin importe guichet| GUICHET
    TRANSPORT -->|services QosPay| PAYMENTS
    AI -->|lit/crée données métier| TRANSPORT

    CYCLE["Couplage circulaire"]
    TRANSPORT -.-> CYCLE
    GUICHET -.-> CYCLE
```

- `guichet.models` importe directement les modèles `transport` (`backend/guichet/models.py:4-5`).
- `transport.platform_admin` importe les modèles `guichet` (`backend/transport/platform_admin.py:18-25`).
- `backend/transport/models.py` redéfinit des modèles, alors que les modèles actifs sont chargés depuis `backend/transport/models/__init__.py`. Ce fichier dupliqué est un risque de maintenance, pas une seconde source active démontrée.

## Données métier réellement actives

```mermaid
erDiagram
    USER ||--o| USER_PROFILE : possède
    USER }o--o{ COMPANY : administre
    COMPANY ||--o{ TRIP : exploite
    TRIP ||--o{ SCHEDULED_TRIP : planifie
    SCHEDULED_TRIP ||--o{ BOOKING : reçoit
    BOOKING ||--o{ LEGACY_PAYMENT : possède
    BOOKING ||--o| REVIEW : reçoit

    SCHEDULED_TRIP ||--o{ SEAT : contient
    SEAT ||--o{ RESERVATION : réserve
    COMPANY ||--o| WALLET : possède
    RESERVATION ||--o{ PAYOUT_HISTORY : alimente

    COMPANY ||--o{ AGENCY : possède
    AGENCY ||--o{ COUNTER : contient
    COMPANY ||--o{ COUNTER_AGENT : emploie
    SCHEDULED_TRIP ||--o{ COUNTER_SALE : reçoit
    SEAT ||--o{ COUNTER_SALE : affecte
    BOOKING ||--o{ PASSENGER_CONTROL : contrôle
    RESERVATION ||--o{ PASSENGER_CONTROL : contrôle
    COUNTER_SALE ||--o{ PASSENGER_CONTROL : contrôle

    USER ||--o{ NOTIFICATION : reçoit
    USER ||--o{ AUDIT_LOG : déclenche
    QOS_TRANSACTION }o--|| USER : initiée_par
```

Écarts structurants :

- Trois concepts de vente/réservation coexistent : `Booking`, `Reservation` et `VenteGuichet`.
- Deux concepts de paiement coexistent : `transport.Payment` et `payments.Transaction`, sans agrégat canonique commun.
- `Booking` et `Reservation` restent mono-passager et mono-siège.
- Les entités `BookingPassenger`, `BookingSeat`, `Ticket`, `Refund`, `TripModification`, `TripCancellation`, `IntegrationSystem`, `OutboundWebhook`, `SupportTicket`, `CompanyEmployee` et `CompanyUser` ne sont pas présentes comme modèles actifs.

## Contraintes et transactions observées

Éléments utiles existants :

- unicité d'un `Siege` par `(voyage, numero)` (`backend/transport/models/base.py:493-495`) ;
- transactions et verrous `select_for_update()` dans plusieurs chemins de réservation (`backend/transport/serializers.py:982-1030`, `backend/transport/services/reservation_service.py:52-85`, `backend/guichet/views.py:801-825`) ;
- unicités sur certains objets d'agence/guichet ;
- verrouillage de l'objet billet lors des actions de gestion (`backend/transport/ticketing.py:323-343`).

Limites :

- aucune garantie SQL transversale prouvée contre le double siège entre les trois canaux ;
- aucun test de concurrence PostgreSQL exécuté ;
- le contrôle QR vérifie puis écrit sans verrou du billet ni contrainte d'unicité du contrôle valide ;
- les garanties observées sous SQLite ne démontrent pas le comportement PostgreSQL attendu.

## Processus d'exploitation réellement présents

```mermaid
flowchart LR
    HTTP["Requête HTTP"] --> DJANGO["Django/Gunicorn"]
    DJANGO --> DB[("Base")]
    DJANGO --> EXT["Fournisseur externe"]
    START["backend/start.sh"] --> MIGRATE["manage.py migrate"]
    MIGRATE --> GUNICORN["Gunicorn"]

    CELERY["Celery"]:::missing
    REDIS["Redis"]:::missing
    BEAT["Scheduler"]:::missing
    MONITOR["Monitoring centralisé"]:::missing
    BACKUP["WAL / restauration testée"]:::missing

    classDef missing fill:#fee2e2,stroke:#b91c1c,color:#7f1d1d;
```

Les appels fournisseur et plusieurs effets secondaires sont synchrones. Aucun mécanisme démontré ne couvre la livraison durable des événements, les retries de webhooks sortants, le traitement planifié des reversements, la supervision centralisée ou le RPO de 5 minutes.
