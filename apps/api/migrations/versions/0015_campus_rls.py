"""Row-level security for Campus teaching data (defence in depth).

Revision ID: 0015
Revises: 0014

Mirrors the checks in campus_api/access.py so that a missing check in a future
endpoint cannot expose another team's projects, submissions or reviews:

- spaces: creator or member.
- teams: a current space teacher or a current student who belongs to the team.
- projects, submissions, reviews: visible when the parent team is visible
  (nested RLS); written only by current students in the team (projects,
  submissions) or the space's current teacher (reviews). A residual team
  membership after space revocation or role change grants no student writes.
- audit_events: written by the actor; read by the actor or the space's teacher.
  Own audit history remains readable after revocation; cross-actor teacher
  access requires current membership.

space_memberships, team_memberships, invitations and users stay without RLS:
the policies above are built on the membership tables (a policy that reads its
own table recurses), and invitations must be found by token hash by people who
are not members yet.

The user-first membership indexes already exist in 0001:
ix_space_membership_user (user_id, space_id) and
ix_team_membership_user (user_id, team_id). Do not duplicate them here.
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


def team_member(team, space):
    return (
        f"({role_in_space(space, 'student')} AND EXISTS "
        f"(SELECT 1 FROM team_memberships tm WHERE tm.team_id = {team} "
        f"AND tm.user_id = {ACTOR}))"
    )


def writable_team(team):
    # Only use this indirect lookup on child tables. teams_read uses its own
    # space_id directly to avoid recursively querying teams from its policy.
    return (
        f"EXISTS (SELECT 1 FROM teams member_team WHERE member_team.id = {team} "
        f"AND {team_member('member_team.id', 'member_team.space_id')})"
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
            f"USING ({role_in_space('teams.space_id', 'teacher')} "
            f"OR {team_member('teams.id', 'teams.space_id')})",
        ),
        ("teams_create", "INSERT", f"WITH CHECK ({role_in_space('teams.space_id', 'student')})"),
    ],
    "projects": [
        (
            "projects_read",
            "SELECT",
            "USING (EXISTS (SELECT 1 FROM teams t WHERE t.id = projects.team_id))",
        ),
        ("projects_create", "INSERT", f"WITH CHECK ({writable_team('projects.team_id')})"),
        (
            "projects_version",
            "UPDATE",
            f"USING ({writable_team('projects.team_id')}) "
            f"WITH CHECK ({writable_team('projects.team_id')})",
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
            f"WHERE p.id = submissions.project_id AND {writable_team('p.team_id')}))",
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
