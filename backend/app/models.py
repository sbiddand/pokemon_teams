import time
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def new_id() -> str:
    return str(uuid4())


class Profile(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    username: str = Field(unique=True, index=True, max_length=24)
    created_at: int = Field(default_factory=lambda: int(time.time()))
    alerts_seen_through: int = 0


class DemoSession(SQLModel, table=True):
    token_hash: str = Field(primary_key=True)
    profile_id: str = Field(foreign_key="profile.id", index=True)
    expires_at: int = Field(index=True)


class Pokemon(SQLModel, table=True):
    """The PokéAPI fields the app uses. Only the sync job writes these rows."""

    id: int = Field(primary_key=True)
    name: str = Field(index=True)
    species_id: int
    types: list[str] = Field(sa_column=Column(JSON, nullable=False))
    stats: dict[str, int] = Field(sa_column=Column(JSON, nullable=False))
    sprite: str | None = None


class TypeChart(SQLModel, table=True):
    """One outgoing multiplier row per standard type, refreshed by sync."""

    name: str = Field(primary_key=True)
    damage_to: dict[str, float] = Field(sa_column=Column(JSON, nullable=False))


class ChangeEvent(SQLModel, table=True):
    """Global, monotonically numbered log of changes found by sync."""

    __table_args__ = {"sqlite_autoincrement": True}
    id: int | None = Field(default=None, primary_key=True)
    pokemon_id: int = Field(foreign_key="pokemon.id", index=True)
    field: str
    old_value: Any = Field(sa_column=Column(JSON))
    new_value: Any = Field(sa_column=Column(JSON))
    detected_at: int = Field(index=True)


class Team(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    profile_id: str = Field(foreign_key="profile.id", index=True)
    name: str = Field(max_length=48)
    created_at: float = Field(default_factory=time.time)


class TeamMember(SQLModel, table=True):
    team_id: str = Field(foreign_key="team.id", primary_key=True, ondelete="CASCADE")
    position: int = Field(primary_key=True)
    pokemon_id: int = Field(foreign_key="pokemon.id")
