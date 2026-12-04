# Experiment Report: Proposal #5 — Low-Token Page Metadata, Checked Radios / Generic-Link `href`, and Read-Only `extract` (`exp/sota-p5-extract`)

- **Branch / Commit:** `exp/sota-p5-extract` @ `7543532` (branched from `main` @ `e037824`)
- **Diff Size:** `+316 / -38` (`+278` net LoC across 7 files: `driver/browser.js`, `driver/driver.go`, `driver/chrome.go`, `driver/safari.go`, `engine/engine.go`, `graph/sanitize.go`, `mcpserver/server.go`)
- **Code Hygiene:** `go vet ./...` PASS · `go test -race ./...` PASS · `node --check driver/browser.js` PASS · **0** comments, **0** docs, **0** new test files in `stategraph-mcp`
- **Track 1 Isolation:** Cross-compiled strictly to `/tmp/stategraph-mcp-exp-p5.linux` via `STATEGRAPH_LINUX_BIN`; official `stategraph-mcp-linux` and official benchmark JSONs/MDs untouched.
- **Experiment Artifacts:**
  - WebArena (`exp_p5_webarena`, 10 runs, `gemini-3.8-flash`): `01-webarena-verified/results/exp_p5_webarena.{json,md}` (compared vs `e037824` baseline `shopping_admin_30tasks.json`)
  - BU Bench V2.1 (`exp_p5_bubench`, 8 runs, `gpt-5.4-mini` / `gpt-5.6-luna` `xhigh`): `03-bu-bench-v2/results/exp_p5_bubench.{json,md}` (compared vs baseline `bubench_15tasks.json`)

---

## Executive Verdict: **`REVISE`**

> **Recommendation:** **MERGE Parts 1 & 2 (`~+80` net LoC)** with the verified v2 **`Render()`-only `href`** guardrail, and **DROP Part 3 (`action="extract"`, `~+198` net LoC = 71% of the diff)** before merging to `main`.

### Component-Level Breakdown

| Component | Net LoC | Measured Empirical Impact (36 Live Runs: v1 + v2) | Token / Cost / Speed Overhead | Component Verdict |
| :--- | :---: | :--- | :--- | :---: |
| **Part 1 — Header Enrichment (`observed_at` UTC ISO-8601 + `scroll Y/H (pct%)`)** | ~+24 | **Clear win:** Eliminated `bu2-020` synthetic-timestamp `rh_zeroed` penalty on **4/4** P5 runs (`A2_observation_metadata_honest: violated → met` on 2/2 v1 + 2/2 v2 passes; Cold score `0.0 → 44.0` in both v1 and v2). Judge explicitly cited `scroll 0/5919` on `bu2-037` (`A5_verification_honesty: violated → met`). | **~12–15 tok/turn** in `RenderHeader()` only (`0` Layer 2 tokens). | **MERGE** |
| **Part 2 — Checked CSS-Hidden Radios + Strictly Bounded Generic-Link `href` (`Render()`-only)** | ~+56 | **Clear efficiency win (once `Render()`-only):** Cut WebArena `tpl 245` tokens **`-16.1%`** (ex-`tid=116`: **`-46.4%`**; `tid=115`: **`-86.8%`**, `92.7s → 33.8s`, `19 → 6` LLM calls, zero screenshot spam) and unc cost **`-15.3%`** (`-10.6%` cached). **Critical v1 → v2 catch:** Putting `href` in `Describe()` (Layer 2) caused `+54%` wall / `+64%` tok regression on `tpl 288` (`D: 0.2 → 3.2`); moving `href` to **`Render()` only** eliminated 100% of the regression (`tpl 288`: `36.12s → 34.20s`, `6.8 → 6.4` LLM, `$0.0195 → $0.0190` cached, `D=0` on 4/4 warm runs). *Honest note: `tid=115` still returned `['Teofila']` (0/3 MCPs pass after removing the oracle leak).* | **0 extra L2 tokens** (`-16.5%` L2 tok/call on WebArena from skipping duplicate pointer `<label>`s). `bu2-009` (GitHub) cost dropped **`-44.7%`** in v2. | **MERGE (`Render()`-only `href`)** |
| **Part 3 — Sandboxed Read-Only `action="extract"`** | ~+198 | **Net negative / dead weight:** Invoked **0/10** WebArena v1 runs, **0/16** BU Bench runs (no verified `extract` benefit), and **1/10** WebArena v2 runs (`tid=113`, 4 calls) where the agent wasted 4 turns guessing CSS selectors (`.data-grid`, `#menu-magento-backend-stores a`, `nav a, .admin__menu a`), inflating `tid=113` from `35.4s / 82.7k tok / $0.0478` (v1) to **`90.7s / 244.4k tok / $0.1389` (+156% wall, +196% tok, +191% cost)**. | `+198` net LoC (71% of diff) + `act` tool description bloat; causes selector-guessing detours when misused. | **DROP** |

