import React, { useEffect, useState } from "react";
import { api, extractList } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { Layout } from "../../components/Layout";
import type { Estate } from "../../types";

export function ResidentProfilePage() {
  const { user, refreshMe } = useAuth();
  const [estates, setEstates] = useState<Estate[]>([]);
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    estate_id: "",
    unit_label: "",
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    api.get("/zones/estates/").then((res) => setEstates(extractList<Estate>(res.data)));
  }, []);

  useEffect(() => {
    if (!user) return;
    setForm({
      first_name: user.first_name || "",
      last_name: user.last_name || "",
      email: user.email || "",
      phone: user.phone || "",
      estate_id: user.estate_id ? String(user.estate_id) : "",
      unit_label: user.unit_label || "",
    });
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      await api.patch("/auth/me/", {
        first_name: form.first_name,
        last_name: form.last_name,
        email: form.email,
        phone: form.phone,
        estate_id: form.estate_id ? Number(form.estate_id) : undefined,
        unit_label: form.unit_label,
      });
      await refreshMe();
      setSuccess("Profile and address details saved.");
    } catch {
      setError("Could not save profile. Ensure email is unique and fields are valid.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Layout title="Resident Profile & Verification">
      <div className="grid-2">
        <div className="card">
          <h3>Contact & Household Address</h3>
          {error && <div className="error-box">{error}</div>}
          {success && (
            <p style={{ color: "#0f766e", fontWeight: 600, fontSize: "0.9rem" }}>{success}</p>
          )}
          <form onSubmit={handleSave}>
            <div className="grid-2" style={{ gap: "0.75rem" }}>
              <div>
                <label>First Name</label>
                <input
                  value={form.first_name}
                  onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                  required
                />
              </div>
              <div>
                <label>Last Name</label>
                <input
                  value={form.last_name}
                  onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                  required
                />
              </div>
            </div>

            <label>Email Address</label>
            <input
              type="email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              required
            />

            <label>Phone Number</label>
            <input
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              placeholder="+2348000000000"
            />

            <label>Lagos Estate</label>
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

            <label>House / Plot / Flat Address</label>
            <input
              value={form.unit_label}
              onChange={(e) => setForm({ ...form, unit_label: e.target.value })}
              placeholder="e.g., Block 4, Flat 2"
              required
            />

            <button type="submit" disabled={saving}>
              {saving ? "Saving..." : "Save Profile Changes"}
            </button>
          </form>
        </div>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h3 style={{ margin: 0 }}>Identity & Location Verification</h3>
            <span className="badge badge-pending">Coming Soon</span>
          </div>
          <p className="muted" style={{ marginTop: "0.6rem" }}>
            Identity and residency verification will be enabled in a later milestone. Once active,
            you will be able to verify your household identity and pin your exact pickup gate
            coordinates here.
          </p>

          <div
            style={{
              border: "1px dashed var(--border)",
              borderRadius: "10px",
              padding: "1rem",
              marginTop: "1rem",
              background: "#fafcfb",
            }}
          >
            <label>Identity / Residency Proof Type</label>
            <select disabled value="">
              <option>LAWMA / Utility Bill / Estate Gate Pass (Pending)</option>
            </select>

            <label>Document / Estate Pass Reference</label>
            <input disabled placeholder="Verification workflow not enabled yet" />

            <label>Location Verification Pin</label>
            <input disabled value="No verified household location yet" />

            <button type="button" disabled>
              Submit for Verification (Coming Soon)
            </button>
          </div>
        </div>
      </div>
    </Layout>
  );
}
