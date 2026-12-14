import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, extractList } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { Layout } from "../../components/Layout";
import { PickupTimelineModal } from "../../components/PickupTimelineModal";
import { StatusBadge } from "../../components/StatusBadge";
import type { PickupRequest } from "../../types";

const ACTIVE_STATUSES = new Set(["pending", "assigned", "en_route", "arrived"]);

export function ResidentDashboard() {
  const { user } = useAuth();
  const [pickups, setPickups] = useState<PickupRequest[]>([]);
  const [timelineId, setTimelineId] = useState<number | null>(null);

  const [wasteType, setWasteType] = useState("general");
  const [bagCount, setBagCount] = useState(2);
  const [preferredDate, setPreferredDate] = useState(
    new Date(Date.now() + 86400000).toISOString().slice(0, 10)
  );
  const [timeWindow, setTimeWindow] = useState("08:00-12:00");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadPickups = async () => {
    const res = await api.get("/pickups/requests/");
    setPickups(extractList<PickupRequest>(res.data));
  };

  useEffect(() => {
    void loadPickups();
  }, []);

  const submitRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await api.post("/pickups/requests/", {
        waste_type: wasteType,
        bag_count_est: Number(bagCount),
        preferred_date: preferredDate,
        time_window: timeWindow,
        notes,
      });
      setNotes("");
      await loadPickups();
    } catch {
      setError("Failed to submit pickup request.");
    } finally {
      setSubmitting(false);
    }
  };

  const cancelPickup = async (id: number) => {
    await api.post(`/pickups/requests/${id}/cancel/`, { reason: "Cancelled by resident" });
    await loadPickups();
  };

  const activePickups = pickups.filter((p) => ACTIVE_STATUSES.has(p.status));

  return (
    <Layout title="Request Waste Pickup">
      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <strong>Estate:</strong> {user?.estate_name || "Unassigned"} &nbsp;|&nbsp;{" "}
        <strong>Zone:</strong> {user?.zone_name || "-"} &nbsp;|&nbsp;{" "}
        <strong>Unit:</strong> {user?.unit_label || "-"} &nbsp;|&nbsp;{" "}
        <strong>Zone PSP:</strong> {user?.zone_psp_name || "No PSP assigned yet"}
      </div>

      <div className="grid-2">
        <div className="card">
          <h3>New Pickup Request</h3>
          <p className="muted">
            Routed exclusively to your zone PSP:{" "}
            <strong>{user?.zone_psp_name || "Pending zone assignment"}</strong>
          </p>
          {error && <div className="error-box">{error}</div>}
          <form onSubmit={submitRequest}>
            <label>Waste Category</label>
            <select value={wasteType} onChange={(e) => setWasteType(e.target.value)}>
              <option value="general">General Household Waste</option>
              <option value="recyclable">Recyclables (Plastics / Cans / Paper)</option>
              <option value="organic">Organic / Food Waste</option>
              <option value="bulky">Bulky Waste</option>
            </select>

            <label>Estimated Bags</label>
            <input
              type="number"
              min={1}
              max={50}
              value={bagCount}
              onChange={(e) => setBagCount(Number(e.target.value))}
            />

            <label>Preferred Pickup Date</label>
            <input
              type="date"
              value={preferredDate}
              onChange={(e) => setPreferredDate(e.target.value)}
              required
            />

            <label>Time Window</label>
            <select value={timeWindow} onChange={(e) => setTimeWindow(e.target.value)}>
              <option value="08:00-12:00">Morning (08:00 - 12:00)</option>
              <option value="12:00-16:00">Afternoon (12:00 - 16:00)</option>
              <option value="16:00-18:00">Late Afternoon (16:00 - 18:00)</option>
            </select>

            <label>Pickup Instructions / Gate Notes</label>
            <textarea
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g., Bags placed beside the main gatehouse"
            />

            <button type="submit" disabled={submitting}>
              {submitting ? "Submitting..." : "Submit Pickup Request"}
            </button>
          </form>
        </div>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h3 style={{ margin: 0 }}>Active Pickups</h3>
            <Link to="/resident/pickups" className="muted">
              View Previous Pickups &rarr;
            </Link>
          </div>
          {activePickups.length === 0 ? (
            <p className="muted" style={{ marginTop: "1rem" }}>
              No active pickups. Submit a request or check your{" "}
              <Link to="/resident/pickups">Previous Pickups</Link>.
            </p>
          ) : (
            <table style={{ marginTop: "0.75rem" }}>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Type</th>
                  <th>PSP</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {activePickups.map((p) => (
                  <tr key={p.id}>
                    <td>
                      #{p.id} · {p.preferred_date}
                      <div className="muted">{p.time_window}</div>
                    </td>
                    <td>
                      {p.waste_type} ({p.bag_count_est} bags)
                    </td>
                    <td>{p.psp_name || "Pending zone PSP"}</td>
                    <td>
                      <StatusBadge status={p.status} />
                    </td>
                    <td style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap" }}>
                      <button className="secondary" onClick={() => setTimelineId(p.id)}>
                        Timeline
                      </button>
                      {(p.status === "pending" || p.status === "assigned") && (
                        <button className="danger" onClick={() => cancelPickup(p.id)}>
                          Cancel
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      <PickupTimelineModal pickupId={timelineId} onClose={() => setTimelineId(null)} />
    </Layout>
  );
}
