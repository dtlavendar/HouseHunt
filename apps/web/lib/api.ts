export type Listing = {
  id: string;
  source: string;
  listing_type: "rent" | "sale";
  title: string | null;
  address_raw: string | null;
  city: string;
  state: string;
  zip: string;
  lat: number | null;
  lng: number | null;
  price: number; // cents
  bedrooms: number | null;
  bathrooms: number | null;
  sqft: number | null;
  amenities: Record<string, boolean> | null;
  photos: string[] | null;
  is_active: boolean;
  expires_at: string | null;
  price_score: number | null;
  price_score_label: string | null;
};

export type ListingDetail = Listing & {
  description: string | null;
  contact_method: string | null;
  street: string | null;
};

export type SearchResponse = {
  data: Listing[];
  meta: { total: number; page: number; per_page: number };
  error: string | null;
};

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function searchListings(params: Record<string, string | number | boolean | undefined>): Promise<SearchResponse> {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v === undefined || v === "" || v === false) return;
    qs.set(k, String(v));
  });
  const r = await fetch(`${API}/api/listings/search?${qs.toString()}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`Search failed: ${r.status}`);
  return r.json();
}

export async function getListing(id: string): Promise<{ data: ListingDetail; error: string | null }> {
  const r = await fetch(`${API}/api/listings/${id}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`Listing fetch failed: ${r.status}`);
  return r.json();
}

export async function submitListing(payload: unknown): Promise<{ data: { id: string; submitted: boolean } }> {
  const r = await fetch(`${API}/api/listings/submit`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!r.ok) throw new Error(`Submit failed: ${r.status}`);
  return r.json();
}

export async function reportListing(id: string, reason: string) {
  const r = await fetch(`${API}/api/listings/${id}/report`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ reason }),
  });
  if (!r.ok) throw new Error(`Report failed: ${r.status}`);
  return r.json();
}

export function formatPrice(cents: number, listingType: "rent" | "sale"): string {
  const dollars = Math.round(cents / 100);
  const formatted = dollars.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
  return listingType === "rent" ? `${formatted}/mo` : formatted;
}

export function priceScoreColor(score: number | null): "deal" | "fair" | "over" | "nodata" {
  if (score === null || score === undefined) return "nodata";
  if (score < -5) return "deal";
  if (score > 5) return "over";
  return "fair";
}
