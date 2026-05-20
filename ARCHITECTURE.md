# Architecture

A short tour of how the codebase is organised and why.

## Layered structure

```
                ┌────────────────┐
HTTP request →  │  app/routes/   │  FastAPI routers — only HTTP concerns
                └───────┬────────┘  (status codes, request/response shape, auth dep)
                        │
                ┌───────▼────────┐
                │ app/services/  │  Business rules. No FastAPI, no SQL.
                └───────┬────────┘  Raises domain exceptions on rule violations.
                        │
                ┌───────▼────────┐
                │ app/repository/│  Raw SQL against sqlite3. Returns plain dicts.
                └───────┬────────┘  Knows nothing about HTTP or business rules.
                        │
                ┌───────▼────────┐
                │  app/db.py     │  Connection management, schema, PRAGMAs.
                └───────┬────────┘
                        │
                ┌───────▼────────┐
                │ SQLite + disk  │  app.db file + upload directory.
                └────────────────┘
```

Each layer talks only to the one directly below it. Routes never run SQL; the
repository never imports FastAPI; services never know about HTTP status codes.

## Key modules

### `app/main.py`

FastAPI application entry point. Defines the lifespan handler (creates the
upload directory and runs the idempotent schema bootstrap) and wires routers.

### `app/config.py`

Settings via `pydantic-settings`. Reads `.env` and process environment.
Exposed through `get_settings()` (cached) — never imported as a module-level
constant, so tests can clear the cache and reconfigure.

### `app/db.py`

- `connect(path)` — opens a sqlite3 connection with `foreign_keys=ON` and
  `journal_mode=WAL`, sets `row_factory=sqlite3.Row`.
- `init_schema(conn)` — runs the embedded `CREATE TABLE IF NOT EXISTS` block.
  Safe to call repeatedly.
- `get_db()` — FastAPI dependency that yields a connection per request and
  closes it afterwards.

### `app/auth.py`

`require_api_key` dependency: rejects requests without a matching `X-API-Key`
header. Attached at router level so every protected route is covered.

### `app/repository/`

Raw-SQL CRUD per resource: `tasks.py`, `tags.py`, `attachments.py`. Returns
`dict` rows (sqlite Row converted) or `None`. Has two flavours of update for
`tasks`:

- `update()` — performs UPDATE and commits.
- `apply_update()` — performs UPDATE without committing. Used by the bulk
  endpoint where the service controls the surrounding transaction.

### `app/services/`

Three modules of business logic:

- **`tasks.TaskService`** (deep module) — encapsulates: subtask dependency
  rule on `complete`, attachment cleanup on `delete`, atomic `bulk_update`,
  list-with-filters, and validation of parent references. Same interface
  whether the underlying repo changes or not.
- **`tags.TagService`** — tag CRUD plus attach/detach against tasks.
- **`attachments.AttachmentStore`** (deep module) — file IO. Generates a
  storage name from a UUID and a sanitised extension; resolves every path
  through `Path.resolve()` and rejects anything that escapes the upload root.
  Callers always pass values that came from `save()`, never user input.
- **`attachments.AttachmentService`** — combines the store with the metadata
  repository; enforces content-type allow-list and the per-file size limit.
- **`stats.StatsService`** — aggregate queries computed entirely in SQL.

### `app/routes/`

Thin FastAPI routers. Their only responsibility is translating domain
exceptions to HTTP status codes:

| Exception                     | HTTP status |
| ----------------------------- | ----------- |
| `NotFoundError`               | `404`       |
| `ConflictError`               | `409`       |
| `UnsupportedMediaTypeError`   | `415`       |
| `PayloadTooLargeError`        | `413`       |

The bulk route is a special case: a `NotFoundError` raised mid-batch surfaces
as `400 Bad Request` because the failure is treated as a bad input, not as a
missing resource at the URL level.

### `app/models/`

Pydantic v2 schemas: `tasks.py`, `tags.py`, `attachments.py`, `bulk.py`,
`stats.py`. Constraints (1-5 priority, future-only `due_date`, allowed status
values) are declared on the input models.

## Design decisions

- **`sqlite3` over an ORM** — the codebase is small enough that the indirection
  of an ORM costs more than it saves, and explicit SQL keeps query behaviour
  obvious in a codebase intended for review.
- **WAL mode** — multiple readers don't block writers; good default for a
  single-process API and our test suite.
- **API key auth, single tenant** — keeps the scope tight. Adding multi-user
  support would mean adding ownership columns to every table; out of scope.
- **Per-request connection** — simpler than maintaining a pool for a single
  process. SQLite opens fast.
- **Deep modules** — `TaskService`, `AttachmentStore`, and `StatsService`
  encapsulate the trickier behaviour behind small interfaces. Their
  signatures should not change as the implementation evolves.
