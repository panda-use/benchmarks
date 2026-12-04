# Experiment Report: Visual UI Parsing (`Screenshot → Discrete Buttons`, `exp/visual-ui-parse`)

- **Branch / Commit:** `exp/visual-ui-parse` @ `77e61e5` (branched from `main` @ `1da71a9`, NOT merged to `main`)
- **Diff Size:** `+304 / -33` (**`+271` net LoC**, zero new Go dependencies) across 8 files: `driver/driver.go` (`+1`), `driver/browser.js` (`+10`), `driver/chrome.go` (`+19`), `external/decider.go` (`+6`), `external/google.go` (`+121/-15`), `graph/sanitize.go` (`+19/-1`), `graph/store.go` (`+28`), `engine/engine.go` (`+133/-17`)
- **Code Hygiene:** `node --check driver/browser.js` PASS · `go vet ./...` PASS · `go test -race ./...` PASS · **0 comments**, **0 docs**, **0 new test files** in `stategraph-mcp`
- **Isolation:** Built strictly to `/tmp/stategraph-mcp-exp-visual-mac` and `/tmp/stategraph-mcp-exp-visual.linux`; baseline built from `main@1da71a9` to `/tmp/test_visual_parse/stategraph-mcp-base-mac`; harness & DBs confined to `/tmp/test_visual_parse/`. Official `stategraph-mcp-linux` and official benchmark JSON/MD files untouched.
- **Vision Model:** `gemini-3.5-flash-lite` (default, configurable via `STATEGRAPH_VISION_MODEL`, kill switch `STATEGRAPH_VISION_MODEL=none`), `temperature=0.0`, `ResponseMIMEType: "application/json"` with strict `ResponseSchema` (`thinking=0`). *API note: `gemini-2.5-flash-lite` and `gemini-2.5-flash` return HTTP `404` ("no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite").*

---

## Executive Verdict: **`REVISE`** *(Merge-Ready after 1-Line Guard Tightening)*

Visual UI Parsing is a **clean 0% → 100% capability unlock** for canvas-rendered and non-semantic div-soup/SVG UIs where structural DOM/AX extraction is blind, with **0ms / $0 overhead** on standard DOM pages (`≥ 10` elements) and **strictly Zero-PII SQLite** (`0` OCR labels, `0` user text, `0` PNG bytes across all audited DBs):

- **Pure `<canvas>` Toolbar App (Scenario 1):** Baseline `main@1da71a9` scored **`0/4` (0%)** warm replay (it never captured `DHash` in `observeSession`, collapsing all 4 views into 1 empty state). `exp/visual-ui-parse` achieved **`4/4` (100%) pure Layer 1 warm replay (`G=3, D=0, A=0`)** across **3 drastically different center artworks** (`ocean`, `matrix`, `abstract`; `DHash` similarity `0.6367–0.8203`) AND **0-VLM `DHash` cache hit** on identical artwork (`sunset`: `0` VLM calls, `0` tokens, `505.8ms` wall / `335ms` engine). On Cold, it even unlocked **zero-shot Layer 2 (`gemini-decision-1`)** autonomous clicking on a pure `<canvas>` (`Filters` clicked with `0` agent steps).
- **Strange Div-Soup / SVG UI (Scenario 2 & 2B):** Baseline scored **`0/2` (0%)** warm replay (`0` DOM elements). `exp/visual-ui-parse` achieved **`2/2` (100%) pure Layer 1 warm replay (`G=2, D=0, A=0`)** across an inverted dark→light theme change (`DHash=0.6719`) plus `0`-VLM cache hit (`637.1ms`) on the same theme, and solved parameterized **visual `type`** (`pt:0.20,0.26` `{query}`) on a `keydown`-only `<div>` textbox (`486ms` warm L1 replay, `"Search Complete: DynamicBob"`, 0 PII).
- **Normal DOM Guard (Scenario 3A, 15 DOM elements):** **0** screenshots captured (`dhash_len=0`), **0** VLM calls, **0** token delta, **`-2.2ms` observe / `+2.0ms` warm** latency delta vs `main@1da71a9`.
- **20×20 Grid Invariance (Scenario 5):** **`6/6` (100%)** artwork pairs hit **`Jaccard = 1.0000` (`12/12` anchors, `0` diffs)**, absorbing `0.32 → 0.33` VLM coordinate jitter into identical `button:ptg:01,06`.

