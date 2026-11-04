
import { useEffect, useState } from "react";
import { Plus, RefreshCw, Ship, Package, MapPin } from "lucide-react";
import api from "../services/api";
import "./Shipments.css";

const initialForm = {
  origin_port: "",
  destination_port: "",
  cargo_type: "",
  vessel_type: "",
  cargo_quantity: "",
  distance_km: "",
};

function Shipments() {
  const [shipments, setShipments] = useState([]);
  const [form, setForm] = useState(initialForm);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const fetchShipments = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("/shipments/");
      setShipments(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to load shipments. Please login again."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchShipments();
  }, []);

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");

    const payload = {
      origin_port: form.origin_port.trim(),
      destination_port: form.destination_port.trim(),
      cargo_type: form.cargo_type.trim(),
      vessel_type: form.vessel_type,
      cargo_quantity: Number(form.cargo_quantity),
      distance_km: form.distance_km
        ? Number(form.distance_km)
        : null,
    };

    try {
      await api.post("/shipments/", payload);

      setForm(initialForm);
      setShowForm(false);
      setSuccess("Shipment created successfully.");
      await fetchShipments();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Could not create shipment. Please check your inputs."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="shipments-page">
      <div className="shipments-heading">
        <div>
          <p className="eyebrow">FREIGHT MANAGEMENT</p>
          <h2>My Shipments</h2>
          <p className="shipments-subtitle">
            Create and manage your freight shipments.
          </p>
        </div>

        <div className="shipment-actions">
          <button className="refresh-button" onClick={fetchShipments}>
            <RefreshCw size={16} /> Refresh
          </button>
          <button
            className="add-shipment-button"
            onClick={() => {
              setShowForm(!showForm);
              setError("");
              setSuccess("");
            }}
          >
            <Plus size={17} /> Add Shipment
          </button>
        </div>
      </div>

      {success && <div className="shipment-success">{success}</div>}
      {error && <div className="shipment-error">{error}</div>}

      {showForm && (
        <section className="shipment-form-panel">
          <div className="shipment-form-title">
            <Package size={20} />
            <div>
              <h3>New Shipment Details</h3>
              <p>Enter the voyage and cargo information.</p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="shipment-form">
            <label>
              Origin Port
              <input
                name="origin_port"
                value={form.origin_port}
                onChange={handleChange}
                placeholder="e.g. Newcastle"
                minLength={2}
                maxLength={100}
                required
              />
            </label>

            <label>
              Destination Port
              <input
                name="destination_port"
                value={form.destination_port}
                onChange={handleChange}
                placeholder="e.g. Kamarajar"
                minLength={2}
                maxLength={100}
                required
              />
            </label>

            <label>
              Cargo Type
              <input
                name="cargo_type"
                value={form.cargo_type}
                onChange={handleChange}
                placeholder="e.g. Coal"
                minLength={2}
                maxLength={100}
                required
              />
            </label>

            <label>
              Vessel Type
              <select
                name="vessel_type"
                value={form.vessel_type}
                onChange={handleChange}
                required
              >
                <option value="">Select vessel</option>
                <option value="Handysize">Handysize</option>
                <option value="Supramax">Supramax</option>
                <option value="Panamax">Panamax</option>
                <option value="Capesize">Capesize</option>
              </select>
            </label>

            <label>
              Cargo Quantity (MT)
              <input
                type="number"
                name="cargo_quantity"
                value={form.cargo_quantity}
                onChange={handleChange}
                placeholder="e.g. 10000"
                min="0.01"
                step="any"
                required
              />
            </label>

            <label>
              Distance (KM)
              <input
                type="number"
                name="distance_km"
                value={form.distance_km}
                onChange={handleChange}
                placeholder="e.g. 8500"
                min="0.01"
                step="any"
              />
            </label>

            <div className="shipment-form-actions">
              <button
                type="button"
                className="cancel-button"
                onClick={() => setShowForm(false)}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="add-shipment-button"
                disabled={saving}
              >
                {saving ? "Saving..." : "Save Shipment"}
              </button>
            </div>
          </form>
        </section>
      )}

      <section className="shipment-summary">
        <div className="summary-icon"><Ship size={21} /></div>
        <div>
          <small>Total registered shipments</small>
          <h3>{shipments.length}</h3>
        </div>
      </section>

      <section className="shipment-table-panel">
        <div className="shipment-table-heading">
          <div>
            <h3>Shipment Records</h3>
            <p>Your account's saved shipments</p>
          </div>
        </div>

        {loading ? (
          <p className="shipment-message">Loading shipments...</p>
        ) : shipments.length === 0 ? (
          <div className="shipment-empty">
            <Package size={32} />
            <h3>No shipments yet</h3>
            <p>Add your first shipment to get started.</p>
          </div>
        ) : (
          <div className="shipment-table-scroll">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Origin</th>
                  <th>Destination</th>
                  <th>Cargo</th>
                  <th>Vessel</th>
                  <th>Quantity (MT)</th>
                  <th>Distance (KM)</th>
                </tr>
              </thead>
              <tbody>
                {shipments.map((shipment) => (
                  <tr key={shipment.id}>
                    <td className="shipment-record-id">FR-{String(shipment.id).padStart(3, "0")}</td>
                    <td><MapPin size={13} /> {shipment.origin_port}</td>
                    <td>{shipment.destination_port}</td>
                    <td>{shipment.cargo_type}</td>
                    <td>{shipment.vessel_type}</td>
                    <td>{Number(shipment.cargo_quantity).toLocaleString()}</td>
                    <td>
                      {shipment.distance_km
                        ? Number(shipment.distance_km).toLocaleString()
                        : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default Shipments;
