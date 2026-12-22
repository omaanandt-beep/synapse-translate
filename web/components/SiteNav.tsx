"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { ThemeToggle } from "@/components/ThemeToggle";

const LINKS = [
  { href: "/docs/", label: "Docs" },
  { href: "/benchmarks/", label: "Benchmarks" },
  { href: "/app/dashboard/", label: "Studio" },
];

export function SiteNav() {
  const pathname = usePathname();
  return (
    <header className="sticky top-0 z-40 border-b border-paper-strong/70 bg-paper/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
        <Link href="/" className="flex items-center gap-2.5 group">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-saffron to-saffron-dark text-white font-devanagari text-sm font-semibold shadow-sm transition-transform group-hover:scale-105">
            अ
          </span>
          <span className="font-serif text-xl font-medium tracking-tight text-ink">
            Synapse<span className="text-saffron">Translate</span>
          </span>
        </Link>

        <nav className="flex items-center gap-1 sm:gap-2">
          {LINKS.map((item) => {
            const active = pathname === item.href || (item.href !== "/" && pathname?.startsWith(item.href.replace(/\/$/, "")));
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "rounded-lg px-3 py-1.5 text-sm font-medium transition-colors",
                  active ? "bg-paper-soft text-ink" : "text-ink-muted hover:text-ink"
                )}
              >
                {item.label}
              </Link>
            );
          })}
          <a
            href="https://github.com/omaanandt-beep/synapse-translate"
            target="_blank"
            rel="noopener noreferrer"
            className="ml-1 inline-flex items-center gap-1.5 rounded-lg border border-paper-strong bg-paper-card px-2.5 py-1.5 text-xs font-medium text-ink transition-colors hover:border-ink/40 hover:bg-paper-soft"
            aria-label="View SynapseTranslate on GitHub"
          >
            <svg className="h-3.5 w-3.5 text-saffron" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
              <path d="M12 2.25l2.92 5.91 6.53.95-4.72 4.6 1.11 6.5L12 17.14 6.16 20.21l1.11-6.5-4.72-4.6 6.53-.95L12 2.25z" />
            </svg>
            <span className="hidden sm:inline">GitHub</span>
            <span className="rounded bg-paper-soft px-1.5 py-0.5 font-mono text-[10px] text-ink-subtle">v0.3.0</span>
          </a>
          <ThemeToggle className="ml-1" />
          <Link
            href="/app/translate/"
            className="ml-1 rounded-lg bg-saffron px-3.5 py-1.5 text-sm font-medium text-white transition-colors hover:bg-saffron-dark dark:text-[#171411]"
          >
            Open Studio
          </Link>
        </nav>
      </div>
    </header>
  );
}
