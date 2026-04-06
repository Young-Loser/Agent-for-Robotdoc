from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field


ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from robotdoc_rag.agent import payload_to_user_response, run_runtime_query, state_to_payload


app = FastAPI(title="robotdoc-agent", version="0.1.0")


class QueryInput(BaseModel):
    query: str = Field(..., description="User question.")
    query_id: str | None = Field(default=None)
    user_id: str | None = Field(default=None)
    session_id: str | None = Field(default=None)
    use_langgraph: bool = Field(default=False)


class EvidenceItemOutput(BaseModel):
    doc_id: str
    page_idx: int
    label: str
    source_run: str | None = None
    preview_url: str | None = None


class SimpleAnswerOutput(BaseModel):
    answer: str
    grounded: bool
    confidence: float
    strategy: str | None = None
    response_mode: str | None = None
    retrieval_run: str | None = None
    evidence_pages: list[str] = Field(default_factory=list)
    evidence_items: list[EvidenceItemOutput] = Field(default_factory=list)
    supported_claims: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    explanation: str = ""


EXAMPLE_QUERIES = [
    {
        "label": "Fact / benchmark",
        "query": "degrees of freedom 7",
        "query_id": "q003",
        "note": "Uses a benchmark-backed fact query.",
    },
    {
        "label": "Layout / benchmark",
        "query": "workspace diagram",
        "query_id": "q005",
        "note": "A visual layout question with multi-page behavior.",
    },
    {
        "label": "Semantic / benchmark",
        "query": "robot components",
        "query_id": "q010",
        "note": "Good for a strong grounded positive example.",
    },
    {
        "label": "Live query",
        "query": "what is the estop output category",
        "query_id": "",
        "note": "Leave query_id empty to avoid reusing a benchmark case.",
    },
]


