import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { AuditLog } from "../types";

export function PickupTimelineModal({
  pickupId,
  onClose,
}: {
  pickupId: number | null;
  onClose: () => void;
}) {
  const [events, setEvents] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!pickupId) return;
    setLoading(true);
    api
      .get<AuditLog[]>(`/pickups/requests/${pickupId}/timeline/`)
      .then((res) => setEvents(res.data))
      .finally(() => setLoading(false));
  }, [pickupId]);

  if (!pickupId) return null;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card card" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <h3 style={{ margin: 0 }}>Pickup #{pickupId} Lifecycle Timeline</h3>
          <button className="secondary" onClick={onClose}>
            Close
          </button>
        </div>
        {loading ? (
          <p className="muted">Loading history...</p>
        ) : events.length === 0 ? (
          <p className="muted">No lifecycle events recorded yet.</p>
        ) : (
          <ul style={{ paddingLeft: "1.2rem", marginTop: "1rem" }}>
            {events.map((ev) => (
              <li key={ev.id} style={{ marginBottom: "0.75rem" }}>
                <strong>{ev.action}</strong>
                <div className="muted">
                  {new Date(ev.created_at).toLocaleString()} — {ev.actor_email || "System"}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
