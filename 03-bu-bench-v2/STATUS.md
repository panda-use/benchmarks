# Benchmark #3 Status: BU Bench V2.1 Matched MCP Eval

- **Status**: COMPLETE — Full Simultaneous SOTA Sweep on `stategraph-mcp@62d38ef` (`90/90` executed & judged; `0` skipped passes, `0` `--merge-from`, `0` errors, `0` `>360s` timeouts, `0` `rh_zeroed`, `0` `canary_leak`, `0` CJK/degenerate judge records, `0` leaked PII, `0` SQLite PII/slug/`|opt:` leaks).
- **Pinned Versions**: `stategraph-mcp@62d38ef` (`bin:ef205916d912`), `@playwright/mcp@0.0.86`, `chrome-devtools-mcp@1.13.0`, `Chromium 156.0.8078.79 built on Debian GNU/Linux 13 (trixie)`.
- **Dataset & Matched Setup**: Official `BU_Bench_V2.enc` (`sha256: 0c014b056192`, `browser-use/benchmark@77b4df339f`) decrypted in memory inside Modal containers only; `gpt-5.4-mini` (`reasoning_effort=none`, `temperature=0.0`, `max_turns=30`, `task_timeout_s=360`) across all 3 MCPs; official `gpt-5.6-luna` (`reasoning_effort=xhigh`) findings judge + `screenshot_evidence.py` verbatim; `48 KB` trace cap; `30/30` visual evidence parity across every MCP (`152` SG / `270` PW / `338` CDT shots).
- **100% End-to-End Cost Metering**: `gpt-5.4-mini` cached/uncached in + out plus `stategraph-mcp` Layer 2 `gemini-decision-1` (`$0.01903` Cold + `$0.01988` Warm = `$0.03890` total across 30 runs / `$0.00130/run`).

## Headline Numbers (`stategraph-mcp@62d38ef`, Full Balanced `n = 15` Cold / `n = 15` Warm / `n = 30` Combined)

| Slice | MCP Server | Runs | Mean Score | Med In Tok | Avg In Tok | Avg L2+L3 In Tok | Avg Wall (s) | Med Wall (s) | Avg LLM | Avg Tools | Avg Shots | Avg Total Cost ($) | Sum Cost ($) | Avg G/D/A |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **Cold** | **`stategraph-mcp`** | 15 | **24.9** | **44,683** | **51,337** | **64,021** | **28.0s** | 22.5s | **4.3** | **5.2** | 5.0 | $0.0256 | $0.3846 | 0.0/0.1/1.9 |
| **Cold** | **`playwright-mcp`** | 15 | 24.0 | 71,851 | 106,679 | 106,679 | 38.9s | **22.2s** | 12.4 | 17.7 | 8.5 | **$0.0230** | **$0.3450** | 0.0/0.0/0.0 |
| **Cold** | **`chrome-devtools-mcp`** | 15 | 24.1 | 277,284 | 352,257 | 352,257 | 61.3s | 49.7s | 13.3 | 16.4 | 12.3 | $0.0660 | $0.9896 | 0.0/0.0/0.0 |
| **Warm** | **`stategraph-mcp`** | 15 | **27.7** | **41,150** | **57,353** | **70,603** | **31.4s** | **20.1s** | **4.7** | **5.5** | 5.1 | $0.0270 | $0.4046 | 0.1/0.3/1.3 |
| **Warm** | **`playwright-mcp`** | 15 | 20.6 | 81,560 | 106,704 | 106,704 | 35.6s | 23.4s | 12.3 | 15.4 | 9.5 | **$0.0213** | **$0.3199** | 0.0/0.0/0.0 |
| **Warm** | **`chrome-devtools-mcp`** | 15 | 20.3 | 205,770 | 228,158 | 228,158 | 76.6s | 35.8s | 10.7 | 14.0 | 10.3 | $0.0493 | $0.7391 | 0.0/0.0/0.0 |
| **Combined** | **`stategraph-mcp`** | 30 | **26.3** | **42,916** | **54,345** | **67,312** | **29.7s** | **22.4s** | **4.5** | **5.4** | 5.1 | $0.0263 | $0.7892 | 0.0/0.2/1.6 |
| **Combined** | **`playwright-mcp`** | 30 | 22.3 | 80,948 | 106,691 | 106,691 | 37.3s | 23.0s | 12.4 | 16.6 | 9.0 | **$0.0222** | **$0.6649** | 0.0/0.0/0.0 |
| **Combined** | **`chrome-devtools-mcp`** | 30 | 22.2 | 243,312 | 290,208 | 290,208 | 68.9s | 48.7s | 12.0 | 15.2 | 11.3 | $0.0576 | $1.7287 | 0.0/0.0/0.0 |

