import Link from "next/link";

export function Nav() {
  return (
    <nav className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
        <Link href="/" className="flex items-center gap-2 font-semibold text-accent-600">
          <span aria-hidden>🏠</span>
          <span>HouseHunt</span>
        </Link>
        <div className="flex items-center gap-6 text-sm">
          <Link href="/search" className="hover:text-accent-600">Find Housing</Link>
          <Link href="/submit" className="hover:text-accent-600">Submit a Listing</Link>
          <Link href="/about" className="hover:text-accent-600">About</Link>
        </div>
      </div>
    </nav>
  );
}
