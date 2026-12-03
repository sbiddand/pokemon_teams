"""A current-team summary over the global change log; no notification history."""
import time
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, update
from sqlmodel import select

from .db import Database
from .identity import CurrentProfile
from .models import ChangeEvent, Pokemon, Profile, Team, TeamMember
from .sync import STATS

router = APIRouter(prefix="/api/alerts")
WINDOW_SECONDS = 7 * 24 * 60 * 60
ALERT_FIELDS = ("name", "types", *(f"stats.{name}" for name in STATS))


def utc_timestamp(value):
    return datetime.fromtimestamp(value, timezone.utc).isoformat().replace("+00:00", "Z")


@router.get("")
def alerts(profile: CurrentProfile, db: Database):
    empty = {"latest_event_id": 0, "pokemon_count": 0, "detected_at": None, "teams": []}
    members = db.exec(select(Team, Pokemon).join(TeamMember, TeamMember.team_id == Team.id)
                      .join(Pokemon, Pokemon.id == TeamMember.pokemon_id)
                      .where(Team.profile_id == profile.id)
                      .order_by(Team.created_at, Team.id, TeamMember.position)).all()
    if not members:
        return empty
    now = int(time.time())
    records = db.exec(select(ChangeEvent).where(
        ChangeEvent.pokemon_id.in_({pokemon.id for _, pokemon in members}),
        ChangeEvent.detected_at >= now - WINDOW_SECONDS,
        ChangeEvent.detected_at <= now,
        ChangeEvent.id > profile.alerts_seen_through,
        or_(ChangeEvent.field.in_(ALERT_FIELDS), ChangeEvent.field.startswith('type_chart.', autoescape=True)),
    ).order_by(ChangeEvent.id)).all()
    if not records:
        return empty
    by_pokemon = {}
    for record in records:
        by_pokemon.setdefault(record.pokemon_id, []).append(
            {"field": record.field, "old": record.old_value, "new": record.new_value,
             "detected_at": utc_timestamp(record.detected_at)})
    teams = {}
    for team, pokemon in members:
        if pokemon.id in by_pokemon:
            summary = teams.setdefault(team.id, {"id": team.id, "name": team.name, "pokemon": []})
            summary["pokemon"].append({"id": pokemon.id, "name": pokemon.name,
                                       "changes": by_pokemon[pokemon.id]})
    latest = records[-1]
    return {"latest_event_id": latest.id, "pokemon_count": len(by_pokemon),
            "detected_at": utc_timestamp(latest.detected_at),
            "teams": list(teams.values())}


class DismissInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    through: int = Field(ge=0, strict=True)


@router.put("/dismiss", status_code=204)
def dismiss(data: DismissInput, profile: CurrentProfile, db: Database):
    # An impossible future ID could otherwise hide changes indefinitely.
    latest = db.exec(select(func.max(ChangeEvent.id))).one() or 0
    if data.through > latest:
        raise HTTPException(422, "Dismiss only through an event already returned by the app.")
    # SQL max prevents a stale tab from moving the watermark backwards.
    db.exec(update(Profile).where(Profile.id == profile.id).values(
        alerts_seen_through=func.max(Profile.alerts_seen_through, data.through)))
    db.commit()
