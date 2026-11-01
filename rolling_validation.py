import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

from config import DATA_FILE, FORECAST_HORIZONS
from utils.preprocessing import (
    load_data,
    clean_data,
    prepare_forecasting_data,
)
from models.forecasting_model import create_horizon_targets, train_single_model


ENTITY_COLUMNS = [
    "origin_port",
    "destination_port",
    "cargo_type",
    "vessel_type",
]

TARGET_COLUMN = "freight_rate_usd_per_mt"


def evaluate(actual, predicted):
    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    return mae, rmse


df = clean_data(load_data(DATA_FILE))
df["date"] = pd.to_datetime(df["date"])

df = df.sort_values(
    ENTITY_COLUMNS + ["date"]
).reset_index(drop=True)

targeted = create_horizon_targets(df).reset_index(drop=True)
X = prepare_forecasting_data(df).reset_index(drop=True)

if len(df) != len(targeted) or len(df) != len(X):
    raise ValueError("Row alignment mismatch between data, targets and features.")

dates = np.array(sorted(df["date"].unique()))
n_dates = len(dates)

# Three expanding-window evaluation periods.
test_blocks = [
    (0.60, 0.70),
    (0.70, 0.80),
    (0.80, 0.90),
]

current_rate = df[TARGET_COLUMN].reset_index(drop=True)

results = []

for horizon in FORECAST_HORIZONS:
    target = targeted[f"target_{horizon}d"].reset_index(drop=True)

    for fold, (train_fraction, test_fraction) in enumerate(test_blocks, start=1):
        train_boundary = pd.Timestamp(dates[int(n_dates * train_fraction)])
        test_start = pd.Timestamp(dates[int(n_dates * test_fraction)])

        # Ensure training targets do not reach the validation period.
        cutoff = test_start - pd.Timedelta(days=horizon)

        train_mask = (df["date"] < cutoff) & target.notna()
        test_mask = (
            (df["date"] >= train_boundary)
            & (df["date"] < test_start)
            & target.notna()
        )

        if train_mask.sum() == 0 or test_mask.sum() == 0:
            print(f"Skipping horizon={horizon}, fold={fold}: insufficient data")
            continue

        X_train = X.loc[train_mask]
        y_train_change = (
            target.loc[train_mask] - current_rate.loc[train_mask]
        )

        X_test = X.loc[test_mask]
        actual = target.loc[test_mask].to_numpy()
        baseline = current_rate.loc[test_mask].to_numpy()

        model = train_single_model(X_train, y_train_change)

        predicted_change = model.predict(X_test)
        predicted = baseline + predicted_change

        model_mae, model_rmse = evaluate(actual, predicted)
        baseline_mae, baseline_rmse = evaluate(actual, baseline)

        results.append({
            "horizon_days": horizon,
            "fold": fold,
            "train_cutoff": cutoff.date(),
            "test_start": train_boundary.date(),
            "test_end": (test_start - pd.Timedelta(days=1)).date(),
            "test_rows": len(actual),
            "change_model_mae": model_mae,
            "persistence_mae": baseline_mae,
            "mae_improvement_pct": (
                (baseline_mae - model_mae) / baseline_mae * 100
                if baseline_mae else 0
            ),
            "change_model_rmse": model_rmse,
            "persistence_rmse": baseline_rmse,
        })

        print(
            f"Horizon={horizon}d | Fold={fold} | "
            f"Change MAE={model_mae:.3f} | "
            f"Persistence MAE={baseline_mae:.3f}"
        )

if not results:
    raise RuntimeError("No validation results were produced.")

result_df = pd.DataFrame(results)

print("\n========== FOLD RESULTS ==========")
print(result_df.to_string(index=False))

summary = result_df.groupby("horizon_days").agg(
    folds=("fold", "count"),
    mean_change_mae=("change_model_mae", "mean"),
    mean_persistence_mae=("persistence_mae", "mean"),
    mean_improvement_pct=("mae_improvement_pct", "mean"),
    mean_change_rmse=("change_model_rmse", "mean"),
    mean_persistence_rmse=("persistence_rmse", "mean"),
)

print("\n========== ROLLING VALIDATION SUMMARY ==========")
print(summary.round(3).to_string())

result_df.to_csv("rolling_validation_results.csv", index=False)
summary.to_csv("rolling_validation_summary.csv")

print("\nSaved results to:")
print("rolling_validation_results.csv")
print("rolling_validation_summary.csv")