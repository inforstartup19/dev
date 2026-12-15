"""Serialize Blob writes and erasure against the same document transaction."""

from sqlalchemy import select, text

from campus_api.models import DocumentErasureRequest, VaultDocument


def lock_document(db, document_id, vault_id):
    # SQLite ignores FOR UPDATE. These callers start a fresh transaction, so an
    # immediate write transaction provides the same serialization in local DEV.
    if db.bind.dialect.name == "sqlite":
        db.execute(text("BEGIN IMMEDIATE"))
    return db.scalar(
        select(VaultDocument)
        .where(VaultDocument.id == document_id, VaultDocument.vault_id == vault_id)
        # PostgreSQL: NO KEY UPDATE also permits the erasure request's foreign-key
        # check while a Blob upload or promotion is in progress.
        .with_for_update(key_share=True)
        .execution_options(populate_existing=True)
    )


def erasure_requested(db, document_id):
    return (
        db.scalar(
            select(DocumentErasureRequest.id).where(
                DocumentErasureRequest.document_id == document_id
            )
        )
        is not None
    )