### Why `REVISE` Instead of Immediate `MERGE`

1. **Cold-start tax on tiny 3–4 element normal HTML forms (Scenario 3B):** Because the fast-path guard triggers at `len(screen.Elements) < 5 || screen.Canvas`, a clean 3-element HTML login form (`small_dom.html`, analogous to MiniWoB++ `login-user`, `click-button`, 2FA dialogs) pays **+1 wasted VLM call (`+1,294` tok, `+1.20s` observe / `+0.69s` cold run)** on Cold (which `mergeVisualElements` then discards as 100% overlapping existing DOM bounds; Warm stays `0` calls / `354ms`). **Required 1-line revision before merging to `main`:** tighten `needsVisualParse` to `len(s.Elements) < 2 || s.Canvas` (or `len(s.Elements) == 0 || s.Canvas`) so normal 2–4 element HTML forms pay literal **0ms / $0** even on Cold, while 0-element div-soup/WebGL/SVG pages and hybrid `<canvas>` pages (up to 9 DOM elements) retain full visual parsing.
2. **Diff size (`+271` net LoC vs `~80–130` target):** Above target because live Chrome validation uncovered 4 genuine bugs requiring fixes (`ResponseSchema` constrained JSON decoding, per-keystroke CDP `type` on `pt:` inputs, `HasVisualAnchors` guard in `MatchVisual` to prevent pure-DOM fuzzy-state overrides, and lazy `ensureVisualParsed` on L1 miss). All 4 fixes are clean and load-bearing, but a final MiniWoB++ + WebArena guard pass is recommended after the 1-line `< 2` threshold change before merging to `main`.

---

## Side-by-Side A/B Summary (`main@1da71a9` Baseline vs `exp/visual-ui-parse` @ `77e61e5`)

All runs executed on **real headless Google Chrome (`1280×840`, inner viewport `1280×753`, `STATEGRAPH_FRESH=1`)**, real **Gemini API** (`gemini-decision-1` + `gemini-3.5-flash-lite`), and real **SQLite** via stdio MCP JSON-RPC.

