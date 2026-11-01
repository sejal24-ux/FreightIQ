FreightIQ — Intelligent Freight Forecasting & Vessel Charter Optimization
SIH26006
Problem Statement: Development of an Intelligent Freight Forecasting Model for Optimized Vessel Chartering and Bulk Cargo Procurement from overseas to East Coast of India.

Overview
FreightIQ is an intelligent decision-support dashboard for bulk cargo logistics. It combines freight-rate forecasting, vessel selection, charter timing, port optimization, cost estimation, and risk analysis into one integrated system.

The system is designed to help logistics managers decide:

What freight rate can be expected in the next 7, 15, and 30 days?

Should a vessel be chartered now or should the company wait?

Which vessel type is economically suitable?

Which East Coast Indian port is the best option?

What is the estimated total logistics cost?

What operational risks should be considered?

What mitigation actions are recommended?

Key Features
1. Freight Rate Forecasting
Machine-learning based freight-rate prediction.

Forecast horizons:

7 days

15 days

30 days

Uses historical freight, demand, fuel, congestion, weather, route, cargo and vessel-related features.

Random Forest regression is used for forecasting.

2. Vessel Optimization
Supports four major dry-bulk vessel classes:

Handysize

Supramax

Panamax

Capesize

The optimizer considers vessel capacity, number of voyages, charter cost, fuel cost and port constraints.

3. Charter Timing Optimization
The system compares the economics of:

Booking now

Waiting for the 7-day forecast

Waiting for the 15-day forecast

Waiting for the 30-day forecast

Waiting cost is also considered so that a lower future freight rate is not automatically treated as the best decision.

4. Port Optimization
The system evaluates:

Paradip

Visakhapatnam

Chennai

Kamarajar

Port selection considers route distance, port handling cost, congestion and vessel compatibility.

5. Total Cost Optimization
The estimated logistics cost includes:

Freight cost

Vessel charter cost

Fuel cost

Port handling cost

Congestion penalty

Weather-risk penalty

The system compares feasible alternatives and recommends the lower-cost option.

6. Risk Analysis
The risk engine evaluates:

Freight-rate volatility

Port congestion

Weather risk

Vessel availability

Fuel-price conditions

Risk levels:

LOW

MEDIUM

HIGH

CRITICAL

The system also generates mitigation actions based on the detected risk factors.

7. Interactive Dashboard
A Streamlit dashboard allows users to enter:

Origin port

Destination port

Cargo type

Cargo quantity

Vessel preference

Fuel price

Port congestion

Weather risk

Vessel availability

The dashboard then provides forecasts, recommendations, cost comparisons and risk analysis.

System Architecture
                    ┌──────────────────────┐
                    │   User / Logistics   │
                    │      Manager         │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │  Streamlit Dashboard │
                    └──────────┬───────────┘
                               │
             ┌─────────────────┼─────────────────┐
             ▼                 ▼                 ▼
   ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
   │ Freight Forecast│ │ Optimization    │ │ Risk Engine     │
   │ ML Model        │ │ Engine          │ │                 │
   └────────┬────────┘ └────────┬────────┘ └────────┬────────┘
            │                   │                   │
            ▼                   ▼                   ▼
   ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
   │ Historical /    │ │ Vessel + Port   │ │ Risk Factors +  │
   │ Synthetic Data  │ │ Cost Models     │ │ Mitigation      │
   └─────────────────┘ └─────────────────┘ └─────────────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Integrated Decision  │
                    │ Recommendation       │
                    └──────────────────────┘
Project Structure
PS26006/
│
├── data/
│   └── freight_data.csv
│
├── models/
│   └── forecasting_model.py
│
├── optimization/
│   └── optimizer.py
│
├── risk/
│   └── risk_engine.py
│
├── utils/
│   └── preprocessing.py
│
├── dashboard/
│   └── app.py
│
├── config.py
├── generate_data.py
├── train_model.py
├── requirements.txt
└── README.md
Technology Stack
Component	Technology
Programming Language	Python
Machine Learning	Scikit-learn
Forecasting Model	Random Forest Regressor
Data Processing	Pandas, NumPy
Visualization	Plotly
Dashboard	Streamlit
Development	VS Code
Data Storage	CSV
Dataset
The current project includes a synthetic/demo freight dataset containing approximately 1800 records.

Important attributes include:

Date

Origin country