*(Clean Non-CAPTCHA sensitivity slice excluding `bu2-005`, `n = 28`: SG **27.1** / `52.6K` med / `31.0s` / `$0.0280` vs PW `22.8` / `82.2K` / `38.5s` / `$0.0234` vs CDT `22.6` / `258.2K` / `68.7s` / `$0.0612`.)*

## Key Takeaways & Delta vs Audited `e037824`

- **#1 Score Across Cold, Warm & Combined — with Statistically Significant Warm Win vs DevTools**: `stategraph-mcp@62d38ef` leads every split (**24.9** Cold, **27.7** Warm, **26.3** Combined), gaining **+1.87 pts** Cold (`23.1 → 24.9`), **+1.50 pts** on matched `n=14` Warm (`27.6 → 29.1`, **+1.93 pts** all-15 conservative), and **+1.06 pts** Combined (`25.3 → 26.3`) over `e037824`. Warm score vs Chrome DevTools (`+7.5 pts`, **`p = 0.0156`**) is statistically significant; Cold/Combined score leads and Warm vs Playwright (`+7.1 pts`, `p = 0.0703`) are non-significant on `n = 15`.
- **Statistically Significant Token & Call Reductions**: Cuts calling input tokens **2.08× Cold (`p = 0.0101`) / 1.86× Warm (`p = 0.0112`) / 1.96× Combined (`p = 0.0001`)** vs Playwright (`1.67×` / `1.51×` / `1.59×` incl. L2) and **6.86× Cold / 3.98× Warm / 5.34× Combined (`p = 0.0001`)** vs Chrome DevTools (`5.50×` / `3.23×` / `4.31×` incl. L2), with **2.64–2.73× fewer LLM calls**. Versus `e037824`, `62d38ef` cut Combined median input tokens **−18.4%** (`52.6K → 42.9K`) and mean tokens **−5.3%**.
- **2.19–2.44× Faster & 1.83–2.57× Cheaper vs Chrome DevTools (`p ≤ 0.0263`)**, while dollar cost vs Playwright is a **statistical tie** (`$0.0263` vs `$0.0222`, `p = 0.1879` Combined) driven by OpenAI's prompt-prefix caching (`87.7%` cache hit rate over 12.4 PW turns vs `58.8%` over 4.5 SG turns); cost per score point is identical (`$0.000999/pt` SG vs `$0.000994/pt` PW, **2.60× better** than CDT `$0.002600/pt`).
- **Standout `62d38ef` Fixes**: `bu2-037` Cold **`22.0 → 42.0`** & Warm **`12.0 → 30.0`** (`13.6s`, `22.1K` tok, `G:1/D:1/A:0`, strict modal visibility fix); `bu2-015` Cold **`30 → 44`** & Warm **`24 → 44`**; `bu2-009` Cold **`34 → 42`** & Warm **`32 → 42`** (`−78.6%` Warm tok).
- **Zero-PII SQLite Audit (`15/15` DBs)**: `64` states, `45` transitions, `11` goals, **`0` PII hits**, **`0` URL path slug leaks**, **`0` plaintext `|opt:` leaks**; `5/5` `pii_present=True` judge notes cleanly redacted.

See `03-bu-bench-v2/RESULTS.md` for full exact paired permutation `p`-values, cost decomposition, `e037824` delta table, and methodology disclosures.

## Artifacts
- `03-bu-bench-v2/run_bench.py`
- `03-bu-bench-v2/results/bubench_15tasks.json`
- `03-bu-bench-v2/results/bubench_15tasks.md`
- `03-bu-bench-v2/RESULTS.md`
- `03-bu-bench-v2/STATUS.md`
