
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from config import DATA_FILE
from models.forecasting_model import load_models, predict_forecast
from utils.preprocessing import load_data, clean_data

from backend.app.database import get_db
from backend.app.models import Shipment, ForecastRun, User
from backend.app.auth import get_current_user


router = APIRouter(
    prefix="/forecasts",
    tags=["Forecasting"],
)


# Load and clean historical dataset once
@lru_cache(maxsize=1)
def get_historical_data():
    df = load_data(str(DATA_FILE))
    return clean_data(df)


# Load trained models once
@lru_cache(maxsize=1)
def get_trained_models():
    return load_models()


# Generate freight forecast for a shipment
@router.post("/{shipment_id}")
def generate_forecast(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # Verify shipment ownership
    shipment = db.query(Shipment).filter(
        Shipment.id == shipment_id,
        Shipment.user_id == current_user.id,
    ).first()

    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shipment not found",
        )

    try:
        historical_data = get_historical_data()
        model_bundle = get_trained_models()

        # Generate predictions using existing ML pipeline
        result = predict_forecast(
            df=historical_data,
            model_bundle=model_bundle,
            origin_port=shipment.origin_port,
            destination_port=shipment.destination_port,
            cargo_type=shipment.cargo_type,
            vessel_type=shipment.vessel_type,
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dataset or trained model not found",
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        )

    # Save forecast in MySQL
    forecast_record = ForecastRun(
        user_id=current_user.id,
        shipment_id=shipment.id,
        current_rate=result["current_rate"],
        forecast_7d=result["forecast_7d"],
        forecast_15d=result["forecast_15d"],
        forecast_30d=result["forecast_30d"],
    )

    try:
        db.add(forecast_record)
        db.commit()
        db.refresh(forecast_record)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save forecast",
        )

    return {
        "message": "Freight forecast generated successfully",
        "forecast_id": forecast_record.id,
        "shipment_id": shipment.id,
        "current_rate": result["current_rate"],
        "forecast_7d": result["forecast_7d"],
        "forecast_15d": result["forecast_15d"],
        "forecast_30d": result["forecast_30d"],
        "created_at": forecast_record.created_at,
    }
