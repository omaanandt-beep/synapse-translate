"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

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
          <Link
            href="/app/translate/"
            className="ml-2 rounded-lg bg-saffron px-3.5 py-1.5 text-sm font-medium text-white transition-colors hover:bg-saffron-dark"
          >
            Open Studio
          </Link>
        </nav>
      </div>
    </header>
  );
}
