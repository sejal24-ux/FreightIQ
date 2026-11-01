"""
FreightIQ Risk Engine
---------------------
Calculates voyage risk from freight-rate volatility, port congestion,
weather risk, vessel availability and fuel-price pressure.

Risk bands:
    0-29   : LOW
    30-54  : MEDIUM
    55-79  : HIGH
    80-100 : CRITICAL
"""

import math
from typing import Dict, List, Optional


# Weights used by the FreightIQ risk model.
RISK_WEIGHTS = {
    "freight_volatility": 0.30,
    "port_congestion": 0.25,
    "weather_risk": 0.20,
    "vessel_availability": 0.15,
    "fuel_price": 0.10,
}


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(float(value), high))


def _get_forecast_value(forecast_rates: Dict, *keys: str) -> Optional[float]:
    """Read a forecast value while supporting both 7d and 7_day keys."""
    for key in keys:
        if key in forecast_rates and forecast_rates[key] is not None:
            try:
                value = float(forecast_rates[key])
                if math.isfinite(value):
                    return value
            except (TypeError, ValueError):
                pass
    return None


def _freight_volatility_score(current_rate: float, forecast_rates: Dict) -> float:
    """Estimate market volatility from forecast movement vs current rate."""
    if current_rate <= 0:
        return 0.0

    values = [
        _get_forecast_value(forecast_rates, "7_day", "7d"),
        _get_forecast_value(forecast_rates, "15_day", "15d"),
        _get_forecast_value(forecast_rates, "30_day", "30d"),
    ]
    values = [v for v in values if v is not None]

    if not values:
        return 0.0

    # Use the largest forecast movement as the conservative volatility signal.
    max_change_pct = max(
        abs((value - current_rate) / current_rate) * 100.0
        for value in values
    )

    # Use percentage movement directly on the 0-100 risk scale.
    # A 30%+ forecast movement is capped at 100.
    return _clamp(max_change_pct)


def _fuel_price_score(fuel_price: float) -> float:
    """Normalize fuel price pressure. 300 USD/t = low, 1200 USD/t = high."""
    try:
        return _clamp(((float(fuel_price) - 300.0) / 900.0) * 100.0)
    except (TypeError, ValueError):
        return 0.0


# ------------------------------------------------------------------
# Main risk analysis
# ------------------------------------------------------------------

def analyze_risk(
    current_rate,
    forecast_rates,
    port_congestion,
    weather_risk,
    vessel_availability,
    fuel_price,
    historical_fuel_prices=None,
):
    """
    Analyze operational and market risk for a voyage.

    Parameters are normalized to a 0-100 risk scale and combined using
    RISK_WEIGHTS.  The function returns a dictionary because the Streamlit
    dashboard expects dictionary-style access such as risk["risk_score"].
    """

    # Accept a list/tuple as a convenience as well as the dashboard's dict format.
    if isinstance(forecast_rates, (list, tuple)):
        forecast_rates = {
            "7_day": forecast_rates[0] if len(forecast_rates) > 0 else current_rate,
            "15_day": forecast_rates[1] if len(forecast_rates) > 1 else current_rate,
            "30_day": forecast_rates[2] if len(forecast_rates) > 2 else current_rate,
        }
    elif not isinstance(forecast_rates, dict):
        forecast_rates = {}

    current_rate = float(current_rate or 0)
    congestion_score = _clamp(float(port_congestion or 0) * 100.0)
    weather_score = _clamp(float(weather_risk or 0) * 100.0)
    availability_score = _clamp((1.0 - float(vessel_availability or 0)) * 100.0)
    fuel_score = _fuel_price_score(float(fuel_price or 0))
    freight_score = _freight_volatility_score(current_rate, forecast_rates)

    components = {
        "Freight Volatility": freight_score,
        "Port Congestion": congestion_score,
        "Weather Risk": weather_score,
        "Vessel Availability": availability_score,
        "Fuel Price Pressure": fuel_score,
    }

    weighted_score = (
        freight_score * RISK_WEIGHTS["freight_volatility"]
        + congestion_score * RISK_WEIGHTS["port_congestion"]
        + weather_score * RISK_WEIGHTS["weather_risk"]
        + availability_score * RISK_WEIGHTS["vessel_availability"]
        + fuel_score * RISK_WEIGHTS["fuel_price"]
    )

    risk_score = round(_clamp(weighted_score), 1)

    # IMPORTANT: 55+ is HIGH so a genuinely severe combination such as
    # congestion=0.90, weather=0.85 and availability=0.25 is not labelled MEDIUM.
    if risk_score < 30:
        risk_level = "LOW"
    elif risk_score < 55:
        risk_level = "MEDIUM"
    elif risk_score < 80:
        risk_level = "HIGH"
    else:
        risk_level = "CRITICAL"

    # Show only meaningful contributors in the UI.
    factors: List[str] = []
    if freight_score >= 40:
        factors.append(f"High freight-rate volatility ({freight_score:.0f}/100)")
    elif freight_score >= 20:
        factors.append(f"Moderate freight-rate volatility ({freight_score:.0f}/100)")

    if congestion_score >= 70:
        factors.append(f"Severe port congestion ({congestion_score:.0f}/100)")
    elif congestion_score >= 40:
        factors.append(f"Elevated port congestion ({congestion_score:.0f}/100)")

    if weather_score >= 70:
        factors.append(f"Severe weather risk ({weather_score:.0f}/100)")
    elif weather_score >= 40:
        factors.append(f"Elevated weather risk ({weather_score:.0f}/100)")

    if availability_score >= 70:
        factors.append(f"Low vessel availability ({100 - availability_score:.0f}% available)")
    elif availability_score >= 40:
        factors.append(f"Reduced vessel availability ({100 - availability_score:.0f}% available)")

    if fuel_score >= 70:
        factors.append(f"High fuel-price pressure (${float(fuel_price):,.0f}/tonne)")
    elif fuel_score >= 40:
        factors.append(f"Elevated fuel-price pressure (${float(fuel_price):,.0f}/tonne)")

    if not factors:
        factors = ["No major risk factors detected."]

    # Risk-specific mitigation recommendations.
    mitigation_actions: List[str] = []

    if risk_level in ("HIGH", "CRITICAL") or congestion_score >= 70:
        mitigation_actions.append("Evaluate alternate East Coast Indian ports or flexible arrival windows.")

    if risk_level in ("HIGH", "CRITICAL") or weather_score >= 70:
        mitigation_actions.append("Include weather buffers and alternative voyage planning.")

    if risk_level in ("HIGH", "CRITICAL") or availability_score >= 70:
        mitigation_actions.append("Secure vessel capacity earlier to reduce chartering risk.")

    if fuel_score >= 40:
        mitigation_actions.append("Consider fuel-price sensitivity and fuel-efficient vessel selection.")

    if freight_score >= 20:
        mitigation_actions.append("Monitor market conditions closely before final charter commitment.")

    if risk_level == "LOW":
        mitigation_actions.insert(0, "Consider early chartering or short-term rate locking.")
        mitigation_actions.append("Proceed with normal monitoring.")
    elif risk_level == "MEDIUM" and not mitigation_actions:
        mitigation_actions.append("Use flexible charter terms and continue monitoring market conditions.")
    elif risk_level == "CRITICAL":
        mitigation_actions.insert(0, "Delay non-essential commitments until critical risk drivers are reviewed.")

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "factors": factors,
        "mitigation_actions": mitigation_actions,
        "risk_components": components,
        "risk_weights": RISK_WEIGHTS.copy(),
    }
