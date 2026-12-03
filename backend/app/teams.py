from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator
from sqlalchemy import delete
from sqlmodel import select

from .db import Database
from .identity import CurrentProfile
from .models import Pokemon, Team, TeamMember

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


def owned_team(team_id, profile, db):
    team = db.get(Team, team_id)
    if team is None or team.profile_id != profile.id:
        raise HTTPException(404, "Team not found.")
    return team


def validate_roster(ids, db):
    found = db.exec(select(Pokemon).where(Pokemon.id.in_(ids))).all() if ids else []
    if len(found) != len(set(ids)):
        raise HTTPException(422, "Choose Pokémon from the catalogue.")
    if len({pokemon.species_id for pokemon in found}) != len(ids):
        raise HTTPException(422, "Choose one Pokémon per species. Alternate forms count as the same species.")


def save_members(team, ids, db):
    db.exec(delete(TeamMember).where(TeamMember.team_id == team.id))
    db.add_all(TeamMember(team_id=team.id, position=i, pokemon_id=pid) for i, pid in enumerate(ids))


def team_views(teams, db):
    rosters = {team.id: [] for team in teams}
    rows = db.exec(select(TeamMember.team_id, Pokemon)
                   .join(Pokemon, Pokemon.id == TeamMember.pokemon_id)
                   .where(TeamMember.team_id.in_(rosters))
                   .order_by(TeamMember.position)).all()
    for team_id, pokemon in rows:
        rosters[team_id].append(pokemon)
    return [{"id": team.id, "name": team.name, "pokemon": rosters[team.id]} for team in teams]


@router.get("")
def list_teams(profile: CurrentProfile, db: Database):
    teams = db.exec(select(Team).where(Team.profile_id == profile.id).order_by(Team.created_at)).all()
    return team_views(teams, db)


@router.post("", status_code=201)
def create_team(data: TeamInput, profile: CurrentProfile, db: Database):
    validate_roster(data.pokemon_ids, db)
    team = Team(profile_id=profile.id, name=data.name)
    db.add(team)
    db.flush()
    save_members(team, data.pokemon_ids, db)
    db.commit()
    return team_views([team], db)[0]


@router.put("/{team_id}")
def update_team(team_id: str, data: TeamInput, profile: CurrentProfile, db: Database):
    team = owned_team(team_id, profile, db)
    validate_roster(data.pokemon_ids, db)
    team.name = data.name
    save_members(team, data.pokemon_ids, db)
    db.commit()
    return team_views([team], db)[0]


@router.delete("/{team_id}", status_code=204)
def delete_team(team_id: str, profile: CurrentProfile, db: Database):
    db.delete(owned_team(team_id, profile, db))
    db.commit()
