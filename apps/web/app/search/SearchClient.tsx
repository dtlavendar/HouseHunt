"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { EmptyState } from "@/components/EmptyState";
import { FilterPanel } from "@/components/FilterPanel";
import { ListingCard } from "@/components/ListingCard";
import { MapView } from "@/components/MapView";
import { SearchBar } from "@/components/SearchBar";
import { Spinner } from "@/components/Spinner";
import { Listing, searchListings } from "@/lib/api";

export function SearchClient() {
  const params = useSearchParams();
  const [view, setView] = useState<"list" | "map">("list");
  const [listings, setListings] = useState<Listing[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const queryObj = useMemo(() => {
    const obj: Record<string, string | number | boolean | undefined> = {};
    params.forEach((v, k) => {
      if (v === "true") obj[k] = true;
      else if (v === "false") obj[k] = false;
      else if (!isNaN(Number(v)) && v !== "") obj[k] = Number(v);
      else obj[k] = v;
    });
    return obj;
    // useSearchParams returns a stable ref, but we depend on its serialized form
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.toString()]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    searchListings(queryObj)
      .then((res) => {
        if (!active) return;
        setListings(res.data || []);
      })
      .catch((e) => {
        if (!active) return;
        setError((e as Error).message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [queryObj]);

  const center = listings.find((l) => l.lat && l.lng);

  return (
    <div className="flex h-[calc(100vh-3.5rem)] flex-col lg:flex-row">
      <div className="flex flex-1 flex-col overflow-hidden lg:w-2/5 lg:flex-none">
        <div className="border-b border-slate-200 bg-white p-3">
          <SearchBar initialValue={(params.get("location") as string) || ""} />
        </div>
        <div className="flex-1 overflow-y-auto p-4">
          <div className="lg:hidden mb-3 inline-flex rounded-md border border-slate-300 bg-white text-sm">
            <button
              onClick={() => setView("list")}
              aria-pressed={view === "list"}
              className={`px-4 py-1.5 ${view === "list" ? "bg-accent-500 text-white" : ""}`}
            >
              List
            </button>
            <button
              onClick={() => setView("map")}
              aria-pressed={view === "map"}
              className={`px-4 py-1.5 ${view === "map" ? "bg-accent-500 text-white" : ""}`}
            >
              Map
            </button>
          </div>

          {(view === "list" || true) && (
            <div className="space-y-4">
              <FilterPanel />
              {loading ? (
                <Spinner />
              ) : error ? (
                <EmptyState title="Something went wrong" body={error} />
              ) : listings.length === 0 ? (
                <EmptyState title="No listings yet" body="Try widening your filters or a different location." />
              ) : (
                <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {listings.map((l) => (
                    <li key={l.id}>
                      <ListingCard listing={l} />
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </div>

      <div className={`flex-1 ${view === "list" ? "hidden lg:block" : ""}`}>
        <MapView
          listings={listings}
          center={center && center.lat && center.lng ? { lat: center.lat, lng: center.lng } : undefined}
        />
      </div>
    </div>
  );
}
