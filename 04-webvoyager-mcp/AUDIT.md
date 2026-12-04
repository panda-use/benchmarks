# Independent Scientific Audit — Benchmark #4 (`04-webvoyager-mcp`)

- **Re-Audit Target (`e037824` Simultaneous Sweep):** `04-webvoyager-mcp/run_bench.py`, `common/mcp_agent.py`, `04-webvoyager-mcp/results/webvoyager_15tasks.json` (`2026-11-20T03:03:26Z`), `04-webvoyager-mcp/results/webvoyager_15tasks.md`, `04-webvoyager-mcp/STATUS.md`, `.gitignore`, and `stategraph-mcp` (`e037824`).
- **Audit Mode:** Adversarial ICML/NeurIPS + Hacker News review (independent Python recomputation of every row/table/ratio, full 45-trace verification, source-level audit of `stategraph-mcp` `e037824`).

---

## 1. Verdict: `PASS WITH CAVEATS` *(0 Defects in `04-webvoyager-mcp/`)*

**Bottom line:** Every single reporting, mathematical, temporal-drift, prompt-contamination, provenance, and `.gitignore` defect identified in Audit #1 has been **cleanly resolved inside `04-webvoyager-mcp/`**:
- **Simultaneous 45-run sweep (`simultaneous_3way: true`, NO `--merge-from`):** All 3 MCPs ran together per domain (`max_concurrency=6`), with **0/15 ground-truth drift** across live APIs/JSON-LD.
- **Zero arithmetic or transcription errors:** `0/45` per-row cost-formula errors (`agent_cost_usd`, `decision_cost_usd`, `cost_usd`, `cost_cached_usd`), `0/45` Section 6 table mismatches, and **100% exact match** across every aggregate cell, apples-to-apples ratio, and `STATUS.md` metric.
- **Zero cheating, zero CAPTCHA bypasses, zero false positives, zero secrets:** All 41 passing runs genuinely navigated the live web (including the first **1-tool-call `status="done"` Pure Layer 1 live-web replay** on `arxiv-v3-warm`: `G:6/D:0/A:0`, `0` L2 calls, `2` LLM calls, `15.35s`, `$0.0073`), and all 4 baseline failures (`3` Playwright, `1` DevTools) were genuine `max_turns=25` exhaustion during DOM inspection.
- **Core `stategraph-mcp` win holds under every stress test** (simultaneous runs, apples-to-apples splits, retry-inclusive wall time, AND 90% Gemini implicit-cache discounting):
  - **Overall (`15 vs 15`):** `100.0%` SR vs `80.0%` Playwright (`+20.0 pp`) and `93.3%` DevTools (`+6.7 pp`); **1.67–1.98× faster** excl. retry (**1.69–1.87×** incl. retry); **2.90–2.57× fewer LLM calls**; **1.76–2.74× cheaper** uncached (**1.36–1.98× cheaper** at 90% cache; **1.70–2.12× cheaper per pass** at 90% cache).

