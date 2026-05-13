"use client";

import { FormEvent, useState } from "react";

import { submitListing } from "@/lib/api";

type FormState = {
  listing_type: "rent" | "sale";
  address: string;
  city: string;
  state: string;
  zip: string;
  price: string;
  bedrooms: string;
  bathrooms: string;
  sqft: string;
  pets: boolean;
  parking: boolean;
  laundry: boolean;
  description: string;
  contact_method: string;
  honeypot: string;
};

const INITIAL: FormState = {
  listing_type: "rent",
  address: "",
  city: "",
  state: "",
  zip: "",
  price: "",
  bedrooms: "",
  bathrooms: "",
  sqft: "",
  pets: false,
  parking: false,
  laundry: false,
  description: "",
  contact_method: "",
  honeypot: "",
};

export default function SubmitPage() {
  const [form, setForm] = useState<FormState>(INITIAL);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [done, setDone] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  function update<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  function validate(): boolean {
    const errs: Record<string, string> = {};
    if (!form.address.trim()) errs.address = "Address is required";
    if (!form.city.trim()) errs.city = "City is required";
    if (!/^[A-Za-z]{2}$/.test(form.state)) errs.state = "Use 2-letter state code";
    if (!/^\d{5}$/.test(form.zip)) errs.zip = "Use 5-digit zip";
    if (!form.price || Number(form.price) <= 0) errs.price = "Enter a positive price";
    if (!form.contact_method.trim()) errs.contact_method = "Provide a way to contact you";
    setErrors(errs);
    return Object.keys(errs).length === 0;
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      await submitListing({
        listing_type: form.listing_type,
        address: form.address,
        city: form.city,
        state: form.state.toUpperCase(),
        zip: form.zip,
        price: Math.round(Number(form.price) * 100),
        bedrooms: form.bedrooms ? Number(form.bedrooms) : undefined,
        bathrooms: form.bathrooms ? Number(form.bathrooms) : undefined,
        sqft: form.sqft ? Number(form.sqft) : undefined,
        amenities: { pets: form.pets, parking: form.parking, laundry: form.laundry },
        description: form.description || undefined,
        photos: [],
        contact_method: form.contact_method,
        honeypot: form.honeypot,
      });
      setDone(true);
    } catch (e) {
      setErrors({ form: (e as Error).message });
    } finally {
      setSubmitting(false);
    }
  }

  if (done) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center">
        <h1 className="text-2xl font-semibold">Submitted</h1>
        <p className="mt-2 text-slate-600">
          Your listing has been submitted for review. It will appear within 24 hours if approved.
        </p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-xl px-4 py-10">
      <h1 className="text-2xl font-semibold">Submit a listing</h1>
      <p className="mt-1 text-sm text-slate-600">
        No account required. All submissions are reviewed before going live.
      </p>

      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        <input
          type="text"
          name="website"
          tabIndex={-1}
          autoComplete="off"
          aria-hidden
          value={form.honeypot}
          onChange={(e) => update("honeypot", e.target.value)}
          style={{ position: "absolute", left: "-9999px", width: 1, height: 1, opacity: 0 }}
        />

        <div role="group" aria-label="Listing type" className="inline-flex rounded-md border border-slate-300 bg-white text-sm">
          {(["rent", "sale"] as const).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => update("listing_type", t)}
              aria-pressed={form.listing_type === t}
              className={`px-4 py-1.5 ${form.listing_type === t ? "bg-accent-500 text-white" : ""}`}
            >
              {t === "rent" ? "Rent" : "Sale"}
            </button>
          ))}
        </div>

        <Field label="Street address" error={errors.address}>
          <input className="input" value={form.address} onChange={(e) => update("address", e.target.value)} />
        </Field>
        <div className="grid grid-cols-3 gap-3">
          <Field label="City" error={errors.city}>
            <input className="input" value={form.city} onChange={(e) => update("city", e.target.value)} />
          </Field>
          <Field label="State" error={errors.state}>
            <input className="input" maxLength={2} value={form.state} onChange={(e) => update("state", e.target.value)} />
          </Field>
          <Field label="Zip" error={errors.zip}>
            <input className="input" maxLength={5} value={form.zip} onChange={(e) => update("zip", e.target.value)} />
          </Field>
        </div>
        <div className="grid grid-cols-4 gap-3">
          <Field label={form.listing_type === "rent" ? "Rent ($/mo)" : "Price ($)"} error={errors.price}>
            <input className="input" inputMode="decimal" value={form.price} onChange={(e) => update("price", e.target.value)} />
          </Field>
          <Field label="Beds">
            <input className="input" inputMode="numeric" value={form.bedrooms} onChange={(e) => update("bedrooms", e.target.value)} />
          </Field>
          <Field label="Baths">
            <input className="input" inputMode="decimal" value={form.bathrooms} onChange={(e) => update("bathrooms", e.target.value)} />
          </Field>
          <Field label="Sqft">
            <input className="input" inputMode="numeric" value={form.sqft} onChange={(e) => update("sqft", e.target.value)} />
          </Field>
        </div>

        <fieldset>
          <legend className="text-sm font-medium">Amenities</legend>
          <div className="mt-1 flex gap-4 text-sm">
            <label><input type="checkbox" checked={form.pets} onChange={(e) => update("pets", e.target.checked)} /> Pets</label>
            <label><input type="checkbox" checked={form.parking} onChange={(e) => update("parking", e.target.checked)} /> Parking</label>
            <label><input type="checkbox" checked={form.laundry} onChange={(e) => update("laundry", e.target.checked)} /> Laundry</label>
          </div>
        </fieldset>

        <Field label="Description (optional)">
          <textarea className="input" rows={4} value={form.description} onChange={(e) => update("description", e.target.value)} />
        </Field>

        <Field label="Contact (phone, email, or URL)" error={errors.contact_method}>
          <input className="input" value={form.contact_method} onChange={(e) => update("contact_method", e.target.value)} />
        </Field>

        {errors.form && <p className="text-sm text-red-600">{errors.form}</p>}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-md bg-accent-500 px-4 py-2 font-medium text-white hover:bg-accent-600 disabled:opacity-50"
        >
          {submitting ? "Submitting…" : "Submit for review"}
        </button>
      </form>

      <style jsx>{`
        :global(.input) {
          width: 100%;
          border: 1px solid rgb(203 213 225);
          border-radius: 0.375rem;
          padding: 0.5rem 0.625rem;
          background: white;
        }
        :global(.input:focus) {
          outline: none;
          border-color: rgb(15 142 139);
          box-shadow: 0 0 0 3px rgba(15, 142, 139, 0.2);
        }
      `}</style>
    </div>
  );
}

function Field({
  label,
  error,
  children,
}: {
  label: string;
  error?: string;
  children: React.ReactNode;
}) {
  return (
    <label className="block">
      <span className="text-sm font-medium">{label}</span>
      <div className="mt-1">{children}</div>
      {error && <span className="mt-1 block text-xs text-red-600">{error}</span>}
    </label>
  );
}
