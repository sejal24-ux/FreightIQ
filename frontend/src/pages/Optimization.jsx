
import { useEffect, useState } from "react";
import {
  Anchor,
  Ship,
  TrendingUp,
  RefreshCw,
  Package,
  Clock,
  CircleDollarSign,
  Award,
  AlertCircle,
} from "lucide-react";

import api from "../services/api";
import "./Optimization.css";

const formatMoney = (value) => {
  const number = Number(value);

  if (!Number.isFinite(number)) return "—";

  return (
    "$" +
    number.toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })
  );
};

const formatLabel = (value) => {
  return String(value)
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
};

function Optimization() {
  const [shipments, setShipments] = useState([]);
  const [selectedShipment, setSelectedShipment] = useState("");
  const [result, setResult] = useState(null);

  const [fetching, setFetching] = useState(true);
  const [loading, setLoading] = useState(false);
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

  const runOptimization = async () => {
    if (!selectedShipment) {
      setError("Please select a shipment first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await api.post(
        `/optimization/${selectedShipment}`
      );

      setResult(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Optimization failed. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  // Actual API response fields
  const recommendation = result?.recommendation || {};
  const bestVessel = result?.best_vessel || {};
  const vesselComparison = Array.isArray(result?.vessel_comparison)
    ? result.vessel_comparison
    : [];

  const timing = recommendation.expected_costs || {};

  const recommendationText =
    recommendation.recommendation || "No recommendation available";

  const currentRate = recommendation.current_rate;

  const costFields = [
    { key: "freight_cost", label: "Freight Cost" },
    { key: "charter_cost", label: "Charter Cost" },
    { key: "fuel_cost", label: "Fuel Cost" },
    { key: "handling_cost", label: "Handling Cost" },
    { key: "congestion_penalty", label: "Congestion Penalty" },
    { key: "weather_penalty", label: "Weather Penalty" },
    { key: "total_cost", label: "Total Cost" },
    { key: "voyages", label: "Voyages" },
  ];

  return (
    <div className="optimization-page">
      <div className="optimization-heading">
        <div>
          <p className="optimization-eyebrow">
            INTELLIGENT VESSEL PLANNING
          </p>
          <h2>Vessel Charter Optimization</h2>
          <p>
            Find a suitable vessel and compare estimated voyage costs.
          </p>
        </div>

        <div className="optimization-status">
          <Anchor size={16} />
          Optimization Engine
        </div>
      </div>

      {/* SHIPMENT SELECTION */}
      <section className="optimization-control">
        <div className="optimization-card-heading">
          <div className="optimization-icon">
            <Ship size={21} />
          </div>

          <div>
            <h3>Select Shipment</h3>
            <p>Choose a saved shipment for vessel optimization.</p>
          </div>
        </div>

        {fetching ? (
          <p className="optimization-message">
            Loading shipments...
          </p>
        ) : shipments.length === 0 ? (
          <div className="optimization-empty-small">
            <Package size={25} />
            <p>No shipments found. Create a shipment first.</p>
          </div>
        ) : (
          <div className="optimization-controls">
            <select
              value={selectedShipment}
              onChange={(e) => {
                setSelectedShipment(e.target.value);
                setResult(null);
                setError("");
              }}
            >
              {shipments.map((shipment) => (
                <option key={shipment.id} value={shipment.id}>
                  FR-{String(shipment.id).padStart(3, "0")} |{" "}
                  {shipment.origin_port} → {shipment.destination_port} |{" "}
                  {shipment.cargo_type} |{" "}
                  {Number(shipment.cargo_quantity).toLocaleString()} MT
                </option>
              ))}
            </select>

            <button
              className="run-optimization-button"
              onClick={runOptimization}
              disabled={loading || !selectedShipment}
            >
              {loading ? (
                <>
                  <RefreshCw
                    size={16}
                    className="optimization-spin"
                  />
                  Optimizing...
                </>
              ) : (
                <>
                  <TrendingUp size={16} />
                  Run Optimization
                </>
              )}
            </button>
          </div>
        )}
      </section>

      {error && (
        <div className="optimization-error">
          <AlertCircle size={17} />
          {error}
        </div>
      )}

      {loading && (
        <div className="optimization-loading">
          <RefreshCw
            size={22}
            className="optimization-spin"
          />
          <p>
            Analyzing vessel options and estimated voyage costs...
          </p>
        </div>
      )}

      {/* RESULTS */}
      {result && (
        <>
          <div className="optimization-success">
            <Award size={17} />
            Optimization completed successfully.
            {result.optimization_id
              ? ` Run ID: #${result.optimization_id}`
              : ""}
          </div>

          <div className="optimization-section-heading">
            <div>
              <h3>Optimization Results</h3>
              <p>
                Recommended vessel and estimated cost comparison.
              </p>
            </div>
          </div>

          {/* BEST VESSEL */}
          <section className="recommended-vessel-panel">
            <div className="recommended-vessel-icon">
              <Ship size={29} />
            </div>

            <div className="recommended-vessel-info">
              <small>RECOMMENDED VESSEL</small>
              <h2>
                {bestVessel.vessel_type || "Not available"}
              </h2>
              <p>
                Selected by the vessel optimization engine.
              </p>
            </div>

            <span className="recommended-badge">
              <Award size={14} />
              BEST OPTION
            </span>
          </section>

          {/* COST METRICS */}
          <div className="optimization-metrics">
            <div className="optimization-metric">
              <div className="optimization-metric-top">
                <span>Optimized Cost</span>
                <CircleDollarSign size={19} />
              </div>
              <h3>{formatMoney(result.optimized_cost)}</h3>
              <small>Recommended vessel cost</small>
            </div>

            <div className="optimization-metric">
              <div className="optimization-metric-top">
                <span>Baseline Cost</span>
                <Package size={19} />
              </div>
              <h3>{formatMoney(result.baseline_cost)}</h3>
              <small>Highest-cost feasible vessel</small>
            </div>

            <div className="optimization-metric">
              <div className="optimization-metric-top">
                <span>Estimated Savings</span>
                <TrendingUp size={19} />
              </div>
              <h3>{formatMoney(result.savings)}</h3>
              <small>Estimated cost difference</small>
            </div>

            <div className="optimization-metric">
              <div className="optimization-metric-top">
                <span>Savings Percentage</span>
                <Award size={19} />
              </div>
              <h3>
                {Number.isFinite(Number(result.savings_percentage))
                  ? `${Number(result.savings_percentage).toFixed(2)}%`
                  : "—"}
              </h3>
              <small>Relative to baseline cost</small>
            </div>
          </div>

          {/* CHARTERING RECOMMENDATION */}
          <section className="optimization-timing-panel">
            <div className="optimization-card-heading">
              <div className="optimization-icon">
                <Clock size={21} />
              </div>

              <div>
                <h3>Chartering Timing Recommendation</h3>
                <p>
                  Suggested action from the optimization engine.
                </p>
              </div>
            </div>

            <div className="optimization-timing-result">
              <strong>{recommendationText}</strong>

              <p>
                Current freight rate:{" "}
                {currentRate !== undefined
                  ? formatMoney(currentRate)
                  : "—"}
              </p>

              {Object.keys(timing).length > 0 && (
                <div className="timing-cost-list">
                  {Object.entries(timing).map(([key, value]) => (
                    <div key={key} className="risk-detail">
                      <span>{formatLabel(key)}</span>
                      <strong>{formatMoney(value)}</strong>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>

          {/* VESSEL COMPARISON */}
          <section className="optimization-table-panel">
            <div className="optimization-card-heading">
              <div className="optimization-icon">
                <Anchor size={21} />
              </div>

              <div>
                <h3>Vessel Cost Comparison</h3>
                <p>
                  All vessel alternatives evaluated by the engine.
                </p>
              </div>
            </div>

            {vesselComparison.length > 0 ? (
              <div className="optimization-table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Vessel Type</th>
                      {costFields.map((field) => (
                        <th key={field.key}>{field.label}</th>
                      ))}
                    </tr>
                  </thead>

                  <tbody>
                    {vesselComparison.map((vessel, index) => (
                      <tr
                        key={`${vessel.vessel_type}-${index}`}
                        className={
                          vessel.vessel_type === bestVessel.vessel_type
                            ? "best-vessel-row"
                            : ""
                        }
                      >
                        <td>
                          <strong>{vessel.vessel_type || "—"}</strong>
                          {vessel.vessel_type === bestVessel.vessel_type &&
                            " ★"}
                        </td>

                        {costFields.map((field) => (
                          <td key={field.key}>
                            {field.key === "voyages"
                              ? vessel[field.key] ?? "—"
                              : formatMoney(vessel[field.key])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="optimization-message">
                No vessel comparison data available.
              </p>
            )}

            <p className="optimization-disclaimer">
              Baseline cost is calculated using the highest-cost
              feasible vessel in the evaluated options. It is not an
              independent market price benchmark.
            </p>
          </section>
        </>
      )}

      {!result && !loading && !error && shipments.length > 0 && (
        <div className="optimization-empty">
          <Anchor size={35} />
          <h3>Ready to Optimize Your Shipment</h3>
          <p>
            Select a shipment and run optimization to view vessel
            recommendations, cost comparisons and estimated savings.
          </p>
        </div>
      )}
    </div>
  );
}

export default Optimization;
