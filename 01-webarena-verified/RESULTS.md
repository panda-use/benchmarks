# Benchmark #1 Results: WebArena-Verified `shopping_admin` (`stategraph-mcp@62d38ef`)

- **Run Commit:** `stategraph-mcp` `main@62d38ef` (SOTA bundle: CDP input, control-template matching, path compaction, L2 re-grounding, reliability gate, date/ordinal/row slots, UTC/scroll header, checked radios, Render-only href, transient retry; fresh SQLite DB per template).
- **Baseline Provenance:** Merged (`--merge-from`) onto the exact **60** independently audited `playwright-mcp` (`30` runs) and `chrome-devtools-mcp` (`30` runs) baseline rows from `stategraph-benchmarks@6034774` (**0/60** byte-for-byte diffs vs `HEAD`), executed inside identical immutable `am1n3e/webarena-verified-shopping_admin:latest` Docker containers on Modal (zero live-web drift).
- **Calling Agent & Judge:** Identical `gemini-3.8-flash` (`temperature=0.0`, `max_turns=35`, `timeout=90s/tool`) across all 3 MCPs; Layer 2 `gemini-decision-1` metered at `$0.10/1M` input tokens and included in both `cost_usd` (0% cache) and `cost_cached_usd` (90% Gemini implicit-cache discount `$0.05/1M` on `cached_tokens`). Official `WebArenaVerified.evaluate_task()` (`v1.2.3`, evaluator checksum `35c3385b1db4b3378657589f95f50defd4234bd36e5b93d44733fd561b01db4e`, data checksum `d65275660814663375028e9017e1f929e3c38321041b125795e2713b52243d30` across all `90/90` rows).
- **Artifacts:** [`run_bench.py`](run_bench.py) · [`results/shopping_admin_30tasks.json`](results/shopping_admin_30tasks.json) (90 runs) · [`results/shopping_admin_30tasks.md`](results/shopping_admin_30tasks.md) · [`STATUS.md`](STATUS.md)

---

## 1. Headline Summary (`stategraph-mcp@62d38ef`, 6 Templates × 5 Variations = 90 Runs)

