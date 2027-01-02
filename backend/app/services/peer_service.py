"""Peer discovery service: ranks candidates and shapes the response."""

from __future__ import annotations

from uuid import UUID

from psycopg import Cursor

from app.db import Principal
from app.engines.peer_matching import Candidate, PeerWeights, rank
from app.errors import not_found
from app.repositories import peers as repo
from app.services.profile_service import profile_dto


# Discovery ranks in Python, so the candidate window is bounded to keep a single
# request predictable. 500 is far beyond the size of a single campus cohort.
# Ranking runs in Python over the whole filtered set, so the set has to be
# bounded somewhere; 5,000 is far beyond any single college's student body.
MAX_CANDIDATES = 5000
CANDIDATE_BATCH = 500


def _candidate(profile: dict) -> Candidate:
    return Candidate.from_profile(profile)


def _connection_view(row: dict, viewer_id: str) -> dict | None:
    status = row.get("connection_status")
    if not status:
        return None
    return {
        "id": str(row["connection_id"]),
        "status": {"pending": "Pending", "accepted": "Accepted", "declined": "Declined",
                   "cancelled": "Cancelled", "expired": "Expired"}.get(status, status.title()),
        "direction": "outgoing" if str(row["connection_sender"]) == viewer_id else "incoming",
    }


def discover(
    cur: Cursor,
    principal: Principal,
    *,
    query: str = "",
    subject: str = "",
    mode: str = "all",
    level: str = "",
    language: str = "",
    slot: str = "",
    format: str = "",
    programme: str = "",
    limit: int = 30,
    offset: int = 0,
    weights: PeerWeights | None = None,
) -> dict:
    # Rank the whole filtered set, then page it: paginating in SQL would order by
    # name first, so a strong match beyond the first page could never surface.
    rows: list[dict] = []
    after: tuple[str, str] | None = None
    while True:
        batch = repo.candidates(
            cur, principal.id, query=query, subject=subject,
            limit=min(CANDIDATE_BATCH, MAX_CANDIDATES - len(rows)), after=after,
        )
        rows.extend(batch)
        if len(batch) < CANDIDATE_BATCH:
            truncated = False
            break
        after = (batch[-1]["display_name"], str(batch[-1]["id"]))
        if len(rows) >= MAX_CANDIDATES:
            # One probe row tells us whether anything was really left out.
            truncated = bool(repo.candidates(
                cur, principal.id, query=query, subject=subject, limit=1, after=after,
            ))
            break
    blocked = repo.my_blocks(cur, principal.id)
    me_profile = next((r for r in rows if str(r["id"]) == principal.id), None)
    if me_profile is None:
        from app.repositories import profiles as profile_repo
        me_profile = profile_repo.get_profile(cur, principal.id) or {}
    me = _candidate(profile_dto(me_profile))
    profiles = {str(row["id"]): profile_dto(row) for row in rows}
    def passes(profile: dict) -> bool:
        return (
            (not language or profile["language"] == language)
            and (not slot or profile["slot"] == slot)
            and (not format or profile["format"] == format)
            and (not programme or profile["programme"] == programme)
            and (not (subject or level) or any(
                (not subject or s["name"].casefold() == subject.strip().casefold())
                and (not level or s["level"] == level)
                for s in profile["subjects"]
            ))
        )
    candidates = [_candidate(profile) for peer_id, profile in profiles.items()
                  if peer_id not in blocked and passes(profile)]
    by_id = {str(row["id"]): row for row in rows}

    ranked = rank(me, candidates, k=MAX_CANDIDATES, weights=weights or PeerWeights(),
                  exclude=blocked, explore_slot=offset == 0,
                  include_unmatched=True)
    if mode != "all":
        ranked = [item for item in ranked if (
            item["mutual"] if mode == "mutual" else
            item["teachesWhatIWant"] if mode == "helper" else
            item["iTeachWhatTheyWant"]
        )]
    results = []
    for item in ranked[offset:offset + limit]:
        row = by_id[item["peerId"]]
        profile = profiles[item["peerId"]]
        results.append({
            "profile": profile,
            "match": {
                "score": item["score"],
                "reasons": item["reasons"],
                "teachesWhatIWant": item["teachesWhatIWant"],
                "iTeachWhatTheyWant": item["iTeachWhatTheyWant"],
                "mutual": item["mutual"],
                "breakdown": item["breakdown"],
            },
            "connection": _connection_view(row, principal.id),
        })
    return {
        "items": results,
        "total": len(ranked),
        "truncated": truncated,
        "coldStart": not me.teaches,
        "explanation": (
            "You have not listed a subject you can teach yet, so results favour peers who "
            "would benefit from your current subjects."
            if not me.teaches else
            "Ranked by reciprocal subject fit, level, availability, format and language."
        ),
    }


def peer_detail(cur: Cursor, principal: Principal, peer_id: str) -> dict:
    try:
        UUID(peer_id)
    except ValueError:
        raise not_found("Student") from None
    row = repo.peer_row(cur, principal.id, peer_id)
    if not row:
        raise not_found("Student")
    from app.repositories import profiles as profile_repo
    me_row = profile_repo.get_profile(cur, principal.id) or {}
    me = _candidate(profile_dto(me_row))
    other = _candidate(profile_dto(row))
    ranked = rank(me, [other], k=1, explore_slot=False)
    match = ranked[0] if ranked else {
        "score": 0.0,
        "reasons": ["No shared subjects listed yet."],
        "teachesWhatIWant": [],
        "iTeachWhatTheyWant": [],
        "mutual": False,
        "breakdown": {},
    }
    return {
        "profile": profile_dto(row),
        "match": {
            "score": match["score"],
            "reasons": match["reasons"],
            "teachesWhatIWant": match["teachesWhatIWant"],
            "iTeachWhatTheyWant": match["iTeachWhatTheyWant"],
            "mutual": match["mutual"],
            "breakdown": match["breakdown"],
        },
        "connection": _connection_view(row, principal.id),
    }
