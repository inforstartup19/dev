"""Erasure must remain final at the boundaries of in-flight Blob writes."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import pytest
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from campus_api.blob_store import BlobRef, checked_bytes
from campus_api.erasure import process_erasures
from campus_api.models import DocumentErasureRequest, VaultDocument
from campus_api.scan_worker import process_event
from tests.test_documents import TOPIC, MemoryStore, scan, upload
from tests.test_vaults import vault


@pytest.fixture
def docs(api):
    store = MemoryStore()
    api.app.state.document_store = store
    return api, store


def test_erasure_between_metadata_commit_and_blob_upload_leaves_no_copy(docs, monkeypatch):
    api, store = docs
    engine = api.app.state.engine
    project = vault(api)
    intercepted = []
    commit = Session.commit

    def erase_after_metadata_commit(db):
        commit(db)
        if intercepted:
            return
        pending = [
            row
            for row in db.identity_map.values()
            if isinstance(row, VaultDocument) and row.status == "uploading"
        ]
        if not pending:
            return
        doc = pending[0]
        intercepted.append(doc.id)
        # A second request can see the committed metadata before Blob upload starts.
        assert (
            api.request("DELETE", f"/vaults/{project}/documents/{doc.id}", "founder").status_code
            == 202
        )
        assert process_erasures(engine, store) == 1

    monkeypatch.setattr(Session, "commit", erase_after_metadata_commit)
    response = upload(api, project)
    assert intercepted
    assert response.status_code == 404
    assert not store.quarantine and not store.released
    with Session(engine) as db:
        assert db.get(VaultDocument, intercepted[0]).deleted_at is not None
        assert db.scalar(select(DocumentErasureRequest.completed_at)) is not None


def test_pending_erasure_stops_late_clean_scan_before_physical_deletion(docs):
    api, store = docs
    project = vault(api)
    document = upload(api, project).json()["id"]
    clean = scan(store, project, document)
    assert (
        api.request("DELETE", f"/vaults/{project}/documents/{document}", "founder").status_code
        == 202
    )
    assert process_event(api.app.state.engine, store, clean, TOPIC) == "ignored"
    assert store.promotions == 0
    assert process_erasures(api.app.state.engine, store) == 1
    assert not store.quarantine and not store.released


@pytest.mark.parametrize("operation", ["upload", "promote"])
def test_erasure_waits_for_inflight_blob_writes(docs, monkeypatch, operation):
    api, store = docs
    engine = api.app.state.engine
    if engine.dialect.name != "postgresql":
        pytest.skip("Real overlapping row locks are checked by the PostgreSQL CI job")
    project = vault(api)
    entered, finish_write, erasure_read = Event(), Event(), Event()
    pending = []

    def await_write(key):
        pending.append(key)
        entered.set()
        assert finish_write.wait(10), "The test did not release its Blob write"

    if operation == "upload":
        original_upload = store.upload

        def delayed_upload(key, data, media_type):
            await_write(key)
            return original_upload(key, data, media_type)

        monkeypatch.setattr(store, "upload", delayed_upload)

        def action():
            return upload(api, project)

    else:
        document = upload(api, project).json()["id"]
        clean = scan(store, project, document)

        def delayed_promote(key, ref, size, digest):
            # Azure reads quarantine before uploading the released copy. Hold the
            # bytes here to reproduce an eraser running between those operations.
            data, actual = store.quarantine[key]
            assert actual == ref
            checked_bytes(data, size, digest)
            await_write(key)
            released = BlobRef(ref.etag, str(uuid4()))
            store.released[key] = (data, released)
            store.promotions += 1
            return released

        monkeypatch.setattr(store, "promote", delayed_promote)

        def action():
            return process_event(engine, store, clean, TOPIC)

    def observe_erasure_read(_connection, _cursor, statement, _parameters, context, _many):
        if context.execution_options.get("erasure_probe") and "FROM vault_documents" in statement:
            erasure_read.set()

    event.listen(engine, "before_cursor_execute", observe_erasure_read)
    erasure_engine = engine.execution_options(erasure_probe=True)
    try:
        with ThreadPoolExecutor(max_workers=2) as workers:
            writing = workers.submit(action)
            try:
                assert entered.wait(10), "The Blob writer did not reach its storage operation"
                document = pending[0].split("/")[1]
                assert (
                    api.request(
                        "DELETE", f"/vaults/{project}/documents/{document}", "founder"
                    ).status_code
                    == 202
                )
                erasing = workers.submit(process_erasures, erasure_engine, store)
                # This handshake observes the eraser attempting its row read; it
                # does not depend on sleeps or the relative speed of the workers.
                assert erasure_read.wait(10), "The eraser did not reach the document row"
            finally:
                finish_write.set()
            written = writing.result(timeout=10)
            if operation == "upload":
                assert written.status_code == 201
            else:
                assert written == "released"
            assert erasing.result(timeout=10) == 1
    finally:
        event.remove(engine, "before_cursor_execute", observe_erasure_read)
    assert not store.quarantine and not store.released
    with Session(engine) as db:
        assert db.get(VaultDocument, document).deleted_at is not None
        assert db.scalar(select(DocumentErasureRequest.completed_at)) is not None
