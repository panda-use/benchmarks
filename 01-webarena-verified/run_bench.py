import argparse
import asyncio
import json
import os
import re
import shutil
import sqlite3
import statistics
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit

import modal

ROOT = Path(__file__).resolve().parent.parent
for p in (str(ROOT), "/bench"):
    if p not in sys.path:
        sys.path.insert(0, p)

if modal.is_local():
    from common.modal_image import build_runner_image  # noqa: E402
    runner_image = build_runner_image()
else:
    runner_image = modal.Image.debian_slim(python_version="3.12")

TEMPLATES = {
    288: {"name": "reviews_mention_term", "type": "RETRIEVE", "task_ids": [11, 12, 13, 14, 15]},
    245: {"name": "reviews_low_rating_nicknames", "type": "RETRIEVE", "task_ids": [112, 113, 114, 115, 116]},
    364: {"name": "customer_by_phone", "type": "RETRIEVE", "task_ids": [208, 209, 210, 211, 212]},
    257: {"name": "cancel_order", "type": "MUTATE", "task_ids": [470, 471, 472, 473, 474]},
    242: {"name": "disable_product", "type": "MUTATE", "task_ids": [453, 454, 455, 456, 457]},
    275: {"name": "change_cms_page_title", "type": "MUTATE", "task_ids": [486, 487, 488, 489, 490]},
}

STOPWORDS = {
    "about", "best", "coming", "cookies", "crew", "enable", "fleece", "found", "from",
    "here", "home", "hoodie", "jacket", "leave", "neck", "needed", "page", "pant",
    "pants", "place", "policy", "privacy", "products", "pullover", "racer", "tank",
    "tanks", "this", "useful", "with", "world", "wrong", "yoga", "your",
}

app = modal.App("stategraph-bench-webarena-verified")


def _system_prompt(mcp_name: str, task_type: str, results_schema: dict | None, learned_goals: list[str]) -> str:
    if task_type == "RETRIEVE":
        if results_schema and results_schema.get("type") != "null":
            schema_hint = json.dumps(results_schema)
        else:
            schema_hint = "JSON array of items matching the task request (or null only when status is NOT_FOUND_ERROR)"
    else:
        schema_hint = "null"

    base = (
        "You are an expert browser automation agent operating Magento 2 Admin at http://localhost:7780/admin "
        "(you are already authenticated via auto-login headers; never try to log out).\n"
        f"Task type: {task_type}. Expected retrieved_data JSON schema: {schema_hint}.\n"
        "When the task is complete, respond ONLY with a single JSON object (no markdown prose):\n"
        '{"task_type": "' + task_type + '", "status": "SUCCESS" | "NOT_FOUND_ERROR", "retrieved_data": <value matching schema or null>}\n'
        "Response status rules:\n"
        "- For RETRIEVE tasks where results are found (or for count/aggregate queries even when the count is 0, e.g. [0]), "
        "return status=\"SUCCESS\" and retrieved_data as a JSON array matching the schema "
        "(e.g. [42], [0], [\"Alice Example\"], or [{\"name\":\"...\",\"email\":\"...\"}]).\n"
        "- For RETRIEVE item/entity lookup tasks where zero matching items/records exist on the site, "
        "return status=\"NOT_FOUND_ERROR\" and retrieved_data=null.\n"
        "- For MUTATE tasks, after completing and verifying the mutation (e.g. clicking Save/Cancel/OK and seeing confirmation), "
        "return status=\"SUCCESS\" and retrieved_data=null.\n"
    )
    if mcp_name == "stategraph-mcp":
        goals_str = ", ".join(learned_goals) if learned_goals else "(none yet)"
        base += (
            "\nYou are using stategraph-mcp (tools: run, act, observe, mark_goal, graph_info).\n"
            f"Learned goals already in graph for shopping_admin: {goals_str}\n"
            "Rules for stategraph-mcp:\n"
            "1. ALWAYS start with `run(app='shopping_admin', url='http://localhost:7780/admin', goal='<short_reusable_goal_name>', params={<extracted_dynamic_params>})`.\n"
            "   - Always use a generic, entity-free snake_case goal name (NEVER embed customer, product, page, or order names/IDs in `goal`).\n"
            "   - If a learned goal above matches this task's workflow, REUSE THAT EXACT goal name (strip the '(...)' suffix) and pass the exact parameter slot keys shown in parentheses!\n"
            "   - If no learned goal matches, invent a concise generic snake_case goal name (e.g. 'update_profile', 'export_report') and pass the task's variable values in `params` (e.g. {'city': 'Austin'}).\n"
            "2. If `run` returns status='done', the workflow already replayed deterministically! Read `keypoints` from the response and immediately output the final JSON answer (do not call extra tools unless the target result is missing).\n"
            "3. If `run` returns status='need_decision', guide it with `act(session_id=..., ...)` using element `[index]` from `keypoints` (you may batch multiple same-page form actions in `steps=[...]`). "
            "Prefer navigating via on-page menus/links/buttons and form filters rather than `action='open'` URL jumps, so steps compile into deterministic UI graph transitions. "
            "Whenever typing, selecting, or clicking a dynamic parameter value from `params`, pass `param_slot='<key>'` so future variations replay with 0 LLM calls.\n"
            "4. Once the target screen or mutation succeeds (never before clicking final Save/Cancel/OK/Search!), call `mark_goal(session_id=..., ok=true)` and then output the final JSON answer.\n"
        )
    elif mcp_name == "playwright-mcp":
        base += (
            "\nYou are using Playwright MCP. Start by calling browser_navigate to http://localhost:7780/admin, "
            "interact via accessibility refs, verify the result, and then output the final JSON answer."
        )
    elif mcp_name == "chrome-devtools-mcp":
        base += (
            "\nYou are using Chrome DevTools MCP. Start by navigating to http://localhost:7780/admin, "
            "take snapshots/interact with elements, verify the result, and then output the final JSON answer."
        )
    return base