| MCP Server | Split | Tasks | Pass Rate | Avg / Med Wall (s) | Raw Wall incl. Retry (s) | Avg LLM Calls | Avg / Med Input Tok | Cache % | Avg L2 Calls / Tok | Avg / Med Cost 0% ($) | Avg / Med Cost 90% ($) | Cost/Pass 0% / 90% ($) | Total Cost 0% / 90% ($) | Avg G/D/A |
| :--- | :--- | ---: | :---: | :---: | ---: | ---: | :---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`stategraph-mcp`** (`62d38ef`) | Overall | 30 | 76.7% (23/30) | **48.06s / 43.22s** | **67.88s** | **8.3** | **186,172 / 117,620** | 79.3% | 6.6 / 18,001 | **$0.1000 / $0.0656** | **$0.0335 / $0.0254** | **$0.1304 / $0.0438** | **$2.9986 / $1.0063** ($0.0540 L2) | 3.5/1.0/6.0 |
| **`chrome-devtools-mcp`** | Overall | 30 | **83.3%** (25/30) | 92.82s / 76.59s | 98.65s | 21.7 | 636,818 / 511,742 | 87.9% | 0.0 / 0 | $0.3282 / $0.2671 | $0.0763 / $0.0690 | $0.3938 / $0.0916 | $9.8452 / $2.2904 | 0.0/0.0/0.0 |
| **`playwright-mcp`** | Overall | 30 | 76.7% (23/30) | 91.67s / 83.72s | 100.74s | 22.4 | 357,106 / 367,075 | 82.0% | 0.0 / 0 | $0.1869 / $0.1945 | $0.0552 / $0.0583 | $0.2437 / $0.0719 | $5.6058 / $1.6547 | 0.0/0.0/0.0 |
| **`stategraph-mcp`** (`62d38ef`) | Cold (Run 1) | 6 | **100.0%** (6/6) | **46.44s / 47.53s** | **46.97s** | **8.7** | **176,902 / 120,976** | 77.5% | 8.0 / 16,627 | **$0.0945 / $0.0656** | **$0.0328 / $0.0262** | **$0.0945 / $0.0328** | **$0.5671 / $0.1968** ($0.0100 L2) | 0.0/1.3/6.7 |
| **`chrome-devtools-mcp`** | Cold (Run 1) | 6 | 100.0% (6/6) | 87.55s / 81.67s | 95.74s | 20.5 | 477,610 / 473,450 | 86.0% | 0.0 / 0 | $0.2473 / $0.2450 | $0.0625 / $0.0613 | $0.2473 / $0.0625 | $1.4840 / $0.3751 | 0.0/0.0/0.0 |
| **`playwright-mcp`** | Cold (Run 1) | 6 | 100.0% (6/6) | 96.94s / 86.74s | 104.23s | 21.0 | 314,429 / 369,356 | 80.0% | 0.0 / 0 | $0.1658 / $0.1945 | $0.0525 / $0.0579 | $0.1658 / $0.0525 | $0.9947 / $0.3151 | 0.0/0.0/0.0 |
| **`stategraph-mcp`** (`62d38ef`) | Warm (Runs 2–5) | 24 | 70.8% (17/24) | **48.46s / 42.80s** | **73.10s** | **8.2** | **188,489 / 113,872** | 79.7% | 6.2 / 18,345 | **$0.1013 / $0.0642** | **$0.0337 / $0.0251** | **$0.1430 / $0.0476** | **$2.4315 / $0.8095** ($0.0440 L2) | 4.4/0.9/5.8 |
| **`chrome-devtools-mcp`** | Warm (Runs 2–5) | 24 | **79.2%** (19/24) | 94.13s / 76.59s | 99.38s | 22.0 | 676,620 / 511,742 | 88.2% | 0.0 / 0 | $0.3484 / $0.2671 | $0.0798 / $0.0690 | $0.4401 / $0.1008 | $8.3612 / $1.9153 | 0.0/0.0/0.0 |
| **`playwright-mcp`** | Warm (Runs 2–5) | 24 | 70.8% (17/24) | 90.35s / 79.49s | 99.87s | 22.8 | 367,776 / 363,842 | 82.4% | 0.0 / 0 | $0.1921 / $0.1906 | $0.0558 / $0.0583 | $0.2712 / $0.0788 | $4.6110 / $1.3396 | 0.0/0.0/0.0 |
| **`stategraph-mcp`** (`62d38ef`) | `RETRIEVE` | 15 | **86.7%** (13/15) | **53.56s / 49.51s** | **70.54s** | **9.1** | **165,425 / 113,772** | 79.6% | 6.7 / 15,331 | **$0.0901 / $0.0628** | **$0.0308 / $0.0252** | **$0.1040 / $0.0356** | **$1.3518 / $0.4625** ($0.0230 L2) | 2.8/0.5/7.1 |
| **`stategraph-mcp`** (`62d38ef`) | `MUTATE` | 15 | 66.7% (10/15) | **42.55s / 32.38s** | **65.22s** | **7.5** | **206,918 / 128,179** | 79.0% | 6.5 / 20,672 | **$0.1098 / $0.0684** | **$0.0363 / $0.0268** | **$0.1647 / $0.0544** | **$1.6468 / $0.5438** ($0.0310 L2) | 4.3/1.5/4.9 |

> **Quota-Aborted Infra Note (`429 RESOURCE_EXHAUSTED` Daily RPD Limit):** On the final 2 of 30 `stategraph-mcp` runs (`tpl 242` `tid=457` after 9 turns / `165.0s` retry wait, and `tpl 245` `tid=116` after 22 turns / `134.1s` retry wait), the shared `GEMINI_API_KEY` hit Google's Tier-1 daily limit (`GenerateRequestsPerDayPerProjectPerModel = 10,000/day` for `gemini-3.8-flash`, `retryDelay: 11275s`–`11376s`). Both runs are counted strictly as `FAIL` in every headline table above. Because early 429 aborts cut off turns before completion (which reduces `stategraph-mcp` all-30 token/cost totals while penalizing SR and inflating `retry_wait_s` to `594.63s` total across 18 runs vs Playwright `272.11s` / 13 runs and DevTools `175.02s` / 8 runs), Section 3 reports the exact **matched apples-to-apples `Exec-28` (`ex-116,457`)** and **`Ex-116` (`n=29`)** slices computed identically across all 3 MCPs.

