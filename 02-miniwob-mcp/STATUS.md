# Benchmark #2 Status: MiniWoB++ Matched MCP Smackdown

- **State:** **COMPLETE (`stategraph-mcp@62d38ef` SOTA Full Sweep)** — 20 diverse MiniWoB++ tasks × 5 deterministic seeds × 3 MCPs = **300 runs** on Modal, `gemini-3.8-flash` (`temperature=0.0`), merged onto the exact 200 audited `playwright-mcp` & `chrome-devtools-mcp` runs on identical deterministic seeds.
- **Artifacts:**
  - `02-miniwob-mcp/run_bench.py`
  - `02-miniwob-mcp/RESULTS.md` (full `62d38ef` vs `e037824` delta report & disclosures)
  - `02-miniwob-mcp/results/miniwob_20x5.json` (300 runs)
  - `02-miniwob-mcp/results/miniwob_20x5.md`

## Headline Results (`stategraph-mcp@62d38ef`, 20 Tasks × 5 Seeds = 300 Runs)

| MCP Server | Overall SR (`raw>0`) | Exact `1.0` SR | Cold (s0) SR | Warm (s1–4) SR | Warm Wall (s) | Warm LLM | Warm Dec Calls | Warm Total Tok | Warm Cost (Unc / 90% Cach) | Warm Cost/Pass (Unc / Cach) | Total Cost 100 Runs (Unc / Cach) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |
| **`stategraph-mcp`** | **92.0%** (92/100) | **90.0%** (90/100) | **100.0%** | **90.0%** (87.5% ex1.0) | **12.20s** (9.32s exec) | **1.55** | 0.54 | **7,382** | **$0.00511 / $0.00383** ($0.00004 L2) | **$0.00568 / $0.00425** | **$0.6169 / $0.4611** ($0.00688 L2) |
| **`playwright-mcp`** | **100.0%** (100/100) | **100.0%** (100/100) | 100.0% | 100.0% | 20.17s | 5.86 | 0.00 | 32,742 | $0.01802 / $0.01059 | $0.01802 / $0.01059 | $1.8313 / $1.0699 |
| **`chrome-devtools-mcp`** | **100.0%** (100/100) | **100.0%** (100/100) | 100.0% | 100.0% | 21.47s | 6.95 | 0.00 | 60,574 | $0.03222 / $0.01481 | $0.03222 / $0.01481 | $3.3121 / $1.5060 |

- **Deltas vs Audited `e037824`:** Overall SR **+1.0 pp** (`91.0% → 92.0%`), Exact-1.0 **+1.0 pp** (`89.0% → 90.0%`), Cold SR **+5.0 pp** (`95.0% → 100.0%`), Overall Total Tokens **−52.9%** (`20,296 → 9,567`), Warm Tokens **−57.9%** (`17,530 → 7,382`), Overall Uncached Cost **−48.5%** (`$1.1980 → $0.6169`), Warm Cached Cost **−31.6%** (`$0.4475 → $0.3062`).
- **Warm Multipliers (All 20 Tasks, Seeds 1..4):**
  - vs `playwright-mcp`: **1.65× faster**, **3.78× fewer LLM calls**, **4.44× fewer tokens**, **3.53× unc / 2.77× cached lower cost** (Cost/Pass: **3.17× / 2.49×**).
  - vs `chrome-devtools-mcp`: **1.76× faster**, **4.48× fewer LLM calls**, **8.21× fewer tokens**, **6.30× unc / 3.87× cached lower cost** (Cost/Pass: **5.67× / 3.48×**).
- **Strict Non-Coincidental Exact-1.0 Pure Layer 1 (`55/80 = 68.8%` warm runs across 16 tasks; `57/80` incl. 2 partial-credit `click-checkboxes` runs):**
  - `stategraph-mcp@62d38ef`: **396ms** pure 1-turn engine time / **6.54s** wall / **1.00** LLM call / **2,378** tokens / **$0.00239** unc & cach (`$0.00000` L2 cost).
  - vs matched `playwright-mcp` (55 runs): **2.57×** wall, **5.18×** LLM calls, **11.26×** tokens, **6.16× unc / 3.84× cached** cost.
  - vs matched `chrome-devtools-mcp` (55 runs): **3.00×** wall, **6.71×** LLM calls, **23.54×** tokens, **12.40× unc / 5.80× cached** cost.
- **15/20 Tasks at 100% (`5/5` PASS, `raw>0`):** `login-user`, `login-user-popup`, `enter-text`, `enter-date`, `enter-time`, `choose-date-easy`, `click-button`, `click-option`, `click-checkboxes` *(s1 `+0.50`, s3 `+0.60` partial credit)*, `choose-list`, `click-tab`, `click-dialog-2`, `click-collapsible-nodelay`, `use-autocomplete-nodelay`, `navigate-tree`.
- **Executed-Only Note (`n=98`):** 2 final runs (`search-engine` s4, `book-flight-nodelay` s4) hit Gemini's Tier-1 `10,000/day` RPD quota (`llm_calls = 0`, counted strictly as `FAIL` above); across the `98` executed runs, SR is **93.9% (`92/98`)** / **91.8% Exact-1.0 (`90/98`)** and Warm avg wall is **9.32s**.
- **Zero-PII SQLite Audit:** 20/20 DBs audited after Seed 4; **79** dynamic values checked, **0** parameter leaks, **0** email/phone hits, hostname-only `states.name = 127.0.0.1` (**0** URL path/hash slugs), **0** plaintext `|opt:` leaks, all 20 `goals.name` generic & entity-free.

_See [`RESULTS.md`](RESULTS.md) for complete failure breakdown and methodology disclosures._
