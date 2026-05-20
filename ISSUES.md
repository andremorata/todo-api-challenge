# Open Issues

Issues currently tracked against the Task Manager API. Pick one if you'd like
to help, and follow the workflow in [CONTRIBUTING.md](CONTRIBUTING.md).

---

### Issue #1 — Deleting an unknown task succeeds silently

**Reported by:** QA, during a regression sweep on the `/tasks` endpoints.

**Symptom:** `DELETE /tasks/{id}` against an id that does not exist returns
a success response.

**Expected:** Per [API.md → Business rules](API.md#business-rules), the
endpoint should return `404 Not Found` when the id does not exist.

**Reproduction:** With an empty database, send `DELETE /tasks/9999`. The
response is `204 No Content`. Expected: `404`.

**Test signal:** The suite already exercises this case
(`tests/test_tasks.py::test_delete_unknown_task_returns_404`). It is the only
failing test in the current run.

---

### Issue #2 — Parent task can be completed while subtasks are still open

**Reported by:** Internal user, after noticing that "done" parents kept
showing up alongside open work.

**Symptom:** `POST /tasks/{id}/complete` succeeds even when the task has
subtasks whose status is not `done`.

**Expected:** Per [API.md → Business rules](API.md#business-rules), the call
should return `409 Conflict` and the parent's status should remain unchanged
until all subtasks are done.

**Reproduction:** Create a parent task with two subtasks, mark only one
subtask as done, then call `POST /tasks/{parent}/complete`. The parent
becomes `done`.

**Test signal:** A test for the documented behaviour exists
(`tests/test_complete.py::test_cannot_complete_with_pending_subtasks`) but is
marked `xfail` pending investigation. `pytest` reports it under `xfailed` in
the summary.

---

### Issue #3 — Partial state left behind after a failed batch update

**Reported by:** Integration team, while wiring the bulk endpoint into the
admin tooling.

**Symptom:** When `PATCH /tasks/bulk` receives a payload where one of the
items is rejected mid-batch (for example, because it references a missing
id), the request returns an error — but some of the *other* items end up
persisted.

**Expected:** Per [API.md → Business rules](API.md#business-rules), the bulk
endpoint is all-or-nothing: any failure rolls the entire batch back, leaving
every affected task in its previous state.

**Reproduction:** Send `PATCH /tasks/bulk` with three updates where the
middle one targets an unknown id. Inspect the first and last task
afterwards — some have changed.

**Test signal:** No automated coverage for this case yet. Please add a
regression test alongside the fix so the contract stays enforced.

---

### Issue #4 — Search filter behaves unexpectedly with special characters

**Reported by:** Support, after a customer complained that the search box
returned "everything" sometimes.

**Symptom:** `GET /tasks?search=...` produces results that don't correspond
to a substring match. Quotes, percent signs and underscores in the search
term appear to change the meaning of the query rather than being matched
literally. With some inputs, the endpoint returns every task in the database
regardless of content.

**Expected:** Per [API.md → Business rules](API.md#business-rules), the
search term is matched literally as a substring against `title` and
`description`. Special characters should not influence the query.

**Reproduction:** Create a few tasks with distinct titles, then call
`GET /tasks?search=...` with various punctuation-heavy inputs. Compare the
returned list against what a literal substring match would yield.

**Test signal:** No automated coverage yet. Please add a regression test
that locks the documented behaviour down so we don't reintroduce the issue.

---

If you find additional cases worth tracking, open an issue using the same
template and link it from this file.
