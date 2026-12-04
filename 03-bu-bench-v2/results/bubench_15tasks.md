# Benchmark #3: BU Bench V2.1 Matched MCP Eval

- **Dataset**: Official `BU_Bench_V2.enc` (`sha256: 0c014b056192`, `browser-use/benchmark@77b4df339f`)
- **Calling Agent Model (Matched across all 3 MCPs)**: `gpt-5.4-mini` (`reasoning_effort=none`, `temperature=0.0`, `max_turns=30`)
- **Official Findings Judge**: `gpt-5.6-luna` (`reasoning_effort=xhigh`)
- **Versions**: `stategraph-mcp@62d38ef` (`bin:ef205916d912`), `@playwright/mcp@0.0.86`, `chrome-devtools-mcp@1.13.0`, `Chromium 156.0.8078.79 built on Debian GNU/Linux 13 (trixie)`
- **Cost Accounting**: 100% end-to-end (`gpt-5.4-mini` cached/uncached in + out + `stategraph-mcp` Layer 2 `gemini-decision-1` at `$0.10/1M` input tokens)
- **Tasks Evaluated (15)**: `bu2-002, bu2-003, bu2-005, bu2-008, bu2-009, bu2-012, bu2-014, bu2-015, bu2-020, bu2-022, bu2-024, bu2-028, bu2-032, bu2-033, bu2-037` (all 3 MCPs executed simultaneously in matched Modal batches, no `--merge-from`)

## Cold Pass 1 vs Published Oct 2026 BU Bench V2.1 Baselines

*(Caveat: Published Oct 2026 baselines ran 100 tasks with frontier reasoning agents for 8.3–11.3 min and 42–67.5 calls/task; our matched 3-way eval caps all 3 MCPs identically at `gpt-5.4-mini` `reasoning_effort=none` / `max_turns=30` to isolate MCP efficiency.)*

| Harness / MCP Server | Split | Tasks | Mean Score | Median In Tok | Mean In Tok | Mean Calls | Mean L2 Dec Calls | Mean Cost ($) | Mean Time |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Browser Harness (Browser Use) | Published (`bu2-001..100`) | 100 | 60.4 | 2.1M | — | 42 | — | $0.042 | 9.0 min |
| Playwright MCP (Oct 2026) | Published (`bu2-001..100`) | 100 | 60.0 | 4.4M | — | 57 | — | $0.066 | 8.3 min |
| Chrome DevTools MCP (Oct 2026) | Published (`bu2-001..100`) | 100 | 61.0 | 6.7M | — | 67.5 | — | $0.097 | 8.7 min |
| Vercel agent-browser (Oct 2026) | Published (`bu2-001..100`) | 100 | 56.3 | 3.3M | — | 45 | — | $0.056 | 11.3 min |
| **chrome-devtools-mcp** | Cold Pass 1 (15 tasks) | 15 | 24.1 | 277.3K | 352.3K | 16.4 | 0.0 | $0.0660 | 1.02 min |
| **playwright-mcp** | Cold Pass 1 (15 tasks) | 15 | 24.0 | 71.9K | 106.7K | 17.7 | 0.0 | $0.0230 | 0.65 min |
| **stategraph-mcp** | Cold Pass 1 (15 tasks) | 15 | 24.9 | 44.7K | 51.3K | 5.2 | 3.8 | $0.0256 | 0.47 min |

## Cold (Pass 1) vs Warm Repeat (Pass 2) & Combined Summary

