"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";

interface CopyableCodeBlockProps {
  code: string;
  label?: string;
  className?: string;
}

export function CopyableCodeBlock({ code, label, className }: CopyableCodeBlockProps) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = code;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand("copy");
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      } finally {
        document.body.removeChild(ta);
      }
    }
  }

  return (
    <div
      className={cn(
        "relative w-full max-w-full overflow-hidden rounded-xl border border-white/15 bg-[#0F0D0B] shadow-lg",
        className
      )}
    >
      <div className="flex items-center justify-between border-b border-white/10 bg-white/[0.03] px-4 py-2">
        <span className="font-mono text-[10.5px] uppercase tracking-wider text-[#B8AFA1]">
          {label ?? "snippet"}
        </span>
        <button
          type="button"
          onClick={handleCopy}
          aria-label={copied ? "Copied to clipboard" : "Copy code snippet"}
          className={cn(
            "inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 font-mono text-[11px] font-medium transition-colors",
            copied
              ? "border-emerald-400/50 bg-emerald-500/15 text-emerald-300"
              : "border-white/15 bg-white/5 text-[#EAE0D0] hover:border-saffron/60 hover:text-white"
          )}
        >
          {copied ? (
            <>
              <svg className="h-3 w-3" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                <path d="M4 10.5l4 4 8-9" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              Copied!
            </>
          ) : (
            <>
              <svg className="h-3 w-3" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
                <rect x="7" y="7" width="9" height="9" rx="1.8" />
                <path d="M4.5 13H4a1.8 1.8 0 01-1.8-1.8V4.8A1.8 1.8 0 014 3h6.4a1.8 1.8 0 011.8 1.8v.5" strokeLinecap="round" />
              </svg>
              Copy
            </>
          )}
        </button>
      </div>
      <pre className="overflow-x-auto p-5 font-mono text-xs leading-relaxed text-[#FAF7F2]">
        {code}
      </pre>
    </div>
  );
}
