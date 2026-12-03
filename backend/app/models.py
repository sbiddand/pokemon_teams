import time
from uuid import uuid4

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class Profile(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    username: str = Field(unique=True, index=True, max_length=24)
    created_at: int = Field(default_factory=lambda: int(time.time()))


class DemoSession(SQLModel, table=True):
    token_hash: str = Field(primary_key=True)
    profile_id: str = Field(foreign_key="profile.id", index=True)
    expires_at: int = Field(index=True)


class ResourceCache(SQLModel, table=True):
    key: str = Field(primary_key=True)
    payload: dict = Field(sa_column=Column(JSON, nullable=False))
    fetched_at: int = Field(default_factory=lambda: int(time.time()))


class Team(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    profile_id: str = Field(foreign_key="profile.id", index=True)
    name: str = Field(max_length=48)
    revision: int = 1
    updated_at: int = Field(default_factory=lambda: int(time.time()))


class TeamMember(SQLModel, table=True):
    team_id: str = Field(foreign_key="team.id", primary_key=True, ondelete="CASCADE")
    position: int = Field(primary_key=True)
    pokemon_id: int
