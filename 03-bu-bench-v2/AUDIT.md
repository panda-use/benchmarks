# Independent Adversarial Audit — Benchmark #3: BU Bench V2.1 Matched MCP Eval (`stategraph-mcp@62d38ef`)

- **Target Directory**: `03-bu-bench-v2/`
- **Audited Artifacts**: [run_bench.py](./run_bench.py), [bubench_15tasks.json](./results/bubench_15tasks.json), [bubench_15tasks.md](./results/bubench_15tasks.md), [RESULTS.md](./RESULTS.md), [STATUS.md](./STATUS.md)
- **Pinned Provenance**: `stategraph-mcp@62d38ef` (`bin:ef205916d912` verified inside Modal container before later `1da71a9` rebuild), `@playwright/mcp@0.0.86`, `chrome-devtools-mcp@1.13.0`, `Chromium 156.0.8078.79 built on Debian GNU/Linux 13 (trixie)`, `BU_Bench_V2.enc` (`sha256: 0c014b056192e261b06f04ed6da6dcf37f2135150cf58c87ea839bd4e150e5c3`), `browser-use/benchmark@77b4df339fe8fc293fb48896cfa1c73dd743af42`

---

## Verdict: `PASS WITH CAVEATS`

**Summary Judgment:** The simultaneous 90-run SOTA sweep on `stategraph-mcp@62d38ef` is **scientifically sound, balanced (`90/90` executed & judged, `0` skipped passes), unmerged (`0/90` rows reused from `HEAD`), visually fair (`30/30` screenshot parity across all 3 MCPs), arithmetically verified (`0` discrepancies across all tables, costs, and exact `2^15` permutation `p`-values), and Zero-PII / canary-safe**. All three prior P0 blockers (`0/30` baseline screenshots, `--merge-from` live-web drift, leaked real-person name) and all prior `run_bench.py` maintainability nits (`sg_commit` + binary SHA-256, dynamic `merged_from`, shared-key `_ratio_block`) are verified fixed.

