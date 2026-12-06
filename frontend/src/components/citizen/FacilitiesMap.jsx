import { useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, CircleMarker, useMap } from 'react-leaflet';
import L from 'leaflet';

L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

function Fit({ points }) {
  const map = useMap();
  const key = JSON.stringify(points);
  useEffect(() => {
    if (points.length === 1) map.setView(points[0], 14);
    else if (points.length > 1) map.fitBounds(points, { padding: [30, 30], maxZoom: 15 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return null;
}

export default function FacilitiesMap({ facilities, me }) {
  const pts = facilities.map((f) => [f.latitude, f.longitude]);
  if (me) pts.push([me.latitude, me.longitude]);
  const center = pts[0] || [24.8607, 67.0011];
  return (
    <MapContainer center={center} zoom={12} className="h-80 w-full rounded-xl" scrollWheelZoom={false}>
      <TileLayer attribution="&copy; OpenStreetMap contributors" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      {facilities.map((f) => (
        <Marker key={f.id} position={[f.latitude, f.longitude]}>
          <Popup><strong>{f.name}</strong><br />{f.address}</Popup>
        </Marker>
      ))}
      {me && (
        <CircleMarker center={[me.latitude, me.longitude]} radius={9} pathOptions={{ color: '#B93815', fillOpacity: 0.8 }}>
          <Popup>You are here</Popup>
        </CircleMarker>
      )}
      <Fit points={pts} />
    </MapContainer>
  );
}
