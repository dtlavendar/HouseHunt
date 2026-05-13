import { notFound } from "next/navigation";

import { PriceScoreBadge } from "@/components/PriceScoreBadge";
import { ReportButton } from "./ReportButton";
import { ListingDetail, formatPrice, getListing } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function ListingPage({ params }: { params: { id: string } }) {
  let listing: ListingDetail;
  try {
    const res = await getListing(params.id);
    listing = res.data;
  } catch {
    return notFound();
  }

  const expired = listing.expires_at && new Date(listing.expires_at) < new Date();

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      {expired && (
        <div className="mb-4 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
          This listing may no longer be available. Last seen{" "}
          {new Date(listing.expires_at as string).toLocaleDateString()}.
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <div className="md:col-span-2 space-y-6">
          <Gallery photos={listing.photos ?? []} />
          <div>
            <h1 className="text-2xl font-semibold">
              {formatPrice(listing.price, listing.listing_type)}
            </h1>
            <p className="text-slate-600">{listing.address_raw}</p>
            <p className="mt-1 text-slate-700">
              {listing.bedrooms ?? "?"} bd · {listing.bathrooms ?? "?"} ba
              {listing.sqft ? ` · ${listing.sqft.toLocaleString()} sqft` : ""}
            </p>
          </div>

          <section>
            <PriceScoreBadge score={listing.price_score} label={listing.price_score_label} size="lg" />
            <p className="mt-2 text-sm text-slate-600">
              {listing.price_score === null
                ? "We don't have enough comparable listings in this area to score this listing yet."
                : `This listing's price is compared against the local median for ${listing.bedrooms ?? "?"}-bedroom ${listing.listing_type} listings in zip ${listing.zip}.`}
            </p>
          </section>

          {listing.description && (
            <section>
              <h2 className="mb-2 text-sm font-semibold uppercase text-slate-500">Description</h2>
              <p className="whitespace-pre-line text-slate-800">{listing.description}</p>
            </section>
          )}

          {listing.amenities && (
            <section>
              <h2 className="mb-2 text-sm font-semibold uppercase text-slate-500">Amenities</h2>
              <ul className="flex flex-wrap gap-2 text-sm">
                {Object.entries(listing.amenities).filter(([, v]) => v).map(([k]) => (
                  <li key={k} className="rounded-full bg-slate-100 px-3 py-1 capitalize">{k}</li>
                ))}
              </ul>
            </section>
          )}
        </div>

        <aside className="space-y-3">
          <ContactBox contact={listing.contact_method} source={listing.source} />
          <p className="text-xs text-slate-500">
            Data sourced from <span className="font-medium">{listing.source}</span>
          </p>
          <ReportButton id={listing.id} />
        </aside>
      </div>
    </div>
  );
}

function Gallery({ photos }: { photos: string[] }) {
  if (photos.length === 0) {
    return <div className="aspect-video w-full rounded-lg bg-slate-100" aria-label="No photos available" />;
  }
  return (
    <div className="grid grid-cols-2 gap-2">
      {photos.slice(0, 4).map((url, i) => (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          key={i}
          src={url}
          alt={`Listing photo ${i + 1}`}
          className={`h-48 w-full rounded object-cover ${i === 0 ? "col-span-2 h-72" : ""}`}
        />
      ))}
    </div>
  );
}

function ContactBox({ contact, source }: { contact: string | null; source: string }) {
  if (!contact) return null;
  const isUrl = /^https?:\/\//i.test(contact);
  return (
    <a
      href={isUrl ? contact : `mailto:${contact}`}
      target={isUrl ? "_blank" : undefined}
      rel={isUrl ? "noopener noreferrer" : undefined}
      className="block rounded-md bg-accent-500 px-4 py-2 text-center font-medium text-white hover:bg-accent-600"
    >
      {source === "user_submitted" ? "Contact submitter" : "View original listing"}
    </a>
  );
}
