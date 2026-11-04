
# ============================================================
# SIH26006 - Freight Forecasting Model
# Random Forest based forecasting engine
# ============================================================

import os
import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)

from config import (
    DATA_FILE,
    MODEL_FILE,
    FORECAST_HORIZONS,
    RANDOM_STATE,
    N_ESTIMATORS,
)

from utils.preprocessing import (
    load_data,
    clean_data,
    prepare_forecasting_data,
    fit_numeric_imputer,
    apply_numeric_imputer,
)


# ------------------------------------------------------------
# CREATE CALENDAR-BASED HORIZON TARGETS
# ------------------------------------------------------------

def create_horizon_targets(df):
    """
    Create future freight-rate targets for 7, 15 and 30 days.

    Matches the exact future calendar date within the same
    origin, destination, cargo and vessel combination.
    """

    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])

    entity_columns = [
        "origin_port",
        "destination_port",
        "cargo_type",
        "vessel_type",
    ]

    required = entity_columns + [
        "date",
        "freight_rate_usd_per_mt",
    ]

    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df = df.sort_values(
        entity_columns + ["date"]
    ).reset_index(drop=True)

    if df.duplicated(entity_columns + ["date"]).any():
        raise ValueError(
            "Duplicate dates found for an entity. "
            "Resolve duplicates before training."
        )

    df["_row_id"] = np.arange(len(df))

    targets = df[
        entity_columns + ["date", "freight_rate_usd_per_mt"]
    ].copy()

    result = df.copy()

    for horizon in FORECAST_HORIZONS:

        future = targets.copy()

        future["date"] = (
            future["date"] - pd.to_timedelta(horizon, unit="D")
        )

        future = future.rename(
            columns={
                "freight_rate_usd_per_mt": f"target_{horizon}d"
            }
        )

        result = result.merge(
            future[
                entity_columns + ["date", f"target_{horizon}d"]
            ],
            on=entity_columns + ["date"],
            how="left",
            validate="one_to_one",
        )

    result = result.sort_values("_row_id").reset_index(drop=True)
    result = result.drop(columns=["_row_id"])

    return result


# ------------------------------------------------------------
# TRAIN A SINGLE RANDOM FOREST MODEL
# ------------------------------------------------------------

def train_single_model(X, y):
    """Train a Random Forest regression model."""

    if len(X) == 0 or len(y) == 0:
        raise ValueError("Training data is empty.")

    if len(X) != len(y):
        raise ValueError(
            "Feature and target row counts do not match."
        )

    model = RandomForestRegressor(
        n_estimators=N_ESTIMATORS,
        random_state=RANDOM_STATE,
        max_depth=18,
        min_samples_split=5,
        min_samples_leaf=2,
        n_jobs=-1,
    )

    model.fit(X, y)

    return model


# ------------------------------------------------------------
# TRAIN FORECASTING MODELS
# ------------------------------------------------------------

