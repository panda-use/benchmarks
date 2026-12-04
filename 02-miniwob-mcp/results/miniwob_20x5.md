# Benchmark #2: MiniWoB++ Matched MCP Smackdown (20 Tasks × 5 Seeds)

- **Calling LLM Agent (identical across all 3 MCPs):** `gemini-3.8-flash` (`temperature=0.0`)
- **Grading:** Official Farama `miniwob-plusplus` `core.endEpisode` raw reward (`raw_reward > 0`)
- **Determinism:** Exact seeded `Math.seedrandom('miniwob-seed-<seed>')` per seed `0..4`
- **`stategraph-mcp` config:** Layer 2 `gemini-decision-1` enabled (`$0.10/1M` input tokens included in all costs); empty SQLite DB before Seed 0 of each task, persisting across Warm Seeds 1..4
- **Cost accounting:** Both **Uncached** (`$0.50/1M` input, `$3.00/1M` out+thoughts) and **90% Cached** (Gemini implicit cache 90% discount on `cached_tokens`, matching `common/mcp_agent.py`) are reported alongside **Cost/Pass**.

## Overall Summary (All Seeds Combined)

| MCP Server | Runs | SR (`raw>0`) | Exact `1.0` SR | Avg Wall (s) | Avg LLM Calls | Avg Dec Calls | Avg Agent Tok | Avg Dec Tok | Avg Dec Cost ($) | Avg Cost ($) | Avg Cached Cost ($) | Cost/Pass (Unc / Cach) | Total Cost (Unc / Cach) | Avg G/D/A |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |
| **stategraph-mcp** | 100 | 92.0% | 90.0% | 13.22s | 1.97 | 0.89 | 8,879 | 688 | $0.00007 | $0.00617 | $0.00461 | $0.00670 / $0.00501 | $0.6169 / $0.4611 | 1.5/0.2/0.9 |
| **playwright-mcp** | 100 | 100.0% | 100.0% | 20.37s | 5.92 | 0.00 | 33,313 | 0 | $0.00000 | $0.01831 | $0.01070 | $0.01831 / $0.01070 | $1.8313 / $1.0699 | 0.0/0.0/0.0 |
| **chrome-devtools-mcp** | 100 | 100.0% | 100.0% | 21.99s | 7.07 | 0.00 | 62,315 | 0 | $0.00000 | $0.03312 | $0.01506 | $0.03312 / $0.01506 | $3.3121 / $1.5060 | 0.0/0.0/0.0 |

## Cold (Seed 0) vs Warm Parameterized Seeds (Seeds 1..N)

_Note: `Avg Session (ms)` reports `sg_elapsed_ms` across multi-turn sessions (which spans calling-LLM wait between `run`/`act`/`mark_goal`). Pure 1-turn Layer 1 engine execution time is shown separately in the Pure Layer 1 table below._

| MCP Server | Split | Runs | SR (`raw>0`) | Exact `1.0` SR | Avg Wall (s) | Avg Session (ms) | Avg LLM Calls | Avg Dec Calls | Avg Total Tok | Avg Dec Cost ($) | Avg Cost ($) | Avg Cached Cost ($) | Cost/Pass (Unc / Cach) | Avg G/D/A |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: |
| **stategraph-mcp** | Cold (Seed 0) | 20 | 100.0% | 100.0% | 17.30s | 14,414ms | 3.65 | 2.30 | 18,308 | $0.00019 | $0.01040 | $0.00774 | $0.01040 / $0.00774 | 0.0/0.5/2.4 |
| **stategraph-mcp** | Warm (Seeds 1..4) | 80 | 90.0% | 87.5% | 12.20s | 3,801ms | 1.55 | 0.54 | 7,382 | $0.00004 | $0.00511 | $0.00383 | $0.00568 / $0.00425 | 1.8/0.1/0.6 |
| **playwright-mcp** | Cold (Seed 0) | 20 | 100.0% | 100.0% | 21.17s | - | 6.15 | 0.00 | 35,594 | $0.00000 | $0.01949 | $0.01114 | $0.01949 / $0.01114 | 0.0/0.0/0.0 |
| **playwright-mcp** | Warm (Seeds 1..4) | 80 | 100.0% | 100.0% | 20.17s | - | 5.86 | 0.00 | 32,742 | $0.00000 | $0.01802 | $0.01059 | $0.01802 / $0.01059 | 0.0/0.0/0.0 |
| **chrome-devtools-mcp** | Cold (Seed 0) | 20 | 100.0% | 100.0% | 24.10s | - | 7.55 | 0.00 | 69,281 | $0.00000 | $0.03672 | $0.01607 | $0.03672 / $0.01607 | 0.0/0.0/0.0 |
| **chrome-devtools-mcp** | Warm (Seeds 1..4) | 80 | 100.0% | 100.0% | 21.47s | - | 6.95 | 0.00 | 60,574 | $0.00000 | $0.03222 | $0.01481 | $0.03222 / $0.01481 | 0.0/0.0/0.0 |

