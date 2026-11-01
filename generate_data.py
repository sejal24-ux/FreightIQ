"""
generate_data.py

Purpose:
--------
Generates a REALISTIC SYNTHETIC dataset for the SIH project:
"Development of an Intelligent Freight Forecasting Model for Optimized
Vessel Chartering and Bulk Cargo Procurement from Overseas to East Coast
of India".

Output: data/freight_data.csv

Design notes (for entity-level forecasting evaluation):
- The dataset is a PANEL: a fixed list of freight-market ENTITIES, each with
  one row for every calendar day from 2019-01-01 to 2024-12-31.
- An entity is the combination
      (origin_port, destination_port, cargo_type, vessel_type)
  These four columns already exist in the schema, so no new column is needed.
  origin_country is fully determined by origin_port.
- Only a curated subset of all possible combinations is generated (see
  ENTITIES), to keep the file small enough for scikit-learn Random Forest
  training: 12 entities x 2192 days = 26,304 rows.
- Market drivers are autocorrelated daily processes (trend + seasonality +
  persistence). Some are shared market-wide (fuel, freight cycle), some are
  specific to a cargo type, destination port, or vessel type, so entities
  are related but not identical.
- Fully deterministic via one numpy Generator with a fixed seed.
- Future-target helper `add_future_targets` builds 7/15/30-day calendar
  targets within each entity only. Targets are NOT written to the CSV, so
  the original column schema is unchanged.

Only pandas, numpy, and the standard library are used.

Run:
    python generate_data.py
"""

import os
from datetime import datetime

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------
# 1. SETTINGS / REPRODUCIBILITY
# ---------------------------------------------------------------------
RANDOM_SEED = 42

START_DATE = datetime(2019, 1, 1)
END_DATE = datetime(2024, 12, 31)

OUTPUT_DIR = "data"
OUTPUT_FILE = "freight_data.csv"

FORECAST_HORIZONS_DAYS = (7, 15, 30)

# Column names/order are preserved from the original dataset.
COLUMNS = [
    "date",
    "origin_country",
    "origin_port",
    "destination_port",
    "cargo_type",
    "cargo_quantity_mt",
    "freight_rate_usd_per_mt",
    "fuel_price_usd_per_tonne",
    "vessel_type",
    "vessel_capacity_mt",
    "vessel_availability",
    "port_congestion_index",
    "weather_risk_index",
    "demand_index",
    "voyage_distance_km",
    "expected_transit_days",
    "season",
]

# ---------------------------------------------------------------------
# 2. REFERENCE DATA (countries, ports, cargo, vessels)
# ---------------------------------------------------------------------

ORIGIN_COUNTRY_PORTS = {
    "Australia": ["Newcastle", "Port Hedland"],
    "Indonesia": ["Tanjung Bara"],
    "South Africa": ["Richards Bay"],
}
PORT_TO_COUNTRY = {
    port: country
    for country, ports in ORIGIN_COUNTRY_PORTS.items()
    for port in ports
}

DESTINATION_PORTS = ["Paradip", "Visakhapatnam", "Chennai", "Kamarajar"]

CARGO_TYPES = ["Coal", "Iron Ore", "Grain"]

VESSEL_TYPES = ["Supramax", "Panamax", "Capesize"]

# Typical deadweight tonnage (DWT) capacity ranges per vessel type (in MT)
VESSEL_CAPACITY_RANGE_MT = {
    "Supramax": (50_000, 60_000),
    "Panamax": (65_000, 80_000),
    "Capesize": (150_000, 180_000),
}

# Vessel class sampling weights per cargo type. Used here to confirm that
# every selected entity is a plausible cargo/vessel pairing (weight > 0).
CARGO_VESSEL_WEIGHTS = {
    "Coal": {"Supramax": 0.35, "Panamax": 0.40, "Capesize": 0.25},
    "Iron Ore": {"Supramax": 0.15, "Panamax": 0.30, "Capesize": 0.55},
    "Grain": {"Supramax": 0.55, "Panamax": 0.35, "Capesize": 0.10},
}

