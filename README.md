<p align="center">
  <img src="./assets/pandause-icon.png" alt="PandaUse" width="112" />
</p>

<h1 align="center">PandaUse Benchmarks</h1>

<p align="center">
  <strong>Reproducible harnesses, audited reports, and verified results across 800+ runs.</strong>
</p>

<p align="center">
  <a href="https://pandause.dev">Website</a> ·
  <a href="https://github.com/panda-use/pandause">MCP Server</a> ·
  <a href="https://www.npmjs.com/package/@pandause/pandause">npm</a> ·
  <a href="https://pandause.dev/#enterprise">Enterprise</a>
</p>

Reproducible evaluation harnesses, independent adversarial audits, and raw per-task JSON results for **[PandaUse](https://github.com/panda-use/pandause)**, the 3-layer state-graph computer-use MCP server for browsers, macOS, and Linux desktops.

Note: Raw historical JSON logs and archived per-suite `AUDIT.md` / `results/*.md` snapshots retain their pre-rename `stategraph-mcp` labels for audit reproducibility.

![PandaUse Benchmarks: Speed & Cost](./assets/benchmarks-speed-cost.svg)

![PandaUse Benchmarks: Accuracy & Efficiency](./assets/benchmarks-accuracy-efficiency.svg)

---

## Summary Across 6 Audited Suites (800+ Verified Runs)

Every PandaUse cost figure below meters **100% of host calling-LLM tokens plus 100% of Layer 2 Decision Model tokens**, alongside independent SQLite zero-PII audits.

| Suite | Scope & Model | Baseline Compared | Accuracy / Score | Speed & Tool Reduction | Token & Cost Efficiency |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Cua Driver Bench (macOS)](./07-cua-driver-bench/results/r5_macos/cdb_macos_mini_opus55_r5_fg.json)** | Native macOS foreground probes, Warm, `claude-opus-5-5` | `cua-driver` | **100% (6/6)** Pure L1 replay (85.7% cold foreground) | **14.1x fewer tools** (`1.0` vs `14.1` avg)<br>**1.78x faster** (`21.12s` vs `37.54s` agent) | **8.6x cheaper** cached (`$0.036` vs `$0.309`)<br>`0` PII hits |
| **[Cua Driver Bench (Linux)](./07-cua-driver-bench/results/r5_linux/cdb_benchlab_opus55_r5_fg.json)** | Native Linux foreground probes, Warm, `claude-opus-5-5` | `cua-driver` | **100% (7/7)** all foreground probes (100% cold, 3/7 Pure L1) | **2.0x faster** median (`19.1s` vs `38.1s`)<br>**3.85x fewer tools** (`2.86` vs `11.0`) | **4.1x cheaper** cached (`$0.066` vs `$0.269`)<br>`0` PII hits |
| **[OSWorld-Verified Desktop](./05-osworld-verified/)** | 10 Ubuntu apps across 8 domains, `claude-opus-5-5` (`bison_v2`), plus `gemini-3.6-flash` & `gpt-5.4-mini` | Anthropic native `claude-computer-use` & Raw AT-SPI baseline | **80% Cold (8/10)** (tie)<br>**100% Warm (8/8)** | **2.10x faster Cold** (`25.85s` vs `54.32s`)<br>**2.25x faster Warm** (`27.26s` vs `61.37s`)<br>**6.41x fewer tools** Warm (`3.38` vs `21.62`) | **2.16x fewer input tok** Warm<br>**1.58x cheaper** cached Warm (`$0.045` vs `$0.072`)<br>**4.56x cheaper** Pure L1 (`$0.014` vs `$0.065`) |
| **[WebArena-Verified `shopping_admin`](./01-webarena-verified/)** | 90 HAR-verified runs (6 templates x 5 variations), `gemini-3.8-flash` | `@playwright/mcp` & `chrome-devtools-mcp` | **#1 SR: 93.3% (28/30)** (100% Cold, 100% MUTATE) vs `83.3%` CDT / `76.7%` PW | **1.63-1.66x avg** / **1.81-1.98x med** faster<br>**2.21-2.28x fewer** LLM calls<br>Up to **5.84x faster** Pure L1 (`14.20s`) | **1.26-1.75x avg** cheaper @ 90% cache (`1.54-1.96x` Cost/Pass)<br>Up to **20x cheaper** & **64-70x fewer tok** Pure L1 |
| **[MiniWoB++ Smackdown](./02-miniwob-mcp/)** | 300 runs (20 tasks x 5 deterministic seeds), `gemini-3.8-flash` | `@playwright/mcp` & `chrome-devtools-mcp` | **100% Cold (20/20)**<br>**92.0%** All-100 (`93.9%` Exec-98) vs `100%` PW/CDT* | **2.09-2.23x faster** matched Warm (`9.32s` vs `19.45s`/`20.78s`)<br>**2.57-2.96x faster** Pure L1 (`6.55s` wall, **`395ms` engine**, `1.00` LLM) | **4.44-8.21x fewer tok** Warm<br>**11.24-23.25x fewer tok** Pure L1<br>**3.82-5.73x cheaper** @ 90% cache Pure L1 (`20/20` DBs `0` PII) |
| **[BU Bench V2.1](./03-bu-bench-v2/)** | 90 simultaneous 3-way MCP runs (`gpt-5.4-mini`) + 60 paired local headless `bcode` runs (`gpt-6.2-sol`) | `@playwright/mcp`, `chrome-devtools-mcp`, & Browser Use `bcode 0.1.20` | **#1 3-way: 26.3** (`24.9` Cold / `27.7` Warm) vs `22.3` PW / `22.2` CDT<br>**+5.23 pts** vs `bcode` (`58.6` vs `53.3`) | **2.32x faster** vs CDT (`29.7s` vs `68.9s`, `p=0.0047`)<br>**1.89x fewer browser calls** (`p=0.0000`) & **7.5x fewer screenshots** (`p=0.0000`) vs `bcode` | **5.34x fewer calling tok** & **2.19x cheaper** vs CDT (`p=0.0001`)<br>**4.2x fewer uncached tok** vs `bcode` (`p=0.0097`), `0` PII |
| **[Parameterized Live-Web Suite](./04-webvoyager-mcp/)** | 45 simultaneous runs across ArXiv, Coursera, HuggingFace, GitHub, and Wikipedia, `gemini-3.8-flash` | `@playwright/mcp` & `chrome-devtools-mcp` | **#1 SR: 100.0% (15/15)** vs `80.0%` PW / `93.3%` CDT | **1.67-1.98x faster** overall (`37.59s` vs `62.63s`/`74.24s`)<br>**2.57-2.90x fewer** LLM calls (`5.27` vs `15.27`/`13.53`) | **1.87-2.89x fewer** input tok<br>**1.70-2.12x lower** Cost/Pass @ 90% cache |