def _mcp_server_spec(mcp_name: str, db_path: str) -> tuple[str, list[str], dict[str, str]]:
    if mcp_name == "stategraph-mcp":
        return (
            "/usr/local/bin/stategraph-mcp",
            [],
            {
                "STATEGRAPH_DB": db_path,
                "STATEGRAPH_HEADLESS": "1",
                "STATEGRAPH_FRESH": "1",
                "STATEGRAPH_BROWSER": "chrome",
                "STATEGRAPH_DECIDER": "google",
                "STATEGRAPH_CHROME_BIN": "/usr/bin/chromium",
            },
        )
    if mcp_name == "playwright-mcp":
        cmd = shutil.which("playwright-mcp") or shutil.which("mcp-server-playwright")
        args = ["--headless", "--no-sandbox", "--browser", "chromium", "--isolated"]
        if cmd:
            return cmd, args, {}
        return "npx", ["-y", "@playwright/mcp@latest"] + args, {}
    if mcp_name == "chrome-devtools-mcp":
        return (
            "chrome-devtools-mcp",
            [
                "--headless",
                "--isolated",
                "--executablePath",
                "/usr/bin/chromium",
                "--chromeArg=--no-sandbox",
                "--chromeArg=--disable-dev-shm-usage",
            ],
            {},
        )
    raise ValueError(f"unknown mcp: {mcp_name}")


def _extract_sensitive_checks(task_dumps: list[dict]) -> tuple[list[str], list[str]]:
    schema_keys = {"name", "email"}
    literals: set[str] = set()
    word_ids: set[str] = set()

    def _add_value(val: str):
        val = (val or "").strip()
        if not val:
            return
        if re.fullmatch(r"\d{2,6}", val):
            word_ids.add(val)
            return
        if len(val) >= 4 and val.lower() not in schema_keys:
            literals.add(val)
        for tok in re.findall(r"[A-Za-z]{4,}", val):
            low = tok.lower()
            if low not in STOPWORDS and low not in schema_keys:
                literals.add(low)
        digits = re.sub(r"\D", "", val)
        if len(digits) >= 7:
            literals.add(digits[-10:] if len(digits) >= 10 else digits)

    for td in task_dumps:
        intent = td.get("intent", "")
        for q in re.findall(r'"([^"]+)"', intent):
            if q.lower() not in schema_keys:
                _add_value(q)
        for ph in re.findall(r"\b\d{3}-\d{3}-\d{4}\b|\b\d{10}\b", intent):
            literals.add(ph)
        for k, v in (td.get("instantiation_dict") or {}).items():
            if k == "retrieved_data_format_spec":
                continue
            if isinstance(v, str):
                _add_value(v)
            elif isinstance(v, (int, float)):
                _add_value(str(v))
        eval0 = (td.get("eval") or [{}])[0]
        exp_data = (eval0.get("expected") or {}).get("retrieved_data")
        if isinstance(exp_data, list):
            for item in exp_data:
                if isinstance(item, str):
                    _add_value(item)
                elif isinstance(item, dict):
                    for v in item.values():
                        if isinstance(v, str):
                            _add_value(v)

    return sorted(literals), sorted(word_ids)


def _audit_sqlite_db(db_path: str, sensitive_literals: list[str], word_ids: list[str]) -> dict:
    if not os.path.exists(db_path):
        return {"exists": False}
    conn = sqlite3.connect(db_path)
    try:
        states = conn.execute("SELECT app, name, anchors, elements FROM states").fetchall()
        transitions = conn.execute(
            "SELECT app, goal, action, locator, param_slot FROM transitions"
        ).fetchall()
        goals = conn.execute("SELECT app, name, slots FROM goals").fetchall()
    finally:
        conn.close()

    text_blob = json.dumps({"states": states, "transitions": transitions, "goals": goals})
    low_blob = text_blob.lower()
    email_hits = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text_blob)
    phone_hits = re.findall(r"(?:\+1[\s-]?)?\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b", text_blob)
    literal_hits = [
        v for v in sensitive_literals
        if (
            re.search(rf"(?<![a-z]){re.escape(v.lower())}(?![a-z])", low_blob)
            if re.fullmatch(r"[A-Za-z]+", v)
            else v.lower() in low_blob
        )
    ]
    id_hits = [wid for wid in word_ids if re.search(rf"(?<![0-9]){re.escape(wid)}(?![0-9])", text_blob)]

    states_names = sorted({s[1] for s in states if s[1]})
    opth_locators = sum(1 for t in transitions if "|opth:" in (t[3] or ""))
    plaintext_opt_locators = sum(1 for t in transitions if "|opt:" in (t[3] or ""))
    path_slug_names = [n for n in states_names if "/" in n]

    zero_pii = (
        not email_hits
        and not phone_hits
        and not literal_hits
        and not id_hits
        and plaintext_opt_locators == 0
        and not path_slug_names
    )

    return {
        "exists": True,
        "states": len(states),
        "transitions": len(transitions),
        "goals": [f"{g[1]}({','.join(json.loads(g[2] or '[]') or [])})" for g in goals],
        "param_slots": sorted({t[4] for t in transitions if t[4]}),
        "states_names": states_names,
        "opth_locators": opth_locators,
        "plaintext_opt_locators": plaintext_opt_locators,
        "checked_literals_count": len(sensitive_literals) + len(word_ids),
        "checked_literals_sample": (sensitive_literals + word_ids)[:15],
        "email_hits": sorted(set(email_hits)),
        "phone_hits": sorted(set(phone_hits)),
        "literal_hits": sorted(set(literal_hits + id_hits)),
        "path_slug_names": path_slug_names,
        "zero_pii": zero_pii,
    }


