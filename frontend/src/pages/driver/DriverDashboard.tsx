import React, { useEffect, useState } from "react";
import { api, extractList } from "../../api/client";
import { Layout } from "../../components/Layout";
import { RouteMap } from "../../components/RouteMap";
import { StatusBadge } from "../../components/StatusBadge";
import type { DispatchRun, DispatchStop } from "../../types";

export function DriverDashboard() {
  const [runs, setRuns] = useState<DispatchRun[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null);
  const [driverLocation, setDriverLocation] = useState<[number, number] | null>(null);
  const [manualLat, setManualLat] = useState("");
  const [manualLng, setManualLng] = useState("");
  const [locFeedback, setLocFeedback] = useState("");

  const loadRuns = async () => {
    const res = await api.get("/dispatch/runs/");
    const data = extractList<DispatchRun>(res.data);
    setRuns(data);
    const chosen = data.find((r) => r.id === selectedRunId) || data[0];
    if (chosen) {
      setSelectedRunId(chosen.id);
      if (chosen.current_lat && chosen.current_lng) {
        setDriverLocation([Number(chosen.current_lat), Number(chosen.current_lng)]);
        setManualLat(String(chosen.current_lat));
        setManualLng(String(chosen.current_lng));
      }
    }
  };

  useEffect(() => {
    void loadRuns();
  }, []);

  useEffect(() => {
    if (!("geolocation" in navigator)) return;
    const watchId = navigator.geolocation.watchPosition(
      (pos) => setDriverLocation([pos.coords.latitude, pos.coords.longitude]),
      () => undefined,
      { enableHighAccuracy: true, maximumAge: 10000 }
    );
    return () => navigator.geolocation.clearWatch(watchId);
  }, []);

  const activeRun = runs.find((r) => r.id === selectedRunId) || runs[0];

  const startRun = async (runId: number) => {
    await api.post(`/dispatch/runs/${runId}/start/`);
    await loadRuns();
  };

  const updateStop = async (stop: DispatchStop, status: string) => {
    await api.post(`/dispatch/stops/${stop.id}/update_status/`, {
      status,
      driver_notes: "",
    });
    await loadRuns();
  };

  const pushLocation = async (lat: number, lng: number, source: "gps" | "manual") => {
    if (!activeRun) return;
    setLocFeedback("");
    await api.post(`/dispatch/runs/${activeRun.id}/update_location/`, {
      lat: lat.toFixed(6),
      lng: lng.toFixed(6),
      source,
    });
    setDriverLocation([lat, lng]);
    setManualLat(lat.toFixed(6));
    setManualLng(lng.toFixed(6));
    setLocFeedback(`Saved ${source.toUpperCase()} location (${lat.toFixed(4)}, ${lng.toFixed(4)}).`);
    await loadRuns();
  };

  const handleBrowserGpsPush = () => {
    if (!("geolocation" in navigator)) {
      setLocFeedback("Browser geolocation unavailable; enter coordinates or click the map.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => void pushLocation(pos.coords.latitude, pos.coords.longitude, "gps"),
      () => setLocFeedback("Location permission denied; enter static coordinates or click the map.")
    );
  };

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const lat = Number(manualLat);
    const lng = Number(manualLng);
    if (Number.isNaN(lat) || Number.isNaN(lng)) return;
    await pushLocation(lat, lng, "manual");
  };

  return (
    <Layout title="Driver Route Guidance">
      {!activeRun ? (
        <div className="card">
          <p className="muted">No dispatch runs assigned to you yet.</p>
        </div>
      ) : (
        <>
          <div
            className="card"
            style={{
              marginBottom: "1.25rem",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: "1rem",
            }}
          >
            <div>
              <strong>Run #{activeRun.id}</strong> — {activeRun.zone_name} ({activeRun.run_date})
              <div className="muted">
                Distance: {(activeRun.total_distance_m / 1000).toFixed(1)} km | Est. Drive:{" "}
                {Math.round(activeRun.estimated_duration_s / 60)} min
                {activeRun.location_updated_at && (
                  <>
                    {" "}
                    | Last Ping ({activeRun.location_source}):{" "}
                    {new Date(activeRun.location_updated_at).toLocaleTimeString()}
                  </>
                )}
              </div>
            </div>
            <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
              <StatusBadge status={activeRun.status} />
              {activeRun.status === "planned" && (
                <button onClick={() => startRun(activeRun.id)}>Start Collection Run</button>
              )}
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <h3>Interactive Route Map</h3>
              <p className="muted">
                Click anywhere on the map to populate static coordinates, or share live browser GPS.
              </p>
              <RouteMap
                stops={activeRun.stops}
                routeGeojson={activeRun.route_geojson}
                driverLocation={driverLocation}
                onSelectLocation={(lat, lng) => {
                  setManualLat(String(lat));
                  setManualLng(String(lng));
                  setDriverLocation([lat, lng]);
                }}
              />

              <div style={{ marginTop: "1rem" }}>
                <h4>Web Location Update (Dynamic GPS / Static Manual)</h4>
                {locFeedback && (
                  <p style={{ color: "#0f766e", fontSize: "0.875rem", fontWeight: 600 }}>
                    {locFeedback}
                  </p>
                )}
                <div style={{ display: "flex", gap: "0.5rem", marginBottom: "0.75rem" }}>
                  <button type="button" onClick={handleBrowserGpsPush}>
                    Send Live Browser GPS
                  </button>
                </div>
                <form
                  onSubmit={handleManualSubmit}
                  style={{ display: "grid", gridTemplateColumns: "1fr 1fr auto", gap: "0.5rem", alignItems: "end" }}
                >
                  <div>
                    <label>Latitude</label>
                    <input
                      value={manualLat}
                      onChange={(e) => setManualLat(e.target.value)}
                      placeholder="6.447400"
                      required
                      style={{ marginBottom: 0 }}
                    />
                  </div>
                  <div>
                    <label>Longitude</label>
                    <input
                      value={manualLng}
                      onChange={(e) => setManualLng(e.target.value)}
                      placeholder="3.472300"
                      required
                      style={{ marginBottom: 0 }}
                    />
                  </div>
                  <button type="submit" className="secondary">
                    Save Static Pin
                  </button>
                </form>
              </div>

              {activeRun.route_steps.length > 0 && (
                <div style={{ marginTop: "1rem" }}>
                  <h4>Turn-by-Turn Guidance</h4>
                  <ol style={{ paddingLeft: "1.2rem", maxHeight: "180px", overflowY: "auto" }}>
                    {activeRun.route_steps.map((step, i) => (
                      <li key={i} className="muted" style={{ marginBottom: "0.3rem" }}>
                        {step.maneuver_type} {step.modifier} onto <strong>{step.name}</strong> (
                        {Math.round(step.distance_m)} m)
                      </li>
                    ))}
                  </ol>
                </div>
              )}
            </div>

            <div className="card">
              <h3>Assigned Pickup Stops</h3>
              {activeRun.stops.map((stop) => (
                <div
                  key={stop.id}
                  style={{
                    border: "1px solid var(--border)",
                    borderRadius: "8px",
                    padding: "0.85rem",
                    marginBottom: "0.75rem",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <strong>
                      Stop #{stop.stop_sequence}: {stop.estate_name}
                    </strong>
                    <StatusBadge status={stop.status} />
                  </div>
                  <div className="muted" style={{ margin: "0.3rem 0" }}>
                    {stop.unit_label} — {stop.resident_name} | {stop.waste_type} ({stop.bag_count_est} bags)
                  </div>
                  {stop.notes && <div className="muted">Note: {stop.notes}</div>}
                  <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.6rem", flexWrap: "wrap" }}>
                    {stop.status === "pending" && (
                      <button onClick={() => updateStop(stop, "en_route")}>Head to Stop</button>
                    )}
                    {(stop.status === "pending" || stop.status === "en_route") && (
                      <button className="secondary" onClick={() => updateStop(stop, "arrived")}>
                        Mark Arrived
                      </button>
                    )}
                    {stop.status === "arrived" && (
                      <button onClick={() => updateStop(stop, "collected")}>
                        Mark Collected
                      </button>
                    )}
                    {stop.status !== "collected" && stop.status !== "skipped" && (
                      <button className="danger" onClick={() => updateStop(stop, "skipped")}>
                        Skip
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </Layout>
  );
}