| Scenario | Variant | Cold Elements Exposed | Warm L1 Replay Rate | Warm `G / D / A` | Warm `MatchSim` | Warm VLM Calls / Tok | Warm Engine / Wall (ms) | Zero-PII Audit |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1A. Canvas App — Dynamic Art** (`ocean`, `matrix`, `abstract`, n=3) | `main@1da71a9` | `0` (blind) | **0/3 (0%)** | `0 / 0 / 0` (`need_decision`) | `0.0000` | `0 / 0` | 130ms / 271ms (FAIL) | PASS |
| **1A. Canvas App — Dynamic Art** (`ocean`, `matrix`, `abstract`, n=3) | **`exp/visual-ui-parse`** | **`12–17` (`pt:x,y`)** | **3/3 (100%)** | **`3 / 0 / 0` (`done`)** | **`0.992–0.996`*** | `3 / 5,256` avg | **6,116–6,386ms** steady *(21.9s burst)* | **PASS (0 hits)** |
| **1B. Canvas App — Same Art** (`sunset`, DHash Cache Guard) | `main@1da71a9` | `0` | **0/1 (0%)** | `0 / 0 / 0` (`need_decision`) | `0.0000` | `0 / 0` | 133ms / 257ms (FAIL) | PASS |
| **1B. Canvas App — Same Art** (`sunset`, DHash Cache Guard) | **`exp/visual-ui-parse`** | **`12–17`** | **1/1 (100%)** | **`3 / 0 / 0` (`done`)** | **`1.0000`** | **`0 / 0`** | **335ms / 506ms** | **PASS (0 hits)** |
| **2A. Div-Soup / SVG — Diff Theme** (`globex`, `DHash=0.6719`) | `main@1da71a9` | `0` (blind) | **0/1 (0%)** | `0 / 0 / 0` (`need_decision`) | `0.0000` | `0 / 0` | 147ms / 267ms (FAIL) | PASS |
| **2A. Div-Soup / SVG — Diff Theme** (`globex`, `DHash=0.6719`) | **`exp/visual-ui-parse`** | **`7–8` (`pt:x,y`)** | **1/1 (100%)** | **`2 / 0 / 0` (`done`)** | **`1.0000`** | `3 / 4,236` | 15,030ms / 15,273ms *(burst)* | **PASS (0 hits)** |
| **2A. Div-Soup / SVG — Same Theme** (`acme`, DHash Cache Guard) | `main@1da71a9` | `0` | **0/1 (0%)** | `0 / 0 / 0` (`need_decision`) | `0.0000` | `0 / 0` | 141ms / 252ms (FAIL) | PASS |
| **2A. Div-Soup / SVG — Same Theme** (`acme`, DHash Cache Guard) | **`exp/visual-ui-parse`** | **`7–8`** | **1/1 (100%)** | **`2 / 0 / 0` (`done`)** | **`1.0000`** | **`0 / 0`** | **436ms / 637ms** | **PASS (0 hits)** |
| **2B. Visual `type` Custom Textbox** (`theme=dark→light`, `{query}`) | **`exp/visual-ui-parse`** | **`2` (`textbox`+`button`)** | **1/1 (100%)** | **`2 / 0 / 0` (`done`)** | **`1.0000`** | **`0 / 0`** | **486ms** | **PASS (0 hits)** |
| **3A. Normal DOM Guard** (`15` DOM els, 5× obs + 3× warm) | `main@1da71a9` | `15` | **3/3 (100%)** | `2 / 0 / 0` (`done`) | `1.0000` | `0 / 0` | obs `90.2ms` / warm `272.3ms` | PASS (`dhash=0`) |
| **3A. Normal DOM Guard** (`15` DOM els, 5× obs + 3× warm) | **`exp/visual-ui-parse`** | `15` | **3/3 (100%)** | `2 / 0 / 0` (`done`) | `1.0000` | **`0 / 0`** | obs **`88.0ms`** / warm **`274.3ms`** | **PASS (`dhash=0`)** |
| **3B. Small DOM Stress Test** (`3` DOM els, `small_dom.html`) | `main@1da71a9` | `3` | **1/1 (100%)** | `3 / 0 / 0` (`done`) | `1.0000` | Cold `2` / Warm `0` | obs `86ms` / cold `1,255ms` / warm `360ms` | PASS |
| **3B. Small DOM Stress Test** (`3` DOM els, `small_dom.html`) | **`exp/visual-ui-parse`** | `3` *(0 dupes)* | **1/1 (100%)** | `3 / 0 / 0` (`done`) | `1.0000` | Cold **`3` (+1)** / Warm **`0`** | obs **`1,285ms`** / cold **`1,944ms`** / warm **`354ms`** | **PASS** |

*\*Note on Scenario 1A `MatchSim`: State 1 (`editor`), State 2 (`filters_modal`), and State 3 (`filtered_editor`) all matched at `1.0000` via `20×20` quantized `ptg:` anchors (1 VLM parse each), and terminal State 4 (`export_done`, where the artwork is hidden behind the confirmation modal) hit the `DHash` cache directly at `0.9922–0.9961` with `0` VLM calls.*

---

## Detailed Metrics & Forensic Analysis

### 1. VLM Latency, Token Metering, and Cost Breakdown (`gemini-3.5-flash-lite`)

Direct per-call profiling on real `1280×753` headless Chrome PNGs (`temperature=0.0`, `thinking=0`):

