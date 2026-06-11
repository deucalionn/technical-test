# DatetimeEventStore

Implémentation du test technique iTrust : stockage et consultation d'événements horodatés.

Temps passé : ~4 h

## Run

```bash
# Installation des dépendances
uv sync

# Tests
uv run pytest

# Exemple in-memory (10 000 events)
uv run python example_in_memory.py

# Exemple SQLAlchemy / SQLite (crée events.db)
uv run python example_sqlalchemy.py
```

## Contexte & approche

Avant d'écrire du code, j'ai pris le temps d'analyser le sujet en lien avec le contexte de l'entreprise et la fiche de poste (stack Python, FastAPI, RabbitMQ, environnement cybersécurité). L'idée n'était pas de livrer une lib parfaite, mais une base de discussion technique crédible.

Quelques choix guidés par ce contexte :

- RabbitMQ / Publishers : RabbitMQ apparaît dans la fiche de poste. J'ai ajouté un `Publisher` Protocol optionnel. Après persistance, l'event peut être publié (ex. `RabbitMQPublisher`, stub pour l'instant). Le store reste utilisable sans broker.
- SQLAlchemy + persistance : FastAPI et SQLAlchemy forment un duo courant. Un backend SQLAlchemy permet de persister les events (SQLite en dev, PostgreSQL en prod via l'URL d'engine) sans changer l'API du store.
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

### Persistance : un backend par DB ou un wrapper ORM ?

La première chose que je me suis dit, c'est qu'il fallait de la persistance. J'ai donc naturellement pensé aux bases de données, et au départ à un backend par possibilité (`SqliteBackend`, `PostgresqlBackend`, voire MongoDB…). Puis je me suis rendu compte que SQLAlchemy couvre déjà SQLite, PostgreSQL et pas mal d'autres via l'URL de connexion. Un seul `SqlAlchemyBackend` suffit : on passe `sqlite:///…`, `postgresql://…`, etc., sans dupliquer la logique d'insert et de lecture.

### Modèle ORM : dans le package ou côté app ?

Le modèle `EventRow` vit dans le package pour simplifier le livrable et le `create_all()` au démarrage. En production, une alternative serait un mixin SQLAlchemy côté application : l'app déclare sa propre table et le backend n'embarque pas le schéma. Les deux approches sont valides ; ici j'ai privilégié l'autonomie du package pour le test.

### Migrations

Pas d'Alembic dans ce repo. Le `SqlAlchemyBackend` appelle `Base.metadata.create_all(checkfirst=True)`, pratique en dev/test mais insuffisant en prod si le schéma évolue. Alembic + migrations versionnées serait la suite logique (gérées côté app ou dans un package dédié).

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


| Méthode / param                       | Motivation                                |
| ------------------------------------- | ----------------------------------------- |
| `store_events(events)`                | Bulk insert par batch (voir Batch insert) |
| `get_events(..., event_type=…)`       | Filtrage par type d'event                 |
| `get_events(..., limit=20, offset=0)` | Pagination pour limiter la charge         |
| `publisher: Publisher | None`         | Publication optionnelle post-persistance  |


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

