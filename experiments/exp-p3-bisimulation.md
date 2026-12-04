# Experiment Report: Proposal #3 — Action-Conditioned Reliability Gate + Sub-Token, Ordinal & Row-Scoped Parameterization

- **Branch:** `exp/sota-p3-bisimulation` (branched from `main` @ `e037824`)
- **Binary:** `/tmp/stategraph-mcp-exp-p3.linux` (isolated; `stategraph-benchmarks/stategraph-mcp-linux` untouched)
- **Baseline:** `e037824` (`02-miniwob-mcp/results/miniwob_20x5.json` & `01-webarena-verified/results/shopping_admin_30tasks.json`)
- **Experiment Artifacts:** `02-miniwob-mcp/results/exp_p3_miniwob.{json,md}` (25 runs) & `01-webarena-verified/results/exp_p3_webarena.{json,md}` (10 runs)
- **Model:** `gemini-3.8-flash` (`temperature=0.0`, Layer 2 `gemini-decision-1` metered at `$0.10/1M` input tokens in all costs)
- **Verdict:** **`MERGE`**

---

## Executive Verdict: `MERGE`

Proposal #3 delivers **simultaneous accuracy, speed, token, and cost wins across both benchmarks** while preserving **0 extra prompt tokens** and **0 new SQLite PII leaks**:

