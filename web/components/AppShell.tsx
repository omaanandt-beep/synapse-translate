"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { BrandMark } from "@/components/BrandMark";
import { ThemeToggle } from "@/components/ThemeToggle";
import {
  Activity,
  ArrowLeft,
  BookMarked,
  CheckCircle2,
  FlaskConical,
  FolderSync,
  Languages,
  LayoutDashboard,
  MonitorSmartphone,
  Radar,
  Settings,
} from "lucide-react";

const NAV_ITEMS = [
  { href: "/app/dashboard/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/app/translate/", label: "Translate", icon: Languages },
  { href: "/app/sync/", label: "Sync", icon: FolderSync },
  { href: "/app/review/", label: "Review", icon: CheckCircle2 },
  { href: "/app/glossary/", label: "Glossary", icon: BookMarked },
  { href: "/app/hunt/", label: "Hunt", icon: Radar },
  { href: "/app/lab/", label: "ICU & QA Lab", icon: FlaskConical },
  { href: "/app/preview/", label: "Preview", icon: MonitorSmartphone },
  { href: "/app/settings/", label: "Settings", icon: Settings },
];

export function AppShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  const pathname = usePathname();

  return (
    <div className="flex min-h-screen flex-col bg-paper md:flex-row">
      {/* Sidebar */}
      <aside className="border-b border-paper-strong/80 bg-[#EBE1D1] dark:bg-[#191613] md:flex md:min-h-screen md:w-60 md:shrink-0 md:flex-col md:border-b-0 md:border-r">
        <div className="flex h-16 items-center justify-between border-b border-paper-strong/70 px-5">
          <Link href="/" className="flex items-center gap-2.5">
            <BrandMark size={28} className="shadow-sm" />
            <span className="font-serif text-lg font-medium text-ink">
              Synapse<span className="text-saffron">L10n</span>
            </span>
          </Link>
          <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 font-mono text-[10px] text-emerald-800 md:hidden">
            <Activity className="h-3 w-3" /> local
          </span>
        </div>

        <nav className="flex gap-1 overflow-x-auto p-3 md:flex-col">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const active = pathname === href || pathname === href.replace(/\/$/, "");
            return (
              <Link
                key={href}
                href={href}
                className={cn(
                  "flex shrink-0 items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  active
                    ? "bg-saffron-soft text-saffron-dark"
                    : "text-ink-muted hover:bg-paper-soft hover:text-ink"
                )}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {label}
              </Link>
            );
          })}
        </nav>

        <div className="mt-auto hidden border-t border-paper-border p-4 md:block">
          <div className="flex items-center justify-between">
            <p className="font-mono text-[11px] text-ink-subtle">API: 127.0.0.1</p>
            <ThemeToggle />
          </div>
          <div className="mt-2 flex flex-wrap gap-3 text-xs text-ink-muted">
            <Link href="/" className="font-medium text-saffron-dark hover:underline">← Home</Link>
            <Link href="/docs/" className="hover:text-ink">Docs</Link>
            <Link href="/benchmarks/" className="hover:text-ink">Benchmarks</Link>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="min-w-0 flex-1 px-5 py-7 md:px-10 md:py-9">
        <div className="mx-auto max-w-5xl">
          <div className="mb-5 rounded-lg border border-saffron-border/60 bg-saffron-soft/60 px-3.5 py-2 text-xs text-saffron-dark">
            To use live Studio tools, run <span className="font-mono font-medium text-ink">synapse serve --port 8000</span> locally (after building <span className="font-mono text-ink">/web</span>) and open <span className="font-mono font-medium text-ink">http://127.0.0.1:8000</span>. GitHub Pages serves static docs &amp; benchmarks only.
          </div>
          <div className="mb-7 flex flex-wrap items-start justify-between gap-3 border-b border-paper-border pb-4">
            <div>
              <h1 className="font-serif text-3xl font-medium tracking-tight text-ink">{title}</h1>
              {subtitle ? <p className="mt-1 text-sm text-ink-muted">{subtitle}</p> : null}
            </div>
            <Link
              href="/"
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-paper-strong bg-paper-card px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:border-saffron/60 hover:text-saffron"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Home
            </Link>
          </div>
          {children}
        </div>
      </main>
    </div>
  );
}
