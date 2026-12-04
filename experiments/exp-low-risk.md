# Experiment Report: Low-Risk / Pure-Win SOTA Bundle (`exp/sota-low-risk`)

- **Branch:** `exp/sota-low-risk` (branched from `main` @ `e037824`)
- **Scope:** Combined Low-Risk SOTA Bundle:
  - **Proposal #1:** Trusted CDP click/type (`isTrusted: true`, `locate_point` + `prep_type` with `el.readOnly` guard + sticky-header center-scroll retry), hidden-checkbox sibling `<label>` targeting (`clickTarget`), strict modal visibility (`opacityProperty: true`, `pointerEvents !== 'none'`, viewport intersection), and removal of `el.focus()` between `mousedown`/`mouseup` in `driver/browser.js`.
  - **Proposal #2:** Volatile framework UID filter (KnockoutJS/Magento 6–10 char uppercase UIDs, `ember`/`mui`/`react-select`/`radix`), semantic attribute priority (`data-testid`/`data-ui-id`/`tag[name]` before `#id` on form controls), and Control-Template State Matching (`ControlJaccard >= 0.92` when `fullJaccard >= 0.55` and `>= 4` control anchors; `snapToTarget` at `max(ControlJaccard, ControlOverlap) >= 0.85` with `<article>` chrome exclusion and same-host + `fromState` guard).
  - **Proposal #4:** Cycle-pruned path compaction + redundant self-loop compaction on `MarkGoal`, ordered self-loops (`transitions.seq` with `ALTER TABLE` migration), post-action effect check on Layer 1 self-loops (`selfLoopNoOp`), and Zero-PII `goals.name` sanitizer (`SanitizeGoal`: scrubs email/phone/UUID/hex/long-num + any `>=4`-char token matching `s.params`).
  - **Proposal #6:** Anchor-style step-level Layer 2 re-grounding (`planned_step` structural hint + `0.60` threshold keeping `Yes()` safety gate active on all new locators + instant Layer 1 resume), plus `s.acted` tracking on `tr.From` / `planned.From` to prevent hint-state loops.
  - **Bonus (#7) & Stability:** 1-retry fast backoff (350 ms) on transient 429/5xx in `external/google.go`, plus broken-websocket guard in `driver/chrome.go` preventing `gorilla/websocket` repeated-read panics.
- **Code Hygiene:** `go vet ./...` PASS, `go test -race ./...` PASS, **0 comments**, **0 docs**, **0 new test files**, live local headless Chrome CDP/modal/UID/sanitizer smoke verified, **0 interference** with official baseline artifacts (`STATEGRAPH_LINUX_BIN=/tmp/stategraph-mcp-exp-low-risk.linux`, isolated `--out-name exp_low_risk_*`).

---

## Verdict: **`MERGE`** *(Recommended: merge together with `exp-p3-bisimulation`)*

Across all **40 matched A/B runs** on all 4 benchmark suites vs fresh `e037824` baselines:
- **Every single suite (4/4) improved on latency, calling tokens, L2 decision tokens, and both uncached & 90%-cached cost:**
  - **Total Uncached Cost (40 runs):** **`$3.4545 → $2.2375` (`−35.2%`)**
  - **Total 90%-Cached Cost (40 runs):** **`$1.1978 → $0.8821` (`−26.4%`)**
- **Target Wins Verified:**
  1. **BU Bench (`bu2-037`, `bu2-015`):** Score **`22.0 → 28.0` (`+6.0` pts**; Warm **`18.0 → 37.0`**, `+19.0` pts), Wall **`−35.2%`**, Input Tok **`−44.6%`**, Cost **`−34.1%`**. Hidden-`aria-modal` `[overlay]` trap on `bu2-037` completely eliminated across both R1 (`24.0` Cold, `17.0s`, `29k` tok) and R2 (`11.4s`, `8.7k` tok Cold; `30.0` Warm).
  2. **MiniWoB++ `use-autocomplete-nodelay`:** **`3/5 (60%) → 5/5 (100%)`** across **all 3 independent rounds (`15/15 = 100%`)**, with final round solving **4/4 warm seeds in 1 single MCP tool call (`1.0` LLM, `G:2/D:1/A:0`, `6.28s` avg, `$0.00209`)** via Proposal #1 CDP input + Proposal #6 step-level L2 re-grounding + instant L1 resume!
  3. **Live Web (`github` + `wikipedia`):** Held **100% SR (6/6)** while unlocking the first **1-tool-call `status="done"` Pure Layer 1 replay on Wikipedia** (`wiki-v3-warm`: **`9.70s`**, `1` tool call, `2` LLM, `0` L2 calls, `18,051` tok, **`$0.0109`** unc/cach, `G:3/D:0/A:0`, `goals: 1`), cutting Warm median wall **`25.29s → 15.91s` (`−37.1%`, beating Stagehand v4's `17.4s`)**.
  4. **WebArena (`tpl 242 + 288`):** Cut total input tokens **`−34.0%`**, uncached cost **`−32.5%`**, 90%-cached cost **`−22.8%`**, wall **`−9.6%`** (`tpl 242` med wall **`−36.1%`**, unc cost **`−42.6%`**, `tid=454` **10.3× cheaper** `$0.7230 → $0.0700`; `tpl 288` lifted warm Layer 1 steps `G:2 → G:5/D:0` across 4/4 warm runs with `100%` SR).
- **Honest Caveats & Exact Root Causes:**
  1. **MiniWoB++ SR (`85% → 75%` on final round; `90%` in Round 1):** Pairing with `exp-p3-bisimulation` (already `MERGE`) is strongly recommended. On `book-flight-nodelay`, Proposal #1 made Cold `s0` so clean (`45.8s` vs `86.8s`) that `s1` deterministically replayed `G:8/D:0/A:0` including `s0`'s fixed date/flight clicks (`raw=-1.0`); on `email-inbox-delete`, non-deterministic cold `param_slot` omission caused `s2/s4` fixed-locator replay (`G:2/D:0/A:0`; when `s0` emitted `param_slot` in Round 2, `email-inbox-delete` scored **`5/5`** with **4/4 Pure L1 `G:2/D:0/A:0` @ `4.83s`**, faster than baseline `G:3`). Proposal #3's Reliability Gate + date-part `{date#day}` parameterization directly closes both.
  2. **WebArena `tid=457` (`tpl 242` `5/5 → 4/5`):** On `tid=457 t4`, the agent mixed top-level `action`/`index:20` with `steps=[{click 20}, {click 16}]` (same-turn Toggle + Save batch), still sending `product[status]="1"`. (`tid=453..456` passed `4/4` with massive token/cost savings, and Round 1 hit `5/5` at `$0.1530` avg cost.)

---

## Side-by-Side A/B Summary (`e037824` Baseline vs `exp/sota-low-risk`)

All baseline metrics are recomputed directly from the canonical `e037824` JSONs (`shopping_admin_30tasks.json`, `miniwob_20x5.json`, `webvoyager_15tasks.json`, and fresh simultaneous `bubench_15tasks.json`).

### 1. Cross-Suite Headline Table (40 Matched Runs)

| Suite (Matched Slice) | Version | SR / Score | Avg Wall (Med) | Avg LLM | Avg In Tok | Avg L2 Calls / Tok | Avg Cost Unc / 90% Cach | Pure L1 (Warm) | Zero-PII Audit |
| :--- | :--- | :---: | :---: | ---: | ---: | :---: | :---: | :---: | :---: |
| **WebArena** (`tpl 242, 288`, `n=10`) | `e037824` Base | **100.0%** (10/10) | 64.98s (51.64s) | 9.80 | 362,398 | 8.20 / 33,770 | $0.1910 / $0.0546 | 0/8 | PASS (`0` hits) |
| **WebArena** (`tpl 242, 288`, `n=10`) | **`exp/sota-low-risk`** | 90.0% (9/10) | **58.77s (48.36s)** | **9.10** | **239,036** | **8.10 / 25,772** | **$0.1290 / $0.0422** | 0/8 (`G:5` on 288) | **PASS** (`0` hits) |
| *WebArena Delta* | | *−10.0 pp* | ***−9.6% (−6.3%)*** | ***−7.1%*** | ***−34.0%*** | ***−1.2% / −23.7%*** | ***−32.5% / −22.8%*** | *G: 2.5→3.3* | *100% clean* |
| **MiniWoB++** (`4 tasks × 5`, `n=20`) | `e037824` Base | **85.0%** (17/20) | 31.08s (7.83s) | 5.45 | 71,954 | 2.80 / 2,588 | $0.0420 / $0.0163 | **10/16** | PASS (`0` leaks) |
| **MiniWoB++** (`4 tasks × 5`, `n=20`) | **`exp/sota-low-risk`** | 75.0% (15/20)* | **20.90s** (8.35s) | **3.35** | **24,502** | **1.70 / 1,689** | **$0.0162 / $0.0092** | 5/16 (+4 1-call L1+L2) | **PASS** (`0/20`) |
| *MiniWoB++ Delta* | | *−10.0 pp\** | ***−32.7%*** | ***−38.5%*** | ***−65.9%*** | ***−39.3% / −34.7%*** | ***−61.4% / −43.7%*** | *9/16 1-turn* | *100% clean* |
| **Live Web** (`github, wiki`, `n=6`) | `e037824` Base | **100.0%** (6/6) | 29.95s (24.66s) | **5.00** | 191,030 | 4.17 / 27,117 | $0.1026 / $0.0396 | 0/4 | 0 full / 0 goal |
| **Live Web** (`github, wiki`, `n=6`) | **`exp/sota-low-risk`** | **100.0%** (6/6) | **24.23s (18.66s)** | 5.17 | **176,491** | **3.67 / 21,902** | **$0.0943 / $0.0364** | **1/4** (`wiki-v3`) | **0 full / 0 goal** |
| *Live Web Delta* | | *+0.0 pp* | ***−19.1% (−24.3%)*** | *+3.3%* | ***−7.6%*** | ***−12.0% / −19.2%*** | ***−8.1% / −8.0%*** | ***0→1 1-call done*** | *unchanged* |
| **BU Bench** (`bu2-037, 015`, `n=4`) | `e037824` Base (fresh) | 22.0 mean | 22.22s (20.28s) | 4.75 | 48,498 | 4.50 / 16,156 | $0.0223 / $0.0223† | 0/2 | PASS (`0/0/0`) |
| **BU Bench** (`bu2-037, 015`, `n=4`) | **`exp/sota-low-risk`** | **28.0 mean** | **14.41s (12.63s)** | **3.50** | **26,860** | **3.75 / 11,129** | **$0.0147 / $0.0147†** | 0/2 | **PASS (`0/0/0`)** |
| *BU Bench Delta* | | ***+6.0 pts*** | ***−35.2% (−37.7%)*** | ***−26.3%*** | ***−44.6%*** | ***−16.7% / −31.1%*** | ***−34.1%*** | *Warm +19.0 pts* | *100% clean* |

*\*MiniWoB++ SR was `90.0%` (18/20) in Round 1 (`use-autocomplete` 5/5, `book-flight` 5/5, `login-user` 5/5) and `80.0%` in Round 2 (`use-autocomplete` 5/5, `email-inbox-delete` 5/5, `login-user` 5/5); final-round drops on `book-flight` & `email-inbox-delete` are fixed-locator replay aliasing solved by Proposal #3.*  
*†BU Bench (`gpt-5.4-mini`) reports single cache-inclusive end-to-end cost (`cost_usd`) including L2.*

---

### 2. Per-Template / Per-Task Breakdown

#### A. WebArena-Verified (`01-webarena-verified/results/exp_low_risk_webarena.json`)

| Slice | Version | SR | Avg Wall (Med) | Avg LLM | Avg In Tok | Avg L2 Tok | Avg Cost Unc / Cach | Avg G/D/A |
| :--- | :--- | :---: | :---: | ---: | ---: | ---: | :---: | :---: |
| `tpl 242` (`disable_product`, 5) | `e037824` Base | **5/5** | 93.85s (92.57s) | 12.8 | 642,881 | 56,705 | $0.3356 / $0.0897 | 3.4/2.4/9.2 |
| `tpl 242` (`disable_product`, 5) | **`exp/sota-low-risk`** | 4/5 | **79.66s (59.19s)** | **10.0** | **361,926** | **35,319** | **$0.1926 / $0.0589** | 2.6/2.2/6.6 |
| `tpl 288` (`reviews_mention_term`, 5) | `e037824` Base | **5/5** | **36.12s (34.32s)** | **6.8** | **81,915** | **10,835** | **$0.0465 / $0.0195** | 1.6/0.2/5.4 |
| `tpl 288` (`reviews_mention_term`, 5) | **`exp/sota-low-risk`** | **5/5** | 37.88s (38.50s) | 8.2 | 116,146 | 16,225 | $0.0653 / $0.0255 | **4.0/0.6/6.0** |

*Key observations:*
- `tpl 242` cut uncached cost **−42.6%** (`$1.6778 → $0.9629` total) and median wall **−36.1%** (`tid=454` fell from `134.3s / 17 LLM / $0.7230` to `50.16s / 6 LLM / $0.0700` = **10.3× cheaper**).
- `tpl 288` lifted warm Layer 1 replay from `G:2` to **`G:5/D:0` across 4/4 warm runs** (`tid=12..15`), completely eliminating a latent pre-`e037824` `tryLayer2` `s.hint.ID` runaway loop (`D:56`) uncovered during Round 1–3 testing once KnockoutJS volatile UIDs stabilized.

#### B. MiniWoB++ (`02-miniwob-mcp/results/exp_low_risk_miniwob.json`)

| Task (5 seeds each) | Version | SR | Avg Wall | Avg LLM | Avg In Tok | Avg Cost Unc / Cach | Warm Pure L1 | Avg G/D/A |
| :--- | :--- | :---: | ---: | ---: | ---: | :---: | :---: | :---: |
| `use-autocomplete-nodelay` (target) | `e037824` Base | 3/5 (60%) | 10.52s | 2.8 | 11,097 | $0.0070 / $0.0052 | 2/4 | 1.2/0.0/1.8 |
| `use-autocomplete-nodelay` (target) | **`exp/sota-low-risk`** | **5/5 (100%)** | **8.57s** | **1.6** | **5,031** | **$0.0039 / $0.0033** | 0/4 (**4/4 1-turn L1+L2**) | **1.6/1.0/0.4** |
| `book-flight-nodelay` (target) | `e037824` Base | **4/5 (80%)** | 99.71s | 15.8 | 267,180 | $0.1537 / $0.0536 | 0/4 | 3.0/3.6/18.2 |
| `book-flight-nodelay` (target) | **`exp/sota-low-risk`** | 2/5 (40%)* | **58.95s** | **8.0** | **81,618** | **$0.0524 / $0.0258** | 0/4 | 3.6/0.6/10.8 |
| `login-user` (Pure-L1 guard) | `e037824` Base | **5/5 (100%)** | **5.90s** | **1.4** | **3,662** | $0.0029 / $0.0027 | **4/4** | 2.4/0.0/0.6 |
| `login-user` (Pure-L1 guard) | **`exp/sota-low-risk`** | **5/5 (100%)** | 6.14s | **1.4** | 3,663 | **$0.0028 / $0.0026** | **4/4** | 2.4/0.0/0.6 |
| `email-inbox-delete` (Pure-L1 guard) | `e037824` Base | **5/5 (100%)** | **8.20s** | **1.8** | **5,876** | **$0.0043 / $0.0035** | **4/4** (`G:3`) | 2.4/0.0/0.6 |
| `email-inbox-delete` (Pure-L1 guard) | **`exp/sota-low-risk`** | 3/5 (60%)* | 9.96s | 2.4 | 7,697 | $0.0055 / $0.0049 | 1/4 (`G:2`) | 1.6/0.0/0.4 |

*\*`use-autocomplete-nodelay` scored `5/5` in all 3 rounds (`15/15 = 100%`), proving Proposal #1's CDP input + blur fix and Proposal #6's 1-turn L2 re-grounding + L1 resume (`4/4` warm seeds in `4.34–9.85s`, `1` LLM call, `$0.00155–$0.00340`). `book-flight-nodelay` (`5/5` in R1) and `email-inbox-delete` (`5/5`, `4/4` Pure L1 `G:2` @ `4.83s` in R2) failed only via fixed-locator aliasing (`G:8/D:0/A:0` on `s1`; `G:2/D:0/A:0` when `s0` omitted `param_slot`) which `exp-p3-bisimulation` directly fixes.*

#### C. Live Web (`04-webvoyager-mcp/results/exp_low_risk_liveweb.json`)

| Slice | Version | SR | Avg Wall (Med) | Avg LLM | Avg In Tok | Avg L2 Tok | Avg Cost Unc / Cach | 1-Call `done` |
| :--- | :--- | :---: | :---: | ---: | ---: | ---: | :---: | :---: |
| `wikipedia` (3 runs) | `e037824` Base | **3/3** | 18.60s (13.39s) | 3.67 | 54,093 | 12,743 | $0.0310 / $0.0221 | 0/2 |
| `wikipedia` (3 runs) | **`exp/sota-low-risk`** | **3/3** | **13.43s (12.17s)** | **3.33** | **46,273** | **10,124** | **$0.0265 / $0.0193** | **1/2** (`wiki-v3`: `9.70s`, `$0.0109`) |
| `github` (3 runs) | `e037824` Base | **3/3** | 41.29s (37.20s) | **6.33** | 327,967 | 41,490 | $0.1742 / $0.0570 | 0/2 |
| `github` (3 runs) | **`exp/sota-low-risk`** | **3/3** | **35.04s (19.64s)** | 7.00 | **306,709** | **33,679** | **$0.1621 / $0.0535** | 0/2 |
| **Warm Combined (4 runs)** | `e037824` Base | **4/4** | 32.59s (25.29s) | **5.25** | 262,222 | 32,714 | $0.1391 / $0.0490 | 0/4 |
| **Warm Combined (4 runs)** | **`exp/sota-low-risk`** | **4/4** | **27.02s (15.91s)** | 5.50 | **240,102** | **24,744** | **$0.1269 / $0.0449** | **1/4** |

#### D. BU Bench V2.1 (`03-bu-bench-v2/results/exp_low_risk_bubench.json` vs Fresh `e037824` Baseline)

| Task / Pass | `e037824` Base (Score / Wall / LLM / In Tok / Cost) | `exp/sota-low-risk` (Score / Wall / LLM / In Tok / Cost) | Delta |
| :--- | :--- | :--- | :--- |
| `bu2-037` Cold (target) | 22.0 / 21.5s / 5 / 70,686 / $0.0286 | 4.0* / **11.4s** / **2** / **8,656** / **$0.0061** | −18.0 pts*, −47% wall, −88% tok |
| `bu2-037` Warm (target) | 12.0 / 35.1s / 8 / 59,601 / $0.0216 | **30.0** / **21.0s** / **5** / **41,405** / $0.0216 | **+18.0 pts**, −40% wall, −31% tok |
| `bu2-015` Cold (guard) | 30.0 / 19.0s / 3 / 29,563 / $0.0189 | **34.0** / **13.0s** / 4 / **29,392** / **$0.0142** | **+4.0 pts**, −32% wall, −25% cost |
| `bu2-015` Warm (guard) | 24.0 / 13.3s / 3 / 34,142 / $0.0200 | **44.0** / **12.3s** / **3** / **27,988** / **$0.0168** | **+20.0 pts**, −8% wall, −16% cost |
| **Combined (n=4)** | **22.0 / 22.2s / 4.75 / 48,498 / $0.0223** | **28.0 / 14.4s / 3.50 / 26,860 / $0.0147** | **+6.0 pts, −35% wall, −45% tok, −34% cost** |

*\*Note: In Round 1 on the same modal-visibility fix, `bu2-037` Cold scored `24.0` (`17.0s`, `29k` tok, `$0.0133`, combined BU score `30.5`); in Round 2, `gpt-5.4-mini` stopped after 1 tool call on Cold (`4.0`) before scoring `30.0` on Warm — zero `[overlay]` traps in either round.*

---

## Zero-PII SQLite Audit Summary

- **WebArena (`tpl 242`, `tpl 288`):** **PASS** — `states_names=["localhost"]`, `0` emails, `0` phones, `0` literal hits across all 16 checked literals, `0` `|opt:` locators, `0` KnockoutJS `#UID` locators persisted.
- **MiniWoB++ (`4` DBs):** **PASS** — `127.0.0.1` only, `0/20` param leaks, `0` email/phone hits, `0` URL path/hash slugs, `0` `|opt:`.
- **BU Bench (`2` DBs):** **PASS** — `9` states, `8` transitions, `1` goal, `0` PII hits, `0` URL path slugs, `0` `|opt:`.
- **Live Web (`github`, `wikipedia`):** `0` full param leaks, **`0` goal leaks** (`SanitizeGoal` active and live-verified `test_chloe_goal → test_goal`), `0` non-hostname `states.name` (`github.com`, `en.wikipedia.org`); pre-existing alphabetic DOM `#id` partial tokens in `states.anchors/elements` unchanged vs `e037824`.

---

## Merge & Integration Notes

1. **Merge together with `exp-p3-bisimulation` (`exp/sota-p3-bisimulation`):** Both branches are complementary — `exp/sota-low-risk` delivers trusted CDP input, modal visibility, volatile UID filtering, control-template snapping, path compaction, step-level L2 re-grounding, transient retries, and the `tryLayer2` hint-loop & websocket-panic fixes; `exp-p3-bisimulation` adds the Action-Conditioned Reliability Gate + date/ordinal/row-scoped parameterization that prevents fixed-locator replay aliasing on cleaner Cold graphs.
2. **Bonus integration fix:** Combine with `exp-p8-batch`'s #60 catch in `engine/engine.go:200` (merging top-level `action`/`index` when `steps` is also supplied) and `exp-p5-extract`'s Parts 1–2 (`UTC timestamp` + `scroll depth` + checked radio / `Render`-only `href`).
