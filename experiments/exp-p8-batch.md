# Experiment Report: Proposal #8 — Bounded Same-Origin Read-Only `extract_each` (`exp/sota-p8-batch`)

## Verdict: `DROP` (Do NOT Merge into Phase 1 / `main`)

**Bottom line:** While `extract_each` was mechanically sound (strict same-origin enforcement, `<= 15` URL cap, 5-way concurrency / 10s timeout, `<= 16 KB` total JSON cap verified live, **0 SQLite PII leaks**, and **0 direct misuse** on simple `tpl 288` tasks), **it failed its primary empirical validation gate**:
- **WebArena (`tpl 245` + `tpl 288`, n=10):** **+0.0 pp SR** (`8/10 → 8/10`). Both target failures (`tid=115` and `tid=116`) **still failed**, while overall WebArena wall time (`+25.4%`), input tokens (`+13.0%`), uncached cost (`+13.5%`), and 90%-cached cost (`+20.8%`) all regressed.
- **Simple-task guard (`tpl 288`, n=5):** `extract_each` fired **0/5 times** (zero misuse) and held **5/5 (100%) SR**, **but** wall time (`+37.6%`), LLM calls (`+41.2%`), tokens (`+98.1%`), and uncached cost (`+91.9%`) regressed on this sample due to Gemini Flash trajectory variance / top-level-vs-`steps` argument drops (`tid=14`, `tid=15`), leaving no clean no-regression signal.
- **BU Bench V2.1 (`bu2-015`, `bu2-037`, n=4):** Headline score improved (`24.0 → 31.0`, `−25.9%` tok, `−17.7%` cost), **but** trace/screenshot forensics confirm `extract_each` did **not** drive those gains (`bu2-037` remained blocked by the false-positive `[overlay]` bug with `shots == tools` on both passes, and `bu2-015` Warm recorded `4/5` shots with 1 `mark_goal`).
- **Codebase cost:** **+279 / −9 lines (+270 net LoC)** across 6 files for **0 solved target tasks**. Archive `exp/sota-p8-batch` (`bb08fd7`) and revisit only in Phase 2 *after* Proposals #1 and #5 land (so pages stop false-positive overlay traps and expose link `href`s / checked radios natively).

---

## 1. Implementation & Verification Summary

- **Branch / Commit:** `exp/sota-p8-batch` @ `bb08fd7` (branched from `main` `e037824`)
- **Cross-Compiled Artifact:** `/tmp/stategraph-mcp-exp-p8.linux` (official `stategraph-mcp-linux` and official benchmark JSONs/MDs completely untouched)
- **Diff (`+279 / −9`, zero comments, zero docs, zero new test files):**
  - `driver/browser.js`: Async `extract_each` op supporting CSS link selectors, comma/newline-separated same-origin URLs, and example-link `index` peer expansion; strict same-origin `GET` `fetch(..., { mode: 'same-origin', credentials: 'same-origin' })` + `DOMParser` (zero `eval`); hard caps (`limit <= 15` URLs + `more_urls` tail hint, concurrency `5`, `10s` per-request `AbortController` timeout, `14.5 KB` text budget); extracts `title`, `checked` radio/checkbox labels, filled form `fields`, and clean `TreeWalker` main text snippet.
  - `driver/driver.go`, `driver/safari.go`, `driver/chrome.go`: Optional 1-method `BatchExtractor` interface + CDP `Runtime.evaluate(..., awaitPromise: true)` with 35s bounded timeout.
  - `engine/engine.go`: Ephemeral `execExtractEach` returning batch output directly in `Result.Keypoints` (`<= 14,800` UTF-8 bytes so total JSON `<= 16 KB`), `ImagePNG = nil`, skipping redundant `observeSession`, Layer 2 auto-resume, and SQLite persistence (Zero-PII guaranteed).
  - `mcpserver/server.go`: Added `extract_each` to `act` schema (`Action`, `Input`, and concise usage guard in `Description`).