| Screen Type | PNG Size | Detected Controls | Input Tokens | Output Tokens | Thought Tokens | Total Metered (`DecisionInputTokens`) | Steady-State Latency | Burst Latency | Cost/Screen (`$0.10/$0.40` per 1M) | Cost/Screen (`$0.25/$1.50` per 1M) |
| :--- | ---: | :---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: |
| Canvas Editor (`sunset`/`ocean`) | 31–52 KB | 12 | 1,207 | 465 | 0 | 1,640–1,672 | **1,743–2,152ms** | ~7.3s | **$0.00031** | $0.00100 |
| Canvas Filter Modal (`filters_modal`) | 43–66 KB | 17 | ~1,207 | ~675 | 0 | ~1,882 | **1,990–2,339ms** | ~7.4s | **$0.00039** | $0.00131 |
| Div-Soup Console (`acme`/`globex`) | 105–127 KB | 7 | 1,207 | 276 | 0 | 1,483 | **1,588–2,249ms** | ~5.1s | **$0.00023** | $0.00072 |
| Small 3-El Login Form (`small_dom`) | ~18 KB | 3 | ~1,207 | ~87 | 0 | 1,294 | **1,199ms** | — | **$0.00016** | $0.00043 |
| **3-Step Canvas Dynamic Warm Run** | 3 parses + 1 DHash hit | 12→17→14→3 | ~3,621 | ~1,588 | 0 | **5,209** | **6.12–6.39s** | 21.7–22.0s | **$0.00100 / run** | $0.00329 / run |
| **3-Step Canvas Identical Warm Run** | 4 DHash hits | 0 parses | **0** | **0** | **0** | **0** | **0.34–0.58s** | **0.51s** | **$0.00000 / run** | **$0.00000 / run** |
| **Normal DOM Page (`≥ 10` els)** | **0 screenshots** | DOM only | **0** | **0** | **0** | **0** | **0.0ms Δ** | **0.0ms Δ** | **$0.00000** | **$0.00000** |

**Honest Metering Verification:** `external.Google.ParseScreen` records `RecordUsage(ctx, 1, int(cmp.Or(u.TotalTokenCount, u.PromptTokenCount+u.CandidatesTokenCount)))`, so `Result.DecisionCalls` and `Result.DecisionInputTokens` honestly include **both** input and output tokens on every VLM parse in both `Observe` and `Run`/`Act`.

### 2. Why Baseline `DHash` Fails vs `20×20` Grid Quantization Invariance

Measured exact `graph.DHash` + `graph.HammingSim` across the 4 dynamic artworks (`canvas_app.html`) and 2 tenant themes (`divsoup_app.html`) vs `exp/visual-ui-parse`'s `20×20` spatial grid anchor Jaccard (`graph.AnchorLocator` → `ptg:%02d,%02d`):

| Screen Pair | `DHash` HammingSim (Threshold `0.94`) | Baseline `main@1da71a9` Match | `exp/visual-ui-parse` `20×20` Anchor Jaccard | Shared / Union Anchors |
| :--- | :---: | :---: | :---: | :---: |
| `sunset` vs `ocean` | `0.7539` (FAIL) | `0.0000` (FAIL) | **`1.0000`** (PASS) | `12 / 12` |
| `sunset` vs `matrix` | `0.6367` (FAIL) | `0.0000` (FAIL) | **`1.0000`** (PASS) | `12 / 12` |
| `sunset` vs `abstract` | `0.8203` (FAIL) | `0.0000` (FAIL) | **`1.0000`** (PASS) | `12 / 12` |
| `ocean` vs `matrix` | `0.6250` (FAIL) | — | **`1.0000`** (PASS) | `12 / 12` |
| `ocean` vs `abstract` | `0.7695` (FAIL) | — | **`1.0000`** (PASS) | `12 / 12` |
| `matrix` vs `abstract` | `0.6289` (FAIL) | — | **`1.0000`** (PASS) | `12 / 12` |
| `acme` vs `globex` (div-soup) | `0.6719` (FAIL) | `0.0000` (FAIL) | **`1.0000`** (PASS) | `7 / 7` |

