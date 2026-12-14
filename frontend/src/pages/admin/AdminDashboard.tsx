import React, { useEffect, useState } from "react";
import { api, extractList } from "../../api/client";
import { Layout } from "../../components/Layout";
import { PickupTimelineModal } from "../../components/PickupTimelineModal";
import { StatusBadge } from "../../components/StatusBadge";
import type {
  AuditLog,
  Complaint,
  Estate,
  LGA,
  MonitoringReport,
  PSPCompany,
  PSPZoneAssignment,
  PickupRequest,
  Zone,
} from "../../types";

type AdminTab = "overview" | "zones" | "complaints" | "reports";

export function AdminDashboard() {
  const [tab, setTab] = useState<AdminTab>("overview");
  const [pickups, setPickups] = useState<PickupRequest[]>([]);
  const [lgas, setLgas] = useState<LGA[]>([]);
  const [zones, setZones] = useState<Zone[]>([]);
  const [estates, setEstates] = useState<Estate[]>([]);
  const [psps, setPsps] = useState<PSPCompany[]>([]);
  const [assignments, setAssignments] = useState<PSPZoneAssignment[]>([]);
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [report, setReport] = useState<MonitoringReport | null>(null);
  const [timelineId, setTimelineId] = useState<number | null>(null);

  // Forms for Zone & PSP management
  const [lgaForm, setLgaForm] = useState({ name: "", code: "" });
  const [zoneForm, setZoneForm] = useState({ lga: "", name: "", code: "" });
  const [estateForm, setEstateForm] = useState({
    zone: "",
    name: "",
    address: "",
    center_lat: "6.450000",
    center_lng: "3.450000",
  });
  const [pspForm, setPspForm] = useState({
    name: "",
    lawma_license_no: "",
    contact_phone: "",
    contact_email: "",
  });
  const [assignForm, setAssignForm] = useState({
    psp: "",
    zone: "",
    effective_from: new Date().toISOString().slice(0, 10),
  });
  const [zoneError, setZoneError] = useState("");
  const [zoneSuccess, setZoneSuccess] = useState("");

  // Complaint notes & report filters
  const [adminNotes, setAdminNotes] = useState<Record<number, string>>({});
  const [filters, setFilters] = useState({ date_from: "", date_to: "", zone: "", psp: "" });

  const loadAll = async () => {
    const [pRes, lgaRes, zRes, eRes, pspRes, aRes, cRes, logRes, repRes] = await Promise.all([
      api.get("/pickups/requests/"),
      api.get("/zones/lgas/"),
      api.get("/zones/zones/"),
      api.get("/zones/estates/"),
      api.get("/psp/companies/"),
      api.get("/psp/zone-assignments/"),
      api.get("/complaints/"),
      api.get("/audit/logs/"),
      api.get<MonitoringReport>("/audit/reports/"),
    ]);
    setPickups(extractList<PickupRequest>(pRes.data));
    setLgas(extractList<LGA>(lgaRes.data));
    setZones(extractList<Zone>(zRes.data));
    setEstates(extractList<Estate>(eRes.data));
    setPsps(extractList<PSPCompany>(pspRes.data));
    setAssignments(extractList<PSPZoneAssignment>(aRes.data));
    setComplaints(extractList<Complaint>(cRes.data));
    setLogs(extractList<AuditLog>(logRes.data));
    setReport(repRes.data);
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const loadReport = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const params = new URLSearchParams();
    if (filters.date_from) params.set("date_from", filters.date_from);
    if (filters.date_to) params.set("date_to", filters.date_to);
    if (filters.zone) params.set("zone", filters.zone);
    if (filters.psp) params.set("psp", filters.psp);
    const res = await api.get<MonitoringReport>(`/audit/reports/?${params.toString()}`);
    setReport(res.data);
  };

  const downloadCsv = async () => {
    const params = new URLSearchParams();
    if (filters.date_from) params.set("date_from", filters.date_from);
    if (filters.date_to) params.set("date_to", filters.date_to);
    if (filters.zone) params.set("zone", filters.zone);
    if (filters.psp) params.set("psp", filters.psp);
    const res = await api.get(`/audit/reports/export/?${params.toString()}`, {
      responseType: "blob",
    });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", "lagos_waste_report.csv");
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  };

  const handleAssignZone = async (e: React.FormEvent) => {
    e.preventDefault();
    setZoneError("");
    setZoneSuccess("");
    try {
      await api.post("/psp/zone-assignments/", {
        psp: Number(assignForm.psp),
        zone: Number(assignForm.zone),
        effective_from: assignForm.effective_from,
        is_active: true,
      });
      setZoneSuccess("Zone assigned to PSP.");
      await loadAll();
    } catch (err: unknown) {
      const data = (err as { response?: { data?: unknown } })?.response?.data;
      setZoneError(
        typeof data === "object" && data !== null
          ? JSON.stringify(data)
          : "Zone assignment failed (check territorial overlap)."
      );
    }
  };

  const toggleAssignmentActive = async (a: PSPZoneAssignment) => {
    setZoneError("");
    try {
      await api.patch(`/psp/zone-assignments/${a.id}/`, { is_active: !a.is_active });
      await loadAll();
    } catch (err: unknown) {
      const data = (err as { response?: { data?: unknown } })?.response?.data;
      setZoneError(JSON.stringify(data || "Could not update assignment."));
    }
  };

  const handleComplaintAction = async (id: number, status: string) => {
    await api.post(`/complaints/${id}/respond/`, {
      status,
      resolution_notes: adminNotes[id] || "",
    });
    await loadAll();
  };

  return (
    <Layout title="Admin Operations, Zones & Monitoring">
      <div className="tabs">
        <button
          className={`tab-btn ${tab === "overview" ? "active" : ""}`}
          onClick={() => setTab("overview")}
        >
          Overview & Pickups
        </button>
        <button
          className={`tab-btn ${tab === "zones" ? "active" : ""}`}
          onClick={() => setTab("zones")}
        >
          Zones & PSP Allocation
        </button>
        <button
          className={`tab-btn ${tab === "complaints" ? "active" : ""}`}
          onClick={() => setTab("complaints")}
        >
          Complaints ({complaints.filter((c) => c.status !== "closed").length} active)
        </button>
        <button
          className={`tab-btn ${tab === "reports" ? "active" : ""}`}
          onClick={() => setTab("reports")}
        >
          Monitoring Reports & Audit Logs
        </button>
      </div>

      {tab === "overview" && (
        <>
          <div className="stats-row">
            <div className="card">
              <div className="muted">Total Pickups</div>
              <h2 style={{ margin: "0.25rem 0 0" }}>{report?.total_pickups ?? 0}</h2>
            </div>
            <div className="card">
              <div className="muted">Completion Rate</div>
              <h2 style={{ margin: "0.25rem 0 0" }}>{report?.completion_rate_pct ?? 0}%</h2>
            </div>
            <div className="card">
              <div className="muted">Estates / Zones</div>
              <h2 style={{ margin: "0.25rem 0 0" }}>
                {estates.length} / {zones.length}
              </h2>
            </div>
            <div className="card">
              <div className="muted">Complaints</div>
              <h2 style={{ margin: "0.25rem 0 0" }}>{report?.complaints_total ?? 0}</h2>
            </div>
          </div>

          <div className="card">
            <h3>All Pickup Requests</h3>
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Estate / Zone</th>
                  <th>PSP</th>
                  <th>Date</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {pickups.map((p) => (
                  <tr key={p.id}>
                    <td>#{p.id}</td>
                    <td>
                      {p.estate_name}
                      <div className="muted">
                        {p.zone_name} ({p.lga_name})
                      </div>
                    </td>
                    <td>{p.psp_name || "-"}</td>
                    <td>{p.preferred_date}</td>
                    <td>
                      <StatusBadge status={p.status} />
                    </td>
                    <td>
                      <button className="secondary" onClick={() => setTimelineId(p.id)}>
                        Timeline
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === "zones" && (
        <div className="grid-2">
          <div className="card">
            <h3>Assign PSP to Zone (No Overlap Enforced)</h3>
            {zoneError && <div className="error-box">{zoneError}</div>}
            {zoneSuccess && <p style={{ color: "#0f766e", fontWeight: 600 }}>{zoneSuccess}</p>}
            <form onSubmit={handleAssignZone}>
              <label>PSP Company</label>
              <select
                value={assignForm.psp}
                onChange={(e) => setAssignForm({ ...assignForm, psp: e.target.value })}
                required
              >
                <option value="">-- Select PSP --</option>
                {psps.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>

              <label>Lagos Zone</label>
              <select
                value={assignForm.zone}
                onChange={(e) => setAssignForm({ ...assignForm, zone: e.target.value })}
                required
              >
                <option value="">-- Select Zone --</option>
                {zones.map((z) => (
                  <option key={z.id} value={z.id}>
                    {z.name} ({z.lga_name})
                  </option>
                ))}
              </select>

              <label>Effective From</label>
              <input
                type="date"
                value={assignForm.effective_from}
                onChange={(e) =>
                  setAssignForm({ ...assignForm, effective_from: e.target.value })
                }
                required
              />
              <button type="submit">Assign Zone to PSP</button>
            </form>

            <h4 style={{ marginTop: "1.5rem" }}>Current Zone Allocations</h4>
            <table>
              <thead>
                <tr>
                  <th>Zone</th>
                  <th>PSP</th>
                  <th>Active</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {assignments.map((a) => (
                  <tr key={a.id}>
                    <td>
                      {a.zone_name}
                      <div className="muted">{a.lga_name}</div>
                    </td>
                    <td>{a.psp_name}</td>
                    <td>{a.is_active ? "Yes" : "Inactive"}</td>
                    <td>
                      <button className="secondary" onClick={() => toggleAssignmentActive(a)}>
                        {a.is_active ? "Deactivate" : "Reactivate"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card">
            <h3>Add LGA, Zone, Estate, or PSP</h3>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.post("/zones/lgas/", lgaForm);
                setLgaForm({ name: "", code: "" });
                await loadAll();
              }}
              style={{ marginBottom: "1rem" }}
            >
              <label>New LGA</label>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <input
                  placeholder="Name (e.g. Kosofe)"
                  value={lgaForm.name}
                  onChange={(e) => setLgaForm({ ...lgaForm, name: e.target.value })}
                  required
                />
                <input
                  placeholder="Code (KOSOFE)"
                  value={lgaForm.code}
                  onChange={(e) => setLgaForm({ ...lgaForm, code: e.target.value })}
                  required
                />
                <button type="submit">Add</button>
              </div>
            </form>

            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.post("/zones/zones/", { ...zoneForm, lga: Number(zoneForm.lga) });
                setZoneForm({ lga: "", name: "", code: "" });
                await loadAll();
              }}
              style={{ marginBottom: "1rem" }}
            >
              <label>New Collection Zone</label>
              <select
                value={zoneForm.lga}
                onChange={(e) => setZoneForm({ ...zoneForm, lga: e.target.value })}
                required
              >
                <option value="">-- Select LGA --</option>
                {lgas.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.name}
                  </option>
                ))}
              </select>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <input
                  placeholder="Zone Name"
                  value={zoneForm.name}
                  onChange={(e) => setZoneForm({ ...zoneForm, name: e.target.value })}
                  required
                />
                <input
                  placeholder="Code"
                  value={zoneForm.code}
                  onChange={(e) => setZoneForm({ ...zoneForm, code: e.target.value })}
                  required
                />
                <button type="submit">Add</button>
              </div>
            </form>

            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.post("/zones/estates/", { ...estateForm, zone: Number(estateForm.zone) });
                setEstateForm({
                  zone: "",
                  name: "",
                  address: "",
                  center_lat: "6.450000",
                  center_lng: "3.450000",
                });
                await loadAll();
              }}
              style={{ marginBottom: "1rem" }}
            >
              <label>New Estate</label>
              <select
                value={estateForm.zone}
                onChange={(e) => setEstateForm({ ...estateForm, zone: e.target.value })}
                required
              >
                <option value="">-- Select Zone --</option>
                {zones.map((z) => (
                  <option key={z.id} value={z.id}>
                    {z.name}
                  </option>
                ))}
              </select>
              <input
                placeholder="Estate Name"
                value={estateForm.name}
                onChange={(e) => setEstateForm({ ...estateForm, name: e.target.value })}
                required
              />
              <input
                placeholder="Street Address"
                value={estateForm.address}
                onChange={(e) => setEstateForm({ ...estateForm, address: e.target.value })}
                required
              />
              <button type="submit">Add Estate</button>
            </form>

            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.post("/psp/companies/", pspForm);
                setPspForm({
                  name: "",
                  lawma_license_no: "",
                  contact_phone: "",
                  contact_email: "",
                });
                await loadAll();
              }}
            >
              <label>Register PSP Company</label>
              <input
                placeholder="Company Name"
                value={pspForm.name}
                onChange={(e) => setPspForm({ ...pspForm, name: e.target.value })}
                required
              />
              <input
                placeholder="LAWMA License No"
                value={pspForm.lawma_license_no}
                onChange={(e) => setPspForm({ ...pspForm, lawma_license_no: e.target.value })}
                required
              />
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <input
                  placeholder="Phone"
                  value={pspForm.contact_phone}
                  onChange={(e) => setPspForm({ ...pspForm, contact_phone: e.target.value })}
                  required
                />
                <input
                  type="email"
                  placeholder="Email"
                  value={pspForm.contact_email}
                  onChange={(e) => setPspForm({ ...pspForm, contact_email: e.target.value })}
                  required
                />
              </div>
              <button type="submit">Create PSP</button>
            </form>
          </div>
        </div>
      )}

      {tab === "complaints" && (
        <div className="card">
          <h3>Complaints & Disputes Oversight</h3>
          {complaints.length === 0 ? (
            <p className="muted">No complaints recorded.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Complaint</th>
                  <th>Zone / PSP</th>
                  <th>Status</th>
                  <th>Admin Action</th>
                </tr>
              </thead>
              <tbody>
                {complaints.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <strong>{c.subject}</strong> ({c.category})
                      <div className="muted">{c.description}</div>
                    </td>
                    <td>
                      {c.zone_name}
                      <div className="muted">{c.psp_name || "No PSP"}</div>
                    </td>
                    <td>
                      <StatusBadge status={c.status} />
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                        <input
                          placeholder="Resolution / admin notes..."
                          value={adminNotes[c.id] ?? c.resolution_notes}
                          onChange={(e) =>
                            setAdminNotes({ ...adminNotes, [c.id]: e.target.value })
                          }
                          style={{ marginBottom: 0, maxWidth: "200px" }}
                        />
                        <button
                          className="secondary"
                          onClick={() => handleComplaintAction(c.id, "under_review")}
                        >
                          Review
                        </button>
                        <button onClick={() => handleComplaintAction(c.id, "resolved")}>
                          Resolve
                        </button>
                        <button
                          className="danger"
                          onClick={() => handleComplaintAction(c.id, "closed")}
                        >
                          Close
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {tab === "reports" && (
        <>
          <div className="card" style={{ marginBottom: "1.25rem" }}>
            <h3>Monitoring Reports</h3>
            <form
              onSubmit={loadReport}
              style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "0.6rem", alignItems: "end" }}
            >
              <div>
                <label>From Date</label>
                <input
                  type="date"
                  value={filters.date_from}
                  onChange={(e) => setFilters({ ...filters, date_from: e.target.value })}
                />
              </div>
              <div>
                <label>To Date</label>
                <input
                  type="date"
                  value={filters.date_to}
                  onChange={(e) => setFilters({ ...filters, date_to: e.target.value })}
                />
              </div>
              <div>
                <label>Zone</label>
                <select
                  value={filters.zone}
                  onChange={(e) => setFilters({ ...filters, zone: e.target.value })}
                >
                  <option value="">All Zones</option>
                  {zones.map((z) => (
                    <option key={z.id} value={z.id}>
                      {z.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label>PSP</label>
                <select
                  value={filters.psp}
                  onChange={(e) => setFilters({ ...filters, psp: e.target.value })}
                >
                  <option value="">All PSPs</option>
                  {psps.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </div>
              <div style={{ display: "flex", gap: "0.5rem", marginBottom: "0.85rem" }}>
                <button type="submit">Apply Filter</button>
                <button type="button" className="secondary" onClick={downloadCsv}>
                  Export CSV
                </button>
              </div>
            </form>

            {report && (
              <div className="grid-2" style={{ marginTop: "1rem" }}>
                <div>
                  <h4>Performance by Zone</h4>
                  <table>
                    <thead>
                      <tr>
                        <th>Zone</th>
                        <th>Total</th>
                        <th>Collected</th>
                        <th>Pending</th>
                        <th>Skipped</th>
                      </tr>
                    </thead>
                    <tbody>
                      {report.by_zone.map((z) => (
                        <tr key={z.zone_id}>
                          <td>{z.zone__name}</td>
                          <td>{z.total}</td>
                          <td>{z.collected}</td>
                          <td>{z.pending}</td>
                          <td>{z.skipped}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div>
                  <h4>Performance by PSP</h4>
                  <table>
                    <thead>
                      <tr>
                        <th>PSP</th>
                        <th>Total</th>
                        <th>Collected</th>
                        <th>Pending</th>
                        <th>Skipped</th>
                      </tr>
                    </thead>
                    <tbody>
                      {report.by_psp.map((p, idx) => (
                        <tr key={p.psp_id ?? `none-${idx}`}>
                          <td>{p.psp__name || "Unassigned"}</td>
                          <td>{p.total}</td>
                          <td>{p.collected}</td>
                          <td>{p.pending}</td>
                          <td>{p.skipped}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>

          <div className="card">
            <h3>Immutable Audit Logs</h3>
            <table>
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Actor</th>
                  <th>Action</th>
                  <th>Entity</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((log) => (
                  <tr key={log.id}>
                    <td className="muted">{new Date(log.created_at).toLocaleString()}</td>
                    <td>{log.actor_email || "System"}</td>
                    <td>
                      <code>{log.action}</code>
                    </td>
                    <td>
                      {log.entity_type} #{log.entity_id}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      <PickupTimelineModal pickupId={timelineId} onClose={() => setTimelineId(null)} />
    </Layout>
  );
}