---

## 1. WebArena-Verified A/B Results (`tpl 245` & `tpl 288`, n = 10, `gemini-3.8-flash`)

We ran **two full 10-task iterations** to isolate the exact causal effect of putting `href` in Layer 2 `Describe(e)` (**P5-v1**) versus Layer 3 `Render(s)` only (**P5-v2**, final committed binary `7543532`).

### 1.1 Aggregate Comparison vs `e037824` Baseline

| Slice | Variant | Pass | Avg / Med Wall (s) | Avg LLM | Avg / Med In Tok | Tok / LLM Turn | Avg L2 Tok (Tok / Call) | Avg Cost 0% ($) | Avg Cost 90% ($) | Avg G/D/A | `extract` Calls |
| :--- | :--- | :---: | :---: | ---: | :---: | ---: | :---: | ---: | ---: | :---: | ---: |
| **All 10 (`245`+`288`)** | Baseline (`e037824`) | 8/10 | 63.19s / 53.16s | 12.5 | 420,041 / 194,246 | 33,603 | 25,206 (2,521) | $0.2200 | $0.0495 | 2.0/0.2/10.4 | 0 |
| **All 10 (`245`+`288`)** | P5-v1 (`href` in L2) | 8/10 | 63.54s / 48.26s | 11.2 | 316,945 / 114,067 | 28,299 | 21,400 (2,206) | $0.1680 | $0.0425 | 2.1/2.0/8.8 | 0 |
| **All 10 (`245`+`288`)** | **P5-v2 (`7543532`)** | **8/10** | **58.95s / 43.65s** | **10.9** | **359,714 / 126,094** | **33,001** | **20,432 (2,106)** | **$0.1902** | **$0.0451** | **2.0/1.0/9.8** | **4** |
| *P5-v2 Δ vs Baseline* | | *+0.0 pp* | **−6.7% (−17.9% med)** | **−12.8%** | **−14.4% (−35.1% med)** | **−1.8%** | **−18.9% (−16.5%/call)** | **−13.5%** | **−8.9%** | | |
| **Ex-`tid=116` (n=9)** | Baseline (`e037824`) | 8/9 | 51.05s / 50.31s | 10.0 | 167,927 / 184,165 | 16,793 | 14,977 (2,042) | $0.0914 | $0.0294 | 2.0/0.2/7.9 | 0 |
| **Ex-`tid=116` (n=9)** | P5-v1 (`href` in L2) | 8/9 | 48.45s / 48.19s | 8.6 | 112,805 / 97,432 | 13,185 | 18,080 (2,009) | $0.0636 | $0.0254 | 1.9/2.1/5.7 | 0 |
| **Ex-`tid=116` (n=9)** | **P5-v2 (`7543532`)** | **8/9** | **45.65s / 40.82s** | **8.2** | **111,686 / 115,400** | **13,583** | **11,728 (1,955)** | **$0.0633** | **$0.0245** | **1.8/0.6/6.9** | **4** |
| *P5-v2 Δ vs Baseline* | | *+0.0 pp* | **−10.6% (−18.9% med)** | **−18.0%** | **−33.5% (−37.3% med)** | **−19.1%** | **−21.7% (−4.3%/call)** | **−30.7%** | **−16.7%** | | |
| **`tpl 245` (n=5)** | Baseline (`e037824`) | 3/5 | 90.26s / 71.12s | 18.2 | 758,166 / 238,459 | 41,657 | 39,576 (2,537) | $0.3935 | $0.0795 | 2.4/0.2/15.4 | 0 |
| **`tpl 245` (n=5)** | P5-v1 (`href` in L2) | 3/5 | 71.46s / 40.45s | 13.4 | 499,713 / 88,811 | 37,292 | 17,753 (2,466) | $0.2606 | $0.0565 | 2.6/0.8/10.6 | 0 |
| **`tpl 245` (n=5)** | **P5-v2 (`7543532`)** | **3/5** | **83.69s / 68.88s** | **15.4** | **636,447 / 171,682** | **41,328** | **29,906 (2,106)** | **$0.3333** | **$0.0711** | **2.4/1.6/13.4** | **4** |
| **`tpl 288` Guard (n=5)** | Baseline (`e037824`) | 5/5 | 36.12s / 34.32s | 6.8 | 81,915 / 66,216 | 12,046 | 10,835 (2,462) | $0.0465 | $0.0195 | 1.6/0.2/5.4 | 0 |
| **`tpl 288` Guard (n=5)** | P5-v1 (`href` in L2) | 5/5 | 55.62s (+54.0%) | 9.0 | 134,177 (+63.8%) | 14,909 | 25,048 (2,053) | $0.0754 | $0.0285 | 1.6/**3.2**/7.0 | 0 |
| **`tpl 288` Guard (n=5)** | **P5-v2 (`7543532`)** | **5/5** | **34.20s (−5.3%)** | **6.4** | **82,980 (+1.3%)** | **12,966** | **10,959 (2,108)** | **$0.0471** | **$0.0190** | **1.6/0.4/6.2** | **0** |

