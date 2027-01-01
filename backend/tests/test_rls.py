"""Row Level Security tests.

These exercise the database the way a hostile client would: switch to the
`authenticated` role, publish JWT claims, and try to read or write rows that do
not belong to the caller. The API is not involved, so a failure here is a
policy bug rather than an application bug.
"""

from __future__ import annotations

import contextlib

import psycopg
import pytest

from tests.support import as_anon, as_profile, connect, fetch, fetchone, value


def test_own_profile_visible_others_hidden_by_scope(seeded):
    with as_profile(profile_id=seeded["alice"]) as cur:
        ids = {str(r["id"]) for r in fetch(cur, "select id from public.profiles")}
    assert seeded["alice"] in ids
    assert seeded["bob"] in ids, "all_students visibility is discoverable"
    assert seeded["carol"] in ids, "same-university profile is discoverable"
    assert seeded["hidden"] not in ids, "hidden profile must not be discoverable"


def test_university_scoped_profile_hidden_from_other_institution(seeded):
    # Bob studies at Mar Ivanios; Carol only shares St. Berchmans profiles.
    with as_profile(profile_id=seeded["bob"]) as cur:
        ids = {str(r["id"]) for r in fetch(cur, "select id from public.profiles")}
    assert seeded["carol"] not in ids
    assert seeded["hidden"] not in ids


def test_academic_record_is_private(seeded):
    with as_profile(profile_id=seeded["bob"]) as cur:
        rows = fetch(cur, "select * from public.student_academic")
    assert all(str(r["profile_id"]) == seeded["bob"] for r in rows)

    with as_profile(profile_id=seeded["admin"]) as cur:
        rows = fetch(cur, "select profile_id from public.student_academic")
    assert {str(r["profile_id"]) for r in rows} >= {seeded["alice"], seeded["bob"]}


def test_cannot_update_another_profile(seeded):
    # A filtered UPDATE silently matches zero rows; the point is that Alice's
    # row is untouched, whichever way PostgreSQL reports it.
    with as_profile(profile_id=seeded["bob"]) as cur:
        cur.execute("update public.profiles set bio = 'pwned' where id = %s", (seeded["alice"],))
        assert cur.rowcount == 0

    with as_profile(profile_id=seeded["admin"]) as cur:
        assert value(cur, "select bio from public.profiles where id = %s", (seeded["alice"],)) != "pwned"


def test_student_cannot_promote_self(seeded):
    with pytest.raises(psycopg.errors.Error):
        with as_profile(profile_id=seeded["alice"]) as cur:
            cur.execute("update public.profiles set role = 'admin' where id = %s",
                        (seeded["alice"],))

    with connect() as admin_conn, admin_conn.cursor() as cur:
        assert value(cur, "select role from public.profiles where id = %s",
                     (seeded["alice"],)) == "student"


def test_restricted_student_cannot_lift_own_restriction(seeded):
    with connect() as admin_conn, admin_conn.cursor() as cur:
        cur.execute("update public.profiles set status = 'restricted' where id = %s",
                    (seeded["hidden"],))

    # Either the row is invisible to the caller or the guard raises; both leave
    # the restriction in place.
    with as_profile(profile_id=seeded["hidden"]) as cur:
        with contextlib.suppress(psycopg.errors.InsufficientPrivilege):
            cur.execute("update public.profiles set status = 'active' where id = %s",
                        (seeded["hidden"],))
            assert cur.rowcount == 0

    with connect() as admin_conn, admin_conn.cursor() as cur:
        assert value(cur, "select status from public.profiles where id = %s",
                     (seeded["hidden"],)) == "restricted"


def test_recipient_cannot_redirect_a_request_to_another_student(seeded):
    # Bob holds the pending request from Alice; rewriting the sender would let
    # him open a conversation with an unrelated student.
    with pytest.raises(psycopg.errors.Error):
        with as_profile(profile_id=seeded["bob"]) as cur:
            cur.execute(
                "update public.connection_requests set sender_id = %s where id = %s",
                (seeded["carol"], seeded["request"]),
            )

    with connect() as admin_conn, admin_conn.cursor() as cur:
        assert str(value(cur, "select sender_id from public.connection_requests where id = %s",
                         (seeded["request"],))) == seeded["alice"]