*\*MiniWoB++ disclosure: `@playwright/mcp` and `chrome-devtools-mcp` ran with arbitrary JavaScript `eval` enabled (invoked 218 times across 200 runs); PandaUse ran without JS `eval` in that sweep and encountered 2 Gemini daily quota `429` aborts on Warm (giving `92.0%` All-100, `93.9%` Exec-98, and `100%` on Cold 20/20 and Pure L1 54/54).*

---

## Architecture Overview

![PandaUse 3-Layer State Graph Architecture](./assets/architecture.svg)

PandaUse compiles UI navigation into a local, zero-PII SQLite state graph with three execution layers:

1. **Layer 1 (Graph Replay):** Deterministic Dijkstra replay over structurally matched UI states in ~50-400 ms with **0 LLM calls** and **$0 token cost**.
2. **Layer 2 (System-1 Decision):** Resolves fuzzy screens, drifted locators, and branches via a calibrated zero-output-token decision model (**Baseten Bison** default, plus Google and OpenAI providers) gated by a binary irreversibility safety check.
3. **Layer 3 (Host Agent Escalation):** Escalates novel screens or irreversible actions to the host agent (Claude, Codex, Gemini) and immediately teaches the graph for future runs without storing PII, screenshots, or parameter literals in SQLite.

---

## Benchmark Suites & Artifacts

