import Link from "next/link";

import { Listing, formatPrice } from "@/lib/api";
import { PriceScoreBadge } from "./PriceScoreBadge";

export function ListingCard({ listing }: { listing: Listing }) {
  const photo = listing.photos?.[0];
  return (
    <Link
      href={`/listing/${listing.id}`}
      className="block rounded-lg border border-slate-200 bg-white p-3 transition hover:border-accent-500 focus:outline-none focus:ring-2 focus:ring-accent-500"
    >
      <div className="aspect-[4/3] w-full overflow-hidden rounded bg-slate-100">
        {photo ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={photo} alt="" className="h-full w-full object-cover" />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-slate-400 text-sm">
            No photo
          </div>
        )}
      </div>
      <div className="mt-3 flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate text-base font-semibold text-slate-900">
            {formatPrice(listing.price, listing.listing_type)}
          </p>
          <p className="truncate text-sm text-slate-600">
            {listing.bedrooms ?? "?"} bd · {listing.bathrooms ?? "?"} ba
            {listing.sqft ? ` · ${listing.sqft.toLocaleString()} sqft` : ""}
          </p>
          <p className="truncate text-sm text-slate-500">
            {listing.address_raw ?? `${listing.city}, ${listing.state}`}
          </p>
        </div>
        <PriceScoreBadge score={listing.price_score} label={listing.price_score_label} />
      </div>
      <div className="mt-2 text-xs text-slate-400">
        {listing.source === "user_submitted" ? "Community" : "Listed"}
      </div>
    </Link>
  );
}