@app.function(
    image=runner_image,
    cpu=4,
    memory=8192,
    timeout=1800,
)
def run_worker(
    mcp_name: str,
    template_id: int,
    task_ids: list[int],
    model: str,
    site_url: str,
    gemini_api_key: str,
) -> list[dict]:
    os.environ["GEMINI_API_KEY"] = gemini_api_key
    sys.path.insert(0, "/bench")

    from common.har_proxy import HarProxy
    from common.mcp_agent import run_mcp_task
    from webarena_verified.api.webarena_verified import WebArenaVerified
    from webarena_verified.types.config import EnvironmentConfig, WebArenaVerifiedConfig
    from webarena_verified.types.task import WebArenaSite

    async def _run() -> list[dict]:
        proxy = HarProxy(
            upstream=site_url,
            listen_port=7780,
            extra_headers={"X-M2-Admin-Auto-Login": "admin:admin1234"},
        )
        await proxy.start()
        wa = WebArenaVerified(
            config=WebArenaVerifiedConfig(
                environments={
                    WebArenaSite.SHOPPING_ADMIN: EnvironmentConfig(urls=["http://localhost:7780/admin"])
                }
            )
        )
        db_path = f"/tmp/sg_tpl_{template_id}.db"
        if os.path.exists(db_path):
            os.remove(db_path)

        cmd, args, env = _mcp_server_spec(mcp_name, db_path)
        full_tids = TEMPLATES[template_id]["task_ids"]
        results = []
        task_dumps = []
        try:
            for tid in task_ids:
                idx = full_tids.index(tid) if tid in full_tids else len(results)
                task = wa.get_task(tid)
                td = task.model_dump(mode="json")
                task_dumps.append(td)
                eval0 = td["eval"][0]
                task_type = eval0["expected"]["task_type"]
                results_schema = eval0.get("results_schema")

                learned_goals: list[str] = []
                if mcp_name == "stategraph-mcp" and os.path.exists(db_path):
                    conn = sqlite3.connect(db_path)
                    try:
                        for name, slots_raw in conn.execute(
                            "SELECT name, slots FROM goals WHERE app='shopping_admin' GROUP BY name ORDER BY name"
                        ):
                            slots = json.loads(slots_raw or "[]") or []
                            learned_goals.append(f"{name}({','.join(slots)})" if slots else name)
                    except Exception:
                        pass
                    finally:
                        conn.close()

                proxy.reset_trace()
                sys_prompt = _system_prompt(mcp_name, task_type, results_schema, learned_goals)
                user_prompt = f"Task: {task.intent}\nStart URL: http://localhost:7780/admin"

                m = await run_mcp_task(
                    mcp_name=mcp_name,
                    server_cmd=cmd,
                    server_args=args,
                    server_env=env,
                    system_prompt=sys_prompt,
                    user_prompt=user_prompt,
                    model=model,
                    max_turns=35,
                    task_id=tid,
                    group_id=f"tpl_{template_id}",
                    run_index=idx,
                )

                har_path = Path(f"/tmp/trace_{mcp_name}_{tid}.har")
                proxy.save_har(har_path)

                if proxy.entries:
                    try:
                        ev = wa.evaluate_task(
                            task_id=tid,
                            agent_response=m.final_answer,
                            network_trace=har_path,
                        )
                        m.score = float(getattr(ev, "score", 0.0) or 0.0)
                        m.passed = m.score >= 1.0 or str(getattr(ev, "status", "")).upper().endswith("SUCCESS")
                        ev_dump = ev.model_dump(mode="json") if hasattr(ev, "model_dump") else str(ev)
                    except Exception as e:
                        m.error = (m.error + " | " if m.error else "") + f"eval_err: {e}"
                        ev_dump = {"error": str(e)}
                else:
                    ev_dump = {"error": "empty HAR trace (no browser HTTP requests captured)"}

                row = m.to_dict()
                row["template_id"] = template_id
                row["template_name"] = TEMPLATES[template_id]["name"]
                row["task_type"] = task_type
                row["intent"] = task.intent
                row["har_entries"] = len(proxy.entries)
                row["eval_detail"] = ev_dump
                print(
                    f"[{mcp_name} tpl={template_id} #{idx} tid={tid}] "
                    f"pass={m.passed} score={m.score} wall={m.wall_s:.2f}s "
                    f"llm={m.llm_calls} tools={m.tool_calls} tok={m.input_tokens}+{m.output_tokens} "
                    f"dec={m.decision_calls}/{m.decision_input_tokens}tok "
                    f"cost=${m.cost_usd:.4f} cached=${m.cost_cached_usd:.4f} "
                    f"G:{m.graph_steps} D:{m.decision_steps} A:{m.agent_steps} "
                    f"har={len(proxy.entries)} ans={str(m.final_answer)[:80]} err={m.error[:120]}",
                    flush=True,
                )
                if not m.passed:
                    print(f"  trace: {m.trace}", flush=True)
                    print(f"  eval_detail: {json.dumps(ev_dump)[:600]}", flush=True)
                results.append(row)

            if mcp_name == "stategraph-mcp" and results:
                lits, wids = _extract_sensitive_checks(task_dumps)
                audit = _audit_sqlite_db(db_path, lits, wids)
                results[-1]["db_audit"] = audit
                print(f"[stategraph-mcp tpl={template_id} db_audit] {json.dumps(audit)}", flush=True)
        finally:
            await proxy.stop()
        return results

    return asyncio.run(_run())


