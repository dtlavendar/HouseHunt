import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-md px-4 py-24 text-center">
      <h1 className="text-2xl font-semibold">Not found</h1>
      <p className="mt-2 text-slate-600">That page doesn't exist.</p>
      <Link href="/" className="mt-4 inline-block text-accent-600 underline">Go home</Link>
    </div>
  );
}