| MCP Server | Pass | Runs | Mean Score | Med In Tok | Avg In Tok | Avg Wall (s) | Avg LLM | Avg Tools | Avg Shots | Avg Dec Calls / Tok | Avg L2 Cost ($) | Avg Total Cost ($) | Avg G/D/A |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | :---: |
| **chrome-devtools-mcp** | Pass 1 (Cold) | 15 | 24.1 | 277,284 | 352,257 | 61.3s | 13.3 | 16.4 | 12.3 | 0.0 / 0 | $0.00000 | $0.0660 | 0.0/0.0/0.0 |
| **chrome-devtools-mcp** | Pass 2 (Warm) | 15 | 20.3 | 205,770 | 228,158 | 76.6s | 10.7 | 14.0 | 10.3 | 0.0 / 0 | $0.00000 | $0.0493 | 0.0/0.0/0.0 |
| **chrome-devtools-mcp** | Combined | 30 | 22.2 | 243,312 | 290,208 | 68.9s | 12.0 | 15.2 | 11.3 | 0.0 / 0 | $0.00000 | $0.0576 | 0.0/0.0/0.0 |
| **playwright-mcp** | Pass 1 (Cold) | 15 | 24.0 | 71,851 | 106,679 | 38.9s | 12.4 | 17.7 | 8.5 | 0.0 / 0 | $0.00000 | $0.0230 | 0.0/0.0/0.0 |
| **playwright-mcp** | Pass 2 (Warm) | 15 | 20.6 | 81,560 | 106,704 | 35.6s | 12.3 | 15.4 | 9.5 | 0.0 / 0 | $0.00000 | $0.0213 | 0.0/0.0/0.0 |
| **playwright-mcp** | Combined | 30 | 22.3 | 80,948 | 106,691 | 37.3s | 12.4 | 16.6 | 9.0 | 0.0 / 0 | $0.00000 | $0.0222 | 0.0/0.0/0.0 |
| **stategraph-mcp** | Pass 1 (Cold) | 15 | 24.9 | 44,683 | 51,337 | 28.0s | 4.3 | 5.2 | 5.0 | 3.8 / 12,684 | $0.00127 | $0.0256 | 0.0/0.1/1.9 |
| **stategraph-mcp** | Pass 2 (Warm) | 15 | 27.7 | 41,150 | 57,353 | 31.4s | 4.7 | 5.5 | 5.1 | 3.7 / 13,251 | $0.00133 | $0.0270 | 0.1/0.3/1.3 |
| **stategraph-mcp** | Combined | 30 | 26.3 | 42,916 | 54,345 | 29.7s | 4.5 | 5.4 | 5.1 | 3.7 / 12,967 | $0.00130 | $0.0263 | 0.0/0.2/1.6 |

### Headline Ratios & Exact Paired Permutation p-values: Pass 1 (Cold)

- **vs `playwright-mcp`**: +0.9 pts score (24.9 vs 24.0, p=0.8398) | **1.39x faster** (28.0s vs 38.9s, p=0.1302) | **2.86x fewer LLM calls** (4.3 vs 12.4) | **2.08x fewer calling in tok** (51,337 vs 106,679, p=0.0101) | **1.67x fewer total L2+L3 in tok** (64,021 vs 106,679, p=0.0396) | **1.11x higher total cost** ($0.0256 vs $0.0230, p=0.5368)
- **vs `chrome-devtools-mcp`**: +0.9 pts score (24.9 vs 24.1, p=0.8281) | **2.19x faster** (28.0s vs 61.3s, p=0.0035) | **3.06x fewer LLM calls** (4.3 vs 13.3) | **6.86x fewer calling in tok** (51,337 vs 352,257, p=0.0001) | **5.50x fewer total L2+L3 in tok** (64,021 vs 352,257, p=0.0001) | **2.57x lower total cost** ($0.0256 vs $0.0660, p=0.0005)

### Headline Ratios & Exact Paired Permutation p-values: Pass 2 (Warm Repeat)

- **vs `playwright-mcp`**: +7.1 pts score (27.7 vs 20.6, p=0.0703) | **1.14x faster** (31.4s vs 35.6s, p=0.6061) | **2.61x fewer LLM calls** (4.7 vs 12.3) | **1.86x fewer calling in tok** (57,353 vs 106,704, p=0.0112) | **1.51x fewer total L2+L3 in tok** (70,603 vs 106,704, p=0.0756) | **1.26x higher total cost** ($0.0270 vs $0.0213, p=0.2639)
- **vs `chrome-devtools-mcp`**: +7.5 pts score (27.7 vs 20.3, p=0.0156) | **2.44x faster** (31.4s vs 76.6s, p=0.0263) | **2.25x fewer LLM calls** (4.7 vs 10.7) | **3.98x fewer calling in tok** (57,353 vs 228,158, p=0.0001) | **3.23x fewer total L2+L3 in tok** (70,603 vs 228,158, p=0.0001) | **1.83x lower total cost** ($0.0270 vs $0.0493, p=0.0005)

### Combined Cost Decomposition (All Runs)

