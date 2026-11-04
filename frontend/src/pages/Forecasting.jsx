
import { useEffect, useState } from "react";
import {
  TrendingUp,
  RefreshCw,
  Ship,
  Activity,
  CalendarDays,
} from "lucide-react";

import api from "../services/api";
import "./Forecasting.css";

function Forecasting() {
  const [shipments, setShipments] = useState([]);
  const [selectedShipment, setSelectedShipment] = useState("");
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchShipments = async () => {
      try {
        const response = await api.get("/shipments/");
        setShipments(response.data);

        if (response.data.length > 0) {
          setSelectedShipment(String(response.data[0].id));
        }
      } catch (err) {
        setError(
          err.response?.data?.detail || "Unable to load shipments."
        );
      } finally {
        setFetching(false);
      }
    };

    fetchShipments();
  }, []);

  const generateForecast = async () => {
    if (!selectedShipment) {
      setError("Please select a shipment first.");
      return;
    }

    setLoading(true);
    setError("");
    setForecast(null);

    try {
      const response = await api.post(
        `/forecasts/${selectedShipment}`
      );
      setForecast(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Forecast generation failed."
      );
    } finally {
      setLoading(false);
    }
  };

  const chartData = forecast
    ? [
        { period: "Current", rate: Number(forecast.current_rate) },
        { period: "7 Days", rate: Number(forecast.forecast_7d) },
        { period: "15 Days", rate: Number(forecast.forecast_15d) },
        { period: "30 Days", rate: Number(forecast.forecast_30d) },
      ]
    : [];

  const validRates = chartData
    .map((item) => item.rate)
    .filter(Number.isFinite);

  const minRate = validRates.length
    ? Math.min(...validRates) - 2
    : 0;

  const maxRate = validRates.length
    ? Math.max(...validRates) + 2
    : 10;

  const chartPoints = chartData.map((item, index) => {
    const x = 90 + index * 200;
    const y =
      245 -
      ((item.rate - minRate) / (maxRate - minRate || 1)) * 190;

    return { ...item, x, y };
  });

  const linePoints = chartPoints
    .map((point) => `${point.x},${point.y}`)
    .join(" ");

  return (
    <div className="forecast-page">
      <div className="forecast-heading">
        <div>
          <p className="forecast-eyebrow">
            MACHINE LEARNING ANALYTICS
          </p>
          <h2>Freight Rate Forecasting</h2>
          <p className="forecast-subtitle">
            Generate intelligent freight rate predictions for your shipments.
          </p>
        </div>

        <div className="forecast-status">
          <Activity size={15} />
          ML Model Integration
        </div>
      </div>

      <section className="forecast-control-panel">
        <div className="forecast-panel-title">
          <Ship size={20} />
          <div>
            <h3>Select Shipment</h3>
            <p>Choose a saved shipment to generate its forecast.</p>
          </div>
        </div>

        {fetching ? (
          <p className="forecast-message">Loading shipments...</p>
        ) : shipments.length === 0 ? (
          <p className="forecast-message">
            No shipments found. Please create a shipment first.
          </p>
        ) : (
          <div className="forecast-controls">
            <select
              value={selectedShipment}
              onChange={(e) => {
                setSelectedShipment(e.target.value);
                setForecast(null);
                setError("");
              }}
            >
              {shipments.map((shipment) => (
                <option key={shipment.id} value={shipment.id}>
                  FR-{String(shipment.id).padStart(3, "0")} |{" "}
                  {shipment.origin_port} → {shipment.destination_port} |{" "}
                  {shipment.cargo_type}
                </option>
              ))}
            </select>

            <button
              className="generate-forecast-button"
              onClick={generateForecast}
              disabled={loading || !selectedShipment}
            >
              {loading ? (
                <>
                  <RefreshCw size={16} className="forecast-spin" />
                  Generating...
                </>
              ) : (
                <>
                  <TrendingUp size={16} />
                  Generate Forecast
                </>
              )}
            </button>
          </div>
        )}
      </section>

      {error && (
        <div className="forecast-error">{error}</div>
      )}

      {loading && (
        <div className="forecast-loading">
          <RefreshCw size={20} className="forecast-spin" />
          Generating freight rate predictions...
        </div>
      )}

      {forecast && (
        <>
          <div className="forecast-success">
            Forecast generated and saved successfully.
            Forecast ID: #{forecast.forecast_id}
          </div>

          <div className="forecast-section-heading">
            <div>
              <h3>Prediction Results</h3>
              <p>Forecasted freight rates across different time horizons.</p>
            </div>
          </div>

          <div className="forecast-metrics">
            {[
              ["Current Rate", forecast.current_rate, "Current freight rate"],
              ["7-Day Forecast", forecast.forecast_7d, "Short-term prediction"],
              ["15-Day Forecast", forecast.forecast_15d, "Medium-term prediction"],
              ["30-Day Forecast", forecast.forecast_30d, "Long-term prediction"],
            ].map(([label, value, description]) => (
              <div className="forecast-metric-card" key={label}>
                <span>{label}</span>
                <h3>{Number(value).toFixed(2)}</h3>
                <small>{description}</small>
              </div>
            ))}
          </div>

          <section className="forecast-chart-panel">
            <div className="forecast-chart-heading">
              <div>
                <h3>Freight Rate Prediction Trend</h3>
                <p>Current rate compared with ML model predictions</p>
              </div>
              <CalendarDays size={20} />
            </div>

            <div className="forecast-chart">
              {chartPoints.length === 4 ? (
                <svg
                  viewBox="0 0 800 310"
                  width="100%"
                  height="310"
                  preserveAspectRatio="none"
                  role="img"
                  aria-label="Freight rate forecast line chart"
                >
                  {[50, 100, 150, 200, 250].map((y) => (
                    <line
                      key={y}
                      x1="55"
                      y1={y}
                      x2="760"
                      y2={y}
                      stroke="#30415a"
                      strokeDasharray="5 5"
                    />
                  ))}

                  <polyline
                    points={linePoints}
                    fill="none"
                    stroke="#438cf0"
                    strokeWidth="4"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />

                  {chartPoints.map((point) => (
                    <g key={point.period}>
                      <circle
                        cx={point.x}
                        cy={point.y}
                        r="7"
                        fill="#438cf0"
                        stroke="#ffffff"
                        strokeWidth="2"
                      />
                      <text
                        x={point.x}
                        y={point.y - 17}
                        textAnchor="middle"
                        fill="#ffffff"
                        fontSize="15"
                        fontWeight="600"
                      >
                        {point.rate.toFixed(2)}
                      </text>
                      <text
                        x={point.x}
                        y="280"
                        textAnchor="middle"
                        fill="#aebdd0"
                        fontSize="14"
                      >
                        {point.period}
                      </text>
                    </g>
                  ))}
                </svg>
              ) : (
                <p className="forecast-message">
                  Unable to display chart data.
                </p>
              )}
            </div>
          </section>
        </>
      )}

      {!forecast && !loading && !error && shipments.length > 0 && (
        <div className="forecast-empty">
          <TrendingUp size={34} />
          <h3>Ready to Generate Forecast</h3>
          <p>
            Select a shipment and click Generate Forecast to view
            its 7-day, 15-day and 30-day predictions.
          </p>
        </div>
      )}
    </div>
  );
}

export default Forecasting;
