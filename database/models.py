from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, Text, UniqueConstraint
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    in_game_name = Column(String(80), nullable=False)
    konami_id = Column(String(30), nullable=True)
    town = Column(String(60), default="Ramanathapuram")
    password_hash = Column(String(256), nullable=False)

    role = Column(String(20), default="Player", nullable=False)
    requested_role = Column(String(20), default="Player", nullable=False)
    approval_status = Column(String(20), default="Approved", nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False)
    tag = Column(String(10), nullable=False)
    town = Column(String(60), default="Ramanathapuram")
    captain_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_solo_profile = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    captain = relationship("User", foreign_keys=[captain_id])
    members = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")


class TeamMember(Base):
    __tablename__ = "team_members"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    joined_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("team_id", "user_id", name="uq_team_user"),)

    team = relationship("Team", back_populates="members")
    user = relationship("User")


class Tournament(Base):
    __tablename__ = "tournaments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    mode = Column(String(15), nullable=False)
    format_type = Column(String(20), default="League")
    status = Column(String(20), default="Active")
    champion_name = Column(String(100), nullable=True)
    runner_up_name = Column(String(100), nullable=True)
    golden_boot_player = Column(String(100), nullable=True)
    rules = Column(Text, default="6 Mins | Standard Form | Screenshot proof required on disputes.")
    organizer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    entries = relationship("TournamentEntry", back_populates="tournament", cascade="all, delete-orphan")
    fixtures = relationship("Fixture", back_populates="tournament", cascade="all, delete-orphan")


class TournamentEntry(Base):
    __tablename__ = "tournament_entries"

    id = Column(Integer, primary_key=True, index=True)
    tournament_id = Column(Integer, ForeignKey("tournaments.id"), nullable=False)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    approved = Column(Boolean, default=True)
    joined_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("tournament_id", "team_id", name="uq_tourney_team"),)

    tournament = relationship("Tournament", back_populates="entries")
    team = relationship("Team")


class Fixture(Base):
    __tablename__ = "fixtures"

    id = Column(Integer, primary_key=True, index=True)
    tournament_id = Column(Integer, ForeignKey("tournaments.id"), nullable=False)
    round_name = Column(String(50), default="Matchday 1")
    home_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    away_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)

    home_goals = Column(Integer, nullable=True)
    away_goals = Column(Integer, nullable=True)
    home_subs = Column(Text, nullable=True)
    away_subs = Column(Text, nullable=True)
    motm = Column(String(80), nullable=True)
    proof_url = Column(String(300), nullable=True)
    lineup_notes = Column(Text, nullable=True)

    status = Column(String(30), default="Scheduled", nullable=False)
    submitted_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tournament = relationship("Tournament", back_populates="fixtures")
    home_team = relationship("Team", foreign_keys=[home_team_id])
    away_team = relationship("Team", foreign_keys=[away_team_id])
    sub_matches = relationship("SubMatch", back_populates="fixture", cascade="all, delete-orphan")


class SubMatch(Base):
    __tablename__ = "sub_matches"

    id = Column(Integer, primary_key=True, index=True)
    fixture_id = Column(Integer, ForeignKey("fixtures.id"), nullable=False)
    match_number = Column(Integer, default=1)
    home_player_name = Column(String(80), nullable=False)
    away_player_name = Column(String(80), nullable=False)
    home_goals = Column(Integer, nullable=True)
    away_goals = Column(Integer, nullable=True)

    fixture = relationship("Fixture", back_populates="sub_matches")


class GoalLog(Base):
    __tablename__ = "goal_logs"

    id = Column(Integer, primary_key=True, index=True)
    tournament_id = Column(Integer, ForeignKey("tournaments.id"), nullable=False)
    fixture_id = Column(Integer, ForeignKey("fixtures.id"), nullable=True)
    player_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    goals = Column(Integer, default=1)
    assists = Column(Integer, default=0)

    player = relationship("User")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    channel = Column(String(30), default="General Lobby")
    message = Column(Text, nullable=False)
    room_code = Column(String(30), nullable=True)
    mode_tag = Column(String(15), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User")
