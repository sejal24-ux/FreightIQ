
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship

from backend.app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    shipments = relationship(
        "Shipment",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    origin_port = Column(String(100), nullable=False)
    destination_port = Column(String(100), nullable=False)
    cargo_type = Column(String(100), nullable=False)
    vessel_type = Column(String(100), nullable=False)
    cargo_quantity = Column(Float, nullable=False)
    distance_km = Column(Float, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="shipments")


class ForecastRun(Base):
    __tablename__ = "forecast_runs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    shipment_id = Column(
        Integer,
        ForeignKey("shipments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    current_rate = Column(Float, nullable=False)
    forecast_7d = Column(Float, nullable=False)
    forecast_15d = Column(Float, nullable=False)
    forecast_30d = Column(Float, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    shipment_id = Column(
        Integer,
        ForeignKey("shipments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    recommendation = Column(String(50), nullable=True)
    best_vessel_type = Column(String(100), nullable=True)
    optimized_cost = Column(Float, nullable=True)
    baseline_cost = Column(Float, nullable=True)
    savings = Column(Float, nullable=True)
    savings_percentage = Column(Float, nullable=True)

    result_details = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    shipment_id = Column(
        Integer,
        ForeignKey("shipments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    risk_score = Column(Float, nullable=False)
    risk_level = Column(String(30), nullable=False)

    risk_components = Column(JSON, nullable=True)
    factors = Column(JSON, nullable=True)
    mitigation_actions = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