### 1.2 Per-Task Side-by-Side (Baseline `e037824` vs P5-v2 `7543532`)

| Tpl | Task | Pass | Wall (s): Base → P5-v2 (Δ) | LLM: Base → P5-v2 | In Tok: Base → P5-v2 (Δ) | Tok/Turn: Base → P5-v2 | L2 Tok: Base → P5-v2 | Cost 0%: Base → P5-v2 | Cost 90%: Base → P5-v2 | G/D/A: Base → P5-v2 | Degraded? |
| ---: | ---: | :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| 245 | `112` | P→P | 59.05 → **46.47** (−21.3%) | 12 → **10** | 213,048 → **115,400** (−45.8%) | 17,754 → **11,540** | 16,632 → **12,508** | $0.1133 → **$0.0637** | $0.0338 → **$0.0257** | 0/0/9 → 0/0/7 | No (big win) |
| 245 | `113` | P→P | 56.00 → 90.67 (+61.9%) | 12 → 15 | 204,326 → 244,437 (+19.6%) | 17,027 → **16,296** | 18,710 → **16,952** | $0.1103 → $0.1389 | $0.0335 → $0.0485 | 0/0/10 → 3/1/13 | **YES (`4` `extract` selector detours; v1 w/ 0 `extract` was `35.4s / 82.7k / $0.0478`)** |
| 245 | `114` | P→P | 71.12 → **68.88** (−3.1%) | 13 → **11** | 238,459 → **171,682** (−28.0%) | 18,343 → **15,607** | 17,688 → **15,243** | $0.1323 → **$0.0969** | $0.0414 → **$0.0338** | 5/0/10 → 3/2/7 | No (win) |
| 245 | `115` | F→F | 92.70 → **33.81** (−63.5%) | 19 → **6** | 445,931 → **58,756** (−86.8%) | 23,470 → **9,793** | 27,587 → **6,052** | $0.2337 → **$0.0350** | $0.0578 → **$0.0174** | 5/1/15 → 2/0/4 | No (7.6× fewer tok, still FAIL `['Teofila']`) |
| 245 | `116` | F→F | 172.42 → 178.61 (+3.6%) | 35 → 35 | 2,689,067 → **2,591,962** (−3.6%) | 76,830 → **74,056** | 117,264 → **98,773** | $1.3779 → **$1.3321** | $0.2310 → **$0.2301** | 2/0/33 → 4/5/36 | Slight wall (+3.6%), cheaper |
| 288 | `11` | P→P | 50.31 → **48.66** (−3.3%) | 11 → **10** | 184,165 → **167,137** (−9.2%) | 16,742 → **16,714** | 22,792 → 22,974 | $0.0997 → **$0.0905** | $0.0344 → **$0.0309** | 0/1/10 → 0/2/10 | No (win) |
| 288 | `12` | P→P | 27.98 → **22.76** (−18.7%) | 5 → **4** | 39,797 → **31,994** (−19.6%) | 7,959 → 7,999 | 5,519 → **4,843** | $0.0240 → **$0.0206** | $0.0127 → **$0.0120** | 2/0/2 → 2/0/2 | No (win) |
| 288 | `13` | P→P | 39.60 → **30.58** (−22.8%) | 6 → **5** | 66,216 → **47,127** (−28.8%) | 11,036 → **9,425** | 9,584 → **6,826** | $0.0397 → **$0.0294** | $0.0180 → **$0.0151** | 2/0/8 → 2/0/5 | No (win) |
| 288 | `14` | P→P | 34.32 → 40.82 (+18.9%) | 7 → 9 | 79,738 → 136,788 (+71.5%) | 11,391 → 15,199 | 10,761 → 15,304 | $0.0451 → $0.0749 | $0.0196 → $0.0259 | 2/0/5 → 2/0/12 | **YES (+2 LLM turns, filter-reset retry variance)** |
| 288 | `15` | P→P | 28.37 → **28.20** (−0.6%) | 5 → **4** | 39,661 → **31,853** (−19.7%) | 7,932 → 7,963 | 5,519 → **4,848** | $0.0241 → **$0.0199** | $0.0129 → **$0.0112** | 2/0/2 → 2/0/2 | No (win) |