def test_member_cannot_move_their_row_into_another_conversation(seeded):
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "insert into public.connection_requests "
            "(sender_id, recipient_id, subject, message, status, responded_at) "
            "values (%s, %s, 'Discrete Maths', 'Study group', 'accepted', now()) returning id",
            (seeded["bob"], seeded["carol"]),
        )
        other_request = str(cur.fetchone()["id"])
        cur.execute("insert into public.conversations (request_id) values (%s) returning id",
                    (other_request,))
        other = str(cur.fetchone()["id"])
        cur.executemany(
            "insert into public.conversation_members (conversation_id, profile_id) values (%s, %s)",
            [(other, seeded["bob"]), (other, seeded["carol"])],
        )

    # Committed, so the membership rows this test tries to move really exist.
    with as_profile(profile_id=seeded["bob"], commit=True) as cur:
        cur.execute("update public.connection_requests set status = 'accepted' where id = %s",
                    (seeded["request"],))
    with connect() as conn, conn.cursor() as cur:
        mine = str(value(cur, "select id from public.conversations where request_id = %s",
                         (seeded["request"],)))
        assert value(cur, "select count(*) from public.conversation_members "
                          "where conversation_id = %s and profile_id = %s", (mine, seeded["alice"])) == 1

    # Joining another student's conversation would hand over its whole history.
    # The column grant refuses it first; the guard trigger is the second line of
    # defence for any role that may update the row.
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_profile(profile_id=seeded["alice"]) as cur:
            cur.execute("update public.conversation_members set conversation_id = %s "
                        "where profile_id = %s", (other, seeded["alice"]))

    with connect() as conn, conn.cursor() as cur:
        assert str(value(cur, "select conversation_id from public.conversation_members "
                              "where profile_id = %s", (seeded["alice"],))) == mine


def test_requests_only_visible_to_participants(seeded):
    with as_profile(profile_id=seeded["carol"]) as cur:
        assert fetch(cur, "select id from public.connection_requests") == []

    with as_profile(profile_id=seeded["bob"]) as cur:
        assert len(fetch(cur, "select id from public.connection_requests")) == 1

    with as_profile(profile_id=seeded["admin"]) as cur:
        assert len(fetch(cur, "select id from public.connection_requests")) == 1


def test_cannot_send_request_on_behalf_of_someone_else(seeded):
    with as_profile(profile_id=seeded["carol"]) as cur:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cur.execute(
                "insert into public.connection_requests (sender_id, recipient_id, subject, message) "
                "values (%s, %s, 'Mathematics', 'hello')",
                (seeded["alice"], seeded["bob"]),
            )


def test_cannot_invite_hidden_profile(seeded):
    with as_profile(profile_id=seeded["alice"]) as cur:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cur.execute(
                "insert into public.connection_requests (sender_id, recipient_id, subject, message) "
                "values (%s, %s, 'Mathematics', 'hello')",
                (seeded["alice"], seeded["hidden"]),
            )


def test_duplicate_live_request_is_rejected(seeded):
    with as_profile(profile_id=seeded["bob"]) as cur:
        with pytest.raises(psycopg.errors.UniqueViolation):
            cur.execute(
                "insert into public.connection_requests (sender_id, recipient_id, subject, message) "
                "values (%s, %s, 'Python Programming', 'reverse duplicate')",
                (seeded["bob"], seeded["alice"]),
            )


def test_sender_cannot_accept_own_request(seeded):
    with as_profile(profile_id=seeded["alice"]) as cur:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cur.execute(
                "update public.connection_requests set status = 'accepted' where id = %s",
                (seeded["request"],),
            )


def test_recipient_can_accept_and_conversation_is_created(seeded):
    with as_profile(profile_id=seeded["bob"]) as cur:
        cur.execute(
            "update public.connection_requests set status = 'accepted' where id = %s",
            (seeded["request"],),
        )
        conv = fetchone(cur, "select id from public.conversations")
        assert conv is not None
        members = fetch(cur, "select profile_id from public.conversation_members")
        assert {str(m["profile_id"]) for m in members} == {seeded["alice"], seeded["bob"]}
        cur.execute("insert into public.messages (conversation_id, sender_id, body) values (%s, %s, 'hi')",
                    (conv["id"], seeded["bob"]))


def test_message_requires_accepted_connection(seeded):
    # Alice and Bob are connected; Carol is not part of that conversation.
    with as_profile(profile_id=seeded["bob"], commit=True) as cur:
        cur.execute("update public.connection_requests set status = 'accepted' where id = %s",
                    (seeded["request"],))
        conv = fetchone(cur, "select id from public.conversations")
    with as_profile(profile_id=seeded["carol"]) as cur:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cur.execute(
                "insert into public.messages (conversation_id, sender_id, body) values (%s, %s, 'sneaky')",
                (conv["id"], seeded["carol"]),
            )


def test_non_member_cannot_read_conversation(seeded):
    with as_profile(profile_id=seeded["bob"]) as cur:
        cur.execute("update public.connection_requests set status = 'accepted' where id = %s",
                    (seeded["request"],))
        conv = fetchone(cur, "select id from public.conversations")
    with as_profile(profile_id=seeded["carol"]) as cur:
        assert fetch(cur, "select id from public.conversations where id = %s", (conv["id"],)) == []
        assert fetch(cur, "select id from public.messages where conversation_id = %s", (conv["id"],)) == []


