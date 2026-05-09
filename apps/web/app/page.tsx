import Link from "next/link";

import { SearchBar } from "@/components/SearchBar";

const POPULAR = [
  { label: "New York, NY", q: "New York" },
  { label: "Austin, TX", q: "Austin" },
  { label: "Chicago, IL", q: "Chicago" },
  { label: "Los Angeles, CA", q: "Los Angeles" },
  { label: "Seattle, WA", q: "Seattle" },
];

export default function HomePage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-16 sm:py-24">
      <h1 className="text-balance text-3xl font-semibold tracking-tight text-slate-900 sm:text-4xl">
        Find a place that's actually a good deal.
      </h1>
      <p className="mt-3 text-slate-600">
        HouseHunt scores every listing against local market rates so you can spot underpriced rentals
        and homes at a glance. No ads. No upsells. No tracking.
      </p>

      <div className="mt-8">
        <SearchBar />
      </div>

      <div className="mt-10">
        <p className="text-sm font-semibold text-slate-500">Popular cities</p>
        <ul className="mt-2 flex flex-wrap gap-2">
          {POPULAR.map((p) => (
            <li key={p.q}>
              <Link
                href={`/search?location=${encodeURIComponent(p.q)}&listing_type=rent`}
                className="rounded-full border border-slate-300 bg-white px-3 py-1 text-sm text-slate-700 hover:border-accent-500 hover:text-accent-700"
              >
                {p.label}
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
