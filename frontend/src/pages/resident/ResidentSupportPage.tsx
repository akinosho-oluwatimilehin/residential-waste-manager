import React, { useEffect, useState } from "react";
import { api, extractList } from "../../api/client";
import { Layout } from "../../components/Layout";
import { StatusBadge } from "../../components/StatusBadge";
import type { Complaint, PickupRequest } from "../../types";

export function ResidentSupportPage() {
  const [pickups, setPickups] = useState<PickupRequest[]>([]);
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [cPickupId, setCPickupId] = useState("");
  const [cCategory, setCCategory] = useState("missed_pickup");
  const [cSubject, setCSubject] = useState("");
  const [cDescription, setCDescription] = useState("");
  const [cError, setCError] = useState("");
  const [cSuccess, setCSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    const [pRes, cRes] = await Promise.all([
      api.get("/pickups/requests/"),
      api.get("/complaints/"),
    ]);
    setPickups(extractList<PickupRequest>(pRes.data));
    setComplaints(extractList<Complaint>(cRes.data));
  };

  useEffect(() => {
    void loadData();
  }, []);

  const submitComplaint = async (e: React.FormEvent) => {
    e.preventDefault();
    setCError("");
    setCSuccess("");
    setSubmitting(true);
    try {
      await api.post("/complaints/", {
        pickup_request: cPickupId ? Number(cPickupId) : null,
        category: cCategory,
        subject: cSubject,
        description: cDescription,
      });
      setCPickupId("");
      setCSubject("");
      setCDescription("");
      setCSuccess("Your complaint has been logged and routed to your zone PSP & Admin.");
      await loadData();
    } catch {
      setCError("Failed to submit complaint. Please check the form and try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout title="Support & Complaints">
      <div className="grid-2">
        <div className="card">
          <h3>Lodge a Complaint or Dispute</h3>
          <p className="muted">
            Report missed pickups, late collections, driver issues, or service disputes.
          </p>
          {cError && <div className="error-box">{cError}</div>}
          {cSuccess && (
            <p style={{ color: "#0f766e", fontWeight: 600, fontSize: "0.9rem" }}>{cSuccess}</p>
          )}
          <form onSubmit={submitComplaint}>
            <label>Related Pickup (optional)</label>
            <select value={cPickupId} onChange={(e) => setCPickupId(e.target.value)}>
              <option value="">-- General zone / PSP issue --</option>
              {pickups.map((p) => (
                <option key={p.id} value={p.id}>
                  Pickup #{p.id} ({p.preferred_date} — {p.status})
                </option>
              ))}
            </select>

            <label>Category</label>
            <select value={cCategory} onChange={(e) => setCCategory(e.target.value)}>
              <option value="missed_pickup">Missed Pickup</option>
              <option value="late_collection">Late Collection</option>
              <option value="driver_conduct">Driver Conduct</option>
              <option value="billing_dispute">Service / Billing Dispute</option>
              <option value="other">Other</option>
            </select>

            <label>Subject</label>
            <input
              value={cSubject}
              onChange={(e) => setCSubject(e.target.value)}
              placeholder="Short summary of your issue"
              required
            />

            <label>Description</label>
            <textarea
              rows={4}
              value={cDescription}
              onChange={(e) => setCDescription(e.target.value)}
              placeholder="Provide details such as date, time window, or gate access notes..."
              required
            />

            <button type="submit" disabled={submitting}>
              {submitting ? "Submitting..." : "Submit Complaint"}
            </button>
          </form>
        </div>

        <div className="card">
          <h3>My Support Tickets</h3>
          {complaints.length === 0 ? (
            <p className="muted">You have not lodged any complaints yet.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Ticket</th>
                  <th>PSP</th>
                  <th>Status</th>
                  <th>Resolution Notes</th>
                </tr>
              </thead>
              <tbody>
                {complaints.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <strong>#{c.id} · {c.subject}</strong>
                      <div className="muted">
                        {c.category.replace("_", " ")} ·{" "}
                        {new Date(c.created_at).toLocaleDateString()}
                      </div>
                    </td>
                    <td>{c.psp_name || "-"}</td>
                    <td>
                      <StatusBadge status={c.status} />
                    </td>
                    <td className="muted">{c.resolution_notes || "Awaiting review"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </Layout>
  );
}
