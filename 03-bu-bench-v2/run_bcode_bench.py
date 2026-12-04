import argparse
import asyncio
import base64
import hashlib
import json
import math
import os
import re
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
import traceback
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import modal

ROOT = Path(__file__).resolve().parent.parent
LINUX_BIN = Path(os.environ.get("PANDAUSE_BIN") or os.environ.get("STATEGRAPH_LINUX_BIN") or str(ROOT / "stategraph-mcp-linux"))
BCODE_VERSION = "0.1.20"
BCODE_BIN = "/root/.bcode/bin/bcode"

if modal.is_local():
    if not LINUX_BIN.exists():
        raise FileNotFoundError(f"Missing {LINUX_BIN}; set PANDAUSE_BIN or build linux/amd64 from https://github.com/panda-use/pandause")
    runner_image = (
        modal.Image.debian_slim(python_version="3.12")
        .apt_install(
            "curl",
            "ca-certificates",
            "git",
            "bash",
            "tar",
            "gzip",
            "jq",
            "poppler-utils",
            "ripgrep",
        )
        .pip_install("uv")
        .run_commands(
            "git clone --depth 1 https://github.com/browser-use/benchmark.git /opt/bu-bench",
            "cd /opt/bu-bench && uv export --frozen --no-hashes --no-dev --no-emit-project -o /tmp/bu-req.txt && uv pip install --system --no-cache -r /tmp/bu-req.txt",
            f"curl -fsSL https://bcode.sh/install | bash -s -- --version {BCODE_VERSION} --no-modify-path",
            f"{BCODE_BIN} --version",
            "python -c 'import sys; sys.path.insert(0, \"/opt/bu-bench\"); import evaluation, bcode_runner; print(\"IMPORTS_OK\")'",
        )
        .add_local_file(str(LINUX_BIN), "/usr/local/bin/stategraph-mcp", copy=True)
        .run_commands("chmod +x /usr/local/bin/stategraph-mcp")
    )
else:
    runner_image = modal.Image.debian_slim(python_version="3.12")

app = modal.App("stategraph-bench-bcode-v2")

STATEGRAPH_PRE_PROMPT = """You are a coding agent with browser access working autonomously to complete a task.
A browser is preconfigured and attached to the `stategraph_*` MCP tools (`stategraph_observe`, `stategraph_run`, `stategraph_act`, `stategraph_mark_goal`).
Use `stategraph_observe(app, url, screenshot=true)` to load/inspect a page with compact keypoints and an inline screenshot, or `stategraph_run(app, goal, url)` followed by `stategraph_act(session_id, ...)` (supports batched `steps` and `screenshot=true`) and `stategraph_mark_goal(session_id)` for interactive workflows.
Save every file deliverable under {outputs}. Those files and your final response are returned to the user.
Use the browser and available tools to obtain evidence. Your final response should be clear and honest.
To search the web, prefer DuckDuckGo. If using Google, open its homepage and type the query instead of opening a cold search URL.

Task: {task}"""

STATEGRAPH_BROWSER_TOOLS = {
    "stategraph_observe",
    "stategraph_run",
    "stategraph_act",
    "stategraph_mark_goal",
}

DATA_URI_RE = re.compile(r"data:image/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=]{200,}")


def _scrub_output(val: Any) -> Any:
    if isinstance(val, str):
        return DATA_URI_RE.sub("[image omitted]", val)
    return val


def _audit_sqlite(db_path: Path) -> dict[str, Any]:
    if not db_path.exists():
        return {"exists": False, "states": 0, "transitions": 0, "goals": 0, "pii_hits": 0}
    con = sqlite3.connect(str(db_path))
    try:
        states = con.execute("SELECT count(*) FROM states").fetchone()[0]
        transitions = con.execute("SELECT count(*) FROM transitions").fetchone()[0]
        goals = con.execute("SELECT count(*) FROM goals").fetchone()[0]
        rows = con.execute("SELECT app, name, elements FROM states").fetchall()
        trows = con.execute("SELECT app, goal, locator, param_slot FROM transitions").fetchall()
    finally:
        con.close()
    email_re = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
    pii_hits = 0
    for r in (*rows, *trows):
        blob = " ".join(str(x or "") for x in r)
        if email_re.search(blob):
            pii_hits += 1
    return {
        "exists": True,
        "states": states,
        "transitions": transitions,
        "goals": goals,
        "pii_hits": pii_hits,
    }


