# ============================================================
# SIH26006 - Freight Optimization Engine
# Vessel Selection + Charter Timing + Cost Optimization
# ============================================================

import math
import pandas as pd

from config import (
    VESSEL_TYPES,
    PORTS,
    BOOK_NOW_THRESHOLD,
    WAIT_THRESHOLD
)


# ------------------------------------------------------------
# VESSEL RANKING
# ------------------------------------------------------------

VESSEL_RANK = {
    "Handysize": 1,
    "Supramax": 2,
    "Panamax": 3,
    "Capesize": 4
}


# ------------------------------------------------------------
# CHECK VESSEL FEASIBILITY
# ------------------------------------------------------------

def is_vessel_feasible(vessel_type, destination_port):

    if vessel_type not in VESSEL_TYPES:
        return False

    if destination_port not in PORTS:
        return False

    allowed_vessel = PORTS[
        destination_port
    ]["max_vessel"]

    return (
        VESSEL_RANK[vessel_type]
        <= VESSEL_RANK[allowed_vessel]
    )


# ------------------------------------------------------------
# NUMBER OF VOYAGES
# ------------------------------------------------------------

def calculate_voyages(
    cargo_quantity,
    vessel_type
):

    capacity = VESSEL_TYPES[
        vessel_type
    ]["capacity_mt"]

    return math.ceil(
        cargo_quantity / capacity
    )


# ------------------------------------------------------------
# ESTIMATE FUEL COST
# ------------------------------------------------------------

def calculate_fuel_cost(
    cargo_quantity,
    distance_km,
    fuel_price,
    vessel_type=None
):
    """Estimate voyage fuel cost using vessel-specific daily consumption."""
    daily_consumption = {
        "Handysize": 18,
        "Supramax": 24,
        "Panamax": 32,
        "Capesize": 45
    }.get(vessel_type, 24)

    speed_knots = VESSEL_TYPES.get(vessel_type, {}).get(
        "speed_knots", 13
    )
    distance_nm = float(distance_km) / 1.852
    sailing_hours = distance_nm / speed_knots
    voyage_days = sailing_hours / 24
    voyages = calculate_voyages(cargo_quantity, vessel_type)
    fuel_used = voyage_days * daily_consumption * voyages
    return fuel_used * float(fuel_price)


def _resolve_port_value(value, destination_port, default=0.0):
    """Accept either a scalar or a per-port dictionary."""
    if isinstance(value, dict):
        return float(value.get(destination_port, default))
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


# ------------------------------------------------------------
# CALCULATE TOTAL TRANSPORT COST
# ------------------------------------------------------------

def calculate_total_cost(
    cargo_quantity,
    freight_rate,
    vessel_type,
    destination_port,
    distance_km,
    fuel_price,
    congestion,
    weather_risk
):

    vessel = VESSEL_TYPES[
        vessel_type
    ]

    port = PORTS[
        destination_port
    ]

    voyages = calculate_voyages(
        cargo_quantity,
        vessel_type
    )

    # Freight cost
    freight_cost = (
        cargo_quantity
        * freight_rate
    )

    # Charter cost
    charter_cost = (
        vessel["base_charter_cost"]
        * voyages
    )

    # Fuel cost
    fuel_cost = calculate_fuel_cost(
        cargo_quantity,
        distance_km,
        fuel_price,
        vessel_type
    )

    # Port handling cost
    handling_cost = (
        cargo_quantity
        * port["handling_cost"]
    )

    # Congestion may be a scalar or a destination-port map.
    congestion_value = _resolve_port_value(
        congestion, destination_port, 0.35
    )

    # Congestion delay penalty
    congestion_penalty = (
        freight_cost
        * congestion_value
        * 0.05
    )

    # Weather risk penalty
    weather_penalty = (
        freight_cost
        * weather_risk
        * 0.03
    )

    total_cost = (
        freight_cost
        + charter_cost
        + fuel_cost
        + handling_cost
        + congestion_penalty
        + weather_penalty
    )

    return {
        "freight_cost": round(
            freight_cost, 2
        ),
        "charter_cost": round(
            charter_cost, 2
        ),
        "fuel_cost": round(
            fuel_cost, 2
        ),
        "handling_cost": round(
            handling_cost, 2
        ),
        "congestion_penalty": round(
            congestion_penalty, 2
        ),
        "weather_penalty": round(
            weather_penalty, 2
        ),
        "total_cost": round(
            total_cost, 2
        ),
        "voyages": voyages
    }