DEMO_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>robotdoc-agent demo</title>
  <style>
    :root {
      --bg: #f4f1ea;
      --panel: #fffdf8;
      --ink: #1e1d1a;
      --muted: #6b675f;
      --accent: #0f766e;
      --accent-2: #c96f1a;
      --border: #d8d0c3;
      --soft: #eef5f4;
      --danger-bg: #f9eadb;
      --danger-ink: #9a4d00;
      --shadow: 0 8px 30px rgba(20, 20, 20, 0.06);
    }
    body {
      margin: 0;
      font-family: "IBM Plex Sans", "Segoe UI", sans-serif;
      background: linear-gradient(135deg, #efe8db 0%, #f7f4ed 45%, #e7f0ec 100%);
      color: var(--ink);
    }
    .wrap {
      max-width: 1080px;
      margin: 0 auto;
      padding: 40px 20px 60px;
    }
    .hero {
      margin-bottom: 24px;
    }
    .hero h1 {
      margin: 0 0 10px;
      font-size: 40px;
      line-height: 1.05;
    }
    .hero p {
      margin: 0;
      color: var(--muted);
      max-width: 780px;
      font-size: 16px;
    }
    .hero-meta {
      margin-top: 14px;
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }
    .top-grid {
      display: grid;
      grid-template-columns: 1.45fr 0.55fr;
      gap: 18px;
      align-items: start;
    }
    .grid {
      display: grid;
      grid-template-columns: 1.2fr 0.8fr;
      gap: 18px;
    }
    .subgrid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
    }
    .panel {
      background: rgba(255, 253, 248, 0.92);
      border: 1px solid var(--border);
      border-radius: 18px;
      box-shadow: var(--shadow);
      padding: 20px;
      backdrop-filter: blur(4px);
    }
    textarea, input, button {
      font: inherit;
    }
    textarea {
      width: 100%;
      min-height: 104px;
      border-radius: 14px;
      border: 1px solid var(--border);
      padding: 14px;
      background: #fff;
      resize: vertical;
      box-sizing: border-box;
    }
    .controls {
      display: flex;
      gap: 10px;
      margin-top: 14px;
      flex-wrap: wrap;
      align-items: start;
    }
    input {
      border-radius: 12px;
      border: 1px solid var(--border);
      padding: 10px 12px;
      background: #fff;
      min-width: 180px;
      box-sizing: border-box;
    }
    .query-id-wrap {
      display: grid;
      gap: 6px;
      min-width: 220px;
      flex: 1;
    }
    .hint {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
    }
    button {
      border: none;
      border-radius: 999px;
      padding: 11px 18px;
      background: var(--accent);
      color: white;
      cursor: pointer;
      font-weight: 600;
    }
    button:disabled {
      opacity: 0.6;
      cursor: wait;
    }
    .ghost {
      background: white;
      color: var(--ink);
      border: 1px solid var(--border);
    }
    .label {
      color: var(--muted);
      font-size: 13px;
      margin-bottom: 6px;
    }
    .section {
      margin-top: 18px;
    }
    .section-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
    }
    .small-btn {
      padding: 8px 12px;
      font-size: 12px;
    }
    .answer-card {
      min-height: 240px;
      display: flex;
      flex-direction: column;
    }
    .answer-main {
      flex: 1;
    }
    .answer {
      font-size: 18px;
      line-height: 1.6;
      white-space: pre-wrap;
    }
    .caption {
      color: var(--muted);
      font-size: 13px;
      line-height: 1.55;
    }
    .meta {
      display: grid;
      gap: 10px;
      margin-top: 16px;
    }
    .pillrow {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    .pill {
      border-radius: 999px;
      padding: 6px 10px;
      font-size: 12px;
      background: #e7f3f1;
      color: #0f5c57;
    }
    .warn {
      background: var(--danger-bg);
      color: var(--danger-ink);
    }
    .statusbar {
      margin-top: 16px;
      border-radius: 14px;
      background: var(--soft);
      border: 1px solid var(--border);
      padding: 12px 14px;
      font-size: 14px;
      color: var(--muted);
      line-height: 1.5;
    }
    .statusbar.warn {
      background: var(--danger-bg);
      color: var(--danger-ink);
    }
    .examples {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin-top: 18px;
    }
    .example {
      text-align: left;
      border-radius: 16px;
      border: 1px solid var(--border);
      background: #fff;
      padding: 14px;
      cursor: pointer;
      color: var(--ink);
    }
    .example strong {
      display: block;
      margin-bottom: 6px;
    }
    .example span {
      display: block;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }
    .mini-list {
      display: grid;
      gap: 10px;
      margin-top: 6px;
    }
    .mini-item {
      border-radius: 14px;
      border: 1px solid var(--border);
      background: #fff;
      padding: 12px;
    }
    .mini-item strong {
      display: block;
      margin-bottom: 6px;
    }
    .mini-item p {
      margin: 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }
    .history {
      display: grid;
      gap: 10px;
    }
    .history button {
      text-align: left;
      border-radius: 14px;
      padding: 12px;
      background: #fff;
      color: var(--ink);
      border: 1px solid var(--border);
      font-weight: 500;
    }
    .history .small {
      display: block;
      margin-top: 6px;
      color: var(--muted);
      font-size: 12px;
      font-weight: 400;
    }
    .evidence-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
      gap: 12px;
    }
    .evidence-card {
      border-radius: 16px;
      border: 1px solid var(--border);
      overflow: hidden;
      background: #fff;
    }
    .evidence-card img {
      width: 100%;
      height: 160px;
      object-fit: cover;
      display: block;
      background: #ede7da;
    }
    .evidence-card .body {
      padding: 12px;
      display: grid;
      gap: 6px;
    }
    .evidence-card .body strong {
      font-size: 14px;
    }
    .evidence-card .body span {
      color: var(--muted);
      font-size: 12px;
    }
    .empty-state {
      color: var(--muted);
      font-size: 14px;
      line-height: 1.5;
    }
    ul {
      margin: 8px 0 0 18px;
      padding: 0;
    }
    details {
      margin-top: 8px;
    }
    summary {
      cursor: pointer;
      color: var(--muted);
      font-size: 13px;
    }
    pre {
      margin: 0;
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-word;
      font-size: 12px;
      color: #3e3b35;
    }
    code {
      font-family: "IBM Plex Mono", "SFMono-Regular", monospace;
      font-size: 12px;
    }
    @media (max-width: 920px) {
      .top-grid,
      .grid,
      .subgrid {
        grid-template-columns: 1fr;
      }
    }
    @media (max-width: 840px) {
      .hero h1 {
        font-size: 32px;
      }
      .examples {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <h1>robotdoc-agent demo</h1>
      <p>Ask a question about robot manuals or datasheets. This demo uses the simplified runtime endpoint and highlights answer grounding, evidence pages, and claim-level support.</p>
      <div class="hero-meta">
        <span class="pill">agent runtime</span>
        <span class="pill">claim-level verification</span>
        <span class="pill">live retrieval / generation fallback</span>
      </div>
    </div>

    <div class="top-grid">
      <div class="panel">
        <div class="label">Question</div>
        <textarea id="query">degrees of freedom 7</textarea>
        <div class="controls">
          <div class="query-id-wrap">
            <input id="queryId" placeholder="Optional query_id, e.g. q003" value="q003" />
            <div id="queryIdHint" class="hint">If query text and query_id do not match, the runtime may reuse the benchmark-backed answer for that query_id.</div>
          </div>
          <button id="askBtn">Ask</button>
          <button id="clearBtn" class="ghost">Clear query_id</button>
        </div>
        <div id="statusBar" class="statusbar">Ready. Tip: leave query_id empty when testing a new, non-benchmark question.</div>

        <div class="section">
          <div class="label">Example Queries</div>
          <div id="examples" class="examples"></div>
        </div>
      </div>

      <div class="panel">
        <div class="label">How To Read This Demo</div>
        <div class="mini-list">
          <div class="mini-item">
            <strong>Benchmark mode</strong>
            <p>Use a matching <code>query_id</code> when you want to replay benchmark-backed behavior for a known example.</p>
          </div>
          <div class="mini-item">
            <strong>Live mode</strong>
            <p>Leave <code>query_id</code> empty for new questions so the runtime can use live retrieval and live multimodal generation.</p>
          </div>
          <div class="mini-item">
            <strong>Grounding</strong>
            <p>Supported and unsupported claims come from OCR-aware verification over the retrieved evidence pages.</p>
          </div>
        </div>
      </div>
    </div>

    <div class="grid section">
      <div class="panel answer-card">
        <div class="label">Answer</div>
        <div class="answer-main">
          <div id="answer" class="answer">Run a query to see the result.</div>
          <div id="explanation" class="caption" style="margin-top: 14px;">The runtime explanation will appear here.</div>
        </div>
        <div class="meta">
          <div class="pillrow" id="metaPills"></div>
        </div>
      </div>

      <div class="panel">
        <div class="section-head">
          <div class="label">Recent Queries</div>
          <button id="clearHistoryBtn" class="ghost small-btn">Clear</button>
        </div>
        <div id="history" class="history">
          <div class="empty-state">Your recent demo queries will appear here.</div>
        </div>
      </div>
    </div>

    <div class="panel section">
      <div class="label">Evidence Pages</div>
      <div id="evidence" class="evidence-grid"></div>
    </div>

    <div class="subgrid section">
      <div class="panel">
        <div class="section-head">
          <div class="label">Supported Claims</div>
          <button id="copySupportedBtn" class="ghost small-btn">Copy</button>
        </div>
        <div id="supported"></div>
      </div>
      <div class="panel">
        <div class="section-head">
          <div class="label">Unsupported Claims / Issues</div>
          <button id="copyUnsupportedBtn" class="ghost small-btn">Copy</button>
        </div>
        <div id="unsupported"></div>
      </div>
    </div>

    <div class="panel section">
      <details>
        <summary>Raw Simplified Response</summary>
        <pre id="raw"></pre>
      </details>
    </div>
  </div>

  <script>
    const askBtn = document.getElementById('askBtn');
    const clearBtn = document.getElementById('clearBtn');
    const clearHistoryBtn = document.getElementById('clearHistoryBtn');
    const queryEl = document.getElementById('query');
    const queryIdEl = document.getElementById('queryId');
    const queryIdHintEl = document.getElementById('queryIdHint');
    const statusBarEl = document.getElementById('statusBar');
    const answerEl = document.getElementById('answer');
    const explanationEl = document.getElementById('explanation');
    const evidenceEl = document.getElementById('evidence');
    const supportedEl = document.getElementById('supported');
    const unsupportedEl = document.getElementById('unsupported');
    const rawEl = document.getElementById('raw');
    const metaPillsEl = document.getElementById('metaPills');
    const examplesEl = document.getElementById('examples');
    const historyEl = document.getElementById('history');
    const copySupportedBtn = document.getElementById('copySupportedBtn');
    const copyUnsupportedBtn = document.getElementById('copyUnsupportedBtn');

    const examples = __EXAMPLES__;
    const historyKey = 'robotdoc-agent-demo-history';

    function escapeHtml(text) {
      return String(text)
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#39;');
    }

    function renderList(el, items, emptyText) {
      if (!items || items.length === 0) {
        el.innerHTML = `<div>${emptyText}</div>`;
        return;
      }
      el.innerHTML = `<ul>${items.map(item => `<li>${escapeHtml(item)}</li>`).join('')}</ul>`;
    }

    function setStatus(text, kind='normal') {
      statusBarEl.textContent = text;
      statusBarEl.className = kind === 'warn' ? 'statusbar warn' : 'statusbar';
    }

    function updateQueryHint() {
      const query = queryEl.value.trim().toLowerCase();
      const queryId = queryIdEl.value.trim();
      if (!queryId) {
        queryIdHintEl.textContent = 'No query_id set. This is best for new questions that should use live runtime behavior.';
        return;
      }
      const matched = examples.find(item => item.query_id === queryId);
      if (!matched) {
        queryIdHintEl.textContent = 'query_id is set, but not one of the built-in demo examples. Make sure it matches the intended benchmark query.';
        return;
      }
      if (matched.query.toLowerCase() !== query) {
        queryIdHintEl.textContent = `Warning: ${queryId} usually maps to "${matched.query}". If you keep this mismatch, the runtime may reuse the cached benchmark answer.`;
        return;
      }
      queryIdHintEl.textContent = `query_id matches the benchmark example "${matched.query}".`;
    }

    function loadHistory() {
      try {
        return JSON.parse(localStorage.getItem(historyKey) || '[]');
      } catch (err) {
        console.warn(err);
        return [];
      }
    }

    function saveHistoryEntry(entry) {
      const existing = loadHistory().filter(item => !(item.query === entry.query && item.query_id === entry.query_id));
      existing.unshift(entry);
      localStorage.setItem(historyKey, JSON.stringify(existing.slice(0, 6)));
      renderHistory();
    }

    function renderHistory() {
      const items = loadHistory();
      if (!items.length) {
        historyEl.innerHTML = '<div class="empty-state">Your recent demo queries will appear here.</div>';
        return;
      }
      historyEl.innerHTML = items.map((item, idx) => `
        <button data-history-idx="${idx}">
          ${escapeHtml(item.query)}
          <span class="small">query_id: ${escapeHtml(item.query_id || '(empty)')} | mode: ${escapeHtml(item.response_mode || 'unknown')}</span>
        </button>
      `).join('');
      historyEl.querySelectorAll('[data-history-idx]').forEach(btn => {
        btn.addEventListener('click', () => {
          const item = items[Number(btn.dataset.historyIdx)];
          queryEl.value = item.query;
          queryIdEl.value = item.query_id || '';
          updateQueryHint();
          setStatus(`Loaded recent query: ${item.query}`, 'normal');
        });
      });
    }

    function renderExamples() {
      examplesEl.innerHTML = examples.map((item, idx) => `
        <button class="example" data-idx="${idx}">
          <strong>${escapeHtml(item.label)}</strong>
          <span>${escapeHtml(item.query)}</span>
          <span>query_id: ${escapeHtml(item.query_id || '(empty)')}</span>
          <span>${escapeHtml(item.note)}</span>
        </button>
      `).join('');
      examplesEl.querySelectorAll('.example').forEach(btn => {
        btn.addEventListener('click', () => {
          const item = examples[Number(btn.dataset.idx)];
          queryEl.value = item.query;
          queryIdEl.value = item.query_id || '';
          updateQueryHint();
          setStatus(`Loaded example: ${item.label}`, 'normal');
        });
      });
    }

    async function copyText(lines) {
      const text = (lines || []).join('\\n');
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
      } catch (err) {
        console.warn(err);
      }
    }

    function renderEvidence(items) {
      if (!items || items.length === 0) {
        evidenceEl.innerHTML = '<div class="empty-state">No evidence pages were returned.</div>';
        return;
      }
      evidenceEl.innerHTML = items.map(item => `
        <div class="evidence-card">
          <img src="${item.preview_url}" alt="${escapeHtml(item.label)} preview" loading="lazy" />
          <div class="body">
            <strong>${escapeHtml(item.label)}</strong>
            <span>source run: ${escapeHtml(item.source_run || 'unknown')}</span>
          </div>
        </div>
      `).join('');
    }

    async function ask() {
      const query = queryEl.value.trim();
      const query_id = queryIdEl.value.trim() || null;
      if (!query) return;
      askBtn.disabled = true;
      askBtn.textContent = 'Running...';
      setStatus('Running agent runtime. New queries may be slower because they can trigger live retrieval and live generation.', 'normal');

      try {
        const resp = await fetch('/qa/simple', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({query, query_id})
        });
        if (!resp.ok) {
          throw new Error(`HTTP ${resp.status}`);
        }
        const data = await resp.json();
        answerEl.textContent = data.answer || '(no answer)';
        explanationEl.textContent = data.explanation || 'No explanation was returned.';
        renderEvidence(data.evidence_items || []);
        renderList(supportedEl, data.supported_claims, 'No explicitly supported claims.');
        renderList(
          unsupportedEl,
          [...(data.unsupported_claims || []), ...(data.issues || [])],
          'No unsupported claims or issues.'
        );
        rawEl.textContent = JSON.stringify(data, null, 2);
        metaPillsEl.innerHTML = [
          `<span class="pill">${escapeHtml(data.strategy || 'unknown strategy')}</span>`,
          `<span class="pill">${escapeHtml(data.response_mode || 'unknown mode')}</span>`,
          `<span class="pill">${escapeHtml(data.retrieval_run || 'unknown retrieval')}</span>`,
          `<span class="pill ${data.grounded ? '' : 'warn'}">grounded=${data.grounded}</span>`,
          `<span class="pill">confidence=${data.confidence}</span>`
        ].join('');
        saveHistoryEntry({
          query,
          query_id: query_id || '',
          response_mode: data.response_mode || 'unknown'
        });
        if (data.issues && data.issues.length > 0) {
          setStatus(`Completed with caution: ${data.issues.join(', ')}`, 'warn');
        } else {
          setStatus('Completed successfully. The simplified response is shown below.', 'normal');
        }
      } catch (err) {
        answerEl.textContent = 'Request failed.';
        explanationEl.textContent = 'The request did not complete successfully.';
        evidenceEl.innerHTML = '<div class="empty-state">No evidence preview is available because the request failed.</div>';
        rawEl.textContent = String(err);
        setStatus(`Request failed: ${err}`, 'warn');
      } finally {
        askBtn.disabled = false;
        askBtn.textContent = 'Ask';
      }
    }

    clearBtn.addEventListener('click', () => {
      queryIdEl.value = '';
      updateQueryHint();
      setStatus('query_id cleared. The next request will prefer live runtime behavior.', 'normal');
    });
    clearHistoryBtn.addEventListener('click', () => {
      localStorage.removeItem(historyKey);
      renderHistory();
      setStatus('Recent demo history cleared.', 'normal');
    });
    askBtn.addEventListener('click', ask);
    queryEl.addEventListener('keydown', (event) => {
      if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') {
        ask();
      }
    });
    queryEl.addEventListener('input', updateQueryHint);
    queryIdEl.addEventListener('input', updateQueryHint);
    copySupportedBtn.addEventListener('click', () => copyText(JSON.parse(rawEl.textContent || '{}').supported_claims || []));
    copyUnsupportedBtn.addEventListener('click', () => {
      const raw = JSON.parse(rawEl.textContent || '{}');
      copyText([...(raw.unsupported_claims || []), ...(raw.issues || [])]);
    });
    renderExamples();
    renderHistory();
    updateQueryHint();
  </script>