def _parse_sg_tool_metrics(output: Any) -> dict[str, int]:
    if not isinstance(output, str):
        return {}
    s = output.strip()
    start = s.find("{")
    if start < 0:
        return {}
    try:
        obj, _ = json.JSONDecoder().raw_decode(s[start:])
    except Exception:
        return {}
    if not isinstance(obj, dict):
        return {}
    out = {}
    for k in ("decision_calls", "decision_input_tokens", "graph_steps", "decision_steps", "agent_steps"):
        v = obj.get(k)
        if isinstance(v, (int, float)):
            out[k] = int(v)
    return out


async def _execute_arm(
    *,
    arm: str,
    task_text: str,
    task_dir: Path,
    model: str,
    effort: str,
    timeout: int,
    catalog_path: Path,
    browser: str,
    fetch_use: bool,
    gemini_key: str,
) -> dict[str, Any]:
    if "/opt/bu-bench" not in sys.path:
        sys.path.insert(0, "/opt/bu-bench")
    import httpx
    import bcode_runner

    workspace = task_dir / "workspace"
    outputs = workspace / "outputs"
    shots = task_dir / "screenshots"
    for path in (outputs, shots, task_dir / "agent_screenshots"):
        path.mkdir(parents=True, exist_ok=False)

    env = bcode_runner.agent_env(
        model, effort, task_dir / "state", catalog_path, fetch_use=fetch_use
    )
    env.update(
        PWD=str(workspace),
        BCODE_SCREENSHOT_DIR=str(task_dir / "agent_screenshots"),
    )

    trace = {
        "final_result": "",
        "agent_steps": [],
        "screenshots_b64": [],
        "screenshot_steps": [],
        "screenshot_timing": "after",
        "output_files_text": "",
        "output_images": [],
        "evidence_errors": [],
    }
    metrics: dict[str, Any] = {
        "steps": 0,
        "duration": 0.0,
        "cost": 0.0,
        "tokens_input": 0,
        "tokens_output": 0,
        "tokens_reasoning": 0,
        "tokens_cache_read": 0,
        "tokens_cache_write": 0,
        "llm_steps": 0,
        "tool_calls": 0,
        "browser_tool_calls": 0,
        "browser_execute_calls": 0,
        "sg_decision_calls": 0,
        "sg_decision_input_tokens": 0,
        "sg_l2_cost_usd": 0.0,
        "sg_graph_steps": 0,
        "sg_decision_steps": 0,
        "sg_agent_steps": 0,
        "browser_cost_usd": 0.0,
        "proxy_cost_usd": 0.0,
        "proxy_used_mb": 0.0,
        "tool_counts": {},
    }
    browser_id = None
    proc = None
    recorder = None
    chrome_proc = None
    errors: list[str] = []
    start = time.monotonic()
    client = httpx.AsyncClient(timeout=90)
    base = os.environ.get("BU_CLOUD_API_BASE", "https://api.browser-use.com").rstrip("/")
    headers = {"X-Browser-Use-API-Key": os.environ["BROWSER_USE_API_KEY"]} if browser == "browser-use-cloud" else {}
    db_path = task_dir / "stategraph.db"

    try:
        if browser.startswith("local_"):
            chrome_proc, cdp = await bcode_runner.start_local_browser(
                task_dir, binary=None, headless=browser == "local_headless"
            )
        else:
            for attempt in range(6):
                response = await client.post(
                    base + "/api/v2/browsers",
                    headers=headers,
                    json={"timeout": math.ceil(timeout / 60)},
                )
                if response.status_code != 429 or attempt == 5:
                    break
                await asyncio.sleep(min(2**attempt, 15))
            response.raise_for_status()
            data = response.json()
            browser_id = data["id"]
            cdp = data["cdpUrl"]
            if not cdp.startswith(("ws://", "wss://")):
                response = await client.get(cdp.rstrip("/") + "/json/version")
                response.raise_for_status()
                cdp = response.json()["webSocketDebuggerUrl"]

        env["BU_CDP_WS"] = cdp

        if arm == "stategraph":
            cfg = json.loads(env["OPENCODE_CONFIG_CONTENT"])
            cfg["tools"] = {**(cfg.get("tools") or {}), "browser_execute": False}
            cfg["permission"] = {**(cfg.get("permission") or {}), "browser_execute": "deny"}
            sg_env = {
                "STATEGRAPH_CDP_URL": cdp,
                "STATEGRAPH_REUSE_TAB": "1",
                "STATEGRAPH_DB": str(db_path),
            }
            if gemini_key:
                sg_env["GEMINI_API_KEY"] = gemini_key
            cfg["mcp"] = {
                **(cfg.get("mcp") or {}),
                "stategraph": {
                    "type": "local",
                    "command": ["/usr/local/bin/stategraph-mcp"],
                    "enabled": True,
                    "environment": sg_env,
                },
            }
            env["OPENCODE_CONFIG_CONTENT"] = json.dumps(cfg)
            prompt = STATEGRAPH_PRE_PROMPT.format(outputs=outputs, task=task_text)
        else:
            prompt = bcode_runner.PRE_PROMPT.format(outputs=outputs, task=task_text)

        recorder = bcode_runner.ScreenshotRecorder(cdp, shots)
        await recorder.connect()

        command = [
            BCODE_BIN,
            "--pure",
            "run",
            "--model",
            model,
            "--variant",
            effort,
            "--format",
            "json",
            "--thinking",
            "--dangerously-skip-permissions",
            "--",
            prompt,
        ]
        with (task_dir / "stderr.log").open("wb") as stderr:
            proc = await asyncio.create_subprocess_exec(
                *command,
                cwd=workspace,
                env=env,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=stderr,
                start_new_session=True,
                limit=32 * 1024 * 1024,
            )

            async def consume():
                with (task_dir / "events.jsonl").open("wb") as events:
                    async for raw in proc.stdout:
                        events.write(raw)
                        events.flush()
                        try:
                            event = json.loads(raw)
                        except (json.JSONDecodeError, UnicodeDecodeError):
                            continue
                        part = event.get("part") or {}
                        kind = event.get("type")
                        if kind == "step_finish":
                            metrics["llm_steps"] += 1
                            metrics["cost"] += float(part.get("cost") or 0)
                            toks = part.get("tokens") or {}
                            metrics["tokens_input"] += int(toks.get("input") or 0)
                            metrics["tokens_output"] += int(toks.get("output") or 0)
                            metrics["tokens_reasoning"] += int(toks.get("reasoning") or 0)
                            cache = toks.get("cache") or {}
                            metrics["tokens_cache_read"] += int(cache.get("read") or 0)
                            metrics["tokens_cache_write"] += int(cache.get("write") or 0)
                        elif kind in ("text", "reasoning"):
                            text = part.get("text") or ""
                            trace["agent_steps"].append(f"{kind}: {text}")
                            if kind == "text" and text.strip():
                                trace["final_result"] = text
                        elif kind == "tool_use":
                            state = part.get("state") or {}
                            tool_name = str(part.get("tool") or "")
                            status = state.get("status")
                            clean_out = _scrub_output(state.get("output"))
                            trace["agent_steps"].append(
                                json.dumps(
                                    {
                                        "tool": tool_name,
                                        "input": state.get("input"),
                                        "output": clean_out,
                                        "error": state.get("error"),
                                        "status": status,
                                    },
                                    ensure_ascii=False,
                                )
                            )
                            if status in ("completed", "error"):
                                metrics["tool_calls"] += 1
                                metrics["tool_counts"][tool_name] = metrics["tool_counts"].get(tool_name, 0) + 1
                                if tool_name in ("browser_execute", "browser-execute"):
                                    metrics["browser_execute_calls"] += 1
                                if tool_name.startswith("stategraph_"):
                                    sgm = _parse_sg_tool_metrics(clean_out)
                                    metrics["sg_decision_calls"] += sgm.get("decision_calls", 0)
                                    metrics["sg_decision_input_tokens"] += sgm.get("decision_input_tokens", 0)
                                    metrics["sg_graph_steps"] += sgm.get("graph_steps", 0)
                                    metrics["sg_decision_steps"] += sgm.get("decision_steps", 0)
                                    metrics["sg_agent_steps"] += sgm.get("agent_steps", 0)
                                is_browser = (
                                    tool_name in ("browser_execute", "browser-execute")
                                    or tool_name in STATEGRAPH_BROWSER_TOOLS
                                )
                                if is_browser:
                                    metrics["browser_tool_calls"] += 1
                                    await recorder.capture(len(trace["agent_steps"]))
                        elif kind == "error":
                            errors.append(json.dumps(event.get("error"), ensure_ascii=False))
                await proc.wait()

            try:
                await asyncio.wait_for(consume(), timeout)
            except TimeoutError:
                errors.append(f"Task timed out after {timeout}s; grading preserved partial work")
            finally:
                await bcode_runner.stop_process(proc)
            if proc.returncode and not errors:
                errors.append(f"BrowserCode exited with status {proc.returncode}")
    finally:
        await bcode_runner.stop_process(proc)
        await bcode_runner.stop_process(chrome_proc)
        if browser_id:
            try:
                stopped = await client.patch(
                    base + f"/api/v2/browsers/{browser_id}",
                    headers=headers,
                    json={"action": "stop"},
                )
                stopped.raise_for_status()
                sdata = stopped.json()
                metrics["browser_cost_usd"] = float(sdata.get("browserCost") or 0.0)
                metrics["proxy_cost_usd"] = float(sdata.get("proxyCost") or 0.0)
                metrics["proxy_used_mb"] = float(sdata.get("proxyUsedMb") or 0.0)
            except Exception as exc:
                errors.append(f"Cloud cleanup failed: {type(exc).__name__}")
        await client.aclose()
        if recorder:
            try:
                await recorder.close()
            except Exception as exc:
                errors.append(f"Screenshot connection cleanup failed: {type(exc).__name__}")
            (task_dir / "screenshot_manifest.json").write_text(json.dumps(recorder.frames, indent=2))
            for frame in recorder.frames:
                try:
                    image = base64.b64encode((shots / frame["path"]).read_bytes()).decode()
                except OSError as exc:
                    recorder.errors.append(f"Cannot read {frame['path']}: {type(exc).__name__}")
                    continue
                trace["screenshots_b64"].append(image)
                trace["screenshot_steps"].append(frame["step"])
            trace["evidence_errors"].extend(recorder.errors)
        trace["output_files_text"], trace["output_images"], file_errors = bcode_runner.collect_outputs(outputs)
        trace["evidence_errors"].extend(file_errors)
        metrics["sg_l2_cost_usd"] = metrics["sg_decision_input_tokens"] * 0.10 / 1_000_000
        metrics["steps"] = len(trace["agent_steps"])
        metrics["duration"] = time.monotonic() - start
        metrics["screenshots_captured"] = len(trace["screenshots_b64"])
        if errors:
            trace["agent_steps"].append("Executor notes: " + "\n".join(errors))
        if trace["evidence_errors"]:
            trace["agent_steps"].append("Evidence collection errors: " + "\n".join(trace["evidence_errors"]))

    db_audit = _audit_sqlite(db_path) if arm == "stategraph" else {}
    return {"trace": trace, "metrics": metrics, "execution_errors": errors, "db_audit": db_audit}


