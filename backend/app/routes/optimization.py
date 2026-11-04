
import math

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import (
    Shipment,
    ForecastRun,
    OptimizationRun,
    User,
)
from backend.app.auth import get_current_user

from optimization.optimizer import run_optimization
from config import (
    DEFAULT_FUEL_PRICE,
    DEFAULT_CONGESTION,
    DEFAULT_WEATHER_RISK,
)


router = APIRouter(
    prefix="/optimization",
    tags=["Vessel Optimization"],
)


# Convert NumPy, Pandas and other values into JSON-safe values
def make_json_safe(value):

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [make_json_safe(item) for item in value]

    # Convert NumPy scalar types to standard Python types
    if hasattr(value, "item"):
        return make_json_safe(value.item())

    # JSON does not support NaN or Infinity
    if isinstance(value, float) and not math.isfinite(value):
        return None

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


@router.post("/{shipment_id}")
def optimize_shipment(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # 1. Verify shipment ownership
    shipment = db.query(Shipment).filter(
        Shipment.id == shipment_id,
        Shipment.user_id == current_user.id,
    ).first()

    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shipment not found",
        )

    # 2. Retrieve latest forecast
    forecast = db.query(ForecastRun).filter(
        ForecastRun.shipment_id == shipment_id,
        ForecastRun.user_id == current_user.id,
    ).order_by(
        ForecastRun.created_at.desc()
    ).first()

    if not forecast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generate a freight forecast before optimization",
        )

    if not shipment.distance_km:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Shipment distance is required for optimization",
        )

    # 3. Prepare forecast inputs
    forecasts = {
        "7_day": forecast.forecast_7d,
        "15_day": forecast.forecast_15d,
        "30_day": forecast.forecast_30d,
    }

    # 4. Run existing optimization engine
    try:
        result = run_optimization(
            cargo_quantity=shipment.cargo_quantity,
            current_rate=forecast.current_rate,
            forecasts=forecasts,
            destination_port=shipment.destination_port,
            distance_km=shipment.distance_km,
            fuel_price=DEFAULT_FUEL_PRICE,
            congestion=DEFAULT_CONGESTION,
            weather_risk=DEFAULT_WEATHER_RISK,
            selected_vessel_type=shipment.vessel_type,
        )

    except Exception as error:
        print("OPTIMIZATION ENGINE ERROR:", repr(error))

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Vessel optimization failed",
        )

    # 5. Check optimization result
    vessel = result.get("vessel")

    if vessel is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No feasible vessel found for this shipment",
        )

    # 6. Convert Pandas DataFrame into records
    vessel_table = result["vessel_table"].to_dict(
        orient="records"
    )

    timing = result["timing"]

    # 7. Make JSON-compatible result details
    safe_details = make_json_safe({
        "timing": timing,
        "best_vessel": vessel,
        "vessel_comparison": vessel_table,
        "savings_baseline": "highest_cost_feasible_vessel",
    })

    # 8. Prepare database record
    optimization_record = OptimizationRun(
        user_id=current_user.id,
        shipment_id=shipment.id,

        # Column is String(50), so keep this short
        recommendation="See timing details",

        best_vessel_type=str(vessel["vessel_type"]),

        optimized_cost=float(result["optimized_cost"]),
        baseline_cost=float(result["baseline_cost"]),
        savings=float(result["savings"]),
        savings_percentage=float(result["savings_percentage"]),

        result_details=safe_details,
    )

    # 9. Save in MySQL
    try:
        db.add(optimization_record)
        db.commit()
        db.refresh(optimization_record)

    except Exception as error:
        db.rollback()

        print(
            "OPTIMIZATION DATABASE ERROR:",
            repr(error),
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save optimization result",
        )

    # 10. Return API response
    return {
        "message": "Vessel optimization completed successfully",
        "optimization_id": optimization_record.id,
        "shipment_id": shipment.id,
        "recommendation": timing,
        "best_vessel": make_json_safe(vessel),
        "vessel_comparison": make_json_safe(vessel_table),
        "baseline_cost": result["baseline_cost"],
        "optimized_cost": result["optimized_cost"],
        "savings": result["savings"],
        "savings_percentage": result["savings_percentage"],
        "savings_comparison": "Against highest-cost feasible vessel",
    }