# Approximate one-way sea voyage distances (km)
BASE_DISTANCE_KM = {
    ("Newcastle", "Paradip"): 9700,
    ("Newcastle", "Visakhapatnam"): 9500,
    ("Newcastle", "Chennai"): 9300,
    ("Newcastle", "Kamarajar"): 9250,

    ("Port Hedland", "Paradip"): 8600,
    ("Port Hedland", "Visakhapatnam"): 8400,
    ("Port Hedland", "Chennai"): 7800,
    ("Port Hedland", "Kamarajar"): 7750,

    ("Tanjung Bara", "Paradip"): 5600,
    ("Tanjung Bara", "Visakhapatnam"): 5300,
    ("Tanjung Bara", "Chennai"): 4700,
    ("Tanjung Bara", "Kamarajar"): 4650,

    ("Richards Bay", "Paradip"): 8100,
    ("Richards Bay", "Visakhapatnam"): 7900,
    ("Richards Bay", "Chennai"): 7500,
    ("Richards Bay", "Kamarajar"): 7450,
}

# Approximate average laden bulk carrier speed (km/day, ~10-11 knots)
AVG_VESSEL_SPEED_KM_PER_DAY = 480

SEASONAL_MULTIPLIER = {
    "Winter": 1.05, "Summer": 0.97, "Monsoon": 1.10, "Post-Monsoon": 1.03,
}
CARGO_MULTIPLIER = {"Coal": 1.00, "Iron Ore": 0.95, "Grain": 1.08}

# ---------------------------------------------------------------------
# 3. ENTITY DEFINITION
# ---------------------------------------------------------------------
# Full cross product would be 4 origin ports x 4 destinations x 3 cargo x
# 3 vessels = 144 entities (~315k daily rows) -- too large and too redundant
# for Random Forest training. Instead, a curated set of 12 realistic
# trade lanes is used. Every origin port, destination port, cargo type and
# vessel type appears at least once.
#
# Entity key: (origin_port, destination_port, cargo_type, vessel_type)
ENTITY_KEYS = ["origin_port", "destination_port", "cargo_type", "vessel_type"]

ENTITIES = [
    # Coal
    ("Newcastle",    "Kamarajar",     "Coal",     "Panamax"),
    ("Tanjung Bara", "Paradip",       "Coal",     "Supramax"),
    ("Tanjung Bara", "Chennai",       "Coal",     "Supramax"),
    ("Tanjung Bara", "Visakhapatnam", "Coal",     "Panamax"),
    ("Richards Bay", "Visakhapatnam", "Coal",     "Panamax"),
    ("Richards Bay", "Paradip",       "Coal",     "Capesize"),
    # Iron ore
    ("Port Hedland", "Paradip",       "Iron Ore", "Capesize"),
    ("Port Hedland", "Visakhapatnam", "Iron Ore", "Capesize"),
    ("Port Hedland", "Kamarajar",     "Iron Ore", "Panamax"),
    # Grain
    ("Newcastle",    "Chennai",       "Grain",    "Supramax"),
    ("Newcastle",    "Visakhapatnam", "Grain",    "Panamax"),
    ("Richards Bay", "Chennai",       "Grain",    "Supramax"),
]

# ---------------------------------------------------------------------
# 4. HELPER FUNCTIONS
# ---------------------------------------------------------------------


def get_season(month: int) -> str:
    """Map a calendar month to an Indian meteorological season."""
    if month in (12, 1, 2):
        return "Winter"
    elif month in (3, 4, 5):
        return "Summer"
    elif month in (6, 7, 8, 9):
        return "Monsoon"
    return "Post-Monsoon"  # months 10, 11


