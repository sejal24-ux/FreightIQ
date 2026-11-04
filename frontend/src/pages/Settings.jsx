
import { useEffect, useState } from "react";
import {
  UserRound,
  LockKeyhole,
  Bell,
  ChartLine,
  Info,
  Save,
  ShieldCheck,
  RefreshCw,
} from "lucide-react";

import api from "../services/api";
import "./Settings.css";

const defaultPreferences = {
  forecastHorizon: "30",
  shipmentAlerts: true,
  freightAlerts: true,
  riskAlerts: true,
};

function SettingsPage() {
  const [profile, setProfile] = useState({
    full_name: "",
    email: "",
  });

  const [password, setPassword] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });

  const [preferences, setPreferences] = useState(() => {
    try {
      const saved = localStorage.getItem("freightiq_preferences");
      return saved
        ? { ...defaultPreferences, ...JSON.parse(saved) }
        : defaultPreferences;
    } catch {
      return defaultPreferences;
    }
  });

  const [loading, setLoading] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const response = await api.get("/auth/me");

        setProfile({
          full_name: response.data.full_name,
          email: response.data.email,
        });
      } catch (err) {
        setError(
          err.response?.data?.detail ||
          "Unable to load profile."
        );
      } finally {
        setLoading(false);
      }
    };

    fetchProfile();
  }, []);

  const handleProfileChange = (e) => {
    setProfile({
      ...profile,
      [e.target.name]: e.target.value,
    });
  };

  const handleProfileSubmit = async (e) => {
    e.preventDefault();

    setSavingProfile(true);
    setMessage("");
    setError("");

    try {
      const response = await api.put("/auth/me", {
        full_name: profile.full_name.trim(),
        email: profile.email.trim(),
      });

      setProfile({
        full_name: response.data.full_name,
        email: response.data.email,
      });

      setMessage("Profile updated successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Could not update profile."
      );
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePasswordChange = (e) => {
    setPassword({
      ...password,
      [e.target.name]: e.target.value,
    });
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();

    setMessage("");
    setError("");

    if (password.new_password !== password.confirm_password) {
      setError("New password and confirmation do not match.");
      return;
    }

    setSavingPassword(true);

    try {
      const response = await api.post("/auth/change-password", {
        current_password: password.current_password,
        new_password: password.new_password,
      });

      setMessage(response.data.message);

      setPassword({
        current_password: "",
        new_password: "",
        confirm_password: "",
      });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Could not change password."
      );
    } finally {
      setSavingPassword(false);
    }
  };

  const handlePreferenceChange = (name, value) => {
    const updated = {
      ...preferences,
      [name]: value,
    };

    setPreferences(updated);

    localStorage.setItem(
      "freightiq_preferences",
      JSON.stringify(updated)
    );

    setMessage("Preferences saved successfully.");
    setError("");
  };

  if (loading) {
    return (
      <div className="settings-loading">
        <RefreshCw size={22} className="settings-spinner" />
        Loading settings...
      </div>
    );
  }

  return (
    <div className="settings-page">
      <div className="settings-intro">
        <p className="settings-eyebrow">ACCOUNT MANAGEMENT</p>
        <h2>Settings & Preferences</h2>
        <p>
          Manage your account, security and FreightIQ preferences.
        </p>
      </div>

      {message && (
        <div className="settings-success">
          {message}
        </div>
      )}

      {error && (
        <div className="settings-error">
          {error}
        </div>
      )}

      {/* PROFILE */}

      <section className="settings-card">
        <div className="settings-card-heading">
          <div className="settings-icon">
            <UserRound size={21} />
          </div>

          <div>
            <h3>Profile Information</h3>
            <p>Manage your personal account details.</p>
          </div>
        </div>

        <form
          className="settings-form"
          onSubmit={handleProfileSubmit}
        >
          <label>
            Full Name
            <input
              name="full_name"
              value={profile.full_name}
              onChange={handleProfileChange}
              minLength={2}
              maxLength={100}
              required
            />
          </label>

          <label>
            Email Address
            <input
              type="email"
              name="email"
              value={profile.email}
              onChange={handleProfileChange}
              required
            />
          </label>

          <div className="settings-form-actions">
            <button
              type="submit"
              className="settings-primary-button"
              disabled={savingProfile}
            >
              <Save size={16} />
              {savingProfile ? "Saving..." : "Save Profile"}
            </button>
          </div>
        </form>
      </section>

      {/* PASSWORD */}

      <section className="settings-card">
        <div className="settings-card-heading">
          <div className="settings-icon">
            <LockKeyhole size={21} />
          </div>

          <div>
            <h3>Security & Password</h3>
            <p>Update your account password securely.</p>
          </div>
        </div>

        <form
          className="settings-form"
          onSubmit={handlePasswordSubmit}
        >
          <label>
            Current Password
            <input
              type="password"
              name="current_password"
              value={password.current_password}
              onChange={handlePasswordChange}
              required
            />
          </label>

          <label>
            New Password
            <input
              type="password"
              name="new_password"
              value={password.new_password}
              onChange={handlePasswordChange}
              minLength={8}
              maxLength={128}
              required
            />
          </label>

          <label>
            Confirm New Password
            <input
              type="password"
              name="confirm_password"
              value={password.confirm_password}
              onChange={handlePasswordChange}
              minLength={8}
              required
            />
          </label>

          <div className="settings-form-actions">
            <button
              type="submit"
              className="settings-primary-button"
              disabled={savingPassword}
            >
              <ShieldCheck size={16} />
              {savingPassword ? "Updating..." : "Change Password"}
            </button>
          </div>
        </form>
      </section>

      {/* FORECAST PREFERENCES */}

      <section className="settings-card">
        <div className="settings-card-heading">
          <div className="settings-icon">
            <ChartLine size={21} />
          </div>

          <div>
            <h3>Forecast Preferences</h3>
            <p>Choose your preferred forecast horizon.</p>
          </div>
        </div>

        <div className="settings-form">
          <label>
            Default Forecast Horizon

            <select
              value={preferences.forecastHorizon}
              onChange={(e) =>
                handlePreferenceChange(
                  "forecastHorizon",
                  e.target.value
                )
              }
            >
              <option value="7">7 Days</option>
              <option value="15">15 Days</option>
              <option value="30">30 Days</option>
            </select>
          </label>

          <p className="settings-hint">
            Your preference is saved in this browser.
            All three prediction horizons remain available.
          </p>
        </div>
      </section>

      {/* NOTIFICATIONS */}

      <section className="settings-card">
        <div className="settings-card-heading">
          <div className="settings-icon">
            <Bell size={21} />
          </div>

          <div>
            <h3>Notification Preferences</h3>
            <p>Choose which alerts you want enabled.</p>
          </div>
        </div>

        <div className="notification-settings">
          <label className="notification-option">
            <div>
              <strong>Shipment Alerts</strong>
              <small>Updates related to shipment records.</small>
            </div>

            <input
              type="checkbox"
              checked={preferences.shipmentAlerts}
              onChange={(e) =>
                handlePreferenceChange(
                  "shipmentAlerts",
                  e.target.checked
                )
              }
            />
          </label>

          <label className="notification-option">
            <div>
              <strong>Freight Rate Alerts</strong>
              <small>Notifications for freight rate updates.</small>
            </div>

            <input
              type="checkbox"
              checked={preferences.freightAlerts}
              onChange={(e) =>
                handlePreferenceChange(
                  "freightAlerts",
                  e.target.checked
                )
              }
            />
          </label>

          <label className="notification-option">
            <div>
              <strong>Risk Alerts</strong>
              <small>Notifications related to shipment risks.</small>
            </div>

            <input
              type="checkbox"
              checked={preferences.riskAlerts}
              onChange={(e) =>
                handlePreferenceChange(
                  "riskAlerts",
                  e.target.checked
                )
              }
            />
          </label>
        </div>

        <p className="settings-hint">
          These are saved notification preferences.
          Actual email or push notifications are not configured yet.
        </p>
      </section>

      {/* ABOUT */}

      <section className="settings-card about-card">
        <div className="settings-card-heading">
          <div className="settings-icon">
            <Info size={21} />
          </div>

          <div>
            <h3>About FreightIQ</h3>
            <p>Intelligent Freight Forecasting Platform</p>
          </div>
        </div>

        <div className="about-grid">
          <div>
            <small>Application</small>
            <strong>FreightIQ</strong>
          </div>

          <div>
            <small>Version</small>
            <strong>1.0.0</strong>
          </div>

          <div>
            <small>Frontend</small>
            <strong>React + Vite</strong>
          </div>

          <div>
            <small>Backend</small>
            <strong>FastAPI + Python</strong>
          </div>

          <div>
            <small>Database</small>
            <strong>MySQL</strong>
          </div>

          <div>
            <small>ML Framework</small>
            <strong>Scikit-learn</strong>
          </div>
        </div>
      </section>
    </div>
  );
}

export default SettingsPage;
