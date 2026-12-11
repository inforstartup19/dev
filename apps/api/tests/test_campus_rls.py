"""Campus data stays scoped by PostgreSQL RLS even if an endpoint forgets a check."""

from sqlalchemy import text
from sqlalchemy.orm import Session

from campus_api.db import bind_actor

CAMPUS_TABLES = (
    "spaces, space_memberships, teams, team_memberships, invitations, projects, "
    "submissions, reviews, audit_events"
)


def user_id(api, actor):
    return api.request("GET", "/me", actor).json()["id"]


def test_campus_flow_works_and_rows_stay_scoped_under_rls(protected_api):
    api, engine, admin = protected_api
    with engine.connect() as runtime:
        role = runtime.scalar(text("SELECT current_user"))
    with admin.begin() as conn:
        # Broad grants on purpose: the policies, not missing grants, must do the scoping.
        conn.execute(text(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {CAMPUS_TABLES} TO {role}"))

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
        "teams": "SELECT id FROM teams",
        "spaces": "SELECT id FROM spaces",
    }
    with Session(engine) as db:
        # Unfiltered queries: RLS alone decides what each actor sees.
        bind_actor(db, bob)
        assert db.scalars(text(queries["projects"])).all() == []
        assert db.scalars(text(queries["submissions"])).all() == []
        assert db.scalars(text(queries["teams"])).all() == [bob_team.json()["id"]]
        db.rollback()
        bind_actor(db, outsider)
        for query in queries.values():
            assert db.scalars(text(query)).all() == []
        db.rollback()
        bind_actor(db, alice)
        assert db.scalars(text(queries["projects"])).all() == [project["id"]]
        assert len(db.scalars(text(queries["teams"])).all()) == 2
        db.rollback()
        bind_actor(db, teacher)
        assert db.scalars(text(queries["projects"])).all() == [project["id"]]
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
