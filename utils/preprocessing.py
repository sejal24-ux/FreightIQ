"""
FreightIQ preprocessing and feature engineering.

Design notes
------------
* Entity-aware: every history feature (lags, rolling stats, trends) is computed
  inside one time series, defined by DEFAULT_ENTITY_COLUMNS
  (origin_port, destination_port, cargo_type, vessel_type).
* Leakage-safe: history features for a row dated T use only observations from
  dates strictly BEFORE T. Rows sharing the same entity and date share the same
  history values, so same-day siblings never leak into each other.
* Observation-based, not calendar-based: the dataset is synthetic and may not
  have one row per entity per day. "lag_7" therefore means "the 7th previous
  observation of the same entity", NOT "7 calendar days ago". Use
  describe_time_structure() to see how irregular the data is, and
  freight_rate_obs_gap_days to see how stale a lag is.
* Horizon targets (7/15/30 days) are built by add_horizon_targets() using real
  calendar dates per entity. Never use df.shift(-horizon) for targets.
"""

import warnings
from typing import Dict, List, Optional, Sequence

import numpy as np
import pandas as pd


# ============================================================
# CONSTANTS
# ============================================================

DATE_COLUMN = "date"
TARGET_COLUMN = "freight_rate_usd_per_mt"
HORIZON_TARGET_PREFIX = "freight_rate_target_"

DEFAULT_ENTITY_COLUMNS = [
    "origin_port",
    "destination_port",
    "cargo_type",
    "vessel_type",
]

# Progressively coarser keys, used by select_entity_columns() when the
# full key gives too few observations per series.
ENTITY_FALLBACKS = [
    DEFAULT_ENTITY_COLUMNS,
    ["origin_port", "destination_port", "cargo_type"],
    ["origin_port", "destination_port"],
]

NUMERIC_COLUMNS = [
    "cargo_quantity_mt",
    "freight_rate_usd_per_mt",
    "fuel_price_usd_per_tonne",
    "vessel_capacity_mt",
    "vessel_availability",
    "port_congestion_index",
    "weather_risk_index",
    "demand_index",
    "voyage_distance_km",
    "expected_transit_days",
]

CATEGORICAL_COLUMNS = [
    "origin_country",
    "origin_port",
    "destination_port",
    "cargo_type",
    "vessel_type",
    "season",
]

# Trend / momentum / volatility features: "no history" naturally means
# "no observed change", so 0 is a meaningful neutral value for them.
NEUTRAL_ZERO_COLUMNS = [
    "freight_rate_momentum",
    "freight_rate_volatility_7",
    "freight_rate_obs_gap_days",
    "demand_trend",
    "fuel_price_trend",
    "congestion_trend",
]

FREIGHT_LAGS = (1, 3, 7)      # in observations of the same entity
MIN_HISTORY_OBS = 7           # history needed for the 7-observation window

_ENTITY_ID = "_entity_id"     # temporary column, never returned to callers

# (aliases to look for, default if nothing is found)
_COLUMN_ALIASES = {
    "fuel_price_usd_per_tonne": (["fuel_price", "fuel_price_usd_per_ton"], 650.0),
    "port_congestion_index": (["port_congestion"], 0.35),
    "weather_risk_index": (["weather_risk"], 0.20),
    "vessel_availability": ([], 0.80),
}


# ============================================================
# SMALL HELPERS
# ============================================================

def _numeric(series: pd.Series) -> pd.Series:
    """Coerce to numeric and turn +/-inf into NaN."""
    return pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan)


