import { cn } from "@/lib/utils";

export type LanguageTier = "tier1" | "bridge-beta" | "neural-optional";

const TIER_MAP: Record<LanguageTier, { label: string; cls: string }> = {
  tier1: {
    label: "Direct NMT · Tier 1",
    cls: "border-emerald-200 bg-emerald-50 text-emerald-900",
  },
  "bridge-beta": {
    label: "Bridge Fallback · Beta",
    cls: "border-saffron-border bg-saffron-soft text-saffron-dark",
  },
  "neural-optional": {
    label: "Optional Neural · [marathi]",
    cls: "border-paper-strong bg-paper-soft text-ink-muted",
  },
};

export function LanguageTierBadge({ tier, className }: { tier: LanguageTier; className?: string }) {
  const cfg = TIER_MAP[tier];
  return (
    <span
      className={cn(
        "inline-flex items-center rounded border px-2 py-0.5 text-[11px] font-medium",
        cfg.cls,
        className
      )}
    >
      {cfg.label}
    </span>
  );
}