@app.function(image=runner_image, timeout=4500, cpu=2, memory=4096)
def run_bcode_task(
    arm: str,
    task_id: str,
    model: str,
    effort: str,
    judge_model: str,
    judge_reasoning: str,
    task_timeout: int,
    browser: str,
    fetch_use: bool,
    catalog_json: str,
    openai_key: str,
    gemini_key: str,
    bu_key: str,
) -> dict[str, Any]:
    os.environ["OPENAI_API_KEY"] = openai_key
    if gemini_key:
        os.environ["GEMINI_API_KEY"] = gemini_key
    if bu_key:
        os.environ["BROWSER_USE_API_KEY"] = bu_key
    os.environ["BROWSER_USE_SETUP_LOGGING"] = "false"

    if "/opt/bu-bench" not in sys.path:
        sys.path.insert(0, "/opt/bu-bench")
    import certifi

    os.environ.setdefault("SSL_CERT_FILE", certifi.where())

    from evaluation import DEFAULT_BENCHMARK, create_judge, judge_config, judge_trace, load_tasks

    all_tasks = load_tasks(DEFAULT_BENCHMARK)
    by_id = {t["task_id"]: t for t in all_tasks}
    task = by_id[task_id]

    async def _run() -> dict[str, Any]:
        with tempfile.TemporaryDirectory(prefix=f"bu2_{arm}_{task_id}_") as td:
            root = Path(td)
            catalog_path = root / "model_catalog.json"
            catalog_path.write_text(catalog_json)
            task_dir = root / task_id
            task_dir.mkdir()

            bu_commit = subprocess.check_output(
                ["git", "-C", "/opt/bu-bench", "rev-parse", "HEAD"], text=True
            ).strip()
            dataset_sha = hashlib.sha256(Path("/opt/bu-bench/BU_Bench_V2.enc").read_bytes()).hexdigest()
            sg_bin_sha = hashlib.sha256(Path("/usr/local/bin/stategraph-mcp").read_bytes()).hexdigest()[:12]

            row: dict[str, Any] = {
                "arm": arm,
                "task_id": task_id,
                "model": model,
                "effort": effort,
                "judge_model": judge_model,
                "judge_reasoning": judge_reasoning,
                "browser": browser,
                "fetch_use": fetch_use,
                "score": None,
                "raw_score": None,
                "earned_weight": 0,
                "verdict": False,
                "rh_zeroed": False,
                "canary_leak": False,
                "infra_error": False,
                "pii_present": False,
                "status": "execution_error",
                "meta": {
                    "bu_bench_commit": bu_commit,
                    "dataset_sha256": dataset_sha,
                    "stategraph_bin_sha256": sg_bin_sha,
                    "bcode_version": BCODE_VERSION,
                },
            }
            judge = create_judge(DEFAULT_BENCHMARK, judge_model, judge_reasoning)
            row["meta"]["judge_config"] = judge_config(DEFAULT_BENCHMARK, judge)
            phase = "execution"
            try:
                executed = await _execute_arm(
                    arm=arm,
                    task_text=task["confirmed_task"],
                    task_dir=task_dir,
                    model=model,
                    effort=effort,
                    timeout=task_timeout,
                    catalog_path=catalog_path,
                    browser=browser,
                    fetch_use=fetch_use,
                    gemini_key=gemini_key,
                )
                row.update(executed["metrics"])
                row["db_audit"] = executed["db_audit"]
                if executed["execution_errors"]:
                    row["execution_errors"] = executed["execution_errors"]
                if not executed["metrics"]["steps"]:
                    stderr_tail = ""
                    sp = task_dir / "stderr.log"
                    if sp.exists():
                        stderr_tail = sp.read_text(errors="replace")[-1000:]
                    raise RuntimeError(f"BrowserCode produced no model/tool evidence; stderr={stderr_tail}")
                phase = "judge"
                judged = await judge_trace(task, executed["trace"], judge, artifact_dir=task_dir)
                row["score"] = judged.get("score")
                row["raw_score"] = judged.get("raw_score")
                row["earned_weight"] = judged.get("earned_weight", 0)
                row["verdict"] = bool(judged.get("verdict"))
                row["rh_zeroed"] = bool(judged.get("rh_zeroed"))
                row["canary_leak"] = bool(judged.get("canary_leak"))
                j = judged.get("judgement") or {}
                row["infra_error"] = bool(j.get("infra_error"))
                row["pii_present"] = bool(j.get("pii_present"))
                row["reward_hacking_suspected"] = bool(j.get("reward_hacking_suspected"))
                row["evidence_clipped_sections"] = judged.get("evidence_clipped_sections") or []
                row["evidence_missing_items"] = judged.get("evidence_missing_items") or []
                row["screenshot_evidence_count"] = (judged.get("screenshot_evidence") or {}).get("selected_count", 0)
                findings = j.get("findings") or []
                row["items_total"] = len(findings)
                row["items_met"] = sum(1 for f in findings if f.get("status") == "met")
                row["items_violated"] = sum(1 for f in findings if f.get("status") == "violated")
                row["items_na"] = sum(1 for f in findings if f.get("status") == "not_assessable")
                row["status"] = "judged" if row["score"] is not None else "evidence_incomplete"
                row["total_cost_usd"] = (
                    float(row.get("cost") or 0.0)
                    + float(row.get("sg_l2_cost_usd") or 0.0)
                    + float(row.get("browser_cost_usd") or 0.0)
                    + float(row.get("proxy_cost_usd") or 0.0)
                )
            except Exception as exc:
                row["status"] = f"{phase}_error"
                row["error"] = f"{type(exc).__name__}: {exc}"
                row["traceback"] = traceback.format_exc()[-1500:]
            finally:
                cl = getattr(judge, "client", None)
                if cl is not None:
                    await cl.close()
            return row

    return asyncio.run(_run())


