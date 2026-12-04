# Benchmark #1: WebArena-Verified (`shopping_admin`) — Status & Report

**Status:** COMPLETE — SOTA Full Sweep (`2026-11-20`, `stategraph-mcp@62d38ef`; audited in `AUDIT.md`, retaining `e037824` as headline pending Magento CDP/KnockoutJS fixes + post-RPD rerun)  
**Dataset:** 30 official `ServiceNow/webarena-verified` (`v1.2.3`) `shopping_admin` tasks — 6 templates × 5 variations (15 `RETRIEVE` + 15 `MUTATE`) × 3 MCP servers = **90 end-to-end runs** on Modal.  
**Detailed Analysis & `e037824 → 62d38ef` Deltas:** See [`RESULTS.md`](./RESULTS.md) and [`results/shopping_admin_30tasks.md`](./results/shopping_admin_30tasks.md).

## Provenance & Methodology Disclosures
- **Run commit:** `stategraph-mcp` `main@62d38ef` (fresh SQLite DB per template, 30 runs), merged via `--merge-from` onto the exact **60** independently audited `playwright-mcp` (`30`) and `chrome-devtools-mcp` (`30`) baseline rows from `stategraph-benchmarks@6034774` (**0/60** byte-for-byte diffs vs `HEAD`).
- **Identical calling agent & judge:** `gemini-3.8-flash` (`temperature=0.0`, `max_turns=35`, `timeout=90s/tool`, `$0.50/1M` uncached input, `$0.05/1M` cached input at 90% discount, `$3.00/1M` output+thoughts) across all 3 MCPs; Layer 2 `gemini-decision-1` (`$0.10/1M` input) included in both `cost_usd` and `cost_cached_usd`. Official `WebArenaVerified.evaluate_task()` (`v1.2.3`, identical evaluator checksum `35c3385b1db4b3378657589f95f50defd4234bd36e5b93d44733fd561b01db4e` across all `90/90` rows).
- **Decontaminated harness:** All prompt/schema audit remediations from [`AUDIT.md`](./AUDIT.md) (`PASS` on `e037824`) remain active — zero benchmark-specific examples, generic `RETRIEVE` schema on `tid=115`, entity-free `goal` rule, and 116-literal SQLite PII audit.
- **Shared container & tool parity:** Immutable `am1n3e/webarena-verified-shopping_admin:latest` container per `(template, MCP)` with strictly disjoint `MUTATE` target IDs; `stategraph-mcp` receives SQLite `learned_goals` in its system prompt while `playwright-mcp` / `chrome-devtools-mcp` retain full JS execution (`browser_run_code_unsafe` / `evaluate_script`). `stategraph-mcp` was iterated (`dba6a2f → 4312769 → e037824 → 62d38ef`) on general browser/engine capabilities (in-distribution validation).
- **Retry wait & Gemini RPD Quota (`429 RESOURCE_EXHAUSTED`):** Total `retry_wait_s` excluded from `wall_s` and reported in `Raw Wall`: `stategraph-mcp@62d38ef` **`594.63s`** (18 runs), `playwright-mcp` `272.11s` (13 runs), `chrome-devtools-mcp` `175.02s` (8 runs). The final 2 `stategraph-mcp` runs (`tid=457`, `tid=116`) hit Gemini Tier-1's daily `10,000` RPD cap (`retryDelay: 11275s`–`11376s`) and are counted strictly as `FAIL` in all headline tables (matched apples-to-apples `Exec-28` slice reported alongside).

## Headline Results (`stategraph-mcp@62d38ef`, All 30 Official Tasks × 3 MCPs = 90 Runs)

| MCP Server | Tasks | Pass Rate | Avg / Med Wall (s) | Raw Wall (s) | Avg LLM Calls | Avg / Med Input Tok | Cache % | Avg L2 Calls / Tok | Avg / Med Cost 0% ($) | Avg / Med Cost 90% ($) | Cost/Pass 0% / 90% ($) | Total Cost 0% / 90% ($) | Avg G/D/A |
| :--- | ---: | :---: | :---: | ---: | ---: | :---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`stategraph-mcp`** (`62d38ef`) | 30 | 76.7% (23/30) | **48.06s / 43.22s** | **67.88s** | **8.3** | **186,172 / 117,620** | 79.3% | 6.6 / 18,001 | **$0.1000 / $0.0656** | **$0.0335 / $0.0254** | **$0.1304 / $0.0438** | **$2.9986 / $1.0063** | 3.5/1.0/6.0 |
| **`chrome-devtools-mcp`** | 30 | **83.3%** (25/30) | 92.82s / 76.59s | 98.65s | 21.7 | 636,818 / 511,742 | 87.9% | 0.0 / 0 | $0.3282 / $0.2671 | $0.0763 / $0.0690 | $0.3938 / $0.0916 | $9.8452 / $2.2904 | 0.0/0.0/0.0 |
| **`playwright-mcp`** | 30 | 76.7% (23/30) | 91.67s / 83.72s | 100.74s | 22.4 | 357,106 / 367,075 | 82.0% | 0.0 / 0 | $0.1869 / $0.1945 | $0.0552 / $0.0583 | $0.2437 / $0.0719 | $5.6058 / $1.6547 | 0.0/0.0/0.0 |