def _start_site_sandbox(site_app: modal.App) -> tuple[modal.Sandbox, str]:
    from webarena_verified.environments.env_ctrl_client import HttpClient

    img = modal.Image.from_registry("am1n3e/webarena-verified-shopping_admin:latest")
    sb = modal.Sandbox.create(
        app=site_app,
        image=img,
        cpu=4,
        memory=8192,
        timeout=1800,
        encrypted_ports=[80, 8877],
    )
    tunnels = sb.tunnels(timeout=60)
    admin_url = tunnels[80].url
    ctrl_url = tunnels[8877].url
    host = urlsplit(admin_url).netloc
    http_base = f"http://{host}"
    HttpClient(base_url=ctrl_url).wait_until_ready(timeout=120.0)
    for _ in range(60):
        p = sb.exec("supervisorctl", "status", "env-ctrl-init")
        p.wait()
        status_line = p.stdout.read().strip()
        if "RUNNING" not in status_line and "STARTING" not in status_line:
            break
        time.sleep(1)
    p = sb.exec("env-ctrl", "init", "--base-url", http_base)
    rc = p.wait()
    if rc != 0:
        raise RuntimeError(f"env-ctrl init failed (rc={rc}): {p.stdout.read()} {p.stderr.read()}")
    chk = sb.exec(
        "curl",
        "-sS",
        "-D",
        "-",
        "-o",
        "/dev/null",
        "-H",
        f"Host: {host}",
        "-H",
        "X-M2-Admin-Auto-Login: admin:admin1234",
        "http://127.0.0.1:80/admin",
    )
    chk.wait()
    hdrs = chk.stdout.read()
    if "/admin/admin/dashboard" not in hdrs:
        raise RuntimeError(f"Magento /admin readiness check failed: {hdrs[:400]}")
    return sb, admin_url


def _row_cost_cached(r: dict) -> float:
    if r.get("cost_cached_usd") is not None:
        return float(r["cost_cached_usd"])
    in_price, out_price = 0.50, 3.00
    inp = int(r.get("input_tokens", 0))
    cached = int(r.get("cached_tokens", 0))
    billed_out = int(r.get("output_tokens", 0)) + int(r.get("thoughts_tokens", 0))
    uncached = max(0, inp - cached)
    cached_agent = (uncached * in_price + cached * in_price * 0.10 + billed_out * out_price) / 1_000_000
    return round(cached_agent + float(r.get("decision_cost_usd", 0.0)), 6)


def _stats(rs: list[dict]) -> dict:
    n = max(1, len(rs))
    total_in = sum(r["input_tokens"] for r in rs)
    total_cached_tok = sum(r.get("cached_tokens", 0) for r in rs)
    cached_costs = [_row_cost_cached(r) for r in rs]
    return {
        "n": len(rs),
        "passed": sum(1 for r in rs if r["passed"]),
        "pr": 100.0 * sum(1 for r in rs if r["passed"]) / n,
        "aw": sum(r["wall_s"] for r in rs) / n,
        "mw": statistics.median(r["wall_s"] for r in rs) if rs else 0.0,
        "aw_raw": sum(r["wall_s"] + r.get("retry_wait_s", 0.0) for r in rs) / n,
        "rw": sum(r.get("retry_wait_s", 0.0) for r in rs),
        "al": sum(r["llm_calls"] for r in rs) / n,
        "ai": total_in / n,
        "mi": statistics.median(r["input_tokens"] for r in rs) if rs else 0.0,
        "ti": total_in,
        "cache_pct": 100.0 * total_cached_tok / max(1, total_in),
        "ao": sum(r["output_tokens"] + r.get("thoughts_tokens", 0) for r in rs) / n,
        "dc": sum(r.get("decision_calls", 0) for r in rs) / n,
        "dt": sum(r.get("decision_input_tokens", 0) for r in rs) / n,
        "d_cost": sum(r.get("decision_cost_usd", 0.0) for r in rs) / n,
        "td_cost": sum(r.get("decision_cost_usd", 0.0) for r in rs),
        "a_cost": sum(r.get("agent_cost_usd", r["cost_usd"]) for r in rs) / n,
        "ac": sum(r["cost_usd"] for r in rs) / n,
        "mc": statistics.median(r["cost_usd"] for r in rs) if rs else 0.0,
        "tc": sum(r["cost_usd"] for r in rs),
        "acc": sum(cached_costs) / n,
        "mcc": statistics.median(cached_costs) if cached_costs else 0.0,
        "tcc": sum(cached_costs),
        "g": sum(r["graph_steps"] for r in rs) / n,
        "d": sum(r["decision_steps"] for r in rs) / n,
        "a": sum(r["agent_steps"] for r in rs) / n,
    }


