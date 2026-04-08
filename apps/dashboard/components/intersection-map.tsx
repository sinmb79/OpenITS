"use client";

import { useEffect, useState } from "react";

import type { DashboardIntersection } from "../lib/mock-intersections";

type IntersectionMapProps = {
  intersections: DashboardIntersection[];
};

type LeafletModules = {
  MapContainer: typeof import("react-leaflet").MapContainer;
  TileLayer: typeof import("react-leaflet").TileLayer;
  CircleMarker: typeof import("react-leaflet").CircleMarker;
  Popup: typeof import("react-leaflet").Popup;
};

const defaultCenter: [number, number] = [37.5665, 126.978];

export function IntersectionMap({ intersections }: IntersectionMapProps) {
  const [leafletModules, setLeafletModules] = useState<LeafletModules | null>(null);

  useEffect(() => {
    let mounted = true;

    async function loadLeaflet() {
      const reactLeaflet = await import("react-leaflet");
      if (mounted) {
        setLeafletModules({
          MapContainer: reactLeaflet.MapContainer,
          TileLayer: reactLeaflet.TileLayer,
          CircleMarker: reactLeaflet.CircleMarker,
          Popup: reactLeaflet.Popup,
        });
      }
    }

    loadLeaflet();

    return () => {
      mounted = false;
    };
  }, []);

  const center =
    intersections.length > 0
      ? ([intersections[0].latitude, intersections[0].longitude] as [number, number])
      : defaultCenter;

  if (!leafletModules) {
    return <div style={{ height: 520, display: "grid", placeItems: "center" }}>Loading map...</div>;
  }

  const { MapContainer, TileLayer, CircleMarker, Popup } = leafletModules;

  return (
    <div className="map-canvas">
      <MapContainer
        center={center}
        zoom={13}
        scrollWheelZoom={false}
        style={{ height: 520, width: "100%" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {intersections.map((item) => (
          <CircleMarker
            key={item.intersectionId}
            center={[item.latitude, item.longitude]}
            pathOptions={{ color: "#1677ff", fillColor: "#1677ff", fillOpacity: 0.55 }}
            radius={12}
          >
            <Popup>
              <strong>{item.name}</strong>
              <br />
              {item.currentPhase} / {item.controllerMode}
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}