def _clean_dates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Parse the date column and drop rows whose date is invalid.
    Dropped rows are reported with a warning (never silently).
    """
    df = df.copy()
    df[DATE_COLUMN] = pd.to_datetime(df[DATE_COLUMN], errors="coerce")

    invalid = int(df[DATE_COLUMN].isna().sum())
    if invalid == len(df):
        raise ValueError(
            f"Column '{DATE_COLUMN}' has no valid dates; cannot build "
            "time-series features."
        )
    if invalid:
        warnings.warn(f"Dropped {invalid} row(s) with invalid '{DATE_COLUMN}' values.")
        df = df.dropna(subset=[DATE_COLUMN])

    return df


def _resolve_entity_columns(
    df: pd.DataFrame, entity_columns: Optional[Sequence[str]]
) -> List[str]:
    """Entity columns that actually exist in the dataframe."""
    wanted = DEFAULT_ENTITY_COLUMNS if entity_columns is None else entity_columns
    return [column for column in wanted if column in df.columns]


def _add_entity_id(df: pd.DataFrame, entity_columns: List[str]) -> pd.DataFrame:
    """
    Add a temporary single-column series identifier (vectorised string join).
    With no entity columns the whole dataframe is treated as one series.
    """
    if not entity_columns:
        df[_ENTITY_ID] = "all"
        return df

    ids = df[entity_columns[0]].fillna("Unknown").astype(str)
    for column in entity_columns[1:]:
        ids = ids + "|" + df[column].fillna("Unknown").astype(str)
    df[_ENTITY_ID] = ids
    return df


def _entity_daily_mean(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """
    One row per (entity, date) with the mean of `column`, sorted by entity
    then date. Collapsing same-day rows is what keeps same-date duplicates
    from leaking into each other's lag/rolling features, without deleting
    any row from the original dataframe.
    """
    frame = df[[_ENTITY_ID, DATE_COLUMN]].copy()
    frame[column] = _numeric(df[column])
    return frame.groupby([_ENTITY_ID, DATE_COLUMN], as_index=False)[column].mean()


def _past_rolling(
    daily: pd.DataFrame, column: str, window: int, stat: str, min_periods: int
) -> pd.Series:
    """
    Rolling statistic over PAST observations of the same entity.
    shift(1) happens inside each entity BEFORE rolling, so the value at the
    current date never enters its own window (leakage prevention).
    """
    return daily.groupby(_ENTITY_ID)[column].transform(
        lambda s: s.shift(1).rolling(window, min_periods=min_periods).agg(stat)
    )


def _merge_history(df: pd.DataFrame, daily: pd.DataFrame, column: str) -> pd.DataFrame:
    """Attach per-(entity, date) history features back to every original row."""
    history = daily.drop(columns=[column])
    return df.merge(history, on=[_ENTITY_ID, DATE_COLUMN], how="left")


def _add_cyclical(
    df: pd.DataFrame, source: str, period: float, offset: float = 0
) -> None:
    """sin/cos encoding: angle = 2*pi*(value - offset)/period."""
    angle = 2 * np.pi * (df[source] - offset) / period
    df[f"{source}_sin"] = np.sin(angle)
    df[f"{source}_cos"] = np.cos(angle)


# ============================================================
# VALIDATION
# ============================================================

def validate_freight_data(df: pd.DataFrame, require_target: bool = False) -> None:
    """
    Lightweight sanity checks with clear error messages.

    Raises ValueError for: empty dataframe, missing target column (when
    required) and negative values in columns that cannot be negative.
    """
    if df is None or df.empty:
        raise ValueError("Input dataframe is empty.")

    if require_target and TARGET_COLUMN not in df.columns:
        raise ValueError(
            f"Target column '{TARGET_COLUMN}' is required for this operation "
            "but is missing."
        )

    negative = [
        column
        for column in NUMERIC_COLUMNS
        if column in df.columns and (_numeric(df[column]) < 0).any()
    ]
    if negative:
        raise ValueError(f"Impossible negative values found in: {negative}")


# ============================================================
# LOAD DATA
# ============================================================

def load_data(file_path: str = "data/freight_data.csv") -> pd.DataFrame:
    """
    Load freight dataset from CSV (invalid dates become NaT).
    """

    df = pd.read_csv(file_path)

    if DATE_COLUMN in df.columns:
        df[DATE_COLUMN] = pd.to_datetime(df[DATE_COLUMN], errors="coerce")

    return df


# ============================================================
# CLEAN DATA
# ============================================================

def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and standardize freight dataset.

    * exact duplicate rows are removed (same-entity same-date rows with
      different values are KEPT and handled later in the feature step)
    * rows with invalid dates are dropped with a warning
    * negative numeric values are impossible -> treated as missing
    * missing numeric features -> column median
    * the freight-rate target is never imputed (that would invent targets)
    * missing categoricals -> "Unknown"
    """

    df = df.copy().drop_duplicates()

    if DATE_COLUMN in df.columns:
        df = _clean_dates(df)

    for column in NUMERIC_COLUMNS:
        if column not in df.columns:
            continue

        values = _numeric(df[column])

        negative = values < 0
        if negative.any():
            warnings.warn(
                f"'{column}': {int(negative.sum())} negative value(s) "
                "treated as missing."
            )
            values = values.mask(negative)

        if column != TARGET_COLUMN:
            values = values.fillna(values.median())

        df[column] = values

    for column in CATEGORICAL_COLUMNS:
        if column in df.columns:
            df[column] = df[column].fillna("Unknown")

    if DATE_COLUMN in df.columns:
        df = df.sort_values(DATE_COLUMN, kind="mergesort")

    return df.reset_index(drop=True)