# ------------------------------------------------------------
# OPTIMIZE VESSEL
# ------------------------------------------------------------

def optimize_vessel(
    cargo_quantity,
    freight_rate,
    destination_port,
    distance_km,
    fuel_price,
    congestion,
    weather_risk,
    selected_vessel_type=None
):

    results = []

    for vessel_type in VESSEL_TYPES:

        if not is_vessel_feasible(
            vessel_type,
            destination_port
        ):
            continue

        cost = calculate_total_cost(
            cargo_quantity=cargo_quantity,
            freight_rate=freight_rate,
            vessel_type=vessel_type,
            destination_port=destination_port,
            distance_km=distance_km,
            fuel_price=fuel_price,
            congestion=congestion,
            weather_risk=weather_risk
        )

        results.append({
            "vessel_type": vessel_type,
            **cost
        })

    if not results:
        return None, pd.DataFrame()

    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        "total_cost"
    ).reset_index(drop=True)

    best_vessel = results_df.iloc[0].to_dict()

    return best_vessel, results_df


# ------------------------------------------------------------
# CHARTER TIMING DECISION
# ------------------------------------------------------------

def optimize_charter_timing(
    current_rate,
    forecasts,
    cargo_quantity,
    waiting_cost_per_day=5000
):

    forecast_7 = forecasts.get(
        "7_day",
        forecasts.get("7d", current_rate)
    )

    forecast_15 = forecasts.get(
        "15_day",
        forecasts.get("15d", current_rate)
    )

    forecast_30 = forecasts.get(
        "30_day",
        forecasts.get("30d", current_rate)
    )

    change_7 = (
        forecast_7 - current_rate
    ) / current_rate

    change_15 = (
        forecast_15 - current_rate
    ) / current_rate

    change_30 = (
        forecast_30 - current_rate
    ) / current_rate

    # Expected costs
    cost_now = (
        current_rate
        * cargo_quantity
    )

    cost_7 = (
        forecast_7
        * cargo_quantity
        + waiting_cost_per_day * 7
    )

    cost_15 = (
        forecast_15
        * cargo_quantity
        + waiting_cost_per_day * 15
    )

    cost_30 = (
        forecast_30
        * cargo_quantity
        + waiting_cost_per_day * 30
    )

    options = {
        "Book Now": cost_now,
        "Wait 7 Days": cost_7,
        "Wait 15 Days": cost_15,
        "Wait 30 Days": cost_30
    }

    best_option = min(
        options,
        key=options.get
    )

    if best_option == "Book Now":
        recommendation = (
            "BOOK NOW"
        )

    elif best_option == "Wait 7 Days":
        recommendation = (
            "WAIT 7 DAYS"
        )

    elif best_option == "Wait 15 Days":
        recommendation = (
            "WAIT 15 DAYS"
        )

    else:
        recommendation = (
            "WAIT 30 DAYS"
        )

    return {
        "recommendation": recommendation,
        "current_rate": round(
            current_rate, 2
        ),
        "forecast_7_day": round(
            forecast_7, 2
        ),
        "forecast_15_day": round(
            forecast_15, 2
        ),
        "forecast_30_day": round(
            forecast_30, 2
        ),
        "change_7_day_pct": round(
            change_7 * 100, 2
        ),
        "change_15_day_pct": round(
            change_15 * 100, 2
        ),
        "change_30_day_pct": round(
            change_30 * 100, 2
        ),
        "expected_costs": {
            key: round(value, 2)
            for key, value in options.items()
        }
    }


