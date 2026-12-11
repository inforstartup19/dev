"""Housekeeping run by the scanner worker: document erasure and abandoned uploads.

Runs with the scanner database login (incfs_scanner) and the promotion identity,
which already holds Storage Blob Data Contributor on the documents account.
"""

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from campus_api.blob_store import StorageFailure
from campus_api.models import DocumentErasureRequest, VaultDocument

log = logging.getLogger(__name__)
ABANDONED_AFTER = timedelta(minutes=15)
ERASED_FILENAME = "document-esborrat"


def expire_abandoned_uploads(engine, now=None):
    """Mark uploads that never reached quarantine as failed. Returns the row count."""
    cutoff = (now or datetime.now(UTC)) - ABANDONED_AFTER
    with Session(engine) as db:
        result = db.execute(
            update(VaultDocument)
            .where(VaultDocument.status == "uploading", VaultDocument.created_at < cutoff)
            .values(status="failed")
        )
        db.commit()
        return result.rowcount


def process_erasures(engine, store, limit=20):
    """Erase every Blob version of requested documents, then close each request.

    Blob deletion is idempotent, so a request that fails half-way is simply retried
    on the next run. Returns the number of completed requests.
    """
    completed = 0
    with Session(engine, expire_on_commit=False) as db:
        pending = db.scalars(
            select(DocumentErasureRequest)
            .where(DocumentErasureRequest.completed_at.is_(None))
            .order_by(DocumentErasureRequest.requested_at)
            .limit(limit)
        ).all()
    for request in pending:
        key = f"{request.vault_id}/{request.document_id}"
        try:
            store.erase(key)
        except StorageFailure:
            log.warning("Blob erasure failed; it will be retried", extra={"request": request.id})
            continue
        with Session(engine) as db:
            moment = datetime.now(UTC)
            doc = db.scalar(
                select(VaultDocument)
                .where(
                    VaultDocument.id == request.document_id,
                    VaultDocument.vault_id == request.vault_id,
                )
                .with_for_update()
            )
            if doc is not None and doc.status != "deleted":
                doc.status, doc.filename, doc.deleted_at = "deleted", ERASED_FILENAME, moment
            db.execute(
                update(DocumentErasureRequest)
                .where(
                    DocumentErasureRequest.id == request.id,
                    DocumentErasureRequest.completed_at.is_(None),
                )
                .values(completed_at=moment)
            )
            db.commit()
            completed += 1
    return completed


def run_housekeeping(engine, store):
    try:
        expire_abandoned_uploads(engine)
        process_erasures(engine, store)
    except Exception:  # noqa: BLE001 - the scan loop must keep running.
        log.exception("Document housekeeping failed")
