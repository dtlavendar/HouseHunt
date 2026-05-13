"use client";

import { useState } from "react";

import { reportListing } from "@/lib/api";

const REASONS = [
  "Not real / scam",
  "Already rented or sold",
  "Inaccurate price",
  "Discriminatory or fair housing violation",
  "Other",
];

export function ReportButton({ id }: { id: string }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState(REASONS[0]);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setError(null);
    try {
      await reportListing(id, reason);
      setSubmitted(true);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="block w-full rounded-md border border-slate-300 py-2 text-sm text-slate-700 hover:bg-slate-50"
      >
        Report this listing
      </button>
      {open && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-sm rounded-lg bg-white p-5">
            <h2 className="text-lg font-semibold">Report listing</h2>
            {submitted ? (
              <p className="mt-3 text-sm text-slate-700">Thanks. We'll review this report.</p>
            ) : (
              <>
                <label className="mt-3 block text-sm">
                  Reason
                  <select
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    className="mt-1 block w-full rounded border border-slate-300 px-2 py-1.5"
                  >
                    {REASONS.map((r) => <option key={r}>{r}</option>)}
                  </select>
                </label>
                {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
              </>
            )}
            <div className="mt-4 flex justify-end gap-2">
              <button onClick={() => setOpen(false)} className="rounded px-3 py-1.5 text-sm">Close</button>
              {!submitted && (
                <button onClick={submit} className="rounded bg-accent-500 px-3 py-1.5 text-sm text-white">
                  Submit
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
