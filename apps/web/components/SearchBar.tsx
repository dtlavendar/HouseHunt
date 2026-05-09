"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

export function SearchBar({ initialValue = "" }: { initialValue?: string }) {
  const router = useRouter();
  const [value, setValue] = useState(initialValue);
  const [type, setType] = useState<"rent" | "sale">("rent");

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    const params = new URLSearchParams();
    if (value.trim()) params.set("location", value.trim());
    params.set("listing_type", type);
    router.push(`/search?${params.toString()}`);
  }

  return (
    <form onSubmit={onSubmit} className="w-full">
      <div className="flex flex-col gap-2">
        <div className="flex w-full overflow-hidden rounded-lg border border-slate-300 bg-white shadow-sm focus-within:border-accent-500 focus-within:ring-2 focus-within:ring-accent-500/30">
          <input
            type="text"
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder="Search by city, neighborhood, or zip code"
            className="flex-1 px-4 py-3 outline-none"
            aria-label="Location search"
          />
          <button type="submit" className="bg-accent-500 px-5 font-medium text-white hover:bg-accent-600">
            Search
          </button>
        </div>
        <div role="group" aria-label="Listing type" className="inline-flex self-start rounded-md border border-slate-300 bg-white text-sm">
          <button
            type="button"
            onClick={() => setType("rent")}
            className={`px-4 py-1.5 ${type === "rent" ? "bg-accent-500 text-white" : "text-slate-700"}`}
            aria-pressed={type === "rent"}
          >
            Rent
          </button>
          <button
            type="button"
            onClick={() => setType("sale")}
            className={`px-4 py-1.5 ${type === "sale" ? "bg-accent-500 text-white" : "text-slate-700"}`}
            aria-pressed={type === "sale"}
          >
            Buy
          </button>
        </div>
      </div>
    </form>
  );
}
