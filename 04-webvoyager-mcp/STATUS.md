# Benchmark #4: 15-Task Custom Parameterized Live-Web Suite (4 WebVoyager Domains + Wikipedia) — Status

- **Status:** **COMPLETE** (**45 / 45 simultaneous live web runs** on Modal, NO `--merge-from`; `stategraph-mcp` `e037824`; **0/45 CAPTCHA blocks**)
- **Task Provenance Disclosure:** This is a **15-task custom parameterized live-web workflow suite** (5 non-CAPTCHA domains × 3 entity variations per workflow template) covering **4 domains from WebVoyager** (`ArXiv`, `Coursera`, `HuggingFace`, `GitHub`) plus **`Wikipedia`** (not in WebVoyager). None of the 15 prompts are verbatim `WebVoyager_data.jsonl` tasks; they are custom single-entity search-and-extract workflows designed to evaluate Cold-vs-Parameterized-Warm generalization with live programmatic grading.
- **Model & Harness Parity:** `gemini-3.8-flash` (`temperature=0.0`, `max_turns=25`, 90s per-tool timeout, identical user prompts, schemas, live API/JSON-LD graders, and Modal Chromium image). All 3 MCPs ran simultaneously per domain in matched waves (`max_concurrency=6`).
- **End-to-End Cost & Latency Accounting:**
  - Uncached list price (`cost_usd`): `$0.50/1M` input + `$3.00/1M` output+thoughts + `$0.10/1M` `gemini-decision-1` Layer 2 input tokens (every call metered, including escalated calls).
  - 90% Gemini implicit-cache price (`cost_cached_usd`): `$0.05/1M` on `cached_tokens` + `$0.50/1M` uncached input + `$3.00/1M` output+thoughts + full `$0.10/1M` Layer 2 `decision_cost_usd`.
  - Both retry-excluded `wall_s` and retry-inclusive `wall_s + retry_wait_s` are reported.
- **Artifacts:**
  - Runner: `04-webvoyager-mcp/run_bench.py`
  - Raw JSON: `04-webvoyager-mcp/results/webvoyager_15tasks.json` (45 simultaneous rows + per-variation SQLite audits)
  - Full Report: `04-webvoyager-mcp/results/webvoyager_15tasks.md`

## Selected Non-CAPTCHA Live Web Domains (5 Domains × 3 Variations = 15 Tasks)

Pre-flight Modal probing excluded Cambridge Dictionary because `/search/direct/` triggers Cloudflare security verification from Modal IPs; Coursera replaced it:

1. **ArXiv** (`https://arxiv.org/search/`, WebVoyager domain): Title search → abstract page extraction (`arxiv_id`, `first_author`, `submitted_year`, `primary_subject_code`), graded live against ArXiv Atom API.
2. **Coursera** (`https://www.coursera.org/`, WebVoyager domain): Specialization lookup (`title`, `num_courses`, `level`, `rating`, live `reviews` count ±1%), graded live against Coursera JSON-LD + HTML.
3. **HuggingFace** (`https://huggingface.co/models`, WebVoyager domain): Model search → model card extraction (`model_id`, `task`, `library`, `license`), graded live against HuggingFace Hub API.
4. **GitHub** (`https://github.com/search`, WebVoyager domain): Repository search → repo page extraction (`full_name`, `primary_language`, `license`, live `latest_release` tag), graded live against GitHub REST API.
5. **Wikipedia** (`https://en.wikipedia.org/wiki/Main_Page`, non-WebVoyager domain): Space observatory search → infobox extraction (`title`, `cospar_id`, `satcat_no`, `launch_year`), graded live against Wikipedia MediaWiki API.

## Headline Results (Simultaneous 45-Run Sweep on `stategraph-mcp` `e037824`)

