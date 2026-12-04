# Benchmark #3 Results: BU Bench V2.1 Matched 3-Way MCP Eval (`stategraph-mcp@62d38ef`)

- **Run Type**: Simultaneous unmerged 90-run Modal batch (`15` open official tasks × `3` MCPs × `2` passes = `90/90` executed & judged; `0` `--merge-from`, `0` skipped passes, `0` worker/judge errors, `0` `>360s` timeouts, `0` `rh_zeroed`, `0` `canary_leak`).
- **Pinned Versions & Provenance**:
  - `stategraph-mcp@62d38ef` (`bin:ef205916d912`, verified SHA-256 inside Modal container)
  - `@playwright/mcp@0.0.86`
  - `chrome-devtools-mcp@1.13.0`
  - `Chromium 156.0.8078.79 built on Debian GNU/Linux 13 (trixie)`
  - Dataset: `BU_Bench_V2.enc` (`sha256: 0c014b056192`, `browser-use/benchmark@77b4df339f`), decrypted in memory inside Modal containers only.
- **Matched Agent & Official Judge**: `gpt-5.4-mini` (`reasoning_effort=none`, `temperature=0.0`, `max_turns=30`, `task_timeout_s=360`) across all 3 MCPs; official BU Bench V2.1 `gpt-5.6-luna` (`reasoning_effort=xhigh`) findings judge + `screenshot_evidence.py` verbatim; `48 KB` judge trace cap (`> 40 KB` calling-LLM cap).
- **Visual Evidence Parity (`90/90 = 100%`)**: `stategraph-mcp` **30/30** (`152` shots, avg `5.07`, range `1–15`), `playwright-mcp` **30/30** (`270` shots, avg `9.00`, range `1–18`), `chrome-devtools-mcp` **30/30** (`338` shots, avg `11.27`, range `2–18`).
- **100% End-to-End Cost Metering**: `gpt-5.4-mini` (`$0.75/1M` uncached in, `$0.075/1M` cached in, `$4.50/1M` out) + `stategraph-mcp` Layer 2 `gemini-decision-1` (`$0.10/1M` input tokens: `$0.01903` Cold + `$0.01988` Warm = `$0.03890` across 30 runs / `$0.00130/run`).

---

## 1. Headline Tables (`stategraph-mcp@62d38ef`, Full Balanced `90/90` Runs)

### 1.1 Pass 1 (Cold — Direct Run-1 Efficiency, Matched `n = 15`)

| MCP Server | Mean Score | Med In Tok | Avg In Tok | Avg L2+L3 In Tok | Avg Wall (s) | Med Wall (s) | Avg LLM | Avg Tools | Avg Shots | Avg Dec Calls / Tok | Avg L2 Cost ($) | Avg Total Cost ($) | Sum Cost ($) | Avg G/D/A |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: | :---: |
| **`stategraph-mcp`** | **24.9** | **44,683** | **51,337** | **64,021** | **28.0s** | 22.5s | **4.3** | **5.2** | 5.0 | 3.8 / 12,684 | $0.00127 | $0.0256 | $0.3846 | 0.0/0.1/1.9 |
| **`playwright-mcp`** | 24.0 | 71,851 | 106,679 | 106,679 | 38.9s | **22.2s** | 12.4 | 17.7 | 8.5 | 0.0 / 0 | $0.00000 | **$0.0230** | **$0.3450** | 0.0/0.0/0.0 |
| **`chrome-devtools-mcp`** | 24.1 | 277,284 | 352,257 | 352,257 | 61.3s | 49.7s | 13.3 | 16.4 | 12.3 | 0.0 / 0 | $0.00000 | $0.0660 | $0.9896 | 0.0/0.0/0.0 |

### 1.2 Pass 2 (Warm Repeat — Matched `n = 15`)

