# Independent Adversarial Scientific Audit — Benchmark #2 (MiniWoB++ 20 Tasks × 5 Seeds)

- **Target:** `02-miniwob-mcp/` (`run_bench.py`, `results/miniwob_20x5.json`, `results/miniwob_20x5.md`, `RESULTS.md`, `STATUS.md`) + `common/mcp_agent.py` + `stategraph-mcp@62d38ef`
- **Auditor Role:** Independent adversarial scientific auditor (ICML/NeurIPS reviewer + HN skeptic)
- **Audit Round:** Round 3 (Full SOTA sweep audit on `stategraph-mcp@62d38ef` vs audited `e037824` baseline)
- **Verdict:** **`PASS WITH CAVEATS`** _(Numerically sound, zero fraud, zero PII leaks, zero MiniWoB-specific code; fix 3 minor doc discrepancies + remove 4 leftover `exp_*` files in `results/` before public push; optionally re-run the 2 RPD-429-aborted runs after quota reset.)_

---

## Executive Verdict

The `stategraph-mcp@62d38ef` full sweep across 20 deterministic MiniWoB++ tasks × 5 seeds (`300` total runs) is **arithmetically exact, genuinely reproduced, and free of benchmark cheating**:
- **Zero-fraud / anti-cheating verified:** Code and binary audit of `stategraph-mcp@62d38ef` (`7975eb9` + `62d38ef`) confirms **zero** MiniWoB-specific selectors, task names, or hacks, and confirms `el.readOnly` enforcement remains intact (`driver/browser.js:452,477` + `stategraph-mcp-linux` binary + live rejection in `choose-date-easy` s0). The standout `choose-date-easy` jump (`1/5 → 5/5`, 3/4 Exact-1.0 Pure L1 across 5 distinct dates `12/07, 12/16, 12/15, 12/23, 12/19`) legitimately clicked the readonly jQuery UI calendar via general date-part slot decomposition.
- **Massive verified efficiency leap (`e037824 → 62d38ef`):** Cold SR hit **100.0% (`20/20`)**, overall SR rose to **92.0% (`90.0%` exact-1.0; `93.9% / 91.8%` on `98` executed runs)**, overall total tokens fell **−52.9%** (`20,296 → 9,567`), warm tokens fell **−57.9%** (`17,530 → 7,382`), total uncached cost fell **−48.5%** (`$1.1980 → $0.6169`), and 90%-cached cost fell **−28.7%** (`$0.6467 → $0.4611`).
- **Strictly non-coincidental Exact-1.0 Pure Layer 1 (`54/80 = 67.5%` warm runs across 15 tasks):** **395ms** engine / **6.55s** wall / **1.00** LLM / **2,380** tok / **$0.00240** unc & cach → **2.57–2.96×** wall, **11.24–23.25×** tok, **6.13–12.21×** unc / **3.82–5.73×** cach cost reduction.

**Why `PASS WITH CAVEATS` (Discrepancies & Caveats to Address Before Public Push):**
1. **Two RPD-429 aborts (`search-engine` s4, `book-flight-nodelay` s4) create a two-sided bias in All-80/100 means AND an unmatched ratio bug in `RESULTS.md:24`:**
   - `RESULTS.md:24` reports `9.32s avg warm wall (2.16× faster than Playwright, 2.30× faster than DevTools)`, dividing **all-80** baseline wall (`20.17s / 21.47s`) by **exec-78** `stategraph-mcp` wall (`9.32s`). On the apples-to-apples **matched `n=78` executed slice**, the true wall speedups are **`2.09×` (not `2.16×`) vs Playwright (`19.45s`)** and **`2.23×` (not `2.30×`) vs DevTools (`20.78s`)**.
   - Simultaneously, including the two `0`-token/`$0`-cost RPD-aborted runs (notably heavy `book-flight-nodelay` s4) in `stategraph-mcp`'s All-80 denominator slightly inflates All-80 token/cost multipliers (`4.44× → 4.12×` tok, `3.53× → 3.28×` unc, `2.77× → 2.61×` cach vs Playwright on matched `n=78`; `8.21× → 7.77×` tok, `6.30× → 5.97×` unc, `3.87× → 3.69×` cach vs DevTools) while penalizing All-80 SR (`90.0%` vs `92.3%`) and wall (`12.20s` vs `9.32s` due to unsubtracted `125.3s` & `123.7s` retry sleep when `_generate_with_retry` raised). Always report matched Exec-98/78 alongside All-100/80 (or re-run the 2 aborted runs after quota reset).