---

## 2. Exact Delta vs Audited Baseline (`stategraph-mcp@e037824 → 62d38ef`)

`62d38ef` delivered a **major efficiency and Layer 1 replay breakthrough** (including the first-ever `A=0` Pure-L1/L2 WebArena `MUTATE` replays!), cutting total tokens by **−37.4%**, total uncached spend by **−36.6%**, total 90%-cached spend by **−23.1%**, and Cost/Pass by **−22.8% unc / −6.4% cach** — **but suffered a −16.7 pp SR regression (`93.3% → 76.7%`)** concentrated entirely in `MUTATE` (`100.0% → 66.7%`: 4 genuine Magento KnockoutJS/CDP regressions + 1 daily RPD 429 abort on `tid=457`).

| Metric | `e037824` Overall (`n=30`) | `62d38ef` Overall (`n=30`) | Delta | `e037824` Warm (`n=24`) | `62d38ef` Warm (`n=24`) | Warm Delta |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Pass Rate (SR)** | **93.3%** (28/30) | 76.7% (23/30) | **−16.7 pp** | **91.7%** (22/24) | 70.8% (17/24) | **−20.8 pp** |
| **Cold (Run 1) SR** | 100.0% (6/6) | **100.0%** (6/6) | +0.0 pp | — | — | — |
| **RETRIEVE SR (`n=15`)** | 86.7% (13/15) | **86.7%** (13/15) | +0.0 pp | — | — | — |
| **MUTATE SR (`n=15`)** | **100.0%** (15/15) | 66.7% (10/15) | **−33.3 pp** | — | — | — |
| **Avg / Med Wall (s)** | 56.07s / 42.35s | **48.06s** / 43.22s | **−14.3%** / +2.1% | 57.19s / 40.04s | **48.46s** / 42.80s | **−15.3%** / +6.9% |
| **Raw Wall incl. Retry (s)** | 68.30s | **67.88s** | **−0.6%** | 70.66s | 73.10s | +3.5% |
| **Avg LLM Calls** | 9.83 | **8.30** | **−15.6%** | 10.00 | **8.21** | **−17.9%** |
| **Avg / Med Input Tok** | 297,525 / 125,274 | **186,172 / 117,620** | **−37.4%** / −6.1% | 315,596 / 114,156 | **188,489 / 113,872** | **−40.3%** / −0.2% |
| **Total Uncached Cost** | $4.7268 ($0.1576/t) | **$2.9986** ($0.1000/t) | **−36.6%** | $4.0094 ($0.1671/t) | **$2.4315** ($0.1013/t) | **−39.4%** |
| **Total 90% Cached Cost** | $1.3083 ($0.0436/t) | **$1.0063** ($0.0335/t) | **−23.1%** | $1.0724 ($0.0447/t) | **$0.8095** ($0.0337/t) | **−24.5%** |
| **Cost/Pass (0% / 90%)** | $0.1688 / $0.0467 | **$0.1304 / $0.0438** | **−22.8% / −6.4%** | $0.1822 / $0.0487 | **$0.1430 / $0.0476** | **−21.5% / −2.3%** |
| **Total Layer 2 Cost** | $0.0742 (7.9 calls) | **$0.0540** (6.6 calls) | **−27.3%** | $0.0618 (7.7 calls) | **$0.0440** (6.2 calls) | **−28.8%** |
| **Avg G / D / A** | 2.80 / 1.13 / 7.30 | **3.53 / 1.00 / 6.00** | **+0.73 G / −1.30 A** | 3.50 / 1.00 / 7.46 | **4.42 / 0.92 / 5.83** | **+0.92 G / −1.63 A** |
| **Warm `A=0` Pure-L1/L2** | 0/24 (0.0%) | **2/24 (8.3%)** | **+2 first-ever `A=0`** | 0/24 | **2/24** | **+2** |

### Per-Template Delta (`e037824 → 62d38ef`)