- **Pre-Benchmark Verification:**
  - `go vet ./...` & `go test -race ./...`: **PASS**
  - Local live-Chrome smoke test against 18-row mock Magento server: verified CSS selector (`18 matched → 15 fetched`, `14,792 B` total JSON `<= 16,384 B`, session cookie inherited, `Rating=2 stars` + `Nickname=Nick_1` extracted), comma-URL list (`3/3`), `index=0` table-column expansion (`15/18`), explicit cross-origin URL rejection (`isError=true`), cross-origin selector rejection (`isError=true`), and `0` SQLite PII leaks.

---

## 2. Side-by-Side A/B Results: WebArena-Verified (`shopping_admin`, `tpl 245` & `tpl 288`, n=10)

Baseline: [shopping_admin_30tasks.json](../01-webarena-verified/results/shopping_admin_30tasks.json) (`e037824`)  
Experiment: `exp_p8_webarena.json` (`bb08fd7`, `gemini-3.8-flash`, `concurrency=2`)

### 2.1 Aggregate Comparison

| Slice | Arm | Pass Rate | Avg Wall (s) | Avg LLM | Avg Input Tok | Total Cost 0% ($) | Total Cost 90% ($) | `extract_each` Calls | Zero-PII Audit |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: |
| **`tpl 245`** (5 tasks) | Baseline (`e037824`) | 60.0% (3/5) | 90.26s | 18.2 | 758,166 | $1.9675 | $0.3975 | — | PASS |
| **`tpl 245`** (5 tasks) | **Exp P8 (`bb08fd7`)** | **60.0% (3/5)** | **108.76s (+20.5%)** | **17.4 (−4.4%)** | **787,129 (+3.8%)** | **$2.0509 (+4.2%)** | **$0.4434 (+11.5%)** | **6 explicit / 9 inferred** | **PASS (46 lits, 0 hits)** |
| **`tpl 288`** (5 tasks) | Baseline (`e037824`) | 100.0% (5/5) | 36.12s | 6.8 | 81,915 | $0.2326 | $0.0977 | — | PASS |
| **`tpl 288`** (5 tasks) | **Exp P8 (`bb08fd7`)** | **100.0% (5/5)** | **49.71s (+37.6%)** | **9.6 (+41.2%)** | **162,263 (+98.1%)** | **$0.4463 (+91.9%)** | **$0.1546 (+58.2%)** | **0 (0% misuse)** | **PASS (5 lits, 0 hits)** |
| **Combined (10)** | Baseline (`e037824`) | 80.0% (8/10) | 63.19s | 12.5 | 420,041 | $2.2001 | $0.4952 | — | 2/2 PASS |
| **Combined (10)** | **Exp P8 (`bb08fd7`)** | **80.0% (8/10)** | **79.24s (+25.4%)** | **13.5 (+8.0%)** | **474,696 (+13.0%)** | **$2.4971 (+13.5%)** | **$0.5980 (+20.8%)** | **6 / 9** | **2/2 PASS** |

### 2.2 Per-Task Breakdown

