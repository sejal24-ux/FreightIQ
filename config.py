# ============================================================
# SIH26006 - Intelligent Freight Forecasting & Optimization
# Configuration File
# ============================================================

from pathlib import Path


# ------------------------------------------------------------
# PROJECT PATHS
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "models"

DATA_FILE = DATA_DIR / "freight_data.csv"
MODEL_FILE = MODEL_DIR / "freight_model.pkl"


# ------------------------------------------------------------
# DATA / MODEL SETTINGS
# ------------------------------------------------------------

TARGET_COLUMN = "freight_rate_usd_per_mt"

FORECAST_HORIZONS = [7, 15, 30]


# ------------------------------------------------------------
# VESSEL INFORMATION
# ------------------------------------------------------------

VESSEL_TYPES = {
    "Handysize": {
        "capacity_mt": 40000,
        "speed_knots": 13,
        "base_charter_cost": 18000
    },

    "Supramax": {
        "capacity_mt": 60000,
        "speed_knots": 13,
        "base_charter_cost": 22000
    },

    "Panamax": {
        "capacity_mt": 80000,
        "speed_knots": 14,
        "base_charter_cost": 28000
    },

    "Capesize": {
        "capacity_mt": 150000,
        "speed_knots": 14,
        "base_charter_cost": 38000
    }
}


# ------------------------------------------------------------
# EAST COAST INDIA PORTS
# ------------------------------------------------------------

PORTS = {
    "Paradip": {
        "max_vessel": "Capesize",
        "handling_cost": 2.5,
        "base_congestion": 0.30
    },

    "Visakhapatnam": {
        "max_vessel": "Capesize",
        "handling_cost": 2.8,
        "base_congestion": 0.35
    },

    "Chennai": {
        "max_vessel": "Panamax",
        "handling_cost": 3.2,
        "base_congestion": 0.45
    },

    "Kamarajar": {
        "max_vessel": "Capesize",
        "handling_cost": 3.0,
        "base_congestion": 0.40
    }
}


# ------------------------------------------------------------
# ORIGIN PORTS
# ------------------------------------------------------------

ORIGIN_PORTS = [
    "Newcastle",
    "Port Hedland",
    "Tanjung Bara",
    "Richards Bay"
]


# ------------------------------------------------------------
# CARGO TYPES
# ------------------------------------------------------------

CARGO_TYPES = [
    "Coal",
    "Iron Ore",
    "Grain"
]


# ------------------------------------------------------------
# RISK WEIGHTS
# ------------------------------------------------------------

RISK_WEIGHTS = {
    "freight_volatility": 0.30,
    "port_congestion": 0.25,
    "weather_risk": 0.20,
    "vessel_availability": 0.15,
    "fuel_price_risk": 0.10
}


# ------------------------------------------------------------
# DECISION THRESHOLDS
# ------------------------------------------------------------

# If forecast rate increases by more than this percentage,
# system recommends booking the vessel earlier.

BOOK_NOW_THRESHOLD = 0.05

# If forecast rate decreases by more than this percentage,
# system may recommend waiting.

WAIT_THRESHOLD = -0.05


# ------------------------------------------------------------
# MODEL SETTINGS
# ------------------------------------------------------------

RANDOM_STATE = 42

N_ESTIMATORS = 300

TEST_SIZE = 0.20


# ------------------------------------------------------------
# DEFAULT VALUES FOR DASHBOARD
# ------------------------------------------------------------

DEFAULT_CARGO_QUANTITY = 75000

DEFAULT_FUEL_PRICE = 650

DEFAULT_CONGESTION = 0.35

DEFAULT_WEATHER_RISK = 0.20

DEFAULT_VESSEL_AVAILABILITY = 0.80


# ------------------------------------------------------------
# HELPER FUNCTION
# ------------------------------------------------------------

def ensure_directories():
    """
    Create required project directories if they do not exist.
    """

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    ensure_directories()

    print("Configuration loaded successfully.")
    print(f"Project directory: {BASE_DIR}")
    print(f"Data directory: {DATA_DIR}")
    print(f"Model directory: {MODEL_DIR}")