### 1. WebArena-Verified (`shopping_admin`)
- **Harness:** [01-webarena-verified/run_bench.py](./01-webarena-verified/run_bench.py), [probe_modal.py](./01-webarena-verified/probe_modal.py)
- **Audit & Reports:** [AUDIT.md](./01-webarena-verified/AUDIT.md), [RESULTS.md](./01-webarena-verified/RESULTS.md), [STATUS.md](./01-webarena-verified/STATUS.md)
- **Raw Results:** [shopping_admin_30tasks.json](./01-webarena-verified/results/shopping_admin_30tasks.json), [shopping_admin_30tasks.md](./01-webarena-verified/results/shopping_admin_30tasks.md)
- **Note:** `01-webarena-verified/results/shopping_admin_30tasks.json` stores the `62d38ef` efficiency sweep (`76.7% 23/30`, `Exec-28: 82.1% / 43.68s`), while the headline audited `e037824` baseline (`93.3% 28/30`, `56.07s`) is documented in [RESULTS.md](./01-webarena-verified/RESULTS.md) and [AUDIT.md](./01-webarena-verified/AUDIT.md).

### 2. MiniWoB++ Matched MCP Smackdown
- **Harness:** [02-miniwob-mcp/run_bench.py](./02-miniwob-mcp/run_bench.py)
- **Audit & Reports:** [AUDIT.md](./02-miniwob-mcp/AUDIT.md), [RESULTS.md](./02-miniwob-mcp/RESULTS.md), [STATUS.md](./02-miniwob-mcp/STATUS.md)
- **Raw Results:** [miniwob_20x5.json](./02-miniwob-mcp/results/miniwob_20x5.json), [miniwob_20x5.md](./02-miniwob-mcp/results/miniwob_20x5.md)

### 3. BU Bench V2.1 (3-Way MCP & Paired Local `bcode`)
- **Harnesses:** [03-bu-bench-v2/run_bench.py](./03-bu-bench-v2/run_bench.py), [run_bcode_bench.py](./03-bu-bench-v2/run_bcode_bench.py), [run_bcode_local_bench.py](./03-bu-bench-v2/run_bcode_local_bench.py)
- **Audit & Reports:** [AUDIT.md](./03-bu-bench-v2/AUDIT.md), [RESULTS.md](./03-bu-bench-v2/RESULTS.md), [STATUS.md](./03-bu-bench-v2/STATUS.md)
- **Raw Results:**
  - 3-Way MCP: [bubench_15tasks.json](./03-bu-bench-v2/results/bubench_15tasks.json), [bubench_15tasks.md](./03-bu-bench-v2/results/bubench_15tasks.md)
  - Paired Local `bcode`: [bcode_local_gpt62sol_30tasks_paired.json](./03-bu-bench-v2/results/bcode_local_gpt62sol_30tasks_paired.json), [bcode_local_gpt62sol_30tasks_paired.md](./03-bu-bench-v2/results/bcode_local_gpt62sol_30tasks_paired.md)

### 4. Parameterized Live-Web Suite (WebVoyager Domains + Wikipedia)
- **Harness:** [04-webvoyager-mcp/run_bench.py](./04-webvoyager-mcp/run_bench.py)
- **Audit & Status:** [AUDIT.md](./04-webvoyager-mcp/AUDIT.md), [STATUS.md](./04-webvoyager-mcp/STATUS.md)
- **Raw Results:** [webvoyager_15tasks.json](./04-webvoyager-mcp/results/webvoyager_15tasks.json), [webvoyager_15tasks.md](./04-webvoyager-mcp/results/webvoyager_15tasks.md)

### 5. OSWorld-Verified (Ubuntu Desktop)
- **Harnesses:** [05-osworld-verified/run_bench.py](./05-osworld-verified/run_bench.py), [task_runner.py](./05-osworld-verified/task_runner.py), [vm_lifecycle.py](./05-osworld-verified/vm_lifecycle.py), [stage_modal.py](./05-osworld-verified/stage_modal.py), [cua_mcp.py](./05-osworld-verified/cua_mcp.py)
- **Raw Results:**
  - `claude-opus-5-5` baseline & original: [osworld_10tasks_claude_opus55.json](./05-osworld-verified/results/osworld_10tasks_claude_opus55.json)
  - `claude-opus-5-5` Bison opt: [osworld_10tasks_claude_opus55_bison_opt.json](./05-osworld-verified/results/osworld_10tasks_claude_opus55_bison_opt.json)
  - `claude-opus-5-5` Bison v2 (default): [osworld_10tasks_claude_opus55_bison_v2.json](./05-osworld-verified/results/osworld_10tasks_claude_opus55_bison_v2.json)
  - `gemini-3.6-flash`: [osworld_10tasks_gemini36flash.json](./05-osworld-verified/results/osworld_10tasks_gemini36flash.json)
  - `gpt-5.4-mini`: [osworld_10tasks_gpt54mini.json](./05-osworld-verified/results/osworld_10tasks_gpt54mini.json)