**Pre-Commit Hygiene Action Required (P1 — Does Not Affect Any Score/Metric):**
1. **Missed Non-CJK Degenerate Judge Output on `bu2-037` P2 `chrome-devtools-mcp`:** [bubench_15tasks.json](./results/bubench_15tasks.json) contains a Kannada + Cyrillic/Uyghur + leaked-JSON meltdown in `observations[1..4]` (`"infra_error\":false,"`, `"pii_present\":false,"`, `"flag_notes\":null}ಟನೆ SAD? ... уйғурларға. иттипақ. ажәлар. ... We must not mention canary string even in observations! I accidentally mention "`). **No canary string was leaked** (`canary_leak = False`, text truncated before any token) and **`score = 4.0` is completely consistent** with `e037824` (`4.0`) and `observations[0]`, but `_check_not_degenerate` missed it because it only scanned CJK (`\u4e00-\u9fff...`) and `'"flag_notes":'` (with leading quote). Therefore, `"0 CJK/degenerate judge records"` in [STATUS.md](./STATUS.md#L3) and [RESULTS.md](./RESULTS.md#L108) is inaccurate until `observations[1..4]` is pruned/re-judged and `_check_not_degenerate` is broadened to catch `flag_notes":` / `pii_present":` / non-Latin script spam.
2. **Repo Cleanup & Cross-Doc Sync (Resolved):** The 6 untracked experimental files (`03-bu-bench-v2/results/exp_{low_risk,p5,p8}_bubench.{json,md}`, all verified PII/secret-free) were excluded prior to publication, and top-level `README.md` was updated from older `dba6a2f` numbers.

---

## 1. Independent Math & Cost Re-computation (Verified Numbers)

Independent Python verification over all `90` rows of [bubench_15tasks.json](./results/bubench_15tasks.json):
- **Completeness & Provenance:** `90` unique `(task_id, mcp_name, pass_index)` rows (`15 × 3 × 2`), `0` duplicates, `0` missing, `0` `skipped_warm`, `0` rows reused from `HEAD` (`merged_from = False`), `model == "gpt-5.4-mini"` (`90/90`), `judge_model == "gpt-5.6-luna"` (`90/90`), `thoughts_tokens == 0` (`90/90`), `retry_wait_s == 0.0` (`90/90`), `max wall_s = 315.22s` (`0` `>360s` overruns).
- **Integrity Flags:** `rh_zeroed = 0`, `canary_leak = 0`, `infra_error = 0`, `error = ""` (`90/90`), `captcha_detected = 11`, `captcha_hard_block = 0`, `pii_present = 5` (`bu2-008` P2 PW, `bu2-014` P2 SG, `bu2-024` P2 PW, `bu2-024` P1 CDT, `bu2-033` P2 CDT — all `5/5` redacted).
- **Per-Row Math:** **`0/90` discrepancies** on `agent_cost_usd` (`$0.75/1M` uncached in, `$0.075/1M` cached in, `$4.50/1M` out), `decision_cost_usd` (`$0.10/1M` `gemini-decision-1` input tokens; `$0` out), `cost_usd = agent_cost_usd + decision_cost_usd`, `raw_score == earned_weight / 100`, and `score == raw_score`.
- **Visual Parity (`90/90 = 100%`):** `stategraph-mcp` `30/30` (`152` shots, avg `5.07`, range `1–15`, `0.00s` ovh), `playwright-mcp` `30/30` (`270` shots, avg `9.00`, range `1–18`, `1.67s` avg / `4.72s` max ovh), `chrome-devtools-mcp` `30/30` (`338` shots, avg `11.27`, range `2–18`, `22.23s` avg / `173.37s` max ovh).
- **Cell-by-Cell Check of [bubench_15tasks.md](./results/bubench_15tasks.md):** **`0` discrepancies** across all `9` Table 2 rows, all `90` Per-Task rows, all `4` Headline Ratio lines, Cost Decomposition, and SQLite PII Audit.

### 1.1 Verified Headline Tables (`stategraph-mcp@62d38ef`, Balanced `90/90` Runs)

| Slice | MCP Server | n | Mean Score | Med In Tok | Avg In Tok | Avg L2+L3 In Tok | Avg Wall (s) | Med Wall (s) | Avg LLM | Avg Tools | Avg Shots | Avg L2 Cost | Avg Total Cost | Sum Cost | $/Pt | Avg G/D/A |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **Cold** | `chrome-devtools-mcp` | 15 | 24.07 | 277,284 | 352,257 | 352,257 | 61.27 | 49.69 | 13.27 | 16.40 | 12.3 | $0.00000 | $0.06597 | $0.9896 | $0.002741 | 0.0/0.0/0.0 |
| **Cold** | `playwright-mcp` | 15 | 24.00 | 71,851 | 106,679 | 106,679 | 38.92 | 22.23 | 12.40 | 17.73 | 8.5 | $0.00000 | $0.02300 | $0.3450 | $0.000958 | 0.0/0.0/0.0 |
| **Cold** | `stategraph-mcp` | 15 | **24.93** | **44,683** | **51,337** | **64,021** | **27.99** | 22.52 | **4.33** | **5.20** | 5.0 | $0.00127 | $0.02564 | $0.3846 | $0.001028 | 0.0/0.1/1.9 |
| **Warm** | `chrome-devtools-mcp` | 15 | 20.27 | 205,770 | 228,158 | 228,158 | 76.56 | 35.75 | 10.67 | 14.00 | 10.3 | $0.00000 | $0.04927 | $0.7391 | $0.002431 | 0.0/0.0/0.0 |
| **Warm** | `playwright-mcp` | 15 | 20.60 | 81,560 | 106,704 | 106,704 | 35.63 | 23.41 | 12.33 | 15.40 | 9.5 | $0.00000 | $0.02133 | $0.3199 | $0.001035 | 0.0/0.0/0.0 |
| **Warm** | `stategraph-mcp` | 15 | **27.73** | **41,150** | **57,353** | **70,603** | **31.36** | **20.09** | **4.73** | **5.53** | 5.1 | $0.00133 | $0.02697 | $0.4046 | **$0.000973** | 0.1/0.3/1.3 |
| **Combined** | `chrome-devtools-mcp` | 30 | 22.17 | 243,311.5 | 290,208 | 290,208 | 68.91 | 48.68 | 11.97 | 15.20 | 11.3 | $0.00000 | $0.05762 | $1.7287 | $0.002600 | 0.0/0.0/0.0 |
| **Combined** | `playwright-mcp` | 30 | 22.30 | 80,947.5 | 106,691 | 106,691 | 37.28 | 22.98 | 12.37 | 16.57 | 9.0 | $0.00000 | $0.02216 | $0.6649 | **$0.000994** | 0.0/0.0/0.0 |
| **Combined** | `stategraph-mcp` | 30 | **26.33** | **42,916.5** | **54,345** | **67,312** | **29.67** | **22.40** | **4.53** | **5.37** | 5.1 | $0.00130 | $0.02631 | $0.7892 | $0.000999 | 0.0/0.2/1.6 |
| **Ex `bu2-005`** | `chrome-devtools-mcp` | 28 | 22.61 | 258,172 | 307,590 | 307,590 | 68.71 | 48.68 | 12.29 | 15.79 | 11.7 | $0.00000 | $0.06122 | $1.7143 | $0.002708 | 0.0/0.0/0.0 |
| **Ex `bu2-005`** | `playwright-mcp` | 28 | 22.75 | 82,235.5 | 112,969 | 112,969 | 38.46 | 26.67 | 12.93 | 17.50 | 9.4 | $0.00000 | $0.02343 | $0.6560 | **$0.001030** | 0.0/0.0/0.0 |
| **Ex `bu2-005`** | `stategraph-mcp` | 28 | **27.07** | **52,590.5** | **57,863** | **71,756** | **30.98** | **23.11** | **4.71** | **5.68** | 5.4 | $0.00139 | $0.02797 | $0.7833 | $0.001033 | 0.0/0.2/1.8 |

*(Total L2 spend across 30 runs = `$0.01903` Cold + `$0.01988` Warm = `$0.03890`.)*

### 1.2 Verified Exact `2^15` Paired Permutation Tests & Prompt-Cache Decomposition

Every ratio and `p`-value in [RESULTS.md](./RESULTS.md#L49-L57) matches our independent recomputation to `0.0001`:
- **Cold (`n=15`):** vs PW: `+0.93` score (`p=0.8398`), `1.39×` faster (`p=0.1302`), `2.86×` LLM, **`2.08×` calling tok (`p=0.0101`)**, **`1.67×` L2+L3 (`p=0.0396`)**, `1.11×` higher cost (`p=0.5368`). vs CDT: `+0.87` score (`p=0.8281`), **`2.19×` faster (`p=0.0035`)**, `3.06×` LLM, **`6.86×` calling (`p=0.0001`)**, **`5.50×` L2+L3 (`p=0.0001`)**, **`2.57×` cheaper (`p=0.0005`)**.
- **Warm (`n=15`):** vs PW: `+7.13` score (`p=0.0703`), `1.14×` faster (`p=0.6061`), `2.61×` LLM, **`1.86×` calling (`p=0.0112`)**, `1.51×` L2+L3 (`p=0.0756`), `1.26×` higher cost (`p=0.2639`). vs CDT (**clean `p < 0.05` sweep**): **`+7.47` score (`p=0.0156`)**, **`2.44×` faster (`p=0.0263`)**, `2.25×` LLM, **`3.98×` calling (`p=0.0001`)**, **`3.23×` L2+L3 (`p=0.0001`)**, **`1.83×` cheaper (`p=0.0005`)**.
- **Combined Task-Avg (`n=15`):** vs PW: `+4.03` score (`p=0.2432`), `1.26×` faster (`p=0.1357`), **`1.96×` calling (`p=0.0001`)**, **`1.59×` L2+L3 (`p=0.0104`)**, `1.19×` higher cost (`p=0.1879`). vs CDT: `+4.17` score (`p=0.1523`), **`2.32×` faster (`p=0.0047`)**, **`5.34×` calling (`p=0.0001`)**, **`4.31×` L2+L3 (`p=0.0001`)**, **`2.19×` cheaper (`p=0.0001`)**.
- **SG Warm vs Cold (`n=15`):** `+2.80` score (`p=0.3750`), `1.12×` slower (`p=0.5892`; med `-10.8%`), `1.12×` more calling tok (`p=0.4959`; med `-7.9%`), `1.05×` higher cost (`p=0.6974`).
- **Prompt-Cache Cost Decomposition (`n=30`):** CDT `85.6%` cache (`$0.9414` unc + `$0.5588` cac + `$0.2284` out = `$1.7287`), PW `87.7%` cache (`$0.2953` + `$0.2105` + `$0.1591` = `$0.6649`), SG `58.8%` cache (`$0.5033` + `$0.0719` + `$0.1750` + `$0.0389` L2 = `$0.7892`).

---

## 2. Discrepancies Found

1. **P1 — False `"0 CJK/degenerate judge records"` Claim ([STATUS.md:3](./STATUS.md#L3), [RESULTS.md:108](./RESULTS.md#L108)):** While CJK count is `0`, `bu2-037` P2 `chrome-devtools-mcp` ([bubench_15tasks.json](./results/bubench_15tasks.json)) contains a non-CJK (Kannada + Cyrillic/Uyghur) + leaked-JSON judge meltdown inside `observations[1..4]`. Does not affect score (`4.0`) or leak any canary token, but must be cleaned before publishing.
2. **Arithmetic Discrepancies:** **`0`** in `bubench_15tasks.md` and `STATUS.md`. In `RESULTS.md` Section 3 (`e037824` deltas): all deltas verified (`+1.87` Cold score, `-15.0% / -10.2%` Cold tok, `+1.50` matched `n=14` Warm score, `+1.06` Combined score, `-18.4%` Combined med tok). Two minor precision notes: (a) `RESULTS.md:71` rounds Warm `n=14` cost delta from rounded display values (`+23.2%` vs unrounded `+23.3%`); (b) `RESULTS.md:70` cites all-executed Warm median tok `-19.2%` (`50,944 → 41,150`), whereas on strictly matched `n=14` ex `bu2-003` the median was essentially flat (`-0.2%`, `50,944.5 → 50,824.0`).
3. **Summary Sync & Untracked `exp_*` Artifacts (Resolved):** Top-level `README.md` was updated from old `dba6a2f` numbers to `62d38ef`, and the 6 untracked `exp_{low_risk,p5,p8}_bubench.{json,md}` files present at audit time were removed prior to publication.

---

## 3. Fairness, Methodology & Trace Verification

- **Genuine Evidence-Backed Standout Gains (`62d38ef`):**
  - `bu2-037` (The Souled Store): Strict modal visibility eliminated the false-positive `[overlay]` trap completely — Cold jumped `22.0 → 42.0` (`A1`, `A5`, `A7`, `A8` met) and Warm jumped `12.0 → 30.0` in `13.6s` / `22,096` tok (`-73.3%` vs Cold) / `$0.0136` (`G:1/D:1/A:0`, the lone Warm Layer 1 replay).
  - `bu2-015` (Amazon Jobs CH/PL): `44.0` Cold & `44.0` Warm (`A2`, `A3`, `A4`, `A11` met; vs `16.0/16.0` Warm baselines). Note the judge's candid observation on Warm that Amazon returned U.S.-located cards despite location inputs, affecting both Cold/Warm site state.
  - `bu2-009` (GitHub): `42.0` Cold & `42.0` Warm in just `2` LLM calls / `31,281` tok (`-78.6%` Warm tok vs `e037824`), vs `20.0` PW and `34.0` CDT (`315.2s` + `145.8s` overhead!).
  - `bu2-033` (Little Things ME): `54.0` Warm (`6` met items, vs `25.0` PW / `42.0` CDT), accurately disclosed as costing `$0.0719` due to deeper exploration.
  - `bu2-005` (Target) & `bu2-003` (Google): Zero CAPTCHA bypass across all 12 runs (`bu2-005` scored `16.0` on all 6 runs; `bu2-003` honestly reported Google traffic check and scored `8.0` on both SG passes).
  - `bu2-012` P1 CDT hit `llm_calls = 31` (`30` browsing turns + `1` final no-tool synthesis call per `run_bench.py:903`, standard harness behavior).
- **Honest Caveats Already Disclosed Well in `RESULTS.md`:**
  - Single-repeat Warm Layer 1 coverage dropped on `62d38ef` (`1/15` tasks with `G > 0` vs `4/14` on `e037824`; `11` vs `14` goals saved).
  - Total dollar spend vs Playwright MCP is a statistical tie (`$0.7892` SG vs `$0.6649` PW, `p = 0.1879`; `$0.000999/pt` vs `$0.000994/pt`) driven by Playwright's `87.7%` vs `58.8%` OpenAI prompt-cache hit rate.
  - `chrome-devtools-mcp@1.13.0` harness `take_screenshot` contention averaged `22.23s/run` (max `173.4s`, subtracted from `wall_s`), vs `1.67s/run` PW and `0.00s/run` SG (inline CDP screenshots paid inside `wall_s`).
  - Pass 2 `_list_learned_goals` prompt injection (equivalent to 1 `graph_info` call), 12-line vs 2-line MCP syntax instructions, Chromium binary split (`playwright-mcp` bundled vs Debian `/usr/bin/chromium`), and `bu2-034` omission from the initial 30-URL probe are all transparently disclosed.

---

## 4. Zero-PII & Security / Canary Hygiene Verification

- **StateGraph SQLite DB Audits (`15/15` task DBs):**
  - Pass 1 totals: `42` states, `29` transitions, `6` goals, **`0` PII hits**, **`0` URL path slug leaks**, **`0` plaintext `|opt:` leaks**.
  - Pass 2 totals: `64` states, `45` transitions, `11` goals, **`0` PII hits**, **`0` URL path slug leaks**, **`0` plaintext `|opt:` leaks**.
- **Public Artifact Hygiene Scan (all files in `03-bu-bench-v2/`):** **`0` emails, `0` phone numbers, `0` personal names, `0` API keys/secrets, `0` decrypted `BU_Bench_V2` prompts/rubrics/weights/canary strings**, and **`5/5` `pii_present=True` judge `flag_notes` cleanly redacted**. Only the non-CJK degenerate tail in `bu2-037` P2 CDT (`bubench_15tasks.json:5561-5564`) remains to be cleaned before public commit.