### Key Verified Takeaways (`62d38ef` vs Baselines & vs Audited `e037824`)
- **Overall Multipliers (`n=30`, L2+L3 metered, incl. 2 RPD-429 aborts):**
  - vs `playwright-mcp`: tied SR (`76.7%` vs `76.7%`), **1.91× faster avg** (**1.94× med**; **1.48× raw**), **2.70× fewer LLM**, **1.92× fewer avg tok** (**3.12× med**), **1.87× cheaper unc** (**2.96× med**), **1.64× cheaper 90% cach** (**2.30× med**), **1.87× / 1.64×** lower Cost/Pass.
  - vs `chrome-devtools-mcp`: −6.7 pp SR (`76.7%` vs `83.3%`), **1.93× faster avg** (**1.77× med**; **1.45× raw**), **2.62× fewer LLM**, **3.42× fewer avg tok** (**4.35× med**), **3.28× cheaper unc** (**4.07× med**), **2.28× cheaper 90% cach** (**2.72× med**), **3.02× / 2.09×** lower Cost/Pass.
- **Matched Apples-to-Apples `Exec-28` (`ex-116,457` across all 3 MCPs):** `stategraph-mcp@62d38ef` **82.1% (23/28)** (`43.68s` wall / `7.79` LLM / `158,129` tok / `$0.0853` unc / `$0.0300` cach) vs matched `playwright-mcp` (`82.1%`, **2.07×** wall, **2.81×** LLM, **2.18×** tok, **2.11× unc / 1.79× cach**) and `chrome-devtools-mcp` (`85.7%`, **2.04×** wall, **2.74×** LLM, **3.92×** tok, **3.74× unc / 2.47× cach**).
- **Delta vs Audited `e037824`:** Efficiency jumped dramatically (**−14.3%** wall, **−15.6%** LLM, **−37.4%** input tok, **−36.6%** total uncached spend `$4.7268 → $2.9986`, **−23.1%** total cached spend `$1.3083 → $1.0063`, **−27.3%** L2 spend `$0.0742 → $0.0540`), AND achieved the **first-ever `A=0` Pure-L1/L2 WebArena `MUTATE` replays** (`tpl 257 tid=474` `G:7/D:0/A:0` in `14.20s / 2 LLM / $0.0040 unc / $0.0031 cach` = **55–59× cheaper unc / 20× cach**; `tpl 275 tid=490` `G:8/D:1/A:0` in `16.61s / 2 LLM / $0.0038` = **19–54× cheaper unc / 8–14× cach**; plus Cold `tid=208` `G:0/D:2/A:0` in `27.07s / $0.0165`). However, **SR regressed −16.7 pp (`93.3% → 76.7%`)** because `MUTATE` dropped `15/15 → 10/15`:
  - `tpl 242` `tid=455` & `tid=456`: both POSTed `/catalog/product/save/...` with **`"product[status]": "1"`** (Enabled) instead of `"2"` — Magento KnockoutJS toggle switch / `62d38ef` CDP `clickTarget` regression.
  - `tpl 275` `tid=488`: `t0:run` (`G:7/D:2`) POSTed `/cms/page/save/back/edit` with `page_id="2"` and **`"title": "Home Page"` unchanged** — `62d38ef` CDP `typeText` omits `change`/`blur` required by KnockoutJS default `value` binding (or skipped overwrite on `G=7`).
  - `tpl 275` `tid=489`: agent fell back to coordinate clicks and never submitted the save POST (`actual: []`).
  - `tpl 242` `tid=457` & `tpl 245` `tid=116`: aborted mid-run by Gemini Tier-1 daily 10,000 RPD quota (`429 RESOURCE_EXHAUSTED`).
  - `tpl 245` `tid=115`: `0/3` across all MCPs (identical to `e037824`).
- **SQLite Zero-PII Audit (`6` DBs, `132` states, `205` transitions, `116` checked literals):** `6/6` `states.name = ["localhost"]`, `0` plaintext `|opt:` (`1` hashed `|opth:` on `tpl 245`), `0` emails/phones, `0` entity leaks in `goals.name`. **`5/6` templates (`111/111` literals) = `PASS`**; **`tpl 257` = `FAIL`** on the same 5 3-digit Magento order row IDs (`299, 301, 302, 305, 307`) in `states.elements` (`SanitizeLocator` `\d{5,}` rule).

## Artifacts
- `01-webarena-verified/run_bench.py`
- `01-webarena-verified/results/shopping_admin_30tasks.json` (90 evaluated runs + `cost_cached_usd` + full `db_audit` exports)
- `01-webarena-verified/results/shopping_admin_30tasks.md`
- `01-webarena-verified/RESULTS.md`
- `01-webarena-verified/STATUS.md`