| MCP Server | Split | Pass Rate | Avg Wall (excl. retry) | Med Wall | Avg Wall (incl. retry) | Sum Retry | Avg LLM | Avg In Tok (Cached %) | Avg Dec Calls / Tok | Avg Cost (0% / 90% cache) | Cost / Pass (0% / 90%) | Avg G/D/A |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: |
| **stategraph-mcp** | **Overall (15)** | **100.0% (15/15)** | **37.59s** | **29.27s** | **45.99s** | 125.98s | **5.27** | **140,589 (71.7%)** | 4.07 / 22,501 ($0.00225) | **$0.0796 / $0.0342** | **$0.0796 / $0.0342** | 2.20 / 0.73 / 2.47 |
| **stategraph-mcp** | **Cold (Var 1, n=5)** | **100.0% (5/5)** | **30.14s** | **29.27s** | **30.14s** | 0.00s | **5.00** | **73,238 (58.3%)** | 4.40 / 17,834 ($0.00178) | **$0.0428 / $0.0236** | **$0.0428 / $0.0236** | 0.00 / 0.80 / 2.80 |
| **stategraph-mcp** | **Param Warm (Var 2–3, n=10)** | **100.0% (10/10)** | **41.32s** | **28.98s** | **53.92s** | 125.98s | **5.40** | **174,265 (74.5%)** | 3.90 / 24,834 ($0.00248) | **$0.0979 / $0.0395** | **$0.0979 / $0.0395** | 3.30 / 0.70 / 2.30 |
| **playwright-mcp** | Overall (15) | 80.0% (12/15) | 62.63s | 52.87s | 77.62s | 224.83s | 15.27 | 262,559 (79.2%) | — | $0.1400 / $0.0464 | $0.1750 / $0.0580 | — |
| **playwright-mcp** | Cold (Var 1, n=5) | 60.0% (3/5) | 72.72s | 79.03s | 99.37s | 133.24s | 17.00 | 366,999 (81.4%) | — | $0.1939 / $0.0594 | $0.3231 / $0.0990 | — |
| **playwright-mcp** | Warm (Var 2–3, n=10) | 90.0% (9/10) | 57.58s | 48.91s | 66.74s | 91.60s | 14.40 | 210,339 (77.2%) | — | $0.1131 / $0.0399 | $0.1256 / $0.0444 | — |
| **chrome-devtools-mcp** | Overall (15) | 93.3% (14/15) | 74.24s | 53.09s | 86.14s | 178.48s | 13.53 | 406,712 (82.0%) | — | $0.2177 / $0.0676 | $0.2333 / $0.0724 | — |
| **chrome-devtools-mcp** | Cold (Var 1, n=5) | 100.0% (5/5) | 80.06s | 41.39s | 87.51s | 37.26s | 12.00 | 333,093 (79.8%) | — | $0.1858 / $0.0663 | $0.1858 / $0.0663 | — |
| **chrome-devtools-mcp** | Warm (Var 2–3, n=10) | 90.0% (9/10) | 71.34s | 58.36s | 85.46s | 141.22s | 14.30 | 443,522 (82.9%) | — | $0.2337 / $0.0683 | $0.2596 / $0.0758 | — |

### Apples-to-Apples Key Multipliers (Exact Unrounded Sums)

- **Overall (`15 vs 15`):**
  - `stategraph-mcp` vs `playwright-mcp`: **+20.0 pp SR** (`100.0%` vs `80.0%`), **1.67× faster wall** (**1.69× incl. retry**), **2.90× fewer LLM calls**, **1.87× fewer input tokens**, **1.76× cheaper uncached / 1.36× cheaper at 90% cache** (**2.20× / 1.70× cheaper per pass**).
  - `stategraph-mcp` vs `chrome-devtools-mcp`: **+6.7 pp SR** (`100.0%` vs `93.3%`), **1.98× faster wall** (**1.87× incl. retry**), **2.57× fewer LLM calls**, **2.89× fewer input tokens**, **2.74× cheaper uncached / 1.98× cheaper at 90% cache** (**2.93× / 2.12× cheaper per pass**).
- **Cold vs Cold (`5 vs 5`):**
  - `stategraph-mcp` vs `playwright-mcp`: **+40.0 pp SR** (`100.0%` vs `60.0%`), **2.41× faster wall** (**3.30× incl. retry**), **3.40× fewer LLM calls**, **5.01× fewer input tokens**, **4.53× cheaper uncached / 2.51× cheaper at 90% cache**.
  - `stategraph-mcp` vs `chrome-devtools-mcp`: `100.0%` vs `100.0%` SR, **2.66× faster wall** (**2.90× incl. retry**), **2.40× fewer LLM calls**, **4.55× fewer input tokens**, **4.34× cheaper uncached / 2.80× cheaper at 90% cache**.
- **Warm vs Warm (`10 vs 10`):**
  - `stategraph-mcp` vs `playwright-mcp`: **+10.0 pp SR** (`100.0%` vs `90.0%`), **1.39× faster wall** (**1.24× incl. retry**), **2.67× fewer LLM calls**, **1.21× fewer input tokens**, **1.15× cheaper uncached / 1.01× cheaper at 90% cache**.
  - `stategraph-mcp` vs `chrome-devtools-mcp`: **+10.0 pp SR** (`100.0%` vs `90.0%`), **1.73× faster wall** (**1.59× incl. retry**), **2.65× fewer LLM calls**, **2.55× fewer input tokens**, **2.39× cheaper uncached / 1.73× cheaper at 90% cache**.
