import { useEffect, useState } from "react";
import { api, extractList } from "../../api/client";
import { Layout } from "../../components/Layout";
import { PickupTimelineModal } from "../../components/PickupTimelineModal";
import { StatusBadge } from "../../components/StatusBadge";
import type { PickupRequest } from "../../types";

const PAST_STATUSES = new Set(["collected", "skipped", "cancelled"]);

export function ResidentPreviousPickupsPage() {
  const [pickups, setPickups] = useState<PickupRequest[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("past");
  const [timelineId, setTimelineId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/pickups/requests/")
      .then((res) => setPickups(extractList<PickupRequest>(res.data)))
      .finally(() => setLoading(false));
  }, []);

  const filtered = pickups.filter((p) => {
    if (statusFilter === "past") return PAST_STATUSES.has(p.status);
    if (statusFilter === "all") return true;
    return p.status === statusFilter;
  });

  return (
    <Layout title="Previous Pickups">
      <div className="card">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: "0.75rem",
            marginBottom: "1rem",
          }}
        >
          <h3 style={{ margin: 0 }}>Pickup History</h3>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <label style={{ marginBottom: 0 }}>Filter:</label>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              style={{ width: "auto", marginBottom: 0 }}
            >
              <option value="past">Past (Collected / Skipped / Cancelled)</option>
              <option value="collected">Collected Only</option>
              <option value="skipped">Skipped Only</option>
              <option value="cancelled">Cancelled Only</option>
              <option value="all">All Requests</option>
            </select>
          </div>
        </div>

        {loading ? (
          <p className="muted">Loading pickup history...</p>
        ) : filtered.length === 0 ? (
          <p className="muted">No pickups match the selected filter.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>ID & Date</th>
                <th>Waste & Bags</th>
                <th>PSP</th>
                <th>Notes</th>
                <th>Status</th>
                <th>Lifecycle</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((p) => (
                <tr key={p.id}>
                  <td>
                    #{p.id} · {p.preferred_date}
                    <div className="muted">{p.time_window}</div>
                  </td>
                  <td>
                    {p.waste_type} ({p.bag_count_est} bags)
                  </td>
                  <td>{p.psp_name || "-"}</td>
                  <td className="muted">{p.notes || "-"}</td>
                  <td>
                    <StatusBadge status={p.status} />
                  </td>
                  <td>
                    <button className="secondary" onClick={() => setTimelineId(p.id)}>
                      View Timeline
                    </button>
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
