export function Spinner() {
  return (
    <div role="status" aria-label="Loading" className="flex items-center justify-center p-6">
      <div className="h-6 w-6 animate-spin rounded-full border-2 border-slate-300 border-t-accent-500" />
    </div>
  );
}