| Tpl | Task ID | Run | Base Pass | Exp Pass | Base → Exp Wall (s) | Base → Exp LLM | Base → Exp Input Tok | Base → Exp Cost 0% ($) | Base → Exp Cost 90% ($) | Base → Exp G/D/A | `extract_each` |
| ---: | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 245 | 112 | 1 | PASS | PASS | 59.05 → 107.65 | 12 → 23 | 213,048 → 1,110,239 | $0.1133 → $0.5720 | $0.0338 → $0.1298 | 0/0/9 → 0/0/19 | 0 |
| 245 | 113 | 2 | PASS | PASS | 56.00 → 68.75 | 12 → 10 | 204,326 → 143,271 | $0.1103 → $0.0781 | $0.0335 → $0.0269 | 0/0/10 → 9/1/7 | 0 |
| 245 | 114 | 3 | PASS | PASS | 71.12 → 63.71 | 13 → 8 | 238,459 → 92,558 | $0.1323 → $0.0526 | $0.0414 → $0.0216 | 5/0/10 → 3/0/3 | 0 |
| 245 | **115** | 4 | **FAIL** | **FAIL** | 92.70 → 63.95 | 19 → 11 | 445,931 → 192,475 | $0.2337 → $0.1055 | $0.0578 → $0.0406 | 5/1/15 → 2/0/8 | **0** |
| 245 | **116** | 5 | **FAIL** | **FAIL** | 172.42 → 239.72 | 35 → 35 | 2,689,067 → 2,397,103 | $1.3779 → $1.2426 | $0.2310 → $0.2245 | 2/0/33 → 3/4/32 | **6 / 9** |
| 288 | 11 | 1 | PASS | PASS | 50.31 → 63.95 | 11 → 12 | 184,165 → 233,037 | $0.0997 → $0.1243 | $0.0344 → $0.0381 | 0/1/10 → 0/0/16 | 0 |
| 288 | 12 | 2 | PASS | PASS | 27.98 → 29.13 | 5 → 6 | 39,797 → 63,995 | $0.0240 → $0.0369 | $0.0127 → $0.0158 | 2/0/2 → 2/1/8 | 0 |
| 288 | 13 | 3 | PASS | PASS | 39.60 → 41.38 | 6 → 7 | 66,216 → 85,539 | $0.0397 → $0.0493 | $0.0180 → $0.0211 | 2/0/8 → 2/0/5 | 0 |
| 288 | 14 | 4 | PASS | PASS | 34.32 → 48.34 | 7 → 11 | 79,738 → 199,684 | $0.0451 → $0.1104 | $0.0196 → $0.0404 | 2/0/5 → 3/3/7 | 0 |
| 288 | 15 | 5 | PASS | PASS | 28.37 → 65.77 | 5 → 12 | 39,661 → 229,060 | $0.0241 → $0.1253 | $0.0129 → $0.0391 | 2/0/2 → 2/0/12 | 0 |

### 2.3 Forensic Trace Diagnosis (`tid=116`, `tid=115`, `tpl 288`)

1. **`tid=116` (`extract_each` fired cleanly late, still hit `max_turns=35`):**
   - `gemini-3.8-flash` burned **23 turns (`t0`–`t22`)** wandering Catalog → Categories → Products → All Reviews trying to discover all products in the Women/Men Tanks categories (and also tripped on `t1` by mixing top-level `action`/`index`/`input` with `steps=[...]`, which `engine.go:200` silently drops).
   - At `t23`, it finally discovered `extract_each` (`act(action="extract_each", index=38)`), and from `t27`–`t34` called `extract_each` 8 more times using comma-separated URLs—including batching up to 15 storefront `/review/product/listAjax/id/...` endpoints in single calls (`t33`, `t34`).
   - **Result:** Tokens dropped `−10.9%` (`2.69M → 2.40M`) and uncached cost dropped `−9.8%` (`$1.3779 → $1.2426`), but wall time jumped `+39.0%` (`172.42s → 239.72s`) and it still exhausted `max_turns=35` (`score = 0.0`).
   - **Key insight:** Without Proposal #5 exposing `href`s natively on listing pages (and without fixing `engine.go:200`'s `action`+`steps` drop), `extract_each` alone cannot prevent the agent from spending 20+ turns hunting for URLs/categories before invoking batch fetch.
2. **`tid=115` (`extract_each` never invoked):**
   - With only 3 matching review rows ("Chloe tank"), the model never chose `extract_each`, opened `/edit/id/335`, `334`, `333` sequentially, still could not read checked star radios reliably on single-page `Render()`, and still returned `['Teofila']` instead of `NOT_FOUND_ERROR`. This confirms `tid=115` is a **Proposal #5** (single-page radio visibility) problem, not a Proposal #8 problem.
3. **`tpl 288` (0 misuse, but higher cost on this run):**
   - `extract_each` fired **0/5 times** on `tpl 288` (and **0/4 times** on `tid=112..115`).
   - The `tpl 288` token/cost jump (`$0.2326 → $0.4463` unc) came from Gemini Flash run-to-run trajectory variance (`tid=15` reset the filter and opened Edit rows `[38]`/`[40]` manually; `tid=14` mixed top-level `action` + `steps` on `t3`) rather than `extract_each` execution—our schema delta is only ~55 tokens/turn (`<0.5%` of total tokens). Still, we observed zero net benefit to offset the extra tool-surface complexity.

---

## 3. Side-by-Side A/B Results: BU Bench V2.1 (`bu2-015`, `bu2-037`, n=4)

