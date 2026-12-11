"""Owner-requested document erasure and expiry of abandoned uploads.

Revision ID: 0014
Revises: 0013

- The vault owner files an erasure request. The API role only INSERTs the
  request: it gains no new UPDATE rights on vault_documents, so permissive
  UPDATE policies cannot be combined to move a document between states.
- The scanner worker (trusted, separate login) erases every Blob version,
  overwrites the filename, marks the row as deleted and closes the request.
- The scanner worker can also mark uploads abandoned for 15 minutes as failed.
"""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None
ACTOR = "NULLIF(current_setting('app.actor_id', true), '')"
OLD_STATUSES = "status IN ('uploading', 'quarantined', 'released', 'blocked', 'failed')"
NEW_STATUSES = "status IN ('uploading', 'quarantined', 'released', 'blocked', 'failed', 'deleted')"
DELETED_STATE = "(status = 'deleted') = (deleted_at IS NOT NULL)"


def upgrade():
    with op.batch_alter_table("vault_documents") as batch:
        batch.add_column(sa.Column("deleted_at", sa.DateTime(timezone=True)))
        batch.drop_constraint("ck_document_status", type_="check")
        batch.create_check_constraint("ck_document_status", NEW_STATUSES)
        batch.create_check_constraint("ck_document_deleted_state", DELETED_STATE)
    op.create_table(
        "document_erasure_requests",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("document_id", sa.String(36), nullable=False),
        sa.Column("vault_id", sa.String(36), nullable=False),
        sa.Column("requested_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["document_id", "vault_id"],
            ["vault_documents.id", "vault_documents.vault_id"],
            name="fk_erasure_document_vault",
        ),
        sa.UniqueConstraint("document_id", name="uq_erasure_document"),
    )
    op.create_index(
        "ix_document_erasure_requests_vault_id", "document_erasure_requests", ["vault_id"]
    )
    if op.get_bind().dialect.name != "postgresql":
        return
    member = (
        f"EXISTS (SELECT 1 FROM vault_memberships m WHERE "
        f"m.vault_id=document_erasure_requests.vault_id AND m.user_id={ACTOR})"
    )
    owner = (
        f"EXISTS (SELECT 1 FROM vault_memberships m WHERE "
        f"m.vault_id=document_erasure_requests.vault_id AND m.user_id={ACTOR} "
        f"AND m.role='owner')"
    )
    requested = (
        "EXISTS (SELECT 1 FROM document_erasure_requests r WHERE "
        "r.document_id=vault_documents.id AND r.vault_id=vault_documents.vault_id)"
    )
    op.execute(sa.text("ALTER TABLE document_erasure_requests ENABLE ROW LEVEL SECURITY"))
    op.execute(sa.text("ALTER TABLE document_erasure_requests FORCE ROW LEVEL SECURITY"))
    op.execute(sa.text("GRANT SELECT, INSERT ON document_erasure_requests TO incfs_documents_api"))
    op.execute(
        sa.text(
            f"CREATE POLICY erasure_read ON document_erasure_requests FOR SELECT "
            f"TO incfs_documents_api USING ({member})"
        )
    )
    op.execute(
        sa.text(
            f"CREATE POLICY erasure_create ON document_erasure_requests FOR INSERT "
            f"TO incfs_documents_api WITH CHECK ({owner} AND requested_by={ACTOR} "
            f"AND completed_at IS NULL)"
        )
    )
    op.execute(sa.text("GRANT SELECT ON document_erasure_requests TO incfs_scanner"))
    op.execute(sa.text("GRANT UPDATE (completed_at) ON document_erasure_requests TO incfs_scanner"))
    op.execute(
        sa.text(
            "CREATE POLICY erasure_scanner_read ON document_erasure_requests FOR SELECT "
            "TO incfs_scanner USING (true)"
        )
    )
    op.execute(
        sa.text(
            "CREATE POLICY erasure_scanner_complete ON document_erasure_requests FOR UPDATE "
            "TO incfs_scanner USING (completed_at IS NULL) WITH CHECK (completed_at IS NOT NULL)"
        )
    )
    op.execute(sa.text("GRANT UPDATE (filename, deleted_at) ON vault_documents TO incfs_scanner"))
    op.execute(
        sa.text(
            f"CREATE POLICY scanner_erase ON vault_documents FOR UPDATE TO incfs_scanner "
            f"USING (status <> 'deleted' AND {requested}) "
            f"WITH CHECK (status = 'deleted' AND deleted_at IS NOT NULL AND {requested})"
        )
    )
    op.execute(
        sa.text(
            "CREATE POLICY scanner_expire ON vault_documents FOR UPDATE TO incfs_scanner "
            "USING (status = 'uploading' AND created_at < now() - interval '15 minutes') "
            "WITH CHECK (status = 'failed')"
        )
    )


def downgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.text("DROP POLICY scanner_expire ON vault_documents"))
        op.execute(sa.text("DROP POLICY scanner_erase ON vault_documents"))
        op.execute(
            sa.text("REVOKE UPDATE (filename, deleted_at) ON vault_documents FROM incfs_scanner")
        )
    op.drop_index("ix_document_erasure_requests_vault_id", table_name="document_erasure_requests")
    op.drop_table("document_erasure_requests")
    with op.batch_alter_table("vault_documents") as batch:
        batch.drop_constraint("ck_document_deleted_state", type_="check")
    # Deleted rows cannot be represented by the previous schema; keep them as failed.
    op.execute(sa.text("UPDATE vault_documents SET status = 'failed' WHERE status = 'deleted'"))
    with op.batch_alter_table("vault_documents") as batch:
        batch.drop_constraint("ck_document_status", type_="check")
        batch.create_check_constraint("ck_document_status", OLD_STATUSES)
        batch.drop_column("deleted_at")
