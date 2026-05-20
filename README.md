# Task Manager API

A small task manager service built with **FastAPI** and **SQLite** (plain `sqlite3`,
no ORM). Demonstrates a layered Python codebase: routes → services → repositories →
database / filesystem. Authentication is a single static API key sent as the
`X-API-Key` header.

## Features

- Tasks with status, priority, optional due date, and parent/subtask relationship.
- Tags and many-to-many task ↔ tag association.
- File attachments stored on disk (metadata in SQLite).
- Filterable, parameterised search across the task collection.
- Bulk update endpoint with all-or-nothing transactional semantics.
- Aggregated statistics endpoint.

## Quickstart

### With Docker (recommended)

```bash
docker compose up --build
```

The API listens on <http://localhost:8000>.

```bash
curl http://localhost:8000/health
# {"status":"ok"}

curl -H "X-API-Key: dev-secret-key" http://localhost:8000/tasks
# []
```

Interactive Swagger UI: <http://localhost:8000/docs>.

### Without Docker

```bash
python -m venv .venv
.venv/Scripts/activate              # Windows
# source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt
cp .env.example .env                # then edit if you need to
uvicorn app.main:app --reload
```

## Configuration

All settings come from environment variables (or a `.env` file). Defaults are
suitable for local development:

| Variable           | Default              | Purpose                                    |
| ------------------ | -------------------- | ------------------------------------------ |
| `API_KEY`          | `dev-secret-key`     | Value clients must send in `X-API-Key`     |
| `DB_PATH`          | `./data/app.db`      | SQLite database file                       |
| `UPLOAD_DIR`       | `./data/uploads`     | Directory where attachments are stored    |
| `MAX_UPLOAD_BYTES` | `5242880` (5 MB)     | Per-attachment size limit                  |

## Running the tests

```bash
# In Docker
docker compose run --rm app pytest

# Locally (with the venv activated)
pytest
```

Each test uses an isolated, in-memory-ish SQLite file (per `tmp_path`), so tests
do not share state.

## Examples

Create a task:

```bash
curl -X POST http://localhost:8000/tasks \
  -H "X-API-Key: dev-secret-key" \
  -H "Content-Type: application/json" \
  -d '{"title":"Buy milk","priority":2,"due_date":"2026-06-01T10:00:00Z"}'
```

Add a tag and attach it to the task:

```bash
curl -X POST http://localhost:8000/tags \
  -H "X-API-Key: dev-secret-key" -H "Content-Type: application/json" \
  -d '{"name":"groceries"}'

curl -X POST http://localhost:8000/tasks/1/tags/1 \
  -H "X-API-Key: dev-secret-key"
```

Upload an attachment:

```bash
curl -X POST http://localhost:8000/tasks/1/attachments \
  -H "X-API-Key: dev-secret-key" \
  -F "file=@receipt.pdf"
```

Mark a task as done (succeeds only if all subtasks are already done):

```bash
curl -X POST http://localhost:8000/tasks/1/complete \
  -H "X-API-Key: dev-secret-key"
```

Get stats:

```bash
curl http://localhost:8000/stats -H "X-API-Key: dev-secret-key"
```

## Further reading

- [API.md](API.md) — full endpoint reference and business rules.
- [ARCHITECTURE.md](ARCHITECTURE.md) — module layout, layering, design decisions.
- [CONTRIBUTING.md](CONTRIBUTING.md) — branch, commit and PR conventions.
- [ISSUES.md](ISSUES.md) — open issues being tracked against this service.

## License

[MIT](LICENSE).