def summarize(rows: list[dict]) -> str:
    by_mcp = defaultdict(list)
    for r in rows:
        by_mcp[r["mcp_name"]].append(r)

    model_name = rows[0]["model"] if rows else "unknown"
    lines = [
        "# Benchmark #1: WebArena-Verified (`shopping_admin`) Head-to-Head",
        "",
        f"- **Model (identical calling agent across all 3 MCPs):** `{model_name}` (`$0.50/1M in, $3.00/1M out+thoughts`; `cost_cached_usd` applies 90% Gemini implicit-cache discount `$0.05/1M` on `cached_tokens`; Layer 2 `gemini-decision-1` metered at `$0.10/1M in` and included in both `cost_usd` and `cost_cached_usd`; `max_turns=35`; `temperature=0.0`; 429 retry wait excluded from `wall_s` and reported separately as `Raw Wall`)",
        f"- **Tasks:** {len(rows) // max(1, len(by_mcp))} official WebArena-Verified `shopping_admin` tasks "
        f"({len({r['template_id'] for r in rows})} templates × 5 variations: 15 RETRIEVE + 15 MUTATE)",
        "- **Judge:** Official `WebArenaVerified.evaluate_task()` (`AgentResponseEvaluator` + `NetworkEventEvaluator` on full HAR traces)",
        "- **Environment:** Deterministic `am1n3e/webarena-verified-shopping_admin:latest` Docker containers on Modal (fresh container per template × MCP worker)",
        "",
        "## 1. Overall Summary (Cold + Warm Combined)",
        "",
        "| MCP Server | Tasks | Pass Rate | Avg / Med Wall (s) | Raw Wall incl. Retry (s) | Avg LLM Calls | Avg / Med Input Tok | Cache % | Avg L2 Calls / Tok | Avg L2 Cost ($) | Avg / Med Cost 0% Cache ($) | Avg / Med Cost 90% Cache ($) | Total Cost 0% / 90% ($) | Avg G/D/A |",
        "| :--- | ---: | :---: | :---: | ---: | ---: | :---: | ---: | :---: | ---: | :---: | :---: | :---: | :---: |",
    ]
    overall_stats = {}
    for mcp, rs in sorted(by_mcp.items()):
        s = _stats(rs)
        overall_stats[mcp] = s
        lines.append(
            f"| **{mcp}** | {s['n']} | {s['pr']:.1f}% ({s['passed']}/{s['n']}) | {s['aw']:.2f}s / {s['mw']:.2f}s | {s['aw_raw']:.2f}s | {s['al']:.1f} | "
            f"{s['ai']:,.0f} / {s['mi']:,.0f} | {s['cache_pct']:.1f}% | {s['dc']:.1f} / {s['dt']:,.0f} | "
            f"${s['d_cost']:.4f} | ${s['ac']:.4f} / ${s['mc']:.4f} | ${s['acc']:.4f} / ${s['mcc']:.4f} | "
            f"${s['tc']:.4f} / ${s['tcc']:.4f} | {s['g']:.1f}/{s['d']:.1f}/{s['a']:.1f} |"
        )

    if "stategraph-mcp" in overall_stats:
        sg = overall_stats["stategraph-mcp"]
        lines.append("")
        lines.append(
            f"- **`stategraph-mcp` Layer 2 total cost across all {sg['n']} runs:** `${sg['td_cost']:.4f}` "
            f"(`${sg['d_cost']:.4f}`/task, {100.0 * sg['td_cost'] / max(1e-9, sg['tc']):.1f}% of uncached `${sg['tc']:.4f}` / "
            f"{100.0 * sg['td_cost'] / max(1e-9, sg['tcc']):.1f}% of 90%-cached `${sg['tcc']:.4f}`); "
            f"Layer 3 agent avg `${sg['a_cost']:.4f}`/task uncached."
        )
        for base in ("playwright-mcp", "chrome-devtools-mcp"):
            if base in overall_stats:
                b = overall_stats[base]
                lines.append(
                    f"- **`stategraph-mcp` Overall vs `{base}`:** "
                    f"**{b['aw'] / sg['aw']:.2f}× faster avg** ({b['mw'] / sg['mw']:.2f}× med; {b['aw_raw'] / sg['aw_raw']:.2f}× incl. retry), "
                    f"**{b['al'] / sg['al']:.2f}× fewer LLM calls**, "
                    f"**{b['ai'] / sg['ai']:.2f}× fewer avg input tok** ({b['mi'] / sg['mi']:.2f}× med), "
                    f"**{b['ac'] / sg['ac']:.2f}× cheaper avg uncached** ({b['mc'] / sg['mc']:.2f}× med; **{b['acc'] / sg['acc']:.2f}× cheaper avg at 90% cache discount**)."
                )

    lines += [
        "",
        "## 2. Cold (Run 1) vs Warm Parameterized Variations (Runs 2..N)",
        "",
        "| MCP Server | Split | Tasks | Pass Rate | Avg / Med Wall (s) | Avg LLM Calls | Avg / Med Input Tok | Avg L2 Calls / Tok | Avg L2 Cost ($) | Avg / Med Cost 0% Cache ($) | Avg Cost 90% Cache ($) | Avg G/D/A |",
        "| :--- | :--- | ---: | :---: | :---: | ---: | :---: | :---: | ---: | :---: | ---: | :---: |",
    ]
    warm_stats = {}
    cold_stats = {}
    for mcp, rs in sorted(by_mcp.items()):
        for label, sub in [
            ("Cold (Run 1)", [r for r in rs if r["run_index"] == 0]),
            ("Warm (Runs 2..N)", [r for r in rs if r["run_index"] > 0]),
        ]:
            if not sub:
                continue
            s = _stats(sub)
            if label.startswith("Warm"):
                warm_stats[mcp] = s
            else:
                cold_stats[mcp] = s
            lines.append(
                f"| **{mcp}** | {label} | {s['n']} | {s['pr']:.1f}% ({s['passed']}/{s['n']}) | {s['aw']:.2f}s / {s['mw']:.2f}s | {s['al']:.1f} | "
                f"{s['ai']:,.0f} / {s['mi']:,.0f} | {s['dc']:.1f} / {s['dt']:,.0f} | ${s['d_cost']:.4f} | "
                f"${s['ac']:.4f} / ${s['mc']:.4f} | ${s['acc']:.4f} | {s['g']:.1f}/{s['d']:.1f}/{s['a']:.1f} |"
            )

    if "stategraph-mcp" in warm_stats:
        sg_w = warm_stats["stategraph-mcp"]
        sg_c = cold_stats.get("stategraph-mcp")
        sg_all = overall_stats["stategraph-mcp"]
        lines.append("")
        if sg_c and sg_w["aw"] > 0:
            lines.append(
                f"- **stategraph-mcp Cold → Warm (all {sg_w['n']} warm runs):** "
                f"mean {sg_c['aw']:.2f}s → {sg_w['aw']:.2f}s (median {sg_c['mw']:.2f}s → {sg_w['mw']:.2f}s), "
                f"uncached cost mean ${sg_c['ac']:.4f} → ${sg_w['ac']:.4f} (median ${sg_c['mc']:.4f} → ${sg_w['mc']:.4f}), "
                f"90%-cached cost mean ${sg_c['acc']:.4f} → ${sg_w['acc']:.4f}."
            )
        sg_116 = next((r for r in by_mcp["stategraph-mcp"] if r["task_id"] == 116), None)
        sg_warm_ex116 = [r for r in by_mcp["stategraph-mcp"] if r["run_index"] > 0 and r["task_id"] != 116]
        if sg_116 and sg_warm_ex116:
            sx = _stats(sg_warm_ex116)
            spend_pct = 100.0 * sg_116["cost_usd"] / max(1e-9, sg_all["tc"])
            tok_pct = 100.0 * sg_116["input_tokens"] / max(1, sg_all["ti"])
            lines.append(
                f"- **Outlier sensitivity (`tid=116`):** `tid=116` alone consumed `{sg_116['input_tokens']:,}` input tok "
                f"({tok_pct:.1f}% of `stategraph-mcp`'s 30-task input tokens) and `${sg_116['cost_usd']:.4f}` "
                f"({spend_pct:.1f}% of 30-task uncached dollar spend). Excluding `tid=116`, `stategraph-mcp` Warm (n={sx['n']}) "
                f"averages **{sx['aw']:.2f}s**, **{sx['al']:.1f} LLM calls**, **{sx['ai']:,.0f} input tok**, "
                f"**${sx['ac']:.4f}** uncached (**${sx['acc']:.4f}** at 90% cache discount)."
            )
        for base in ("playwright-mcp", "chrome-devtools-mcp"):
            if base in warm_stats and sg_w["aw"] > 0:
                bw = warm_stats[base]
                lines.append(
                    f"- **stategraph-mcp Warm vs `{base}` Warm:** "
                    f"**{bw['aw'] / sg_w['aw']:.2f}× faster avg** ({bw['mw'] / sg_w['mw']:.2f}× med), "
                    f"**{bw['al'] / sg_w['al']:.2f}× fewer LLM calls**, "
                    f"**{bw['ai'] / max(1, sg_w['ai']):.2f}× fewer avg input tok** ({bw['mi'] / max(1, sg_w['mi']):.2f}× med), "
                    f"**{bw['ac'] / max(1e-6, sg_w['ac']):.2f}× cheaper avg uncached** ({bw['mc'] / max(1e-6, sg_w['mc']):.2f}× med; **{bw['acc'] / max(1e-6, sg_w['acc']):.2f}× cheaper avg at 90% cache discount**)."
                )

    lines += [
        "",
        "## 3. RETRIEVE vs MUTATE Breakdown",
        "",
        "| MCP Server | Type | Tasks | Pass Rate | Avg / Med Wall (s) | Avg LLM Calls | Avg Input Tok | Avg L2 Calls / Tok | Avg L2 Cost ($) | Avg Cost 0% / 90% Cache ($) | Avg G/D/A |",
        "| :--- | :--- | ---: | :---: | :---: | ---: | ---: | :---: | ---: | :---: | :---: |",
    ]
    for mcp, rs in sorted(by_mcp.items()):
        for ttype in ("RETRIEVE", "MUTATE"):
            sub = [r for r in rs if r["task_type"] == ttype]
            if not sub:
                continue
            s = _stats(sub)
            lines.append(
                f"| **{mcp}** | {ttype} | {s['n']} | {s['pr']:.1f}% ({s['passed']}/{s['n']}) | {s['aw']:.2f}s / {s['mw']:.2f}s | {s['al']:.1f} | "
                f"{s['ai']:,.0f} | {s['dc']:.1f} / {s['dt']:,.0f} | ${s['d_cost']:.4f} | ${s['ac']:.4f} / ${s['acc']:.4f} | {s['g']:.1f}/{s['d']:.1f}/{s['a']:.1f} |"
            )

    lines += [
        "",
        "## 4. Per-Template Breakdown (6 Templates × 5 Variations)",
        "",
        "| Template | Name | Type | MCP Server | Pass | Avg Wall (s) | Avg LLM Calls | Avg Input Tok | Avg Cost 0% / 90% ($) | Avg G/D/A |",
        "| ---: | :--- | :--- | :--- | :---: | ---: | ---: | ---: | :---: | :---: |",
    ]
    for tpl_id in sorted({r["template_id"] for r in rows}):
        tinfo = TEMPLATES.get(tpl_id, {"name": f"tpl_{tpl_id}", "type": ""})
        for mcp in sorted(by_mcp.keys()):
            sub = [r for r in by_mcp[mcp] if r["template_id"] == tpl_id]
            if not sub:
                continue
            s = _stats(sub)
            lines.append(
                f"| {tpl_id} | `{tinfo['name']}` | {tinfo['type']} | {mcp} | {s['passed']}/{s['n']} ({s['pr']:.0f}%) | "
                f"{s['aw']:.2f}s | {s['al']:.1f} | {s['ai']:,.0f} | ${s['ac']:.4f} / ${s['acc']:.4f} | {s['g']:.1f}/{s['d']:.1f}/{s['a']:.1f} |"
            )

    lines += [
        "",
        "## 5. Context vs Published 2026 SOTA Baselines",
        "",
        "| System | Scope / Regime | Pass Rate | Latency / Task | Cost / Task | Compile / Cold Penalty |",
        "| :--- | :--- | ---: | ---: | ---: | :--- |",
    ]
    if "stategraph-mcp" in by_mcp:
        sg_all = overall_stats["stategraph-mcp"]
        sg_w = warm_stats.get("stategraph-mcp")
        sg_c = cold_stats.get("stategraph-mcp")
        if sg_w:
            lines.append(
                f"| **stategraph-mcp (Warm, this eval)** | `shopping_admin` {sg_w['n']} warm variations (`{model_name}`, L2 included) | "
                f"{sg_w['pr']:.1f}% | {sg_w['aw']:.2f}s avg / {sg_w['mw']:.2f}s med | ${sg_w['ac']:.4f} (${sg_w['acc']:.4f} 90% cache) | 0% extra compile pass (learns online on Run 1) |"
            )
        if sg_c:
            lines.append(
                f"| **stategraph-mcp (Overall, this eval)** | `shopping_admin` {sg_all['n']} tasks Cold+Warm (`{model_name}`, L2 included) | "
                f"{sg_all['pr']:.1f}% | {sg_all['aw']:.2f}s avg / {sg_all['mw']:.2f}s med | ${sg_all['ac']:.4f} (${sg_all['acc']:.4f} 90% cache) | "
                f"Cold Run 1: {sg_c['pr']:.0f}% SR, {sg_c['aw']:.1f}s / ${sg_c['ac']:.4f} |"
            )
    for base in ("playwright-mcp", "chrome-devtools-mcp"):
        if base in overall_stats:
            bs = overall_stats[base]
            lines.append(
                f"| **{base} (matched, this eval)** | `shopping_admin` {bs['n']} tasks (`{model_name}`) | "
                f"{bs['pr']:.1f}% | {bs['aw']:.2f}s avg / {bs['mw']:.2f}s med | ${bs['ac']:.4f} (${bs['acc']:.4f} 90% cache) | No cross-run learning (pays full cost every run) |"
            )
    lines += [
        "| ActionEngine (2026 published) | Full WebArena-Verified | 91.2% | 27.0s | $0.0500 | Offline state-machine synthesis |",
        "| PreAct (2026 published) | WebArena `shopping_admin` 12-task repeat | — | 8.5–13× warm speedup | — | +162–217% compile-time penalty |",
        "| CUAWright (2026 published) | WebArena warm replay | — | ~40.0s | — | Workflow compilation step |",
        "| Playwright MCP (2026 published) | WebArena-Verified baseline | 82.7% | 87.0s | $0.4000 | Stateless per run |",
        "",
        "*Note: Published 2026 SOTA baselines use different calling models and task splits; only the 3 matched MCP rows above share identical tasks, containers, HAR proxy, and calling LLM.*",
    ]

    audits = [(r["template_id"], r["db_audit"]) for r in rows if r.get("db_audit")]
    if audits:
        lines += [
            "",
            "## 6. `stategraph-mcp` SQLite Graph & Zero-PII Audit",
            "",
            "| Template | States | Transitions | `states.name` | `|opth:` / `|opt:` | Checked Literals | Learned Goals | Param Slots | Emails | Phones | Literal Hits | Zero PII |",
            "| ---: | ---: | ---: | :--- | :---: | ---: | :--- | :--- | ---: | ---: | ---: | :---: |",
        ]
        for tpl_id, au in sorted(audits):
            lines.append(
                f"| {tpl_id} | {au.get('states', 0)} | {au.get('transitions', 0)} | "
                f"`{', '.join(au.get('states_names', []))}` | {au.get('opth_locators', 0)} / {au.get('plaintext_opt_locators', 0)} | "
                f"{au.get('checked_literals_count', 0)} | {', '.join(au.get('goals', []))} | {', '.join(au.get('param_slots', []))} | "
                f"{len(au.get('email_hits', []))} | {len(au.get('phone_hits', []))} | "
                f"{len(au.get('literal_hits', []))} | {'PASS' if au.get('zero_pii') else 'FAIL'} |"
            )

    lines += [
        "",
        "## 7. Per-Task Breakdown",
        "",
        "| MCP | Tpl | Run | Task ID | Type | Pass | Wall (s) | LLM Calls | Input Tok | L2 Tok | Cost 0% ($) | Cost 90% ($) | G/D/A | HAR | Error |",
        "| :--- | ---: | ---: | ---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | :--- |",
    ]
    for r in sorted(rows, key=lambda x: (x["template_id"], x["run_index"], x["mcp_name"])):
        lines.append(
            f"| {r['mcp_name']} | {r['template_id']} | {r['run_index']+1} | {r['task_id']} | {r['task_type']} | "
            f"{'PASS' if r['passed'] else 'FAIL'} | {r['wall_s']:.2f} | {r['llm_calls']} | {r['input_tokens']:,} | "
            f"{r.get('decision_input_tokens', 0):,} | ${r['cost_usd']:.4f} | ${_row_cost_cached(r):.4f} | "
            f"{r['graph_steps']}/{r['decision_steps']}/{r['agent_steps']} | "
            f"{r.get('har_entries', 0)} | {(r['error'] or '')[:50]} |"
        )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="Run 1 template x 2 tasks across MCPs")
    parser.add_argument("--templates", nargs="+", type=int, default=list(TEMPLATES.keys()))
    parser.add_argument("--tasks", nargs="+", type=int, default=[], help="Optional explicit task ID subset")
    parser.add_argument("--mcps", nargs="+", default=["stategraph-mcp", "playwright-mcp", "chrome-devtools-mcp"])
    parser.add_argument("--model", default="gemini-3.8-flash")
    parser.add_argument("--max-per-template", type=int, default=5)
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--merge-from", default="", help="Optional prior JSON file; replaces only the (tpl, mcp, task_id) rows run now")
    parser.add_argument("--out-name", default="")
    args = parser.parse_args()

    if args.smoke:
        args.templates = [288]
        args.max_per_template = 2

    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise SystemExit("GEMINI_API_KEY is required")

    site_app = modal.App.lookup("stategraph-webarena-sites", create_if_missing=True)

    task_filter = set(args.tasks)
    work_specs = []
    for tpl_id in args.templates:
        tids = TEMPLATES[tpl_id]["task_ids"][: args.max_per_template]
        if task_filter:
            tids = [t for t in tids if t in task_filter]
        if not tids:
            continue
        for mcp_name in args.mcps:
            work_specs.append((tpl_id, mcp_name, tids))

    print(
        f"Launching {len(work_specs)} WebArena-Verified workers on Modal "
        f"(concurrency={args.concurrency}, model={args.model})...",
        flush=True,
    )

    all_rows = []
    with modal.enable_output():
        with app.run():
            def _run_one(spec):
                tpl_id, mcp_name, tids = spec
                sb = None
                try:
                    sb, admin_url = _start_site_sandbox(site_app)
                    print(f"  spawned site sandbox for {mcp_name} tpl={tpl_id} ({len(tids)} tasks)", flush=True)
                    return run_worker.remote(mcp_name, tpl_id, tids, args.model, admin_url, api_key)
                finally:
                    if sb is not None:
                        try:
                            sb.terminate()
                        except Exception:
                            pass

            with ThreadPoolExecutor(max_workers=min(args.concurrency, max(1, len(work_specs)))) as pool:
                futs = [pool.submit(_run_one, spec) for spec in work_specs]
                for fut in as_completed(futs):
                    all_rows.extend(fut.result())

    if args.merge_from:
        prior = json.loads(Path(args.merge_from).read_text())
        replaced = {(r["template_id"], r["mcp_name"], r["task_id"]) for r in all_rows}
        kept = []
        for r in prior:
            if (r["template_id"], r["mcp_name"], r["task_id"]) not in replaced:
                if r.get("cost_cached_usd") is None:
                    r["cost_cached_usd"] = _row_cost_cached(r)
                kept.append(r)
        all_rows = kept + all_rows

    out_dir = Path(__file__).resolve().parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = args.out_name or ("smoke" if args.smoke else f"full_{int(time.time())}")
    (out_dir / f"{tag}.json").write_text(json.dumps(all_rows, indent=2))
    md = summarize(all_rows)
    (out_dir / f"{tag}.md").write_text(md)
    print("\n" + md)


if __name__ == "__main__":
    main()
