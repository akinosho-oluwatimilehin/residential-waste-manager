import React, { useEffect, useState } from "react";
import { api, extractList } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { Layout } from "../../components/Layout";
import { PickupTimelineModal } from "../../components/PickupTimelineModal";
import { StatusBadge } from "../../components/StatusBadge";
import type {
  Complaint,
  DispatchRun,
  PSPStaff,
  PSPZoneAssignment,
  PickupRequest,
} from "../../types";

export function PSPDashboard() {
  const { user } = useAuth();
  const [pickups, setPickups] = useState<PickupRequest[]>([]);
  const [drivers, setDrivers] = useState<PSPStaff[]>([]);
  const [assignments, setAssignments] = useState<PSPZoneAssignment[]>([]);
  const [runs, setRuns] = useState<DispatchRun[]>([]);
  const [complaints, setComplaints] = useState<Complaint[]>([]);

  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [driverId, setDriverId] = useState("");
  const [zoneId, setZoneId] = useState("");
  const [runDate, setRunDate] = useState(new Date().toISOString().slice(0, 10));
  const [error, setError] = useState("");
  const [timelineId, setTimelineId] = useState<number | null>(null);

  const [drvForm, setDrvForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    vehicle_plate: "",
    driver_license_no: "",
    password: "",
  });
  const [drvMsg, setDrvMsg] = useState("");
  const [replyNotes, setReplyNotes] = useState<Record<number, string>>({});

  const loadData = async () => {
    const [pRes, sRes, aRes, rRes, cRes] = await Promise.all([
      api.get("/pickups/requests/"),
      api.get("/psp/staff/?staff_role=driver"),
      api.get("/psp/zone-assignments/?is_active=true"),
      api.get("/dispatch/runs/"),
      api.get("/complaints/"),
    ]);
    setPickups(extractList<PickupRequest>(pRes.data));
    setDrivers(extractList<PSPStaff>(sRes.data));
    const loadedAssigns = extractList<PSPZoneAssignment>(aRes.data);
    setAssignments(loadedAssigns);
    if (!zoneId && loadedAssigns[0]) setZoneId(String(loadedAssigns[0].zone));
    setRuns(extractList<DispatchRun>(rRes.data));
    setComplaints(extractList<Complaint>(cRes.data));
  };

  useEffect(() => {
    void loadData();
  }, []);

  const togglePickup = (id: number) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const createRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (selectedIds.length === 0) {
      setError("Select at least one pending pickup request.");
      return;
    }
    try {
      await api.post("/dispatch/runs/", {
        driver_id: Number(driverId),
        zone_id: Number(zoneId),
        run_date: runDate,
        pickup_ids: selectedIds,
      });
      setSelectedIds([]);
      await loadData();
    } catch {
      setError("Unable to create dispatch run. Ensure selected pickups match the zone.");
    }
  };

  const registerDriver = async (e: React.FormEvent) => {
    e.preventDefault();
    setDrvMsg("");
    try {
      await api.post("/psp/staff/", drvForm);
      setDrvForm({
        first_name: "",
        last_name: "",
        email: "",
        phone: "",
        vehicle_plate: "",
        driver_license_no: "",
        password: "",
      });
      setDrvMsg("Driver registered successfully.");
      await loadData();
    } catch {
      setDrvMsg("Failed to register driver. Check email uniqueness and password length.");
    }
  };

  const respondComplaint = async (id: number, status: string) => {
    await api.post(`/complaints/${id}/respond/`, {
      status,
      resolution_notes: replyNotes[id] || "",
    });
    await loadData();
  };

  const pendingPickups = pickups.filter((p) => p.status === "pending");

  return (
    <Layout title={`PSP Operations — ${user?.psp_name || "Dispatch Console"}`}>
      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <strong>Allocated Zones (No Overlap):</strong>{" "}
        {assignments.length === 0
          ? "None assigned yet"
          : assignments.map((a) => `${a.zone_name} (${a.lga_name})`).join(", ")}
      </div>

      <div className="grid-2" style={{ marginBottom: "1.25rem" }}>
        <div className="card">
          <h3>Build Dispatch Run</h3>
          {error && <div className="error-box">{error}</div>}
          <form onSubmit={createRun}>
            <label>Allocated Zone</label>
            <select value={zoneId} onChange={(e) => setZoneId(e.target.value)} required>
              {assignments.map((a) => (
                <option key={a.id} value={a.zone}>
                  {a.zone_name} ({a.lga_name})
                </option>
              ))}
            </select>

            <label>Assign Driver</label>
            <select value={driverId} onChange={(e) => setDriverId(e.target.value)} required>
              <option value="">-- Select Driver --</option>
              {drivers.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.first_name} {d.last_name} ({d.vehicle_plate})
                </option>
              ))}
            </select>

            <label>Run Date</label>
            <input
              type="date"
              value={runDate}
              onChange={(e) => setRunDate(e.target.value)}
              required
            />

            <p className="muted">
              Selected pickups: <strong>{selectedIds.length}</strong>
            </p>
            <button type="submit">Dispatch Driver & Compute OSRM Route</button>
          </form>

          <h4 style={{ marginTop: "1.5rem" }}>Zone Pickup Queue</h4>
          {pickups.length === 0 ? (
            <p className="muted">No pickups in your allocated zones.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th />
                  <th>Estate / Unit</th>
                  <th>Status</th>
                  <th>Date</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {pickups.map((p) => (
                  <tr key={p.id}>
                    <td>
                      {p.status === "pending" && (
                        <input
                          type="checkbox"
                          style={{ width: "auto", margin: 0 }}
                          checked={selectedIds.includes(p.id)}
                          onChange={() => togglePickup(p.id)}
                        />
                      )}
                    </td>
                    <td>
                      <strong>{p.estate_name}</strong>
                      <div className="muted">
                        {p.unit_label} ({p.waste_type}, {p.bag_count_est} bags)
                      </div>
                    </td>
                    <td>
                      <StatusBadge status={p.status} />
                    </td>
                    <td>{p.preferred_date}</td>
                    <td>
                      <button className="secondary" onClick={() => setTimelineId(p.id)}>
                        Timeline
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <p className="muted" style={{ marginTop: "0.5rem" }}>
            Pending ready for dispatch: {pendingPickups.length}
          </p>
        </div>

        <div className="card">
          <h3>Active & Recent Dispatch Runs</h3>
          {runs.length === 0 ? (
            <p className="muted">No dispatch runs created yet.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Run</th>
                  <th>Driver & GPS</th>
                  <th>Stops</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.id}>
                    <td>
                      #{r.id} ({r.zone_name})
                      <div className="muted">
                        {r.run_date} · {(r.total_distance_m / 1000).toFixed(1)} km
                      </div>
                    </td>
                    <td>
                      {r.driver_name} ({r.vehicle_plate})
                      {r.current_lat && r.current_lng && (
                        <div className="muted">
                          Pin ({r.location_source}): {r.current_lat}, {r.current_lng}
                        </div>
                      )}
                    </td>
                    <td>{r.stops.length}</td>
                    <td>
                      <StatusBadge status={r.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          <h4 style={{ marginTop: "1.5rem" }}>Register Fleet Driver</h4>
          {drvMsg && <p className="muted">{drvMsg}</p>}
          <form onSubmit={registerDriver}>
            <div className="grid-2" style={{ gap: "0.5rem" }}>
              <input
                placeholder="First Name"
                value={drvForm.first_name}
                onChange={(e) => setDrvForm({ ...drvForm, first_name: e.target.value })}
                required
              />
              <input
                placeholder="Last Name"
                value={drvForm.last_name}
                onChange={(e) => setDrvForm({ ...drvForm, last_name: e.target.value })}
                required
              />
            </div>
            <input
              type="email"
              placeholder="Driver Email"
              value={drvForm.email}
              onChange={(e) => setDrvForm({ ...drvForm, email: e.target.value })}
              required
            />
            <div className="grid-2" style={{ gap: "0.5rem" }}>
              <input
                placeholder="Vehicle Plate (e.g. LAG-123-AA)"
                value={drvForm.vehicle_plate}
                onChange={(e) => setDrvForm({ ...drvForm, vehicle_plate: e.target.value })}
                required
              />
              <input
                placeholder="Driver License No"
                value={drvForm.driver_license_no}
                onChange={(e) => setDrvForm({ ...drvForm, driver_license_no: e.target.value })}
              />
            </div>
            <input
              type="password"
              minLength={8}
              placeholder="Temporary Password (min 8 chars)"
              value={drvForm.password}
              onChange={(e) => setDrvForm({ ...drvForm, password: e.target.value })}
              required
            />
            <button type="submit" className="secondary">
              Add Driver
            </button>
          </form>
        </div>
      </div>

      <div className="card">
        <h3>Zone Complaints & Disputes</h3>
        {complaints.length === 0 ? (
          <p className="muted">No complaints in your allocated zones.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Complaint</th>
                <th>Resident</th>
                <th>Status</th>
                <th>Response / Action</th>
              </tr>
            </thead>
            <tbody>
              {complaints.map((c) => (
                <tr key={c.id}>
                  <td>
                    <strong>{c.subject}</strong>
                    <div className="muted">{c.description}</div>
                  </td>
                  <td>
                    {c.resident_name}
                    <div className="muted">{c.estate_name}</div>
                  </td>
                  <td>
                    <StatusBadge status={c.status} />
                  </td>
                  <td>
                    {c.status !== "closed" ? (
                      <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                        <input
                          placeholder="Resolution note..."
                          value={replyNotes[c.id] ?? c.resolution_notes}
                          onChange={(e) =>
                            setReplyNotes({ ...replyNotes, [c.id]: e.target.value })
                          }
                          style={{ marginBottom: 0, maxWidth: "200px" }}
                        />
                        <button
                          className="secondary"
                          onClick={() => respondComplaint(c.id, "under_review")}
                        >
                          Review
                        </button>
                        <button onClick={() => respondComplaint(c.id, "resolved")}>
                          Resolve
                        </button>
                        <button
                          className="danger"
                          onClick={() => respondComplaint(c.id, "escalated")}
                        >
                          Escalate
                        </button>
                      </div>
                    ) : (
                      <span className="muted">{c.resolution_notes || "Closed"}</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <PickupTimelineModal pickupId={timelineId} onClose={() => setTimelineId(null)} />
    </Layout>
  );
}
