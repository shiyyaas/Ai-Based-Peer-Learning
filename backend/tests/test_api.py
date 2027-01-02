"""API behaviour tests: authentication, profiles, peers, messaging, catalogue, admin.

These run the real FastAPI application against a real PostgreSQL database with
the real migrations and RLS policies. Nothing is mocked.
"""

from __future__ import annotations

import base64
from io import BytesIO
import uuid
from urllib.parse import quote

import pytest
from PIL import Image

from app import notifications
from tests.conftest import DEMO_PASSWORD, login


# --------------------------------------------------------------------- health


def test_health_and_openapi(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    ready = client.get("/readyz").json()
    assert ready["status"] == "ready" and ready["database"] == "up"
    schema = client.get("/openapi.json").json()
    assert "/api/v1/auth/login" in schema["paths"]
    assert "/api/v1/snapshot" in schema["paths"]


# ----------------------------------------------------------------------- auth


def test_registration_login_and_session(client):
    email = f"new-{uuid.uuid4().hex[:8]}@example.test"
    created = client.post("/api/v1/auth/register", json={
        "name": "New Student", "email": email, "password": "Practice1", "acceptTerms": True,
    })
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["requiresVerification"] is False
    token = body["tokens"]["accessToken"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/v1/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["account"]["name"] == "New Student"
    assert me.json()["account"]["setup"] is False

    duplicate = client.post("/api/v1/auth/register", json={
        "name": "Dup", "email": email, "password": "Practice1", "acceptTerms": True,
    })
    assert duplicate.status_code == 409

    wrong = client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPass1"})
    assert wrong.status_code == 401


def test_registration_survives_an_unreachable_mail_server(client, monkeypatch):
    from app.config import get_settings
    from tests.support import connect, fetchone

    settings = get_settings()
    monkeypatch.setattr(settings, "require_email_verification", True, raising=False)
    monkeypatch.setattr(settings, "smtp_host", "127.0.0.1", raising=False)
    monkeypatch.setattr(settings, "smtp_port", 9, raising=False)
    monkeypatch.setattr(settings, "smtp_from", "noreply@example.test", raising=False)
    # Keep the background worker out of this test so the retry path below is the
    # only thing that can touch the row.
    monkeypatch.setattr(notifications, "dispatch", lambda *args, **kwargs: None)

    email = f"offline-mail-{uuid.uuid4().hex[:8]}@example.test"
    created = client.post("/api/v1/auth/register", json={
        "name": "Offline Mail", "email": email, "password": "Practice1", "acceptTerms": True,
    })
    assert created.status_code == 201, created.text
    assert created.json()["requiresVerification"] is True

    # The registration succeeds and the message is queued, never lost.
    with connect() as conn, conn.cursor() as cur:
        row = fetchone(cur, "select sent_at, attempts from public.email_outbox "
                            "where recipient = %s", (email,))
    assert row["sent_at"] is None

    # Delivery runs off the request path; the retry path records the failure.
    from app.db import Database
    db = Database(get_settings().database_url)
    db.open()
    try:
        notifications.flush(db, get_settings())
    finally:
        db.close()
    with connect() as conn, conn.cursor() as cur:
        row = fetchone(cur, "select sent_at, attempts, last_error from public.email_outbox "
                            "where recipient = %s", (email,))
    assert row["sent_at"] is None
    assert row["attempts"] == 1
    assert row["last_error"]


def test_weak_password_and_terms_rejected(client):
    weak = client.post("/api/v1/auth/register", json={
        "name": "Weak", "email": "weak@example.test", "password": "short", "acceptTerms": True,
    })
    assert weak.status_code == 422
    no_terms = client.post("/api/v1/auth/register", json={
        "name": "No Terms", "email": "noterms@example.test", "password": "Practice1",
        "acceptTerms": False,
    })
    assert no_terms.status_code == 422


def test_refresh_rotation_and_logout(client):
    response = client.post("/api/v1/auth/login",
                           json={"email": "alice@example.test", "password": DEMO_PASSWORD})
    tokens = response.json()
    refreshed = client.post("/api/v1/auth/refresh", json={"refreshToken": tokens["refreshToken"]})
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()
    assert new_tokens["refreshToken"] != tokens["refreshToken"]

    reused = client.post("/api/v1/auth/refresh", json={"refreshToken": tokens["refreshToken"]})
    assert reused.status_code == 401

    assert client.post("/api/v1/auth/logout",
                       json={"refreshToken": new_tokens["refreshToken"]}).status_code == 200
    assert client.post("/api/v1/auth/refresh",
                       json={"refreshToken": new_tokens["refreshToken"]}).status_code == 401


def test_password_reset_flow(client):
    requested = client.post("/api/v1/auth/forgot-password", json={"email": "alice@example.test"})
    assert requested.status_code == 202
    unknown = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.test"})
    assert unknown.status_code == 202, "must not reveal whether an address exists"

    headers = login(client, "alice@example.test")
    outbox = client.get("/api/v1/dev/outbox", headers=headers).json()["items"]
    body = next(item["body"] for item in outbox if item["recipient"] == "alice@example.test")
    token = body.split("token=")[1].split()[0]

    reset = client.post("/api/v1/auth/reset-password",
                        json={"token": token, "password": "ChangedPass1"})
    assert reset.status_code == 200
    assert client.post("/api/v1/auth/login",
                       json={"email": "alice@example.test", "password": "ChangedPass1"}).status_code == 200
    assert client.post("/api/v1/auth/login",
                       json={"email": "alice@example.test", "password": DEMO_PASSWORD}).status_code == 401


def test_change_password_revokes_sessions(client):
    headers = login(client, "alice@example.test")
    login_response = client.post("/api/v1/auth/login",
                                 json={"email": "alice@example.test", "password": DEMO_PASSWORD})
    refresh_token = login_response.json()["refreshToken"]
    changed = client.post("/api/v1/auth/change-password", headers=headers,
                          json={"currentPassword": DEMO_PASSWORD, "newPassword": "ChangedPass1"})
    assert changed.status_code == 200
    assert client.post("/api/v1/auth/refresh",
                       json={"refreshToken": refresh_token}).status_code == 401


def test_account_deletion_anonymises_and_blocks_login(client):
    headers = login(client, "carol@example.test")
    deleted = client.post("/api/v1/auth/account/delete", headers=headers,
                          json={"password": DEMO_PASSWORD})
    assert deleted.status_code == 200
    assert client.post("/api/v1/auth/login",
                       json={"email": "carol@example.test", "password": DEMO_PASSWORD}).status_code == 401
    # The access token is useless once the profile is deactivated.
    assert client.get("/api/v1/me", headers=headers).status_code in (401, 403)


# ------------------------------------------------------------------- profiles


def test_profile_update_and_academic(client):
    headers = login(client, "alice@example.test")
    updated = client.patch("/api/v1/me", headers=headers, json={
        "bio": "Focusing on algorithms this term.",
        "visibility": "My university only",
        "subjects": [
            {"name": "Python Programming", "role": "Can teach", "level": "Advanced"},
            {"name": "Data Structures", "role": "Want to learn", "level": "Beginner"},
        ],
    })
    assert updated.status_code == 200, updated.text
    account = updated.json()["account"]
    assert account["visibility"] == "My university only"
    assert len(account["subjects"]) == 2

    bad = client.patch("/api/v1/me", headers=headers,
                       json={"subjects": [{"name": "Underwater Basket Weaving",
                                           "role": "Can teach", "level": "Beginner"}]})
    assert bad.status_code == 422

    academic = client.put("/api/v1/me/academic", headers=headers, json={
        "qualification": "Higher Secondary Certificate (10+2)", "stream": "Science & Mathematics",
        "marks": 91, "subjects": "Mathematics, Physics, Computer Science", "exam": "KEAM",
        "level": "Undergraduate", "course": "Computer Science", "district": "Kottayam",
        "budget": 30000, "type": "Autonomous college",
    })
    assert academic.status_code == 200
    assert academic.json()["academic"]["marks"] == "91"


def test_profile_photo_lifecycle_and_visibility(client):
    alice = login(client, "alice@example.test")
    bob = login(client, "bob@example.test")
    photo = BytesIO()
    Image.new("RGB", (160, 120), "blue").save(photo, format="JPEG")
    data = "data:image/jpeg;base64," + base64.b64encode(photo.getvalue()).decode("ascii")

    updated = client.patch("/api/v1/me", headers=alice, json={"photo": data})
    assert updated.status_code == 200, updated.text
    account = updated.json()["account"]
    saved = account["photo"]
    assert saved.startswith("data:image/jpeg;base64,")
    with Image.open(BytesIO(base64.b64decode(saved.split(",", 1)[1]))) as thumb:
        assert thumb.size == (256, 256)
        assert thumb.format == "JPEG"
    assert client.get("/api/v1/me", headers=alice).json()["account"]["photo"] == saved
    peer_url = "/api/v1/peers/" + account["id"]
    assert client.get(peer_url, headers=bob).json()["profile"]["photo"] == saved

    invalid = client.patch("/api/v1/me", headers=alice, json={
        "photo": "data:image/jpeg;base64,not-an-image",
    })
    assert invalid.status_code == 422
    assert client.get("/api/v1/me", headers=alice).json()["account"]["photo"] == saved
    assert client.patch("/api/v1/me", headers=alice, json={
        "visibility": "Hidden from peer search",
    }).status_code == 200
    assert client.get(peer_url, headers=bob).status_code == 404
    removed = client.patch("/api/v1/me", headers=alice, json={"photo": None})
    assert removed.status_code == 200
    assert removed.json()["account"]["photo"] is None


def test_export_contains_own_data_only(client):
    headers = login(client, "alice@example.test")
    export = client.get("/api/v1/me/export", headers=headers).json()
    assert export["account"]["email"] == "alice@example.test"
    assert "academic" in export and "connections" in export


# ---------------------------------------------------------------------- peers


def test_peer_discovery_respects_visibility_and_blocks(client):
    alice = login(client, "alice@example.test")
    peers = client.get("/api/v1/peers", headers=alice).json()
    names = {item["profile"]["name"] for item in peers["items"]}
    assert "Bob Nair" in names, "a mutual subject match is ranked"
    assert "Admin User" not in names, "administrators are not peer candidates"

    # An unmatched student is discoverable without a search or shared subject.
    assert "Carol Thomas" in names
    assert "Hidden Student" not in names
    ordered = [item["profile"]["name"] for item in peers["items"]]
    assert ordered.index("Bob Nair") < ordered.index("Carol Thomas")
    mutual = client.get("/api/v1/peers?mode=mutual", headers=alice).json()
    assert {item["profile"]["name"] for item in mutual["items"]} == {"Bob Nair"}
    subject_search = client.get("/api/v1/peers?q=Data%20Structures", headers=alice).json()
    assert "Bob Nair" in {item["profile"]["name"] for item in subject_search["items"]}
    first = client.get("/api/v1/peers?limit=1", headers=alice).json()
    second = client.get("/api/v1/peers?limit=1&offset=1", headers=alice).json()
    assert first["total"] == second["total"] == 2
    assert first["items"][0]["profile"]["id"] != second["items"][0]["profile"]["id"]
    search = client.get("/api/v1/peers?q=Carol", headers=alice).json()
    assert "Carol Thomas" in {item["profile"]["name"] for item in search["items"]}
    hidden_search = client.get("/api/v1/peers?q=Hidden", headers=alice).json()
    assert hidden_search["items"] == []

    bob_id = _profile_id(client, alice, "Bob Nair")
    assert client.post("/api/v1/me/blocks/" + bob_id, headers=alice).status_code == 200
    after = client.get("/api/v1/peers", headers=alice).json()
    assert "Bob Nair" not in {item["profile"]["name"] for item in after["items"]}
    blocked = client.get("/api/v1/me", headers=alice).json()["account"]["blocked"]
    assert {"id": bob_id, "name": "Bob Nair"} in blocked, "blocked list names the peer"
    assert client.get("/api/v1/peers/" + bob_id, headers=alice).status_code == 404
    # A hand-typed or stale link must not reach the uuid cast in SQL.
    assert client.get("/api/v1/peers/maya", headers=alice).status_code == 404


def test_hidden_student_cannot_be_invited(client):
    alice = login(client, "alice@example.test")
    admin = login(client, "admin@example.test")
    users = client.get("/api/v1/admin/users", headers=admin).json()["items"]
    hidden = next(u["id"] for u in users if u["name"] == "Hidden Student")
    invited = client.post("/api/v1/connections", headers=alice, json={
        "recipientId": hidden, "subject": "Python Programming", "message": "Hello there",
    })
    assert invited.status_code == 404


# ---------------------------------------------------------------- connections


def test_request_accept_message_flow(client, seeded):
    alice = login(client, "alice@example.test")
    bob = login(client, "bob@example.test")
    request_id = seeded["request"]  # pending request, Alice -> Bob

    duplicate = client.post("/api/v1/connections", headers=alice, json={
        "recipientId": _profile_id(client, alice, "Bob Nair"),
        "subject": "Data Structures", "message": "Again",
    })
    assert duplicate.status_code == 409

    # Only the recipient can accept.
    assert client.post(f"/api/v1/connections/{request_id}/accept",
                       headers=alice).status_code == 403
    accepted = client.post(f"/api/v1/connections/{request_id}/accept", headers=bob)
    assert accepted.status_code == 200
    conversation_id = accepted.json()["conversationId"]
    assert conversation_id

    message = client.post(f"/api/v1/conversations/{conversation_id}/messages", headers=bob,
                          json={"body": "Yes, Saturday morning works.", "clientId": str(uuid.uuid4())})
    assert message.status_code == 201

    alice_view = client.get(f"/api/v1/conversations/{conversation_id}/messages", headers=alice).json()
    assert alice_view["items"][-1]["body"] == "Yes, Saturday morning works."
    assert alice_view["items"][-1]["fromMe"] is False

    unread = client.get("/api/v1/conversations", headers=alice).json()
    assert unread["unread"] >= 1
    client.post(f"/api/v1/conversations/{conversation_id}/read", headers=alice)
    assert client.get("/api/v1/conversations", headers=alice).json()["unread"] == 0

    carol = login(client, "carol@example.test")
    forbidden = client.get(f"/api/v1/conversations/{conversation_id}/messages", headers=carol)
    assert forbidden.status_code == 404, "RLS hides conversations you are not part of"


def test_message_history_pages_backwards(client, seeded):
    alice = login(client, "alice@example.test")
    bob = login(client, "bob@example.test")
    accepted = client.post(f"/api/v1/connections/{seeded['request']}/accept", headers=bob)
    conversation_id = accepted.json()["conversationId"]

    sent = [
        client.post(f"/api/v1/conversations/{conversation_id}/messages", headers=bob,
                    json={"body": f"message {index}", "clientId": str(uuid.uuid4())})
        for index in range(5)
    ]
    assert all(response.status_code == 201 for response in sent)

    newest = client.get(f"/api/v1/conversations/{conversation_id}/messages?limit=2",
                        headers=alice).json()["items"]
    assert [item["body"] for item in newest] == ["message 3", "message 4"]

    older = client.get(
        f"/api/v1/conversations/{conversation_id}/messages"
        f"?limit=2&before={quote(newest[0]['createdAt'])}",
        headers=alice,
    ).json()["items"]
    assert [item["body"] for item in older] == ["message 1", "message 2"]


def test_decline_and_cancel_flow(client, seeded):
    alice = login(client, "alice@example.test")
    bob = login(client, "bob@example.test")
    bob_id = _profile_id(client, alice, "Bob Nair")

    assert client.post(f"/api/v1/connections/{seeded['request']}/decline",
                       headers=bob).status_code == 200

    again = client.post("/api/v1/connections", headers=alice, json={
        "recipientId": bob_id, "subject": "Data Structures", "message": "Second try",
    })
    assert again.status_code == 201
    second = again.json()["item"]["id"]
    assert client.post(f"/api/v1/connections/{second}/cancel", headers=bob).status_code == 403
    assert client.post(f"/api/v1/connections/{second}/cancel", headers=alice).status_code == 200


def test_report_submission_and_duplicate_request_guard(client):
    alice = login(client, "alice@example.test")
    bob_id = _profile_id(client, alice, "Bob Nair")
    report = client.post("/api/v1/reports", headers=alice, json={
        "peerId": bob_id, "category": "Commercial spam", "context": "Connection request",
        "details": "Sent the same copied message to several students.",
    })
    assert report.status_code == 201
    mine = client.get("/api/v1/me/reports", headers=alice).json()["items"]
    assert mine[0]["status"] == "Pending"


def test_report_accepts_every_category_the_form_offers(client):
    alice = login(client, "alice@example.test")
    bob_id = _profile_id(client, alice, "Bob Nair")
    for category in (
        "Harassment", "Commercial spam", "Inaccurate profile", "Unsolicited messaging",
        "Academic dishonesty", "Impersonation", "Inappropriate content", "Other",
    ):
        response = client.post("/api/v1/reports", headers=alice, json={
            "peerId": bob_id, "category": category, "context": "Profile", "details": "Test.",
        })
        assert response.status_code == 201, (category, response.text)


def test_resend_verification_needs_no_session_and_does_not_leak(client, monkeypatch):
    from app.config import get_settings
    from tests.support import connect, value

    settings = get_settings()
    monkeypatch.setattr(settings, "require_email_verification", True, raising=False)
    email = f"unverified-{uuid.uuid4().hex[:8]}@example.test"
    created = client.post("/api/v1/auth/register", json={
        "name": "Unverified Student", "email": email, "password": "Practice1",
        "acceptTerms": True,
    })
    assert created.status_code == 201, created.text
    assert created.json()["requiresVerification"] is True

    with connect() as conn, conn.cursor() as cur:
        before = value(cur, "select count(*) from public.email_outbox where recipient = %s",
                       (email,))

    known = client.post("/api/v1/auth/resend-verification", json={"email": email})
    unknown = client.post("/api/v1/auth/resend-verification",
                          json={"email": "nobody@example.test"})
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()

    # The unverified account gets a second message; the unknown address gets none,
    # so the endpoint cannot be used to probe which addresses exist.
    with connect() as conn, conn.cursor() as cur:
        after = value(cur, "select count(*) from public.email_outbox where recipient = %s",
                      (email,))
        stranger = value(cur, "select count(*) from public.email_outbox where recipient = %s",
                         ("nobody@example.test",))
    assert after == before + 1
    assert stranger == 0


def test_socket_ticket_is_single_use(client):
    from app import tickets

    tickets.reset()
    alice = login(client, "alice@example.test")
    response = client.post("/api/v1/realtime/ticket", headers=alice)
    assert response.status_code == 200
    ticket = response.json()["ticket"]
    assert tickets.redeem(ticket) is not None
    assert tickets.redeem(ticket) is None, "a ticket may only be used once"


def test_ticket_store_stays_bounded(client):
    from app import tickets

    tickets.reset()
    original = tickets.MAX_TICKETS
    tickets.MAX_TICKETS = 5
    try:
        issued = [tickets.issue("profile") for _ in range(12)]
        assert len(tickets._tickets) <= 5
        # The newest tickets are the ones a live client can still redeem.
        assert tickets.redeem(issued[-1]) == "profile"
    finally:
        tickets.MAX_TICKETS = original
        tickets.reset()


def test_realtime_socket_requires_a_valid_single_use_ticket(client):
    from starlette.websockets import WebSocketDisconnect

    alice = login(client, "alice@example.test")
    ticket = client.post("/api/v1/realtime/ticket", headers=alice).json()["ticket"]
    with client.websocket_connect(f"/api/v1/realtime?ticket={ticket}") as socket:
        assert socket.receive_json() == {"type": "ready"}
    # The same ticket is worthless a second time.
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/api/v1/realtime?ticket={ticket}") as socket:
            socket.receive_json()


# ------------------------------------------------------------------- catalogue


def test_catalogue_and_eligibility(client):
    alice = login(client, "alice@example.test")
    catalogue = client.get("/api/v1/catalogue", headers=alice).json()
    names = {record["name"] for record in catalogue["records"]}
    assert "Test College" in names
    assert "Draft College" not in names, "draft institutions stay out of the student catalogue"

    programme = next(r for r in catalogue["records"] if r["name"] == "BSc Computer Science")
    assert programme["assessment"]["status"] == "Eligible"
    assert programme["assessment"]["ruleText"].startswith("Pass in Higher Secondary")
    assert programme["fit"]["score"] > 0

    recommendations = client.get("/api/v1/recommendations", headers=alice).json()
    assert any(item["name"] == "BSc Computer Science" for item in recommendations["eligible"])

    # Below the minimum marks: the same programme must become ineligible.
    client.put("/api/v1/me/academic", headers=alice, json={
        "qualification": "Higher Secondary Certificate (10+2)", "stream": "Science & Mathematics",
        "marks": 40, "subjects": "Mathematics, Physics",
    })
    after = client.get("/api/v1/recommendations", headers=alice).json()
    assert all(item["name"] != "BSc Computer Science" for item in after["eligible"])


def test_missing_academic_data_returns_needs_information(client):
    carol = login(client, "carol@example.test")
    catalogue = client.get("/api/v1/catalogue", headers=carol).json()
    programme = next(r for r in catalogue["records"] if r["name"] == "BSc Computer Science")
    assert programme["assessment"]["status"] == "Needs information"
    assert programme["assessment"]["missing"]


def test_save_and_reorder_programme(client):
    alice = login(client, "alice@example.test")
    records = client.get("/api/v1/catalogue", headers=alice).json()["records"]
    programme_id = next(r["id"] for r in records if r["name"] == "BSc Computer Science")
    saved = client.post(f"/api/v1/me/saved/{programme_id}", headers=alice)
    assert saved.status_code == 200
    assert programme_id in saved.json()["ids"]
    reordered = client.put("/api/v1/me/saved", headers=alice, json={"ids": []})
    assert reordered.json()["ids"] == []


# ----------------------------------------------------------------------- admin


def test_admin_endpoints_require_admin(client):
    alice = login(client, "alice@example.test")
    assert client.get("/api/v1/admin/summary", headers=alice).status_code == 403
    assert client.get("/api/v1/admin/audit", headers=alice).status_code == 403


def test_admin_catalogue_lifecycle(client):
    admin = login(client, "admin@example.test")
    draft = client.post("/api/v1/admin/records", headers=admin, json={
        "kind": "Institutions", "name": "Lifecycle College", "location": "Kollam, Kerala",
        "type": "Affiliated college", "website": "https://lifecycle.example.edu",
        "status": "Draft", "description": "Created by the lifecycle test.",
    })
    assert draft.status_code == 201, draft.text
    record_id = draft.json()["record"]["id"]

    # Cannot jump straight to Verified.
    assert client.post(f"/api/v1/admin/records/{record_id}/transition", headers=admin,
                       json={"action": "verify"}).status_code == 422

    assert client.post(f"/api/v1/admin/records/{record_id}/transition", headers=admin,
                       json={"action": "submit"}).status_code == 200

    incomplete = client.post(f"/api/v1/admin/records/{record_id}/transition", headers=admin,
                             json={"action": "verify"})
    assert incomplete.status_code == 422, "verification needs a source and an expiry date"

    resaved = client.post("/api/v1/admin/records", headers=admin, json={
        "id": record_id, "kind": "Institutions", "name": "Lifecycle College",
        "location": "Kollam, Kerala", "type": "Affiliated college",
        "website": "https://lifecycle.example.edu", "status": "Pending Review",
        "source": "Lifecycle Prospectus 2026", "url": "https://lifecycle.example.edu/prospectus",
        "year": "2026-27", "expiry": "2027-06-30", "description": "With provenance.",
    })
    assert resaved.status_code == 201, resaved.text
    verified = client.post(f"/api/v1/admin/records/{record_id}/transition", headers=admin,
                           json={"action": "verify", "notes": "Checked against the prospectus."})
    assert verified.status_code == 200
    assert verified.json()["status"] == "Verified"

    audit = client.get("/api/v1/admin/audit", headers=admin).json()["items"]
    assert any(item["action"].startswith("record.") for item in audit)


def test_admin_programme_editor_fields_round_trip(client):
    admin = login(client, "admin@example.test")
    schools = client.get("/api/v1/admin/records?kind=Institutions", headers=admin).json()["items"]
    parent = next(r for r in schools if r["status"] == "Verified")

    # The editor sends null for an untouched fee input.
    created = client.post("/api/v1/admin/records", headers=admin, json={
        "kind": "Programmes and Offerings", "institution": parent["id"],
        "name": "B.Sc. Round Trip", "level": "Undergraduate", "duration": "3 years",
        "fee": None, "qualification": "Higher Secondary Certificate (10+2)",
        "subjects": "Mathematics", "marks": "55", "source": "Round Trip Prospectus",
        "url": "https://roundtrip.example.edu/p", "year": "2026-27",
        "expiry": "2027-06-30", "status": "Draft",
    })
    assert created.status_code == 201, created.text
    record = created.json()["record"]
    assert record["feePeriod"] == "per year", "camelCase keys reach the browser"
    assert record["duration"] == "3 years"

    updated = client.post("/api/v1/admin/records", headers=admin, json={
        "id": record["id"], "kind": "Programmes and Offerings", "institution": parent["id"],
        "name": "B.Sc. Round Trip", "level": "Undergraduate", "duration": "3 years",
        "fee": 45000, "feePeriod": "per semester", "feeNotes": "Includes lab fee",
        "ruleText": "Pass in Mathematics",
        "qualification": "Higher Secondary Certificate (10+2)",
        "subjects": "Mathematics", "marks": "55", "source": "Round Trip Prospectus",
        "url": "https://roundtrip.example.edu/p", "year": "2026-27",
        "expiry": "2027-06-30", "status": "Pending Review",
    })
    assert updated.status_code == 201, updated.text
    saved = updated.json()["record"]
    assert (saved["fee"], saved["feePeriod"], saved["feeNotes"]) == (
        "45000", "per semester", "Includes lab fee")
    assert saved["ruleText"] == "Pass in Mathematics"

    verified = client.post(f"/api/v1/admin/records/{record['id']}/transition",
                           headers=admin, json={"action": "verify"})
    assert verified.status_code == 200
    assert verified.json()["message"] == "Record verified."


def test_validation_matches_published_requirements(client):
    admin = login(client, "admin@example.test")
    bad = client.post("/api/v1/admin/records", headers=admin, json={
        "kind": "Institutions", "name": "Insecure College", "location": "Kochi, Kerala",
        "type": "Affiliated college", "website": "http://insecure.example.edu",
        "status": "Pending Review", "source": "Somewhere", "url": "http://insecure.example.edu",
        "year": "2026-27", "expiry": "2027-06-30",
    })
    assert bad.status_code == 422
    assert "HTTPS" in bad.json()["error"]["message"]


def test_moderation_decision_restricts_account(client):
    admin = login(client, "admin@example.test")
    alice = login(client, "alice@example.test")
    bob_id = _profile_id(client, alice, "Bob Nair")
    created = client.post("/api/v1/reports", headers=alice, json={
        "peerId": bob_id, "category": "Harassment", "context": "Message",
        "details": "Repeated unwanted messages after a decline.",
    }).json()["id"]

    reports = client.get("/api/v1/admin/reports", headers=admin).json()["items"]
    assert [r["id"] for r in reports] == [created]

    decided = client.post(f"/api/v1/admin/reports/{created}/decision", headers=admin,
                          json={"status": "Resolved", "notes": "Warning issued.",
                                "restrict": True})
    assert decided.status_code == 200
    assert decided.json()["restricted"] is True
    blocked = client.post("/api/v1/auth/login",
                          json={"email": "bob@example.test", "password": DEMO_PASSWORD})
    assert blocked.status_code == 403


def test_auth_responses_carry_the_signed_in_email(client):
    email = f"mailcheck-{uuid.uuid4().hex[:8]}@example.test"
    registered = client.post("/api/v1/auth/register", json={
        "name": "Mail Check", "email": email, "password": "Practice1", "acceptTerms": True,
    })
    assert registered.status_code == 201, registered.text
    assert registered.json()["user"]["email"] == email

    signed_in = client.post("/api/v1/auth/login",
                            json={"email": email, "password": "Practice1"})
    assert signed_in.status_code == 200, signed_in.text
    token = signed_in.json()["accessToken"]
    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["account"]["email"] == email


def test_moderator_cannot_decide_a_report_about_themselves(client):
    admin = login(client, "admin@example.test")
    admin_id = client.get("/api/v1/me", headers=admin).json()["account"]["id"]
    alice = login(client, "alice@example.test")
    created = client.post("/api/v1/reports", headers=alice, json={
        "peerId": admin_id, "category": "Harassment", "context": "Message",
        "details": "The moderator was abusive in a study session.",
    }).json()["id"]

    refused = client.post(f"/api/v1/admin/reports/{created}/decision", headers=admin,
                          json={"status": "Dismissed", "notes": "Nothing to see here.",
                                "restrict": False})
    assert refused.status_code == 403
    assert "report they are part of" in refused.json()["error"]["message"]


# -------------------------------------------------------------------- snapshot


def test_snapshot_shape_matches_frontend_contract(client):
    alice = login(client, "alice@example.test")
    snapshot = client.get("/api/v1/snapshot", headers=alice).json()
    assert set(snapshot) >= {
        "account", "academic", "peers", "requests", "conversations", "messages",
        "reports", "records", "restricted", "unread",
    }
    account = snapshot["account"]
    assert {"id", "name", "photo", "school", "course", "year", "bio", "subjects",
            "language", "slot", "format", "visibility", "role", "saved", "blocked",
            "setup"} <= set(account)
    for peer in snapshot["peers"]:
        assert {"profile", "match", "connection"} <= set(peer)
        assert peer["match"]["reasons"], "every ranked peer carries an explanation"


def test_snapshot_requires_authentication(client):
    assert client.get("/api/v1/snapshot").status_code == 401


def _profile_id(client, headers, name: str) -> str:
    peers = client.get("/api/v1/peers", headers=headers).json()["items"]
    return next(item["profile"]["id"] for item in peers if item["profile"]["name"] == name)


@pytest.mark.parametrize("path", ["/api/v1/me", "/api/v1/conversations", "/api/v1/catalogue"])
def test_expired_or_missing_token_rejected(client, path):
    assert client.get(path, headers={"Authorization": "Bearer not-a-token"}).status_code == 401
