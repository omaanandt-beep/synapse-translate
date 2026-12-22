import Link from "next/link";
import { SiteNav } from "@/components/SiteNav";
import { BrandMark } from "@/components/BrandMark";

export default function NotFound() {
  return (
    <div className="min-h-screen bg-paper text-ink">
      <SiteNav />
      <main className="mx-auto flex max-w-2xl flex-col items-center px-6 py-24 text-center">
        <BrandMark size={56} className="shadow-md" />
        <p className="mt-6 font-mono text-xs uppercase tracking-widest text-saffron-dark">
          404 · Page Not Found
        </p>
        <h1 className="mt-2 font-serif text-4xl font-medium tracking-tight text-ink sm:text-5xl">
          This route got lost in translation.
        </h1>
        <p className="mt-4 max-w-md text-sm leading-relaxed text-ink-muted">
          The page you requested does not exist in this local-first studio. Jump back to the landing page, docs, or benchmarks.
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <Link
            href="/"
            className="rounded-lg bg-saffron px-5 py-2.5 text-sm font-medium text-white shadow-sm transition-colors hover:bg-saffron-dark dark:text-[#171411]"
          >
            Back to Home
          </Link>
          <Link
            href="/docs/"
            className="rounded-lg border border-cobalt-border bg-cobalt-soft px-5 py-2.5 text-sm font-medium text-cobalt transition-colors hover:bg-cobalt hover:text-white"
          >
            Read Docs
          </Link>
        </div>
      </main>
    </div>
  );
}
