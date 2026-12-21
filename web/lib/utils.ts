import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const PLACEHOLDER_RE = /(```[\s\S]*?```|`[^`\n]+`|https?:\/\/[^\s\])>]+|[\w.+-]+@[\w-]+\.[\w.-]+|\{\{[^}]+\}\}|\{[a-zA-Z_][a-zA-Z0-9_]*\}|%(?:\([^)]+\))?[sdif])/g;

export function extractPlaceholders(text: string): string[] {
  return text.match(PLACEHOLDER_RE) ?? [];
}

const PSEUDO_MAP: Record<string, string> = {
  a: "á", b: "β", c: "ç", d: "ď", e: "é", f: "ƒ", g: "ĝ", h: "ĥ", i: "í",
  j: "ĵ", k: "ķ", l: "ľ", m: "ɱ", n: "ñ", o: "ö", p: "þ", q: "ǫ", r: "ř",
  s: "š", t: "ţ", u: "ü", v: "ṽ", w: "ŵ", x: "ẍ", y: "ý", z: "ž",
  A: "Á", B: "ß", C: "Ç", D: "Ď", E: "É", F: "Ƒ", G: "Ĝ", H: "Ĥ", I: "Í",
  J: "Ĵ", K: "Ķ", L: "Ľ", M: "Ṁ", N: "Ñ", O: "Ö", P: "Þ", Q: "Ǫ", R: "Ř",
  S: "Š", T: "Ţ", U: "Ü", V: "Ṽ", W: "Ŵ", X: "Ẍ", Y: "Ý", Z: "Ž",
};

/**
 * Generates an accented, ~35% expanded pseudo-locale string while preserving placeholders.
 */
export function toPseudoLocale(text: string): string {
  const parts = text.split(PLACEHOLDER_RE);
  const transformed = parts
    .map((part) => {
      if (!part) return "";
      if (PLACEHOLDER_RE.test(part)) {
        PLACEHOLDER_RE.lastIndex = 0;
        return part;
      }
      PLACEHOLDER_RE.lastIndex = 0;
      return part
        .split("")
        .map((ch) => PSEUDO_MAP[ch] ?? ch)
        .join("");
    })
    .join("");
  const pad = "·".repeat(Math.max(2, Math.round(text.length * 0.25)));
  return `[${transformed} ${pad}]`;
}
