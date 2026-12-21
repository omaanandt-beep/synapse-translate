import { cn } from "@/lib/utils";

export type TMStatus = "machine" | "reviewed" | "stale" | "failed_qa";

const STATUS_STYLE: Record<TMStatus, { label: string; dot: string; box: string }> = {
  machine: {
    label: "Machine",
    dot: "bg-sky-600",
    box: "border-sky-200 bg-sky-50 text-sky-900",
  },
  reviewed: {
    label: "Reviewed",
    dot: "bg-emerald-600",
    box: "border-emerald-200 bg-emerald-50 text-emerald-900",
  },
  stale: {
    label: "Stale",
    dot: "bg-amber-600",
    box: "border-amber-200 bg-amber-50 text-amber-900",
  },
  failed_qa: {
    label: "Failed QA",
    dot: "bg-red-600",
    box: "border-red-300 bg-red-50 text-red-900",
  },
};

export function StatusChip({ status, className }: { status: TMStatus; className?: string }) {
  const cfg = STATUS_STYLE[status] ?? STATUS_STYLE.machine;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11.5px] font-medium",
        cfg.box,
        className
      )}
    >
      <span className={cn("h-1.5 w-1.5 rounded-full", cfg.dot)} aria-hidden="true" />
      {cfg.label}
    </span>
  );
}
