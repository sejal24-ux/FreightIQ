import os
import sys

# ============================================================
# PROJECT ROOT
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


# ============================================================
# IMPORTS
# ============================================================

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from models.forecasting_model import (
    load_models,
    predict_forecast
)

from optimization.optimizer import (
    run_optimization,
    optimize_destination_port
)

from risk.risk_engine import analyze_risk

from utils.preprocessing import load_data
from config import PORTS


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="FreightIQ",
    page_icon="🚢",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown(
    """
    <style>

    .block-container {
        max-width: 1400px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    .main-title {
        font-size: 44px;
        font-weight: 800;
        margin-bottom: 5px;
    }

    .subtitle {
        color: #8b93a1;
        font-size: 16px;
        margin-bottom: 30px;
    }

    .recommendation-card {
        background: #eef5ff;
        padding: 20px;
        border-radius: 12px;
        border-left: 5px solid #1769aa;
        min-height: 110px;
    }

    .recommendation-label {
        color: #6b7280;
        font-size: 13px;
        margin-bottom: 8px;
    }

    .recommendation-value {
        color: #111827;
        font-size: 21px;
        font-weight: 750;
    }

    .risk-low {
        background: #ecfdf3;
        color: #15803d;
        padding: 12px;
        border-radius: 10px;
        text-align: center;
        font-weight: 700;
    }

    .risk-medium {
        background: #fff7ed;
        color: #c2410c;
        padding: 12px;
        border-radius: 10px;
        text-align: center;
        font-weight: 700;
    }

    .risk-high {
        background: #fef2f2;
        color: #b91c1c;
        padding: 12px;
        border-radius: 10px;
        text-align: center;
        font-weight: 700;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# HEADER
# ============================================================

st.markdown(
    '<div class="main-title">🚢 FreightIQ</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Intelligent Freight Forecasting • Vessel Chartering • '
    'Cost Optimization • Risk Management'
    '</div>',
    unsafe_allow_html=True
)


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.header("⚓ Voyage Configuration")


origin_port = st.sidebar.selectbox(
    "Origin Port",
    [
        "Newcastle",
        "Port Hedland",
        "Tanjung Bara",
        "Richards Bay"
    ]
)


destination_port = st.sidebar.selectbox(
    "Destination Port",
    [
        "Paradip",
        "Visakhapatnam",
        "Chennai",
        "Kamarajar"
    ]
)


cargo_type = st.sidebar.selectbox(
    "Cargo Type",
    [
        "Coal",
        "Iron Ore",
        "Grain"
    ]
)


cargo_quantity = st.sidebar.number_input(
    "Cargo Quantity (MT)",
    min_value=1000,
    max_value=200000,
    value=60000,
    step=5000
)


vessel_type = st.sidebar.selectbox(
    "Vessel Type",
    [
        "Auto Optimize",
        "Handysize",
        "Supramax",
        "Panamax",
        "Capesize"
    ]
)


fuel_price = st.sidebar.number_input(
    "Fuel Price (USD/tonne)",
    min_value=300.0,
    max_value=1200.0,
    value=650.0,
    step=10.0
)


congestion = st.sidebar.slider(
    "Port Congestion Index",
    min_value=0.0,
    max_value=1.0,
    value=0.35,
    step=0.05
)


weather = st.sidebar.slider(
    "Weather Risk Index",
    min_value=0.0,
    max_value=1.0,
    value=0.20,
    step=0.05
)


availability = st.sidebar.slider(
    "Vessel Availability",
    min_value=0.0,
    max_value=1.0,
    value=0.80,
    step=0.05
)


analyze = st.sidebar.button(
    "🔍 Analyze Voyage",
    use_container_width=True
)


# ============================================================
# INTRO SCREEN
# ============================================================

if not analyze:

    st.info(
        "Configure voyage parameters from the sidebar and click "
        "**Analyze Voyage**."
    )

    st.markdown("## 🎯 Decision Support Platform")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### 📈 Forecast")
        st.write(
            "Predict freight rates for 7, 15 and 30 day horizons."
        )

    with col2:
        st.markdown("### 🚢 Optimize")
        st.write(
            "Identify the most suitable vessel and charter timing."
        )

    with col3:
        st.markdown("### ⚠️ Manage Risk")
        st.write(
            "Evaluate freight, fuel, congestion, weather and "
            "vessel availability risks."
        )

    st.stop()


# ============================================================
# MAIN ANALYSIS
# ============================================================

try:

    with st.spinner(
        "Running forecasting, optimization and risk models..."
    ):

        # ----------------------------------------------------
        # LOAD DATA
        # ----------------------------------------------------

        df = load_data()


        # ----------------------------------------------------
        # LOAD TRAINED MODEL
        # ----------------------------------------------------

        model_bundle = load_models()


        # ----------------------------------------------------
        # FREIGHT FORECAST
        # ----------------------------------------------------

        forecast = predict_forecast(
            df=df,
            model_bundle=model_bundle,
            origin_port=origin_port,
            destination_port=destination_port,
            cargo_type=cargo_type,
            vessel_type=(
                None
                if vessel_type == "Auto Optimize"
                else vessel_type
            )
        )


        current_rate = float(
            forecast["current_rate"]
        )

        forecast_7d = float(
            forecast["forecast_7d"]
        )

        forecast_15d = float(
            forecast["forecast_15d"]
        )

        forecast_30d = float(
            forecast["forecast_30d"]
        )


        # ----------------------------------------------------
        # OPTIMIZATION
        # ----------------------------------------------------

        # Get distance for selected route
        route_data = df[
            (df["origin_port"] == origin_port) &
            (df["destination_port"] == destination_port)
        ]

        if route_data.empty:

            distance_km = float(
                df["voyage_distance_km"].mean()
            )

        else:

            distance_km = float(
                route_data["voyage_distance_km"].mean()
            )


        # ----------------------------------------------------
        # PORT OPTIMIZATION FIRST
        # ----------------------------------------------------

        port_options = [
            "Paradip",
            "Visakhapatnam",
            "Chennai",
            "Kamarajar"
        ]

        port_distance_map = {}
        for port_name in port_options:
            port_route = df[
                (df["origin_port"] == origin_port) &
                (df["destination_port"] == port_name)
            ]

            if not port_route.empty:
                port_distance_map[port_name] = float(
                    port_route["voyage_distance_km"].mean()
                )
            else:
                port_distance_map[port_name] = distance_km

        # Blend the user's live congestion input with the
        # port baseline defined in config.py. This makes the
        # port comparison genuinely port-specific.
        port_congestion_map = {}
        for port_name in port_options:
            base_congestion = float(
                PORTS.get(port_name, {}).get(
                    "base_congestion", congestion
                )
            )
            port_congestion_map[port_name] = round(
                (base_congestion + congestion) / 2,
                3
            )

        recommended_port_result, port_table = (
            optimize_destination_port(
                cargo_quantity=cargo_quantity,
                freight_rate=current_rate,
                origin_port=origin_port,
                port_options=port_options,
                distance_map=port_distance_map,
                fuel_price=fuel_price,
                congestion=port_congestion_map,
                weather_risk=weather
            )
        )

        if recommended_port_result is not None:
            recommended_port = recommended_port_result[
                "destination_port"
            ]
        else:
            recommended_port = destination_port

        # ----------------------------------------------------
        # FINAL OPTIMIZATION FOR THE RECOMMENDED PORT
        # ----------------------------------------------------

        final_distance_km = float(
            port_distance_map.get(
                recommended_port,
                distance_km
            )
        )

        final_congestion = port_congestion_map.get(
            recommended_port,
            congestion
        )

        optimization_result = run_optimization(
            cargo_quantity=cargo_quantity,
            current_rate=current_rate,
            forecasts={
                "7d": forecast_7d,
                "15d": forecast_15d,
                "30d": forecast_30d
            },
            destination_port=recommended_port,
            distance_km=final_distance_km,
            fuel_price=fuel_price,
            congestion=final_congestion,
            weather_risk=weather,
            selected_vessel_type=(
                None
                if vessel_type == "Auto Optimize"
                else vessel_type
            )
        )

        # ----------------------------------------------------
        # CONVERT OPTIMIZATION RESULT
        # ----------------------------------------------------

        if optimization_result["vessel"] is not None:

            recommended_vessel = (
                optimization_result["vessel"]
            )

            if hasattr(
                recommended_vessel,
                "get"
            ):

                recommended_vessel_name = (
                    recommended_vessel.get(
                        "vessel_type",
                        recommended_vessel.get(
                            "vessel",
                            "Unknown"
                        )
                    )
                )

            else:

                recommended_vessel_name = str(
                    recommended_vessel
                )

        else:

            recommended_vessel_name = (
                "No feasible vessel"
            )


        # Keep the complete vessel comparison table for the dashboard.
        vessel_table = optimization_result.get(
            "vessel_table",
            pd.DataFrame()
        )

        optimization = {
            "recommended_vessel":
                recommended_vessel_name,

            "charter_timing":
                optimization_result["timing"],

            "recommended_port":
                recommended_port,

            "estimated_total_cost":
                optimization_result.get(
                    "optimized_cost",
                    0
                ),

            "estimated_savings":
                optimization_result.get(
                    "savings",
                    0
                )
        }

        # Convert charter timing dictionary into a clean display value.
        charter_timing = optimization["charter_timing"]

        if isinstance(charter_timing, dict):
            charter_timing_text = str(
                charter_timing.get(
                    "recommendation",
                    "REVIEW MARKET"
                )
            )
        else:
            charter_timing_text = str(charter_timing)


        # ----------------------------------------------------
        # RISK ANALYSIS
        # ----------------------------------------------------

        risk = analyze_risk(
            current_rate=current_rate,
            forecast_rates={
                "7_day": forecast_7d,
                "15_day": forecast_15d,
                "30_day": forecast_30d
            },
            port_congestion=congestion,
            weather_risk=weather,
            vessel_availability=availability,
            fuel_price=fuel_price
        )

    # ========================================================
    # VOYAGE SUMMARY
    # ========================================================

    st.markdown("## 📋 Voyage Summary")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Origin",
        origin_port
    )

    col2.metric(
        "Destination",
        destination_port
    )

    col3.metric(
        "Cargo Quantity",
        f"{cargo_quantity:,.0f} MT"
    )

    col4.metric(
        "Cargo Type",
        cargo_type
    )


    # ========================================================
    # FREIGHT FORECAST
    # ========================================================

    st.markdown("## 📈 Freight Rate Forecast")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Current Rate",
        f"${current_rate:.2f}/MT"
    )

    col2.metric(
        "7-Day Forecast",
        f"${forecast_7d:.2f}/MT",
        f"{forecast_7d - current_rate:+.2f}"
    )

    col3.metric(
        "15-Day Forecast",
        f"${forecast_15d:.2f}/MT",
        f"{forecast_15d - current_rate:+.2f}"
    )

    col4.metric(
        "30-Day Forecast",
        f"${forecast_30d:.2f}/MT",
        f"{forecast_30d - current_rate:+.2f}"
    )


    # ========================================================
    # FORECAST CHART
    # ========================================================

    chart_data = pd.DataFrame(
        {
            "Period": [
                "Current",
                "7 Days",
                "15 Days",
                "30 Days"
            ],

            "Freight Rate": [
                current_rate,
                forecast_7d,
                forecast_15d,
                forecast_30d
            ]
        }
    )


    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=chart_data["Period"],
            y=chart_data["Freight Rate"],
            mode="lines+markers",
            line=dict(width=3),
            marker=dict(size=9),
            name="Freight Rate"
        )
    )


    fig.update_layout(
        title="Projected Freight Rate Movement",
        xaxis_title="Forecast Horizon",
        yaxis_title="USD / MT",
        height=400,
        margin=dict(
            l=20,
            r=20,
            t=60,
            b=20
        )
    )


    st.plotly_chart(
        fig,
        use_container_width=True
    )


    # ========================================================
    # OPTIMIZATION RESULTS
    # ========================================================

    st.markdown(
        "## 🚢 Vessel & Charter Optimization"
    )

    col1, col2, col3 = st.columns(3)


    with col1:
        st.markdown(
            f'<div class="recommendation-card">'
            f'<div class="recommendation-label">Recommended Vessel</div>'
            f'<div class="recommendation-value">'
            f'{optimization["recommended_vessel"]}'
            f'</div></div>',
            unsafe_allow_html=True
        )

    with col2:
        st.markdown(
            f'<div class="recommendation-card">'
            f'<div class="recommendation-label">Charter Timing</div>'
            f'<div class="recommendation-value">'
            f'{charter_timing_text}'
            f'</div></div>',
            unsafe_allow_html=True
        )

    with col3:
        st.markdown(
            f'<div class="recommendation-card">'
            f'<div class="recommendation-label">Recommended Port</div>'
            f'<div class="recommendation-value">'
            f'{optimization["recommended_port"]}'
            f'</div></div>',
            unsafe_allow_html=True
        )


    st.write("")


    col1, col2 = st.columns(2)


    col1.metric(
        "Estimated Total Cost",
        f"${optimization['estimated_total_cost']:,.0f}"
    )


    col2.metric(
        "Estimated Savings",
        f"${optimization['estimated_savings']:,.0f}"
    )


    # ========================================================
    # VESSEL COMPARISON
    # ========================================================

    st.markdown("### 🚢 Vessel Comparison")

    if isinstance(vessel_table, pd.DataFrame) and not vessel_table.empty:

        comparison_table = vessel_table.copy()

        # Normalize common column names for clean dashboard display.
        rename_map = {
            "vessel_type": "Vessel",
            "vessel": "Vessel",
            "voyages": "Voyages",
            "number_of_voyages": "Voyages",
            "freight_cost": "Freight Cost",
            "charter_cost": "Charter Cost",
            "fuel_cost": "Fuel Cost",
            "handling_cost": "Port Handling",
            "congestion_penalty": "Congestion",
            "weather_penalty": "Weather",
            "total_cost": "Total Cost"
        }

        comparison_table = comparison_table.rename(
            columns={
                key: value
                for key, value in rename_map.items()
                if key in comparison_table.columns
            }
        )

        # Mark the selected vessel.
        if "Vessel" in comparison_table.columns:
            comparison_table["Vessel"] = comparison_table["Vessel"].astype(str)
            comparison_table["Vessel"] = comparison_table["Vessel"].apply(
                lambda x: (
                    f"{x} ⭐"
                    if x == recommended_vessel_name
                    else x
                )
            )

        # Format numeric cost columns.
        cost_columns = [
            "Freight Cost",
            "Charter Cost",
            "Fuel Cost",
            "Port Handling",
            "Congestion",
            "Weather",
            "Total Cost"
        ]

        for column in cost_columns:
            if column in comparison_table.columns:
                comparison_table[column] = pd.to_numeric(
                    comparison_table[column],
                    errors="coerce"
                ).round(2)

        st.dataframe(
            comparison_table,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "⭐ Recommended vessel based on feasible total voyage cost."
        )

    else:

        st.info(
            "Vessel comparison data is not available for this voyage."
        )


    # ========================================================
    # COST BREAKDOWN
    # ========================================================

    st.markdown("### 💰 Recommended Voyage Cost Breakdown")

    recommended = recommended_vessel

    if isinstance(recommended, dict):

        breakdown_candidates = {
            "Freight Cost": recommended.get(
                "freight_cost",
                recommended.get("freight", 0)
            ),
            "Charter Cost": recommended.get(
                "charter_cost",
                recommended.get("charter", 0)
            ),
            "Fuel Cost": recommended.get(
                "fuel_cost",
                recommended.get("fuel", 0)
            ),
            "Port Handling": recommended.get(
                "handling_cost",
                recommended.get("port_handling", 0)
            ),
            "Congestion": recommended.get(
                "congestion_penalty",
                recommended.get("congestion", 0)
            ),
            "Weather": recommended.get(
                "weather_penalty",
                recommended.get("weather", 0)
            )
        }

        breakdown = pd.DataFrame(
            {
                "Component": list(breakdown_candidates.keys()),
                "Cost": [
                    float(value or 0)
                    for value in breakdown_candidates.values()
                ]
            }
        )

        breakdown = breakdown[
            breakdown["Cost"] > 0
        ]

        if not breakdown.empty:

            cost_fig = go.Figure(
                data=[
                    go.Bar(
                        x=breakdown["Component"],
                        y=breakdown["Cost"],
                        text=breakdown["Cost"].apply(
                            lambda x: f"${x:,.0f}"
                        ),
                        textposition="auto"
                    )
                ]
            )

            cost_fig.update_layout(
                title="Recommended Vessel Cost Components",
                xaxis_title="Cost Component",
                yaxis_title="USD",
                height=380,
                margin=dict(
                    l=20,
                    r=20,
                    t=60,
                    b=20
                )
            )

            st.plotly_chart(
                cost_fig,
                use_container_width=True
            )

        else:

            st.info(
                "Detailed cost components are not available."
            )

    else:

        st.info(
            "Detailed cost components are not available."
        )


    # ========================================================
    # PORT COMPARISON
    # ========================================================

    st.markdown("### 🏗️ Destination Port Comparison")

    if isinstance(port_table, pd.DataFrame) and not port_table.empty:
        display_ports = port_table.copy()

        if "destination_port" in display_ports.columns:
            display_ports["destination_port"] = display_ports[
                "destination_port"
            ].astype(str).apply(
                lambda x: f"{x} ⭐" if x == recommended_port else x
            )

        display_ports = display_ports.rename(
            columns={
                "origin_port": "Origin",
                "destination_port": "Destination Port",
                "recommended_vessel": "Recommended Vessel",
                "total_cost": "Total Cost",
                "voyages": "Voyages",
                "port_congestion": "Congestion Index"
            }
        )

        if "Total Cost" in display_ports.columns:
            display_ports["Total Cost"] = pd.to_numeric(
                display_ports["Total Cost"],
                errors="coerce"
            ).round(2)

        if "Congestion Index" in display_ports.columns:
            display_ports["Congestion Index"] = pd.to_numeric(
                display_ports["Congestion Index"],
                errors="coerce"
            ).round(3)

        st.dataframe(
            display_ports,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "⭐ Recommended port based on lowest feasible total voyage cost, including route distance, vessel feasibility, handling and congestion."
        )
    else:
        st.info("Port comparison data is not available.")


    # ========================================================
    # RISK ASSESSMENT
    # ========================================================

    st.markdown("## ⚠️ Risk Assessment")


    risk_score = float(
        risk["risk_score"]
    )

    risk_level = str(
        risk["risk_level"]
    ).upper()


    col1, col2 = st.columns([1, 3])


    with col1:

        st.metric(
            "Overall Risk Score",
            f"{risk_score:.1f}/100"
        )


        if risk_level == "LOW":

            st.markdown(
                '<div class="risk-low">'
                '🟢 LOW RISK'
                '</div>',
                unsafe_allow_html=True
            )

        elif risk_level == "MEDIUM":

            st.markdown(
                '<div class="risk-medium">'
                '🟠 MEDIUM RISK'
                '</div>',
                unsafe_allow_html=True
            )

        else:

            st.markdown(
                '<div class="risk-high">'
                '🔴 HIGH RISK'
                '</div>',
                unsafe_allow_html=True
            )


    with col2:

        st.markdown("### Risk Factors")

        factors = risk.get("factors", [])

        if isinstance(factors, dict):
            factors = [
                f"{key}: {value}"
                for key, value in factors.items()
            ]
        elif isinstance(factors, str):
            factors = [factors]

        if factors:
            for factor in factors:
                st.write(f"• {factor}")
        else:
            st.write("No major risk factors detected.")


    # ========================================================
    # MITIGATION ACTIONS
    # ========================================================

    st.markdown(
        "### 🛡️ Recommended Risk Mitigation"
    )


    mitigation_actions = risk.get(
        "mitigation_actions",
        []
    )


    if mitigation_actions:

        for action in mitigation_actions:

            st.success(action)

    else:

        st.info("Port comparison data is not available.")


    # ========================================================
    # AI DECISION SUMMARY
    # ========================================================

    st.markdown("## 💡 AI Decision Summary")


    st.info(
        f"""
**Recommended Vessel:** {optimization["recommended_vessel"]}

**Charter Timing:** {charter_timing_text}

**Recommended Port:** {optimization["recommended_port"]}

**Risk Level:** {risk_level}

**Estimated Total Cost:** ${optimization["estimated_total_cost"]:,.0f}

**Estimated Savings:** ${optimization["estimated_savings"]:,.0f}

The recommendation combines freight-rate forecasting,
port selection, vessel feasibility, charter timing,
voyage cost and operational risk indicators.
"""
    )


# ============================================================
# ERROR HANDLING
# ============================================================

except Exception as e:

    st.error(
        "Unable to complete the voyage analysis."
    )

    st.exception(e)