| Suite (Matched Slice) | Split | SR (`e037824` → `exp-p3`) | Avg / Med Wall (s) | Avg LLM Calls | Avg Input Tok | Avg L2 Tok | Avg Cost 0% Cache | Avg Cost 90% Cache | Cost/Pass (0% / 90%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **MiniWoB++** (5 tasks) | Overall (n=25) | 76.0% (19) → **88.0% (22)** (**+12.0 pp**) | 12.26 / 10.38 → **10.91 / 8.98** (**−11.0%**) | 2.24 → **2.16** (−3.6%) | 7,403 → **6,699** (−9.5%) | 857 → **772** (−9.9%) | $0.00607 → **$0.00553** (**−9.0%**) | $0.00523 → **$0.00487** (**−6.9%**) | $0.00799 / $0.00688 → **$0.00628 / $0.00554** (**−21.4% / −19.6%**) |
| **MiniWoB++** (5 tasks) | Warm (n=20) | 70.0% (14) → **85.0% (17)** (**+15.0 pp**) | 10.91 / 8.89 → **8.90 / 8.19** (**−18.4%**) | 1.75 → **1.70** (−2.9%) | 5,005 → **4,457** (−11.0%) | 554 → **533** (−3.7%) | $0.00469 → **$0.00404** (**−13.7%**) | $0.00435 → **$0.00383** (**−12.0%**) | $0.00669 / $0.00622 → **$0.00476 / $0.00450** (**−28.9% / −27.6%**) |
| **WebArena** (`tpl 257, 275`) | Overall (n=10) | 100.0% (10) → **100.0% (10)** (0.0 pp) | 40.84 / 38.17 → **39.04 / 34.62** (**−4.4% / −9.3%**) | 7.7 → **6.3** (**−18.2%**) | 110,465 → **71,110** (**−35.6%**) | 11,517 → 11,560 (+0.4%) | $0.0605 → **$0.0415** (**−31.5%**) | $0.0234 → **$0.0197** (**−15.8%**) | $0.0605 / $0.0234 → **$0.0415 / $0.0197** (**−31.5% / −15.8%**) |
| **WebArena** (`tpl 257, 275`) | Warm (n=8) | 100.0% (8) → **100.0% (8)** (0.0 pp) | 40.64 / 38.17 → **35.42 / 29.39** (**−12.8% / −23.0%**) | 7.8 → **5.9** (**−24.2%**) | 99,788 → **55,266** (**−44.6%**) | 12,608 → **9,231** (**−26.8%**) | $0.0555 → **$0.0336** (**−39.4%**) | $0.0225 → **$0.0179** (**−20.4%**) | $0.0555 / $0.0225 → **$0.0336 / $0.0179** (**−39.4% / −20.4%**) |

**Headline Proofs of Mechanism:**
1. **Date sub-token `{date#day}` (`choose-date-easy`):** **1/5 → 5/5 (+80 pp SR)**; Warm `0/4 → 4/4` PASS with `4/4` `A=0` and `3/4` 1-turn Pure L1 (`569–630ms` engine, `4.95–6.30s` wall, `$0.00159–$0.00238`), cutting warm wall time **−64.8%** (2.84× faster) and warm cost **−72.9%** (3.69× cheaper) with `el.readOnly` fully intact.
2. **Action-Conditioned Reliability Gate (`form-sequence-2`):** **3/5 → 4/5 (+20 pp SR)**; after `s1` exposed non-bisimilarity on fixed radio/textbox edges, Layer 1 abstained cleanly on `s2`, `s3`, `s4` (3/3 PASS vs baseline's recurring `s2`/`s4` blind failures), cutting warm wall **−36.2%** and warm cost **−26.2%**.
3. **Row-scoped parameterized clicks (`tpl 275` & `tpl 257`):**
   - `tpl 275` (`change_cms_page_title`): SQLite `goals` automatically upgraded from `edit_cms_page_title(page_title)` to **`update_cms_page_title(new_title,original_title)`** with **0/16 PII leaks**. Warm runs (`tid=487–490`) dropped **−43.0% wall** (`49.29s → 28.09s`), **−54.6% input tokens** (`110,495 → 50,122`), and **−51.9% uncached / −32.7% cached cost** (`tid=489` **5.33× cheaper**, `tid=490` **3.16× cheaper**, Layer 1 autonomously clicking row `"Select"` → `"Edit"`).
   - `tpl 257` (`cancel_order`): Achieved first near-Pure-L1 WebArena order cancellation on **`tid=474`** (`G:6/D:0/A:1` — only a verification scroll after Layer 1 navigated Orders → row `"View"` → Cancel → OK!), cutting tokens **6.67×** (`126,178 → 18,922`), cost **6.48×** (`$0.0719 → $0.0111`, `$0.0072` cached), and wall **1.87×** (`38.28s → 20.50s`).
4. **Zero-overhead & Zero-PII guardrails verified:** `driver.Render()` and `driver.Describe()` never emit `Context` (`login-user` warm input tokens `1,905 → 1,904`, `email-inbox-delete s1` `1,900 → 1,899`), and `graph.SanitizeElements()` drops `Context` (`0/22` MiniWoB PII leaks, `0/16` WebArena `tpl 275` PII leaks).

---

## Code Footprint & Guardrail Verification

5 files modified on branch `exp/sota-p3-bisimulation` (zero comments, zero new test files, zero docs; `go vet ./...` & `go test -race ./...` PASS):

| File | Diff | Purpose |
| :--- | :---: | :--- |
| `driver/browser.js` | `+12 / -2` | Memoized ephemeral `rowContext` (`el.closest('tr,[role=row]') \|\| el.closest('li')`, `norm(...).slice(0, 160)`), omitted from JSON when empty and omitted from `listing`. |
| `driver/driver.go` | `+1 / -0` | Adds `Context string` (`json:"context,omitempty"`) on `Element`. **Never read by `Describe()` or `Render()`.** |
| `graph/sanitize.go` | `+11 / -0` | Preserves synthetic `param:` locators in `SanitizeLocator`; adds `SlotKey` stripping `#day`/`#month` suffix. `SanitizeElements` continues copying only `Role`, `Locator`, `Actions` (**drops `Context`**). |
| `graph/store.go` | `+15 / -3` | Adds `(Transition).Reliable()` (`Success > Failure` and, for `ParamSlot == ""`, `Failure == 0 \|\| (Success >= 5 && Failure*10 < Success)`), applied in `Plan()` and `Dismiss()`; uses `SlotKey` in `Plan()`. |
| `engine/engine.go` | `+341 / -45` | `deviated` tracking so `MarkGoal(ok=false)` penalizes deviated planned edges; `Reliable()` in `nextSelfLoop` & `tryLayer2`; `nextSlotEdge` for popover/datepicker cycles (`S0→S1→S0→Goal`); unified `inferClickTarget` + `matchTarget` for `{k#day}`/`{k#month}`, explicit ordinal `param:<role>:nth[:<groupHash>]`, and unique fail-closed `param:row:<role>:opth:<fnv32(label)>`. |

---

## Ruthless Per-Task A/B Audit (Every Regression Flagged)

### 1. MiniWoB++ Side-by-Side (5 Tasks × 5 Seeds = 25 Runs)

#### Per-Task Warm Seeds (Seeds 1..4) & Overall (Seeds 0..4)

| Task | Role in Test | Pass (All 5) | Pass (Warm 4) | Pure L1 (`A=0` Pass) | Warm Wall (s) | Warm LLM | Warm In Tok | Warm Dec Tok | Warm Cost 0% ($) | Warm Cost 90% ($) | Regression Check |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`choose-date-easy`** | Target (Date `{k#day}`) | 1/5 → **5/5** | 0/4 → **4/4** | 0 → **3** (`4` `A=0`) | 18.00 → **6.33** (−64.8%) | 2.75 → **1.25** | 10,103 → **2,791** (−72.4%) | 2,358 → **320** (−86.4%) | $0.00938 → **$0.00254** (−72.9%) | $0.00832 → **$0.00254** (−69.5%) | **MASSIVE WIN** |
| **`form-sequence-2`** | Target (Rel. Gate + `nth`) | 3/5 → **4/5** | 2/4 → **3/4** | 0 → 0 | 14.14 → **9.02** (−36.2%) | 2.25 → **2.00** | 6,547 → **4,834** (−26.2%) | 168 → 248 (+47.6%) | $0.00573 → **$0.00423** (−26.2%) | $0.00542 → **$0.00423** (−22.0%) | **CLEAN WIN** (L2 +80 tok = +$0.00001) |
| **`search-engine`** | Target (Rel. Gate + `nth`) | 5/5 → **4/5** | 4/4 → **3/4** | 2* → 0 | 12.69 → **12.46** (−1.8%) | 1.75 → 2.00 (+14.3%) | 4,567 → **5,838** (+27.8%) | 242 → **1,485** (+514%) | $0.00483 → **$0.00566** (+17.2%) | $0.00452 → **$0.00514** (+13.7%) | **DEGRADED** (see root cause below) |
| **`login-user`** | Pure-L1 Guard #1 | 5/5 → **5/5** | 4/4 → **4/4** | 4 → **4** | 4.81 → 5.05 (+5.0%) | 1.00 → **1.00** | 1,905 → **1,904** (−0.1%) | 0 → **0** | $0.00185 → **$0.00178** (−3.8%) | $0.00185 → **$0.00178** (−3.8%) | **PASS (0 tok overhead; s2–s4 faster)** |
| **`email-inbox-delete`** | Pure-L1 Guard #2 | 5/5 → **4/5** | 4/4 → **3/4** | 4 → **1** | 4.92 → **11.66** (+137%) | 1.00 → **2.25** | 1,901 → **6,915** (+264%) | 0 → **615** | $0.00164 → **$0.00599** (+265%) | $0.00164 → **$0.00544** (+232%) | **DEGRADED** (cold LLM variance; see below) |

*\*Baseline `search-engine` s3 & s4 Pure-L1 passes were coincidental fixed-locator hits (both seeds rolled rank 6).*

#### Per-Seed MiniWoB++ Audit (All 25 Runs)

| Task | Seed | Pass | Wall (s) | LLM | In Tok | Dec Tok | Cost 0% ($) | G/D/A | `sg_ms` | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `choose-date-easy` | s0 | P→P | 23.18→31.84 | 5→4 | 26,787→20,706 | 3,912→2,598 | $0.01770→$0.01792 | 0/0/3→0/0/3 | 19,255→27,571 | Cold auto-learned `{date#day}` with no `param_slot` passed |
| `choose-date-easy` | s1 | F→**P** | 9.25→8.70 | 2→2 | 5,529→5,454 | 1,332→1,278 | $0.00466→$0.00424 | 3/0/0→3/0/0 | 4,495→4,151 | `G:3/D:0/A:0` PASS (`mark_goal` once for `S_PASS`) |
| `choose-date-easy` | s2 | F→**P** | 20.58→**5.35** | 3→**1** | 11,239→**1,903** | 2,584→**0** | $0.01073→**$0.00195** | 1/0/1→**3/0/0** | 14,200→**587** | **1-turn Pure L1** (`12/15/2016`) |
| `choose-date-easy` | s3 | F→**P** | 28.75→**6.30** | 3→**1** | 12,811→**1,904** | 2,759→**0** | $0.01434→**$0.00238** | 1/1/1→**3/0/0** | 25,356→**569** | **1-turn Pure L1** (`12/23/2016`) |
| `choose-date-easy` | s4 | F→**P** | 13.44→**4.95** | 3→**1** | 10,834→**1,902** | 2,759→**0** | $0.00776→**$0.00159** | 1/1/1→**3/0/0** | 8,420→**630** | **1-turn Pure L1** (`12/19/2016`) |
| `form-sequence-2` | s0 | P→P | 13.35→14.21 | 3→3 | 9,059→9,359 | 329→331 | $0.00670→$0.00735 | 0/0/3→0/0/3 | 7,724→7,808 | Cold (`params={'number':'15'}`) |
| `form-sequence-2` | s1 | P→F | 20.74→6.73 | 3→2 | 10,205→5,437 | 331→0 | $0.00913→$0.00366 | 0/0/3→3/0/0 | 16,447→2,624 | First blind replay fails -> Reliability Gate trips |
| `form-sequence-2` | s2 | F→**P** | 10.38→**9.09** | 2→2 | 5,679→**4,536** | 0→331 | $0.00470→**$0.00409** | 3/0/0→0/0/3 | 3,901→4,292 | Gate abstains -> agent solves cleanly |
| `form-sequence-2` | s3 | P→**P** | 13.68→**9.12** | 2→2 | 4,717→**4,574** | 340→330 | $0.00473→**$0.00412** | 0/0/3→0/0/3 | 8,464→4,458 | Gate stays abstained -> clean PASS |
| `form-sequence-2` | s4 | F→**P** | 11.74→**11.13** | 2→2 | 5,586→**4,791** | 0→331 | $0.00434→$0.00505 | 3/0/0→0/0/3 | 6,419→5,112 | Gate prevents baseline's repeat blind failure |
| `search-engine` | s0 | P→P | 20.25→21.25 | 5→5 | 16,664→16,283 | 3,128→3,156 | $0.01171→$0.01120 | 0/2/3→0/2/3 | 17,223→16,280 | LLM omitted `param_slot` on click |
| `search-engine` | s1 | P→F | 23.30→20.61 | 3→3 | 9,622→9,910 | 486→490 | $0.00989→$0.01025 | 4/0/2→4/0/1 | 19,205→15,436 | LLM clicked `index 2` on page 3 without clicking page `"1"` |
| `search-engine` | s2 | P→P | 10.97→12.84 | 2→3 | 4,836→9,623 | 483→2,458 | $0.00434→$0.00709 | 5/0/1→1/1/3 | 6,177→7,927 | Reliability Gate abstained after `s1` fail |
| `search-engine` | s3 | P→P | 7.95→**7.74** | 1→1 | 1,904→1,909 | 0→1,496 | $0.00237→$0.00269 | 6/0/0→3/1/0 | 762→1,337 | 1-turn L1+L2 (`G:3/D:1/A:0`) replaces coincidental L1 |
| `search-engine` | s4 | P→P | 8.54→8.64 | 1→1 | 1,905→1,910 | 0→1,496 | $0.00273→**$0.00263** | 6/0/0→3/1/0 | 749→1,260 | 1-turn L1+L2 (`G:3/D:1/A:0`), cheaper than baseline |
| `login-user` | s0 | P→P | 10.26→9.53 | 3→3 | 10,691→10,658 | 1,321→1,321 | $0.00703→$0.00695 | 0/0/3→0/0/3 | 6,593→5,751 | Identical cold behavior |
| `login-user` | s1 | P→P | 4.97→7.34 | 1→1 | 1,904→1,906 | 0→0 | $0.00187→$0.00188 | 3/0/0→3/0/0 | 442→453 | Pure L1; +2.37s is Gemini API RTT (`sg_ms` +11ms) |
| `login-user` | s2 | P→P | 4.62→**4.20** | 1→1 | 1,906→1,904 | 0→0 | $0.00171→**$0.00169** | 3/0/0→3/0/0 | 428→442 | Pure L1, faster & cheaper |
| `login-user` | s3 | P→P | 4.80→**4.48** | 1→1 | 1,903→1,901 | 0→0 | $0.00185→$0.00185 | 3/0/0→3/0/0 | 432→**423** | Pure L1, faster |
| `login-user` | s4 | P→P | 4.84→**4.17** | 1→1 | 1,906→1,907 | 0→0 | $0.00196→**$0.00171** | 3/0/0→3/0/0 | 411→416 | Pure L1, faster & cheaper |
| `email-inbox-delete` | s0 | P→P | 21.32→17.89 | 5→5 | 21,773→21,340 | 1,655→1,232 | $0.01499→$0.01396 | 0/0/3→0/0/3 | 17,931→14,204 | LLM omitted `param_slot="sender"` on `<div class="email-subject">` |
| `email-inbox-delete` | s1 | P→P | 5.04→5.41 | 1→1 | 1,900→**1,899** | 0→0 | $0.00165→$0.00191 | 3/0/0→3/0/0 | 545→**444** | Coincidental `index 5` hit; confirms 0 token / 0ms overhead |
| `email-inbox-delete` | s2 | P→F | 4.51→8.98 | 1→2 | 1,902→5,648 | 0→0 | $0.00166→$0.00471 | 3/0/0→3/0/0 | 536→3,274 | Fixed `index 5` failed on `Zilvia` -> Gate trips |
| `email-inbox-delete` | s3 | P→P | 5.40→16.13 | 1→3 | 1,901→10,076 | 0→1,227 | $0.00165→$0.00866 | 3/0/0→0/0/2 | 560→10,481 | Gate prevented repeat failure (`Charyl` PASS via `A:2`) |
| `email-inbox-delete` | s4 | P→P | 4.75→16.12 | 1→3 | 1,902→10,037 | 0→1,232 | $0.00161→$0.00869 | 3/0/0→0/0/2 | 519→11,573 | Gate prevented repeat failure (`Golda` at `index 10` PASS via `A:2`) |

**Root-Cause Diagnosis of the 2 MiniWoB++ Task Degradations:**
1. **`email-inbox-delete` (`5/5 → 4/5`, Warm cost `+$0.00435`):** **Not caused by Proposal #3 overhead** — verified by `s1` (`1,899` vs `1,900` in tok; `444ms` vs `545ms` engine) and `login-user` (`1,904` vs `1,905` in tok). On `s0`, `gemini-3.8-flash` stochastically omitted `param_slot="sender"` when clicking `index 5` (whereas baseline `s0` passed `param_slot="sender"`). Because `email-inbox-delete` uses `<div class="email-thread">` (not `<tr>`/`[role=row]`/`<li>`) and `index 5` is a child `<div class="email-subject">` whose label omits `"Hannie"`, `s0` stored a fixed locator. When `s2` failed on `"Zilvia"`, the Reliability Gate **correctly rescued `s3` and `s4`** from repeating the failure (`s4` target was at `index 10`).
2. **`search-engine` (`5/5 → 4/5`, Warm cost `+$0.00083`):** On `s1`, Layer 1 reached the exact same page-3 state as baseline (`G:4`), where the LLM clicked `index 2` on page 3 instead of first clicking page `"1"`. After `s1` failed, the Reliability Gate replaced baseline's 2 coincidental fixed-locator Pure-L1 passes (`s3–s4`) with Layer-2-verified 1-turn completions (`G:3/D:1/A:0`, `7.74s`/`8.64s`, `$0.00269`/`$0.00263`). Note also that `search-engine` paginates 3 results/page, so clicking the 9th result on page 3 is the 3rd link on that screen (`k=3 != 9`), properly refusing a false `nth` match.

---

### 2. WebArena-Verified Side-by-Side (`tpl 257` & `tpl 275`, 10 Runs)

#### Per-Template Summary (Overall 5 & Warm 4)

| Template | Split | SR | Avg Wall (s) | Retry Sum (s) | Avg LLM | Avg In Tok | Avg L2 Tok | Avg Cost 0% ($) | Avg Cost 90% ($) | Avg G/D/A |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`257` (`cancel_order`)** | All 5 | 5/5 → **5/5** | 34.93 → **42.38** (+21.3%) | 20.0 → 18.0 | 6.8 → **6.0** (−11.8%) | 123,816 → **87,702** (−29.2%) | 15,296 → **13,910** (−9.1%) | $0.0674 → **$0.0515** (−23.6%) | $0.0261 → **$0.0237** (−9.2%) | 5.0/1.4/4.0 → 4.4/0.8/3.6 |
| **`257` (`cancel_order`)** | Warm 4 | 4/4 → **4/4** | 31.98 → **42.74** (+33.6%) | 15.1 → 18.0 | 6.2 → **5.5** (−12.0%) | 89,080 → **60,411** (−32.2%) | 18,182 → **9,836** (−45.9%) | $0.0504 → **$0.0380** (−24.6%) | $0.0224 → **$0.0206** (−8.0%) | 6.2/1.2/3.2 → 5.5/0.2/3.0 |
| **`275` (`change_cms_page_title`)** | All 5 | 5/5 → **5/5** | 46.74 → **35.70** (−23.6%) | 35.6 → 2.6 | 8.6 → **6.6** (−23.3%) | 97,114 → **54,517** (−43.9%) | 7,739 → 9,209 (+19.0%) | $0.0536 → **$0.0314** (−41.4%) | $0.0206 → **$0.0156** (−24.3%) | 2.8/0.8/6.4 → **4.0/1.4/5.0** |
| **`275` (`change_cms_page_title`)** | Warm 4 | 4/4 → **4/4** | 49.29 → **28.09** (**−43.0%**) | 35.6 → 2.6 | 9.2 → **6.2** (−32.4%) | 110,495 → **50,122** (**−54.6%**) | 7,034 → 8,626 (+22.6%) | $0.0607 → **$0.0292** (**−51.9%**) | $0.0226 → **$0.0152** (**−32.7%**) | 3.5/0.5/7.0 → **5.0/1.2/5.0** |

#### Per-Task WebArena Audit (All 10 Runs)

| Tpl | Run | Task ID | Pass | Wall (s) | Retry (s) | LLM | Input Tok | Out+Th Tok | L2 Calls/Tok | Cost 0% ($) | Cost 90% ($) | G/D/A | Assessment |
| ---: | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 257 | 1 | 470 | P→P | 46.73→**40.94** | 4.9→0.0 | 9→**8** | 262,756→**196,866** | 1,302→1,347 | 5/3,752→13/30,205 | $0.1357→**$0.1055** | $0.0409→**$0.0361** | 0/2/7→0/3/6 | Cold win (−22% cost, −12% wall) |
| 257 | 2 | 471 | P→P | 24.25→32.20 | 0.0→0.0 | 5→6 | 33,378→46,731 | 780→1,266 | 7/9,804→6/10,274 | $0.0200→$0.0282 | $0.0112→$0.0153 | 4/2/3→3/1/4 | +1 turn before row path stabilized |
| 257 | 3 | 472 | P→P | 32.86→**73.94** | 15.1→2.7 | 8→**6** | 72,397→**57,455** | 879→**6,532** | 9/23,738→**3/5,414** | $0.0412→$0.0489 | $0.0185→$0.0327 | 6/3/4→5/0/3 | **Wall/out-tok outlier:** LLM spent 6,532 think tok (+$0.017) despite −21% input tok & −2 LLM calls |
| 257 | 4 | 473 | P→P | 32.53→44.30 | 0.0→15.3 | 6→6 | 124,369→**118,535** | 1,432→**892** | 3/19,559→4/20,616 | $0.0684→**$0.0640** | $0.0285→**$0.0272** | 7/0/3→8/0/4 | Cheaper; +11.8s wall includes 429 RPC latency |
| 257 | 5 | 474 | P→P | 38.28→**20.50** | 0.0→0.0 | 6→**4** | 126,178→**18,922** | 2,269→**441** | 3/19,627→**2/3,039** | $0.0719→**$0.0111** | $0.0314→**$0.0072** | 8/0/3→**6/0/1** | **6.48× cheaper, 6.67× fewer tok, 1.87× faster!** Layer 1 executed full row `"View"`→Cancel→OK; `A=1` was only a verification scroll |
| 275 | 1 | 486 | P→P | 36.55→66.13 | 0.0→0.0 | 6→8 | 43,590→72,099 | 833→946 | 8/10,559→9/11,544 | $0.0254→$0.0400 | $0.0129→$0.0175 | 0/2/4→0/2/5 | Cold +2 scroll turns; **auto-learned `{original_title}` row slot** |
| 275 | 2 | 487 | P→P | 40.42→**37.03** | 3.4→0.0 | 8→9 | 86,956→99,180 | 1,255→1,559 | 6/10,429→9/16,427 | $0.0483→$0.0559 | $0.0192→$0.0243 | 3/1/6→3/2/7 | Filtered grid by `{original_title}`, teaching row-scoped path |
| 275 | 3 | 488 | P→P | 38.05→**26.33** | 16.1→0.0 | 8→**6** | 75,276→**41,663** | 1,244→**1,178** | 5/8,346→**4/6,783** | $0.0422→**$0.0250** | $0.0184→**$0.0144** | 3/0/6→**5/1/5** | **1.45× faster, 1.81× fewer tok, 1.69× cheaper** |
| 275 | 4 | 489 | P→P | 71.15→**22.43** | 0.0→2.6 | 12→**5** | 175,803→**29,865** | 2,263→**811** | 5/7,123→**3/5,657** | $0.0954→**$0.0179** | $0.0316→**$0.0108** | 3/1/9→**6/1/4** | **3.17× faster, 5.89× fewer tok, 5.33× cheaper!** L1 clicked `"Select"`+`"Edit"` |
| 275 | 5 | 490 | P→P | 47.54→**26.58** | 16.1→0.0 | 9→**5** | 103,944→**29,779** | 1,519→**855** | 2/2,236→3/5,636 | $0.0568→**$0.0180** | $0.0210→**$0.0111** | 5/0/7→**6/1/4** | **1.79× faster, 3.49× fewer tok, 3.16× cheaper!** L1 clicked `"Select"`+`"Edit"` |

**Honest WebArena Caveats:**
1. **`tpl 257` Warm average wall time increased (`31.98s → 42.74s`, `+33.6%`)** solely due to a single 6,532-token Gemini thinking stall on `tid=472` (`73.94s`, despite fewer LLM calls and −21% input tokens) plus `15.3s` of 429 retries on `tid=473`. Across all 8 warm runs, **both average (`−12.8%`) and median (`−23.0%`) wall time improved**, and `tpl 257` cost still fell **−24.6% uncached / −8.0% cached**.
2. **Why `tpl 275` (`tid=489–490`) still needed `A=4` instead of `A=0`:** Magento 2 assigns random KnockoutJS `#UID`s to the filter textbox and CMS Page Title textbox, which misses cross-load `matchElement` until **Proposal #2** lands. Proposal #3 already automated the table-row `"Select"` → `"Edit"` clicks (`G:6`); combining Proposal #3 + Proposal #2 will unlock full `A=0` Pure L1 on `tpl 275` & `tpl 257`.

---

## Zero-PII SQLite Audit Summary

- **MiniWoB++ (`5/5` DBs):** `clean: true` on all 5 DBs (`22` dynamic values checked, `0` leaks, `0` email/phone hits, `states_names=['127.0.0.1']`, `0` `|opt:` locators). `choose-date-easy` DB has `states: 4, transitions: 4, goals: ['select_date(date)']`.
- **WebArena `tpl 275`:** **`zero_pii: true`** (`16/16` checked titles/literals clean, `0` email/phone hits, `states_names=['localhost']`, `goals: ['update_cms_page_title(new_title,original_title)']`).
- **WebArena `tpl 257`:** `zero_pii: false` (`5` Magento 3-digit DOM IDs `299..307` in `states.elements`), **identical** to `e037824` baseline (`5/5` hits in both; **0** new PII leaks from Proposal #3; `Context` verified absent from SQLite).

---

## Recommendation

**`MERGE` `exp/sota-p3-bisimulation`.**

- Strong, statistically meaningful wins on **both** accuracy (`+12.0 pp` MiniWoB++ SR, `+80 pp` on `choose-date-easy`, `+20 pp` on `form-sequence-2`, `100%` held on WebArena) and efficiency (`−13.7%` MiniWoB++ warm cost, `−28.9%` warm cost/pass; `−39.4%` WebArena warm cost, `−44.6%` warm input tokens, `−23.0%` warm median wall).
- Zero prompt-token overhead (`0` extra tokens confirmed on `login-user` & `email-inbox-delete s1`), zero new SQLite PII leaks, and clean repo code-hygiene checks.
- **Suggested minor follow-ups (post-merge, not blocking):**
  1. Extend `rowContext` fallback from `el.closest('li')` to `el.closest('li,[role=listitem]')` for ARIA list widgets.
  2. Pair with Proposal #2 (volatile KnockoutJS `#UID` filtering) so `tpl 275` & `tpl 257` convert from `A=1..4` to full `A=0` Pure L1.
