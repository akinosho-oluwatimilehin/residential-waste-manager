import L from "leaflet";
import { MapContainer, Marker, Polyline, Popup, TileLayer, useMapEvents } from "react-leaflet";
import type { DispatchStop } from "../types";

// Fix default Leaflet marker icons when bundled with Vite
import iconUrl from "leaflet/dist/images/marker-icon.png";
import iconShadowUrl from "leaflet/dist/images/marker-shadow.png";

const DefaultIcon = L.icon({
  iconUrl,
  shadowUrl: iconShadowUrl,
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});
L.Marker.prototype.options.icon = DefaultIcon;

interface RouteMapProps {
  stops: DispatchStop[];
  routeGeojson?: { type: "LineString"; coordinates: [number, number][] } | null;
  driverLocation?: [number, number] | null;
  onSelectLocation?: (lat: number, lng: number) => void;
}

function MapClickHandler({ onSelect }: { onSelect?: (lat: number, lng: number) => void }) {
  useMapEvents({
    click(e) {
      if (onSelect) {
        onSelect(Number(e.latlng.lat.toFixed(6)), Number(e.latlng.lng.toFixed(6)));
      }
    },
  });
  return null;
}

export function RouteMap({
  stops,
  routeGeojson,
  driverLocation,
  onSelectLocation,
}: RouteMapProps) {
  const lagosCenter: [number, number] = [6.4541, 3.4245];
  const firstStop = stops[0];
  const center: [number, number] = driverLocation
    ? driverLocation
    : firstStop
    ? [Number(firstStop.pickup_lat), Number(firstStop.pickup_lng)]
    : lagosCenter;

  // GeoJSON uses [lng, lat]; Leaflet Polyline expects [lat, lng]
  const polylinePoints: [number, number][] = routeGeojson
    ? routeGeojson.coordinates.map(([lng, lat]) => [lat, lng])
    : [];

  return (
    <div className="map-box">
      <MapContainer center={center} zoom={13} style={{ height: "100%", width: "100%" }}>
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapClickHandler onSelect={onSelectLocation} />
        {polylinePoints.length > 1 && (
          <Polyline positions={polylinePoints} pathOptions={{ color: "#0f766e", weight: 5 }} />
        )}
        {stops.map((stop) => (
          <Marker
            key={stop.id}
            position={[Number(stop.pickup_lat), Number(stop.pickup_lng)]}
          >
            <Popup>
              <strong>
                Stop #{stop.stop_sequence}: {stop.estate_name}
              </strong>
              <br />
              {stop.unit_label} ({stop.waste_type})
              <br />
              Status: {stop.status}
            </Popup>
          </Marker>
        ))}
        {driverLocation && (
          <Marker position={driverLocation}>
            <Popup>Reported Driver Location</Popup>
          </Marker>
        )}
      </MapContainer>
    </div>
  );
}
