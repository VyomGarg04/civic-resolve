"use client";

import React, { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type { MapMarker } from "@/lib/types";

interface ComplaintMapInnerProps {
  markers?: MapMarker[];
  center?: [number, number];
  zoom?: number;
  height?: string;
  selectable?: boolean;
  selectedPosition?: [number, number] | null;
  onSelectPosition?: (lat: number, lng: number) => void;
}

const PRIORITY_COLORS: Record<string, string> = {
  critical: "#dc2626",
  high: "#ea580c",
  medium: "#d97706",
  low: "#0f766e",
};

export default function ComplaintMapInner({
  markers = [],
  center = [12.9784, 77.6408],
  zoom = 13,
  height = "360px",
  selectable = false,
  selectedPosition = null,
  onSelectPosition,
}: ComplaintMapInnerProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current).setView(center, zoom);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

    const group = L.layerGroup().addTo(map);
    mapRef.current = map;
    layerRef.current = group;

    if (selectable && onSelectPosition) {
      map.on("click", (e: L.LeafletMouseEvent) => {
        onSelectPosition(Number(e.latlng.lat.toFixed(6)), Number(e.latlng.lng.toFixed(6)));
      });
    }

    return () => {
      map.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const group = layerRef.current;
    if (!group) return;
    group.clearLayers();

    for (const m of markers) {
      const color = PRIORITY_COLORS[m.priority] || "#0f766e";
      const circle = L.circleMarker([m.latitude, m.longitude], {
        radius: 8,
        fillColor: color,
        color: "#ffffff",
        weight: 2,
        opacity: 1,
        fillOpacity: 0.9,
      });
      circle.bindPopup(
        `<div style="font-size:12px;line-height:1.4">
          <strong>${m.reference_code}</strong><br/>
          ${m.title}<br/>
          <span>Status: <b>${m.status}</b> | Priority: <b>${m.priority}</b></span>
          ${m.landmark ? `<br/><span>Landmark: ${m.landmark}</span>` : ""}
        </div>`
      );
      circle.addTo(group);
    }

    if (selectedPosition) {
      L.circleMarker(selectedPosition, {
        radius: 10,
        fillColor: "#0284c7",
        color: "#0f172a",
        weight: 2,
        fillOpacity: 0.95,
      })
        .bindPopup("Selected complaint location")
        .addTo(group);
    }
  }, [markers, selectedPosition]);

  return (
    <div
      ref={containerRef}
      style={{ height }}
      className="w-full rounded-lg border border-slate-200 overflow-hidden z-0"
    />
  );
}