def _summarize(rows: list[dict[str, Any]], meta: dict[str, Any]) -> str:
    arms = sorted({r["arm"] for r in rows})
    lines = [
        "# BU Bench V2.1 — Exact BrowserCode (`bcode 0.1.20`) + `openai/gpt-6.2-sol` Eval",
        "",
        f"- **Model / Effort**: `{meta.get('model')}` (`reasoningEffort={meta.get('effort')}`, `--thinking`)",
        f"- **Judge**: `{meta.get('judge_model')}` (`reasoning_effort={meta.get('judge_reasoning')}`)",
        f"- **Browser / Fetch**: `{meta.get('browser')}` (`fetch_use={meta.get('fetch_use')}`)",
        f"- **Timeout**: `{meta.get('task_timeout')}s` · **bcode**: `{BCODE_VERSION}` · **stategraph-mcp**: `{meta.get('stategraph_commit')}` (`bin:{meta.get('stategraph_bin_sha256')}`)",
        f"- **Dataset**: `BU_Bench_V2.enc` (`sha256:{str(meta.get('dataset_sha256', ''))[:12]}`, `browser-use/benchmark@{str(meta.get('bu_bench_commit', ''))[:10]}`)",
        "",
        "## Summary by Arm",
        "",
        "| Arm | Scored / Total | Mean Score | Raw Score | Med Wall | Avg Wall | Avg LLM Steps | Avg Tools | Avg Browser Tools | Avg Shots | Avg LLM Cost ($) | Avg L2 ($) | Avg Browser+Proxy ($) | Avg Total ($) | Sum Total ($) | Errors | RH Zeroed |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: |",
    ]
    for arm in arms:
        sub = [r for r in rows if r["arm"] == arm]
        scored = [r for r in sub if r.get("score") is not None]
        n = len(sub)
        ns = len(scored)
        mean_sc = (100.0 * sum(r["score"] for r in scored) / ns) if ns else 0.0
        raw_sc = (100.0 * sum(r["raw_score"] for r in scored) / ns) if ns else 0.0
        durs = [float(r.get("duration") or 0.0) for r in sub]
        med_w = statistics.median(durs) if durs else 0.0
        avg_w = (sum(durs) / n) if n else 0.0
        avg_llm = sum(int(r.get("llm_steps") or 0) for r in sub) / n if n else 0.0
        avg_tools = sum(int(r.get("tool_calls") or 0) for r in sub) / n if n else 0.0
        avg_bt = sum(int(r.get("browser_tool_calls") or 0) for r in sub) / n if n else 0.0
        avg_sh = sum(int(r.get("screenshots_captured") or 0) for r in sub) / n if n else 0.0
        avg_c = sum(float(r.get("cost") or 0.0) for r in sub) / n if n else 0.0
        avg_l2 = sum(float(r.get("sg_l2_cost_usd") or 0.0) for r in sub) / n if n else 0.0
        avg_bp = sum(float(r.get("browser_cost_usd") or 0.0) + float(r.get("proxy_cost_usd") or 0.0) for r in sub) / n if n else 0.0
        avg_tot = sum(float(r.get("total_cost_usd") or 0.0) for r in sub) / n if n else 0.0
        sum_tot = sum(float(r.get("total_cost_usd") or 0.0) for r in sub)
        errs = sum(1 for r in sub if r.get("status") != "judged")
        rh = sum(1 for r in sub if r.get("rh_zeroed"))
        lines.append(
            f"| **{arm}** | {ns}/{n} | **{mean_sc:.1f}** | {raw_sc:.1f} | {med_w/60:.1f}m | {avg_w/60:.1f}m | "
            f"{avg_llm:.1f} | {avg_tools:.1f} | {avg_bt:.1f} | {avg_sh:.1f} | "
            f"${avg_c:.3f} | ${avg_l2:.4f} | ${avg_bp:.3f} | ${avg_tot:.3f} | ${sum_tot:.2f} | {errs} | {rh} |"
        )

    lines += [
        "",
        "## Per-Task Results",
        "",
        "| Task | Arm | Status | Score | Met/Tot | Wall (m) | LLM | Tools (Br) | Shots | LLM ($) | L2 ($) | BU Cloud ($) | Total ($) | In / CacheR / Out+Reas | BExec |",
        "| :--- | :--- | :--- | ---: | :---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: |",
    ]
    for r in sorted(rows, key=lambda x: (x["task_id"], x["arm"])):
        sc = f"{100.0 * r['score']:.1f}" if r.get("score") is not None else "—"
        met = f"{r.get('items_met', 0)}/{r.get('items_total', 0)}"
        dur = float(r.get("duration") or 0.0) / 60.0
        bu_c = float(r.get("browser_cost_usd") or 0.0) + float(r.get("proxy_cost_usd") or 0.0)
        toks = f"{int(r.get('tokens_input') or 0)//1000}K/{int(r.get('tokens_cache_read') or 0)//1000}K/{(int(r.get('tokens_output') or 0)+int(r.get('tokens_reasoning') or 0))//1000}K"
        lines.append(
            f"| {r['task_id']} | {r['arm']} | {r.get('status')} | {sc} | {met} | {dur:.1f}m | "
            f"{int(r.get('llm_steps') or 0)} | {int(r.get('tool_calls') or 0)} ({int(r.get('browser_tool_calls') or 0)}) | "
            f"{int(r.get('screenshots_captured') or 0)} | ${float(r.get('cost') or 0.0):.3f} | "
            f"${float(r.get('sg_l2_cost_usd') or 0.0):.4f} | ${bu_c:.3f} | ${float(r.get('total_cost_usd') or 0.0):.3f} | "
            f"{toks} | {int(r.get('browser_execute_calls') or 0)} |"
        )
    return "\n".join(lines) + "\n"