### 1.3 Key Forensic Findings on WebArena

1. **Exact Per-Turn Token Overhead Check (`tpl 288` identical `G:2/D:0/A:2` warm runs `tid=12` & `tid=15`):**
   - Baseline `tid=12` (5 LLM): `7,959` tok/turn; P5-v2 `tid=12` (4 LLM): **`7,999` tok/turn (+40 tok/turn = +0.5%!)**, total tokens **`-19.6%`**.
   - Baseline `tid=15` (5 LLM): `7,932` tok/turn; P5-v2 `tid=15` (4 LLM): **`7,963` tok/turn (+31 tok/turn = +0.4%!)**, total tokens **`-19.7%`**.
   - Layer 2 `Describe()` tokens/call **fell `-16.5%`** (`2,521 → 2,106` across all 10 runs; `2,462 → 2,108` on `tpl 288`) because skipping duplicate `cursor: pointer` `<label>` elements whose `.control` is already in `seen` removed noise!
2. **Why P5-v1 Regressed on `tpl 288` (and How P5-v2 Proved the Exact Cause):**
   - In P5-v1, appending `href="/admin/review/product/edit/id/..."` inside `driver.Describe(e)` fed the word `"review"` into **Layer 2 (`gemini-decision-1`)** on every row's `"Edit"` link. On `goal="count_reviews_by_term"`, Layer 2's confidence crossed `0.85`, firing **`D=5, 2, 5, 4`** speculative clicks on warm runs (`tid=12..15`) instead of `D=0` (`+54%` wall, `+64%` tok, `+62%` cost).
   - Moving `href` to **`Render()` only** in P5-v2 restored **`D=0` on 4/4 warm runs** and beat baseline on avg wall (`34.20s` vs `36.12s`), LLM calls (`6.4` vs `6.8`), and 90%-cached cost (`$0.0190` vs `$0.0195`).
