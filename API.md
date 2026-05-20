# API Reference

All endpoints except `GET /health` require the header `X-API-Key: <value>`.
Missing or wrong keys return **`401 Unauthorized`**. Interactive Swagger UI is
available at `/docs`.

Base URL in local development: `http://localhost:8000`.

## Conventions

- Timestamps are ISO 8601 strings in UTC.
- Status values: `todo`, `in_progress`, `done`.
- Priority values: integers `1` through `5`, where `1` is the highest priority.
- Pydantic validation errors return **`422 Unprocessable Entity`**.

## Endpoints

### Meta

| Method | Path      | Description                          |
| ------ | --------- | ------------------------------------ |
| GET    | `/health` | Liveness probe. Returns `{"status":"ok"}` without auth. |

### Tasks

| Method | Path                              | Description                                |
| ------ | --------------------------------- | ------------------------------------------ |
| POST   | `/tasks`                          | Create a task. **`201 Created`** on success. |
| GET    | `/tasks`                          | List tasks (supports filters — see below). |
| GET    | `/tasks/{id}`                     | Get a single task. **`404`** when unknown. |
| PATCH  | `/tasks/{id}`                     | Partial update. **`404`** when unknown.    |
| DELETE | `/tasks/{id}`                     | Delete a task. **`204`** on success, **`404`** when unknown. |
| POST   | `/tasks/{id}/complete`            | Mark task as done. **`409`** when blocked by pending subtasks. |
| PATCH  | `/tasks/bulk`                     | Apply multiple updates atomically.         |

#### Create request body

```json
{
  "title": "string (1-200 chars, required)",
  "description": "string (0-2000 chars, optional)",
  "status": "todo | in_progress | done   (default 'todo')",
  "priority": 1,
  "due_date": "2026-06-01T10:00:00Z  (optional, must be in the future)",
  "parent_id": 42
}
```

Validation:

- `priority` must be between 1 and 5 inclusive.
- `due_date`, if provided, must be in the future.
- `parent_id`, if provided, must reference an existing task.

#### List filters (`GET /tasks`)

| Query param | Type    | Effect                                            |
| ----------- | ------- | ------------------------------------------------- |
| `status`    | string  | Match exact status (`todo`, `in_progress`, `done`). |
| `priority`  | int     | Match exact priority (1-5).                       |
| `tag`       | string  | Only tasks that have this tag.                    |
| `overdue`   | bool    | When `true`, return only tasks with `due_date < now` and status not `done`. |
| `search`    | string  | Match substring in `title` or `description`.      |

Filters may be combined; they apply with AND.

### Tags

| Method | Path                                  | Description                                |
| ------ | ------------------------------------- | ------------------------------------------ |
| POST   | `/tags`                               | Create a tag. **`409`** if `name` already exists. |
| GET    | `/tags`                               | List tags ordered by name.                 |
| DELETE | `/tags/{id}`                          | Delete a tag (cascades to associations).   |
| POST   | `/tasks/{task_id}/tags/{tag_id}`      | Attach tag to task. **`204`** on success.  |
| DELETE | `/tasks/{task_id}/tags/{tag_id}`      | Detach tag from task.                      |

### Attachments

| Method | Path                                       | Description                              |
| ------ | ------------------------------------------ | ---------------------------------------- |
| POST   | `/tasks/{task_id}/attachments`             | Multipart upload. **`413`** if too large, **`415`** if content type not allowed. |
| GET    | `/attachments/{id}/download`               | Stream the file back to the client.      |
| DELETE | `/attachments/{id}`                        | Remove metadata and file.                |

Allowed content types: `image/*`, `application/pdf`, `application/zip`,
`text/plain`, `text/markdown`, `text/csv`. Maximum size defaults to 5 MB
(`MAX_UPLOAD_BYTES`).

### Stats

| Method | Path     | Description                                   |
| ------ | -------- | --------------------------------------------- |
| GET    | `/stats` | Aggregates over the task collection.          |

Response shape:

```json
{
  "total": 12,
  "status_counts": {"todo": 4, "in_progress": 2, "done": 6},
  "priority_counts": {"1": 1, "3": 8, "5": 3},
  "overdue_count": 1,
  "completion_rate": 0.5,
  "top_tags": [
    {"name": "urgent", "task_count": 5},
    {"name": "work", "task_count": 3}
  ]
}
```

## Business rules

These rules are enforced by the service layer and are the contract clients can
rely on.

1. **DELETE `/tasks/{id}` returns `404 Not Found` when the id does not exist.**
   It never returns success for a non-existent task.
2. **`POST /tasks/{id}/complete` is blocked while any subtask is still pending.**
   If a parent task has subtasks with status different from `done`, the call
   returns **`409 Conflict`** and the parent's status is unchanged.
3. **`PATCH /tasks/bulk` is atomic.** Either every update in the request body
   is applied, or none is. If any item is invalid or references a missing id,
   the entire batch is rolled back and the response is **`400 Bad Request`**.
4. **`GET /tasks?search=...` is safe against SQL injection.** The search term
   is bound as a parameter, not concatenated into SQL. Special characters
   (`'`, `%`, `_`, `--`) are treated as literal characters in the substring
   match.
5. **Attachments cannot escape the upload directory.** Stored paths are
   generated server-side from a UUID; the download endpoint refuses any path
   that resolves outside `UPLOAD_DIR`.
6. **Deleting a task removes its attachments.** Both the metadata rows
   (via `ON DELETE CASCADE`) and the files on disk are removed.