| MCP Server | Mean Score | Med In Tok | Avg In Tok | Avg L2+L3 In Tok | Avg Wall (s) | Med Wall (s) | Avg LLM | Avg Tools | Avg Shots | Avg Dec Calls / Tok | Avg L2 Cost ($) | Avg Total Cost ($) | Sum Cost ($) | Avg G/D/A |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: | :---: |
| **`stategraph-mcp`** | **27.7** | **41,150** | **57,353** | **70,603** | **31.4s** | **20.1s** | **4.7** | **5.5** | 5.1 | 3.7 / 13,251 | $0.00133 | $0.0270 | $0.4046 | 0.1/0.3/1.3 |
| **`playwright-mcp`** | 20.6 | 81,560 | 106,704 | 106,704 | 35.6s | 23.4s | 12.3 | 15.4 | 9.5 | 0.0 / 0 | $0.00000 | **$0.0213** | **$0.3199** | 0.0/0.0/0.0 |
| **`chrome-devtools-mcp`** | 20.3 | 205,770 | 228,158 | 228,158 | 76.6s | 35.8s | 10.7 | 14.0 | 10.3 | 0.0 / 0 | $0.00000 | $0.0493 | $0.7391 | 0.0/0.0/0.0 |

### 1.3 Combined (`n = 30`) & Clean Non-CAPTCHA Sensitivity Slice (`n = 28` ex `bu2-005`)

| Slice | MCP Server | Runs | Mean Score | Med In Tok | Avg In Tok | Avg L2+L3 In Tok | Avg Wall (s) | Med Wall (s) | Avg LLM | Avg Tools | Avg Shots | Avg Total Cost ($) | Sum Cost ($) | $/Point |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Combined** | **`stategraph-mcp`** | 30 | **26.3** | **42,916** | **54,345** | **67,312** | **29.7s** | **22.4s** | **4.5** | **5.4** | 5.1 | $0.0263 | $0.7892 | $0.000999 |
| **Combined** | **`playwright-mcp`** | 30 | 22.3 | 80,948 | 106,691 | 106,691 | 37.3s | 23.0s | 12.4 | 16.6 | 9.0 | **$0.0222** | **$0.6649** | **$0.000994** |
| **Combined** | **`chrome-devtools-mcp`** | 30 | 22.2 | 243,312 | 290,208 | 290,208 | 68.9s | 48.7s | 12.0 | 15.2 | 11.3 | $0.0576 | $1.7287 | $0.002600 |
| **Ex `bu2-005`** | **`stategraph-mcp`** | 28 | **27.1** | **52,590** | **57,863** | **71,756** | **31.0s** | **23.1s** | **4.7** | **5.7** | 5.4 | $0.0280 | $0.7833 | $0.001033 |
| **Ex `bu2-005`** | **`playwright-mcp`** | 28 | 22.8 | 82,236 | 112,969 | 112,969 | 38.5s | 26.7s | 12.9 | 17.5 | 9.4 | **$0.0234** | **$0.6560** | **$0.001030** |
| **Ex `bu2-005`** | **`chrome-devtools-mcp`** | 28 | 22.6 | 258,172 | 307,590 | 307,590 | 68.7s | 48.7s | 12.3 | 15.8 | 11.7 | $0.0612 | $1.7143 | $0.002708 |

---

## 2. Exact Paired Permutation Tests (`2^15 = 32,768` Sign-Flips)