| Tpl | Name | Type | `e037824` Pass | `62d38ef` Pass | Wall (`e037824 → 62d38ef`) | LLM | Input Tok | Cost 0% / 90% (`e037824 → 62d38ef`) | Avg G/D/A |
| ---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 242 | `disable_product` | MUTATE | **5/5** | 2/5 *(1× 429)* | 93.85s → **67.70s** | 12.8 → **11.8** | 642,881 → **501,629** | $0.3356/$0.0897 → **$0.2628/$0.0778** | 3.4/2.4/9.2 → 3.8/2.0/8.6 |
| 245 | `reviews_low_rating_nicknames` | RETRIEVE | 3/5 | 3/5 *(1× 429)* | 90.26s → **71.81s** | 18.2 → **12.0** | 758,166 → **277,598** | $0.3935/$0.0795 → **$0.1480/$0.0423** | 2.4/0.2/15.4 → 3.0/0.2/9.8 |
| 257 | `cancel_order` | MUTATE | **5/5** | **5/5** | 34.93s → **23.75s** | 6.8 → **4.2** | 123,816 → **64,965** | $0.0674/$0.0261 → **$0.0355/$0.0160** | 5.0/1.4/4.0 → **4.0/1.2/1.8** |
| 275 | `change_cms_page_title` | MUTATE | **5/5** | 3/5 | 46.74s → **36.21s** | 8.6 → **6.4** | 97,114 → **54,161** | $0.0536/$0.0206 → **$0.0311/$0.0150** | 2.8/0.8/6.4 → **5.0/1.2/4.2** |
| 288 | `reviews_mention_term` | RETRIEVE | **5/5** | **5/5** | **36.12s** → 52.10s | **6.8** → 9.6 | **81,915** → 166,976 | **$0.0465/$0.0195** → $0.0910/$0.0305 | 1.6/0.2/5.4 → 3.8/0.6/10.2 |
| 364 | `customer_by_phone` | RETRIEVE | **5/5** | **5/5** | **34.51s** → 36.76s | 5.8 → 5.8 | 81,257 → **51,702** | $0.0487/$0.0262 → **$0.0313/$0.0197** | 1.6/1.8/3.4 → **1.6/0.8/1.4** |

---

## 3. Verified Multipliers & Apples-to-Apples Sensitivity Slices

| Comparison (`stategraph-mcp@62d38ef`) | Slice | SG SR vs Baseline SR | Wall Avg / Med (Raw) | LLM Calls | Input Tok Avg / Med | Cost 0% Avg / Med | Cost 90% Avg / Med | Cost/Pass 0% / 90% |
| :--- | :--- | :---: | :---: | ---: | :---: | :---: | :---: | :---: |
| vs `playwright-mcp` | **Overall (`n=30`)** | 76.7% vs 76.7% | **1.91× / 1.94×** (1.48×) | **2.70×** | **1.92× / 3.12×** | **1.87× / 2.96×** | **1.64× / 2.30×** | **1.87× / 1.64×** |
| vs `chrome-devtools-mcp` | **Overall (`n=30`)** | 76.7% vs 83.3% | **1.93× / 1.77×** (1.45×) | **2.62×** | **3.42× / 4.35×** | **3.28× / 4.07×** | **2.28× / 2.72×** | **3.02× / 2.09×** |
| vs `playwright-mcp` | **Cold Run 1 (`n=6`)** | 100.0% vs 100.0% | **2.09× / 1.82×** (2.22×) | **2.42×** | **1.78× / 3.05×** | **1.75× / 2.96×** | **1.60× / 2.21×** | **1.75× / 1.60×** |
| vs `chrome-devtools-mcp` | **Cold Run 1 (`n=6`)** | 100.0% vs 100.0% | **1.89× / 1.72×** (2.04×) | **2.37×** | **2.70× / 3.91×** | **2.62× / 3.73×** | **1.91× / 2.34×** | **2.62× / 1.91×** |
| vs `playwright-mcp` | **Warm Runs 2–5 (`n=24`)** | 70.8% vs 70.8% | **1.86× / 1.86×** (1.37×) | **2.78×** | **1.95× / 3.20×** | **1.90× / 2.97×** | **1.65× / 2.32×** | **1.90× / 1.65×** |
| vs `chrome-devtools-mcp` | **Warm Runs 2–5 (`n=24`)** | 70.8% vs 79.2% | **1.94× / 1.79×** (1.36×) | **2.69×** | **3.59× / 4.49×** | **3.44× / 4.16×** | **2.37× / 2.74×** | **3.08× / 2.12×** |
| vs `playwright-mcp` | **Matched `Exec-28` (`ex-116,457`)** | 82.1% vs 82.1% | **2.07× / 1.96×** (1.85×) | **2.81×** | **2.18× / 2.89×** | **2.11× / 2.74×** | **1.79× / 2.20×** | **2.11× / 1.79×** |
| vs `chrome-devtools-mcp` | **Matched `Exec-28` (`ex-116,457`)** | 82.1% vs 85.7% | **2.04× / 1.69×** (1.76×) | **2.74×** | **3.92× / 4.32×** | **3.74× / 4.00×** | **2.47× / 2.50×** | **3.58× / 2.37×** |
| vs `playwright-mcp` | **Matched Warm `Exec-22` (`ex-116,457`)** | 77.3% vs 77.3% | **2.07× / 1.92×** (1.76×) | **2.93×** | **2.30× / 3.06×** | **2.22× / 2.81×** | **1.84× / 2.17×** | **2.22× / 1.84×** |
| vs `chrome-devtools-mcp` | **Matched Warm `Exec-22` (`ex-116,457`)** | 77.3% vs 81.8% | **2.09× / 1.75×** (1.70×) | **2.86×** | **4.31× / 4.79×** | **4.09× / 4.34×** | **2.64× / 2.63×** | **3.86× / 2.49×** |

