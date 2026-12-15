"""Campus data stays scoped by PostgreSQL RLS even if an endpoint forgets a check."""

import pytest
from sqlalchemy import insert, select, text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import Session

from campus_api.db import bind_actor
from campus_api.models import Project, Review, SpaceMembership, Submission, TeamMembership

CAMPUS_TABLES = (
    "spaces, space_memberships, teams, team_memberships, invitations, projects, "
    "submissions, reviews, audit_events"
)


def user_id(api, actor):
    return api.request("GET", "/me", actor).json()["id"]


@pytest.fixture
def campus_rls(protected_api):
    api, engine, admin = protected_api
    with engine.connect() as runtime:
        role = runtime.scalar(text("SELECT current_user"))
    with admin.begin() as conn:
        # Broad grants on purpose: the policies, not missing grants, must do the scoping.
        conn.execute(text(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {CAMPUS_TABLES} TO {role}"))
    return api, engine, admin


def reviewed_project(api):
    space, team, project = api.project()
    submission = api.request(
        "POST",
        f"/projects/{project['id']}/submissions",
        "alice",
        json={"note": "Primera versió del treball"},
    )
    assert submission.status_code == 201, submission.text
    review = api.request(
        "POST",
        f"/submissions/{submission.json()['id']}/reviews",
        "teacher",
        json={"scores": [8, 7, 9, 6], "feedback": "Bon punt de partida."},
    )
    assert review.status_code == 201, review.text
    return space, team, project, submission.json(), review.json()


def test_campus_flow_works_and_rows_stay_scoped_under_rls(campus_rls):
    api, engine, _admin = campus_rls

    # The whole teaching flow still works for legitimate users.
    space, team, project = api.project()
    other_team = api.request(
        "POST", f"/spaces/{space['id']}/teams", "alice", json={"name": "Segon equip"}
    )
    assert other_team.status_code == 201, other_team.text
    api.enroll(space["id"], "bob")
    bob_team = api.request("POST", f"/spaces/{space['id']}/teams", "bob", json={"name": "Bob"})
    assert bob_team.status_code == 201, bob_team.text
    submission = api.request(
        "POST",
        f"/projects/{project['id']}/submissions",
        "alice",
        json={"note": "Primera versió del treball"},
    )
    assert submission.status_code == 201, submission.text
    review = api.request(
        "POST",
        f"/submissions/{submission.json()['id']}/reviews",
        "teacher",
        json={
            "scores": [8, 7, 9, 6],
            "feedback": "Bon punt de partida.",
        },
    )
    assert review.status_code == 201, review.text
    assert (
        api.request("GET", f"/projects/{project['id']}/submissions", "teacher").status_code == 200
    )

    teacher, alice, bob, outsider = (
        user_id(api, name) for name in ("teacher", "alice", "bob", "outsider")
    )
    queries = {
        "projects": "SELECT id FROM projects",
        "submissions": "SELECT id FROM submissions",
        "reviews": "SELECT id FROM reviews",
        "teams": "SELECT id FROM teams",
        "spaces": "SELECT id FROM spaces",
        "audit_events": "SELECT id FROM audit_events",
    }
    with Session(engine) as db:
        # Unfiltered queries: RLS alone decides what each actor sees.
        bind_actor(db, bob)
        assert db.scalars(text(queries["projects"])).all() == []
        assert db.scalars(text(queries["submissions"])).all() == []
        assert db.scalars(text(queries["reviews"])).all() == []
        assert db.scalars(text(queries["teams"])).all() == [bob_team.json()["id"]]
        db.rollback()
        bind_actor(db, outsider)
        for query in queries.values():
            assert db.scalars(text(query)).all() == []
        db.rollback()
        bind_actor(db, alice)
        assert db.scalars(text(queries["projects"])).all() == [project["id"]]
        assert db.scalars(text(queries["reviews"])).all() == [review.json()["id"]]
        assert len(db.scalars(text(queries["teams"])).all()) == 2
        db.rollback()
        bind_actor(db, teacher)
        assert db.scalars(text(queries["projects"])).all() == [project["id"]]
        assert db.scalars(text(queries["reviews"])).all() == [review.json()["id"]]
        assert len(db.scalars(text(queries["teams"])).all()) == 3
        db.rollback()

        # Writes are scoped too: bob cannot submit to or bump alice's project.
        bind_actor(db, bob)
        assert (
            db.execute(
                text("UPDATE projects SET next_version = next_version + 1 WHERE id = :id"),
                {"id": project["id"]},
            ).rowcount
            == 0
        )
        db.rollback()
        assert (
            api.request(
                "POST",
                f"/projects/{project['id']}/submissions",
                "bob",
                json={"note": "Intent d’un altre equip"},
            ).status_code
            == 404
        )


@pytest.mark.parametrize("new_role", [None, "teacher"], ids=["revoked", "no-longer-student"])
def test_student_writes_require_current_space_membership_and_role(campus_rls, new_role):
    api, engine, admin = campus_rls
    space, team, project, submission, review = reviewed_project(api)
    alice = user_id(api, "alice")
    with admin.begin() as conn:
        if new_role is None:
            conn.execute(
                SpaceMembership.__table__.delete().where(
                    SpaceMembership.space_id == space["id"], SpaceMembership.user_id == alice
                )
            )
        else:
            conn.execute(
                SpaceMembership.__table__.update()
                .where(SpaceMembership.space_id == space["id"], SpaceMembership.user_id == alice)
                .values(role=new_role)
            )
        # Revoking the space or changing its role does not cascade to this row.
        assert (
            conn.scalar(select(TeamMembership.team_id).where(TeamMembership.user_id == alice))
            == team["id"]
        )

    with Session(engine) as db:
        bind_actor(db, alice)
        visible = new_role == "teacher"
        for table, row in (
            ("teams", team),
            ("projects", project),
            ("submissions", submission),
            ("reviews", review),
        ):
            assert db.scalars(text(f"SELECT id FROM {table}")).all() == (
                [row["id"]] if visible else []
            )
        assert (
            db.execute(
                text("UPDATE projects SET next_version = next_version + 1 WHERE id = :id"),
                {"id": project["id"]},
            ).rowcount
            == 0
        )
        db.rollback()
        # Plain SQL inserts bypass API authorization deliberately. Existing team
        # membership must not resurrect access or confer a student's write role.
        for statement in (
            insert(Project).values(
                team_id=team["id"],
                title="Projecte no autoritzat",
                description="Intent amb afiliació d'equip residual.",
                category="Prova",
            ),
            insert(Submission).values(
                project_id=project["id"],
                version_number=2,
                note="Intent de lliurament sense rol vigent.",
                submitted_by=alice,
            ),
        ):
            bind_actor(db, alice)
            with pytest.raises(ProgrammingError, match="row-level security"):
                db.execute(statement)
            db.rollback()

    expected_read = 200 if new_role == "teacher" else 404
    assert api.request("GET", f"/projects/{project['id']}", "alice").status_code == expected_read
    assert (
        api.request(
            "POST",
            f"/projects/{project['id']}/submissions",
            "alice",
            json={"note": "Intent amb una afiliació que ha canviat."},
        ).status_code
        == 404
    )
    # The current teacher still sees the work. Restoring explicit student
    # membership restores access without rebuilding or losing that work.
    assert api.request("GET", f"/projects/{project['id']}", "teacher").status_code == 200
    with Session(admin) as db:
        db.merge(SpaceMembership(space_id=space["id"], user_id=alice, role="student"))
        db.commit()
    restored = api.request(
        "POST",
        f"/projects/{project['id']}/submissions",
        "alice",
        json={"note": "Nova versió després de restablir l'afiliació."},
    )
    assert restored.status_code == 201, restored.text
    assert restored.json()["version_number"] == 2


def test_revoked_teacher_loses_review_and_cross_actor_audit_access(campus_rls):
    api, engine, admin = campus_rls
    space, _team, project, _submission, review = reviewed_project(api)
    teacher, alice = (user_id(api, actor) for actor in ("teacher", "alice"))
    with Session(engine) as db:
        bind_actor(db, teacher)
        assert db.scalars(select(Review.id)).all() == [review["id"]]
        assert set(db.scalars(text("SELECT actor_id FROM audit_events"))) == {teacher, alice}
    with admin.begin() as conn:
        conn.execute(
            SpaceMembership.__table__.delete().where(
                SpaceMembership.space_id == space["id"], SpaceMembership.user_id == teacher
            )
        )
    with Session(engine) as db:
        bind_actor(db, teacher)
        for table in ("teams", "projects", "submissions", "reviews"):
            assert db.scalars(text(f"SELECT id FROM {table}")).all() == []
        # The audit policy intentionally retains the actor's own history. It
        # must no longer expose other participants' events after teacher revocation.
        assert set(db.scalars(text("SELECT actor_id FROM audit_events"))) == {teacher}
    assert api.request("GET", f"/projects/{project['id']}", "teacher").status_code == 404