# ------------------------------------------------------------
# PORT OPTIMIZATION
# ------------------------------------------------------------

def optimize_destination_port(
    cargo_quantity,
    freight_rate,
    origin_port,
    port_options,
    distance_map,
    fuel_price,
    congestion,
    weather_risk
):

    results = []

    for destination_port in port_options:

        if destination_port not in PORTS:
            continue

        distance_km = distance_map.get(
            destination_port,
            1500
        )

        best_vessel, vessel_results = (
            optimize_vessel(
                cargo_quantity=cargo_quantity,
                freight_rate=freight_rate,
                destination_port=destination_port,
                distance_km=distance_km,
                fuel_price=fuel_price,
                congestion=congestion,
                weather_risk=weather_risk
            )
        )

        if best_vessel is None:
            continue

        results.append({
            "origin_port": origin_port,
            "destination_port": destination_port,
            "recommended_vessel": (
                best_vessel["vessel_type"]
            ),
            "total_cost": (
                best_vessel["total_cost"]
            ),
            "voyages": (
                best_vessel["voyages"]
            )
        })

    if not results:
        return None, pd.DataFrame()

    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        "total_cost"
    ).reset_index(drop=True)

    best_port = results_df.iloc[0].to_dict()

    return best_port, results_df


# ------------------------------------------------------------
# SAVINGS CALCULATION
# ------------------------------------------------------------

def calculate_savings(
    baseline_cost,
    optimized_cost
):

    if baseline_cost <= 0:
        return 0.0, 0.0

    savings = (
        baseline_cost
        - optimized_cost
    )

    savings_percentage = (
        savings / baseline_cost
    ) * 100

    return (
        round(savings, 2),
        round(savings_percentage, 2)
    )


# ------------------------------------------------------------
# COMPLETE OPTIMIZATION
# ------------------------------------------------------------
# ------------------------------------------------------------
# MAIN OPTIMIZATION FUNCTION
# ------------------------------------------------------------

def run_optimization(
    cargo_quantity,
    current_rate,
    forecasts,
    destination_port,
    distance_km,
    fuel_price,
    congestion,
    weather_risk,
    selected_vessel_type=None
):
    """
    Run complete vessel and charter optimization.
    """

    # 1. Charter timing
    timing = optimize_charter_timing(
        current_rate=current_rate,
        forecasts=forecasts,
        cargo_quantity=cargo_quantity
    )

    # 2. Vessel optimization
    best_vessel, vessel_table = optimize_vessel(
        cargo_quantity=cargo_quantity,
        freight_rate=current_rate,
        destination_port=destination_port,
        distance_km=distance_km,
        fuel_price=fuel_price,
        congestion=congestion,
        weather_risk=weather_risk,
        selected_vessel_type=selected_vessel_type
    )

    # 3. Handle case when no feasible vessel is found
    if best_vessel is None:
        return {
            "timing": timing,
            "vessel": None,
            "vessel_table": vessel_table,
            "savings": 0,
            "savings_percentage": 0
        }

    # 4. Baseline = highest feasible vessel cost
    baseline_cost = vessel_table[
        "total_cost"
    ].max()

    # 5. Optimized vessel cost
    optimized_cost = best_vessel[
        "total_cost"
    ]

    # 6. Calculate savings
    savings, savings_percentage = calculate_savings(
        baseline_cost,
        optimized_cost
    )

    # 7. Final optimization result
    return {
        "timing": timing,
        "vessel": best_vessel,
        "vessel_table": vessel_table,
        "baseline_cost": round(
            baseline_cost,
            2
        ),
        "optimized_cost": round(
            optimized_cost,
            2
        ),
        "savings": savings,
        "savings_percentage": savings_percentage
    }