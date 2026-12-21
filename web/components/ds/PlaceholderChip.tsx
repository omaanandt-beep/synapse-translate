import { cn } from "@/lib/utils";

export interface PlaceholderChipProps {
  token: string;
  matched?: boolean;
  className?: string;
}

/**
 * Displays a protected placeholder or code token in mono.
 * Highlights in editorial crimson when missing/mismatched in target output.
 */
export function PlaceholderChip({ token, matched = true, className }: PlaceholderChipProps) {
  return (
    <span
      title={matched ? "Token preserved verbatim" : "Mismatch: missing or altered in target"}
      className={cn(
        "inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[11.5px] leading-tight",
        matched
          ? "border-paper-strong bg-paper-soft text-ink"
          : "border-red-400 bg-red-50 font-semibold text-red-700",
        className
      )}
    >
      <span aria-hidden="true">{matched ? "✓" : "!"}</span>
      {token}
    </span>
  );
}