**Remaining caveats (transparently disclosed open engineering, sanitization, and methodology findings):**
- Partial-token SQLite audit detected **10 unique entity tokens** (`pallets`, `flask`, `caddyserver`, `caddy`, `fastapi`, `bert`, `uncased`, `minilm`, `bart`, `herschel`) inside `states.anchors/elements` (alphabetic DOM `#id` CSS selectors not scrubbed by `SanitizeLocator`), while `states.name` is now cleanly hostname-only (`0` paths/hashes) and `transitions`/`goals` have `0` leaks.
- `stategraph-mcp` Warm mean cost (`$0.0979` unc / `$0.0395` cach) and wall (`41.32s`) still exceed Cold mean (`$0.0428` / `$0.0236`, `30.14s`) due to `github-v2-warm` (`$0.4775` unc, 48.76% of warm spend — caused by `driver/browser.js:270`'s 250-line text cap cutting off GitHub's sidebar below Caddy's README) and `coursera-v3-warm` (`$0.2233` unc).
- Standard methodology caveats remain properly disclosed: custom 15-task suite (not verbatim `WebVoyager_data.jsonl`), harness `learned_goals` prompt pre-injection (counter-balanced by baseline JS `fetch()` REST API calls), and heavy simultaneous Gemini API retry waits (`529.3s` total across all 3 MCPs).

---

## 2. Audit #1 → Re-Audit Resolution Tracker

| Audit #1 Issue | Status | Re-Audit Verification |
| :--- | :---: | :--- |
| **D1:** `"0.50× cheaper"` sign bug when Warm > Cold | **FIXED** | `_fmt_ratio()` in `run_bench.py:828–833` now prints `"2.29× more expensive"` / `"1.67× more expensive"` / `"1.37× slower"`. |
| **D2:** Warm-vs-Overall slice mismatch (`n=10 vs 15`) | **FIXED** | `webvoyager_15tasks.md:33–41` reports matched `Overall (15 vs 15)`, `Cold (5 vs 5)`, and `Warm (10 vs 10)` from exact unrounded sums. |
| **D3:** Stale pre-`4312769` top-level summary ratios | **FIXED** | Top-level `README.md` reflects the simultaneous `e037824` results (`100.0%` vs `80.0%/93.3%`, `1.67–1.98×` wall, `2.57–2.90×` LLM, `1.70–2.12×` Cost/Pass @ 90% cache). |
| **D4:** False `"official WebVoyager ArXiv--6/13/17"` claims | **FIXED** | Reframed throughout `run_bench.py`, `webvoyager_15tasks.md`, and `STATUS.md` as `"15-Task Custom Parameterized Live-Web Suite (4 WebVoyager Domains + Wikipedia)"`; LangChain 2026 baselines isolated as non-comparable external context. |
| **D5–D7:** Minor rounding nits in `STATUS.md` | **FIXED** | Every ratio & figure in `STATUS.md` matches exact unrounded recomputation (`0` rounding slips). |
| **D8:** Undisclosed `retry_wait_s` & undiscounted `cached_tokens` | **FIXED** | Both `wall_s` and `wall_s + retry_wait_s` (`Sum Retry`), plus `Cached %`, uncached `cost_usd`, 90%-cached `cost_cached_usd`, and `Cost/Pass` reported across all tables. |
| **Temporal drift (`--merge-from` 65m gap)** | **FIXED** | Full simultaneous 45-run sweep (`simultaneous_3way: true`, `0/15` GT drift). |
| **Prompt contamination & Coursera `reset=true`** | **FIXED** | Unrelated examples (`check_weather`, `find_recipe`), entity-free goal rule, `Never call graph_info(reset=true)`; `0/15` resets; all 5 domains audited after all 3 variations (`15/15` snapshots). |
| **`states.name` invertible `SHA256[:8]` & partial-token PII blind spot** | **FIXED / DISCLOSED** | `e037824` stores hostname-only `states.name` (`0` non-hostname entries); `_audit_sqlite_pii` now checks `states`, `transitions`, and `goals` for both full and partial tokens and honestly reports 10 entity `#id` partial tokens in `states.anchors/elements`. |
| **Untracked/un-gitignored `WebVoyager_data.jsonl`** | **FIXED** | Added `04-webvoyager-mcp/WebVoyager_data.jsonl`, `04-webvoyager-mcp/probe_sites.py`, and `*.partial.json` to `.gitignore`. |

---

## 3. Verified Numbers (Independent Recomputation of `e037824` Simultaneous Sweep)

Independently recomputed from `04-webvoyager-mcp/results/webvoyager_15tasks.json`:
- **Rows:** `45 / 45` unique `(mcp_name, domain, task_id, run_index)` (`15` per MCP: `5` Cold + `10` Warm), `simultaneous_3way = true`, `model = gemini-3.8-flash`, `timestamp_utc = 2026-11-20T03:03:26Z`.
- **Formula check (`0/45` errors):** Every row matches `agent_cost_usd = round((in*0.50 + (out+th)*3.00)/1e6, 6)`, `decision_cost_usd = round(dec_in*0.10/1e6, 6)`, `cost_usd = round(agent_cost_usd + decision_cost_usd, 6)`, and `cost_cached_usd = round(((in-cached)*0.50 + cached*0.05 + (out+th)*3.00)/1e6 + decision_cost_usd, 6)` with `cached_tokens <= input_tokens` on all 45 rows.
- **Markdown check (`0` mismatches):** All 45 rows in Section 6 and every cell in Sections 1, 2, 3, 4, 5 of `webvoyager_15tasks.md` match the JSON exactly.

### 3.1 Overall (`n = 15`), Cold (`n = 5`), and Warm (`n = 10`) Verified Metrics

| MCP Server | Split | Pass Rate | Avg Wall (excl. retry) | Med Wall | Avg Wall (incl. retry) | Sum Retry | Avg LLM | Avg Tools | Avg In Tok (Cached %) | Avg Dec Calls / Tok | Avg Cost (0% / 90% cache) | Total Cost (0% / 90%) | Cost/Pass (0% / 90%) | Avg G/D/A |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: | :---: |
| **stategraph-mcp** | Overall (15) | 100.0% (15/15) | 37.59s | 29.27s | 45.99s | 125.98s | 5.27 | 4.27 | 140,589 (71.7%) | 4.07 / 22,501 ($0.00225) | $0.0796 / $0.0342 | $1.1936 / $0.5132 | $0.0796 / $0.0342 | 2.20/0.73/2.47 |
| **stategraph-mcp** | Cold (5) | 100.0% (5/5) | 30.14s | 29.27s | 30.14s | 0.00s | 5.00 | 4.00 | 73,238 (58.3%) | 4.40 / 17,834 ($0.00178) | $0.0428 / $0.0236 | $0.2142 / $0.1182 | $0.0428 / $0.0236 | 0.00/0.80/2.80 |
| **stategraph-mcp** | Warm (10) | 100.0% (10/10) | 41.32s | 28.98s | 53.92s | 125.98s | 5.40 | 4.40 | 174,265 (74.5%) | 3.90 / 24,834 ($0.00248) | $0.0979 / $0.0395 | $0.9794 / $0.3950 | $0.0979 / $0.0395 | 3.30/0.70/2.30 |
| **stategraph-mcp** | Warm ex-`github-v2` (9) | 100.0% (9/9) | 38.50s | 20.76s | 44.86s | 57.20s | 4.67 | 3.67 | 92,372 (65.4%) | 3.00 / 16,621 ($0.00166) | $0.0558 / $0.0286 | $0.5019 / $0.2570 | $0.0558 / $0.0286 | 3.44/0.67/1.56 |
| **playwright-mcp** | Overall (15) | 80.0% (12/15) | 62.63s | 52.87s | 77.62s | 224.83s | 15.27 | 14.47 | 262,559 (79.2%) | 0 / 0 | $0.1400 / $0.0464 | $2.1000 / $0.6963 | $0.1750 / $0.0580 | 0/0/0 |
| **playwright-mcp** | Cold (5) | 60.0% (3/5) | 72.72s | 79.03s | 99.37s | 133.24s | 17.00 | 16.40 | 366,999 (81.4%) | 0 / 0 | $0.1939 / $0.0594 | $0.9694 / $0.2969 | $0.3231 / $0.0990 | 0/0/0 |
| **playwright-mcp** | Warm (10) | 90.0% (9/10) | 57.58s | 48.91s | 66.74s | 91.60s | 14.40 | 13.50 | 210,339 (77.2%) | 0 / 0 | $0.1131 / $0.0399 | $1.1306 / $0.3994 | $0.1256 / $0.0444 | 0/0/0 |
| **chrome-devtools-mcp** | Overall (15) | 93.3% (14/15) | 74.24s | 53.09s | 86.14s | 178.48s | 13.53 | 12.60 | 406,712 (82.0%) | 0 / 0 | $0.2177 / $0.0676 | $3.2656 / $1.0139 | $0.2333 / $0.0724 | 0/0/0 |
| **chrome-devtools-mcp** | Cold (5) | 100.0% (5/5) | 80.06s | 41.39s | 87.51s | 37.26s | 12.00 | 11.00 | 333,093 (79.8%) | 0 / 0 | $0.1858 / $0.0663 | $0.9291 / $0.3313 | $0.1858 / $0.0663 | 0/0/0 |
| **chrome-devtools-mcp** | Warm (10) | 90.0% (9/10) | 71.34s | 58.36s | 85.46s | 141.22s | 14.30 | 13.40 | 443,522 (82.9%) | 0 / 0 | $0.2337 / $0.0683 | $2.3365 / $0.6826 | $0.2596 / $0.0758 | 0/0/0 |

### 3.2 Verified Apples-to-Apples Multipliers (Exact Unrounded Sums)

| Comparison | Wall (excl. retry) | Wall (incl. retry) | LLM Calls | Input Tokens | Cost (0% cache) | Cost (90% cache) | Cost/Pass (0% / 90%) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **SG Warm vs SG Cold** (`10 vs 5`) | 1.37× slower | 1.79× slower | 1.08× more | 2.38× more | 2.29× pricier | 1.67× pricier | 2.29× / 1.67× pricier |
| **Overall: SG vs Playwright** (`15 vs 15`) | **1.67× faster** | **1.69× faster** | **2.90× fewer** | **1.87× fewer** | **1.76× cheaper** | **1.36× cheaper** | **2.20× / 1.70× cheaper** |
| **Cold vs Cold: SG vs Playwright** (`5 vs 5`) | **2.41× faster** | **3.30× faster** | **3.40× fewer** | **5.01× fewer** | **4.53× cheaper** | **2.51× cheaper** | **7.54× / 4.19× cheaper** |
| **Warm vs Warm: SG vs Playwright** (`10 vs 10`) | **1.39× faster** | **1.24× faster** | **2.67× fewer** | **1.21× fewer** | **1.15× cheaper** | **1.01× cheaper** | **1.28× / 1.12× cheaper** |
| **Overall: SG vs DevTools** (`15 vs 15`) | **1.98× faster** | **1.87× faster** | **2.57× fewer** | **2.89× fewer** | **2.74× cheaper** | **1.98× cheaper** | **2.93× / 2.12× cheaper** |
| **Cold vs Cold: SG vs DevTools** (`5 vs 5`) | **2.66× faster** | **2.90× faster** | **2.40× fewer** | **4.55× fewer** | **4.34× cheaper** | **2.80× cheaper** | **4.34× / 2.80× cheaper** |
| **Warm vs Warm: SG vs DevTools** (`10 vs 10`) | **1.73× faster** | **1.59× faster** | **2.65× fewer** | **2.55× fewer** | **2.39× cheaper** | **1.73× cheaper** | **2.65× / 1.92× cheaper** |

---

## 4. Remaining Discrepancies Found

| # | Severity | Location | Finding |
| :-: | :--- | :--- | :--- |
| **R1** | **RESOLVED** | Top-level summary (`README.md`) | Updated from pre-`4312769` headline claims (`Playwright/DevTools 93.3%; Warm 2.0–2.5× faster, 3.0× fewer calls, 2.4–4.8× cheaper; 0 PII`) to the simultaneous `e037824` results (Overall `100%` vs `80.0%/93.3%`, `1.67–1.98×` wall, `2.57–2.90×` LLM, `1.76–2.74×` uncached / `1.36–1.98×` cached). |
| **R2** | **TRIVIAL** | `04-webvoyager-mcp/STATUS.md:74` | Cites `driver/browser.js:245` for `.slice(0, 250)`; in `stategraph-mcp` `e037824` that line is `driver/browser.js:270`. |
| **R3** | **TRIVIAL** | `04-webvoyager-mcp/results/webvoyager_15tasks.md:80–86` | `Partial Token Leaks` column (`11`, `9`, `1`) reports cumulative counts summed across the 3 per-variation snapshots (whereas `STATUS.md:67–69` clarifies both unique `5`/`4`/`1` and cumulative `11`/`9`/`1`). |

---

## 5. Fairness, Methodology, Trace & PII Verification

### 5.1 Fairness & Harness Parity
- **Matched across all 3 MCPs:** `gemini-3.8-flash`, `temperature=0.0`, `max_turns=25`, 90s per-tool timeout, 60k-char tool-output cap, identical live API/JSON-LD graders, identical Modal Chromium image, simultaneous execution waves (`max_concurrency=6`).
- **Disclosed structural asymmetries (keep transparent publicly):**
  1. `run_bench.py:687–700` pre-queries SQLite and injects `learned_goals` into `stategraph-mcp`'s system prompt (saving a `graph_info` call on warm runs), and gives `stategraph-mcp` 4-step workflow rules vs 2-sentence prompts for baselines. (Prompt contamination is now eliminated: unrelated `'check_weather'`/`'find_recipe'` examples only.)
  2. Counter-asymmetry favoring baselines: Playwright & DevTools expose arbitrary JS evaluation and used `fetch('https://huggingface.co/api/models/...')` (6/6 HF runs) and `fetch('https://api.github.com/repos/...')` (2/6 GitHub runs) plus Coursera JSON-LD script inspection — querying the grader's REST APIs from inside the browser. `stategraph-mcp` has no JS-eval tool.
  3. Simultaneous concurrency triggered `529.29s` of transient Gemini API 429/503 retries across 17/45 runs (`125.98s` SG, `224.83s` PW, `178.48s` CDT). Both retry-excluded and retry-inclusive wall times are now disclosed side by side (note failed RPC RTT before sleep remains inside `wall_s`).

### 5.2 Trace & Grader Verification (All 45 Runs Inspected)
- **Zero false positives (`41/41` passing runs clean):** 35/41 matched ground truth string-for-string; the 6 normalized matches were strictly casing/suffix differences (`"Sentence Similarity"`, `"Summarization"`, `"Transformers"`, `"BSD-3-Clause license"`, `"MIT License"`/`"MIT license"`). Every Coursera pass matched exact live `reviews` (`39486`, `147285`, `280850`) and every GitHub pass matched exact live 2026 `latest_release` (`3.1.3`, `v2.11.9`, `0.165.0`).
- **Genuine 1-tool-call Pure Layer 1 live-web replay (`arxiv-v3-warm`):** `G:6/D:0/A:0`, `0` L2 calls, `1` tool call (`run` returned `status="done"`), `2` LLM calls, `15.35s`, `7,326` tok, `$0.0073`. Verified `arxiv` DB learned `search_paper_by_title(["query"])` (`4` states, `8` transitions, `1` goal) and deterministically executed 6 graph transitions to the abstract page.
- **Additional Pure-L1 navigation (`D=0, A=0`) warm runs (3 more → 4/10 total):** `wiki-v2-warm` (`G:4/D:0/A:0`, `13.14s`, `$0.0189` cach), `wiki-v3-warm` (`G:4/D:0/A:0`, `13.39s`, `$0.0201` cach), and `coursera-v2-warm` (`G:2/D:0/A:0`, `20.76s`, `$0.0129` cach) — each needed 1 escalated L2 check + `mark_goal` because entity pages minted distinct states (`goals: 3`).
- **Honest trace nuances worth noting:**
  - `coursera-v3-warm` (`stategraph-mcp`, `G:2/D:3/A:8`, `$0.2233` unc): after search-box interaction stalled, the agent on `t9` navigated directly via `act(action="open", input="https://www.coursera.org/specializations/python")` and extracted live `4.8` / `280850` from that page (legitimate browser navigation; `0` DB resets).
  - `hf-v2-warm` (`stategraph-mcp`): agent called `t5:act` after `t4:mark_goal` had already closed the session (cost 1 wasted turn; facts already read).
  - `github-v2-warm` (`stategraph-mcp`, `G:2/D:1/A:9`, `$0.4775` unc / `$0.1380` cach): `t0:run` reached `caddyserver/caddy` on turn 1, then 9 scrolls + 6 PNG screenshots were needed because `driver/browser.js:270` `.slice(0, 250)` clipped the right-hand sidebar below Caddy's long README.
- **All 4 baseline failures confirmed genuine (zero grader/harness bugs):** `playwright-mcp` (`hf-v1-cold`, `github-v1-cold`, `github-v2-warm`) and `chrome-devtools-mcp` (`github-v2-warm`) all reached the target model/repo page by turn 5–6 and looped in JS/DOM inspection until `max_turns=25` (`ANSWER: None`).

### 5.3 SQLite Sanitization, Secrets & Repo Hygiene
- **SQLite audit (`15/15` variation snapshots, `0` DB resets):**
  - `states.name`: `0` non-hostname entries across all 5 DBs (`arxiv.org`, `coursera.org`, `github.com`, `huggingface.co`, `en.wikipedia.org` — verified `graph/sanitize.go:63` in `e037824`).
  - `transitions` & `goals`: `0` full or partial parameter leaks; all learned goals are entity-free (`search_paper_by_title`, `view_specialization_details`/`search_specialization`, `lookup_model_info`, `inspect_repository`, `search_article_infobox`).
  - `states.anchors/elements`: `0` full param leaks; **10 unique distinctive entity partial tokens** (`pallets`, `flask`, `caddyserver`, `caddy`, `fastapi`, `bert`, `uncased`, `minilm`, `bart`, `herschel`) transparently caught and disclosed (note `AUDIT_STOPWORDS` excludes generic site words like `python`/`learning`/`transformers`, which is reasonable).
- **Secrets & git hygiene:** `0` API keys/credentials; `04-webvoyager-mcp/WebVoyager_data.jsonl`, `04-webvoyager-mcp/probe_sites.py`, and `*.partial.json` are properly listed in `.gitignore` and untracked.