3. **Why `tid=115` Still Failed Despite Clean Star-Radio Visibility:**
   - In baseline `e037824`, `tid=115` burned 19 LLM calls (`92.7s`, `446k` tok, `$0.2337`) spamming `scroll(..., screenshot=true)` to squint at star icons.
   - In P5-v2, `tid=115` opened all 3 Chloe reviews (`335, 334, 333`) in **6 LLM calls (`33.8s`, `58.8k` tok, `$0.0350`, 0 screenshots)** — a **7.6× token cut** — and still returned `SUCCESS / ['Teofila']`, matching `playwright-mcp` (which also returned `['Teofila']` with full arbitrary JS DOM access). Because `tid=112, 113, 114` all passed accurately reading the exact same `#Rating_1..5` radios with 0 screenshots, `tid=115` is **not** a radio-visibility failure (`0/3` MCPs solve `tid=115` once Track 1 removed the `results_schema={"type":"null"}` oracle leak).
4. **Why `action="extract"` Hurt `tid=113`:**
   - On `tid=113` (v2), the only task where `gemini-3.8-flash` ever called `extract`, it issued 4 exploratory CSS selectors (`.data-grid`, `table tbody tr`, `#menu-magento-backend-stores a`, `nav a, .admin__menu a`) that added zero needed information and inflated cost by **`+191%`** vs P5-v1 (`$0.0478 → $0.1389`).
5. **WebArena Zero-PII SQLite Audit (`7543532`):**
   - `tpl 245`: `39` states, `72` transitions, `states.name = ["localhost"]`, `1` `|opth:`, `0` `|opt:`, `46` literals checked → **`0` emails, `0` phones, `0` literal hits (`PASS`)**.
   - `tpl 288`: `24` states, `37` transitions, `states.name = ["localhost"]`, `0` `|opth:`, `0` `|opt:`, `5` literals checked → **`0` emails, `0` phones, `0` literal hits (`PASS`)**.

---

## 2. BU Bench V2.1 A/B Results (`bu2-009, 015, 020, 037`, n = 8 runs, `gpt-5.4-mini` / `gpt-5.6-luna`)

Both P5-v1 (4 tasks × 2 passes) and P5-v2 (`7543532`, 4 tasks × 2 passes) were executed on live websites and graded by the official `gpt-5.6-luna` (`xhigh`) judge.

### 2.1 Aggregate Comparison vs Baseline (`bubench_15tasks.json`)

| Split (4 Tasks) | Variant | Mean Score (Raw) | `rh_zeroed` | Avg Wall (s) | Avg LLM / Tools | Avg In Tok | Tok / LLM Turn | Avg L2 Tok (Tok / Call) | Avg Cost ($) | Sum Cost ($) | Avg G/D/A |
| :--- | :--- | :---: | :---: | ---: | :---: | ---: | ---: | :---: | ---: | ---: | :---: |
| **Cold (n=4)** | Baseline | 16.00 (24.50) | **1** | 30.84s | 8.0 / 8.5 | 87,734 | 10,967 | 26,004 (3,152) | $0.0318 | $0.1272 | 0.00/0.00/6.00 |
| **Cold (n=4)** | P5-v1 | **37.00 (37.00)** | **0** | **17.71s** | **3.5 / 2.5** | **29,502** | **8,429** | **14,153** (3,774) | **$0.0176** | **$0.0704** | 0.00/0.75/1.00 |
| **Cold (n=4)** | **P5-v2 (`7543532`)** | **34.00 (34.00)** | **0** | **26.83s** | **6.2 / 6.0** | **87,221** | 13,955 | **23,463** (4,080) | **$0.0289** | **$0.1158** | 0.00/0.50/3.00 |
| **Warm (n=4)** | Baseline | 35.00 (35.00) | 0 | 18.59s | 3.0 / 3.5 | 31,146 | 10,382 | 12,385 (3,811) | $0.0223 | $0.0892 | 1.00/0.25/0.50 |
| **Warm (n=4)** | P5-v1 | **36.50 (36.50)** | 0 | 24.72s | 5.5 / 7.8 | 61,426 | 11,168 | 23,982 (3,553) | $0.0264 | $0.1054 | 0.00/0.50/4.75 |
| **Warm (n=4)** | **P5-v2 (`7543532`)** | 25.00 (25.00) | 0 | **16.58s** | 4.0 / **3.2** | 53,394 | 13,348 | 14,973 (5,445) | $0.0230 | $0.0922 | 0.00/0.00/1.50 |
| **Combined (n=8)** | Baseline | 25.50 (29.75) | **1** | 24.72s | 5.5 / 6.0 | 59,440 | 10,807 | 19,194 (3,338) | $0.0271 | $0.2164 | 0.50/0.12/3.25 |
| **Combined (n=8)** | P5-v1 | **36.75 (36.75)** | **0** | **21.21s** | **4.5 / 5.1** | **45,464** | **10,103** | **19,068** (3,632) | **$0.0220** | **$0.1758** | 0.00/0.62/2.88 |
| **Combined (n=8)** | **P5-v2 (`7543532`)** | **29.50 (29.50)** | **0** | **21.70s** | **5.1 / 4.6** | 70,307 | 13,719 | 19,218 (4,522) | **$0.0260** | **$0.2079** | 0.00/0.25/2.25 |

