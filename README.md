# DatetimeEventStore

Implémentation du test technique iTrust : stockage et consultation d'événements horodatés.

Temps passé : ~4/5 h

## Run

```bash
# Installation des dépendances
uv sync

# Tests
uv run pytest

# Exemple in-memory (10 000 events)
uv run python example_in_memory.py

# Exemple in-memory avec store_events par batch
uv run python example_in_memory_batched.py

# Exemple SQLAlchemy / SQLite (crée events.db)
uv run python example_sqlalchemy.py

# Exemple SQLAlchemy avec store_events par batch (crée events_batched.db)
uv run python example_sqlalchemy_batched.py
```

## Contexte & approche

Avant d'écrire du code, j'ai pris le temps d'analyser le sujet en lien avec le contexte de l'entreprise et la fiche de poste (stack Python, FastAPI, RabbitMQ, environnement cybersécurité). L'idée n'était pas de livrer une lib parfaite, mais une base de discussion technique crédible.

Quelques choix guidés par ce contexte :

- RabbitMQ / Publishers : RabbitMQ apparaît dans la fiche de poste. J'ai ajouté un `Publisher` Protocol optionnel. Après persistance, l'event peut être publié (ex. `RabbitMQPublisher`, stub pour l'instant). Le store reste utilisable sans broker.
- SQLAlchemy + persistance : FastAPI et SQLAlchemy forment un duo courant dans la fiche de poste. J'ai ajouté un `SqlAlchemyBackend` pour persister les events (SQLite en dev, PostgreSQL en prod via l'URL d'engine) sans changer l'API du store.
- Types d'events cybersécu : `EventType` inclut `AUTHENTICATION`, `FIREWALL`, `EDR`, `GENERIC`, en lien avec le métier.

## Architecture

```
src/datetime_event_store/
├── schemas.py          # Event (Pydantic), EventType
├── storage.py          # DatetimeEventStore
├── publishers.py       # Publisher Protocol, RabbitMQPublisher (stub)
└── backends/
    ├── protocol.py     # Backend Protocol
    ├── memory/         # InMemoryBackend (tests, dev)
    └── sqlalchemy/     # SqlAlchemyBackend (persistance)
        ├── models.py   # EventRow (ORM)
        ├── queries.py  # bulk insert, fetch, pagination
        └── sync/
            └── backend.py
```

Le design est modulaire : pour ajouter un backend (Redis, Elasticsearch, fichier…), il suffit d'implémenter le `Backend` Protocol (`store_event`, `store_events`, `get_events`).

### Persistance : un backend par stack ORM

La première chose que je me suis dit, c'est qu'il fallait de la persistance. J'ai naturellement pensé à un backend par base (`SqliteBackend`, `PostgresqlBackend`, `MongoDBBackend`), d'autant que la fiche de poste mentionne PostgreSQL et MongoDB.

En creusant, ma logique initiale était un peu verbeuse et pouvait être simplifiée en gérant différents ORMs plutôt que différentes DBs :

- **SQL** (SQLite, PostgreSQL, …) → un seul `SqlAlchemyBackend` suffit : on passe `sqlite:///…`, `postgresql://…`, etc., sans dupliquer insert/lecture.
- **MongoDB** → base NoSQL, pas couverte nativement par SQLAlchemy. On pourrait ajouter un `BeanieBackend`, équivalent de `SqlAlchemyBackend` mais pour MongoDB via Beanie.

Les deux implémenteraient le même `Backend` Protocol ; le store ne change pas, seul le backend branché change.

### Schéma et migrations

**Dans ce repo (dev / test)** : le modèle `EventRow` vit dans le package et le `SqlAlchemyBackend` appelle `create_all(checkfirst=True)` au démarrage. Raccourci pour livrer quelque chose d'autonome, pas un choix prod.

**Hypothèse prod** : le package ne possède plus le schéma et ne fait plus de DDL. Chaque backend ORM délègue la définition du modèle à l'app, tout en exposant la logique métier (insert, requêtes) :

- **SQL (`SqlAlchemyBackend`)** : le package fournit un mixin SQLAlchemy (colonnes, index…) ; l'app déclare son modèle concret. Migrations Alembic côté app. Pas de `create_all` dans le backend.
- **MongoDB (`BeanieBackend`)** : même idée avec un document Beanie de base ; l'app déclare sa collection. Indexes et évolution du schéma gérés côté app (Beanie n'utilise pas Alembic).

Dans les deux cas : le `Backend` Protocol reste l'interface, seule l'implémentation change selon la stack.

## Choix de conception