- **Matched `Exec-28` (`ex-116,457`) exact numbers:** `stategraph-mcp@62d38ef` **82.1% (23/28)**, **43.68s avg / 42.80s med** (`54.24s` raw), **7.79** LLM calls, **158,129 avg / 110,024 med** tok, **$0.0853 unc / $0.0300 cach** (`$0.1038 / $0.0365` Cost/Pass) vs matched `playwright-mcp` (`82.1% 23/28`, `90.50s / 83.72s`, `21.86` LLM, `344,010` tok, `$0.1801 / $0.0536`) and matched `chrome-devtools-mcp` (`85.7% 24/28`, `89.16s / 72.45s`, `21.36` LLM, `620,190` tok, `$0.3189 / $0.0741`).
- **Matched `Ex-116` (`n=29`) outlier sensitivity:** `tid=116` alone consumed `899,819` input tok (**16.1%** of `stategraph-mcp`'s 30-task tokens) and `$0.4709` (**15.7%** of uncached spend; `$0.1117` / **11.1%** of 90%-cached spend). On matched `Ex-116` (`n=29`), `stategraph-mcp` averages **44.08s** (`42.91s` med), **7.83** LLM, **161,563** tok, **$0.0872 unc / $0.0308 cach** (**2.04× / 2.01×** faster and **2.08× / 3.64×** cheaper uncached vs matched PW/CDT).
- **Layer 2 (`gemini-decision-1`) total spend:** `$0.0540` across all 30 runs (`$0.0018`/task = **1.80%** of uncached `$2.9986` / **5.37%** of 90%-cached `$1.0063`).

---

## 4. First-Ever Zero-Agent (`A=0`) WebArena Breakthroughs

On `e037824`, **0/24** warm runs completed without Layer 3 `act` intervention (`A=2..33`). On `62d38ef`, **22/24** warm runs executed Layer 1 replay (`G=2..8`, avg `4.42`), and **2 warm `MUTATE` runs + 1 cold `RETRIEVE` run completed with `A=0` (zero Layer 3 `act` calls)** — all 100% non-coincidental on unseen parameterized entities:

| Task | Regime | `stategraph-mcp@62d38ef` | Matched `playwright-mcp` | Matched `chrome-devtools-mcp` | Verified Multipliers (vs PW / vs CDT) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`tpl 257` `tid=474`** (`Cancel order 305`) | **Warm Run 5 · Pure Layer 1 (`G:7/D:0/A:0`, `0` L2 tok)** | **PASS · 14.20s · 2 LLM · 6,621 tok · `$0.0040` unc / `$0.0031` cach** (`51` HAR, 1 `run()` call) | PASS · 82.96s · 20 LLM · 425,944 tok · `$0.2193` / `$0.0607` | PASS · 48.30s · 16 LLM · 460,202 tok · `$0.2333` / `$0.0603` | **5.84× / 3.40×** wall · **10.0× / 8.0×** LLM · **64.3× / 69.5×** tok · **55.2× / 58.7× unc** (**19.9× / 19.8× cach**) |
| **`tpl 275` `tid=490`** (`"About us" → "Secret"`) | **Warm Run 5 · L1+L2 (`G:8/D:1/A:0`, `1,884` L2 tok)** | **PASS · 16.61s · 2 LLM · 5,233 tok · `$0.0038` unc & cach** (`85` HAR, 1 `run()` call) | PASS · 62.56s · 19 LLM · 133,583 tok · `$0.0700` / `$0.0305` | PASS · 70.37s · 22 LLM · 396,530 tok · `$0.2031` / `$0.0518` | **3.77× / 4.24×** wall · **9.5× / 11.0×** LLM · **25.5× / 75.8×** tok · **18.6× / 54.0× unc** (**8.1× / 13.8× cach**) |
| **`tpl 364` `tid=208`** (`+1 2058812302`) | **Cold Run 1 · Pure L2 (`G:0/D:2/A:0`, `6,531` L2 tok)** | **PASS · 27.07s · 3 LLM · 28,455 tok · `$0.0165` unc / `$0.0113` cach** (`46` HAR) | PASS · 89.14s · 17 LLM · 419,913 tok · `$0.2165` / `$0.0548` | PASS · 44.25s · 13 LLM · 220,823 tok · `$0.1152` / `$0.0378` | **3.29× / 1.63×** wall · **5.7× / 4.3×** LLM · **14.8× / 7.8×** tok · **13.1× / 7.0× unc** (**4.8× / 3.3× cach**) |

---

## 5. Honest Root-Cause Analysis of All 7 Failures (`stategraph-mcp@62d38ef`)

Every single failure has an exact trace & `NetworkEventEvaluator` diagnosis:

1. **Magento Toggle Switch / CDP Click Regressions on `tpl 242` (`disable_product`, dropped `5/5 → 2/5`):**
   - **`tid=455`** (`Helios Endurance Tank`, `G:3/D:2/A:5`, `148` HAR) and **`tid=456`** (`Cora Pant`, `G:8/D:2/A:8`, `194` HAR): Both navigated to the exact right product edit pages (`id/676` and `id/1840`), clicked the `Enable Product` toggle (`index: 20`), clicked `Save` (`index: 16`), and emitted valid `POST /admin/catalog/product/save/id/{676,1840}/...` requests — **but both POST payloads had `"product[status]": "1"` (Enabled) instead of `"2"` (Disabled)**!
   - *Root cause in `62d38ef` (`driver/browser.js` + `driver/chrome.go`)*: `62d38ef` switched element clicks to CDP `locate_point` + `clickAt` using `clickTarget(el)` for hidden checkboxes (`admin__actions-switch-checkbox` → sibling `<label class="admin__actions-switch-label">`). Even on Cold `tid=453`, the agent had to click the toggle twice before it registered; on `tid=455` (`t5:click(20)` + `t7:steps=[click(20), click(16)]`) and `tid=456` (`t10:steps=[click(20), click(16)]`, clicked only once!), batched CDP click + Save left Magento's KnockoutJS `product[status]` observable at `"1"`. (Note `exp_low_risk_webarena` on `7975eb9` also saw `tpl 242` regress from `5/5 → 4/5` on `tid=457`.)
2. **Magento KnockoutJS Input `change` / Replay Regressions on `tpl 275` (`change_cms_page_title`, dropped `5/5 → 3/5`):**
   - **`tid=488`** (`Home Page` → `"This is the home page!! Leave here!!"`, `G:7/D:2/A:1`, `86` HAR): `t0:run` replayed 7 graph steps + 2 L2 steps and submitted `POST /admin/cms/page/save/back/edit` for the exact right page (`page_id: "2"`) — **but with `"title": "Home Page"` unchanged!** Unlike `e037824`'s `change(el, input)` (which explicitly dispatched both `input` and `change` events), `62d38ef`'s CDP `typeText` (`driver/chrome.go:480-516`) uses `Backspace` + `Input.insertText` + last-char `keyDown`/`keyUp` without dispatching `change`/`blur`, which Magento 2's KnockoutJS default `value` binding requires before form submit (or Layer 1 skipped the title overwrite on `G=7` vs `tid=490`'s passing `G=8`).
   - **`tid=489`** (`Privacy Policy` → `"No privacy policy is needed in this dystopian world"`, `G:5/D:2/A:9`, `53` HAR): After `t0:run` paused at `G:5/D:2`, the agent clicked coordinates (`x:0.22,y:0.75`, `x:0.92,y:0.76`) and typed `new_title` on `index:35` without ever completing the `POST /cms/page/save/back/edit` submission (`NetworkEventEvaluator actual: []`).