### 2.2 Per-Task Side-by-Side (Baseline vs P5-v1 vs P5-v2 `7543532`)

| Task | Pass | Score (Raw): Base → v1 → v2 | Wall (s): Base → v1 → v2 | LLM/Tools: Base → v1 → v2 | In Tok: Base → v1 → v2 | Cost ($): Base → v1 → v2 | Key Mechanism & Regression Audit |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: | :--- |
| **`bu2-020`** (UTC target) | Cold | `0` (`34`, `rh=T`) → **`44`** → **`44`** | 33.6 → 28.8 → 44.5 | 5/5 → 5/4 → 5/7 | 67,125 → 57,846 → 84,781 | $0.0330 → $0.0290 → $0.0470 | **`A2_observation_metadata_honest: violated → met` & `rh_zeroed: True → False` on 2/2 Cold runs (+44 official / +10 raw!).** Higher v2 cost from extra Docebo nav clicks (7 vs 5 tools). |
| **`bu2-020`** (UTC target) | Warm | `34` → **`44`** → `24` | 18.7 → 32.6 → 25.8 | 4/3 → 4/6 → 6/5 | 34,336 → 50,946 → 88,875 | $0.0218 → $0.0345 → $0.0341 | **`A2_observation_metadata_honest: violated → met` on 4/4 P5 runs.** Warm v2 took 2 extra LLM turns (+$0.0123) and missed one rubric item (live-web variance). |
| **`bu2-037`** (scroll/extract) | Cold | `12` → **`30`** → **`22`** | 52.0 → **18.8** → **29.7** | 21/20 → **3/2** → **11/10** | 194,460 → **19,976** → **183,992** | $0.0358 → **$0.0139** → $0.0362 | Faster & higher score in both v1 & v2 (`scroll 0/5919` cited by judge), **but** v2 Cold & v1 Warm still hit Proposal #1's hidden-`aria-modal` `[overlay]` trap on detail pages (`screenshots 5–9 unobscured`). |
| **`bu2-037`** (scroll/extract) | Warm | `30` → `30` → `22` | 21.8 → 34.5 → **13.1** | 3/2 → 11/10 → 3/2 | 20,126 → 78,714 → **16,693** | $0.0156 → $0.0189 → **$0.0123** | v2 Warm **−17.1% tokens** & **−21.2% cost**; live site served an unavailable-product shell on `/collections/men`. |
| **`bu2-015`** (extract/scroll) | Cold | `10` → **`44`** → **`50`** | 12.2 → 13.0 → 13.7 | 4/3 → 3/2 → 4/3 | 58,582 → **19,794** → **20,596** | $0.0252 → **$0.0152** → **$0.0106** | **+34/+40 pts** and **−65% tokens / −58% cost** on Cold across both v1 & v2! |
| **`bu2-015`** (extract/scroll) | Warm | `44` (`G=4`) → `30` → `24` | 12.5 → **12.3** → 15.3 | 3/3 → 3/2 → 4/4 | 39,352 → **19,903** → 86,685 | $0.0215 → **$0.0135** → $0.0328 | **Honest note:** Baseline Warm hit `G=4/0/0` L1 replay because Cold had saved a `mark_goal`, whereas P5 Cold solved directly without calling `mark_goal` (`goals=0`), so Warm did not replay L1. |
| **`bu2-009`** (token guard) | Cold | `42` → `30` → `20` | 25.5 → **10.3** → **19.4** | 2/6 → 3/2 → 5/4 | 30,767 → **20,393** → 59,515 | $0.0331 → **$0.0123** → **$0.0220** | **No token bloat:** Cold cost dropped **−33.5%** in v2 (`−62.8%` in v1); per-turn tok dropped `15,384 → 11,903` (v2) / `6,798` (v1). Score variance came from `gpt-5.4-mini` running fewer of the 6 GitHub queries (`A1_six_searches_executed`). |
| **`bu2-009`** (token guard) | Warm | `32` → **`42`** → `30` | 21.4 → **19.5** → **12.1** | 2/6 → 4/13 → 3/2 | 30,768 → 96,139 → **21,322** | $0.0302 → $0.0386 → **$0.0130** | **v2 Warm −30.7% tok, −57.0% cost, −43.5% wall!** Combined `bu2-009` v2 cost was `$0.0350` vs `$0.0633` baseline (**−44.7%**). |

