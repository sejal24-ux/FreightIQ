
import { useState } from "react";
import { Ship, Mail, Lock, User, ArrowRight } from "lucide-react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import "./Login.css";

function Login() {
  const navigate = useNavigate();

  const [isRegister, setIsRegister] = useState(false);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      if (isRegister) {
        await api.post("/auth/register", form);
      }

      const response = await api.post("/auth/login", {
        email: form.email,
        password: form.password,
      });

      localStorage.setItem(
        "freightiq_token",
        response.data.access_token
      );

      navigate("/dashboard");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Something went wrong. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-brand">
        <div className="login-logo"><Ship size={28} /></div>
        <h1>Freight<span>IQ</span></h1>
        <p>INTELLIGENT LOGISTICS PLATFORM</p>

        <div className="login-message">
          <h2>Smarter freight decisions start here.</h2>
          <p>
            Forecast freight rates, optimize vessel chartering
            and assess voyage risks with intelligent analytics.
          </p>
        </div>
        <div className="login-footer">
          Intelligent Freight Forecasting & Optimization
        </div>
      </div>

      <div className="login-form-section">
        <div className="login-form-container">
          <div className="mobile-brand">
            <Ship size={24} /> FreightIQ
          </div>

          <p className="form-eyebrow">
            {isRegister ? "CREATE YOUR ACCOUNT" : "WELCOME BACK"}
          </p>

          <h2>{isRegister ? "Create account" : "Sign in to FreightIQ"}</h2>
          <p className="form-subtitle">
            {isRegister
              ? "Register to start managing your shipments."
              : "Enter your credentials to access your workspace."}
          </p>

          <form onSubmit={handleSubmit}>
            {isRegister && (
              <label>
                Full name
                <div className="login-input">
                  <User size={18} />
                  <input
                    name="full_name"
                    value={form.full_name}
                    onChange={handleChange}
                    placeholder="Enter your full name"
                    minLength={2}
                    maxLength={100}
                    required
                  />
                </div>
              </label>
            )}

            <label>
              Email address
              <div className="login-input">
                <Mail size={18} />
                <input
                  type="email"
                  name="email"
                  value={form.email}
                  onChange={handleChange}
                  placeholder="you@example.com"
                  required
                />
              </div>
            </label>

            <label>
              Password
              <div className="login-input">
                <Lock size={18} />
                <input
                  type="password"
                  name="password"
                  value={form.password}
                  onChange={handleChange}
                  placeholder="Enter your password"
                  minLength={isRegister ? 8 : undefined}
                  required
                />
              </div>
            </label>

            {error && <div className="login-error">{error}</div>}

            <button className="login-submit" type="submit" disabled={loading}>
              {loading
                ? "Please wait..."
                : isRegister
                  ? "Create account"
                  : "Sign in"}
              <ArrowRight size={18} />
            </button>
          </form>

          <div className="login-switch">
            {isRegister ? "Already have an account?" : "New to FreightIQ?"}
            <button
              type="button"
              onClick={() => {
                setIsRegister(!isRegister);
                setError("");
              }}
            >
              {isRegister ? "Sign in" : "Create account"}
            </button>
          </div>

          <p className="login-legal">
            Secure access to your freight intelligence workspace.
          </p>
        </div>
      </div>
    </div>
  );
}

export default Login;