3. **Gemini Tier-1 Daily 10,000 RPD Quota Aborts (`2/30` runs — Infra):**
   - **`tpl 242` `tid=457`** (`Karmen yoga pants`, `G:4/D:1/A:8`, `9` LLM, `165.0s` retry wait): Aborted mid-task with `429 RESOURCE_EXHAUSTED` (`GenerateRequestsPerDayPerProjectPerModel = 10,000`, `retryDelay: 11275s`). Passed on `e037824`.
   - **`tpl 245` `tid=116`** (`tanks products`, `G:0/D:0/A:23`, `22` LLM, `134.1s` retry wait): Aborted at turn 22 with `429 RESOURCE_EXHAUSTED` (`retryDelay: 11376s`). Also `0/3` across all MCPs (`max_turns=35` on PW, CDT, and `stategraph-mcp@e037824`).
4. **Universal `0/3` Benchmark Task (`1/30` runs):**
   - **`tpl 245` `tid=115`** (`Chloe tank`, expected `NOT_FOUND_ERROR`, `G:4/D:0/A:4`): Returned `["Teofila"]` by matching `"Chloe Compete Tank"`. **0/3 MCPs passed** once the `{"type": "null"}` schema oracle leak was removed.

---

## 6. SQLite Graph & Zero-PII Audit (`6` DBs, `132` States, `205` Transitions, `116` Checked Literals)

