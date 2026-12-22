import { cn } from "@/lib/utils";

export type LanguageTier = "tier1" | "bridge-beta" | "neural-optional";

const TIER_MAP: Record<LanguageTier, { label: string; cls: string }> = {
  tier1: {
    label: "Direct NMT · Tier 1",
    cls: "border-emerald-300 bg-emerald-50 text-emerald-900",
  },
  "bridge-beta": {
    label: "Bridge Fallback · Beta",
    cls: "border-amber-300 bg-amber-50 text-amber-900",
  },
  "neural-optional": {
    label: "Optional Neural · [marathi]",
    cls: "border-cobalt-border bg-cobalt-soft text-cobalt",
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