| Paired Comparison (`stategraph-mcp` vs Baseline) | Split (`n`) | Score Δ (`p`) | Wall Ratio (`p`) | LLM Ratio | Calling In Tok Ratio (`p`) | Total L2+L3 In Tok Ratio (`p`) | Total Cost Ratio (`p`) |
| :--- | :---: | :---: | :---: | ---: | :---: | :---: | :---: |
| vs `playwright-mcp` | Cold (`15`) | +0.9 (`0.8398`, ns) | 1.39× faster (`0.1302`, ns) | 2.86× | **2.08× fewer (`0.0101`)** | **1.67× fewer (`0.0396`)** | 1.11× higher (`0.5368`, tie) |
| vs `chrome-devtools-mcp` | Cold (`15`) | +0.9 (`0.8281`, ns) | **2.19× faster (`0.0035`)** | 3.06× | **6.86× fewer (`0.0001`)** | **5.50× fewer (`0.0001`)** | **2.57× lower (`0.0005`)** |
| vs `playwright-mcp` | Warm (`15`) | +7.1 (`0.0703`, marg.) | 1.14× faster (`0.6061`, ns) | 2.61× | **1.86× fewer (`0.0112`)** | 1.51× fewer (`0.0756`, marg.) | 1.26× higher (`0.2639`, tie) |
| vs `chrome-devtools-mcp` | Warm (`15`) | **+7.5 (`0.0156`)** | **2.44× faster (`0.0263`)** | 2.25× | **3.98× fewer (`0.0001`)** | **3.23× fewer (`0.0001`)** | **1.83× lower (`0.0005`)** |
| vs `playwright-mcp` | Comb (`15` task avg) | +4.0 (`0.2432`, ns) | 1.26× faster (`0.1357`, ns) | 2.73× | **1.96× fewer (`0.0001`)** | **1.59× fewer (`0.0104`)** | 1.19× higher (`0.1879`, tie) |
| vs `chrome-devtools-mcp` | Comb (`15` task avg) | +4.2 (`0.1523`, ns) | **2.32× faster (`0.0047`)** | 2.64× | **5.34× fewer (`0.0001`)** | **4.31× fewer (`0.0001`)** | **2.19× lower (`0.0001`)** |
| `stategraph-mcp` Warm vs Cold | Paired (`15`) | +2.8 (`0.3750`, ns) | 1.12× slower (`0.5892`, ns; med −10.8%) | 0.92× | 1.12× more (`0.4959`, ns; med −7.9%) | 1.10× more (`0.4954`, ns) | 1.05× higher (`0.6974`, ns) |

---

## 3. Exact Deltas vs Audited `e037824` (`stategraph-mcp` Only)

| Slice | Metric | `e037824` | `62d38ef` | Delta | Notes |
| :--- | :--- | ---: | ---: | ---: | :--- |
| **Cold (`n = 15`, paired)** | Mean Score | 23.07 | **24.93** | **+1.87 pts (+8.1%)** | `p = 0.5625` (ns) |
| **Cold (`n = 15`, paired)** | Med / Avg Calling In Tok | 52,566 / 57,170 | **44,683 / 51,337** | **−15.0% / −10.2%** | L2+L3: `69,474 → 64,021` (**−7.8%**) |
| **Cold (`n = 15`, paired)** | Avg Wall / LLM | 29.60s / 4.60 | **27.99s / 4.33** | **−5.4% / −5.8%** | Med wall `21.27s → 22.52s` |
| **Cold (`n = 15`, paired)** | Avg Cost | $0.0241 | $0.0256 | +6.2% (`+$0.0015`) | `p = 0.5079` (ns) |
| **Warm (Matched `n = 14` ex `003`)** | Mean Score | 27.64 | **29.14** | **+1.50 pts (+5.4%)** | All-15 conservative: `25.80 → 27.73` (**+1.93 pts**) |
| **Warm (Matched `n = 14` ex `003`)** | Avg LLM / Calling In Tok | 5.21 / 57,589 | **4.79** / 59,634 | **−8.2%** / +3.6% | All-exec med tok: `50,944 → 41,150` (**−19.2%**); matched `n=14` med: `50,945 → 50,824` (−0.2%) |
| **Warm (Matched `n = 14` ex `003`)** | Avg Wall / Cost | 24.17s / $0.0224 | 31.85s / $0.0276 | +31.8% / +23.2% | Driven by `bu2-024` Warm (`128.7s`, `50.0` score) & `bu2-033` Warm (`70.9s`, `54.0` score, `$0.0719`) |
| **Combined (All Executed)** | Mean Score (`n=29 → 30`) | 25.28 *(24.43 all-30)* | **26.33** | **+1.06 pts (+1.90 all-30)** | `#1` across Cold, Warm & Combined |
| **Combined (All Executed)** | Med / Avg Calling In Tok | 52,566 / 57,372 | **42,916 / 54,345** | **−18.4% / −5.3%** | L2+L3: `70,864 → 67,312` (**−5.0%**); LLM `4.90 → 4.53` (**−7.4%**) |

### Standout `62d38ef` Task Improvements & Honest Tradeoffs

