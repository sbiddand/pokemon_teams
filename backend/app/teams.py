import time

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator
from sqlalchemy import delete, update
from sqlmodel import select

from .identity import CurrentProfile, Database
from .models import Team, TeamMember

router = APIRouter(prefix="/api/teams")


class TeamInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=48)
    pokemon_ids: list[StrictInt] = Field(default_factory=list, max_length=6)

    @field_validator("name")
    @classmethod
    def valid_name(cls, name):
        if not name.strip():
            raise ValueError("Give your team a name.")
        return name.strip()


class TeamUpdate(TeamInput):
    revision: int = Field(ge=1)


def owned_team(team_id, profile_id, db):
    team = db.get(Team, team_id)
    if team is None or team.profile_id != profile_id:
        raise HTTPException(404, "Team not found.")
    return team


def team_view(team, db, catalog):
    members = db.exec(select(TeamMember).where(TeamMember.team_id == team.id)
                      .order_by(TeamMember.position)).all()
    return {"id": team.id, "name": team.name, "revision": team.revision,
            "pokemon": catalog.many([member.pokemon_id for member in members])}


def validate_roster(ids, catalog):
    if not ids:
        return
    allowed = {entry["id"] for entry in catalog.index()}
    if any(pid not in allowed for pid in ids):
        raise HTTPException(422, "Choose Pokémon from the catalogue.")
    pokemon = catalog.many(ids)
    if len({p["species_id"] for p in pokemon}) != len(pokemon):
        raise HTTPException(422, "Choose one Pokémon per species. Alternate forms count as the same species.")


def insert_members(team_id, ids, db):
    for position, pokemon_id in enumerate(ids):
        db.add(TeamMember(team_id=team_id, position=position, pokemon_id=pokemon_id))


@router.get("")
def list_teams(request: Request, profile: CurrentProfile, db: Database):
    teams = db.exec(select(Team).where(Team.profile_id == profile.id)
                   .order_by(Team.updated_at.desc(), Team.id)).all()
    return [team_view(team, db, request.app.state.catalog) for team in teams]


@router.post("", status_code=201)
def create_team(data: TeamInput, request: Request, profile: CurrentProfile, db: Database):
    catalog = request.app.state.catalog
    validate_roster(data.pokemon_ids, catalog)
    team = Team(profile_id=profile.id, name=data.name)
    db.add(team)
    db.flush()
    insert_members(team.id, data.pokemon_ids, db)
    db.commit()
    db.refresh(team)
    return team_view(team, db, catalog)


@router.put("/{team_id}")
def update_team(team_id: str, data: TeamUpdate, request: Request, profile: CurrentProfile, db: Database):
    team = owned_team(team_id, profile.id, db)
    catalog = request.app.state.catalog
    validate_roster(data.pokemon_ids, catalog)
    result = db.exec(update(Team).where(Team.id == team.id, Team.revision == data.revision)
                     .values(name=data.name, revision=Team.revision + 1, updated_at=int(time.time()))
                     .execution_options(synchronize_session=False))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "This team changed in another tab. The latest saved team has been reloaded.")
    db.exec(delete(TeamMember).where(TeamMember.team_id == team.id))
    insert_members(team.id, data.pokemon_ids, db)
    db.commit()
    db.refresh(team)
    return team_view(team, db, catalog)


@router.delete("/{team_id}", status_code=204)
def delete_team(team_id: str, profile: CurrentProfile, db: Database, revision: int = Query(ge=1)):
    team = owned_team(team_id, profile.id, db)
    result = db.exec(delete(Team).where(Team.id == team.id, Team.revision == revision))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "This team changed in another tab. The latest saved team has been reloaded.")
    db.commit()
