"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { BrandMark } from "@/components/BrandMark";
import { ThemeToggle } from "@/components/ThemeToggle";

const LINKS = [
  { href: "/check/", label: "Check" },
  { href: "/docs/", label: "Docs" },
  { href: "/benchmarks/", label: "Benchmarks" },
  { href: "/app/dashboard/", label: "Studio" },
];

export function SiteNav() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-paper-strong/70 bg-paper/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
        <Link href="/" className="flex shrink-0 items-center gap-2.5 group" onClick={() => setOpen(false)}>
          <BrandMark size={32} className="shadow-sm transition-transform group-hover:scale-105" />
          <span className="font-serif text-xl font-medium tracking-tight text-ink">
            Synapse<span className="text-saffron">Translate</span>
          </span>
        </Link>

        {/* Desktop navigation */}
        <nav className="hidden items-center gap-1 md:flex lg:gap-2">
          {LINKS.map((item) => {
            const active =
              pathname === item.href ||
              (item.href !== "/" && pathname?.startsWith(item.href.replace(/\/$/, "")));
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
            <span>GitHub</span>
            <span className="rounded bg-paper-soft px-1.5 py-0.5 font-mono text-[10px] text-ink-subtle">v0.4.0</span>
          </a>
          <ThemeToggle className="ml-1" />
          <Link
            href="/app/translate/"
            className="ml-1 whitespace-nowrap rounded-lg bg-saffron px-3.5 py-1.5 text-sm font-medium text-white transition-colors hover:bg-saffron-dark dark:text-[#171411]"
          >
            Open Studio
          </Link>
        </nav>

        {/* Mobile controls */}
        <div className="flex items-center gap-2 md:hidden">
          <ThemeToggle />
          <button
            type="button"
            onClick={() => setOpen((v) => !v)}
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-paper-strong bg-paper-card text-ink transition-colors hover:border-saffron/60 hover:text-saffron"
          >
            {open ? <X className="h-4 w-4" aria-hidden="true" /> : <Menu className="h-4 w-4" aria-hidden="true" />}
          </button>
        </div>
      </div>

      {/* Mobile dropdown menu */}
      {open && (
        <div className="border-t border-paper-border bg-paper-card px-4 py-3 shadow-lg md:hidden">
          <nav className="flex flex-col gap-1">
            {LINKS.map((item) => {
              const active =
                pathname === item.href ||
                (item.href !== "/" && pathname?.startsWith(item.href.replace(/\/$/, "")));
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setOpen(false)}
                  className={cn(
                    "rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                    active ? "bg-paper-soft text-ink" : "text-ink-muted hover:bg-paper-soft hover:text-ink"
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
              onClick={() => setOpen(false)}
              className="flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium text-ink-muted hover:bg-paper-soft hover:text-ink"
            >
              <span className="inline-flex items-center gap-2">
                <svg className="h-3.5 w-3.5 text-saffron" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                  <path d="M12 2.25l2.92 5.91 6.53.95-4.72 4.6 1.11 6.5L12 17.14 6.16 20.21l1.11-6.5-4.72-4.6 6.53-.95L12 2.25z" />
                </svg>
                GitHub
              </span>
              <span className="rounded bg-paper-soft px-1.5 py-0.5 font-mono text-[10px] text-ink-subtle">v0.4.0</span>
            </a>
            <Link
              href="/app/translate/"
              onClick={() => setOpen(false)}
              className="mt-1.5 rounded-lg bg-saffron px-3 py-2 text-center text-sm font-medium text-white transition-colors hover:bg-saffron-dark dark:text-[#171411]"
            >
              Open Studio
            </Link>
          </nav>
        </div>
      )}
    </header>
  );
}