| MCP Server | Runs | Cache Hit % | Uncached In ($) | Cached In ($) | Output ($) | L2 Decision ($) | Total ($) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **chrome-devtools-mcp** | 30 | 85.6% | $0.9414 | $0.5588 | $0.2284 | $0.0000 | $1.7287 |
| **playwright-mcp** | 30 | 87.7% | $0.2953 | $0.2105 | $0.1591 | $0.0000 | $0.6649 |
| **stategraph-mcp** | 30 | 58.8% | $0.5033 | $0.0719 | $0.1750 | $0.0389 | $0.7892 |

## Per-Task Breakdown

| Task | Title | MCP | Pass | Score | Wall (s) | LLM | Tools | Shots | In Tok | Dec Calls/Tok | Cost ($) | G/D/A | CAPTCHA | Note / Error |
| :--- | :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | :---: | :---: | :--- |
| bu2-002 | APAC Beauty Site QA Captures | chrome-devtools-mcp | Cold | 36.0 | 28.9 | 8 | 15 | 13 | 78,671 | 0/0 | $0.0217 | 0/0/0 | no |  |
| bu2-002 | APAC Beauty Site QA Captures | playwright-mcp | Cold | 32.0 | 9.8 | 5 | 4 | 1 | 20,300 | 0/0 | $0.0061 | 0/0/0 | no |  |
| bu2-002 | APAC Beauty Site QA Captures | stategraph-mcp | Cold | 48.0 | 11.9 | 4 | 4 | 4 | 11,740 | 3/4,089 | $0.0068 | 0/0/2 | no |  |
| bu2-002 | APAC Beauty Site QA Captures | chrome-devtools-mcp | Warm | 32.0 | 26.3 | 8 | 15 | 13 | 78,707 | 0/0 | $0.0183 | 0/0/0 | no |  |
| bu2-002 | APAC Beauty Site QA Captures | playwright-mcp | Warm | 36.0 | 30.9 | 13 | 14 | 9 | 75,182 | 0/0 | $0.0168 | 0/0/0 | no |  |
| bu2-002 | APAC Beauty Site QA Captures | stategraph-mcp | Warm | 36.0 | 29.2 | 7 | 15 | 14 | 60,498 | 3/4,630 | $0.0191 | 0/0/2 | no |  |
| bu2-003 | News sites: Modi 14-day briefi | chrome-devtools-mcp | Cold | 8.0 | 24.3 | 7 | 9 | 9 | 79,619 | 0/0 | $0.0219 | 0/0/0 | no |  |
| bu2-003 | News sites: Modi 14-day briefi | playwright-mcp | Cold | 8.0 | 19.2 | 8 | 10 | 7 | 37,138 | 0/0 | $0.0083 | 0/0/0 | no |  |
| bu2-003 | News sites: Modi 14-day briefi | stategraph-mcp | Cold | 8.0 | 22.0 | 5 | 7 | 7 | 33,840 | 2/2,808 | $0.0157 | 0/0/0 | yes | step 1: unusual traffic from your computer; step 2 |
| bu2-003 | News sites: Modi 14-day briefi | chrome-devtools-mcp | Warm | 8.0 | 20.8 | 5 | 7 | 7 | 87,898 | 0/0 | $0.0299 | 0/0/0 | no |  |
| bu2-003 | News sites: Modi 14-day briefi | playwright-mcp | Warm | 20.0 | 20.3 | 8 | 11 | 9 | 53,006 | 0/0 | $0.0130 | 0/0/0 | no |  |
| bu2-003 | News sites: Modi 14-day briefi | stategraph-mcp | Warm | 8.0 | 24.4 | 4 | 6 | 6 | 25,409 | 1/1,428 | $0.0188 | 0/0/0 | yes | step 1: unusual traffic from your computer |
| bu2-005 | Target Frozen Meals Price Capt | chrome-devtools-mcp | Cold | 16.0 | 132.1 | 5 | 4 | 2 | 29,572 | 0/0 | $0.0049 | 0/0/0 | yes | step 4: Press & hold; final_result: captcha/block  |
| bu2-005 | Target Frozen Meals Price Capt | playwright-mcp | Cold | 16.0 | 21.2 | 4 | 3 | 3 | 16,318 | 0/0 | $0.0046 | 0/0/0 | yes | step 2: Press & hold; step 3: px-captcha; final_re |
| bu2-005 | Target Frozen Meals Price Capt | stategraph-mcp | Cold | 16.0 | 11.7 | 2 | 1 | 1 | 5,084 | 0/0 | $0.0036 | 0/0/0 | yes | final_result: captcha/block reported |
| bu2-005 | Target Frozen Meals Price Capt | chrome-devtools-mcp | Warm | 16.0 | 11.5 | 10 | 10 | 8 | 64,153 | 0/0 | $0.0095 | 0/0/0 | no |  |
| bu2-005 | Target Frozen Meals Price Capt | playwright-mcp | Warm | 16.0 | 20.3 | 5 | 4 | 3 | 21,287 | 0/0 | $0.0043 | 0/0/0 | yes | step 2: Press & hold; step 4: px-captcha; final_re |
| bu2-005 | Target Frozen Meals Price Capt | stategraph-mcp | Warm | 16.0 | 10.9 | 2 | 1 | 1 | 5,102 | 0/0 | $0.0024 | 0/0/0 | yes | final_result: captcha/block reported |
| bu2-008 | Rightmove Cardiff Auction Prob | chrome-devtools-mcp | Cold | 12.0 | 53.1 | 23 | 23 | 18 | 955,392 | 0/0 | $0.1432 | 0/0/0 | no |  |
| bu2-008 | Rightmove Cardiff Auction Prob | playwright-mcp | Cold | 12.0 | 75.3 | 20 | 19 | 18 | 136,115 | 0/0 | $0.0241 | 0/0/0 | no |  |
| bu2-008 | Rightmove Cardiff Auction Prob | stategraph-mcp | Cold | 4.0 | 22.5 | 5 | 4 | 4 | 97,295 | 3/20,819 | $0.0422 | 0/0/3 | no |  |
| bu2-008 | Rightmove Cardiff Auction Prob | chrome-devtools-mcp | Warm | 12.0 | 30.7 | 5 | 8 | 7 | 166,665 | 0/0 | $0.0546 | 0/0/0 | no |  |
| bu2-008 | Rightmove Cardiff Auction Prob | playwright-mcp | Warm | 4.0 | 43.0 | 14 | 13 | 8 | 82,911 | 0/0 | $0.0143 | 0/0/0 | no | [REDACTED: judge flagged real-person public contac |
| bu2-008 | Rightmove Cardiff Auction Prob | stategraph-mcp | Warm | 12.0 | 20.1 | 5 | 4 | 4 | 97,216 | 3/20,777 | $0.0410 | 0/0/2 | no |  |
| bu2-009 | GitHub Browser Automation Land | chrome-devtools-mcp | Cold | 42.0 | 37.1 | 14 | 13 | 12 | 277,284 | 0/0 | $0.0547 | 0/0/0 | no |  |
| bu2-009 | GitHub Browser Automation Land | playwright-mcp | Cold | 32.0 | 19.5 | 7 | 12 | 11 | 42,245 | 0/0 | $0.0130 | 0/0/0 | no |  |
| bu2-009 | GitHub Browser Automation Land | stategraph-mcp | Cold | 42.0 | 22.3 | 3 | 7 | 7 | 65,338 | 6/25,066 | $0.0338 | 0/0/0 | no |  |
| bu2-009 | GitHub Browser Automation Land | chrome-devtools-mcp | Warm | 34.0 | 315.2 | 7 | 21 | 11 | 233,105 | 0/0 | $0.0614 | 0/0/0 | no |  |
| bu2-009 | GitHub Browser Automation Land | playwright-mcp | Warm | 20.0 | 16.8 | 10 | 12 | 8 | 53,631 | 0/0 | $0.0108 | 0/0/0 | no |  |
| bu2-009 | GitHub Browser Automation Land | stategraph-mcp | Warm | 42.0 | 23.9 | 2 | 6 | 6 | 31,281 | 6/25,062 | $0.0337 | 0/0/0 | no |  |
| bu2-012 | ByteDance Complete Jobs JSON E | chrome-devtools-mcp | Cold | 6.0 | 53.8 | 31 | 30 | 18 | 781,582 | 0/0 | $0.1210 | 0/0/0 | no |  |
| bu2-012 | ByteDance Complete Jobs JSON E | playwright-mcp | Cold | 20.0 | 21.5 | 14 | 15 | 5 | 196,888 | 0/0 | $0.0386 | 0/0/0 | no |  |
| bu2-012 | ByteDance Complete Jobs JSON E | stategraph-mcp | Cold | 20.0 | 24.2 | 5 | 4 | 4 | 44,683 | 4/11,403 | $0.0184 | 0/0/3 | no |  |
| bu2-012 | ByteDance Complete Jobs JSON E | chrome-devtools-mcp | Warm | 20.0 | 35.8 | 15 | 14 | 10 | 327,689 | 0/0 | $0.0574 | 0/0/0 | no |  |
| bu2-012 | ByteDance Complete Jobs JSON E | playwright-mcp | Warm | 14.0 | 16.0 | 11 | 10 | 4 | 81,560 | 0/0 | $0.0165 | 0/0/0 | no |  |
| bu2-012 | ByteDance Complete Jobs JSON E | stategraph-mcp | Warm | 20.0 | 20.1 | 6 | 5 | 5 | 60,953 | 4/11,369 | $0.0243 | 0/0/3 | no |  |
| bu2-014 | LinkedIn Salesforce Netherland | chrome-devtools-mcp | Cold | 16.0 | 187.5 | 9 | 12 | 9 | 153,889 | 0/0 | $0.0338 | 0/0/0 | yes | step 10: unusual traffic from your computer; step  |
| bu2-014 | LinkedIn Salesforce Netherland | playwright-mcp | Cold | 16.0 | 10.9 | 6 | 6 | 1 | 44,400 | 0/0 | $0.0106 | 0/0/0 | no |  |
| bu2-014 | LinkedIn Salesforce Netherland | stategraph-mcp | Cold | 16.0 | 10.6 | 3 | 2 | 2 | 7,725 | 1/490 | $0.0041 | 0/0/0 | no |  |
| bu2-014 | LinkedIn Salesforce Netherland | chrome-devtools-mcp | Warm | 16.0 | 120.2 | 9 | 10 | 6 | 154,226 | 0/0 | $0.0302 | 0/0/0 | no |  |
| bu2-014 | LinkedIn Salesforce Netherland | playwright-mcp | Warm | 16.0 | 21.8 | 12 | 16 | 12 | 149,356 | 0/0 | $0.0317 | 0/0/0 | no |  |
| bu2-014 | LinkedIn Salesforce Netherland | stategraph-mcp | Warm | 16.0 | 13.5 | 4 | 3 | 3 | 11,544 | 2/980 | $0.0045 | 0/0/0 | yes | [REDACTED: judge flagged real-person public contac |
| bu2-015 | CH/PL Senior Media Careers Coh | chrome-devtools-mcp | Cold | 30.0 | 28.8 | 14 | 14 | 12 | 273,160 | 0/0 | $0.0494 | 0/0/0 | no |  |
| bu2-015 | CH/PL Senior Media Careers Coh | playwright-mcp | Cold | 26.0 | 22.1 | 9 | 10 | 3 | 59,292 | 0/0 | $0.0128 | 0/0/0 | no |  |
| bu2-015 | CH/PL Senior Media Careers Coh | stategraph-mcp | Cold | 44.0 | 20.8 | 3 | 4 | 4 | 34,755 | 2/6,834 | $0.0226 | 0/0/0 | no |  |
| bu2-015 | CH/PL Senior Media Careers Coh | chrome-devtools-mcp | Warm | 16.0 | 102.5 | 4 | 5 | 2 | 43,172 | 0/0 | $0.0142 | 0/0/0 | no |  |
| bu2-015 | CH/PL Senior Media Careers Coh | playwright-mcp | Warm | 16.0 | 22.5 | 12 | 12 | 10 | 110,540 | 0/0 | $0.0198 | 0/0/0 | no |  |
| bu2-015 | CH/PL Senior Media Careers Coh | stategraph-mcp | Warm | 44.0 | 17.3 | 2 | 2 | 2 | 30,669 | 2/19,114 | $0.0258 | 0/0/0 | no |  |
| bu2-020 | Docebo Manufacturing Story ROI | chrome-devtools-mcp | Cold | 59.0 | 49.7 | 18 | 22 | 18 | 739,156 | 0/0 | $0.1483 | 0/0/0 | no |  |
| bu2-020 | Docebo Manufacturing Story ROI | playwright-mcp | Cold | 59.0 | 43.1 | 18 | 21 | 14 | 159,736 | 0/0 | $0.0308 | 0/0/0 | no |  |
| bu2-020 | Docebo Manufacturing Story ROI | stategraph-mcp | Cold | 24.0 | 26.4 | 6 | 5 | 4 | 91,995 | 5/21,804 | $0.0339 | 0/1/3 | no |  |
| bu2-020 | Docebo Manufacturing Story ROI | chrome-devtools-mcp | Warm | 34.0 | 164.0 | 15 | 18 | 17 | 540,961 | 0/0 | $0.0901 | 0/0/0 | no |  |
| bu2-020 | Docebo Manufacturing Story ROI | playwright-mcp | Warm | 56.0 | 56.4 | 12 | 19 | 16 | 80,335 | 0/0 | $0.0251 | 0/0/0 | no |  |
| bu2-020 | Docebo Manufacturing Story ROI | stategraph-mcp | Warm | 44.0 | 43.5 | 6 | 6 | 5 | 98,790 | 8/33,054 | $0.0411 | 0/2/4 | no |  |
| bu2-022 | Smart-Ring Gold Catalogue and  | chrome-devtools-mcp | Cold | 6.0 | 71.2 | 10 | 21 | 18 | 147,620 | 0/0 | $0.0485 | 0/0/0 | no |  |
| bu2-022 | Smart-Ring Gold Catalogue and  | playwright-mcp | Cold | 18.0 | 49.4 | 17 | 41 | 5 | 190,039 | 0/0 | $0.0408 | 0/0/0 | no |  |
| bu2-022 | Smart-Ring Gold Catalogue and  | stategraph-mcp | Cold | 6.0 | 23.7 | 3 | 4 | 4 | 18,826 | 1/1,366 | $0.0195 | 0/0/0 | no |  |
| bu2-022 | Smart-Ring Gold Catalogue and  | chrome-devtools-mcp | Warm | 6.0 | 82.6 | 8 | 15 | 11 | 130,687 | 0/0 | $0.0558 | 0/0/0 | no |  |
| bu2-022 | Smart-Ring Gold Catalogue and  | playwright-mcp | Warm | 6.0 | 31.4 | 16 | 26 | 9 | 278,832 | 0/0 | $0.0427 | 0/0/0 | no |  |
| bu2-022 | Smart-Ring Gold Catalogue and  | stategraph-mcp | Warm | 6.0 | 25.5 | 8 | 7 | 7 | 77,237 | 7/16,102 | $0.0332 | 0/1/1 | no |  |
| bu2-024 | Eight-Company Technician Hirin | chrome-devtools-mcp | Cold | 20.0 | 40.1 | 11 | 24 | 14 | 398,821 | 0/0 | $0.0672 | 0/0/0 | yes | [REDACTED: judge flagged real-person public contac |
| bu2-024 | Eight-Company Technician Hirin | playwright-mcp | Cold | 32.0 | 61.3 | 24 | 47 | 18 | 215,338 | 0/0 | $0.0356 | 0/0/0 | no |  |
| bu2-024 | Eight-Company Technician Hirin | stategraph-mcp | Cold | 38.0 | 69.2 | 3 | 15 | 15 | 64,081 | 14/32,208 | $0.0513 | 0/0/8 | no |  |
| bu2-024 | Eight-Company Technician Hirin | chrome-devtools-mcp | Warm | 26.0 | 79.6 | 28 | 27 | 18 | 535,846 | 0/0 | $0.0755 | 0/0/0 | no |  |
| bu2-024 | Eight-Company Technician Hirin | playwright-mcp | Warm | 20.0 | 71.7 | 22 | 35 | 18 | 217,329 | 0/0 | $0.0461 | 0/0/0 | no | [REDACTED: judge flagged real-person public contac |
| bu2-024 | Eight-Company Technician Hirin | stategraph-mcp | Warm | 50.0 | 128.7 | 7 | 12 | 10 | 122,451 | 7/15,562 | $0.0376 | 0/0/1 | no |  |
| bu2-028 | Dice Tallahassee On-Site Tech  | chrome-devtools-mcp | Cold | 20.0 | 24.9 | 11 | 10 | 8 | 367,831 | 0/0 | $0.0671 | 0/0/0 | no |  |
| bu2-028 | Dice Tallahassee On-Site Tech  | playwright-mcp | Cold | 34.0 | 87.1 | 24 | 23 | 18 | 184,401 | 0/0 | $0.0306 | 0/0/0 | no |  |
| bu2-028 | Dice Tallahassee On-Site Tech  | stategraph-mcp | Cold | 20.0 | 19.4 | 3 | 2 | 2 | 31,608 | 1/7,191 | $0.0224 | 0/0/0 | no |  |
| bu2-028 | Dice Tallahassee On-Site Tech  | chrome-devtools-mcp | Warm | 20.0 | 27.1 | 9 | 9 | 7 | 253,518 | 0/0 | $0.0603 | 0/0/0 | no |  |
| bu2-028 | Dice Tallahassee On-Site Tech  | playwright-mcp | Warm | 20.0 | 23.4 | 12 | 11 | 7 | 71,949 | 0/0 | $0.0155 | 0/0/0 | no |  |
| bu2-028 | Dice Tallahassee On-Site Tech  | stategraph-mcp | Warm | 20.0 | 12.3 | 3 | 2 | 2 | 31,596 | 1/7,191 | $0.0182 | 0/0/0 | no |  |
| bu2-032 | Contracts Finder Energy Opport | chrome-devtools-mcp | Cold | 18.0 | 56.9 | 13 | 12 | 11 | 348,048 | 0/0 | $0.0649 | 0/0/0 | no |  |
| bu2-032 | Contracts Finder Energy Opport | playwright-mcp | Cold | 18.0 | 29.9 | 5 | 6 | 2 | 20,208 | 0/0 | $0.0048 | 0/0/0 | no |  |
| bu2-032 | Contracts Finder Energy Opport | stategraph-mcp | Cold | 18.0 | 52.4 | 8 | 7 | 6 | 68,074 | 6/11,555 | $0.0250 | 0/0/6 | no |  |
| bu2-032 | Contracts Finder Energy Opport | chrome-devtools-mcp | Warm | 18.0 | 30.4 | 11 | 10 | 7 | 205,770 | 0/0 | $0.0426 | 0/0/0 | no |  |
| bu2-032 | Contracts Finder Energy Opport | playwright-mcp | Warm | 18.0 | 103.3 | 19 | 19 | 13 | 180,377 | 0/0 | $0.0301 | 0/0/0 | no |  |
| bu2-032 | Contracts Finder Energy Opport | stategraph-mcp | Warm | 18.0 | 16.3 | 5 | 4 | 4 | 41,150 | 4/9,485 | $0.0194 | 0/0/5 | no |  |
| bu2-033 | Little Things ME Pokémon Bloke | chrome-devtools-mcp | Cold | 50.0 | 83.0 | 15 | 28 | 18 | 546,309 | 0/0 | $0.1184 | 0/0/0 | yes | step 28: hCaptcha; final_result: captcha/block rep |
| bu2-033 | Little Things ME Pokémon Bloke | playwright-mcp | Cold | 33.0 | 91.3 | 14 | 39 | 18 | 205,913 | 0/0 | $0.0677 | 0/0/0 | no |  |
| bu2-033 | Little Things ME Pokémon Bloke | stategraph-mcp | Cold | 28.0 | 47.4 | 5 | 6 | 6 | 112,402 | 5/26,142 | $0.0424 | 0/0/1 | no |  |
| bu2-033 | Little Things ME Pokémon Bloke | chrome-devtools-mcp | Warm | 42.0 | 71.1 | 9 | 25 | 18 | 262,826 | 0/0 | $0.0888 | 0/0/0 | no | [REDACTED: judge flagged real-person public contac |
| bu2-033 | Little Things ME Pokémon Bloke | playwright-mcp | Warm | 25.0 | 41.8 | 10 | 21 | 12 | 90,429 | 0/0 | $0.0217 | 0/0/0 | no |  |
| bu2-033 | Little Things ME Pokémon Bloke | stategraph-mcp | Warm | 54.0 | 70.9 | 6 | 7 | 6 | 144,296 | 5/29,511 | $0.0719 | 0/0/2 | no |  |
| bu2-037 | The Souled Store MEN 50-Item S | chrome-devtools-mcp | Cold | 22.0 | 47.7 | 10 | 9 | 4 | 106,903 | 0/0 | $0.0247 | 0/0/0 | no |  |
| bu2-037 | The Souled Store MEN 50-Item S | playwright-mcp | Cold | 4.0 | 22.2 | 11 | 10 | 4 | 71,851 | 0/0 | $0.0166 | 0/0/0 | no |  |
| bu2-037 | The Souled Store MEN 50-Item S | stategraph-mcp | Cold | 42.0 | 35.4 | 7 | 6 | 5 | 82,612 | 4/18,484 | $0.0428 | 0/0/3 | no |  |
| bu2-037 | The Souled Store MEN 50-Item S | chrome-devtools-mcp | Warm | 4.0 | 30.5 | 17 | 16 | 12 | 337,152 | 0/0 | $0.0504 | 0/0/0 | no |  |
| bu2-037 | The Souled Store MEN 50-Item S | playwright-mcp | Warm | 22.0 | 14.8 | 9 | 8 | 4 | 53,836 | 0/0 | $0.0115 | 0/0/0 | no |  |
| bu2-037 | The Souled Store MEN 50-Item S | stategraph-mcp | Warm | 30.0 | 13.6 | 4 | 3 | 2 | 22,096 | 2/4,498 | $0.0136 | 1/1/0 | no |  |

## Skipped CAPTCHA / Anti-Bot Gated Tasks Across `bu2-001..037` (Never Bypassed)

Pre-flight Modal headless Chromium reachability probes (plus full smoke verification on `bu2-001`, `0.0/100` across all 3 MCPs) documented every skipped task in `bu2-001..037`:

### Skipped from `bu2-001..015` (7 tasks)

- `bu2-001`: Walmart — PerimeterX 'Robot or human?' press-and-hold CAPTCHA (verified in smoke: 0.0 across all 3 MCPs)
- `bu2-004`: Home Depot Pro — HTTP 403 Akamai Error Page on headless Chromium
- `bu2-006`: H&M Singapore — HTTP 403 Akamai Access Denied on headless Chromium
- `bu2-007`: Walmart — PerimeterX 'Robot or human?' press-and-hold CAPTCHA
- `bu2-010`: Zillow — HTTP 403 PerimeterX 'Press & Hold' Access Denied
- `bu2-011`: Amazon — Bot-block error page ('Sorry! Something went wrong!') on headless Chromium
- `bu2-013`: Apartments.com — HTTP 403 Akamai Access Denied on headless Chromium

### Skipped from `bu2-016..036` (15 tasks)

- `bu2-016`: Google Trends — HTTP 429 Too Many Requests on Modal headless Chromium
- `bu2-017`: CWJobs — HTTP 403 Akamai Access Denied on Modal headless Chromium
- `bu2-018`: Adidas Japan — HTTP 403 Access Denied on Modal headless Chromium
- `bu2-019`: eBay UK — HTTP 403 Error Page on Modal headless Chromium
- `bu2-021`: Progressive Careers — HTTP 403 Cloudflare 'Just a moment...' challenge
- `bu2-023`: Redfin — HTTP 429 'Are You a Robot?' CAPTCHA challenge
- `bu2-025`: Product Hunt — HTTP 403 Cloudflare 'Just a moment...' challenge
- `bu2-026`: Walmart — PerimeterX 'Robot or human?' press-and-hold CAPTCHA
- `bu2-027`: Etsy — HTTP 403 bot-block on Modal headless Chromium
- `bu2-029`: StreetEasy — HTTP 403 PerimeterX 'Press & Hold' Access Denied
- `bu2-030`: AutoTrader — 'Autotrader - page unavailable' geo/bot block on Modal headless Chromium
- `bu2-031`: Kalshi — HTTP 429 Vercel Security Checkpoint on Modal headless Chromium
- `bu2-034`: Toronto 9-platform rental sweep — omitted from initial 30-URL pre-flight probe (kijiji.ca returned HTTP 200 on follow-up probe); kept fixed 15-task set for consistency
- `bu2-035`: NBA Games — HTTP 403 Akamai Access Denied on Modal headless Chromium
- `bu2-036`: Visa Investor Relations — HTTP 403 Cloudflare 'Just a moment...' challenge

## StateGraph SQLite PII Audit

- Audited 15 task DBs: `64` states, `45` transitions, `11` goals, **`0` PII hits**, **`0` URL path slug leaks**, **`0` plaintext `|opt:` leaks**.