- **Verified clean across all 6/6 DBs:**
  - `states.name`: **`["localhost"]` on 6/6 templates** (**0** URL path slugs or path hashes).
  - `|opt:` plaintext leaks: **0/6 templates** (`tpl 245` recorded `1` hashed `|opth:` locator and `0` plaintext `|opt:` locators).
  - Emails & phone numbers: **0** email hits, **0** phone hits across all 6 DBs.
  - Entity-free `goals.name`: **0** entity leaks across all 6 DBs (`disable_product`, `get_product_reviews`, `cancel_order`, `change_cms_title`, `count_reviews_by_keyword`, `search_customer_by_phone`, etc.).
  - Cost & grader invariants: **0/90** per-row uncached or 90%-cached cost errors, **0/90** `cost_cached_usd > cost_usd` violations, **0/90** `score/passed` mismatches, **0/60** baseline row diffs vs audited `HEAD` (`6034774`), minimum passing `har_entries = 23` and `llm_calls = 2` (zero false positives).
- **5/6 templates (`242, 245, 275, 288, 364` — `111/111` checked literals) = `PASS`.**
- **Honest Finding (`tpl 257` — `FAIL` on 5 3-digit Magento order IDs `299, 301, 302, 305, 307`):** Identical known finding from `e037824` — Magento Orders grid row checkboxes embed 3-digit IDs (`#idscheck302` / `[value="302"]`) that survive `SanitizeLocator`'s `\d{5,}` rule in `states.elements` (zero leaks in `goals`, `transitions.goal`, or `states.name`, and zero emails/phones).