def test_audit_log_is_admin_only(seeded):
    with as_profile(profile_id=seeded["alice"]) as cur:
        assert fetch(cur, "select id from public.audit_log") == []
    with as_profile(profile_id=seeded["admin"]) as cur:
        cur.execute(
            "select public.record_audit(%s, 'test.action', 'test', '1', null, '{\"ok\":true}'::jsonb)",
            (seeded["admin"],),
        )
        assert len(fetch(cur, "select id from public.audit_log")) == 1


def test_catalogue_publication_rules(seeded):
    with as_anon(seeded["url"]) as cur:
        names = {r["name"] for r in fetch(cur, "select name from public.institutions")}
        assert names == {"Test College"}
        assert len(fetch(cur, "select id from public.programmes")) == 1
        assert len(fetch(cur, "select id from public.eligibility_rules")) == 1

    with as_profile(profile_id=seeded["admin"]) as cur:
        names = {r["name"] for r in fetch(cur, "select name from public.institutions")}
        assert names == {"Test College", "Draft College"}


def test_expired_verified_programme_disappears(seeded):
    with as_profile(profile_id=seeded["admin"], commit=True) as cur:
        cur.execute("update public.programmes set expires_at = current_date - 1 where id = %s",
                    (seeded["programme"],))
    with as_anon(seeded["url"]) as cur:
        assert fetch(cur, "select id from public.programmes") == []
        assert fetch(cur, "select id from public.eligibility_rules") == []


def test_saved_programmes_are_private(seeded):
    with as_profile(profile_id=seeded["alice"]) as cur:
        cur.execute(
            "insert into public.saved_programmes (profile_id, programme_id, position) values (%s, %s, 0)",
            (seeded["alice"], seeded["programme"]),
        )
    with as_profile(profile_id=seeded["bob"]) as cur:
        assert fetch(cur, "select * from public.saved_programmes") == []


def test_cannot_report_someone_invisible(seeded):
    with as_profile(profile_id=seeded["bob"]) as cur:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cur.execute(
                "insert into public.reports (reporter_id, reported_id, category, details) "
                "values (%s, %s, 'Commercial spam', 'hidden profile')",
                (seeded["bob"], seeded["hidden"]),
            )


def test_blocked_peer_names_are_own_list_only(seeded):
    with as_profile(profile_id=seeded["alice"], commit=True) as cur:
        cur.execute(
            "insert into public.blocks (blocker_id, blocked_id) values (%s, %s)",
            (seeded["alice"], seeded["bob"]),
        )
    with as_profile(profile_id=seeded["alice"]) as cur:
        names = value(cur, "select public.blocked_peers()")
        assert names == [{"id": seeded["bob"], "name": "Bob Nair"}]
        # The blocked profile itself stays invisible to ordinary queries.
        assert fetch(cur, "select id from public.profiles where id = %s", (seeded["bob"],)) == []
    with as_profile(profile_id=seeded["carol"]) as cur:
        assert value(cur, "select public.blocked_peers(%s)", (seeded["alice"],)) == []
        assert value(cur, "select public.blocked_peers()") == []


def test_recipient_cannot_edit_request_metadata(seeded):
    # Accepting a request must not be a chance to rewrite what was asked for.
    for column, value in (("programme", "'BCA'"), ("expires_at", "now() + interval '365 days'")):
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with as_profile(profile_id=seeded["bob"]) as cur:
                cur.execute(
                    f"update public.connection_requests set {column} = {value} where id = %s",
                    (seeded["request"],),
                )


def test_member_cannot_rewind_the_read_marker(seeded):
    with as_profile(profile_id=seeded["bob"], commit=True) as cur:
        cur.execute("update public.connection_requests set status = 'accepted' where id = %s",
                    (seeded["request"],))
        cur.execute("update public.conversation_members set last_read_at = now() "
                    "where profile_id = %s", (seeded["bob"],))

    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_profile(profile_id=seeded["bob"]) as cur:
            cur.execute("update public.conversation_members set last_read_at = null "
                        "where profile_id = %s", (seeded["bob"],))


def test_student_cannot_write_audit_entries(seeded):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_profile(profile_id=seeded["alice"]) as cur:
            cur.execute(
                "select public.record_audit(%s, 'profile.delete', 'profile', %s, null, null)",
                (seeded["alice"], seeded["alice"]),
            )


def test_expired_invitation_cannot_be_accepted(seeded):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("update public.connection_requests "
                    "set expires_at = now() - interval '1 day' where id = %s",
                    (seeded["request"],))
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_profile(profile_id=seeded["bob"]) as cur:
            cur.execute("update public.connection_requests set status = 'accepted' "
                        "where id = %s", (seeded["request"],))
    with connect() as conn, conn.cursor() as cur:
        assert value(cur, "select status::text from public.connection_requests where id = %s",
                     (seeded["request"],)) == "pending"