- **Concrete Jitter Absorption Observed:** On `abstract`, the VLM shifted `Undo`'s center from `(0.07, 0.32)` to `(0.07, 0.33)`. `AnchorLocator` quantized both to `ptg:01,06`, preserving `1.0000` structural match while keeping exact `pt:0.xx,0.yy` in `SanitizeLocator` so Layer 1 CDP clicks landed dead center (`6–8ms`/click).
- **Hidden Baseline Bug Exposed:** In `main@1da71a9`, `observeSession(ctx, s, false)` never captured a screenshot before calling `PutState`, so even on **identical** screenshots (`sunset` vs `sunset`, `acme` vs `acme`), `states.dhash` was stored as `""` and `main@1da71a9` failed `0/2` even on unchanged pixels!

### 3. Zero-PII SQLite Audit (Scenario 4)

Every generated SQLite database was audited via both full SQL table inspection (`states`, `transitions`, `goals`) and **raw binary file scan** for PNG headers (`\x89PNG`) and 29 injected PII + OCR label canary strings:

| Database | States / Trans / Goals | `dhash` Stored | `\x89PNG` Bytes | PII & OCR Label Hits | Sample Persisted `anchors` / `elements` / `transitions` |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `s1_canvas_exp.db` | `4 / 3 / 1` | 64-hex (4/4) | **0 (`false`)** | **0 / 15 canaries** (`Alice Smith`, `alice@secret.com`, `Bob Jones`, `998877`, `4,250`, `123-45-6789`, `MRN-88123`, `Filters`, `Apply Filter`, `Save & Export`, `Brush`, `Eraser`, `Zoom In`, `Gaussian Blur`, `Export Complete`) | `anchors: ["button:ptg:01,00", ..., "button:ptg:18,00"]` · `elements: [{"role":"button","label":"","locator":"pt:0.42,0.04","actions":["click"],"bounds":{}}]` · `transitions: click pt:0.42,0.04 → 2` |
| `s2_divsoup_exp.db` | `3 / 2 / 1` | 64-hex (3/3) | **0 (`false`)** | **0 / 14 canaries** (`Carol Vance`, `carol@private.org`, `9,120`, `Dave Patel`, `dave@globex.io`, `41,800`, `Overview`, `Reports`, `Billing`, `CSV Export`, `Generate Report`, `Monthly PDF`, `Acme`, `Globex`) | `anchors: ["button:ptg:01,01", ..., "button:ptg:11,14"]` · `transitions: click pt:0.18,0.05 → 2`, `click pt:0.36,0.28 → 3` |
| `s2b_visual_type.db` | `2 / 2 / 1` | 64-hex (2/2) | **0 (`false`)** | **0 / 5 canaries** (`SecretAlice`, `DynamicBob`, `Run Search`, `Search customer`, `New Search`) | `transitions: type pt:0.20,0.26 {query} → 1`, `click pt:0.10,0.36 → 2` |
| `s3_normal_exp.db` | `1 / 2 / 1` | **empty (`0`)** | **0 (`false`)** | **0 / 4 canaries** (`Jane Doe`, `User 0..2`) | Pure DOM CSS anchors (`#submit-btn`, `input[name="customer"]`), zero screenshots taken |

---

## Real-World Bugs Caught & Fixed During Live Validation

Live Chrome + real VLM testing caught **5 real bugs** that static unit tests would have missed:

