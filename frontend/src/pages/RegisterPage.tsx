import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, extractList } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import type { Estate } from "../types";

export function RegisterPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [estates, setEstates] = useState<Estate[]>([]);
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    password: "",
    estate_id: "",
    unit_label: "",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api
      .get("/zones/estates/")
      .then((res) => setEstates(extractList<Estate>(res.data)))
      .catch(() => setError("Could not load Lagos estates. Is the API running?"));
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await api.post("/auth/register/", {
        ...form,
        estate_id: Number(form.estate_id),
      });
      await login(form.email, form.password);
      navigate("/resident");
    } catch {
      setError("Registration failed. Check your details and try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell card">
      <h2>Resident Registration</h2>
      <p className="muted">Select your Lagos estate to request household waste pickups.</p>
      {error && <div className="error-box">{error}</div>}
      <form onSubmit={handleSubmit}>
        <label>First Name</label>
        <input
          value={form.first_name}
          onChange={(e) => setForm({ ...form, first_name: e.target.value })}
          required
        />
        <label>Last Name</label>
        <input
          value={form.last_name}
          onChange={(e) => setForm({ ...form, last_name: e.target.value })}
          required
        />
        <label>Email</label>
        <input
          type="email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          required
        />
        <label>Phone</label>
        <input
          value={form.phone}
          onChange={(e) => setForm({ ...form, phone: e.target.value })}
          placeholder="+234..."
        />
        <label>Estate</label>
        <select
          value={form.estate_id}
          onChange={(e) => setForm({ ...form, estate_id: e.target.value })}
          required
        >
          <option value="">-- Select Estate --</option>
          {estates.map((est) => (
            <option key={est.id} value={est.id}>
              {est.name} ({est.lga_name} / {est.zone_name})
            </option>
          ))}
        </select>
        <label>House / Flat / Plot</label>
        <input
          value={form.unit_label}
          onChange={(e) => setForm({ ...form, unit_label: e.target.value })}
          placeholder="e.g., Block 4, Flat 2"
          required
        />
        <label>Password (min 8 chars)</label>
        <input
          type="password"
          minLength={8}
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
          required
        />
        <button type="submit" disabled={submitting} style={{ width: "100%" }}>
          {submitting ? "Creating account..." : "Register"}
        </button>
      </form>
      <p className="muted" style={{ marginTop: "1rem" }}>
        Already registered? <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}
