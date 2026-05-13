"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

const BEDROOMS = [0, 1, 2, 3, 4];
const BATHS = [1, 2, 3];

export function FilterPanel() {
  const router = useRouter();
  const params = useSearchParams();

  const [bedrooms, setBedrooms] = useState<number | undefined>(
    params.get("bedrooms") ? Number(params.get("bedrooms")) : undefined,
  );
  const [bathrooms, setBathrooms] = useState<number | undefined>(
    params.get("bathrooms") ? Number(params.get("bathrooms")) : undefined,
  );
  const [pets, setPets] = useState(params.get("pets") === "true");
  const [parking, setParking] = useState(params.get("parking") === "true");
  const [laundry, setLaundry] = useState(params.get("laundry") === "true");
  const [dealsOnly, setDealsOnly] = useState(params.get("deals_only") === "true");

  useEffect(() => {
    const next = new URLSearchParams(params.toString());
    const set = (k: string, v: string | undefined) => {
      if (v === undefined || v === "" || v === "false") next.delete(k);
      else next.set(k, v);
    };
    set("bedrooms", bedrooms?.toString());
    set("bathrooms", bathrooms?.toString());
    set("pets", pets ? "true" : undefined);
    set("parking", parking ? "true" : undefined);
    set("laundry", laundry ? "true" : undefined);
    set("deals_only", dealsOnly ? "true" : undefined);
    router.replace(`/search?${next.toString()}`, { scroll: false });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bedrooms, bathrooms, pets, parking, laundry, dealsOnly]);

  function clearAll() {
    setBedrooms(undefined);
    setBathrooms(undefined);
    setPets(false);
    setParking(false);
    setLaundry(false);
    setDealsOnly(false);
  }

  return (
    <aside className="space-y-4 rounded-lg border border-slate-200 bg-white p-4">
      <div>
        <p className="mb-2 text-xs font-semibold uppercase text-slate-500">Bedrooms</p>
        <div className="flex flex-wrap gap-1">
          {BEDROOMS.map((b) => (
            <button
              key={b}
              onClick={() => setBedrooms(bedrooms === b ? undefined : b)}
              aria-pressed={bedrooms === b}
              className={`rounded-md border px-3 py-1 text-sm ${
                bedrooms === b ? "border-accent-500 bg-accent-50 text-accent-700" : "border-slate-300 text-slate-700"
              }`}
            >
              {b === 0 ? "Studio" : `${b}${b === 4 ? "+" : ""}`}
            </button>
          ))}
        </div>
      </div>

      <div>
        <p className="mb-2 text-xs font-semibold uppercase text-slate-500">Bathrooms</p>
        <div className="flex gap-1">
          {BATHS.map((b) => (
            <button
              key={b}
              onClick={() => setBathrooms(bathrooms === b ? undefined : b)}
              aria-pressed={bathrooms === b}
              className={`rounded-md border px-3 py-1 text-sm ${
                bathrooms === b ? "border-accent-500 bg-accent-50 text-accent-700" : "border-slate-300 text-slate-700"
              }`}
            >
              {b}+
            </button>
          ))}
        </div>
      </div>

      <fieldset className="space-y-1">
        <legend className="mb-2 text-xs font-semibold uppercase text-slate-500">Amenities</legend>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={pets} onChange={(e) => setPets(e.target.checked)} /> Pets allowed
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={parking} onChange={(e) => setParking(e.target.checked)} /> Parking
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={laundry} onChange={(e) => setLaundry(e.target.checked)} /> In-unit laundry
        </label>
      </fieldset>

      <label className="flex items-center gap-2 rounded-md border border-deal/30 bg-deal/5 p-2 text-sm">
        <input type="checkbox" checked={dealsOnly} onChange={(e) => setDealsOnly(e.target.checked)} />
        <span className="font-medium text-deal">Deals only (below market)</span>
      </label>

      <button
        type="button"
        onClick={clearAll}
        className="w-full rounded-md border border-slate-300 py-2 text-sm text-slate-700 hover:bg-slate-50"
      >
        Clear all filters
      </button>
    </aside>
  );
}