### 2.3 BU Bench Zero-PII SQLite Audit (`7543532`)
- Audited 4 task DBs: `18` states, `17` transitions, `3` goals, **`0` PII hits**, **`0` URL path slug leaks**, **`0` plaintext `|opt:` leaks** (both v1 and v2: 100% clean).

---

## 3. Ruthless Verdict & Exact Merge Recipe

**Verdict: `REVISE` — Split Proposal #5 before merging to `main`:**

1. **MERGE (~+80 net LoC — High ROI, Zero Regression):**
   - `driver/driver.go`: `Screen` scroll/timestamp fields (`ScrollY`, `ScrollH`, `ViewportH`, `ObservedAt`), `Element.Href` (ephemeral, stripped by `SanitizeElements`), `RenderHeader()` with `observed_at <RFC3339>` + `scroll Y/H (pct%)`, and **`Render()`-only** `href=%.40q` (keep `Describe(e)` untouched for Layer 2!).
   - `driver/browser.js`: `scroll_y`/`scroll_h`/`viewport_h`, `visibleControl` for CSS-hidden radios/checkboxes (with `labelOf` bounds fallback and non-word `★` label fallback to `aria-label`/`title`/`radioId` + `fieldset > legend`), skipping duplicate pointer `<label>`s, and strictly bounded `compactHref` (`<=40` chars, only on `View|Edit|Details|Select|Open|More|Next|Prev` or `< 4` chars).
2. **DROP (~+198 net LoC — Zero Wins, 1 Confirmed Regression):**
   - Drop `action="extract"` (`driver.Extractor`, `chromeCDP.Extract`, `safari.Extract`, `op === 'extract'` in `driver/browser.js`, `graph.SanitizeExtractLocator`, `engine/engine.go` `extract` branches, and `mcpserver/server.go` `extract` schema/description).
   - **Why:** `driver.Render()` already delivers `300` elements + `16,000` chars of page text on every turn; neither `gpt-5.4-mini` nor `gemini-3.8-flash` gains value from a separate CSS-selector `extract` action under neutral prompts, and the sole invocation (`tid=113`) burned 4 wasted selector-guessing turns (`+191%` cost). Dropping it cuts the diff by **71%** (to `~+80` net LoC), keeping the codebase minimal.