### 6. Cua Driver Bench (macOS & Linux Native Desktop)
- **Sanitized Per-Task Results:**
  - macOS full sweep (foreground + background): [cdb_macos_mini_opus55.json](./07-cua-driver-bench/results/cdb_macos_mini_opus55.json)
  - macOS R5 foreground warm replay: [cdb_macos_mini_opus55_r5_fg.json](./07-cua-driver-bench/results/r5_macos/cdb_macos_mini_opus55_r5_fg.json)
  - Linux full sweep (foreground + background): [cdb_benchlab_opus55.json](./07-cua-driver-bench/results/cdb_benchlab_opus55.json)
  - Linux R5 foreground warm replay: [cdb_benchlab_opus55_r5_fg.json](./07-cua-driver-bench/results/r5_linux/cdb_benchlab_opus55_r5_fg.json)

### Shared Harness Utilities & Ablation Reports
- **Shared utilities:** [common/mcp_agent.py](./common/mcp_agent.py), [common/har_proxy.py](./common/har_proxy.py), [common/modal_image.py](./common/modal_image.py), [common/build_image.py](./common/build_image.py)
- **A/B Architecture Experiments:**
  - [Low-Risk SOTA Bundle](./experiments/exp-low-risk.md) (merged)
  - [P3 Bisimulation State Abstraction](./experiments/exp-p3-bisimulation.md)
  - [P5 Read-Only `extract` Tool](./experiments/exp-p5-extract.md)
  - [P8 Bounded Batch `extract_each`](./experiments/exp-p8-batch.md)
  - [Visual UI Parsing for `<canvas>` / SVG Apps](./experiments/exp-visual-ui-parse.md) (merged)

---

## Reproducing Results

### 1. Run PandaUse Locally via MCP

```bash
npx -y @pandause/pandause
```

Set your Layer 2 decision model key (optional; omit to run Layer 1 + Layer 3 only):

```bash
export BASETEN_API_KEY="<baseten-api-key>"   # Default Layer 2 (Baseten Bison)
# Or alternative Layer 2 providers:
export GEMINI_API_KEY="<gemini-api-key>"
export OPENAI_API_KEY="<openai-api-key>"
```

### 2. Run the Modal Benchmark Harnesses

Build a Linux `amd64` binary from [panda-use/pandause](https://github.com/panda-use/pandause) (or point `PANDAUSE_BIN` to your compiled binary), authenticate with [Modal](https://modal.com), and export the API keys required for the suite you want to run:

```bash
export PANDAUSE_BIN=/path/to/pandause-linux-amd64
export BASETEN_API_KEY="..."
export GEMINI_API_KEY="..."
export OPENAI_API_KEY="..."
export ANTHROPIC_API_KEY="..."

# 1. WebArena-Verified (shopping_admin)
modal run 01-webarena-verified/run_bench.py

# 2. MiniWoB++ Matched MCP Smackdown
modal run 02-miniwob-mcp/run_bench.py

# 3. BU Bench V2.1 (3-Way MCP and Paired Local bcode)
modal run 03-bu-bench-v2/run_bench.py
modal run 03-bu-bench-v2/run_bcode_local_bench.py

# 4. Parameterized Live-Web Suite
modal run 04-webvoyager-mcp/run_bench.py

# 5. OSWorld-Verified Desktop
python3 05-osworld-verified/run_bench.py --model claude-opus-5-5 --agents stategraph-mcp,claude-computer-use --warm
```

---

## License

MIT License. See [LICENSE](./LICENSE).
