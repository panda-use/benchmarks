# Benchmark #4: 15-Task Custom Parameterized Live-Web Suite (4 WebVoyager Domains + Wikipedia)

- **Scope:** 5 non-CAPTCHA live web domains × 3 parameterized variations × 3 MCPs = **45 live web runs** (`ArXiv`, `Coursera`, `HuggingFace`, `GitHub` from WebVoyager's domain set + `Wikipedia`; custom single-entity lookup templates, **not** verbatim `WebVoyager_data.jsonl` tasks).
- **Execution Mode:** Simultaneous single-run sweep across all 3 MCPs (no `--merge-from`).
- **Calling Agent Model:** `gemini-3.8-flash` (`temperature=0.0`, `max_turns=25`, identical prompts/schemas/grading across all 3 MCPs; list price `$0.50/1M` input, `$3.00/1M` output+thoughts; 90% Gemini implicit-cache rate `$0.05/1M` cached input).
- **End-to-End Cost Metering:** `cost_usd = agent_cost_usd + decision_cost_usd` (0% cache discount) and `cost_cached_usd` (90% Gemini cache discount on `cached_tokens` + full Layer 2 `decision_cost_usd` at `$0.10/1M` input tokens for every `gemini-decision-1` call including escalated calls).
- **Latency Accounting:** Both retry-excluded `wall_s` and retry-inclusive `wall_s + retry_wait_s` are reported.
- **Protocol:** Variation 1 = Cold (empty SQLite DB for `stategraph-mcp`), Variations 2–3 = Parameterized Warm (unseen papers/courses/models/repos/observatories on the same workflow template).
- **Grading:** 100% objective programmatic verification against live official APIs / JSON-LD (ArXiv Atom API, Coursera JSON-LD, HuggingFace Hub API, GitHub REST API, Wikipedia MediaWiki API) + anti-shortcut check (`tool_calls >= 1`).
- **CAPTCHA / Bot Blocks Encountered:** 0 / 45 runs (Cambridge Dictionary was excluded during pre-flight Modal probing because `/search/direct/` triggers Cloudflare bot verification; replaced with Coursera).

## 1. Overall Summary (Cold + Parameterized Warm Combined, `n = 15` per MCP)

| MCP Server | Tasks | Pass Rate | Avg Wall (excl. retry) | Med Wall | Avg Wall (incl. retry) | Sum Retry | Avg LLM | Avg Tools | Avg In Tok (Cached %) | Avg Dec Calls / Tok | Avg Cost (0% disc.) | Avg Cost (90% cache) | Total Cost (0% / 90%) | Avg G/D/A |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | :---: | :---: |
| **stategraph-mcp** | 15 | 100.0% (15/15) | 37.59s | 29.27s | 45.99s | 125.98s | 5.27 | 4.27 | 140,589 (71.7%) | 4.07 / 22,501 | $0.0796 | $0.0342 | $1.1936 / $0.5132 | 2.20/0.73/2.47 |
| **playwright-mcp** | 15 | 80.0% (12/15) | 62.63s | 52.87s | 77.62s | 224.83s | 15.27 | 14.47 | 262,559 (79.2%) | 0.00 / 0 | $0.1400 | $0.0464 | $2.1000 / $0.6963 | 0.00/0.00/0.00 |
| **chrome-devtools-mcp** | 15 | 93.3% (14/15) | 74.24s | 53.09s | 86.14s | 178.48s | 13.53 | 12.60 | 406,712 (82.0%) | 0.00 / 0 | $0.2177 | $0.0676 | $3.2656 / $1.0139 | 0.00/0.00/0.00 |

## 2. Cold (Variation 1, `n = 5`) vs Parameterized Warm (Variations 2–3, `n = 10`)

| MCP Server | Split | Tasks | Pass Rate | Avg Wall (excl. retry) | Med Wall | Avg Wall (incl. retry) | Avg LLM | Avg In Tok (Cached %) | Avg Dec Calls / Tok | Avg Cost (0% disc.) | Avg Cost (90% cache) | Avg G/D/A |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | :---: |
| **stategraph-mcp** | Cold (Var 1) | 5 | 100.0% (5/5) | 30.14s | 29.27s | 30.14s | 5.00 | 73,238 (58.3%) | 4.40 / 17,834 | $0.0428 | $0.0236 | 0.00/0.80/2.80 |
| **stategraph-mcp** | Param Warm (Var 2–3) | 10 | 100.0% (10/10) | 41.32s | 28.98s | 53.92s | 5.40 | 174,265 (74.5%) | 3.90 / 24,834 | $0.0979 | $0.0395 | 3.30/0.70/2.30 |
| **playwright-mcp** | Cold (Var 1) | 5 | 60.0% (3/5) | 72.72s | 79.03s | 99.37s | 17.00 | 366,999 (81.4%) | 0.00 / 0 | $0.1939 | $0.0594 | 0.00/0.00/0.00 |
| **playwright-mcp** | Param Warm (Var 2–3) | 10 | 90.0% (9/10) | 57.58s | 48.91s | 66.74s | 14.40 | 210,339 (77.2%) | 0.00 / 0 | $0.1131 | $0.0399 | 0.00/0.00/0.00 |
| **chrome-devtools-mcp** | Cold (Var 1) | 5 | 100.0% (5/5) | 80.06s | 41.39s | 87.51s | 12.00 | 333,093 (79.8%) | 0.00 / 0 | $0.1858 | $0.0663 | 0.00/0.00/0.00 |
| **chrome-devtools-mcp** | Param Warm (Var 2–3) | 10 | 90.0% (9/10) | 71.34s | 58.36s | 85.46s | 14.30 | 443,522 (82.9%) | 0.00 / 0 | $0.2337 | $0.0683 | 0.00/0.00/0.00 |

### Apples-to-Apples Key Ratios (Computed from Exact Unrounded Sums)

| Comparison | Wall (excl. retry) | Wall (incl. retry) | LLM Calls | Input Tokens | Total Cost (0% disc.) | Total Cost (90% cache) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SG Warm vs SG Cold** (`10 vs 5`) | 1.37× slower | 1.79× slower | 1.08× more | 2.38× more | 2.29× more expensive | 1.67× more expensive |
| **Overall: SG vs Playwright** (`15 vs 15`) | 1.67× faster | 1.69× faster | 2.90× fewer | 1.87× fewer | 1.76× cheaper | 1.36× cheaper |
| **Cold vs Cold: SG vs Playwright** (`5 vs 5`) | 2.41× faster | 3.30× faster | 3.40× fewer | 5.01× fewer | 4.53× cheaper | 2.51× cheaper |
| **Warm vs Warm: SG vs Playwright** (`10 vs 10`) | 1.39× faster | 1.24× faster | 2.67× fewer | 1.21× fewer | 1.15× cheaper | 1.01× cheaper |
| **Overall: SG vs DevTools** (`15 vs 15`) | 1.98× faster | 1.87× faster | 2.57× fewer | 2.89× fewer | 2.74× cheaper | 1.98× cheaper |
| **Cold vs Cold: SG vs DevTools** (`5 vs 5`) | 2.66× faster | 2.90× faster | 2.40× fewer | 4.55× fewer | 4.34× cheaper | 2.80× cheaper |
| **Warm vs Warm: SG vs DevTools** (`10 vs 10`) | 1.73× faster | 1.59× faster | 2.65× fewer | 2.55× fewer | 2.39× cheaper | 1.73× cheaper |

## 3. External Context vs Published 2026 LangChain WebVoyager Baselines

> **Disclosure:** Published LangChain 2026 WebVoyager figures cover a different, broader WebVoyager task pool with different models/harnesses and are **not directly comparable** to our 15-task custom parameterized suite. They are shown strictly as external reference context alongside our matched 3-way live-web runs.

| System / Evaluation | Pass Rate (SR) | Latency | Turns / LLM Calls | Cost / Task (0% / 90% cache) | Scope |
| :--- | ---: | ---: | ---: | ---: | :--- |
| Playwright MCP (LangChain 2026 WebVoyager) | 78.0% | ~52.0s avg | 26.0 | $0.2700 | External context — full LangChain 2026 WebVoyager suite (different tasks/model) |
| Stagehand v4 (LangChain 2026 WebVoyager) | 90.0% | 17.4s median | 10.0 | $0.0200 | External context — full LangChain 2026 WebVoyager suite (different tasks/model) |
| **stategraph-mcp (Ours — Overall)** | 100.0% | 37.59s avg / 29.27s med (45.99s w/ retry) | 5.27 | $0.0796 / $0.0342 | Custom 15-task live suite (`gemini-3.8-flash`) |
| **stategraph-mcp (Ours — Param Warm)** | 100.0% | 41.32s avg / 28.98s med (53.92s w/ retry) | 5.40 | $0.0979 / $0.0395 | Custom Param Warm Vars 2–3 (`gemini-3.8-flash`) |
| **playwright-mcp (Ours — Overall)** | 80.0% | 62.63s avg / 52.87s med (77.62s w/ retry) | 15.27 | $0.1400 / $0.0464 | Custom 15-task live suite (`gemini-3.8-flash`) |
| **chrome-devtools-mcp (Ours — Overall)** | 93.3% | 74.24s avg / 53.09s med (86.14s w/ retry) | 13.53 | $0.2177 / $0.0676 | Custom 15-task live suite (`gemini-3.8-flash`) |

## 4. Per-Domain Breakdown

| Domain | MCP Server | Pass Rate | Cold Wall | Warm Avg Wall | Cold LLM | Warm LLM | Cold Cost (0%/90%) | Warm Avg Cost (0%/90%) | Warm Avg Dec Cost | Warm Avg G/D/A |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: | ---: | :---: |
| ArXiv | stategraph-mcp | 100% (3/3) | 30.64s | 15.57s | 7.0 | 3.00 | $0.0920 / $0.0357 | $0.0114 / $0.0088 | $0.00008 | 5.0/0.0/0.5 |
| ArXiv | playwright-mcp | 100% (3/3) | 79.03s | 46.36s | 15.0 | 13.50 | $0.1359 / $0.0624 | $0.1509 / $0.0439 | $0.00000 | 0.0/0.0/0.0 |
| ArXiv | chrome-devtools-mcp | 100% (3/3) | 41.39s | 41.42s | 9.0 | 10.50 | $0.1192 / $0.0468 | $0.1440 / $0.0484 | $0.00000 | 0.0/0.0/0.0 |
| Coursera | stategraph-mcp | 100% (3/3) | 27.07s | 50.01s | 4.0 | 7.50 | $0.0303 / $0.0194 | $0.1203 / $0.0444 | $0.00344 | 2.0/1.5/4.0 |
| Coursera | playwright-mcp | 100% (3/3) | 36.27s | 41.63s | 9.0 | 11.50 | $0.0505 / $0.0263 | $0.0585 / $0.0287 | $0.00000 | 0.0/0.0/0.0 |
| Coursera | chrome-devtools-mcp | 100% (3/3) | 52.95s | 61.70s | 13.0 | 14.00 | $0.1777 / $0.0501 | $0.2173 / $0.0591 | $0.00000 | 0.0/0.0/0.0 |
| HuggingFace | stategraph-mcp | 100% (3/3) | 43.67s | 75.83s | 5.0 | 6.00 | $0.0325 / $0.0219 | $0.0800 / $0.0463 | $0.00236 | 3.5/1.0/2.5 |
| HuggingFace | playwright-mcp | 67% (2/3) | 125.77s | 71.12s | 25.0 | 16.50 | $0.4674 / $0.1137 | $0.1338 / $0.0476 | $0.00000 | 0.0/0.0/0.0 |
| HuggingFace | chrome-devtools-mcp | 100% (3/3) | 230.65s | 94.34s | 18.0 | 17.00 | $0.4238 / $0.1549 | $0.2837 / $0.0790 | $0.00000 | 0.0/0.0/0.0 |
| GitHub | stategraph-mcp | 100% (3/3) | 20.04s | 51.92s | 4.0 | 7.50 | $0.0195 / $0.0139 | $0.2515 / $0.0786 | $0.00566 | 2.0/1.0/4.5 |
| GitHub | playwright-mcp | 33% (1/3) | 92.34s | 97.25s | 25.0 | 22.00 | $0.2817 / $0.0759 | $0.1929 / $0.0630 | $0.00000 | 0.0/0.0/0.0 |
| GitHub | chrome-devtools-mcp | 67% (2/3) | 39.76s | 115.34s | 11.0 | 21.00 | $0.0935 / $0.0375 | $0.4073 / $0.1119 | $0.00000 | 0.0/0.0/0.0 |
| Wikipedia | stategraph-mcp | 100% (3/3) | 29.27s | 13.26s | 5.0 | 3.00 | $0.0398 / $0.0273 | $0.0266 / $0.0195 | $0.00088 | 4.0/0.0/0.0 |
| Wikipedia | playwright-mcp | 100% (3/3) | 30.19s | 31.56s | 11.0 | 8.50 | $0.0339 / $0.0186 | $0.0291 / $0.0165 | $0.00000 | 0.0/0.0/0.0 |
| Wikipedia | chrome-devtools-mcp | 100% (3/3) | 35.57s | 43.87s | 9.0 | 9.00 | $0.1149 / $0.0419 | $0.1159 / $0.0428 | $0.00000 | 0.0/0.0/0.0 |

## 5. `stategraph-mcp` Structural SQLite Graph Sanitization Audit (Audited After Every Variation)

> **Note:** Runtime page text and parameters transit ephemerally to external Gemini APIs (Layer 2 & Layer 3). This audit verifies local SQLite persistence (`states`, `transitions`, `goals`) after every variation (Var 1, Var 2, Var 3) for full-parameter leaks, partial distinctive-token leaks, and hostname-only `states.name` (`e037824`, zero URL paths or hashes).

| Domain | Vars Audited | States | Transitions | Goals | Full Param Leaks | Partial Token Leaks | Non-Hostname `states.name` | Sample `states.name` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| ArXiv | 3 | 4 | 8 | 1 | 0 | 0 | 0 | `arxiv.org` |
| Coursera | 3 | 8 | 11 | 3 | 0 | 0 | 0 | `coursera.org` |
| GitHub | 3 | 9 | 9 | 3 | 0 | 11 | 0 | `github.com` |
| HuggingFace | 3 | 6 | 9 | 3 | 0 | 9 | 0 | `huggingface.co` |
| Wikipedia | 3 | 7 | 6 | 3 | 0 | 1 | 0 | `en.wikipedia.org` |

## 6. Per-Task Breakdown

| Domain | Var | Task ID | MCP | Pass | Score | Wall (s) | Retry (s) | LLM | Tools | In Tok (Cached %) | Dec Calls/Tok | Cost (0% / 90% cache) | G/D/A | Error / Notes |
| :--- | :--- | :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :--- |
| arxiv | cold | arxiv-v1-cold | stategraph-mcp | PASS | 1.00 | 30.64 | 0.00 | 7 | 6 | 170,680 (73%) | 4/22,913 | $0.0920 / $0.0357 | 0/0/6 |  |
| arxiv | cold | arxiv-v1-cold | playwright-mcp | PASS | 1.00 | 79.03 | 0.00 | 15 | 14 | 254,177 (64%) | 0/0 | $0.1359 / $0.0624 | 0/0/0 |  |
| arxiv | cold | arxiv-v1-cold | chrome-devtools-mcp | PASS | 1.00 | 41.39 | 0.00 | 9 | 8 | 226,910 (71%) | 0/0 | $0.1192 / $0.0468 | 0/0/0 |  |
| arxiv | warm | arxiv-v2-warm | stategraph-mcp | PASS | 1.00 | 15.78 | 0.00 | 4 | 3 | 23,933 (47%) | 1/1,509 | $0.0154 / $0.0104 | 4/0/1 |  |
| arxiv | warm | arxiv-v2-warm | playwright-mcp | PASS | 1.00 | 33.31 | 0.00 | 9 | 8 | 77,263 (66%) | 0/0 | $0.0423 / $0.0193 | 0/0/0 |  |
| arxiv | warm | arxiv-v2-warm | chrome-devtools-mcp | PASS | 1.00 | 29.75 | 0.00 | 8 | 7 | 89,991 (72%) | 0/0 | $0.0494 / $0.0203 | 0/0/0 |  |
| arxiv | warm | arxiv-v3-warm | stategraph-mcp | PASS | 1.00 | 15.35 | 0.00 | 2 | 1 | 7,326 (0%) | 0/0 | $0.0073 / $0.0073 | 6/0/0 |  |
| arxiv | warm | arxiv-v3-warm | playwright-mcp | PASS | 1.00 | 59.42 | 37.67 | 18 | 17 | 505,485 (84%) | 0/0 | $0.2596 / $0.0684 | 0/0/0 |  |
| arxiv | warm | arxiv-v3-warm | chrome-devtools-mcp | PASS | 1.00 | 53.09 | 8.17 | 13 | 12 | 466,470 (77%) | 0/0 | $0.2387 / $0.0765 | 0/0/0 |  |
| coursera | cold | coursera-v1-cold | stategraph-mcp | PASS | 1.00 | 27.07 | 0.00 | 4 | 3 | 49,753 (49%) | 4/21,396 | $0.0303 / $0.0194 | 0/1/1 |  |
| coursera | cold | coursera-v1-cold | playwright-mcp | PASS | 1.00 | 36.27 | 0.00 | 9 | 8 | 93,475 (58%) | 0/0 | $0.0505 / $0.0263 | 0/0/0 |  |
| coursera | cold | coursera-v1-cold | chrome-devtools-mcp | PASS | 1.00 | 52.95 | 0.00 | 13 | 12 | 345,297 (82%) | 0/0 | $0.1777 / $0.0501 | 0/0/0 |  |
| coursera | warm | coursera-v2-warm | stategraph-mcp | PASS | 1.00 | 20.76 | 0.00 | 3 | 2 | 28,771 (33%) | 1/5,776 | $0.0172 / $0.0129 | 2/0/0 |  |
| coursera | warm | coursera-v2-warm | playwright-mcp | PASS | 1.00 | 44.96 | 0.00 | 14 | 13 | 140,521 (66%) | 0/0 | $0.0750 / $0.0330 | 0/0/0 |  |
| coursera | warm | coursera-v2-warm | chrome-devtools-mcp | PASS | 1.00 | 54.36 | 0.00 | 15 | 14 | 500,757 (84%) | 0/0 | $0.2573 / $0.0675 | 0/0/0 |  |
| coursera | warm | coursera-v3-warm | stategraph-mcp | PASS | 1.00 | 79.26 | 6.77 | 12 | 11 | 411,093 (80%) | 11/62,983 | $0.2233 / $0.0758 | 2/3/8 |  |
| coursera | warm | coursera-v3-warm | playwright-mcp | PASS | 1.00 | 38.31 | 7.36 | 9 | 8 | 75,328 (51%) | 0/0 | $0.0419 / $0.0245 | 0/0/0 |  |
| coursera | warm | coursera-v3-warm | chrome-devtools-mcp | PASS | 1.00 | 69.05 | 32.33 | 13 | 12 | 340,908 (83%) | 0/0 | $0.1773 / $0.0507 | 0/0/0 |  |
| huggingface | cold | hf-v1-cold | stategraph-mcp | PASS | 1.00 | 43.67 | 0.00 | 5 | 4 | 48,460 (49%) | 5/13,017 | $0.0325 / $0.0219 | 0/1/2 |  |
| huggingface | cold | hf-v1-cold | playwright-mcp | FAIL | 0.00 | 125.77 | 66.34 | 25 | 25 | 888,567 (88%) | 0/0 | $0.4674 / $0.1137 | 0/0/0 | max_turns reached |
| huggingface | cold | hf-v1-cold | chrome-devtools-mcp | PASS | 1.00 | 230.65 | 37.26 | 18 | 17 | 694,843 (86%) | 0/0 | $0.4238 / $0.1549 | 0/0/0 |  |
| huggingface | warm | hf-v2-warm | stategraph-mcp | PASS | 1.00 | 56.28 | 33.64 | 7 | 6 | 146,412 (71%) | 6/26,168 | $0.0900 / $0.0433 | 2/1/3 |  |
| huggingface | warm | hf-v2-warm | playwright-mcp | PASS | 1.00 | 52.87 | 5.81 | 14 | 13 | 252,044 (73%) | 0/0 | $0.1329 / $0.0506 | 0/0/0 |  |
| huggingface | warm | hf-v2-warm | chrome-devtools-mcp | PASS | 1.00 | 70.55 | 7.52 | 15 | 14 | 413,890 (83%) | 0/0 | $0.2158 / $0.0620 | 0/0/0 |  |
| huggingface | warm | hf-v3-warm | stategraph-mcp | PASS | 1.00 | 95.37 | 16.80 | 5 | 4 | 76,228 (60%) | 4/21,047 | $0.0699 / $0.0492 | 5/1/2 |  |
| huggingface | warm | hf-v3-warm | playwright-mcp | PASS | 1.00 | 89.37 | 0.00 | 19 | 18 | 253,165 (79%) | 0/0 | $0.1348 / $0.0446 | 0/0/0 |  |
| huggingface | warm | hf-v3-warm | chrome-devtools-mcp | PASS | 1.00 | 118.14 | 16.19 | 19 | 18 | 643,816 (88%) | 0/0 | $0.3515 / $0.0961 | 0/0/0 |  |
| github | cold | github-v1-cold | stategraph-mcp | PASS | 1.00 | 20.04 | 0.00 | 4 | 3 | 30,077 (41%) | 4/11,248 | $0.0195 / $0.0139 | 0/1/2 |  |
| github | cold | github-v1-cold | playwright-mcp | FAIL | 0.00 | 92.34 | 66.89 | 25 | 25 | 537,268 (85%) | 0/0 | $0.2817 / $0.0759 | 0/0/0 | max_turns reached |
| github | cold | github-v1-cold | chrome-devtools-mcp | PASS | 1.00 | 39.76 | 0.00 | 11 | 10 | 174,783 (71%) | 0/0 | $0.0935 / $0.0375 | 0/0/0 |  |
| github | warm | github-v2-warm | stategraph-mcp | PASS | 1.00 | 66.64 | 68.78 | 12 | 11 | 911,305 (83%) | 12/98,749 | $0.4775 / $0.1380 | 2/1/9 |  |
| github | warm | github-v2-warm | playwright-mcp | FAIL | 0.00 | 132.90 | 7.16 | 25 | 25 | 344,352 (82%) | 0/0 | $0.2002 / $0.0730 | 0/0/0 | max_turns reached |
| github | warm | github-v2-warm | chrome-devtools-mcp | FAIL | 0.00 | 168.32 | 69.15 | 25 | 25 | 1,012,338 (85%) | 0/0 | $0.5454 / $0.1560 | 0/0/0 | max_turns reached |
| github | warm | github-v3-warm | stategraph-mcp | PASS | 1.00 | 37.20 | 0.00 | 3 | 2 | 42,519 (33%) | 2/14,474 | $0.0255 / $0.0191 | 2/1/0 |  |
| github | warm | github-v3-warm | playwright-mcp | PASS | 1.00 | 61.60 | 33.60 | 19 | 18 | 353,620 (83%) | 0/0 | $0.1857 / $0.0529 | 0/0/0 |  |
| github | warm | github-v3-warm | chrome-devtools-mcp | PASS | 1.00 | 62.37 | 7.85 | 17 | 16 | 519,797 (86%) | 0/0 | $0.2692 / $0.0678 | 0/0/0 |  |
| wikipedia | cold | wiki-v1-cold | stategraph-mcp | PASS | 1.00 | 29.27 | 0.00 | 5 | 4 | 67,218 (41%) | 5/20,595 | $0.0398 / $0.0273 | 0/1/3 |  |
| wikipedia | cold | wiki-v1-cold | playwright-mcp | PASS | 1.00 | 30.19 | 0.00 | 11 | 10 | 61,508 (55%) | 0/0 | $0.0339 / $0.0186 | 0/0/0 |  |
| wikipedia | cold | wiki-v1-cold | chrome-devtools-mcp | PASS | 1.00 | 35.57 | 0.00 | 9 | 8 | 223,631 (73%) | 0/0 | $0.1149 / $0.0419 | 0/0/0 |  |
| wikipedia | warm | wiki-v2-warm | stategraph-mcp | PASS | 1.00 | 13.14 | 0.00 | 3 | 2 | 45,908 (33%) | 1/8,900 | $0.0258 / $0.0189 | 4/0/0 |  |
| wikipedia | warm | wiki-v2-warm | playwright-mcp | PASS | 1.00 | 33.52 | 0.00 | 8 | 7 | 43,162 (54%) | 0/0 | $0.0261 / $0.0156 | 0/0/0 |  |
| wikipedia | warm | wiki-v2-warm | chrome-devtools-mcp | PASS | 1.00 | 48.13 | 0.00 | 9 | 8 | 226,255 (72%) | 0/0 | $0.1174 / $0.0437 | 0/0/0 |  |
| wikipedia | warm | wiki-v3-warm | stategraph-mcp | PASS | 1.00 | 13.39 | 0.00 | 3 | 2 | 49,154 (33%) | 1/8,734 | $0.0275 / $0.0201 | 4/0/0 |  |
| wikipedia | warm | wiki-v3-warm | playwright-mcp | PASS | 1.00 | 29.61 | 0.00 | 9 | 8 | 58,451 (56%) | 0/0 | $0.0322 / $0.0174 | 0/0/0 |  |
| wikipedia | warm | wiki-v3-warm | chrome-devtools-mcp | PASS | 1.00 | 39.61 | 0.00 | 9 | 8 | 220,998 (73%) | 0/0 | $0.1144 / $0.0420 | 0/0/0 |  |
