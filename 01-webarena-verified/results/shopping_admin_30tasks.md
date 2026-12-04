# Benchmark #1: WebArena-Verified (`shopping_admin`) Head-to-Head

- **Model (identical calling agent across all 3 MCPs):** `gemini-3.8-flash` (`$0.50/1M in, $3.00/1M out+thoughts`; `cost_cached_usd` applies 90% Gemini implicit-cache discount `$0.05/1M` on `cached_tokens`; Layer 2 `gemini-decision-1` metered at `$0.10/1M in` and included in both `cost_usd` and `cost_cached_usd`; `max_turns=35`; `temperature=0.0`; 429 retry wait excluded from `wall_s` and reported separately as `Raw Wall`)
- **Tasks:** 30 official WebArena-Verified `shopping_admin` tasks (6 templates × 5 variations: 15 RETRIEVE + 15 MUTATE)
- **Judge:** Official `WebArenaVerified.evaluate_task()` (`AgentResponseEvaluator` + `NetworkEventEvaluator` on full HAR traces)
- **Environment:** Deterministic `am1n3e/webarena-verified-shopping_admin:latest` Docker containers on Modal (fresh container per template × MCP worker)

## 1. Overall Summary (Cold + Warm Combined)

| MCP Server | Tasks | Pass Rate | Avg / Med Wall (s) | Raw Wall incl. Retry (s) | Avg LLM Calls | Avg / Med Input Tok | Cache % | Avg L2 Calls / Tok | Avg L2 Cost ($) | Avg / Med Cost 0% Cache ($) | Avg / Med Cost 90% Cache ($) | Total Cost 0% / 90% ($) | Avg G/D/A |
| :--- | ---: | :---: | :---: | ---: | ---: | :---: | ---: | :---: | ---: | :---: | :---: | :---: | :---: |
| **chrome-devtools-mcp** | 30 | 83.3% (25/30) | 92.82s / 76.59s | 98.65s | 21.7 | 636,818 / 511,742 | 87.9% | 0.0 / 0 | $0.0000 | $0.3282 / $0.2671 | $0.0763 / $0.0690 | $9.8452 / $2.2904 | 0.0/0.0/0.0 |
| **playwright-mcp** | 30 | 76.7% (23/30) | 91.67s / 83.72s | 100.74s | 22.4 | 357,106 / 367,075 | 82.0% | 0.0 / 0 | $0.0000 | $0.1869 / $0.1945 | $0.0552 / $0.0583 | $5.6058 / $1.6547 | 0.0/0.0/0.0 |
| **stategraph-mcp** | 30 | 76.7% (23/30) | 48.06s / 43.22s | 67.88s | 8.3 | 186,172 / 117,620 | 79.3% | 6.6 / 18,001 | $0.0018 | $0.1000 / $0.0656 | $0.0335 / $0.0254 | $2.9986 / $1.0063 | 3.5/1.0/6.0 |

- **`stategraph-mcp` Layer 2 total cost across all 30 runs:** `$0.0540` (`$0.0018`/task, 1.8% of uncached `$2.9986` / 5.4% of 90%-cached `$1.0063`); Layer 3 agent avg `$0.0982`/task uncached.
- **`stategraph-mcp` Overall vs `playwright-mcp`:** **1.91× faster avg** (1.94× med; 1.48× incl. retry), **2.70× fewer LLM calls**, **1.92× fewer avg input tok** (3.12× med), **1.87× cheaper avg uncached** (2.96× med; **1.64× cheaper avg at 90% cache discount**).
- **`stategraph-mcp` Overall vs `chrome-devtools-mcp`:** **1.93× faster avg** (1.77× med; 1.45× incl. retry), **2.62× fewer LLM calls**, **3.42× fewer avg input tok** (4.35× med), **3.28× cheaper avg uncached** (4.07× med; **2.28× cheaper avg at 90% cache discount**).

## 2. Cold (Run 1) vs Warm Parameterized Variations (Runs 2..N)

