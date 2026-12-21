const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export interface QAResult {
  score: number;
  status: "PASS" | "WARN" | "FAIL";
  issues: string[];
  expansion_pct: number;
}

export interface HealthResponse {
  status: string;
  bind: string;
  engines: string[];
  ollama_models: string[];
  preferred_ollama: string | null;
}

export interface TranslateResponse {
  translation: string;
  route: string;
  status: string;
  elapsed_ms: number;
  qa: QAResult;
}

export interface TMEntry {
  source_hash: string;
  target_lang: string;
  glossary_version: string;
  engine: string;
  source_text: string;
  target_text: string;
  status: "machine" | "reviewed" | "stale" | "failed_qa";
  key_name: string | null;
  qa_score: number | null;
}

export interface TMStats {
  total: number;
  by_status: Record<string, number>;
  by_lang: Record<string, number>;
}

export interface SyncResponse {
  source: string;
  lock_path: string;
  targets: Record<
    string,
    {
      path: string;
      counts: {
        translated: number;
        reused: number;
        reviewed_kept: number;
        stale: number;
        failed_qa: number;
      };
      qa_failures: { key: string; issues: string[]; score: number }[];
    }
  >;
}

export interface HuntFinding {
  file: string;
  line: number;
  col: number;
  kind: string;
  attr_name: string | null;
  text: string;
  suggested_key: string;
}

export const api = {
  health: () => apiFetch<HealthResponse>("/health"),
  translate: (payload: {
    text: string;
    source: string;
    target: string;
    engine?: string;
    ollama_model?: string | null;
    tone?: string;
    preserve_code?: boolean;
    glossary?: Record<string, string>;
    use_tm?: boolean;
  }) => apiFetch<TranslateResponse>("/translate", { method: "POST", body: JSON.stringify(payload) }),
  translateBatch: (payload: {
    text: string;
    source: string;
    targets: string[];
    engine?: string;
    preserve_code?: boolean;
    glossary?: Record<string, string>;
  }) =>
    apiFetch<{ results: Array<{ code: string; name: string; translation: string; elapsed_ms: number; qa: QAResult | null; error: string | null }> }>(
      "/translate/batch",
      { method: "POST", body: JSON.stringify(payload) }
    ),
  translateFile: (payload: {
    content: string;
    filename: string;
    source: string;
    target: string;
    engine?: string;
    preserve_code?: boolean;
    glossary?: Record<string, string>;
  }) =>
    apiFetch<{ filename: string; translated: string; count: number; elapsed_ms: number }>(
      "/translate/file",
      { method: "POST", body: JSON.stringify(payload) }
    ),
  sync: (payload: {
    source_path: string;
    targets: string[];
    source_lang?: string;
    engine?: string;
    glossary?: Record<string, string>;
  }) => apiFetch<SyncResponse>("/sync", { method: "POST", body: JSON.stringify(payload) }),
  hunt: (payload: { path: string; apply?: boolean; locale_out?: string; include_js_ts?: boolean }) =>
    apiFetch<{ count: number; findings: HuntFinding[]; applied: { files_modified: number; strings_extracted: number; locale_out: string } | null }>(
      "/hunt",
      { method: "POST", body: JSON.stringify(payload) }
    ),
  tmStats: () => apiFetch<TMStats>("/tm/stats"),
  tmEntries: (params?: { target_lang?: string; status?: string; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.target_lang) q.set("target_lang", params.target_lang);
    if (params?.status) q.set("status", params.status);
    if (params?.limit) q.set("limit", String(params.limit));
    const qs = q.toString();
    return apiFetch<{ count: number; entries: TMEntry[] }>(`/tm/entries${qs ? `?${qs}` : ""}`);
  },
  tmReview: (payload: {
    source_text: string;
    target_lang: string;
    target_text: string;
    glossary?: Record<string, string>;
    engine?: string;
    key_name?: string | null;
  }) => apiFetch<{ source_hash: string; target_lang: string; status: string; target_text: string }>("/tm/review", { method: "POST", body: JSON.stringify(payload) }),
};