# ============================================================
# TIME-STRUCTURE DIAGNOSTICS
# ============================================================

def describe_time_structure(
    df: pd.DataFrame, entity_columns: Optional[Sequence[str]] = None
) -> Dict[str, object]:
    """
    Report how regular the data is per entity. Run this on the real dataset
    before trusting calendar-day horizons.

    `supports_daily_horizons` is True only if (almost) every gap between
    consecutive observations of an entity is <= 1 day.
    """
    validate_freight_data(df)
    if DATE_COLUMN not in df.columns:
        raise ValueError(f"Column '{DATE_COLUMN}' is required.")

    frame = df.copy()
    frame[DATE_COLUMN] = pd.to_datetime(frame[DATE_COLUMN], errors="coerce")
    frame = frame.dropna(subset=[DATE_COLUMN])

    columns = _resolve_entity_columns(frame, entity_columns)
    frame = _add_entity_id(frame, columns)

    sizes = frame.groupby(_ENTITY_ID).size()
    daily = frame.drop_duplicates([_ENTITY_ID, DATE_COLUMN]).sort_values(
        [_ENTITY_ID, DATE_COLUMN]
    )
    gaps = daily.groupby(_ENTITY_ID)[DATE_COLUMN].diff().dt.days.dropna()

    has_gaps = len(gaps) > 0
    return {
        "entity_columns": columns,
        "n_entities": int(sizes.size),
        "median_observations_per_entity": float(sizes.median()),
        "duplicate_entity_dates": int(frame.duplicated([_ENTITY_ID, DATE_COLUMN]).sum()),
        "median_gap_days": float(gaps.median()) if has_gaps else None,
        "share_of_gaps_le_1_day": float((gaps <= 1).mean()) if has_gaps else None,
        "supports_daily_horizons": bool(
            has_gaps and gaps.median() <= 1 and (gaps <= 1).mean() >= 0.9
        ),
    }


def select_entity_columns(
    df: pd.DataFrame, min_obs: int = MIN_HISTORY_OBS
) -> List[str]:
    """
    Pick the finest entity key whose median series has at least `min_obs`
    observations. Falls back to the coarsest available key. Call it once at
    training time and pass the result to create_features() /
    prepare_forecasting_data() / add_horizon_targets(); save it with the model
    so prediction uses the same key.
    """
    chosen: List[str] = []
    for candidate in ENTITY_FALLBACKS:
        columns = [column for column in candidate if column in df.columns]
        if not columns:
            continue
        chosen = columns
        if df.groupby(columns).size().median() >= min_obs:
            break
    return chosen


# ============================================================
# CREATE FEATURES
# ============================================================

def _normalize_input_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Map alternative column names / apply defaults for required inputs."""
    for name, (aliases, default) in _COLUMN_ALIASES.items():
        if name in df.columns:
            continue
        source = next((alias for alias in aliases if alias in df.columns), None)
        df[name] = df[source] if source else default
    return df


def _add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Date parts plus sin/cos encodings for the cyclical ones."""
    dates = df[DATE_COLUMN]

    df["year"] = dates.dt.year
    df["month"] = dates.dt.month
    df["day"] = dates.dt.day
    df["day_of_week"] = dates.dt.dayofweek
    df["week_of_year"] = dates.dt.isocalendar().week.astype(int)
    df["quarter"] = dates.dt.quarter
    df["day_of_year"] = dates.dt.dayofyear

    _add_cyclical(df, "month", period=12, offset=1)
    _add_cyclical(df, "day_of_week", period=7)
    _add_cyclical(df, "day_of_year", period=365.25, offset=1)

    return df