## Efficiency Multipliers (`stategraph-mcp` vs Baselines)

| Comparison | Split | Wall Speedup | LLM Call Reduction | Total Token Reduction | Cost Reduction (Uncached / 90% Cached) | Cost/Pass Reduction (Uncached / 90% Cached) |
| :--- | :--- | ---: | ---: | ---: | :---: | :---: |
| `stategraph-mcp` vs `playwright-mcp` | Warm (Seeds 1..4) | **1.65x** | **3.78x** | **4.44x** | **3.53x** / **2.77x** | 3.17x / 2.49x |
| `stategraph-mcp` vs `playwright-mcp` | Overall (Seeds 0..4) | 1.54x | 3.01x | 3.48x | 2.97x / 2.32x | 2.73x / 2.13x |
| `stategraph-mcp` vs `chrome-devtools-mcp` | Warm (Seeds 1..4) | **1.76x** | **4.48x** | **8.21x** | **6.30x** / **3.87x** | 5.67x / 3.48x |
| `stategraph-mcp` vs `chrome-devtools-mcp` | Overall (Seeds 0..4) | 1.66x | 3.59x | 6.51x | 5.37x / 3.27x | 4.94x / 3.00x |

## Pure Layer 1 Warm Replay Subset (57/80 Warm Runs: `final_layer == "graph", G > 0, D = 0, A = 0, PASS`)

_Every row in this subset completed in 1 MCP `run()` call (`llm_calls = 1`, `tool_calls = 1`), so `Avg Engine (ms)` reflects pure 1-turn Layer 1 replay latency (post-browser-open)._

| MCP Server | Matched Runs | Avg Wall (s) | Avg Engine (ms) | Avg LLM Calls | Avg Total Tok | Avg Cost (Unc / Cach) | Speedup / Tok / Cost (Unc / Cach) vs Baseline |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: |
| **stategraph-mcp** | 57 | 6.54s | 401ms | 1.00 | 2,376 | $0.00238 / $0.00238 | baseline |
| **playwright-mcp** | 57 | 16.80s | - | 5.21 | 26,905 | $0.01478 / $0.00919 | **2.57x** wall / **11.32x** tok / **6.20x** unc (**3.85x** cach) |
| **chrome-devtools-mcp** | 57 | 19.73s | - | 6.72 | 55,967 | $0.02961 / $0.01386 | **3.02x** wall / **23.55x** tok / **12.42x** unc (**5.81x** cach) |

### Exact-1.0 Pure Layer 1 Subset (55/80 Warm Runs: `final_layer == "graph", G > 0, D = 0, A = 0, raw_reward == 1.0`)

| MCP Server | Matched Runs | Avg Wall (s) | Avg Engine (ms) | Avg LLM Calls | Avg Total Tok | Avg Cost (Unc / Cach) | Speedup / Tok / Cost (Unc / Cach) vs Baseline |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: |
| **stategraph-mcp** | 55 | 6.54s | 396ms | 1.00 | 2,378 | $0.00239 / $0.00239 | baseline |
| **playwright-mcp** | 55 | 16.78s | - | 5.18 | 26,763 | $0.01472 / $0.00917 | **2.57x** wall / **11.26x** tok / **6.16x** unc (**3.84x** cach) |
| **chrome-devtools-mcp** | 55 | 19.59s | - | 6.71 | 55,967 | $0.02962 / $0.01387 | **3.00x** wall / **23.54x** tok / **12.40x** unc (**5.80x** cach) |

## Zero-PII SQLite Audit (`stategraph-mcp`)

- Audited **20** task SQLite databases after Seed 4.
- Dynamic parameter values checked: **79** | Parameter leaks: **0** | Email/phone regex hits: **0**.
- Hostname-only `states.name`: `127.0.0.1` | URL path/hash slug hits: **0** | FNV `|opth:` locators: **0** | Plaintext `|opt:` leaks: **0**.

## Per-Task Breakdown (Warm Seeds 1..4 Matched Comparison; Pass Shown as All (Cold / Warm))