### Intervalle semi-ouvert `[start, end[`

`get_events` filtre avec `start <= at < end` : la borne de début est incluse, la borne de fin est exclue.

Pourquoi ce choix :

- Deux requêtes consécutives (`[jan, fév[` puis `[fév, mar[`) ne retournent jamais le même event deux fois
- C'est la convention habituelle en analytics / time-series pour paginer ou découper une timeline sans chevauchement

Exemple : un event à `2018-02-01 00:00:00` est inclus dans `get_events(janvier, février)` mais pas dans `get_events(février, mars)`.

### Pydantic sur `Event`

L'énoncé parle d'un `dict` + `datetime`, mais j'ai encapsulé ça dans un modèle Pydantic :

- Validation à l'entrée (type de date, structure du payload, enum `EventType` cohérent)
- Erreurs explicites avant d'atteindre le backend ou la DB
- Alignement FastAPI : un `Event` Pydantic se branche naturellement en body de route si le store est exposé via API

Le champ `data` reste un `dict` libre : chaque type d'event peut porter un payload différent sans imposer un schéma rigide par variant.

### `EventType` orienté cybersécu

Les types `AUTHENTICATION`, `FIREWALL`, `EDR` et `GENERIC` reflètent des sources d'events plausibles dans le contexte iTrust (IAM, pare-feu, EDR…). Ce n'est pas dans l'énoncé, mais ça rend le filtre `event_type` plus parlant qu'un simple string libre, tout en restant extensible via l'enum.

### Batch insert

`store_events` insère les events par paquets de 2000 (`batch_size` configurable côté `SqlAlchemyBackend`) pour limiter la charge lors d'imports massifs.

### Ordre persist → publish

Dans `DatetimeEventStore.store_event` / `store_events`, l'ordre est toujours :

1. Persistance via le backend
2. Publication via le publisher (si configuré)

L'event n'est publié que s'il a été stocké avec succès. En cas d'échec DB, le broker ne reçoit rien. La source de vérité reste le store, RabbitMQ sert de notification downstream.

## API

### Demandé dans l'énoncé


| Méthode                  | Description                             |
| ------------------------ | --------------------------------------- |
| `store_event(event)`     | Stocke un event                         |
| `get_events(start, end)` | Retourne les events dans `[start, end[` |


### Extensions


| Méthode / param | Motivation |
| --- | --- |
| `store_events(events)` | Bulk insert par batch (voir Batch insert) |
| `get_events(..., event_type=…)` | Filtrage par type d'event |
| `get_events(..., limit=20, offset=0)` | Pagination pour limiter la charge |
| `publisher` (optionnel) | Au cas où : la fiche de poste mentionnait RabbitMQ. Publication optionnelle post-persistance |


### Modèle `Event`

```python
from datetime import datetime
from datetime_event_store import Event, EventType

event = Event(
    at=datetime(2018, 1, 15, 12, 0),
    data={"user_id": "abc", "action": "login"},
    event_type=EventType.AUTHENTICATION,
)
```

## Utilisation

Exemples de code ci-dessous.

### Code minimal

```python
from datetime import datetime
from datetime_event_store import DatetimeEventStore, Event, EventType, InMemoryBackend

store = DatetimeEventStore(backend=InMemoryBackend())

store.store_event(Event(
    at=datetime(2018, 1, 15),
    data={"event_number": 1},
    event_type=EventType.GENERIC,
))

events = store.get_events(
    start=datetime(2018, 1, 1),
    end=datetime(2018, 2, 1),
    limit=20,
    offset=0,
)
```

### Avec persistance SQLAlchemy

```python
from datetime_event_store import DatetimeEventStore, SqlAlchemyBackend

store = DatetimeEventStore(backend=SqlAlchemyBackend("sqlite:///events.db"))
# ou : SqlAlchemyBackend("postgresql://user:pass@localhost/events")
```

### Avec publisher (optionnel)

```python
from datetime_event_store import DatetimeEventStore, InMemoryBackend
from datetime_event_store.publishers import RabbitMQPublisher

store = DatetimeEventStore(
    backend=InMemoryBackend(),
    publisher=RabbitMQPublisher("amqp://localhost"),
)
```

L'event est persisté avant d'être publié.

## Tests

22 tests pytest : backends (InMemory + SQLAlchemy), délégation du store, publisher, bulk insert, pagination. Les tests SQLAlchemy utilisent SQLite en mémoire. Voir Run.

## Stack

- Python 3.13+
- Pydantic 2
- SQLAlchemy 2
- pytest
- uv