- **SG Warm (`n = 10`) vs SG Cold (`n = 5`):**
  - Warm mean was **1.37× slower** (`41.32s` vs `30.14s`, though median improved slightly `29.27s → 28.98s`) and **2.29× more expensive uncached / 1.67× cached** (`$0.0979` vs `$0.0428`), driven by two warm outliers: `github-v2-warm` (`$0.4775` / `$0.1380` cached, **48.76%** of 10-task warm uncached spend — see finding below) and `coursera-v3-warm` (`$0.2233` / `$0.0758` cached, fallback when Python for Everybody was not on Coursera's homepage fold). Excluding `github-v2-warm`, the other 9/10 warm runs averaged `38.50s` (median **`20.76s`**) and **`$0.0558` uncached / `$0.0286` cached**.
- **Standout Pure Layer 1 Live-Web Replays on Unseen Entities:**
  - **`arxiv-v3-warm`** (`Denoising Diffusion Probabilistic Models`): **1-tool-call `status="done"` Pure Layer 1 replay (`G:6/D:0/A:0`, `0` Layer 2 calls)** in **15.35s**, **2 LLM calls**, `7,326` input tokens, **`$0.0073` total cost** (both 0% & 90% cache) — vs Playwright (`59.42s + 37.67s retry`, 18 LLM, `$0.2596 / $0.0684`) and DevTools (`53.09s + 8.17s retry`, 13 LLM, `$0.2387 / $0.0765`).
  - **`wiki-v2-warm` (`IXPE`) & `wiki-v3-warm` (`Herschel Space Observatory`)**: Both **`G:4/D:0/A:0`** in **13.14s** (`$0.0258 / $0.0189`) and **13.39s** (`$0.0275 / $0.0201`), 3 LLM calls each (2.38× faster than Playwright Warm `31.56s`, 3.31× faster than DevTools Warm `43.87s`).
  - **`coursera-v2-warm`** (`Deep Learning Specialization`): **`G:2/D:0/A:0`**, **20.76s**, 3 LLM calls, **`$0.0172 / $0.0129`**.
  - **`github-v3-warm`** (`fastapi/fastapi`): **`G:2/D:1/A:0`**, **37.20s**, 3 LLM calls, **`$0.0255 / $0.0191`**.
- **External Context (Non-Comparable Published 2026 LangChain WebVoyager Baselines):** Published LangChain Playwright MCP (`78% SR | ~52s avg | 26 turns | $0.27/task`) and Stagehand v4 (`90% SR | 17.4s med | 10 turns | $0.02/task`) use a different broader WebVoyager task pool and harness/model and are shown in `results/webvoyager_15tasks.md` strictly as external reference context.

## Structural SQLite Graph Sanitization Audit (Audited After Every Variation)

All 5 domain SQLite databases were audited after **every variation** (`3/3` snapshots per domain, `15/15` total; no DB resets occurred):
- **Hostname-only `states.name` (`e037824`):** **0** non-hostname entries across all 5 DBs (`arxiv.org`, `coursera.org`, `github.com`, `huggingface.co`, `en.wikipedia.org` — zero URL paths and zero path hashes).
- **Full parameter leaks (`states`, `transitions`, `goals`):** **0 / 15** across all domains.
- **`transitions` & `goals` leaks (full or partial):** **0** across all domains (all learned goal names were generic and entity-free).
- **Partial distinctive-token leaks in `states.anchors/elements` (honest open hardening finding):**
  - `ArXiv`: **0** · `Coursera`: **0**
  - `GitHub`: **5 unique tokens** (`pallets`, `flask`, `caddyserver`, `caddy`, `fastapi`; 11 cumulative hits across 3 snapshots)
  - `HuggingFace`: **4 unique tokens** (`bert`, `uncased`, `minilm`, `bart`; 9 cumulative hits)
  - `Wikipedia`: **1 unique token** (`herschel`; 1 hit)
  - *Root cause:* Entity pages embed alphabetic DOM `#id` CSS attributes containing page/entity tokens (e.g. `#user-content-flask`, `#heading-herschel`) which `driver/browser.js` uses as CSS anchors and `graph/sanitize.go`'s `SanitizeLocator` does not scrub (it currently strips emails, phones, UUIDs, ≥12-char hex, and ≥5-digit numbers). Runtime page content and parameters also transit ephemerally to external Gemini APIs (Layer 2 & Layer 3).

## Open Engineering Finding on `e037824` (`github-v2-warm`)

- On `github-v2-warm` (`caddyserver/caddy`), `stategraph-mcp`'s `run` (`G:2/D:1`) navigated directly to the repository page on turn 1, but even with `maxRenderedText = 16000` (`driver/driver.go`), `driver/browser.js:270` still slices extracted text at `.slice(0, 250)` lines. Caddy's >250-line README pushed GitHub's right-hand `Releases` / `Languages` sidebar past line 250, forcing 9 scroll actions + 6 PNG screenshots (`911,305` input tokens, `$0.4775` uncached / `$0.1380` cached). Meanwhile both `playwright-mcp` and `chrome-devtools-mcp` failed (`max_turns=25`) on the same `github-v2-warm` task.