| Task | Category | stategraph Pass (C/W) | stategraph Warm Wall / LLM / Tok / G:D:A | playwright Pass | playwright Warm Wall / LLM / Tok | devtools Pass | devtools Warm Wall / LLM / Tok |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `login-user` | login | 5/5 (1/1/4/4) | 4.45s / 1.0 / 2,169 / 3.0:0.0:0.0 | 5/5 | 12.85s / 4.8 / 23,119 | 5/5 | 14.37s / 5.0 / 38,714 |
| `login-user-popup` | login+popup | 5/5 (1/1/4/4) | 4.33s / 1.0 / 2,196 / 3.0:0.0:0.0 | 5/5 | 17.35s / 6.0 / 32,742 | 5/5 | 21.69s / 7.2 / 61,456 |
| `enter-password` | form | 4/5 (1/1/3/4) | 8.46s / 2.0 / 6,922 / 0.5:0.0:2.2 | 5/5 | 22.97s / 6.2 / 31,859 | 5/5 | 15.30s / 5.0 / 38,829 |
| `enter-text` | form | 5/5 (1/1/4/4) | 4.92s / 1.0 / 2,126 / 2.0:0.0:0.0 | 5/5 | 14.31s / 4.8 / 22,938 | 5/5 | 13.45s / 5.0 / 38,705 |
| `form-sequence-2` | multi-form | 4/5 (1/1/3/4) | 9.16s / 2.0 / 5,696 / 0.8:0.0:2.2 | 5/5 | 19.38s / 5.2 / 26,351 | 5/5 | 17.96s / 5.5 / 43,599 |
| `enter-date` | date-input | 5/5 (1/1/4/4) | 20.99s / 1.0 / 4,239 / 2.0:0.0:0.0 | 5/5 | 26.39s / 6.2 / 33,248 | 5/5 | 32.65s / 9.0 / 77,228 |
| `enter-time` | time-input | 5/5 (1/1/4/4) | 9.28s / 1.0 / 2,551 / 2.0:0.0:0.0 | 5/5 | 25.50s / 7.8 / 42,682 | 5/5 | 26.32s / 8.8 / 73,171 |
| `choose-date-easy` | datepicker | 5/5 (1/1/4/4) | 7.62s / 1.2 / 3,740 / 3.0:0.0:0.0 | 5/5 | 25.43s / 7.5 / 43,878 | 5/5 | 17.43s / 6.0 / 52,974 |
| `click-button` | button | 5/5 (1/1/4/4) | 4.09s / 1.0 / 2,522 / 0.8:0.2:0.0 | 5/5 | 11.48s / 3.0 / 13,818 | 5/5 | 10.50s / 4.0 / 30,538 |
| `click-option` | radio | 5/5 (1/1/4/4) | 4.80s / 1.0 / 2,124 / 2.0:0.0:0.0 | 5/5 | 15.40s / 4.8 / 23,565 | 5/5 | 12.25s / 5.0 / 38,870 |
| `click-checkboxes` | checkboxes | 5/5 (1/1/4/4) | 8.47s / 1.0 / 2,547 / 2.8:0.0:0.0 | 5/5 | 15.58s / 5.2 / 26,516 | 5/5 | 20.59s / 6.2 / 49,425 |
| `choose-list` | dropdown | 5/5 (1/1/4/4) | 3.83s / 1.0 / 2,099 / 2.0:0.0:0.0 | 5/5 | 13.40s / 4.2 / 20,448 | 5/5 | 14.18s / 5.2 / 41,344 |
| `click-tab` | tabs | 5/5 (1/1/4/4) | 5.21s / 1.0 / 2,229 / 1.0:0.0:0.0 | 5/5 | 13.56s / 3.0 / 13,939 | 5/5 | 12.10s / 4.0 / 30,745 |
| `click-dialog-2` | dialog | 5/5 (1/1/4/4) | 6.15s / 1.2 / 3,483 / 0.8:0.2:0.0 | 5/5 | 15.94s / 4.5 / 23,463 | 5/5 | 13.13s / 4.8 / 37,790 |
| `click-collapsible-nodelay` | collapsible | 5/5 (1/1/4/4) | 4.25s / 1.0 / 2,149 / 2.0:0.0:0.0 | 5/5 | 16.82s / 5.8 / 30,261 | 5/5 | 18.87s / 6.8 / 55,957 |
| `use-autocomplete-nodelay` | autocomplete | 5/5 (1/1/4/4) | 6.14s / 1.0 / 2,250 / 3.0:0.0:0.0 | 5/5 | 19.11s / 7.2 / 38,539 | 5/5 | 45.58s / 16.0 / 148,097 |
| `search-engine` | search | 3/5 (1/1/2/4) | 44.77s / 2.0 / 9,378 / 2.0:0.5:1.0 | 5/5 | 26.41s / 8.0 / 43,428 | 5/5 | 22.10s / 6.8 / 55,682 |
| `email-inbox-delete` | email | 4/5 (1/1/3/4) | 12.27s / 2.8 / 10,696 / 1.0:0.0:1.5 | 5/5 | 17.69s / 5.5 / 29,746 | 5/5 | 29.27s / 8.5 / 78,388 |
| `book-flight-nodelay` | flights | 2/5 (1/1/1/4) | 69.77s / 6.8 / 76,204 / 2.0:1.5:4.8 | 5/5 | 53.30s / 12.2 / 106,909 | 5/5 | 51.04s / 13.2 / 162,615 |
| `navigate-tree` | tree-nav | 5/5 (1/1/4/4) | 5.12s / 1.0 / 2,315 / 1.0:0.2:0.0 | 5/5 | 20.58s / 5.2 / 27,396 | 5/5 | 20.51s / 7.0 / 57,354 |