def _add_operational_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Interaction features (business meaning unchanged). Inputs are coerced to
    numeric with inf -> NaN, so NaN propagates instead of producing inf.
    Imputation happens later in prepare_forecasting_data().
    """
    fuel = _numeric(df["fuel_price_usd_per_tonne"])
    congestion = _numeric(df["port_congestion_index"])

    if "voyage_distance_km" in df.columns:
        df["fuel_distance_index"] = fuel * _numeric(df["voyage_distance_km"])

    if "demand_index" in df.columns:
        df["demand_congestion_index"] = _numeric(df["demand_index"]) * congestion

    # Mean of the available risk components (skips NaN components).
    risk_components = pd.concat(
        [
            congestion,
            _numeric(df["weather_risk_index"]),
            1 - _numeric(df["vessel_availability"]),
        ],
        axis=1,
    )
    df["risk_index"] = risk_components.mean(axis=1)

    return df


def _add_freight_history_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Entity-aware lag / rolling / momentum features for the freight rate.

    LEAKAGE: every value for a row dated T comes from the same entity's
    observations on dates < T. The current rate is never used.
    NOTE: lags count observations, not calendar days (see module docstring).
    """
    daily = _entity_daily_mean(df, TARGET_COLUMN)
    grouped = daily.groupby(_ENTITY_ID)[TARGET_COLUMN]

    for lag in FREIGHT_LAGS:
        daily[f"freight_rate_lag_{lag}"] = grouped.shift(lag)

    daily["freight_rate_ma_3"] = _past_rolling(daily, TARGET_COLUMN, 3, "mean", 1)
    daily["freight_rate_ma_7"] = _past_rolling(daily, TARGET_COLUMN, 7, "mean", 1)
    daily["freight_rate_volatility_7"] = _past_rolling(daily, TARGET_COLUMN, 7, "std", 2)

    # Momentum: previous observation minus the 7th previous observation.
    daily["freight_rate_momentum"] = (
        daily["freight_rate_lag_1"] - daily["freight_rate_lag_7"]
    )

    # Data-quality signals so the model can tell "no history" and "stale
    # history" apart from real values (imputed lags are not real history).
    daily["freight_rate_history_count"] = grouped.cumcount()
    daily["freight_rate_obs_gap_days"] = (
        daily.groupby(_ENTITY_ID)[DATE_COLUMN].diff().dt.days
    )

    return _merge_history(df, daily, TARGET_COLUMN)


def _add_past_average_and_trend(
    df: pd.DataFrame,
    column: str,
    average_name: str,
    trend_name: str,
    lag_name: Optional[str] = None,
) -> pd.DataFrame:
    """
    Past 7-observation average (shifted, so it excludes the current value)
    and trend = current value - past average. The current value of an
    exogenous driver is known at forecast time, so it is allowed here.
    """
    daily = _entity_daily_mean(df, column)

    if lag_name:
        daily[lag_name] = daily.groupby(_ENTITY_ID)[column].shift(1)
    daily[average_name] = _past_rolling(daily, column, 7, "mean", 1)

    df = _merge_history(df, daily, column)
    df[trend_name] = _numeric(df[column]) - df[average_name]
    return df



