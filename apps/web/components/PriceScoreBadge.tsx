import { priceScoreColor } from "@/lib/api";

const colorClass: Record<string, string> = {
  deal: "bg-deal/10 text-deal border-deal/30",
  fair: "bg-fair/10 text-fair border-fair/30",
  over: "bg-over/10 text-over border-over/30",
  nodata: "bg-slate-100 text-slate-500 border-slate-300",
};

export function PriceScoreBadge({
  score,
  label,
  size = "sm",
}: {
  score: number | null;
  label: string | null;
  size?: "sm" | "lg";
}) {
  const c = priceScoreColor(score);
  const cls = colorClass[c];
  const display = label ?? "No data";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 ${
        size === "lg" ? "text-base py-1" : "text-xs py-0.5"
      } font-medium ${cls}`}
      aria-label={`Price score: ${display}`}
    >
      {display}
    </span>
  );
}
