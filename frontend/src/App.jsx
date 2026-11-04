
import { useEffect, useState } from "react";

import Forecasting from "./pages/Forecasting";
import Shipments from "./pages/Shipments";
import SettingsPage from "./pages/Settings";
import Optimization from "./pages/Optimization";
import RiskAssessment from "./pages/RiskAssessment";

import {
  LayoutDashboard,
  Ship,
  TrendingUp,
  Anchor,
  ShieldAlert,
  Settings,
  Bell,
  Search,
  Menu,
  ArrowUpRight,
  Activity,
  CircleDollarSign,
  Package,
  Clock,
  LogOut,
  RefreshCw,
  AlertCircle,
} from "lucide-react";

import api from "./services/api";
import "./App.css";

const navigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Shipments", icon: Ship },
  { label: "Forecasting", icon: TrendingUp },
  { label: "Optimization", icon: Anchor },
  { label: "Risk Assessment", icon: ShieldAlert },
];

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

const formatRate = (value) => {
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(2) : "—";
};

function ForecastChart({ data }) {
  if (!data || data.length === 0) {
    return (
      <div className="dashboard-empty">
        <Activity size={28} />
        <h3>No forecast displayed</h3>
        <p>Generate a freight forecast to see prediction trends.</p>
      </div>
    );
  }

  const values = data.map((item) => item.rate);
  const minValue = Math.min(...values);
  const maxValue = Math.max(...values);
  const range = maxValue - minValue || 1;

  const points = data.map((item, index) => {
    const x = 70 + index * (660 / Math.max(data.length - 1, 1));
    const y = 205 - ((item.rate - minValue) / range) * 145;

    return {
      x,
      y,
      rate: item.rate,
      day: item.day,
    };
  });

  const linePoints = points
    .map((point) => `${point.x},${point.y}`)
    .join(" ");

  const areaPoints = [
    `70,225`,
    ...points.map((point) => `${point.x},${point.y}`),
    `${points[points.length - 1].x},225`,
  ].join(" ");

  return (
    <div className="chart-container">
      <svg
        viewBox="0 0 800 270"
        width="100%"
        height="100%"
        role="img"
        aria-label="Freight rate forecast chart"
      >
        <defs>
          <linearGradient id="forecastGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#4285f4" stopOpacity="0.30" />
            <stop offset="100%" stopColor="#4285f4" stopOpacity="0.02" />
          </linearGradient>
        </defs>

        {[60, 100, 140, 180, 225].map((y) => (
          <line
            key={y}
            x1="40"
            y1={y}
            x2="760"
            y2={y}
            stroke="#263449"
            strokeDasharray="5 5"
          />
        ))}

        <polygon points={areaPoints} fill="url(#forecastGradient)" />

        <polyline
          points={linePoints}
          fill="none"
          stroke="#4285f4"
          strokeWidth="4"
          strokeLinejoin="round"
          strokeLinecap="round"
        />

        {points.map((point, index) => (
          <g key={`${point.day}-${index}`}>
            <circle
              cx={point.x}
              cy={point.y}
              r="6"
              fill="#4285f4"
              stroke="#ffffff"
              strokeWidth="2"
            />

            <text
              x={point.x}
              y={point.y - 16}
              textAnchor="middle"
              fill="#ffffff"
              fontSize="13"
              fontWeight="bold"
            >
              {point.rate.toFixed(2)}
            </text>

            <text
              x={point.x}
              y="253"
              textAnchor="middle"
              fill="#94a3b8"
              fontSize="12"
            >
              {point.day}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [shipments, setShipments] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [dashboardError, setDashboardError] = useState("");

  const handleLogout = () => {
    localStorage.removeItem("freightiq_token");
    window.location.href = "/";
  };

  const fetchDashboardData = async () => {
    setLoading(true);
    setDashboardError("");

    try {
      const [shipmentResult, summaryResult] = await Promise.allSettled([
        api.get("/shipments/"),
        api.get("/dashboard/summary"),
      ]);

      if (shipmentResult.status === "fulfilled") {
        setShipments(shipmentResult.value.data);
      } else {
        throw shipmentResult.reason;
      }

      if (summaryResult.status === "fulfilled") {
        setSummary(summaryResult.value.data);
      } else {
        setSummary(null);
        setDashboardError(
          "Dashboard summary could not be loaded. Check the summary API."
        );
      }
    } catch (err) {
      setDashboardError(
        err.response?.data?.detail ||
          "Unable to load dashboard data. Please login again."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const forecast = summary?.forecast;
  const optimization = summary?.optimization;
  const risk = summary?.risk;

  const forecastData = forecast
    ? [
        { day: "Current", rate: Number(forecast.current_rate) },
        { day: "7 Days", rate: Number(forecast.forecast_7d) },
        { day: "15 Days", rate: Number(forecast.forecast_15d) },
        { day: "30 Days", rate: Number(forecast.forecast_30d) },
      ].filter((item) => Number.isFinite(item.rate))
    : [];

  const renderPage = () => {
    if (activePage === "Shipments") return <Shipments />;
    if (activePage === "Forecasting") return <Forecasting />;
    if (activePage === "Optimization") return <Optimization />;
    if (activePage === "Risk Assessment") return <RiskAssessment />;
    if (activePage === "Settings") return <SettingsPage />;

    if (activePage === "Overview") {
      return (
        <>
          {dashboardError && (
            <div className="dashboard-error">
              <AlertCircle size={17} />
              {dashboardError}
            </div>
          )}

          <div className="dashboard-refresh-row">
            <span>
              {loading
                ? "Loading your dashboard..."
                : "Live data from your account"}
            </span>

            <button
              className="view-button"
              onClick={fetchDashboardData}
              disabled={loading}
            >
              <RefreshCw
                size={15}
                className={loading ? "dashboard-spin" : ""}
              />
              Refresh
            </button>
          </div>

          {/* STATISTICS */}

          <section className="stats-grid">
            <div className="stat-card">
              <div className="stat-top">
                <span>Total Shipments</span>
                <div className="stat-icon blue">
                  <Package size={20} />
                </div>
              </div>

              <h2>
                {loading
                  ? "..."
                  : summary?.total_shipments ?? shipments.length}
              </h2>
              <p className="stat-note">Your registered shipments</p>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Current Freight Rate</span>
                <div className="stat-icon purple">
                  <CircleDollarSign size={20} />
                </div>
              </div>

              <h2>
                {loading
                  ? "..."
                  : forecast
                    ? formatRate(forecast.current_rate)
                    : "—"}
              </h2>
              <p className="stat-note">Current freight rate (USD / MT)</p>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Optimization Savings</span>
                <div className="stat-icon green">
                  <TrendingUp size={20} />
                </div>
              </div>

              <h2>
                {loading
                  ? "..."
                  : optimization
                    ? formatMoney(optimization.savings)
                    : "—"}
              </h2>
              <p className="stat-note">Estimated cost difference</p>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Overall Risk Score</span>
                <div className="stat-icon orange">
                  <ShieldAlert size={20} />
                </div>
              </div>

              <h2>
                {loading
                  ? "..."
                  : risk
                    ? `${Number(risk.risk_score).toFixed(1)}/100`
                    : "—"}
              </h2>

              <p className="stat-note">
                {risk
                  ? `Risk Level: ${risk.risk_level}`
                  : "Run risk assessment to view score"}
              </p>
            </div>
          </section>

          {/* FORECAST AND RISK */}

          <section className="dashboard-grid">
            <div className="panel forecast-panel">
              <div className="panel-heading">
                <div>
                  <h3>Freight Rate Forecast</h3>
                  <p>Your latest freight rate prediction</p>
                </div>

                <span className="panel-tag">USD / MT</span>
              </div>

              <ForecastChart data={forecastData} />
            </div>

            <div className="panel risk-panel">
              <div className="panel-heading">
                <div>
                  <h3>Risk Assessment</h3>
                  <p>Latest shipment risk analysis</p>
                </div>

                <ShieldAlert size={21} className="muted-icon" />
              </div>

              {risk ? (
                <div className="dashboard-empty">
                  <ShieldAlert size={28} />

                  <h2>{Number(risk.risk_score).toFixed(1)} / 100</h2>
                  <h3>{risk.risk_level} RISK</h3>
                  <p>Latest risk assessment result</p>

                  <button
                    className="primary-button"
                    onClick={() => setActivePage("Risk Assessment")}
                  >
                    View Risk Details
                  </button>
                </div>
              ) : (
                <div className="dashboard-empty">
                  <ShieldAlert size={28} />
                  <h3>No risk result loaded</h3>
                  <p>Run a risk assessment to calculate the risk score.</p>

                  <button
                    className="primary-button"
                    onClick={() => setActivePage("Risk Assessment")}
                  >
                    Open Risk Assessment
                  </button>
                </div>
              )}
            </div>
          </section>

          {/* OPTIMIZATION */}

          <section className="dashboard-grid lower-grid">
            <div className="panel optimization-panel">
              <div className="panel-heading">
                <div>
                  <h3>Vessel Optimization</h3>
                  <p>Latest vessel recommendation</p>
                </div>

                <Anchor size={21} className="muted-icon" />
              </div>

              {optimization ? (
                <div className="dashboard-empty">
                  <Ship size={28} />
                  <h3>{optimization.best_vessel_type}</h3>
                  <p>Recommended vessel</p>
                  <h3>{formatMoney(optimization.optimized_cost)}</h3>
                  <p>Estimated optimized cost</p>

                  <button
                    className="primary-button"
                    onClick={() => setActivePage("Optimization")}
                  >
                    View Optimization
                  </button>
                </div>
              ) : (
                <div className="dashboard-empty">
                  <Ship size={28} />
                  <h3>No optimization result loaded</h3>
                  <p>Run vessel optimization to view recommendations.</p>

                  <button
                    className="primary-button"
                    onClick={() => setActivePage("Optimization")}
                  >
                    Open Optimization
                  </button>
                </div>
              )}
            </div>

            <div className="panel recommendation-panel">
              <div className="panel-heading">
                <div>
                  <h3>Chartering Recommendation</h3>
                  <p>Forecast-based decision support</p>
                </div>
              </div>

              <div className="dashboard-empty">
                <Clock size={28} />

                <h3>
                  {forecast ? "Forecast available" : "Awaiting forecast"}
                </h3>

                <p>
                  {forecast
                    ? `7-day forecast: ${formatRate(
                        forecast.forecast_7d
                      )} USD/MT`
                    : "Generate a freight forecast to get a chartering recommendation."}
                </p>

                <button
                  className="primary-button"
                  onClick={() => setActivePage("Forecasting")}
                >
                  Open Forecasting
                </button>
              </div>
            </div>
          </section>

          {/* RECENT SHIPMENTS */}

          <section className="panel shipments-panel">
            <div className="panel-heading">
              <div>
                <h3>Recent Shipments</h3>
                <p>Your account's registered shipments</p>
              </div>

              <button
                className="view-button"
                onClick={() => setActivePage("Shipments")}
              >
                View all <ArrowUpRight size={15} />
              </button>
            </div>

            {loading ? (
              <p className="dashboard-table-message">
                Loading shipments...
              </p>
            ) : shipments.length === 0 ? (
              <div className="dashboard-empty">
                <Package size={28} />
                <h3>No shipments registered</h3>
                <p>Create your first shipment to get started.</p>

                <button
                  className="primary-button"
                  onClick={() => setActivePage("Shipments")}
                >
                  Add Shipment
                </button>
              </div>
            ) : (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Shipment ID</th>
                      <th>Origin</th>
                      <th>Destination</th>
                      <th>Cargo</th>
                      <th>Vessel</th>
                      <th>Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {shipments.slice(0, 5).map((shipment) => (
                      <tr key={shipment.id}>
                        <td className="shipment-id">
                          FR-{String(shipment.id).padStart(3, "0")}
                        </td>
                        <td>{shipment.origin_port}</td>
                        <td>{shipment.destination_port}</td>
                        <td>{shipment.cargo_type}</td>
                        <td>{shipment.vessel_type}</td>
                        <td>
                          <span className="table-status">Registered</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <footer className="footer">
            <span>
              © 2026 FreightIQ · Intelligent Freight Forecasting
            </span>
            <span>Connected to FastAPI and MySQL</span>
          </footer>
        </>
      );
    }

    return null;
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-icon">
            <Ship size={23} />
          </div>

          <div>
            <h2>
              Freight<span>IQ</span>
            </h2>
            <p>INTELLIGENT LOGISTICS</p>
          </div>
        </div>

        <div className="nav-heading">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map(({ label, icon: Icon }) => (
            <button
              key={label}
              className={`nav-item ${
                activePage === label ? "active" : ""
              }`}
              onClick={() => {
                setActivePage(label);
                setSidebarOpen(false);
              }}
            >
              <Icon size={19} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="nav-heading">PREFERENCES</div>

          <button
            className={`nav-item ${
              activePage === "Settings" ? "active" : ""
            }`}
            onClick={() => {
              setActivePage("Settings");
              setSidebarOpen(false);
            }}
          >
            <Settings size={19} />
            <span>Settings</span>
          </button>

          <div className="profile">
            <div className="avatar">FQ</div>

            <div className="profile-info">
              <strong>FreightIQ</strong>
              <small>Account</small>
            </div>

            <button
              className="logout-button"
              onClick={handleLogout}
              title="Logout"
            >
              <LogOut size={16} />
              Logout
            </button>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <button
            className="menu-button"
            onClick={() => setSidebarOpen(!sidebarOpen)}
          >
            <Menu size={22} />
          </button>

          <div className="breadcrumb">
            Workspace <span>/</span> {activePage}
          </div>

          <div className="top-actions">
            <div className="search-box">
              <Search size={17} />
              <input placeholder="Search..." />
            </div>

            <button
              className="notification-button"
              aria-label="Notifications"
            >
              <Bell size={19} />
              <i />
            </button>

            <div className="top-avatar">FQ</div>
          </div>
        </header>

        <div className="page-content">
          <section className="welcome-row">
            <div>
              <p className="eyebrow">
                FREIGHT INTELLIGENCE PLATFORM
              </p>

              <h1>
                {activePage === "Overview"
                  ? "Dashboard Overview"
                  : activePage}
              </h1>

              <p className="subheading">
                Monitor freight markets, optimize vessel chartering and
                manage voyage risks.
              </p>
            </div>

            <div className="date-chip">
              <Clock size={16} /> My Workspace
            </div>
          </section>

          {renderPage()}
        </div>
      </main>
    </div>
  );
}

export default App;