def create_features(
    df: pd.DataFrame,
    entity_columns: Optional[Sequence[str]] = None,
    require_target: bool = False,
) -> pd.DataFrame:
    """
    Create time-based, operational and entity-aware time-series features.

    Historical features are calculated chronologically, but the final
    dataframe is restored to its original input row order.

    This ensures features remain aligned with separately generated targets.
    """

    validate_freight_data(df, require_target=require_target)

    df = df.copy()

    # Preserve original row identity
    row_id = "_original_row_id"

    if row_id in df.columns:
        raise ValueError(f"Reserved column already exists: {row_id}")

    df[row_id] = np.arange(len(df))

    has_date = DATE_COLUMN in df.columns

    if has_date:
        df = _clean_dates(df)

    df = _normalize_input_columns(df)

    if has_date:
        columns = _resolve_entity_columns(df, entity_columns)
        df = _add_entity_id(df, columns)

        # Sort chronologically for correct historical calculations
        df = df.sort_values(
            [DATE_COLUMN, _ENTITY_ID],
            kind="mergesort"
        ).reset_index(drop=True)

        df = _add_calendar_features(df)

    if "month" in df.columns:
        df["is_peak_season"] = (
            df["month"].isin([6, 7, 8, 9]).astype(int)
        )

    df = _add_operational_features(df)

    # Calculate historical features using past observations only
    if has_date:

        if TARGET_COLUMN in df.columns:
            df = _add_freight_history_features(df)

            if (
                len(df) > 1
                and (
                    df["freight_rate_history_count"] >= MIN_HISTORY_OBS
                ).mean() < 0.5
            ):
                warnings.warn(
                    f"Most rows have fewer than {MIN_HISTORY_OBS} "
                    "prior observations for their entity. "
                    "Consider a coarser key using "
                    "select_entity_columns()."
                )

        if "demand_index" in df.columns:
            df = _add_past_average_and_trend(
                df,
                "demand_index",
                "demand_ma_7",
                "demand_trend"
            )

        df = _add_past_average_and_trend(
            df,
            "fuel_price_usd_per_tonne",
            "fuel_price_ma_7",
            "fuel_price_trend",
            lag_name="fuel_price_lag_1"
        )

        df = _add_past_average_and_trend(
            df,
            "port_congestion_index",
            "congestion_ma_7",
            "congestion_trend"
        )

        df = df.drop(columns=[_ENTITY_ID])

    # Restore the original input row order
    df = df.sort_values(
        row_id,
        kind="stable"
    )

    df = df.drop(columns=[row_id])

    return df.reset_index(drop=True)



# ============================================================
# FORECAST HORIZON TARGETS
# ============================================================

def horizon_target_column(horizon: int) -> str:
    """Name of the target column created for a horizon, e.g. 'freight_rate_target_7d'."""
    return f"{HORIZON_TARGET_PREFIX}{horizon}d"


def add_horizon_targets(
    df: pd.DataFrame,
    horizons: Sequence[int] = (7, 15, 30),
    target_column: str = TARGET_COLUMN,
    entity_columns: Optional[Sequence[str]] = None,
    tolerance_days: int = 0,
) -> pd.DataFrame:
    """
    Add one target column per horizon using real calendar dates per entity:

        target_h(row) = rate of the SAME entity on (row date + h days)

    With tolerance_days=0 only an exact date match counts. With
    tolerance_days=k, the first observation of that entity within
    [date + h, date + h + k] days is used. Rows with no such observation get
    NaN (they are NOT filled); drop them before training. If coverage is
    low the data is too irregular for that horizon and a warning is raised.

    Call this on data that still has the date and entity columns (the output
    of clean_data / create_features). The returned index is reset.
    """
    validate_freight_data(df)
    for column in (DATE_COLUMN, target_column):
        if column not in df.columns:
            raise ValueError(f"Column '{column}' is required to build horizon targets.")
    if any(int(h) <= 0 for h in horizons):
        raise ValueError("Forecast horizons must be positive numbers of days.")

    out = _clean_dates(df).reset_index(drop=True)
    columns = _resolve_entity_columns(out, entity_columns)
    out = _add_entity_id(out, columns)

    future = (
        _entity_daily_mean(out, target_column)
        .rename(columns={DATE_COLUMN: "_future_date", target_column: "_future_value"})
        .dropna(subset=["_future_value"])
        .sort_values("_future_date")
    )
    tolerance = pd.Timedelta(days=tolerance_days)

    for horizon in horizons:
        left = out[[_ENTITY_ID]].copy()
        left["_row"] = out.index
        left["_future_date"] = out[DATE_COLUMN] + pd.Timedelta(days=int(horizon))
        left = left.sort_values("_future_date")  # merge_asof needs sorted keys

        matched = pd.merge_asof(
            left,
            future,
            on="_future_date",
            by=_ENTITY_ID,
            direction="forward",
            tolerance=tolerance,
        ).set_index("_row")["_future_value"]

        name = horizon_target_column(int(horizon))
        out[name] = matched.reindex(out.index)

        coverage = out[name].notna().mean()
        if coverage < 0.5:
            warnings.warn(
                f"Only {coverage:.0%} of rows have a {horizon}-day-ahead target "
                f"(tolerance={tolerance_days} days). Observations are too irregular "
                "for exact calendar horizons; raise tolerance_days or use a "
                "coarser entity key."
            )

    return out.drop(columns=[_ENTITY_ID])