| MCP Server | Split | Tasks | Pass Rate | Avg / Med Wall (s) | Avg LLM Calls | Avg / Med Input Tok | Avg L2 Calls / Tok | Avg L2 Cost ($) | Avg / Med Cost 0% Cache ($) | Avg Cost 90% Cache ($) | Avg G/D/A |
| :--- | :--- | ---: | :---: | :---: | ---: | :---: | :---: | ---: | :---: | ---: | :---: |
| **chrome-devtools-mcp** | Cold (Run 1) | 6 | 100.0% (6/6) | 87.55s / 81.67s | 20.5 | 477,610 / 473,450 | 0.0 / 0 | $0.0000 | $0.2473 / $0.2450 | $0.0625 | 0.0/0.0/0.0 |
| **chrome-devtools-mcp** | Warm (Runs 2..N) | 24 | 79.2% (19/24) | 94.13s / 76.59s | 22.0 | 676,620 / 511,742 | 0.0 / 0 | $0.0000 | $0.3484 / $0.2671 | $0.0798 | 0.0/0.0/0.0 |
| **playwright-mcp** | Cold (Run 1) | 6 | 100.0% (6/6) | 96.94s / 86.74s | 21.0 | 314,429 / 369,356 | 0.0 / 0 | $0.0000 | $0.1658 / $0.1945 | $0.0525 | 0.0/0.0/0.0 |
| **playwright-mcp** | Warm (Runs 2..N) | 24 | 70.8% (17/24) | 90.35s / 79.49s | 22.8 | 367,776 / 363,842 | 0.0 / 0 | $0.0000 | $0.1921 / $0.1906 | $0.0558 | 0.0/0.0/0.0 |
| **stategraph-mcp** | Cold (Run 1) | 6 | 100.0% (6/6) | 46.44s / 47.53s | 8.7 | 176,902 / 120,976 | 8.0 / 16,627 | $0.0017 | $0.0945 / $0.0656 | $0.0328 | 0.0/1.3/6.7 |
| **stategraph-mcp** | Warm (Runs 2..N) | 24 | 70.8% (17/24) | 48.46s / 42.80s | 8.2 | 188,489 / 113,872 | 6.2 / 18,345 | $0.0018 | $0.1013 / $0.0642 | $0.0337 | 4.4/0.9/5.8 |