def ar1_series(rng: np.random.Generator, n: int, phi: float, stationary_std: float) -> np.ndarray:
    """
    Zero-mean AR(1) process with persistence `phi` and long-run standard
    deviation `stationary_std`. Used for smooth, autocorrelated movements.
    """
    sigma = stationary_std * np.sqrt(1.0 - phi ** 2)
    x = np.empty(n)
    x[0] = rng.normal(0.0, stationary_std)
    shocks = rng.normal(0.0, sigma, size=n)
    for t in range(1, n):
        x[t] = phi * x[t - 1] + shocks[t]
    return x


def check_entity_definitions() -> None:
    """Confirm every entity uses known ports/cargo/vessels and a valid pairing."""
    if len(set(ENTITIES)) != len(ENTITIES):
        raise ValueError("ENTITIES contains duplicates.")
    for origin_port, dest_port, cargo, vessel in ENTITIES:
        if origin_port not in PORT_TO_COUNTRY:
            raise ValueError(f"Unknown origin port: {origin_port}")
        if dest_port not in DESTINATION_PORTS:
            raise ValueError(f"Unknown destination port: {dest_port}")
        if cargo not in CARGO_TYPES:
            raise ValueError(f"Unknown cargo type: {cargo}")
        if vessel not in VESSEL_TYPES:
            raise ValueError(f"Unknown vessel type: {vessel}")
        if (origin_port, dest_port) not in BASE_DISTANCE_KM:
            raise ValueError(f"No distance defined for {origin_port} -> {dest_port}")
        if CARGO_VESSEL_WEIGHTS[cargo].get(vessel, 0) <= 0:
            raise ValueError(f"Implausible cargo/vessel pairing: {cargo} on {vessel}")


# ---------------------------------------------------------------------
# 5. VALIDATION
# ---------------------------------------------------------------------

# Fields that must be strictly greater than zero
POSITIVE_FIELDS = [
    "cargo_quantity_mt",
    "freight_rate_usd_per_mt",
    "fuel_price_usd_per_tonne",
    "vessel_capacity_mt",
    "vessel_availability",
    "voyage_distance_km",
    "expected_transit_days",
]

# Fields that must be greater than or equal to zero
NONNEGATIVE_FIELDS = [
    "port_congestion_index",
    "weather_risk_index",
    "demand_index",
]

# Fields that must lie within [0, 1]
INDEX_FIELDS = [
    "port_congestion_index",
    "weather_risk_index",
    "demand_index",
]