Baseline: [bubench_15tasks.json](../03-bu-bench-v2/results/bubench_15tasks.json) (`e037824`)  
Experiment: `exp_p8_bubench.json` (`bb08fd7`, `gpt-5.4-mini`, judge `gpt-5.6-luna/xhigh`, `max-parallel=2`)

| Task | Pass | Base → Exp Score | Base → Exp Wall (s) | Base → Exp LLM | Base → Exp Tools (Shots) | Base → Exp Input Tok | Base → Exp Cost ($) | Base → Exp G/D/A | `extract_each` Evidence |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `bu2-015` | Cold | 10.0 → **30.0** (+20.0) | 12.19 → 13.05 | 4 → 5 | 3 (3) → 4 (1) | 58,582 → 63,983 | $0.0252 → $0.0280 | 0/0/3 → 0/1/1 | Unconfirmed (`transitions=2` matches `D=1, A=1`) |
| `bu2-015` | Warm | 44.0 → **58.0** (+14.0) | 12.55 → 30.36 | 3 → 5 | 3 (3) → 5 (4) | 39,352 → 31,314 | $0.0215 → $0.0193 | 4/0/0 → 0/0/2 | `0` (`4` shots + `1` `mark_goal` = `5` tools) |
| `bu2-037` | Cold | 12.0 → 12.0 (0.0) | 52.05 → **29.39** | 21 → 8 | 20 (20) → 7 (7) | 194,460 → **54,342** | $0.0358 → **$0.0163** | 0/0/19 → 0/0/6 | **0** (`shots == tools == 7`; blocked by `[overlay]` bug) |
| `bu2-037` | Warm | 30.0 → 24.0 (−6.0) | 21.76 → 31.20 | 3 → 11 | 2 (2) → 10 (10) | 20,126 → 81,842 | $0.0156 → $0.0172 | 0/1/1 → 0/0/9 | **0** (`shots == tools == 10`; blocked by `[overlay]` bug) |
| **Combined (4)** | **All** | **24.0 → 31.0 (+7.0)** | **24.63 → 26.00 (+5.6%)** | **7.75 → 7.25** | — | **78,130 → 57,870 (−25.9%)** | **$0.0982 → $0.0808 (−17.7%)** | — | **Zero SQLite PII (`0/0/0`)** |

**Honest attribution:** Because `exp_p8_batch` explicitly sets `ImagePNG = nil` on `extract_each` while the BU Bench harness injects `screenshot=True` on every `run`/`act`/`observe`, `shots == tools` on both `bu2-037` runs (7/7, 10/10) and `shots = tools - 1` (`mark_goal`) on `bu2-015` Warm prove `extract_each` did **not** fire on those runs. Both `bu2-037` runs again hit the pre-existing false-positive `[overlay]` bug (judge explicitly observed: *"while the tool keypoints and final result describe a persistent overlay"*). The `bu2-015` score lift is live-web / agent trajectory variance, not a Proposal #8 win.

---

## 4. Recommendation & Bonus Engineering Finding

1. **Verdict: `DROP` Proposal #8 from Phase 1.** Do **not** merge `exp/sota-p8-batch` (`bb08fd7`) into `main`. Adding +270 net LoC yields `+0.0 pp` on WebArena, fails to recover `tid=116` or `tid=115`, and does not fire reliably on BU Bench without upstream dependencies.
2. **Pre-requisites if revisited in Phase 2:**
   - Land **Proposal #1** (fixes `bu2-037`'s false-positive `[overlay]` trap) and **Proposal #5** (exposes checked star radios for `tid=115` and link `href`s so models don't blindly guess selectors or hunt for URLs).
   - Shrink `extract_each` to `<= 70 LoC` before re-evaluating.
3. **Bonus bug spotted in `engine/engine.go:200` (independent of Proposal #8):** When an LLM passes both top-level `action`/`index`/`input` AND `steps=[...]` in one `act` call (observed in `tid=112 t4/t8`, `tid=116 t1`, `tid=14 t3`), `if len(steps) == 0` silently drops the top-level action! Prepending the top-level action when `req.Action != "" && len(req.Steps) > 0` (3 lines in `engine/engine.go`) would prevent multi-turn silent step drops across all tasks.
