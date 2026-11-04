import { useEffect, useState } from "react";
import {
  ShieldAlert,
  Ship,
  Package,
  RefreshCw,
  AlertCircle,
  Award,
  Activity,
  CheckCircle,
  AlertTriangle,
} from "lucide-react";

import api from "../services/api";
import "./RiskAssessment.css";

const formatLabel = (value) =>
  String(value).replaceAll("_", " ").replace(/\b\w/g, (letter) =>
    letter.toUpperCase()
  );

const getRiskColor = (level) => {
  const colors = {
    LOW: "low",
    MEDIUM: "medium",
    HIGH: "high",
    CRITICAL: "critical",
  };

  return colors[String(level || "").toUpperCase()] || "medium";
};

function RiskAssessment() {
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

  const runAssessment = async () => {
    if (!selectedShipment) {
      setError("Please select a shipment first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await api.post(`/risk/${selectedShipment}`);
      setResult(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Risk assessment failed. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  const score = Number(result?.risk_score ?? 0);
  const riskLevel = result?.risk_level || "UNKNOWN";
  const components = result?.risk_components || {};
  const factors = Array.isArray(result?.factors) ? result.factors : [];
  const actions = Array.isArray(result?.mitigation_actions)
    ? result.mitigation_actions
    : [];

  return (
    <div className="risk-page">
      <div className="risk-heading">
        <div>
          <p className="risk-eyebrow">INTELLIGENT RISK MONITORING</p>
          <h2>Voyage Risk Assessment</h2>
          <p>
            Evaluate freight, fuel, weather, port congestion and vessel
            availability risks.
          </p>
        </div>

        <div className="risk-engine-tag">
          <ShieldAlert size={17} />
          Risk Analysis Engine
        </div>
      </div>

      <section className="risk-control-panel">
        <div className="risk-card-heading">
          <div className="risk-icon">
            <Ship size={21} />
          </div>
          <div>
            <h3>Select Shipment</h3>
            <p>Choose a saved shipment for risk assessment.</p>
          </div>
        </div>

        {fetching ? (
          <p className="risk-message">Loading shipments...</p>
        ) : shipments.length === 0 ? (
          <div className="risk-empty-small">
            <Package size={24} />
            <p>No shipments found. Create a shipment first.</p>
          </div>
        ) : (
          <div className="risk-controls">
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
                  {shipment.cargo_type}
                </option>
              ))}
            </select>

            <button
              className="run-risk-button"
              onClick={runAssessment}
              disabled={loading || !selectedShipment}
            >
              {loading ? (
                <>
                  <RefreshCw size={16} className="risk-spin" />
                  Assessing...
                </>
              ) : (
                <>
                  <ShieldAlert size={16} />
                  Run Risk Assessment
                </>
              )}
            </button>
          </div>
        )}
      </section>

      {error && (
        <div className="risk-error">
          <AlertCircle size={17} />
          {error}
        </div>
      )}

      {loading && (
        <div className="risk-loading">
          <RefreshCw size={23} className="risk-spin" />
          <p>Analyzing shipment risks. Please wait...</p>
        </div>
      )}

      {result && (
        <>
          <div className="risk-success">
            <CheckCircle size={17} />
            Risk assessment completed successfully.
            {result.risk_id ? ` Assessment ID: #${result.risk_id}` : ""}
          </div>

          <div className="risk-results-heading">
            <div>
              <h3>Risk Assessment Results</h3>
              <p>Risk score and contributing factors for this shipment.</p>
            </div>
          </div>

          <section className="risk-overview-panel">
            <div className="risk-score-circle">
              <div className={`risk-score-inner ${getRiskColor(riskLevel)}`}>
                <strong>{score.toFixed(1)}</strong>
                <small>OUT OF 100</small>
              </div>
            </div>

            <div className="risk-overview-info">
              <small>OVERALL RISK LEVEL</small>
              <h2 className={getRiskColor(riskLevel)}>
                {riskLevel}
              </h2>
              <p>
                {riskLevel === "LOW"
                  ? "The shipment currently shows a relatively low risk level."
                  : riskLevel === "MEDIUM"
                  ? "Some risk factors require monitoring."
                  : riskLevel === "HIGH" || riskLevel === "CRITICAL"
                  ? "Significant risk factors require attention and mitigation."
                  : "Review the assessment details below."}
              </p>

              <div className="risk-progress-track">
                <div
                  className={`risk-progress-fill ${getRiskColor(riskLevel)}`}
                  style={{
                    width: `${Math.min(100, Math.max(0, score))}%`,
                  }}
                />
              </div>
              <div className="risk-progress-labels">
                <span>0 — Low</span>
                <span>100 — Critical</span>
              </div>
            </div>
          </section>

          <section className="risk-components-panel">
            <div className="risk-card-heading">
              <div className="risk-icon">
                <Activity size={21} />
              </div>
              <div>
                <h3>Risk Components</h3>
                <p>Contribution scores calculated by the risk engine.</p>
              </div>
            </div>

            {Object.keys(components).length === 0 ? (
              <p className="risk-message">
                No component details returned by the API.
              </p>
            ) : (
              <div className="risk-components-grid">
                {Object.entries(components).map(([name, value]) => {
                  const numericValue = Number(value);

                  return (
                    <div className="risk-component" key={name}>
                      <div className="risk-component-top">
                        <span>{formatLabel(name)}</span>
                        <strong>
                          {Number.isFinite(numericValue)
                            ? numericValue.toFixed(1)
                            : "—"}
                        </strong>
                      </div>

                      <div className="risk-component-track">
                        <div
                          className="risk-component-fill"
                          style={{
                            width: `${Math.min(
                              100,
                              Math.max(0, numericValue || 0)
                            )}%`,
                          }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
            <p className="risk-note">
              Component scores represent individual risk contributions;
              the overall score is calculated using the engine's weighted
              risk model.
            </p>
          </section>

          <div className="risk-details-grid">
            <section className="risk-detail-panel">
              <div className="risk-card-heading">
                <div className="risk-icon warning-icon">
                  <AlertTriangle size={21} />
                </div>
                <div>
                  <h3>Detected Risk Factors</h3>
                  <p>Factors identified during the assessment.</p>
                </div>
              </div>

              {factors.length > 0 ? (
                <ul className="risk-list">
                  {factors.map((factor, index) => (
                    <li key={index}>
                      <AlertCircle size={16} />
                      <span>{String(factor)}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="risk-message">No risk factors reported.</p>
              )}
            </section>

            <section className="risk-detail-panel">
              <div className="risk-card-heading">
                <div className="risk-icon success-icon">
                  <Award size={21} />
                </div>
                <div>
                  <h3>Mitigation Recommendations</h3>
                  <p>Suggested actions from the risk engine.</p>
                </div>
              </div>

              {actions.length > 0 ? (
                <ul className="risk-list mitigation-list">
                  {actions.map((action, index) => (
                    <li key={index}>
                      <CheckCircle size={16} />
                      <span>{String(action)}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="risk-message">
                  No mitigation recommendations returned.
                </p>
              )}
            </section>
          </div>

          <p className="risk-disclaimer">
            Risk results are based on the current model inputs and configured
            assumptions. They are decision-support estimates, not live
            operational guarantees.
          </p>
        </>
      )}

      {!result && !loading && !error && shipments.length > 0 && (
        <div className="risk-empty">
          <ShieldAlert size={36} />
          <h3>Ready to Assess Shipment Risk</h3>
          <p>
            Select a shipment and run the assessment to view its risk score,
            contributing factors and mitigation recommendations.
          </p>
        </div>
      )}
    </div>
  );
}

export default RiskAssessment;