- **stategraph-mcp Cold → Warm (all 24 warm runs):** mean 46.44s → 48.46s (median 47.53s → 42.80s), uncached cost mean $0.0945 → $0.1013 (median $0.0656 → $0.0642), 90%-cached cost mean $0.0328 → $0.0337.
- **Outlier sensitivity (`tid=116`):** `tid=116` alone consumed `899,819` input tok (16.1% of `stategraph-mcp`'s 30-task input tokens) and `$0.4709` (15.7% of 30-task uncached dollar spend). Excluding `tid=116`, `stategraph-mcp` Warm (n=23) averages **43.47s**, **7.6 LLM calls**, **157,562 input tok**, **$0.0852** uncached (**$0.0303** at 90% cache discount).
- **stategraph-mcp Warm vs `playwright-mcp` Warm:** **1.86× faster avg** (1.86× med), **2.78× fewer LLM calls**, **1.95× fewer avg input tok** (3.20× med), **1.90× cheaper avg uncached** (2.97× med; **1.65× cheaper avg at 90% cache discount**).
- **stategraph-mcp Warm vs `chrome-devtools-mcp` Warm:** **1.94× faster avg** (1.79× med), **2.69× fewer LLM calls**, **3.59× fewer avg input tok** (4.49× med), **3.44× cheaper avg uncached** (4.16× med; **2.37× cheaper avg at 90% cache discount**).

## 3. RETRIEVE vs MUTATE Breakdown

| MCP Server | Type | Tasks | Pass Rate | Avg / Med Wall (s) | Avg LLM Calls | Avg Input Tok | Avg L2 Calls / Tok | Avg L2 Cost ($) | Avg Cost 0% / 90% Cache ($) | Avg G/D/A |
| :--- | :--- | ---: | :---: | :---: | ---: | ---: | :---: | ---: | :---: | :---: |
| **chrome-devtools-mcp** | RETRIEVE | 15 | 73.3% (11/15) | 110.42s / 116.47s | 23.4 | 624,314 | 0.0 / 0 | $0.0000 | $0.3247 / $0.0780 | 0.0/0.0/0.0 |
| **chrome-devtools-mcp** | MUTATE | 15 | 93.3% (14/15) | 75.22s / 70.23s | 20.1 | 649,322 | 0.0 / 0 | $0.0000 | $0.3316 / $0.0747 | 0.0/0.0/0.0 |
| **playwright-mcp** | RETRIEVE | 15 | 66.7% (10/15) | 101.46s / 89.14s | 24.4 | 401,330 | 0.0 / 0 | $0.0000 | $0.2117 / $0.0614 | 0.0/0.0/0.0 |
| **playwright-mcp** | MUTATE | 15 | 86.7% (13/15) | 81.88s / 76.02s | 20.5 | 312,883 | 0.0 / 0 | $0.0000 | $0.1621 / $0.0490 | 0.0/0.0/0.0 |
| **stategraph-mcp** | RETRIEVE | 15 | 86.7% (13/15) | 53.56s / 49.51s | 9.1 | 165,425 | 6.7 / 15,331 | $0.0015 | $0.0901 / $0.0308 | 2.8/0.5/7.1 |
| **stategraph-mcp** | MUTATE | 15 | 66.7% (10/15) | 42.55s / 32.38s | 7.5 | 206,918 | 6.5 / 20,672 | $0.0021 | $0.1098 / $0.0363 | 4.3/1.5/4.9 |

## 4. Per-Template Breakdown (6 Templates × 5 Variations)

| Template | Name | Type | MCP Server | Pass | Avg Wall (s) | Avg LLM Calls | Avg Input Tok | Avg Cost 0% / 90% ($) | Avg G/D/A |
| ---: | :--- | :--- | :--- | :---: | ---: | ---: | ---: | :---: | :---: |
| 242 | `disable_product` | MUTATE | chrome-devtools-mcp | 4/5 (80%) | 116.58s | 29.8 | 1,270,198 | $0.6489 / $0.1300 | 0.0/0.0/0.0 |
| 242 | `disable_product` | MUTATE | playwright-mcp | 3/5 (60%) | 97.72s | 27.0 | 476,481 | $0.2461 / $0.0671 | 0.0/0.0/0.0 |
| 242 | `disable_product` | MUTATE | stategraph-mcp | 2/5 (40%) | 67.70s | 11.8 | 501,629 | $0.2628 / $0.0778 | 3.8/2.0/8.6 |
| 245 | `reviews_low_rating_nicknames` | RETRIEVE | chrome-devtools-mcp | 2/5 (40%) | 145.63s | 31.6 | 925,462 | $0.4805 / $0.1092 | 0.0/0.0/0.0 |
| 245 | `reviews_low_rating_nicknames` | RETRIEVE | playwright-mcp | 2/5 (40%) | 107.29s | 28.0 | 479,686 | $0.2516 / $0.0707 | 0.0/0.0/0.0 |
| 245 | `reviews_low_rating_nicknames` | RETRIEVE | stategraph-mcp | 3/5 (60%) | 71.81s | 12.0 | 277,598 | $0.1480 / $0.0423 | 3.0/0.2/9.8 |
| 257 | `cancel_order` | MUTATE | chrome-devtools-mcp | 5/5 (100%) | 50.99s | 14.0 | 400,761 | $0.2039 / $0.0559 | 0.0/0.0/0.0 |
| 257 | `cancel_order` | MUTATE | playwright-mcp | 5/5 (100%) | 69.87s | 16.2 | 309,925 | $0.1596 / $0.0474 | 0.0/0.0/0.0 |
| 257 | `cancel_order` | MUTATE | stategraph-mcp | 5/5 (100%) | 23.75s | 4.2 | 64,965 | $0.0355 / $0.0160 | 4.0/1.2/1.8 |
| 275 | `change_cms_page_title` | MUTATE | chrome-devtools-mcp | 5/5 (100%) | 58.08s | 16.4 | 277,006 | $0.1421 / $0.0383 | 0.0/0.0/0.0 |
| 275 | `change_cms_page_title` | MUTATE | playwright-mcp | 5/5 (100%) | 78.05s | 18.2 | 152,243 | $0.0805 / $0.0323 | 0.0/0.0/0.0 |
| 275 | `change_cms_page_title` | MUTATE | stategraph-mcp | 3/5 (60%) | 36.21s | 6.4 | 54,161 | $0.0311 / $0.0150 | 5.0/1.2/4.2 |
| 288 | `reviews_mention_term` | RETRIEVE | chrome-devtools-mcp | 4/5 (80%) | 145.33s | 27.2 | 758,701 | $0.3948 / $0.0912 | 0.0/0.0/0.0 |
| 288 | `reviews_mention_term` | RETRIEVE | playwright-mcp | 3/5 (60%) | 134.88s | 29.4 | 530,675 | $0.2803 / $0.0775 | 0.0/0.0/0.0 |
| 288 | `reviews_mention_term` | RETRIEVE | stategraph-mcp | 5/5 (100%) | 52.10s | 9.6 | 166,976 | $0.0910 / $0.0305 | 3.8/0.6/10.2 |
| 364 | `customer_by_phone` | RETRIEVE | chrome-devtools-mcp | 5/5 (100%) | 40.29s | 11.4 | 188,780 | $0.0989 / $0.0335 | 0.0/0.0/0.0 |
| 364 | `customer_by_phone` | RETRIEVE | playwright-mcp | 5/5 (100%) | 62.21s | 15.8 | 193,628 | $0.1030 / $0.0359 | 0.0/0.0/0.0 |
| 364 | `customer_by_phone` | RETRIEVE | stategraph-mcp | 5/5 (100%) | 36.76s | 5.8 | 51,702 | $0.0313 / $0.0197 | 1.6/0.8/1.4 |

## 5. Context vs Published 2026 SOTA Baselines

| System | Scope / Regime | Pass Rate | Latency / Task | Cost / Task | Compile / Cold Penalty |
| :--- | :--- | ---: | ---: | ---: | :--- |
| **stategraph-mcp (Warm, this eval)** | `shopping_admin` 24 warm variations (`gemini-3.8-flash`, L2 included) | 70.8% | 48.46s avg / 42.80s med | $0.1013 ($0.0337 90% cache) | 0% extra compile pass (learns online on Run 1) |
| **stategraph-mcp (Overall, this eval)** | `shopping_admin` 30 tasks Cold+Warm (`gemini-3.8-flash`, L2 included) | 76.7% | 48.06s avg / 43.22s med | $0.1000 ($0.0335 90% cache) | Cold Run 1: 100% SR, 46.4s / $0.0945 |
| **playwright-mcp (matched, this eval)** | `shopping_admin` 30 tasks (`gemini-3.8-flash`) | 76.7% | 91.67s avg / 83.72s med | $0.1869 ($0.0552 90% cache) | No cross-run learning (pays full cost every run) |
| **chrome-devtools-mcp (matched, this eval)** | `shopping_admin` 30 tasks (`gemini-3.8-flash`) | 83.3% | 92.82s avg / 76.59s med | $0.3282 ($0.0763 90% cache) | No cross-run learning (pays full cost every run) |
| ActionEngine (2026 published) | Full WebArena-Verified | 91.2% | 27.0s | $0.0500 | Offline state-machine synthesis |
| PreAct (2026 published) | WebArena `shopping_admin` 12-task repeat | — | 8.5–13× warm speedup | — | +162–217% compile-time penalty |
| CUAWright (2026 published) | WebArena warm replay | — | ~40.0s | — | Workflow compilation step |
| Playwright MCP (2026 published) | WebArena-Verified baseline | 82.7% | 87.0s | $0.4000 | Stateless per run |

*Note: Published 2026 SOTA baselines use different calling models and task splits; only the 3 matched MCP rows above share identical tasks, containers, HAR proxy, and calling LLM.*

## 6. `stategraph-mcp` SQLite Graph & Zero-PII Audit

| Template | States | Transitions | `states.name` | `|opth:` / `|opt:` | Checked Literals | Learned Goals | Param Slots | Emails | Phones | Literal Hits | Zero PII |
| ---: | ---: | ---: | :--- | :---: | ---: | :--- | :--- | ---: | ---: | ---: | :---: |
| 242 | 14 | 43 | `localhost` | 0 / 0 | 11 | disable_product(product_name), disable_catalog_product(product_name), disable_catalog_item(product_name), search_and_disable_product(product_name) | {product_name} | 0 | 0 | 0 | PASS |
| 245 | 37 | 50 | `localhost` | 1 / 0 | 46 | get_product_reviews(product_name) | {input}, {product_name} | 0 | 0 | 0 | PASS |
| 257 | 12 | 18 | `localhost` | 0 / 0 | 5 | cancel_order(order_id) | {order_id} | 0 | 0 | 5 | FAIL |
| 275 | 13 | 26 | `localhost` | 0 / 0 | 16 | change_cms_title(new_title,page_title), change_cms_title(new_title,page_title) | {new_title}, {page_title} | 0 | 0 | 0 | PASS |
| 288 | 46 | 58 | `localhost` | 0 / 0 | 5 | count_reviews_by_keyword(keyword), count_reviews_by_keyword(keyword), count_reviews_by_keyword(keyword), count_reviews_by_keyword(keyword), count_reviews_by_keyword(keyword) | {input}, {keyword} | 0 | 0 | 0 | PASS |
| 364 | 10 | 10 | `localhost` | 0 / 0 | 33 | search_customer_by_phone(), lookup_customer_by_phone(), lookup_customer_by_phone(), lookup_customer_by_phone(phone), filter_customer_by_phone() | {phone} | 0 | 0 | 0 | PASS |

## 7. Per-Task Breakdown

| MCP | Tpl | Run | Task ID | Type | Pass | Wall (s) | LLM Calls | Input Tok | L2 Tok | Cost 0% ($) | Cost 90% ($) | G/D/A | HAR | Error |
| :--- | ---: | ---: | ---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | :--- |
| chrome-devtools-mcp | 242 | 1 | 453 | MUTATE | PASS | 148.40 | 35 | 811,575 | 0 | $0.4236 | $0.1003 | 0/0/0 | 113 |  |
| playwright-mcp | 242 | 1 | 453 | MUTATE | PASS | 133.08 | 28 | 456,234 | 0 | $0.2400 | $0.0694 | 0/0/0 | 112 |  |
| stategraph-mcp | 242 | 1 | 453 | MUTATE | PASS | 72.57 | 12 | 519,426 | 35,180 | $0.2723 | $0.0812 | 0/3/10 | 113 |  |
| chrome-devtools-mcp | 242 | 2 | 454 | MUTATE | FAIL | 129.43 | 35 | 2,261,204 | 0 | $1.1451 | $0.2044 | 0/0/0 | 113 | max_turns reached |
| playwright-mcp | 242 | 2 | 454 | MUTATE | PASS | 102.13 | 27 | 497,814 | 0 | $0.2566 | $0.0694 | 0/0/0 | 112 |  |
| stategraph-mcp | 242 | 2 | 454 | MUTATE | PASS | 96.04 | 15 | 921,792 | 72,493 | $0.4785 | $0.1281 | 4/2/12 | 157 |  |
| chrome-devtools-mcp | 242 | 3 | 455 | MUTATE | PASS | 134.74 | 30 | 1,258,250 | 0 | $0.6472 | $0.1300 | 0/0/0 | 116 |  |
| playwright-mcp | 242 | 3 | 455 | MUTATE | PASS | 70.98 | 19 | 561,986 | 0 | $0.2873 | $0.0690 | 0/0/0 | 113 |  |
| stategraph-mcp | 242 | 3 | 455 | MUTATE | FAIL | 42.91 | 10 | 313,601 | 26,160 | $0.1639 | $0.0527 | 3/2/5 | 148 |  |
| chrome-devtools-mcp | 242 | 4 | 456 | MUTATE | PASS | 91.66 | 30 | 1,486,657 | 0 | $0.7523 | $0.1431 | 0/0/0 | 116 |  |
| playwright-mcp | 242 | 4 | 456 | MUTATE | FAIL | 112.38 | 35 | 433,996 | 0 | $0.2243 | $0.0671 | 0/0/0 | 58 |  |
| stategraph-mcp | 242 | 4 | 456 | MUTATE | FAIL | 71.77 | 13 | 495,619 | 29,691 | $0.2599 | $0.0725 | 8/2/8 | 194 |  |
| chrome-devtools-mcp | 242 | 5 | 457 | MUTATE | PASS | 78.66 | 19 | 533,302 | 0 | $0.2765 | $0.0724 | 0/0/0 | 110 |  |
| playwright-mcp | 242 | 5 | 457 | MUTATE | FAIL | 70.00 | 26 | 432,376 | 0 | $0.2222 | $0.0606 | 0/0/0 | 54 |  |
| stategraph-mcp | 242 | 5 | 457 | MUTATE | FAIL | 55.20 | 9 | 257,706 | 47,333 | $0.1394 | $0.0542 | 4/1/8 | 95 | ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'c |
| chrome-devtools-mcp | 245 | 1 | 112 | RETRIEVE | PASS | 94.83 | 21 | 659,203 | 0 | $0.3388 | $0.0824 | 0/0/0 | 63 |  |
| playwright-mcp | 245 | 1 | 112 | RETRIEVE | PASS | 83.56 | 19 | 158,168 | 0 | $0.0887 | $0.0389 | 0/0/0 | 65 |  |
| stategraph-mcp | 245 | 1 | 112 | RETRIEVE | PASS | 51.54 | 10 | 113,772 | 12,314 | $0.0628 | $0.0255 | 0/0/7 | 25 |  |
| chrome-devtools-mcp | 245 | 2 | 113 | RETRIEVE | FAIL | 128.49 | 35 | 741,593 | 0 | $0.3863 | $0.0972 | 0/0/0 | 65 | max_turns reached |
| playwright-mcp | 245 | 2 | 113 | RETRIEVE | FAIL | 109.28 | 35 | 644,537 | 0 | $0.3325 | $0.0864 | 0/0/0 | 63 | max_turns reached |
| stategraph-mcp | 245 | 2 | 113 | RETRIEVE | PASS | 44.61 | 10 | 141,857 | 15,997 | $0.0775 | $0.0277 | 5/1/8 | 33 |  |
| chrome-devtools-mcp | 245 | 3 | 114 | RETRIEVE | PASS | 116.47 | 32 | 791,938 | 0 | $0.4088 | $0.0919 | 0/0/0 | 123 |  |
| playwright-mcp | 245 | 3 | 114 | RETRIEVE | PASS | 109.88 | 25 | 285,967 | 0 | $0.1564 | $0.0559 | 0/0/0 | 70 |  |
| stategraph-mcp | 245 | 3 | 114 | RETRIEVE | PASS | 56.88 | 10 | 140,965 | 12,513 | $0.0775 | $0.0258 | 6/0/7 | 33 |  |
| chrome-devtools-mcp | 245 | 4 | 115 | RETRIEVE | FAIL | 179.13 | 35 | 1,228,645 | 0 | $0.6288 | $0.1306 | 0/0/0 | 119 | max_turns reached |
| playwright-mcp | 245 | 4 | 115 | RETRIEVE | FAIL | 87.74 | 26 | 661,233 | 0 | $0.3387 | $0.0790 | 0/0/0 | 65 |  |
| stategraph-mcp | 245 | 4 | 115 | RETRIEVE | FAIL | 42.68 | 8 | 91,575 | 6,918 | $0.0515 | $0.0210 | 4/0/4 | 34 |  |
| chrome-devtools-mcp | 245 | 5 | 116 | RETRIEVE | FAIL | 209.26 | 35 | 1,205,932 | 0 | $0.6397 | $0.1439 | 0/0/0 | 38 | max_turns reached |
| playwright-mcp | 245 | 5 | 116 | RETRIEVE | FAIL | 146.02 | 35 | 648,527 | 0 | $0.3419 | $0.0934 | 0/0/0 | 76 | max_turns reached |
| stategraph-mcp | 245 | 5 | 116 | RETRIEVE | FAIL | 163.33 | 22 | 899,819 | 77,472 | $0.4709 | $0.1117 | 0/0/23 | 116 | ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'c |
| chrome-devtools-mcp | 257 | 1 | 470 | MUTATE | PASS | 68.52 | 16 | 331,939 | 0 | $0.1700 | $0.0457 | 0/0/0 | 59 |  |
| playwright-mcp | 257 | 1 | 470 | MUTATE | PASS | 84.35 | 20 | 417,922 | 0 | $0.2142 | $0.0610 | 0/0/0 | 61 |  |
| stategraph-mcp | 257 | 1 | 470 | MUTATE | PASS | 32.38 | 7 | 128,179 | 16,998 | $0.0684 | $0.0268 | 0/2/4 | 59 |  |
| chrome-devtools-mcp | 257 | 2 | 471 | MUTATE | PASS | 32.44 | 10 | 267,699 | 0 | $0.1369 | $0.0448 | 0/0/0 | 56 |  |
| playwright-mcp | 257 | 2 | 471 | MUTATE | PASS | 46.27 | 13 | 97,866 | 0 | $0.0526 | $0.0231 | 0/0/0 | 58 |  |
| stategraph-mcp | 257 | 2 | 471 | MUTATE | PASS | 27.27 | 3 | 11,828 | 12,740 | $0.0088 | $0.0074 | 2/3/1 | 51 |  |
| chrome-devtools-mcp | 257 | 3 | 472 | MUTATE | PASS | 35.47 | 11 | 292,020 | 0 | $0.1494 | $0.0483 | 0/0/0 | 56 |  |
| playwright-mcp | 257 | 3 | 472 | MUTATE | PASS | 73.87 | 14 | 293,568 | 0 | $0.1499 | $0.0444 | 0/0/0 | 58 |  |
| stategraph-mcp | 257 | 3 | 472 | MUTATE | PASS | 28.40 | 6 | 166,127 | 18,566 | $0.0880 | $0.0361 | 5/0/3 | 51 |  |
| chrome-devtools-mcp | 257 | 4 | 473 | MUTATE | PASS | 70.23 | 17 | 651,945 | 0 | $0.3298 | $0.0805 | 0/0/0 | 56 |  |
| playwright-mcp | 257 | 4 | 473 | MUTATE | PASS | 61.91 | 14 | 314,324 | 0 | $0.1618 | $0.0479 | 0/0/0 | 58 |  |
| stategraph-mcp | 257 | 4 | 473 | MUTATE | PASS | 16.48 | 3 | 12,072 | 10,223 | $0.0083 | $0.0066 | 6/1/1 | 51 |  |
| chrome-devtools-mcp | 257 | 5 | 474 | MUTATE | PASS | 48.30 | 16 | 460,202 | 0 | $0.2333 | $0.0603 | 0/0/0 | 56 |  |
| playwright-mcp | 257 | 5 | 474 | MUTATE | PASS | 82.96 | 20 | 425,944 | 0 | $0.2193 | $0.0607 | 0/0/0 | 58 |  |
| stategraph-mcp | 257 | 5 | 474 | MUTATE | PASS | 14.20 | 2 | 6,621 | 0 | $0.0040 | $0.0031 | 7/0/0 | 51 |  |
| chrome-devtools-mcp | 275 | 1 | 486 | MUTATE | PASS | 48.83 | 14 | 227,155 | 0 | $0.1165 | $0.0320 | 0/0/0 | 91 |  |
| playwright-mcp | 275 | 1 | 486 | MUTATE | PASS | 76.75 | 17 | 113,545 | 0 | $0.0605 | $0.0277 | 0/0/0 | 89 |  |
| stategraph-mcp | 275 | 1 | 486 | MUTATE | PASS | 43.53 | 9 | 74,117 | 9,228 | $0.0412 | $0.0184 | 0/1/6 | 88 |  |
| chrome-devtools-mcp | 275 | 2 | 487 | MUTATE | PASS | 74.53 | 18 | 341,110 | 0 | $0.1753 | $0.0456 | 0/0/0 | 98 |  |
| playwright-mcp | 275 | 2 | 487 | MUTATE | PASS | 57.49 | 17 | 122,231 | 0 | $0.0645 | $0.0277 | 0/0/0 | 91 |  |
| stategraph-mcp | 275 | 2 | 487 | MUTATE | PASS | 23.37 | 6 | 43,377 | 7,083 | $0.0255 | $0.0167 | 5/0/5 | 87 |  |
| chrome-devtools-mcp | 275 | 3 | 488 | MUTATE | PASS | 44.18 | 11 | 157,933 | 0 | $0.0814 | $0.0250 | 0/0/0 | 86 |  |
| playwright-mcp | 275 | 3 | 488 | MUTATE | PASS | 76.02 | 16 | 206,500 | 0 | $0.1091 | $0.0371 | 0/0/0 | 90 |  |
| stategraph-mcp | 275 | 3 | 488 | MUTATE | FAIL | 20.59 | 4 | 18,208 | 4,164 | $0.0119 | $0.0084 | 7/2/1 | 86 |  |
| chrome-devtools-mcp | 275 | 4 | 489 | MUTATE | PASS | 52.49 | 17 | 262,304 | 0 | $0.1341 | $0.0370 | 0/0/0 | 86 |  |
| playwright-mcp | 275 | 4 | 489 | MUTATE | PASS | 117.43 | 22 | 185,358 | 0 | $0.0985 | $0.0388 | 0/0/0 | 90 |  |
| stategraph-mcp | 275 | 4 | 489 | MUTATE | FAIL | 76.98 | 11 | 129,868 | 18,336 | $0.0729 | $0.0276 | 5/2/9 | 53 |  |
| chrome-devtools-mcp | 275 | 5 | 490 | MUTATE | PASS | 70.37 | 22 | 396,530 | 0 | $0.2031 | $0.0518 | 0/0/0 | 99 |  |
| playwright-mcp | 275 | 5 | 490 | MUTATE | PASS | 62.56 | 19 | 133,583 | 0 | $0.0700 | $0.0305 | 0/0/0 | 91 |  |
| stategraph-mcp | 275 | 5 | 490 | MUTATE | PASS | 16.61 | 2 | 5,233 | 1,884 | $0.0038 | $0.0038 | 8/1/0 | 85 |  |
| chrome-devtools-mcp | 288 | 1 | 11 | RETRIEVE | PASS | 120.48 | 24 | 614,962 | 0 | $0.3199 | $0.0769 | 0/0/0 | 33 |  |
| playwright-mcp | 288 | 1 | 11 | RETRIEVE | PASS | 114.76 | 25 | 320,790 | 0 | $0.1747 | $0.0633 | 0/0/0 | 34 |  |
| stategraph-mcp | 288 | 1 | 11 | RETRIEVE | PASS | 51.56 | 11 | 197,463 | 19,511 | $0.1059 | $0.0335 | 0/0/13 | 31 |  |
| chrome-devtools-mcp | 288 | 2 | 12 | RETRIEVE | PASS | 174.50 | 31 | 854,218 | 0 | $0.4432 | $0.0994 | 0/0/0 | 32 |  |
| playwright-mcp | 288 | 2 | 12 | RETRIEVE | FAIL | 140.27 | 35 | 413,360 | 0 | $0.2198 | $0.0707 | 0/0/0 | 35 | max_turns reached |
| stategraph-mcp | 288 | 2 | 12 | RETRIEVE | PASS | 37.66 | 8 | 125,188 | 15,674 | $0.0685 | $0.0252 | 4/1/8 | 27 |  |
| chrome-devtools-mcp | 288 | 3 | 13 | RETRIEVE | PASS | 145.96 | 28 | 683,534 | 0 | $0.3598 | $0.0896 | 0/0/0 | 33 |  |
| playwright-mcp | 288 | 3 | 13 | RETRIEVE | PASS | 83.87 | 23 | 496,194 | 0 | $0.2594 | $0.0653 | 0/0/0 | 28 |  |
| stategraph-mcp | 288 | 3 | 13 | RETRIEVE | PASS | 40.29 | 8 | 92,168 | 9,926 | $0.0532 | $0.0228 | 5/0/5 | 23 |  |
| chrome-devtools-mcp | 288 | 4 | 14 | RETRIEVE | FAIL | 194.58 | 35 | 1,150,609 | 0 | $0.5932 | $0.1244 | 0/0/0 | 86 | max_turns reached |
| playwright-mcp | 288 | 4 | 14 | RETRIEVE | FAIL | 164.97 | 35 | 454,848 | 0 | $0.2444 | $0.0780 | 0/0/0 | 37 | max_turns reached |
| stategraph-mcp | 288 | 4 | 14 | RETRIEVE | PASS | 79.84 | 13 | 298,592 | 12,624 | $0.1589 | $0.0459 | 5/1/16 | 39 |  |
| chrome-devtools-mcp | 288 | 5 | 15 | RETRIEVE | PASS | 91.12 | 18 | 490,182 | 0 | $0.2578 | $0.0655 | 0/0/0 | 23 |  |
| playwright-mcp | 288 | 5 | 15 | RETRIEVE | PASS | 170.55 | 29 | 968,184 | 0 | $0.5030 | $0.1103 | 0/0/0 | 32 |  |
| stategraph-mcp | 288 | 5 | 15 | RETRIEVE | PASS | 51.16 | 8 | 121,468 | 15,240 | $0.0686 | $0.0251 | 5/1/9 | 27 |  |
| chrome-devtools-mcp | 364 | 1 | 208 | RETRIEVE | PASS | 44.25 | 13 | 220,823 | 0 | $0.1152 | $0.0378 | 0/0/0 | 46 |  |
| playwright-mcp | 364 | 1 | 208 | RETRIEVE | PASS | 89.14 | 17 | 419,913 | 0 | $0.2165 | $0.0548 | 0/0/0 | 70 |  |
| stategraph-mcp | 364 | 1 | 208 | RETRIEVE | PASS | 27.07 | 3 | 28,455 | 6,531 | $0.0165 | $0.0113 | 0/2/0 | 46 |  |
| chrome-devtools-mcp | 364 | 2 | 209 | RETRIEVE | PASS | 30.81 | 9 | 119,701 | 0 | $0.0639 | $0.0258 | 0/0/0 | 43 |  |
| playwright-mcp | 364 | 2 | 209 | RETRIEVE | PASS | 47.60 | 16 | 105,591 | 0 | $0.0568 | $0.0268 | 0/0/0 | 46 |  |
| stategraph-mcp | 364 | 2 | 209 | RETRIEVE | PASS | 49.51 | 7 | 47,951 | 4,436 | $0.0302 | $0.0204 | 2/0/1 | 79 |  |
| chrome-devtools-mcp | 364 | 3 | 210 | RETRIEVE | PASS | 56.23 | 17 | 353,957 | 0 | $0.1832 | $0.0504 | 0/0/0 | 46 |  |
| playwright-mcp | 364 | 3 | 210 | RETRIEVE | PASS | 64.19 | 17 | 132,449 | 0 | $0.0734 | $0.0330 | 0/0/0 | 48 |  |
| stategraph-mcp | 364 | 3 | 210 | RETRIEVE | PASS | 33.59 | 4 | 39,662 | 7,728 | $0.0291 | $0.0223 | 0/2/1 | 43 |  |
| chrome-devtools-mcp | 364 | 4 | 211 | RETRIEVE | PASS | 30.66 | 7 | 89,906 | 0 | $0.0482 | $0.0213 | 0/0/0 | 43 |  |
| playwright-mcp | 364 | 4 | 211 | RETRIEVE | PASS | 37.43 | 12 | 72,374 | 0 | $0.0392 | $0.0202 | 0/0/0 | 46 |  |
| stategraph-mcp | 364 | 4 | 211 | RETRIEVE | PASS | 22.47 | 4 | 36,166 | 5,173 | $0.0209 | $0.0123 | 2/0/2 | 45 |  |
| chrome-devtools-mcp | 364 | 5 | 212 | RETRIEVE | PASS | 39.52 | 11 | 159,513 | 0 | $0.0840 | $0.0322 | 0/0/0 | 43 |  |
| playwright-mcp | 364 | 5 | 212 | RETRIEVE | PASS | 72.70 | 17 | 237,813 | 0 | $0.1293 | $0.0445 | 0/0/0 | 52 |  |
| stategraph-mcp | 364 | 5 | 212 | RETRIEVE | PASS | 51.18 | 11 | 106,275 | 7,907 | $0.0599 | $0.0319 | 4/0/3 | 94 |  |