def train_forecasting_models(df):
    """
    Train separate models for each forecast horizon.

    Uses chronological splitting and fits imputation values
    exclusively on each horizon's training data.
    """

    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])

    entity_columns = [
        "origin_port",
        "destination_port",
        "cargo_type",
        "vessel_type",
    ]

    df = df.sort_values(
        entity_columns + ["date"]
    ).reset_index(drop=True)

    # Generate calendar-based targets.
    targeted_df = create_horizon_targets(df)

    # Generate features without imputing the full dataset.
    X_all = prepare_forecasting_data(
        df,
        impute=False,
    )

    if len(X_all) != len(targeted_df):
        raise ValueError(
            "Feature and target row counts differ. "
            "Check preprocessing row alignment."
        )

    X_all = X_all.reset_index(drop=True)

    # Chronological train/test split.
    unique_dates = np.array(sorted(df["date"].unique()))

    if len(unique_dates) < 10:
        raise ValueError(
            "Not enough distinct dates for chronological evaluation."
        )

    split_index = int(len(unique_dates) * 0.80)

    split_index = min(
        max(split_index, 1),
        len(unique_dates) - 1,
    )

    test_start_date = pd.Timestamp(unique_dates[split_index])

    print("\nChronological train/test split:")
    print(f"Total records : {len(df)}")
    print(f"Unique dates  : {len(unique_dates)}")
    print(f"Test starts   : {test_start_date.date()}")

    models = {}
    imputation_values = {}

    feature_columns = X_all.columns.tolist()

    for horizon in FORECAST_HORIZONS:

        target_column = f"target_{horizon}d"

        y = (
            targeted_df[target_column]
            - df["freight_rate_usd_per_mt"]
        )

        # Exclude training targets reaching the test period.
        training_cutoff = (
            test_start_date - pd.Timedelta(days=horizon)
        )

        train_mask = (
            (df["date"] < training_cutoff)
            & y.notna()
        )

        test_mask = (
            (df["date"] >= test_start_date)
            & y.notna()
        )

        X_train_raw = X_all.loc[train_mask].copy()
        y_train = y.loc[train_mask].copy()

        X_test_raw = X_all.loc[test_mask].copy()
        y_test = y.loc[test_mask].copy()

        if X_train_raw.empty or X_test_raw.empty:
            raise ValueError(
                f"Insufficient data for the {horizon}-day horizon. "
                f"Training samples: {len(X_train_raw)}, "
                f"testing samples: {len(X_test_raw)}."
            )

        # Fit imputer only on training data.
        fill_values = fit_numeric_imputer(X_train_raw)

        # Apply the same imputer to training and testing data.
        X_train = apply_numeric_imputer(
            X_train_raw,
            fill_values,
        )

        X_test = apply_numeric_imputer(
            X_test_raw,
            fill_values,
        )

        # Store horizon-specific imputation values.
        imputation_values[horizon] = fill_values

        print(f"\nTraining {horizon}-day forecasting model...")
        print(f"Training cutoff: {training_cutoff.date()}")
        print(f"Test start     : {test_start_date.date()}")
        print(f"Train samples  : {len(X_train)}")
        print(f"Test samples   : {len(X_test)}")

        model = train_single_model(X_train, y_train)

        predictions = model.predict(X_test)

        mae = mean_absolute_error(y_test, predictions)
        rmse = np.sqrt(mean_squared_error(y_test, predictions))
        r2 = r2_score(y_test, predictions)

        print(f"MAE  : {mae:.2f}")
        print(f"RMSE : {rmse:.2f}")
        print(f"R2   : {r2:.3f}")

        models[horizon] = model

        # Display top 15 feature importances.
        print(f"\nTop 15 features for {horizon}-day forecast:")

        importance = sorted(
            zip(feature_columns, model.feature_importances_),
            key=lambda item: item[1],
            reverse=True,
        )

        for feature, score in importance[:15]:
            print(f"{feature}: {score:.4f}")

    return models, feature_columns, imputation_values


# ------------------------------------------------------------
# SAVE MODELS
# ------------------------------------------------------------

def save_models(models, feature_columns, imputation_values):
    """Save trained models, feature metadata and fitted imputers."""

    model_directory = os.path.dirname(str(MODEL_FILE))

    if model_directory:
        os.makedirs(model_directory, exist_ok=True)

    model_bundle = {
        "models": models,
        "feature_columns": feature_columns,
        "horizons": FORECAST_HORIZONS,
        "imputation_values": imputation_values,
    }

    joblib.dump(model_bundle, MODEL_FILE)

    print(f"\nModels saved successfully at:\n{MODEL_FILE}")


# ------------------------------------------------------------
# LOAD SAVED MODELS
# ------------------------------------------------------------

def load_models():
    """Load trained forecasting models."""

    if not os.path.exists(MODEL_FILE):
        raise FileNotFoundError(
            "Trained model not found. Run train_model.py first."
        )

    return joblib.load(MODEL_FILE)


# ------------------------------------------------------------
# PREPARE HISTORICAL INPUT FOR PREDICTION
# ------------------------------------------------------------

def prepare_prediction_input(
    df,
    origin_port=None,
    destination_port=None,
    cargo_type=None,
    vessel_type=None,
):
    """
    Return the selected entity's complete historical data.

    Keeping the history allows preprocessing to calculate lag
    and rolling features correctly before selecting the latest row.
    """

    filtered = df.copy()
    filtered["date"] = pd.to_datetime(filtered["date"])

    filters = {
        "origin_port": origin_port,
        "destination_port": destination_port,
        "cargo_type": cargo_type,
        "vessel_type": vessel_type,
    }

    for column, value in filters.items():
        if value is not None:
            filtered = filtered[filtered[column] == value]

    if filtered.empty:
        raise ValueError(
            "No historical data found for the selected combination."
        )

    return filtered.sort_values("date").reset_index(drop=True)