- **`bu2-037` (The Souled Store — strict modal visibility fix):** Cold jumped **`22.0 → 42.0`** (vs PW `4.0`, CDT `22.0`), and Warm jumped **`12.0 → 30.0`** in **`13.6s`**, **`22,096` tok (`−73.3%` vs Cold)**, **`$0.0136` (`−68.2%` vs Cold)** via Layer 1+2 replay (`G:1/D:1/A:0`, vs `35.1s` / `59.6K` tok on `e037824`).
- **`bu2-015` (CH/PL Senior Media Careers):** Cold **`30.0 → 44.0`**, Warm **`24.0 → 44.0`** (`17.3s`, `2` LLM, `30.7K` tok vs PW `16.0` / CDT `16.0`).
- **`bu2-009` (GitHub Browser Automation):** Cold **`34.0 → 42.0`**, Warm **`32.0 → 42.0`** in **`2` LLM / `31.3K` tok** (vs `e037824`'s `8` LLM / `146.0K` tok = **−78.6% Warm tokens**).
- **`bu2-002` (APAC Beauty QA):** Cold **`32.0 → 48.0`** in `11.9s` / `11.7K` tok / `$0.0068`.
- **`bu2-033` (Little Things ME):** Warm **`41.0 → 54.0`** (vs PW `25.0`, CDT `42.0`), though with higher uncached token cost (`$0.0719`) as the agent explored deeper into product listings.
- **Honest Tradeoff — Fewer Single-Repeat Layer 1 Fires (`G: 0.57 → 0.07` Warm avg):** On `62d38ef`, Warm `G > 0` fired on **1/15** tasks (`bu2-037`, `G:1/D:1/A:0`) vs `4/14` on `e037824` (`11` goals saved across 15 DBs vs `14` on `e037824`). On `bu2-012` and `bu2-032`, Pass 1 completed via step-wise actions without saving a named goal (`goals=0` after Pass 1), while `bu2-014` solved in single-shot `observe` (`7.7K` / `11.5K` tok, `$0.0041` / `$0.0045`, `0` agent steps). On open-web research tasks with 1 Cold + 1 Warm pass, `62d38ef` still raised mean accuracy and cut median/mean tokens substantially via cleaner rendering (`Render`-only `href`, strict modal visibility, 600-line cap), rather than multi-step Pure L1 replay.

---

## 4. Prompt-Cache Economics & Cost Decomposition (All `90/90` Runs)

| MCP Server | Runs | Cache Hit % | Uncached In ($) | Cached In ($) | Output ($) | L2 Decision ($) | Total ($) | $/Score-Pt |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`chrome-devtools-mcp`** | 30 | 85.6% | $0.9414 | $0.5588 | $0.2284 | $0.0000 | $1.7287 | $0.002600 |
| **`playwright-mcp`** | 30 | 87.7% | $0.2953 | $0.2105 | $0.1591 | $0.0000 | $0.6649 | $0.000994 |
| **`stategraph-mcp`** | 30 | 58.8% | $0.5033 | $0.0719 | $0.1750 | $0.0389 | $0.7892 | $0.000999 |

- **Why `stategraph-mcp` cuts input tokens `1.96×` (`p = 0.0001`) vs Playwright while dollar cost is a statistical tie (`$0.7892` vs `$0.6649`, `p = 0.1879`):** Playwright executes `12.4` sequential LLM turns (reusing its growing prefix at an **87.7%** OpenAI cache hit rate priced at 10× discount `$0.075/1M`), whereas `stategraph-mcp` finishes in `4.5` turns (**58.8%** cache hit rate), paying full `$0.75/1M` on a higher fraction of input tokens (`$0.5033` uncached vs `$0.2953`), slightly more on `$4.50/1M` output tokens (`$0.1750` vs `$0.1591`), plus `$0.0389` Layer 2 spend. Cost per official score point is essentially identical (`$0.000999/pt` SG vs `$0.000994/pt` PW) and **2.60× better than Chrome DevTools (`$0.002600/pt`)**.

---

## 5. Methodology Disclosures & Zero-PII Security Audit

- **Statistically Significant vs Non-Significant Claims:**
  - **Proven (`p < 0.05`):** Calling-model token reduction vs both baselines on Cold, Warm, and Combined (`1.86–2.08×` PW `p ≤ 0.0112`, `3.98–6.86×` CDT `p = 0.0001`); total L2+L3 token reduction on Cold (`1.67×` PW `p = 0.0396`, `5.50×` CDT `p = 0.0001`), Warm CDT (`3.23×`, `p = 0.0001`), and Combined (`1.59×` PW `p = 0.0104`, `4.31×` CDT `p = 0.0001`); latency (`2.19–2.44×`, `p ≤ 0.0263`) and total cost (`1.83–2.57×`, `p ≤ 0.0005`) vs Chrome DevTools; and **Warm score vs Chrome DevTools (`+7.5 pts`, `p = 0.0156`)**.
  - **Qualified Honestly (`p ≥ 0.05`):** Cold & Combined score leads vs both baselines (`p = 0.15–0.84`), Warm score lead vs Playwright (`+7.1 pts`, `p = 0.0703` marginal), Cold→Warm SG deltas (`p = 0.38–0.70`), and dollar cost vs Playwright (`p = 0.19–0.54`, statistical tie).
- **Harness Screenshot Overhead (`wall_s` Conservative Against `stategraph-mcp`):** `wall_s` subtracts explicit harness screenshot polling overhead: `playwright-mcp` averaged **`1.67s/run`** (max `4.7s`), `chrome-devtools-mcp@1.13.0` averaged **`22.23s/run`** (max `173.4s` due to CDP `take_screenshot` contention), and `stategraph-mcp` had **`0.00s/run`** subtracted (inline CDP screenshots paid inside `wall_s`). `retry_wait_s = 0.00s` and zero `>360s` timeout overruns across all 90 runs. Note that Chrome DevTools' `wall_s` ratios (`2.19–2.44×`) may still partially reflect CDP contention from harness screenshot calls.
- **Prompt & Runtime Disclosures:** Pass 2 injects SQLite's learned `name(slots)` list into `stategraph-mcp`'s system prompt (equivalent to 1 `graph_info` call). Core honesty/CAPTCHA/thoroughness instructions are identical across all 3 MCPs; `stategraph-mcp` includes tool-syntax guidance (12 lines vs 2 lines each for baselines). `playwright-mcp` uses Playwright's bundled Chromium while `stategraph-mcp` and `chrome-devtools-mcp` use Debian `/usr/bin/chromium` (`156.0.8078.79`). Published Oct 2026 BU Bench scores (`56.3–61.0` across 100 tasks) used frontier reasoning agents running `8.3–11.3 min` and `42–67.5` calls/task.
- **CAPTCHA Policy (Zero Bypass):** All 22 skipped tasks in `bu2-001..037` are documented in `results/bubench_15tasks.md` (`7` blocked in `001..015`; `14` blocked + `bu2-034` omitted from the initial 30-URL probe in `016..036`). During execution, `bu2-005` (Target) hit a live `Press & hold` block on 5/6 runs (all 6 scored `16.0/100`), and `bu2-003` encountered Google's traffic check on `stategraph-mcp` (honestly reported; `8.0/100` Cold & Warm).
- **Zero-PII SQLite & Output Hygiene Audit (`15/15` DBs, `90/90` JSON Rows):**
  - SQLite DBs (`15` task DBs): `64` states, `45` transitions, `11` goals, **`0` PII hits**, **`0` URL path slug leaks**, **`0` plaintext `|opt:` leaks**.
  - Public JSON/MD scan: **`0` emails, `0` phone numbers, `0` personal names, `0` CJK/degenerate judge outputs, `0` API keys/secrets, `0` decrypted BU Bench prompts/rubrics/canaries** (`5/5` `pii_present=True` judge `flag_notes` cleanly redacted).

## Artifacts
- `03-bu-bench-v2/run_bench.py`
- `03-bu-bench-v2/results/bubench_15tasks.json`
- `03-bu-bench-v2/results/bubench_15tasks.md`
- `03-bu-bench-v2/RESULTS.md`
- `03-bu-bench-v2/STATUS.md`