1. **Pure-DOM Fuzzy Override in `MatchVisual`:** Initially, `MatchVisual` matched any stored state with `DHash ≥ 0.94`, which overrode a 4-element pure-DOM fuzzy match (`sim=0.75`) in `TestStateGraphMCPComponent` (`fuzzyBanner`). Fixed by adding `graph.HasVisualAnchors` so `MatchVisual` only considers states with `< 3` anchors or `:ptg:` anchors.
2. **Malformed JSON from `gemini-3.5-flash-lite` without `ResponseSchema`:** Under `ResponseMIMEType: "application/json"` alone, `gemini-3.5-flash-lite` intermittently returned malformed JSON (`invalid character '{' looking for beginning of object key string`), breaking `S2 Warm(globex)` on State 2. Adding a strict `genai.Schema` (`TypeArray` of `{role (Enum), label, box_2d [int]}`) eliminated parse errors (`0` failures across all subsequent runs).
3. **VLM Role Classification Jitter (`button` ↔ `tab`):** On `S1 Warm(matrix)`, the VLM classified the highlighted `Filters` button as `tab` instead of `button`, dropping Jaccard `1.00 → 0.846` and forcing an extra Layer 2 call (`G=2 D=1`). Canonicalizing non-`textbox` `pt:` anchor roles to `button` in `graph.Anchors()` (while keeping rich semantic roles in ephemeral `Keypoints`) restored `1.0000` Jaccard and `G=3 D=0` on `matrix`.
4. **`Input.insertText` Blindness on Canvas / `keydown`-Only Inputs (`pt:` `type`):** `chromeCDP.dispatchMouse` originally ignored `a.Kind == "type"`, and `typeText`'s `Input.insertText` failed on `keydown`-listening non-DOM inputs (only emitting the last character `"e"` of `"SecretAlice"`). Fixed in `driver/chrome.go` by clicking `(x, y)` and dispatching per-character CDP `keyDown`/`keyUp` for ASCII runes (with `Input.insertText` fallback for non-ASCII).
5. **Empty `Keypoints` After `MatchVisual` Hit on Unlearned Goal / Manual `act`:** When `MatchVisual` bypassed `ParseScreen` for 0-VLM warm caching, falling through to Layer 2/3 or `act(resume=false)` returned empty `Keypoints`. Adding lazy `ensureVisualParsed` runs `ParseScreen` only after Layer 1 misses, keeping warm Layer 1 at **0 VLM calls** while ensuring Layer 2/3 always receive discrete `[N]` keypoints.

---

## Remaining Failure Modes & Pre-Merge Recommendations

1. **Tighten Non-Canvas Guard (`REVISE` blocker):** Change `needsVisualParse` in `engine/engine.go` from `len(s.Elements) < 5 || s.Canvas` to **`len(s.Elements) < 2 || s.Canvas`** (or `len(s.Elements) == 0 || s.Canvas`). As Scenario 3B proved, `< 5` taxes every cold 2–4 element HTML form (MiniWoB++ `login-user`, auth dialogs) by `+1.2s / +1,294 tok` for zero benefit.
2. **20×20 Hard Grid Boundary Sensitivity:** While `6/6` pairs scored `1.0000` in Scenario 5, any control centered near a `0.05` grid edge (e.g., `x ≈ 0.300`) can jitter between adjacent cells (`05` vs `06`). For screens with `≥ 13` visual controls, `ControlJaccard ≥ 0.92` absorbs 1 boundary crossing; for screens with `3–12` controls, 1 crossing drops Jaccard to `0.67–0.85` (fuzzy match → Layer 2 recovery rather than pure Layer 1).
3. **API Latency Under Rapid Sequential Image Bursts:** Steady-state `gemini-3.5-flash-lite` latency is `1.6–2.4s/screen` (`6.1–6.4s` for a 3-step dynamic canvas run), but under rapid sequential multi-run bursts (`run_ab.py` firing ~20 image requests in <2 min), per-call latency rose to `5.1–7.4s/screen` (`15.3–22.4s` per 3-step run) despite `0` HTTP errors. `DHash` warm caching (`0.34–0.64s`, `0` VLM calls) mitigates static screens, and `STATEGRAPH_VISION_MODEL` allows switching to faster endpoints as available.
4. **Viewport / Fold Coupling for `pt:x,y`:** Visual coordinates are normalized to Chrome's inner viewport (`1280×753` under `--window-size=1280,840`). Controls below the fold are invisible until scrolled, and resizing the browser window between Cold and Warm shifts pixel-to-normalized ratios if the app uses fixed-pixel layout instead of responsive CSS.
5. **Next Step Before Merging to `main`:** Apply the 1-line `< 2` guard revision, run a quick MiniWoB++ (`login-user`, `use-autocomplete`, `email-inbox-delete`) + WebArena guard slice to confirm 0 regressions across standard DOM benchmarks, and then merge.
