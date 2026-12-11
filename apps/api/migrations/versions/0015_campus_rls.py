"""Row-level security for Campus teaching data (defence in depth).

Revision ID: 0015
Revises: 0014

Mirrors the checks in campus_api/access.py so that a missing check in a future
endpoint cannot expose another team's projects, submissions or reviews:

- spaces: creator or member.
- teams: the space's teacher or a member of the team.
- projects, submissions, reviews: visible when the parent team is visible
  (nested RLS); written only by team members (projects, submissions) or the
  space's teacher (reviews).
- audit_events: written by the actor; read by the actor or the space's teacher.

space_memberships, team_memberships, invitations and users stay without RLS:
the policies above are built on the membership tables (a policy that reads its
own table recurses), and invitations must be found by token hash by people who
are not members yet.
"""

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None
ACTOR = "NULLIF(current_setting('app.actor_id', true), '')"
TABLES = ("spaces", "teams", "projects", "submissions", "reviews", "audit_events")


def role_in_space(space, role):
    return (
        f"EXISTS (SELECT 1 FROM space_memberships sm WHERE sm.space_id = {space} "
        f"AND sm.user_id = {ACTOR} AND sm.role = '{role}')"
    )


def team_member(team):
    return (
        f"EXISTS (SELECT 1 FROM team_memberships tm WHERE tm.team_id = {team} "
        f"AND tm.user_id = {ACTOR})"
    )


POLICIES = {
    "spaces": [
        (
            "spaces_read",
            "SELECT",
            f"USING (created_by = {ACTOR} OR EXISTS (SELECT 1 FROM space_memberships sm "
            f"WHERE sm.space_id = spaces.id AND sm.user_id = {ACTOR}))",
        ),
        ("spaces_create", "INSERT", f"WITH CHECK (created_by = {ACTOR})"),
    ],
    "teams": [
        (
            "teams_read",
            "SELECT",
            f"USING ({role_in_space('teams.space_id', 'teacher')} OR {team_member('teams.id')})",
        ),
        ("teams_create", "INSERT", f"WITH CHECK ({role_in_space('teams.space_id', 'student')})"),
    ],
    "projects": [
        (
            "projects_read",
            "SELECT",
            "USING (EXISTS (SELECT 1 FROM teams t WHERE t.id = projects.team_id))",
        ),
        ("projects_create", "INSERT", f"WITH CHECK ({team_member('projects.team_id')})"),
        (
            "projects_version",
            "UPDATE",
            f"USING ({team_member('projects.team_id')}) "
            f"WITH CHECK ({team_member('projects.team_id')})",
        ),
    ],
    "submissions": [
        (
            "submissions_read",
            "SELECT",
            "USING (EXISTS (SELECT 1 FROM projects p WHERE p.id = submissions.project_id))",
        ),
        (
            "submissions_create",
            "INSERT",
            f"WITH CHECK (submitted_by = {ACTOR} AND EXISTS (SELECT 1 FROM projects p "
            f"WHERE p.id = submissions.project_id AND {team_member('p.team_id')}))",
        ),
    ],
    "reviews": [
        (
            "reviews_read",
            "SELECT",
            "USING (EXISTS (SELECT 1 FROM submissions s WHERE s.id = reviews.submission_id))",
        ),
        (
            "reviews_create",
            "INSERT",
            f"WITH CHECK (reviewer_id = {ACTOR} AND EXISTS (SELECT 1 FROM submissions s "
            f"JOIN projects p ON p.id = s.project_id JOIN teams t ON t.id = p.team_id "
            f"WHERE s.id = reviews.submission_id AND {role_in_space('t.space_id', 'teacher')}))",
        ),
    ],
    "audit_events": [
        (
            "audit_read",
            "SELECT",
            f"USING (actor_id = {ACTOR} OR {role_in_space('audit_events.space_id', 'teacher')})",
        ),
        ("audit_create", "INSERT", f"WITH CHECK (actor_id = {ACTOR})"),
    ],
}


def upgrade():
    if op.get_bind().dialect.name != "postgresql":
        return
    for table, policies in POLICIES.items():
        op.execute(sa.text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
        op.execute(sa.text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
        for name, command, clause in policies:
            op.execute(sa.text(f"CREATE POLICY {name} ON {table} FOR {command} {clause}"))


def downgrade():
    if op.get_bind().dialect.name != "postgresql":
        return
    for table, policies in POLICIES.items():
        for name, _command, _clause in policies:
            op.execute(sa.text(f"DROP POLICY {name} ON {table}"))
        op.execute(sa.text(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY"))
        op.execute(sa.text(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY"))