def validate_dataset(
    df: pd.DataFrame,
    start_date: datetime = START_DATE,
    end_date: datetime = END_DATE,
) -> None:
    """Explicit sanity checks. Raises ValueError on the first failure."""
    # --- schema ---
    if list(df.columns) != COLUMNS:
        raise ValueError("Column names/order differ from the expected schema.")
    if df.isnull().any().any():
        raise ValueError("Dataset contains missing values.")

    # --- numeric finiteness ---
    numeric_cols = POSITIVE_FIELDS + NONNEGATIVE_FIELDS
    if not np.isfinite(df[numeric_cols].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite numeric values found.")

    # --- positive fields: strictly > 0 ---
    for col in POSITIVE_FIELDS:
        if not (df[col] > 0).all():
            raise ValueError(f"{col} must be strictly positive.")

    # --- nonnegative fields: >= 0 ---
    for col in NONNEGATIVE_FIELDS:
        if not (df[col] >= 0).all():
            raise ValueError(f"{col} must be nonnegative.")

    # --- index ranges: within [0, 1] ---
    for col in INDEX_FIELDS:
        if not df[col].between(0.0, 1.0).all():
            raise ValueError(f"{col} must be within [0, 1].")

    # --- cargo versus vessel capacity ---
    if (df["cargo_quantity_mt"] > df["vessel_capacity_mt"]).any():
        raise ValueError("cargo_quantity_mt exceeds vessel_capacity_mt.")
    for vessel, (low, high) in VESSEL_CAPACITY_RANGE_MT.items():
        caps = df.loc[df["vessel_type"] == vessel, "vessel_capacity_mt"]
        if not caps.between(low, high).all():
            raise ValueError(f"vessel_capacity_mt outside {low}-{high} for {vessel}.")

    # --- categorical validity ---
    if not df["origin_port"].isin(PORT_TO_COUNTRY.keys()).all():
        raise ValueError("Unknown origin_port found.")
    if not (df["origin_port"].map(PORT_TO_COUNTRY) == df["origin_country"]).all():
        raise ValueError("origin_country does not match origin_port.")
    if not df["destination_port"].isin(DESTINATION_PORTS).all():
        raise ValueError("Unknown destination_port found.")
    if not df["cargo_type"].isin(CARGO_TYPES).all():
        raise ValueError("Unknown cargo_type found.")
    if not df["vessel_type"].isin(VESSEL_TYPES).all():
        raise ValueError("Unknown vessel_type found.")

    # --- dates and season ---
    dates = pd.to_datetime(df["date"], format="%Y-%m-%d")
    expected_season = dates.dt.month.map(get_season)
    if not (expected_season == df["season"]).all():
        raise ValueError("season does not match date.")

    # --- voyage distance within the allowed route variation ---
    base = pd.Series(
        [BASE_DISTANCE_KM[(o, d)] for o, d in zip(df["origin_port"], df["destination_port"])],
        index=df.index,
    )
    ratio = df["voyage_distance_km"] / base
    if not ratio.between(0.969, 1.051).all():
        raise ValueError("voyage_distance_km outside the allowed route variation.")

    # --- entity panel structure: one continuous daily series per entity ---
    if df.duplicated(subset=ENTITY_KEYS + ["date"]).any():
        raise ValueError("Duplicate (entity, date) rows found.")

    n_days = (end_date - start_date).days + 1
    first_day = start_date.strftime("%Y-%m-%d")
    last_day = end_date.strftime("%Y-%m-%d")
    groups = df.groupby(ENTITY_KEYS, sort=False)["date"]
    sizes = groups.size()
    if len(sizes) != len(ENTITIES):
        raise ValueError("Unexpected number of entities in dataset.")
    if not (sizes == n_days).all():
        raise ValueError("Each entity must have exactly one row per calendar day.")
    if not (groups.min() == first_day).all() or not (groups.max() == last_day).all():
        raise ValueError("Each entity must span the full date range.")


# ---------------------------------------------------------------------
# 6. MAIN DATA GENERATION
# ---------------------------------------------------------------------


def generate_dataset(
    start_date: datetime = START_DATE,
    end_date: datetime = END_DATE,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """
    Generate the synthetic freight panel: one row per calendar day for each
    entity in ENTITIES, with the original 17-column schema.
    """
    check_entity_definitions()
    rng = np.random.default_rng(seed)

    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    n = len(dates)
    date_strings = dates.strftime("%Y-%m-%d").to_numpy()
    seasons = np.array([get_season(m) for m in dates.month])
    is_monsoon = seasons == "Monsoon"
    is_rough_weather_season = np.isin(seasons, ["Monsoon", "Post-Monsoon"])
    is_peak_demand_season = np.isin(seasons, ["Winter", "Post-Monsoon"])
    years_elapsed = (dates - pd.Timestamp(start_date)).days.to_numpy() / 365.25
    seasonal_mult = np.array([SEASONAL_MULTIPLIER[s] for s in seasons])

    # ---- Shared market-wide drivers (same for every entity) ----------------
    # Slow-moving freight market cycle
    market_cycle = ar1_series(rng, n, phi=0.99, stationary_std=1.0)

    # Fuel price (USD/tonne): upward trend + seasonal bump + persistent noise
    fuel_price = (
        420
        + years_elapsed * 18
        + np.where(is_rough_weather_season, 25, 0)
        + ar1_series(rng, n, phi=0.98, stationary_std=30.0)
    )
    fuel_price = np.round(np.maximum(fuel_price, 250), 2)

    # ---- Drivers shared within a group of entities -------------------------
    # Demand cycle per cargo type
    cargo_cycle = {c: ar1_series(rng, n, phi=0.97, stationary_std=1.0) for c in CARGO_TYPES}

    # Vessel-market tightness cycle per vessel type
    vessel_cycle = {v: ar1_series(rng, n, phi=0.95, stationary_std=1.0) for v in VESSEL_TYPES}

    # Congestion per destination port (higher in monsoon, persistent)
    congestion_by_port = {}
    for port in DESTINATION_PORTS:
        series = (
            0.35
            + np.where(is_monsoon, 0.175, 0.0)
            + ar1_series(rng, n, phi=0.90, stationary_std=0.08)
            + 0.02 * market_cycle
        )
        congestion_by_port[port] = np.round(np.clip(series, 0.0, 1.0), 2)

    # Weather risk per destination port: shared east-coast regional component
    # plus a port-specific component (higher in cyclone-prone Jun-Nov)
    weather_region = ar1_series(rng, n, phi=0.85, stationary_std=0.10)
    weather_by_port = {}
    for port in DESTINATION_PORTS:
        series = (
            np.where(is_rough_weather_season, 0.70, 0.225)
            + weather_region
            + ar1_series(rng, n, phi=0.80, stationary_std=0.06)
            + rng.normal(0, 0.03, size=n)
        )
        weather_by_port[port] = np.round(np.clip(series, 0.02, 1.0), 2)

    # ---- Per-entity daily series --------------------------------------------
    frames = []
    for order, (origin_port, dest_port, cargo, vessel) in enumerate(ENTITIES):
        origin_country = PORT_TO_COUNTRY[origin_port]
        cap_low, cap_high = VESSEL_CAPACITY_RANGE_MT[vessel]

        # Vessel capacity: stable around an entity-level nominal size with
        # small daily variation, always inside the vessel-class range.
        nominal_capacity = int(rng.integers(cap_low, cap_high + 1))
        capacity = np.clip(
            np.round(nominal_capacity * (1 + rng.normal(0, 0.02, size=n))),
            cap_low, cap_high,
        ).astype(int)

        # Cargo quantity: 75-98% of capacity (floor keeps it <= capacity)
        cargo_quantity = np.floor(capacity * rng.uniform(0.75, 0.98, size=n)).astype(int)

        # Voyage distance: entity-level route factor + tiny daily variation
        base_distance = BASE_DISTANCE_KM[(origin_port, dest_port)]
        route_factor = rng.uniform(0.97, 1.05)
        distance_factor = np.clip(route_factor + rng.normal(0, 0.005, size=n), 0.97, 1.05)
        distance = (base_distance * distance_factor).astype(int)

        congestion = congestion_by_port[dest_port]
        weather = weather_by_port[dest_port]

        # Demand index (0-1): market cycle + cargo cycle + seasonality
        demand = np.round(
            np.clip(
                0.50
                + 0.08 * market_cycle
                + 0.05 * cargo_cycle[cargo]
                + np.where(is_peak_demand_season, 0.125, 0.0)
                + rng.normal(0, 0.03, size=n),
                0.0, 1.0,
            ),
            2,
        )

        # Vessel availability: tighter when market is strong
        availability_base = np.clip(
            np.round(
                11
                - 1.5 * market_cycle
                + 1.0 * vessel_cycle[vessel]
                + rng.normal(0, 1.5, size=n)
            ),
            3, 19,
        ).astype(int)
        availability_adjustment = ((demand + congestion) * -3).astype(int)
        availability = np.maximum(1, availability_base + availability_adjustment)

        # Expected transit time: sailing time + congestion/weather delays
        transit = np.round(
            distance / AVG_VESSEL_SPEED_KM_PER_DAY
            + congestion * 3
            + weather * 2
            + rng.uniform(-0.5, 0.5, size=n),
            1,
        )
        transit = np.maximum(transit, 1.0)

        # Freight rate (USD/MT): distance-based, adjusted by market drivers
        base_rate = 8 + (distance / 1000) * 1.1
        raw_rate = (
            base_rate
            + (fuel_price - 420) * 0.02
            + demand * 10
            + congestion * 4
            + weather * 3
            + np.maximum(0, 10 - availability) * 0.5
            + 0.8 * market_cycle
        ) * seasonal_mult * CARGO_MULTIPLIER[cargo]

        # Persistent entity-specific spread + daily noise
        entity_spread = ar1_series(rng, n, phi=0.95, stationary_std=0.02)
        daily_noise = rng.normal(0, 0.03, size=n)
        freight_rate = np.round(np.maximum(raw_rate * (1 + entity_spread + daily_noise), 5.0), 2)

        frames.append(
            pd.DataFrame(
                {
                    "date": date_strings,
                    "origin_country": origin_country,
                    "origin_port": origin_port,
                    "destination_port": dest_port,
                    "cargo_type": cargo,
                    "cargo_quantity_mt": cargo_quantity,
                    "freight_rate_usd_per_mt": freight_rate,
                    "fuel_price_usd_per_tonne": fuel_price,
                    "vessel_type": vessel,
                    "vessel_capacity_mt": capacity,
                    "vessel_availability": availability,
                    "port_congestion_index": congestion,
                    "weather_risk_index": weather,
                    "demand_index": demand,
                    "voyage_distance_km": distance,
                    "expected_transit_days": transit,
                    "season": seasons,
                    "_entity_order": order,
                }
            )
        )

    df = pd.concat(frames, ignore_index=True)

    # Chronological order; entities in fixed order within each day
    df = df.sort_values(["date", "_entity_order"], kind="stable").reset_index(drop=True)
    df = df[COLUMNS]

    validate_dataset(df, start_date, end_date)
    return df


# ---------------------------------------------------------------------
# 7. FUTURE TARGET HELPER (not written to CSV)
# ---------------------------------------------------------------------


def add_future_targets(
    df: pd.DataFrame,
    target_col: str = "freight_rate_usd_per_mt",
    horizons=FORECAST_HORIZONS_DAYS,
) -> pd.DataFrame:
    """
    Add calendar-based future targets `target_{h}d` for each horizon h.

    The value at (entity, date) is the `target_col` of the SAME entity on
    date + h calendar days. The merge key includes all entity columns, so
    targets never cross entities. Rows whose future date falls beyond the end
    of the data get NaN; drop them before training.
    """
    out = df.copy()
    out["_date"] = pd.to_datetime(out["date"], format="%Y-%m-%d")
    keys = ENTITY_KEYS + ["_date"]

    for h in horizons:
        future = out[keys + [target_col]].copy()
        future["_date"] = future["_date"] - pd.Timedelta(days=h)
        future = future.rename(columns={target_col: f"target_{h}d"})
        out = out.merge(future, on=keys, how="left", validate="one_to_one")

    return out.drop(columns="_date")


# ---------------------------------------------------------------------
# 8. SCRIPT ENTRY POINT
# ---------------------------------------------------------------------


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(OUTPUT_DIR, OUTPUT_FILE)

    df = generate_dataset()
    df.to_csv(output_path, index=False)

    print("Dataset generated successfully.")
    print(f"Rows: {len(df)}")
    print(f"Entities: {len(ENTITIES)}  |  Days per entity: {len(df) // len(ENTITIES)}")
    print(f"Date range: {df['date'].iloc[0]} to {df['date'].iloc[-1]}")
    print(f"Saved to: {output_path}")
    print("\nPreview of generated data:")
    print(df.head())


if __name__ == "__main__":
    main()