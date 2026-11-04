
import math

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Shipment, ForecastRun, RiskAssessment, User
from backend.app.auth import get_current_user

from risk.risk_engine import analyze_risk
from config import (
    DEFAULT_FUEL_PRICE,
    DEFAULT_CONGESTION,
    DEFAULT_WEATHER_RISK,
)

router = APIRouter(prefix="/risk", tags=["Risk Assessment"])


def make_json_safe(value):
    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [make_json_safe(item) for item in value]

    if hasattr(value, "item"):
        return make_json_safe(value.item())

    if isinstance(value, float) and not math.isfinite(value):
        return None

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


@router.post("/{shipment_id}")
def assess_shipment_risk(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shipment = db.query(Shipment).filter(
        Shipment.id == shipment_id,
        Shipment.user_id == current_user.id
    ).first()

    if not shipment:
        raise HTTPException(
            status_code=404,
            detail="Shipment not found"
        )

    forecast = db.query(ForecastRun).filter(
        ForecastRun.shipment_id == shipment_id,
        ForecastRun.user_id == current_user.id
    ).order_by(ForecastRun.created_at.desc()).first()

    if not forecast:
        raise HTTPException(
            status_code=404,
            detail="Generate a freight forecast before risk assessment"
        )

    forecast_rates = {
        "7_day": forecast.forecast_7d,
        "15_day": forecast.forecast_15d,
        "30_day": forecast.forecast_30d,
    }

    # MVP assumptions: normalized operational risk inputs.
    vessel_availability = 0.80

    try:
        result = analyze_risk(
            current_rate=forecast.current_rate,
            forecast_rates=forecast_rates,
            port_congestion=DEFAULT_CONGESTION,
            weather_risk=DEFAULT_WEATHER_RISK,
            vessel_availability=vessel_availability,
            fuel_price=DEFAULT_FUEL_PRICE,
        )
    except Exception as error:
        print("RISK ENGINE ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Risk assessment failed"
        )

    risk_record = RiskAssessment(
        user_id=current_user.id,
        shipment_id=shipment.id,
        risk_score=float(result["risk_score"]),
        risk_level=result["risk_level"],
        risk_components=make_json_safe(result["risk_components"]),
        factors=make_json_safe(result["factors"]),
        mitigation_actions=make_json_safe(result["mitigation_actions"]),
    )

    try:
        db.add(risk_record)
        db.commit()
        db.refresh(risk_record)
    except Exception as error:
        db.rollback()
        print("RISK DATABASE ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Could not save risk assessment"
        )

    return {
        "message": "Risk assessment completed successfully",
        "risk_id": risk_record.id,
        "shipment_id": shipment.id,
        "risk_score": result["risk_score"],
        "risk_level": result["risk_level"],
        "risk_components": make_json_safe(result["risk_components"]),
        "factors": result["factors"],
        "mitigation_actions": result["mitigation_actions"],
        "created_at": risk_record.created_at,
    }