# ============================================================
# PREPARE FORECASTING DATA
# ============================================================


def fit_numeric_imputer(df: pd.DataFrame) -> pd.Series:
    """
    Calculate imputation values using the supplied training data only.
    Horizon target columns are never included.
    """

    feature_columns = [
        column
        for column in df.columns
        if not column.startswith(HORIZON_TARGET_PREFIX)
    ]

    fill_values = df[feature_columns].median().fillna(0)

    for column in NEUTRAL_ZERO_COLUMNS:
        if column in fill_values.index:
            fill_values[column] = 0

    return fill_values


def apply_numeric_imputer(
    df: pd.DataFrame,
    fill_values: pd.Series,
) -> pd.DataFrame:
    """
    Apply previously fitted imputation values without recalculating medians.
    """

    df = df.copy()

    feature_columns = [
        column for column in df.columns
        if not column.startswith(HORIZON_TARGET_PREFIX)
    ]

    aligned_values = fill_values.reindex(feature_columns).fillna(0)

    df[feature_columns] = df[feature_columns].fillna(aligned_values)

    return df


def _impute_numeric(
    df: pd.DataFrame,
    fill_values: Optional[pd.Series] = None,
) -> pd.DataFrame:
    """
    Backward-compatible imputation helper.
    """

    if fill_values is None:
        fill_values = fit_numeric_imputer(df)

    return apply_numeric_imputer(df, fill_values)


def prepare_forecasting_data(
    df: pd.DataFrame,
    entity_columns: Optional[Sequence[str]] = None,
    target_horizons: Optional[Sequence[int]] = None,
    impute: bool = True,
    imputation_values: Optional[pd.Series] = None,
) -> pd.DataFrame:
    """
    Prepare data for machine-learning models (numeric, one-hot encoded).

    Same output contract as before. Optional additions:
    target_horizons : if given (e.g. (7, 15, 30)), entity-aware horizon target
        columns are added BEFORE date/entity columns are encoded away. They
        are left as NaN where no future observation exists; drop those rows
        for the corresponding horizon and exclude all
        'freight_rate_target_*' columns from the features.
    """

    df = create_features(df, entity_columns=entity_columns)

    if target_horizons:
        df = add_horizon_targets(
            df, target_horizons, entity_columns=entity_columns
        )

    if DATE_COLUMN in df.columns:
        df = df.drop(columns=[DATE_COLUMN])

    categorical_columns = [c for c in CATEGORICAL_COLUMNS if c in df.columns]
    if categorical_columns:
        df = pd.get_dummies(df, columns=categorical_columns, drop_first=False)

    boolean_columns = df.select_dtypes(include=["bool"]).columns
    if len(boolean_columns) > 0:
        df[boolean_columns] = df[boolean_columns].astype(int)

    df = df.apply(pd.to_numeric, errors="coerce")
    df = df.replace([np.inf, -np.inf], np.nan)

    if not impute:
        return df

    return _impute_numeric(df, imputation_values)

# ============================================================
# FEATURE COLUMNS
# ============================================================

def get_feature_columns(
    df: pd.DataFrame, target_columns: Optional[Sequence[str]] = None
) -> List[str]:
    """
    Get feature columns excluding targets. Horizon target columns
    ('freight_rate_target_*') are always excluded as a leakage safeguard.
    """

    target_columns = set(target_columns or [])

    return [
        column
        for column in df.columns
        if column not in target_columns
        and not column.startswith(HORIZON_TARGET_PREFIX)
    ]


# ============================================================
# ALIGN FEATURES
# ============================================================

def align_features(X: pd.DataFrame, expected_columns: Sequence[str]) -> pd.DataFrame:
    """
    Align prediction data with training features: missing columns are added
    as 0 (e.g. absent one-hot categories), extra columns are dropped, and
    column order matches training.
    """

    return X.reindex(columns=list(expected_columns), fill_value=0)