# ------------------------------------------------------------
# GET CURRENT FREIGHT RATE
# ------------------------------------------------------------

def get_current_rate(
    df,
    origin_port=None,
    destination_port=None,
    cargo_type=None,
    vessel_type=None,
):
    """Get the latest observed rate for the selected entity."""

    filtered = df.copy()
    filtered["date"] = pd.to_datetime(filtered["date"])

    filters = {
        "origin_port": origin_port,
        "destination_port": destination_port,
        "cargo_type": cargo_type,
        "vessel_type": vessel_type,
    }

    for column, value in filters.items():
        if value is not None:
            filtered = filtered[filtered[column] == value]

    if filtered.empty:
        raise ValueError(
            "No freight-rate history found for the selected entity."
        )

    latest_date = filtered["date"].max()

    latest = filtered.loc[filtered["date"] == latest_date]

    return float(latest["freight_rate_usd_per_mt"].mean())


# ------------------------------------------------------------
# PREDICT FREIGHT RATE
# ------------------------------------------------------------

def predict_forecast(
    df,
    model_bundle,
    origin_port=None,
    destination_port=None,
    cargo_type=None,
    vessel_type=None,
):
    """
    Generate current freight rate and 7-, 15- and 30-day forecasts.
    """

    history = prepare_prediction_input(
        df,
        origin_port=origin_port,
        destination_port=destination_port,
        cargo_type=cargo_type,
        vessel_type=vessel_type,
    )

    # Generate historical features without fitting a new imputer.
    X_history = prepare_forecasting_data(
        history,
        impute=False,
    )

    if X_history.empty:
        raise ValueError("Could not generate prediction features.")

    # Select the most recent feature row.
    X_latest_raw = X_history.tail(1).copy()

    feature_columns = model_bundle["feature_columns"]

    imputation_values = model_bundle.get("imputation_values")

    if imputation_values is None:
        raise ValueError(
            "This model bundle does not contain fitted imputation "
            "values. Please retrain the forecasting models."
        )

    current_rate = get_current_rate(
        df,
        origin_port=origin_port,
        destination_port=destination_port,
        cargo_type=cargo_type,
        vessel_type=vessel_type,
    )

    forecasts = {}

    for horizon, model in model_bundle["models"].items():

        fill_values = imputation_values[int(horizon)]

        # Reuse the imputer saved during model training.
        X_latest = apply_numeric_imputer(
            X_latest_raw,
            fill_values,
        )

        X_latest = X_latest.reindex(
            columns=feature_columns,
            fill_value=0,
        )

        predicted_change = model.predict(X_latest)[0]

        predicted_rate = current_rate + predicted_change

        forecasts[int(horizon)] = round(
            float(predicted_rate),
            2,
        )

    return {
        "current_rate": round(float(current_rate), 2),
        "forecast_7d": forecasts.get(7, round(current_rate, 2)),
        "forecast_15d": forecasts.get(15, round(current_rate, 2)),
        "forecast_30d": forecasts.get(30, round(current_rate, 2)),
    }


# ------------------------------------------------------------
# MAIN TRAINING FUNCTION
# ------------------------------------------------------------

def train_model():
    """Execute the complete model training pipeline."""

    print("=" * 60)
    print("SIH26006 FREIGHT FORECASTING MODEL")
    print("=" * 60)

    print("\nLoading dataset...")

    df = load_data(DATA_FILE)

    print(f"Dataset loaded: {len(df)} records")

    print("\nCleaning dataset...")

    df = clean_data(df)

    print("\nTraining forecasting models...")

    models, feature_columns, imputation_values = (
        train_forecasting_models(df)
    )

    save_models(
        models,
        feature_columns,
        imputation_values,
    )

    print("\n" + "=" * 60)
    print("TRAINING COMPLETED SUCCESSFULLY")
    print("=" * 60)


# ------------------------------------------------------------
# RUN DIRECTLY
# ------------------------------------------------------------

if __name__ == "__main__":
    train_model()