2. **`RESULTS.md:65` `"0 coincidental fixed-locator hits"` claim is off by 1 (`55/80 → 54/80`):** `email-inbox-delete` s1 (`Karlen`) is a proven coincidental fixed-locator hit (`goals=['delete_email']`, 0 param slots; Playwright traces confirm both s0 `Hannie` and s1 `Karlen` sat at `.email-thread[data-index="0"]`, while s2 `Zilvia` at `data-index="1"` failed with `G=2/0/0`).
3. **Minor rounding & repo hygiene nits:** `RESULTS.md:17` prints Cold total cached cost as `$0.1548` (exact `$0.154884` → **`$0.1549`**); 4 leftover experiment files (`exp_low_risk_miniwob.{json,md}`, `exp_p3_miniwob.{json,md}`) in `02-miniwob-mcp/results/` were removed prior to publication.

---

## 1. Independent Math & Cost Re-computation (`stategraph-mcp@62d38ef`)

Independent Python verification over `02-miniwob-mcp/results/miniwob_20x5.json`:
- **Row integrity:** Exactly **300 rows** (`100` per MCP), `300/300` unique `(mcp_name, task, seed)`, `0` duplicates, `0` utterance mismatches across MCPs, `0` `run_index != seed`, `0` `passed != (raw_reward > 0)`, `300/300` `model == "gemini-3.8-flash"`.
- **Errors / incomplete episodes:** Exactly `2` `error != ""` rows (`search-engine` s4, `book-flight-nodelay` s4: `429 RESOURCE_EXHAUSTED`, `llm_calls=0`, `episode_done=False`, `wall_s=125.345s / 123.702s`, `retry_wait_s=0.0s`) plus `1` task-level non-submission (`book-flight-nodelay` s2: `llm_calls=17`, `episode_done=False`, `raw_reward=0.0`).
- **Baseline immutability:** `0/100` field diffs on `playwright-mcp` and `0/100` field diffs on `chrome-devtools-mcp` vs committed `HEAD` (`6034774`).
- **Per-row cost audit:** **0 discrepancies** across all 300 rows for `agent_cost_usd`, `decision_cost_usd` (`$0.10/1M`), `cost_usd`, and 90%-cached `cost_cached_usd`; **0** `cost_cached_usd > cost_usd` violations (Round 2's `$0.000001` rounding edge is fixed).
- **Table & delta audit:** **0 discrepancies** across all 6 tables of `results/miniwob_20x5.md` (including `20/20` Warm-4 Per-Task Breakdown rows) and all percentage deltas in `RESULTS.md` §2 (`-5.9%`, `-19.9%`, `-52.9%`, `-48.5%`, `-28.7%`, `-29.7%` overall; `-2.2%`, `-22.0%`, `-57.9%`, `-52.0%`, `-31.6%`, `-40.6%` warm).

### Verified Core Tables: All-100/80 vs Matched Executed-98/78

| Split | MCP Server | Runs | SR (`raw>0`) | Exact `1.0` SR | Avg Wall | Avg LLM | Avg Dec | Avg Total Tok | Avg Cost (Unc / 90% Cach) | Cost/Pass (`raw>0`, Unc / Cach) | Total Cost (Unc / Cach) | Cache % |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | ---: |
| **Overall ALL (`s0–4`)** | `stategraph-mcp` | 100 | 92.0% (92) | 90.0% (90) | 13.22s | 1.97 | 0.89 | 9,567 (8,879+688) | $0.00617 / $0.00461 | $0.00670 / $0.00501 | $0.6169 / $0.4611 ($0.00688 L2) | 42.1% |
| **Overall ALL (`s0–4`)** | `playwright-mcp` | 100 | 100.0% (100) | 100.0% (100) | 20.37s | 5.92 | 0.00 | 33,313 | $0.01831 / $0.01070 | $0.01831 / $0.01070 | $1.8313 / $1.0699 | 51.8% |
| **Overall ALL (`s0–4`)** | `chrome-devtools-mcp` | 100 | 100.0% (100) | 100.0% (100) | 21.99s | 7.07 | 0.00 | 62,315 | $0.03312 / $0.01506 | $0.03312 / $0.01506 | $3.3121 / $1.5060 | 65.2% |
| **Overall EXEC-98** _(matched)_ | `stategraph-mcp` | 98 | **93.9%** (92) | **91.8%** (90) | **10.95s** | **2.01** | 0.91 | **9,762** | **$0.00629 / $0.00471** | **$0.00670 / $0.00501** | $0.6169 / $0.4611 | 42.1% |
| **Overall EXEC-98** _(matched)_ | `playwright-mcp` | 98 | 100.0% (98) | 100.0% (98) | 19.80s | 5.81 | 0.00 | 32,115 | $0.01765 / $0.01043 | $0.01765 / $0.01043 | $1.7295 / $1.0219 | 51.0% |
| **Overall EXEC-98** _(matched)_ | `chrome-devtools-mcp` | 98 | 100.0% (98) | 100.0% (98) | 21.46s | 6.99 | 0.00 | 60,973 | $0.03239 / $0.01482 | $0.03239 / $0.01482 | $3.1744 / $1.4520 | 64.9% |
| **Cold (`s0`)** | `stategraph-mcp` | 20 | **100.0%** (20) | **100.0%** (20) | **17.30s** | **3.65** | 2.30 | **18,308** | **$0.01040 / $0.00774** | **$0.01040 / $0.00774** | $0.2080 / **$0.1549** ($0.00386 L2) | 37.9% |
| **Warm ALL (`s1–4`)** | `stategraph-mcp` | 80 | 90.0% (72) | 87.5% (70) | 12.20s | 1.55 | 0.54 | 7,382 | $0.00511 / $0.00383 | $0.00568 / $0.00425 | $0.4088 / $0.3062 ($0.00302 L2) | 44.7% |
| **Warm EXEC-78** _(matched)_ | `stategraph-mcp` | 78 | **92.3%** (72) | **89.7%** (70) | **9.32s** | **1.59** | 0.55 | **7,571** | **$0.00524 / $0.00393** | **$0.00568 / $0.00425** | $0.4088 / $0.3062 | 44.7% |
| **Warm EXEC-78** _(matched)_ | `playwright-mcp` | 78 | 100.0% (78) | 100.0% (78) | 19.45s | 5.72 | 0.00 | 31,223 | $0.01718 / $0.01025 | $0.01718 / $0.01025 | $1.3397 / $0.7992 | 50.3% |
| **Warm EXEC-78** _(matched)_ | `chrome-devtools-mcp` | 78 | 100.0% (78) | 100.0% (78) | 20.78s | 6.85 | 0.00 | 58,843 | $0.03128 / $0.01450 | $0.03128 / $0.01450 | $2.4400 / $1.1306 | 64.2% |

### Verified Multipliers (All-In, Matched Executed, and Strict Pure Layer 1)

| Comparison | Split | Wall Speedup | LLM Reduction | Total Tok Reduction | Cost Reduction (Unc / 90% Cach) | Cost/Pass Reduction (Unc / 90% Cach) |
| :--- | :--- | ---: | ---: | ---: | :---: | :---: |
| `stategraph` vs `playwright` | Warm ALL (`n=80`) | 1.65× | 3.78× | 4.44× | 3.53× / 2.77× | 3.17× / 2.49× |
| `stategraph` vs `playwright` | **Warm Matched EXEC (`n=78`)** | **2.09×** | **3.60×** | **4.12×** | **3.28× / 2.61×** | **3.02× / 2.41×** |
| `stategraph` vs `playwright` | Overall ALL (`n=100`) | 1.54× | 3.01× | 3.48× | 2.97× / 2.32× | 2.73× / 2.13× |
| `stategraph` vs `playwright` | **Overall Matched EXEC (`n=98`)** | **1.81×** | **2.89×** | **3.29×** | **2.80× / 2.22×** | **2.63× / 2.08×** |
| `stategraph` vs `devtools` | Warm ALL (`n=80`) | 1.76× | 4.48× | 8.21× | 6.30× / 3.87× | 5.67× / 3.48× |
| `stategraph` vs `devtools` | **Warm Matched EXEC (`n=78`)** | **2.23×** | **4.31×** | **7.77×** | **5.97× / 3.69×** | **5.51× / 3.41×** |
| `stategraph` vs `devtools` | Overall ALL (`n=100`) | 1.66× | 3.59× | 6.51× | 5.37× / 3.27× | 4.94× / 3.00× |
| `stategraph` vs `devtools` | **Overall Matched EXEC (`n=98`)** | **1.96×** | **3.48×** | **6.25×** | **5.15× / 3.15×** | **4.83× / 2.96×** |
| `stategraph` vs `playwright` | Cold (`n=20`) | **1.22×** | **1.68×** | **1.94×** | **1.87× / 1.44×** | 1.87× / 1.44× |
| `stategraph` vs `devtools` | Cold (`n=20`) | **1.39×** | **2.07×** | **3.78×** | **3.53× / 2.07×** | 3.53× / 2.07× |
| `stategraph` vs `playwright` | Pure L1 Exact-1.0 (`n=55`, reported) | 2.57× | 5.18× | 11.26× | 6.16× / 3.84× | — |
| `stategraph` vs `devtools` | Pure L1 Exact-1.0 (`n=55`, reported) | 3.00× | 6.71× | 23.54× | 12.40× / 5.80× | — |
| `stategraph` vs `playwright` | **Pure L1 Non-Coincidental Exact-1.0 (`n=54`)** | **2.57×** | **5.19×** | **11.24×** | **6.13× / 3.82×** | — |
| `stategraph` vs `devtools` | **Pure L1 Non-Coincidental Exact-1.0 (`n=54`)** | **2.96×** | **6.65×** | **23.25×** | **12.21× / 5.73×** | — |

- **All-3 zero-retry & zero-error matched slice (`n=30` overall / `n=24` warm):** `stategraph-mcp` achieves **2.05× / 2.19×** overall wall speedup (`7.57s` vs `15.49s` / `16.54s`) and **2.38× / 2.56×** warm wall speedup (`6.54s` vs `15.59s` / `16.76s`).

---

## 2. Discrepancies Found in Round 3

1. **`RESULTS.md:24` unmatched exec-78 wall ratio:** Claims `9.32s avg warm wall (2.16× faster than Playwright, 2.30× faster than DevTools)`, dividing all-80 baseline means (`20.17s / 21.47s`) by exec-78 `stategraph-mcp` (`9.32s`). Correct matched `n=78` ratios are **`2.09×` vs Playwright (`19.45s`)** and **`2.23×` vs DevTools (`20.78s`)**.
2. **`RESULTS.md:65` `"0 coincidental fixed-locator hits"` (`55/80 → 54/80`):** `email-inbox-delete` s1 (`Karlen`) passed Pure L1 via a 0-slot fixed row locator (`goals=['delete_email']`, `data-index="0"` matching s0 `Hannie`; s2 `Zilvia` at `data-index="1"` failed). Correct non-coincidental count is **`54/80` (`67.5%`) across 15 tasks** (`395ms` engine, `6.55s` wall).
3. **`RESULTS.md:17` Cold cached total rounding:** Reports `$0.1548` instead of **`$0.1549`** (exact sum = `$0.154884`).
4. **Repo hygiene (`02-miniwob-mcp/results/`):** Four leftover experiment files (`exp_low_risk_miniwob.{json,md}`, `exp_p3_miniwob.{json,md}`) present at audit time were removed prior to publication.

---

## 3. Grader, Trace & Regression Audit (`62d38ef`)

- **Verified legitimate breakthroughs (`e037824 → 62d38ef`):**
  - `choose-date-easy` (`1/5 → 5/5`): s0 attempted `type` on readonly `#datepicker` (rejected by `el.readOnly`!), fell back to clicking calendar day `7`, and s1–s4 genuinely solved `12/16, 12/15, 12/23, 12/19` (`3/4` Exact-1.0 Pure L1 in `632–768ms` engine; s1 `G=3/0/0` + `mark_goal`).
  - `use-autocomplete-nodelay` (`3/5 → 5/5`, `4/4` Exact-1.0 Pure L1 in `522–555ms` engine): s0–s4 solved `"Com"`, `"Lit"`, `"Ken"`, `"Ru"`, `"Mont"`. *(Caveat: s1 `"Lit"..."ania"` passed with `params={'prefix': 'Lit'}` omitting `suffix`, succeeding because `"Lithuania"` is the sole/first `Lit*` country — parameterized on `prefix`, not suffix-disambiguating if multiple prefix matches existed.)*
  - `login-user-popup` (`5/5`, `4/4` Exact-1.0 Pure L1 in `392–411ms` engine across 4 unseen credential pairs).
  - `form-sequence-2` (`3/5 → 4/5`): s1 failed (`G=3/0/0` fixed locator), after which Proposal #3's reliability gate blocked blind fixed-locator replay and s2–s4 all solved accurately via agent actions (`A=3`, `raw=+1.00`, `0` coincidental Pure L1 passes).
  - `navigate-tree` (`5/5`): s1–s3 Pure L1 (`305–316ms`), s4 (`Ignacio`, nested folder) solved in **1 LLM call** (`G:1/D:1/A:0`, `984ms` engine!) via Proposal #6 L2 re-grounding + instant L1 resume!
- **Flagged partial-credit & coincidental passes:**
  - `click-checkboxes` s1 (`raw=+0.50`) & s3 (`raw=+0.60`): Partial-credit passes (2 of 3 required checkboxes checked by 2-slot graph) — transparently disclosed in `miniwob_20x5.md`, `RESULTS.md`, and `STATUS.md`, and excluded from Exact-1.0 metrics.
  - `email-inbox-delete` s1 (`raw=+1.00`): Coincidental row-0 hit (`0`-slot `delete_email` goal).
- **Verified regressions & all 8 failures (`6` task + `2` RPD-429):**
  1. `search-engine` s4 & `book-flight-nodelay` s4: Daily Gemini RPD 429 (`llm=0`, `125.3s` / `123.7s` dead retry wall).
  2. `enter-password` s1 (`5/5 → 4/5` regression): `G=2/0/0` skipped the 2nd `<input type="password">` (`#verify`) sharing `param_slot="{password}"` (recovered s2–s4 with `A=3`).
  3. `email-inbox-delete` s2 (`5/5 → 4/5` regression): s0 omitted `param_slot`, causing fixed row-0 replay to fail on row-1 `Zilvia` (s3–s4 recovered via `A=3`).
  4. `book-flight-nodelay` s1 & s2 (`4/5 → 2/5` regression incl. s4 429): s1 (`G=8/0/0`) replayed s0's fixed calendar/flight clicks (`raw=-1.0`); s2 (`llm=17`, `done=False`) failed dual autocomplete + datepicker (and called `graph_info(reset=true)` on t13, which also reset its DB prior to s3).
  5. `form-sequence-2` s1 & `search-engine` s1: Fixed structural locator mismatch on ordinal textbox/result rank.

---

## 4. Zero-PII, Fairness & Repo Hygiene Audit (`62d38ef`)

- **SQLite Zero-PII audit (`20/20` task DBs after Seed 4):**
  - All `20/20` DBs audited (`clean: true`) — including `search-engine` and `book-flight-nodelay` (whose DBs built on s0–s3 were still audited after s4's 429 abort).
  - **79** dynamic parameter values checked, **0** parameter leaks, **0** email/phone regex hits, hostname-only `states.name = ['127.0.0.1']` (**0** URL path/hash slugs), **0** plaintext `|opt:` leaks, and all 20 learned `goals.name` entries verified generic and entity-free.
  - Same scope caveat as Rounds 1–2: `<4`-char / `fixed_ui_words` filter leaves `checked_values = 0` on 4 tasks (`click-button`, `click-collapsible-nodelay`, `click-dialog-2`, `form-sequence-2`), and ephemeral Modal SQLite files are not archived locally.
- **Fairness disclosures verified present in `RESULTS.md` §6:** `learned_goals` prompt injection, `BRIDGE_JS` PASS/FAIL completion banner gating `mark_goal`, pre-probed `user_prompt` utterance, symmetric JS-`eval` capability asymmetry (`218` baseline eval calls vs `0` JS eval tool in `stategraph-mcp`), partial-credit `click-checkboxes` disclosure, `--merge-from` deterministic local validity, and iterative dev+eval suite disclosure.
- **Secrets scan:** `0` API keys or secrets across `02-miniwob-mcp/` and `common/`.
