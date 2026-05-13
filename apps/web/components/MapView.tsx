"use client";

import "mapbox-gl/dist/mapbox-gl.css";

import mapboxgl from "mapbox-gl";
import { useEffect, useRef } from "react";

import { Listing, formatPrice, priceScoreColor } from "@/lib/api";

const COLORS: Record<string, string> = {
  deal: "#16a34a",
  fair: "#ca8a04",
  over: "#dc2626",
  nodata: "#9ca3af",
};

export function MapView({
  listings,
  center,
}: {
  listings: Listing[];
  center?: { lat: number; lng: number };
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<mapboxgl.Map | null>(null);
  const markersRef = useRef<mapboxgl.Marker[]>([]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const token = process.env.NEXT_PUBLIC_MAPBOX_TOKEN;
    if (!token) {
      // Fail soft — show a placeholder.
      return;
    }
    mapboxgl.accessToken = token;
    mapRef.current = new mapboxgl.Map({
      container: containerRef.current,
      style: "mapbox://styles/mapbox/light-v11",
      center: [center?.lng ?? -97.7, center?.lat ?? 30.27],
      zoom: 11,
    });
  }, [center?.lat, center?.lng]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    listings
      .filter((l) => l.lat !== null && l.lng !== null)
      .forEach((l) => {
        const color = COLORS[priceScoreColor(l.price_score)];
        const el = document.createElement("button");
        el.className = "rounded-full px-2 py-0.5 text-xs font-semibold text-white shadow";
        el.style.background = color;
        el.textContent = formatPrice(l.price, l.listing_type);
        el.setAttribute("aria-label", `${formatPrice(l.price, l.listing_type)} listing`);
        el.addEventListener("click", () => {
          window.location.href = `/listing/${l.id}`;
        });
        const marker = new mapboxgl.Marker(el)
          .setLngLat([l.lng as number, l.lat as number])
          .addTo(map);
        markersRef.current.push(marker);
      });
  }, [listings]);

  if (!process.env.NEXT_PUBLIC_MAPBOX_TOKEN) {
    return (
      <div className="flex h-full items-center justify-center bg-slate-100 text-sm text-slate-500">
        Map disabled — set NEXT_PUBLIC_MAPBOX_TOKEN to enable.
      </div>
    );
  }

  return <div ref={containerRef} className="h-full w-full" />;
}
