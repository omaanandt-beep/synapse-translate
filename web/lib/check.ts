/**
 * Pure, browser-only localization checker for en.json vs hi.json / mr.json.
 * Zero backend, zero network calls, zero runtime dependencies.
 *
 * Ports PROTECTED_TOKEN_RE from protect.py and mirrors formats/icu.py + qa/linter.py.
 */

export type TargetLang = "hi" | "mr";
export type IssueSeverity = "error" | "warning";

export interface CheckIssue {
  key: string;
  severity: IssueSeverity;
  code: string;
  reason: string;
  source: string;
  target: string;
}

export interface CheckReport {
  total: number;
  passed: number;
  errors: number;
  warnings: number;
  issues: CheckIssue[];
  errorKeys: string[];
}

export type JsonParseResult =
  | { ok: true; data: unknown }
  | { ok: false; error: string };

/** Exact port of PROTECTED_TOKEN_RE from protect.py. */
export const PROTECTED_TOKEN_RE =
  /```[\s\S]*?```|`[^`\n]+`|https?:\/\/[^\s\])>]+|[\w.+-]+@[\w-]+\.[\w.-]+|\{\{[^}]+\}\}|\{[a-zA-Z_][a-zA-Z0-9_]*\}|<\/?[a-zA-Z][a-zA-Z0-9-]*(?:\s+[^<>]*?)?\/?>|%(?:\d+\$|\([^)]+\))?[-+#0]*\d*(?:\.\d+)?[sdifuxXeEgGc](?![A-Za-z])|%%/g;

const ICU_START_RE = /\{\s*[a-zA-Z_][a-zA-Z0-9_]*\s*,\s*(?:plural|select|selectordinal)\s*,/;
const ICU_HEADER_RE = /^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*,\s*(plural|select|selectordinal)\s*,\s*([\s\S]*)$/;
const SELECTOR_RE = /^\s*(=\d+|[a-zA-Z_][a-zA-Z0-9_-]*)\s*\{/;
const DEVANAGARI_RE = /[\u0900-\u097F]/;
const LATIN_LETTER_RE = /[A-Za-z]/;
// Common Hindi-only words/phrases that often leak into AI-generated Marathi.
// Uses explicit Devanagari-safe whole-word boundaries (never JS `\b`).
const HINDI_ONLY_WORDS = ["के लिए", "नहीं", "करें", "क्या", "हैं", "है", "और", "आप"];
// Exclude Devanagari danda `।` (\u0964) and double danda `॥` (\u0965) so sentence-ending words match.
const HINDI_IN_MARATHI_RE = new RegExp(
  `(?<![\\u0900-\\u0963\\u0966-\\u097F\\w])(${HINDI_ONLY_WORDS.map((w) => w.replace(/\s+/g, "\\s+")).join("|")})(?![\\u0900-\\u0963\\u0966-\\u097F\\w])`,
  "g"
);

/** Returns unique Hindi-only words found as whole Devanagari words inside text. */
export function findHindiWordsInMarathi(text: string): string[] {
  const found: string[] = [];
  const seen = new Set<string>();
  const re = new RegExp(HINDI_IN_MARATHI_RE.source, "g");
  let match: RegExpExecArray | null;
  while ((match = re.exec(text)) !== null) {
    const word = match[1].replace(/\s+/g, " ");
    if (!seen.has(word)) {
      seen.add(word);
      found.push(word);
    }
  }
  return found;
}

export interface IcuBlock {
  variable: string;
  kind: "plural" | "select" | "selectordinal";
  offset: string | null;
  branches: Map<string, string>;
}

/** Parses JSON safely with a clear, human-readable error message. */
export function parseJsonInput(raw: string, label: string): JsonParseResult {
  if (!raw.trim()) {
    return { ok: false, error: `${label} is empty. Paste valid JSON or upload a .json file.` };
  }
  try {
    const data: unknown = JSON.parse(raw);
    if (data === null || typeof data !== "object") {
      return { ok: false, error: `${label} must be a JSON object or array.` };
    }
    return { ok: true, data };
  } catch (err) {
    const msg = err instanceof Error ? err.message : "Invalid JSON syntax.";
    return { ok: false, error: `Invalid ${label}: ${msg}` };
  }
}

/** Flattens nested objects and arrays into dot-path keys while preserving leaf types. */
export function flattenJson(value: unknown, prefix = ""): Map<string, unknown> {
  const out = new Map<string, unknown>();

  function walk(node: unknown, path: string): void {
    if (Array.isArray(node)) {
      if (node.length === 0 && path) {
        out.set(path, []);
        return;
      }
      node.forEach((item, idx) => {
        const next = path ? `${path}.${idx}` : String(idx);
        walk(item, next);
      });
      return;
    }
    if (node !== null && typeof node === "object") {
      const entries = Object.entries(node as Record<string, unknown>);
      if (entries.length === 0 && path) {
        out.set(path, {});
        return;
      }
      for (const [k, v] of entries) {
        const next = path ? `${path}.${k}` : k;
        walk(v, next);
      }
      return;
    }
    out.set(path, node);
  }

  walk(value, prefix);
  return out;
}

/** Returns token occurrence counts for all protected tokens in text. */
export function extractTokenCounts(text: string): Map<string, number> {
  const counts = new Map<string, number>();
  const re = new RegExp(PROTECTED_TOKEN_RE.source, "g");
  let match: RegExpExecArray | null;
  while ((match = re.exec(text)) !== null) {
    const tok = match[0];
    counts.set(tok, (counts.get(tok) ?? 0) + 1);
  }
  return counts;
}

/** Returns true when text contains an ICU plural/select/selectordinal expression. */
export function hasIcuSyntax(text: string): boolean {
  return ICU_START_RE.test(text);
}

function findMatchingBrace(text: string, openIdx: number): number {
  let depth = 0;
  for (let i = openIdx; i < text.length; i++) {
    if (text[i] === "{") depth++;
    else if (text[i] === "}") {
      depth--;
      if (depth === 0) return i;
    }
  }
  return -1;
}

function parseIcuBranches(body: string): { offset: string | null; branches: Map<string, string> } {
  let offset: string | null = null;
  let pos = 0;
  const offsetMatch = body.match(/^\s*(offset:\s*\d+)\s*/);
  if (offsetMatch) {
    offset = offsetMatch[1];
    pos = offsetMatch[0].length;
  }

  const branches = new Map<string, string>();
  while (pos < body.length) {
    const remaining = body.slice(pos);
    if (!remaining.trim()) break;
    const m = remaining.match(SELECTOR_RE);
    if (!m) break;
    const selector = m[1];
    const braceOpen = pos + m[0].length - 1;
    const braceClose = findMatchingBrace(body, braceOpen);
    if (braceClose === -1) break;
    branches.set(selector, body.slice(braceOpen + 1, braceClose));
    pos = braceClose + 1;
  }
  return { offset, branches };
}

/**
 * Extracts top-level ICU blocks and the surrounding plain prose (with ICU blocks stripped).
 * Keeps translated branch prose cleanly separated so it is never flagged as a broken placeholder.
 */
export function parseIcuMessage(text: string): {
  blocks: IcuBlock[];
  outerText: string;
  unbalanced: boolean;
} {
  const blocks: IcuBlock[] = [];
  const outerParts: string[] = [];
  let pos = 0;
  let unbalanced = false;

  while (pos < text.length) {
    const open = text.indexOf("{", pos);
    if (open === -1) {
      outerParts.push(text.slice(pos));
      break;
    }
    outerParts.push(text.slice(pos, open));
    const close = findMatchingBrace(text, open);
    if (close === -1) {
      unbalanced = true;
      outerParts.push(text.slice(open));
      break;
    }
    const inner = text.slice(open + 1, close);
    const header = inner.match(ICU_HEADER_RE);
    if (!header) {
      // Simple placeholder like {user} or {{count}} — keep in outer text for normal token check
      outerParts.push(text.slice(open, close + 1));
      pos = close + 1;
      continue;
    }
    const variable = header[1];
    const kind = header[2] as IcuBlock["kind"];
    const body = header[3];
    const { offset, branches } = parseIcuBranches(body);
    if (branches.size === 0) {
      outerParts.push(text.slice(open, close + 1));
    } else {
      blocks.push({ variable, kind, offset, branches });
    }
    pos = close + 1;
  }

  return { blocks, outerText: outerParts.join(" "), unbalanced };
}

function stripProtectedTokens(text: string): string {
  const re = new RegExp(PROTECTED_TOKEN_RE.source, "g");
  return text.replace(re, " ");
}

function compareTokenCounts(
  srcText: string,
  tgtText: string,
  contextLabel = ""
): CheckIssue["reason"][] {
  const reasons: string[] = [];
  const prefix = contextLabel ? `[${contextLabel}] ` : "";
  const srcCounts = extractTokenCounts(srcText);
  const tgtCounts = extractTokenCounts(tgtText);

  const missing: string[] = [];
  const duplicated: string[] = [];
  const extra: string[] = [];

  for (const [tok, sCount] of srcCounts.entries()) {
    const tCount = tgtCounts.get(tok) ?? 0;
    if (tCount < sCount) {
      missing.push(sCount > 1 ? `${tok} (expected ${sCount}, found ${tCount})` : tok);
    } else if (tCount > sCount) {
      duplicated.push(`${tok} (expected ${sCount}, found ${tCount})`);
    }
  }

  for (const [tok, tCount] of tgtCounts.entries()) {
    if (!srcCounts.has(tok)) {
      extra.push(tCount > 1 ? `${tok} (x${tCount})` : tok);
    }
  }

  if (missing.length > 0) {
    reasons.push(`${prefix}Missing or altered placeholder(s): ${missing.join(", ")}`);
  }
  if (duplicated.length > 0) {
    reasons.push(`${prefix}Duplicated placeholder(s): ${duplicated.join(", ")}`);
  }
  if (extra.length > 0) {
    reasons.push(`${prefix}Unexpected/changed placeholder(s): ${extra.join(", ")}`);
  }
  return reasons;
}

function checkIcuPair(src: string, tgt: string): { errors: string[]; warnings: string[]; proseForLang: string } {
  const errors: string[] = [];
  const warnings: string[] = [];

  const sParsed = parseIcuMessage(src);
  const tParsed = parseIcuMessage(tgt);

  if (tParsed.unbalanced) {
    errors.push("Unbalanced brace '{' or '}' in ICU message.");
  }

  // Check outer text outside ICU blocks (simple {name}, %s, <b>, etc.)
  errors.push(...compareTokenCounts(sParsed.outerText, tParsed.outerText));

  const proseParts: string[] = [stripProtectedTokens(tParsed.outerText)];

  const tByVar = new Map<string, IcuBlock>();
  for (const b of tParsed.blocks) {
    tByVar.set(b.variable, b);
  }

  for (const sBlock of sParsed.blocks) {
    const tBlock = tByVar.get(sBlock.variable);
    if (!tBlock) {
      errors.push(`Missing ICU ${sBlock.kind} block for variable {${sBlock.variable}}.`);
      continue;
    }
    if (sBlock.kind !== tBlock.kind) {
      errors.push(
        `ICU kind mismatch for {${sBlock.variable}}: expected "${sBlock.kind}", found "${tBlock.kind}".`
      );
    }

    // Check branches
    for (const [sel, sBranch] of sBlock.branches.entries()) {
      const tBranch = tBlock.branches.get(sel);
      if (tBranch === undefined) {
        errors.push(`Missing ICU branch "${sel}" for {${sBlock.variable}}.`);
        continue;
      }
      if (!tBranch.trim() && sBranch.trim()) {
        errors.push(`Empty ICU branch "${sel}" for {${sBlock.variable}}.`);
        continue;
      }
      if (hasIcuSyntax(sBranch) || hasIcuSyntax(tBranch)) {
        const nested = checkIcuPair(sBranch, tBranch);
        errors.push(...nested.errors.map((e) => `[${sBlock.variable}:${sel}] ${e}`));
        warnings.push(...nested.warnings.map((w) => `[${sBlock.variable}:${sel}] ${w}`));
        proseParts.push(nested.proseForLang);
      } else {
        errors.push(...compareTokenCounts(sBranch, tBranch, `${sBlock.variable}:${sel}`));
        if ((sBlock.kind === "plural" || sBlock.kind === "selectordinal")) {
          const sHash = (sBranch.match(/#/g) ?? []).length;
          const tHash = (tBranch.match(/#/g) ?? []).length;
          if (sHash !== tHash) {
            errors.push(
              `[${sBlock.variable}:${sel}] '#' count mismatch: expected ${sHash}, found ${tHash}.`
            );
          }
        }
        proseParts.push(stripProtectedTokens(tBranch));
      }
    }

    for (const sel of tBlock.branches.keys()) {
      if (!sBlock.branches.has(sel)) {
        warnings.push(`Extra ICU branch "${sel}" for {${sBlock.variable}}.`);
      }
    }
  }

  for (const tBlock of tParsed.blocks) {
    if (!sParsed.blocks.some((sb) => sb.variable === tBlock.variable)) {
      errors.push(`Unexpected ICU block variable {${tBlock.variable}}.`);
    }
  }

  return { errors, warnings, proseForLang: proseParts.join(" ") };
}

function formatLeaf(val: unknown): string {
  if (typeof val === "string") return val;
  try {
    return JSON.stringify(val);
  } catch {
    return String(val);
  }
}

function getValueType(val: unknown): string {
  if (val === null) return "null";
  if (Array.isArray(val)) return "array";
  return typeof val;
}

/** Runs all browser-side localization checks comparing flattened source vs target JSON. */
export function checkTranslations(
  sourceData: unknown,
  targetData: unknown,
  targetLang: TargetLang = "hi"
): CheckReport {
  const srcMap = flattenJson(sourceData);
  const tgtMap = flattenJson(targetData);
  const issues: CheckIssue[] = [];
  const errorKeySet = new Set<string>();

  const langName = targetLang === "mr" ? "Marathi" : "Hindi";

  for (const [key, srcVal] of srcMap.entries()) {
    if (!tgtMap.has(key)) {
      errorKeySet.add(key);
      issues.push({
        key,
        severity: "error",
        code: "missing_key",
        reason: "Key is missing in target translation.",
        source: formatLeaf(srcVal),
        target: "",
      });
      continue;
    }

    const tgtVal = tgtMap.get(key);
    const srcType = getValueType(srcVal);
    const tgtType = getValueType(tgtVal);

    if (srcType !== tgtType) {
      errorKeySet.add(key);
      issues.push({
        key,
        severity: "error",
        code: "type_mismatch",
        reason: `Type mismatch: expected ${srcType}, found ${tgtType}.`,
        source: formatLeaf(srcVal),
        target: formatLeaf(tgtVal),
      });
      continue;
    }

    if (typeof srcVal !== "string" || typeof tgtVal !== "string") {
      continue;
    }

    // Empty translation check
    if (srcVal.trim().length > 0 && tgtVal.trim().length === 0) {
      errorKeySet.add(key);
      issues.push({
        key,
        severity: "error",
        code: "empty_value",
        reason: "Translation value is empty.",
        source: srcVal,
        target: tgtVal,
      });
      continue;
    }

    // Placeholder / ICU checks
    let proseForLang = stripProtectedTokens(tgtVal);
    if (hasIcuSyntax(srcVal) || hasIcuSyntax(tgtVal)) {
      const icu = checkIcuPair(srcVal, tgtVal);
      for (const reason of icu.errors) {
        errorKeySet.add(key);
        issues.push({
          key,
          severity: "error",
          code: "icu_error",
          reason,
          source: srcVal,
          target: tgtVal,
        });
      }
      for (const reason of icu.warnings) {
        issues.push({
          key,
          severity: "warning",
          code: "icu_warning",
          reason,
          source: srcVal,
          target: tgtVal,
        });
      }
      proseForLang = icu.proseForLang;
    } else {
      const phErrors = compareTokenCounts(srcVal, tgtVal);
      for (const reason of phErrors) {
        errorKeySet.add(key);
        issues.push({
          key,
          severity: "error",
          code: "placeholder_error",
          reason,
          source: srcVal,
          target: tgtVal,
        });
      }
    }

    // Warnings (only for translatable strings that contain letters outside protected tokens)
    const srcProse = stripProtectedTokens(srcVal);
    const hasTranslatableLetters = LATIN_LETTER_RE.test(srcProse);

    if (hasTranslatableLetters && tgtVal.trim() === srcVal.trim()) {
      issues.push({
        key,
        severity: "warning",
        code: "identical_to_source",
        reason: "Translation is identical to English source.",
        source: srcVal,
        target: tgtVal,
      });
    } else if (hasTranslatableLetters && !DEVANAGARI_RE.test(proseForLang)) {
      issues.push({
        key,
        severity: "warning",
        code: "no_devanagari",
        reason: `No Devanagari characters found for ${langName} (${targetLang}).`,
        source: srcVal,
        target: tgtVal,
      });
    }

    // Warn when target is Marathi and clearly Hindi-only words appear
    if (targetLang === "mr" && DEVANAGARI_RE.test(proseForLang)) {
      const hindiHits = findHindiWordsInMarathi(proseForLang);
      if (hindiHits.length > 0) {
        issues.push({
          key,
          severity: "warning",
          code: "hindi_in_marathi",
          reason: `Possible Hindi word(s) in Marathi translation: ${hindiHits.join(", ")}`,
          source: srcVal,
          target: tgtVal,
        });
      }
    }

    // Short source length expansion warning (<= 30 chars, > 55% longer)
    const srcLen = srcVal.trim().length;
    const tgtLen = tgtVal.trim().length;
    if (srcLen > 0 && srcLen <= 30) {
      const expansionPct = Math.round(((tgtLen - srcLen) / srcLen) * 100);
      if (expansionPct > 55) {
        issues.push({
          key,
          severity: "warning",
          code: "length_expansion",
          reason: `Translation is ${expansionPct}% longer than short English source (${srcLen} → ${tgtLen} chars).`,
          source: srcVal,
          target: tgtVal,
        });
      }
    }
  }

  // Extra keys in target not present in source
  for (const [key, tgtVal] of tgtMap.entries()) {
    if (!srcMap.has(key)) {
      issues.push({
        key,
        severity: "warning",
        code: "extra_key",
        reason: "Extra key present in target but not in source.",
        source: "",
        target: formatLeaf(tgtVal),
      });
    }
  }

  const total = srcMap.size;
  const errors = issues.filter((i) => i.severity === "error").length;
  const warnings = issues.filter((i) => i.severity === "warning").length;
  const passed = Math.max(0, total - errorKeySet.size);

  return {
    total,
    passed,
    errors,
    warnings,
    issues,
    errorKeys: Array.from(errorKeySet),
  };
}

/** Builds a ready-to-paste AI fix prompt listing only failed keys (errors) and exact reasons. */
export function buildFixPrompt(report: CheckReport, targetLang: TargetLang): string {
  const langName = targetLang === "mr" ? "Marathi (मराठी)" : "Hindi (हिन्दी)";
  const errorIssues = report.issues.filter((i) => i.severity === "error");
  if (errorIssues.length === 0) {
    return "";
  }

  const byKey = new Map<string, { source: string; target: string; reasons: string[] }>();
  for (const issue of errorIssues) {
    const existing = byKey.get(issue.key);
    if (existing) {
      existing.reasons.push(issue.reason);
    } else {
      byKey.set(issue.key, {
        source: issue.source,
        target: issue.target,
        reasons: [issue.reason],
      });
    }
  }

  const lines: string[] = [
    `Fix the following ${targetLang}.json (${langName}) localization errors.`,
    "Return ONLY a valid JSON object containing the corrected keys (keep the exact key names).",
    "Preserve EVERY placeholder ({var}, {{var}}, %s, %.2f, %1$s, %(name)s, %% ), HTML tag (<b>, </b>, etc.), URL, inline code, and ICU plural/select structure verbatim.",
    "Do not translate variable names or ICU selector keywords (one, other, zero, few, many, =0).",
    "",
    "Failed keys:",
  ];

  for (const [key, entry] of byKey.entries()) {
    lines.push(`- Key: ${key}`);
    lines.push(`  English: ${JSON.stringify(entry.source)}`);
    lines.push(`  Current: ${JSON.stringify(entry.target)}`);
    lines.push(`  Errors: ${entry.reasons.join(" | ")}`);
  }

  return lines.join("\n");
}

export const BROKEN_EXAMPLE_SOURCE = JSON.stringify(
  {
    app: {
      title: "Welcome {name}!",
      promo: "50% discount today",
      summary: "Total: <b>%.2f</b> for %1$s",
    },
    nav: {
      signUp: "Sign up",
      help: "Help center",
      logout: "Log out",
    },
    items: [
      "Retry connection",
      "You have {{count}} unread alerts",
    ],
    files: "{count, plural, one {# file selected} other {# files selected}}",
    limits: {
      maxUpload: 10,
    },
  },
  null,
  2
);

export const BROKEN_EXAMPLE_TARGET: Record<TargetLang, string> = {
  hi: JSON.stringify(
    {
      app: {
        title: "आपका स्वागत है!",
        promo: "आज 50% छूट",
        summary: "कुल: %.2f के लिए %1$s %1$s",
      },
      nav: {
        signUp: "नया खाता बनाने के लिए अभी साइन अप करें",
        help: "Help center",
      },
      items: [
        "",
        "आपके पास {{count}} अपठित अलर्ट हैं",
      ],
      files: "{count, plural, one {# फ़ाइल चुनी गई}}",
      limits: {
        maxUpload: "10",
      },
      extra: {
        legacy: "पुरानी कुंजी",
      },
    },
    null,
    2
  ),
  mr: JSON.stringify(
    {
      app: {
        title: "आपले स्वागत आहे!",
        promo: "आज 50% सूट",
        summary: "एकूण: %.2f साठी %1$s %1$s",
      },
      nav: {
        signUp: "नवीन खाते तयार करण्यासाठी साइन अप करा",
        help: "Help center",
      },
      items: [
        "",
        "तुमच्याकडे {{count}} न वाचलेले अलर्ट आहेत",
      ],
      files: "{count, plural, one {# फाईल निवडली}}",
      limits: {
        maxUpload: "10",
      },
      extra: {
        legacy: "जुनी की",
      },
    },
    null,
    2
  ),
};