Origin port

Destination port

Cargo type

Cargo quantity

Freight rate

Fuel price

Vessel type

Vessel capacity

Vessel availability

Port congestion index

Weather risk index

Demand index

Voyage distance

Expected transit days

Season

The synthetic dataset is intended for demonstration and development. In production, it can be replaced with historical freight-market, vessel, port and fuel datasets.

Machine Learning Pipeline
Raw Data
   ↓
Data Cleaning
   ↓
Feature Engineering
   ↓
Time-Series Features
   ↓
Categorical Encoding
   ↓
Chronological Train/Test Split
   ↓
Random Forest Regression
   ↓
7 / 15 / 30 Day Forecasts
The feature engineering pipeline includes lag features, moving averages, volatility, momentum, demand trends, fuel trends, congestion trends and risk-related indicators.

A chronological split is used instead of randomly mixing historical observations, reducing time-series data leakage during model evaluation.

Optimization Logic
For each feasible vessel and port combination, FreightIQ estimates:

Total Cost =
    Freight Cost
  + Charter Cost
  + Fuel Cost
  + Port Handling Cost
  + Congestion Penalty
  + Weather Penalty
The optimizer selects the feasible combination with the lowest estimated total cost.

Vessel feasibility is constrained by:

Cargo quantity

Vessel capacity

Destination port infrastructure

Vessel availability

Risk Scoring
The risk engine combines multiple weighted factors:

Freight volatility       30%
Port congestion          25%
Weather risk             20%
Vessel availability      15%
Fuel conditions          10%
The resulting score is converted into a risk category:

0–29    → LOW
30–54   → MEDIUM
55–79   → HIGH
80–100  → CRITICAL
Installation
1. Clone or open the project
cd PS26006
2. Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate
3. Install dependencies
pip install -r requirements.txt
4. Generate demo data if required
python3 generate_data.py
5. Train the forecasting models
python3 train_model.py
6. Launch the dashboard
streamlit run dashboard/app.py
The dashboard will open in the browser.

Example Decision Flow
A logistics manager can enter:

Origin Port       : Newcastle
Destination Port  : Paradip
Cargo             : Coal
Cargo Quantity    : 60,000 MT
Fuel Price        : User Input
Congestion        : User Input
Weather Risk      : User Input
Vessel Availability: User Input
FreightIQ then produces:

7-Day Forecast
15-Day Forecast
30-Day Forecast
        ↓
Charter Timing Recommendation
        ↓
Vessel Recommendation
        ↓
Destination Port Recommendation
        ↓
Total Cost Comparison
        ↓
Risk Level + Mitigation Actions
Model Evaluation
The current Random Forest forecasting model has been evaluated using a chronological hold-out approach.

Indicative evaluation results from the current demo dataset:

Forecast Horizon	MAE	RMSE	R²
7 Days	~3.22	~4.05	~0.22
15 Days	~3.22	~4.13	~0.19
30 Days	~3.28	~4.12	~0.21
These values are based on the synthetic/demo dataset and should not be interpreted as real-world market accuracy.

Why FreightIQ?
Traditional freight forecasting tools may provide a predicted rate, but a logistics manager also needs to know what action to take.

FreightIQ integrates:

Forecast → Risk → Vessel → Port → Cost → Charter Timing → Recommendation

This converts freight-rate prediction into an operational decision-support system.

Future Scope
The system can be extended with:

Live Baltic freight indices

AIS-based vessel tracking

Real-time port congestion data

Weather APIs

Live bunker/fuel prices

Historical charter-party data

Advanced forecasting models such as XGBoost, LSTM and Temporal Fusion Transformer

Probabilistic forecasting with confidence intervals

Real-time alerts

Cloud deployment

User authentication and role-based access

Integration with procurement and ERP systems

Limitations
Current demonstration uses synthetic freight data.

Forecast quality depends strongly on the quality and quantity of historical market data.

Cost parameters are configurable assumptions for demonstration.

Real-world chartering also depends on commercial terms, laycan, demurrage, draft restrictions and contractual conditions that are outside the current prototype.

Project Status
Development Status: Completed Prototype

The current prototype demonstrates an end-to-end intelligent freight decision-support workflow covering forecasting, vessel selection, port optimization, charter timing, cost optimization and risk analysis.

Team
Smart India Hackathon 2026 — SIH26006

Project: FreightIQ

