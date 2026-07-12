"""Concurrency tests: many threads writing to a single shared in-memory database.

Each `SQLiteRunStore` method opens its own short-lived `Session` per call
(see `Database.session()`), which is the safe pattern for a `Database`
shared across threads — this test proves that holds under real concurrent
load, not just in the single-threaded tests elsewhere in this package.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from tests.storage.conftest import make_result
from veris.storage.database import Database
from veris.storage.sqlite import SQLiteRunStore

_WORKER_COUNT = 8


def test_concurrent_save_run_calls_all_succeed(database: Database) -> None:
    """N threads each saving a distinct run all succeed, and all N are persisted."""
    store = SQLiteRunStore(database)

    def _save(index: int) -> str:
        run_id = f"run-{index}"
        store.save_run(make_result(run_id))
        return run_id

    with ThreadPoolExecutor(max_workers=_WORKER_COUNT) as executor:
        run_ids = list(executor.map(_save, range(_WORKER_COUNT)))

    assert sorted(run_ids) == sorted(r.run_id for r in store.list_runs())
    for run_id in run_ids:
        assert store.get_run(run_id).run_id == run_id


def test_concurrent_tag_run_calls_do_not_duplicate_tags(database: Database) -> None:
    """N threads all tagging the same run with the same tag leave exactly one tag row."""
    store = SQLiteRunStore(database)
    store.save_run(make_result("run-shared"))

    with ThreadPoolExecutor(max_workers=_WORKER_COUNT) as executor:
        list(executor.map(lambda _: store.tag_run("run-shared", "baseline"), range(_WORKER_COUNT)))

    assert store.get_run_metadata("run-shared").labels == ["baseline"]