</body>
</html>
"""


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/demo/examples")
def demo_examples() -> list[dict[str, str]]:
    return EXAMPLE_QUERIES


@app.get("/", response_class=HTMLResponse)
def demo() -> HTMLResponse:
    return HTMLResponse(DEMO_HTML.replace("__EXAMPLES__", json.dumps(EXAMPLE_QUERIES)))


@app.get("/page-image/{doc_id}/{page_idx}")
def page_image(doc_id: str, page_idx: int) -> FileResponse:
    image_path = ROOT / "data" / "pages" / doc_id / f"page_{page_idx:04d}.png"
    if not image_path.exists():
        raise HTTPException(status_code=404, detail="Page image not found.")
    return FileResponse(image_path)


@app.post("/qa")
def qa(payload: QueryInput) -> dict:
    state = run_runtime_query(
        query=payload.query,
        query_id=payload.query_id,
        user_id=payload.user_id,
        session_id=payload.session_id,
        use_langgraph=payload.use_langgraph,
    )
    return state_to_payload(state)


@app.post("/qa/simple", response_model=SimpleAnswerOutput)
def qa_simple(payload: QueryInput) -> SimpleAnswerOutput:
    state = run_runtime_query(
        query=payload.query,
        query_id=payload.query_id,
        user_id=payload.user_id,
        session_id=payload.session_id,
        use_langgraph=payload.use_langgraph,
    )
    return SimpleAnswerOutput(**payload_to_user_response(state_to_payload(state)))
