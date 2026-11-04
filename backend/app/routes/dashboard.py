
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.auth import get_current_user
from backend.app.models import (
    User,
    Shipment,
    ForecastRun,
    OptimizationRun,
    RiskAssessment,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user_id = current_user.id

    total_shipments = db.query(Shipment).filter(
        Shipment.user_id == user_id
    ).count()

    latest_forecast = (
        db.query(ForecastRun)
        .filter(ForecastRun.user_id == user_id)
        .order_by(ForecastRun.created_at.desc(), ForecastRun.id.desc())
        .first()
    )

    latest_optimization = (
        db.query(OptimizationRun)
        .filter(OptimizationRun.user_id == user_id)
        .order_by(OptimizationRun.created_at.desc(), OptimizationRun.id.desc())
        .first()
    )

    latest_risk = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.user_id == user_id)
        .order_by(RiskAssessment.created_at.desc(), RiskAssessment.id.desc())
        .first()
    )

    recent_shipments = (
        db.query(Shipment)
        .filter(Shipment.user_id == user_id)
        .order_by(Shipment.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "total_shipments": total_shipments,

        "forecast": {
            "current_rate": latest_forecast.current_rate,
            "forecast_7d": latest_forecast.forecast_7d,
            "forecast_15d": latest_forecast.forecast_15d,
            "forecast_30d": latest_forecast.forecast_30d,
            "created_at": latest_forecast.created_at,
        } if latest_forecast else None,

        "optimization": {
            "best_vessel_type": latest_optimization.best_vessel_type,
            "optimized_cost": latest_optimization.optimized_cost,
            "baseline_cost": latest_optimization.baseline_cost,
            "savings": latest_optimization.savings,
            "savings_percentage": latest_optimization.savings_percentage,
            "created_at": latest_optimization.created_at,
        } if latest_optimization else None,

        "risk": {
            "risk_score": latest_risk.risk_score,
            "risk_level": latest_risk.risk_level,
            "risk_components": latest_risk.risk_components,
            "factors": latest_risk.factors,
            "mitigation_actions": latest_risk.mitigation_actions,
            "created_at": latest_risk.created_at,
        } if latest_risk else None,

        "recent_shipments": [
            {
                "id": shipment.id,
                "origin_port": shipment.origin_port,
                "destination_port": shipment.destination_port,
                "cargo_type": shipment.cargo_type,
                "vessel_type": shipment.vessel_type,
                "cargo_quantity": shipment.cargo_quantity,
            }
            for shipment in recent_shipments
        ],
    }
