"use client";

import React, { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

interface MapPoint {
  name: string;
  latitude: number;
  longitude: number;
  kind: "warehouse" | "supplier" | "destination";
  subtitle?: string;
}

export function LogisticsMap({
  points,
  routeGeometry,
}: {
  points: MapPoint[];
  routeGeometry?: [number, number][];
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    if (!mapRef.current) {
      mapRef.current = L.map(containerRef.current, {
        center: [37.7749, -122.4194],
        zoom: 10,
      });
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(mapRef.current);
    }

    const map = mapRef.current;
    // Clear previous layers except base tile
    map.eachLayer((layer) => {
      if (!(layer instanceof L.TileLayer)) {
        map.removeLayer(layer);
      }
    });

    const bounds: [number, number][] = [];

    points.forEach((pt, idx) => {
      const color =
        pt.kind === "warehouse"
          ? "#4F46E5"
          : pt.kind === "supplier"
          ? "#0D9488"
          : "#D97706";
      const marker = L.circleMarker([pt.latitude, pt.longitude], {
        radius: pt.kind === "warehouse" ? 10 : 8,
        color: "#FFFFFF",
        weight: 2,
        fillColor: color,
        fillOpacity: 0.95,
      }).addTo(map);
      marker.bindPopup(
        `<div style="font-size:12px;"><strong>${pt.name}</strong><br/><span>${
          pt.subtitle || pt.kind.toUpperCase()
        }</span>${pt.kind === "destination" ? `<br/>Stop #${idx}` : ""}</div>`
      );
      bounds.push([pt.latitude, pt.longitude]);
    });

    if (routeGeometry && routeGeometry.length >= 2) {
      const poly = L.polyline(routeGeometry, {
        color: "#4F46E5",
        weight: 4,
        opacity: 0.85,
      }).addTo(map);
      poly.getLatLngs().forEach((ll) => {
        if ("lat" in ll && "lng" in ll) {
          bounds.push([ll.lat, ll.lng]);
        }
      });
    }

    if (bounds.length > 0) {
      map.fitBounds(bounds, { padding: [36, 36] });
    }
  }, [points, routeGeometry]);

  useEffect(() => {
    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, []);

  return (
    <div
      ref={containerRef}
      className="h-[420px] w-full rounded-xl border border-[#E2E8F0] overflow-hidden z-10"
    />
  );
}