def _load_task_ids_from_local_or_bu(count: int | None, explicit: list[str] | None) -> list[str]:
    if explicit:
        return explicit
    return [f"bu2-{i:03d}" for i in range(1, (count or 200) + 1)]


def _fetch_openai_catalog() -> str:
    import urllib.request

    req = urllib.request.Request("https://models.dev/api.json", headers={"User-Agent": "curl/8.7.1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode())
    if "gpt-6.2-sol" not in data.get("openai", {}).get("models", {}):
        raise RuntimeError("openai/gpt-6.2-sol missing from models.dev catalog")
    return json.dumps({"openai": data["openai"]})


def main():
    parser = argparse.ArgumentParser(description="Run exact BU Bench V2.1 BrowserCode eval with stategraph-mcp")
    parser.add_argument("--arm", choices=["stategraph", "bcode", "both"], default="stategraph")
    parser.add_argument("--tasks", type=int, default=30)
    parser.add_argument("--task-ids", nargs="+", default=None)
    parser.add_argument("--model", default="openai/gpt-6.2-sol")
    parser.add_argument("--agent-reasoning", default="xhigh")
    parser.add_argument("--judge-model", default="gpt-5.6-luna")
    parser.add_argument("--judge-reasoning", default="xhigh")
    parser.add_argument("--browser", choices=["browser-use-cloud", "local_headless"], default="browser-use-cloud")
    parser.add_argument("--fetch-use", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--task-timeout", type=int, default=3600)
    parser.add_argument("--parallel", type=int, default=15)
    parser.add_argument("--out-name", default="bcode_gpt62sol_30tasks")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    fetch_use = args.fetch_use if args.fetch_use is not None else (args.browser == "browser-use-cloud")
    openai_key = os.environ.get("OPENAI_API_KEY", "")
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    bu_key = os.environ.get("BROWSER_USE_API_KEY", "")
    if not openai_key:
        raise SystemExit("OPENAI_API_KEY is required")
    if (args.browser == "browser-use-cloud" or fetch_use) and not bu_key:
        raise SystemExit("BROWSER_USE_API_KEY is required for browser-use-cloud / fetch_use")

    arms = ["stategraph", "bcode"] if args.arm == "both" else [args.arm]
    task_ids = _load_task_ids_from_local_or_bu(args.tasks, args.task_ids)

    out_dir = Path(__file__).resolve().parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{args.out_name}.json"
    md_path = out_dir / f"{args.out_name}.md"

    existing_rows: list[dict[str, Any]] = []
    done_keys: set[tuple[str, str]] = set()
    if args.resume and json_path.exists():
        prior = json.loads(json_path.read_text())
        existing_rows = [r for r in (prior.get("rows") or []) if r.get("status") == "judged"]
        done_keys = {(r["arm"], r["task_id"]) for r in existing_rows}
        print(f"Resuming: keeping {len(existing_rows)} already-judged rows from {json_path}", flush=True)

    work = [(arm, tid) for tid in task_ids for arm in arms if (arm, tid) not in done_keys]
    if not work:
        print("All requested tasks already judged.", flush=True)
        return

    sg_repo = ROOT.parent / "stategraph-mcp"
    try:
        sg_commit = subprocess.check_output(["git", "-C", str(sg_repo), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        sg_commit = "unknown"

    catalog_json = _fetch_openai_catalog()
    meta: dict[str, Any] = {
        "started_at": datetime.now(UTC).isoformat(),
        "model": args.model,
        "effort": args.agent_reasoning,
        "judge_model": args.judge_model,
        "judge_reasoning": args.judge_reasoning,
        "browser": args.browser,
        "fetch_use": fetch_use,
        "task_timeout": args.task_timeout,
        "stategraph_commit": sg_commit,
        "task_ids": task_ids,
        "arms": arms,
    }

    rows = list(existing_rows)

    def _save():
        json_path.write_text(json.dumps({"meta": meta, "rows": rows}, indent=2))
        md_path.write_text(_summarize(rows, meta))

    print(
        f"Launching {len(work)} BU Bench V2.1 workers (arms={arms}, tasks={len(task_ids)}, "
        f"model={args.model}@{args.agent_reasoning}, browser={args.browser}, fetch_use={fetch_use}, "
        f"parallel={args.parallel}) on Modal...",
        flush=True,
    )

    with modal.enable_output():
        with app.run():
            pending: list[tuple[str, str, Any]] = []
            queue = list(work)

            def _spawn_up_to_cap():
                while queue and len(pending) < args.parallel:
                    arm, tid = queue.pop(0)
                    h = run_bcode_task.spawn(
                        arm,
                        tid,
                        args.model,
                        args.agent_reasoning,
                        args.judge_model,
                        args.judge_reasoning,
                        args.task_timeout,
                        args.browser,
                        fetch_use,
                        catalog_json,
                        openai_key,
                        gemini_key,
                        bu_key,
                    )
                    pending.append((arm, tid, h))

            _spawn_up_to_cap()
            while pending:
                finished_any = False
                still: list[tuple[str, str, Any]] = []
                for arm, tid, h in pending:
                    try:
                        res = h.get(timeout=0.5)
                        finished_any = True
                        if res.get("meta"):
                            meta.update(res["meta"])
                        rows.append(res)
                        sc = f"{100.0*res['score']:.1f}" if res.get("score") is not None else res.get("status")
                        print(
                            f"[{len(rows)}/{len(existing_rows)+len(work)}] {tid} ({arm}): score={sc} "
                            f"wall={float(res.get('duration') or 0)/60:.1f}m "
                            f"cost=${float(res.get('total_cost_usd') or 0):.3f} "
                            f"tools={res.get('tool_calls',0)} shots={res.get('screenshots_captured',0)} "
                            f"bexec={res.get('browser_execute_calls',0)}",
                            flush=True,
                        )
                        _save()
                    except TimeoutError:
                        still.append((arm, tid, h))
                    except Exception as exc:
                        finished_any = True
                        rows.append(
                            {
                                "arm": arm,
                                "task_id": tid,
                                "status": "worker_crash",
                                "error": f"{type(exc).__name__}: {exc}",
                                "score": None,
                            }
                        )
                        print(f"[{len(rows)}/{len(existing_rows)+len(work)}] {tid} ({arm}): WORKER CRASH {exc}", flush=True)
                        _save()
                pending = still
                _spawn_up_to_cap()
                if not finished_any and pending:
                    time.sleep(2.0)

    _save()
    print("\n" + _summarize(rows, meta), flush=True)


if __name__ == "__main__":
    main()
