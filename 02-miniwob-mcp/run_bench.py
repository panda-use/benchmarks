import argparse
import asyncio
import base64
import json
import os
import random
import re
import shutil
import sqlite3
import sys
import time
import uuid
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import modal

ROOT = Path(__file__).resolve().parent.parent
for p in (str(ROOT), "/bench"):
    if p not in sys.path:
        sys.path.insert(0, p)

if modal.is_local():
    from common.modal_image import build_runner_image
    runner_image = build_runner_image().run_commands(
        "git clone --depth 1 https://github.com/Farama-Foundation/miniwob-plusplus /opt/miniwob"
    )
else:
    runner_image = modal.Image.debian_slim(python_version="3.12")

TASKS_20 = [
    ("login-user", "login"),
    ("login-user-popup", "login+popup"),
    ("enter-password", "form"),
    ("enter-text", "form"),
    ("form-sequence-2", "multi-form"),
    ("enter-date", "date-input"),
    ("enter-time", "time-input"),
    ("choose-date-easy", "datepicker"),
    ("click-button", "button"),
    ("click-option", "radio"),
    ("click-checkboxes", "checkboxes"),
    ("choose-list", "dropdown"),
    ("click-tab", "tabs"),
    ("click-dialog-2", "dialog"),
    ("click-collapsible-nodelay", "collapsible"),
    ("use-autocomplete-nodelay", "autocomplete"),
    ("search-engine", "search"),
    ("email-inbox-delete", "email"),
    ("book-flight-nodelay", "flights"),
    ("navigate-tree", "tree-nav"),
]

TASK_CATEGORIES = dict(TASKS_20)
ALL_TASKS = [t for t, _ in TASKS_20]
SMOKE_TASKS = ["login-user", "choose-list", "click-option"]

PRICE_PER_M = {
    "gemini-3.8-flash": (0.50, 3.00),
    "gemini-3.5-flash": (0.50, 3.00),
    "gemini-3-flash-preview": (0.50, 3.00),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-pro": (1.25, 10.00),
}

app = modal.App("stategraph-bench-miniwob")

BRIDGE_JS = r"""
;(function () {
  var params = new URLSearchParams(window.location.search);
  var seed = params.get('seed');
  var runId = params.get('run_id') || '';
  if (seed === null) return;

  Math.seedrandom('miniwob-seed-' + seed);
  var origStart = core.startEpisode;
  var origEnd = core.endEpisode;
  var startedOnce = false;
  var finished = false;

  core.startEpisode = function () {
    origStart.call(core);
    if (!startedOnce) {
      startedOnce = true;
      core.EPISODE_MAX_TIME = 600000;
      Math.seedrandom('miniwob-seed-' + seed);
      core.startEpisodeReal();
      try {
        fetch('/api/utterance', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ run_id: runId, utterance: core.getUtterance() }),
          keepalive: true
        }).catch(function () {});
      } catch (e) {}
    } else if (finished && core.cover_div) {
      core.cover_div.onclick = null;
    }
  };

  core.endEpisode = function (reward, time_proportional, reason) {
    if (finished) return;
    origEnd.call(core, reward, time_proportional, reason);
    if (!WOB_DONE_GLOBAL) return;
    finished = true;
    var payload = JSON.stringify({
      run_id: runId,
      seed: seed,
      reward: WOB_REWARD_GLOBAL,
      raw_reward: WOB_RAW_REWARD_GLOBAL,
      reason: WOB_REWARD_REASON || '',
      done: true
    });
    try {
      if (navigator.sendBeacon) {
        navigator.sendBeacon('/api/reward', new Blob([payload], { type: 'application/json' }));
      } else {
        fetch('/api/reward', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: payload,
          keepalive: true
        }).catch(function () {});
      }
    } catch (e) {}
    var wrap = document.getElementById('wrap');
    if (wrap) wrap.style.display = 'none';
    if (core.cover_div) {
      core.cover_div.onclick = null;
      core.cover_div.style.display = 'block';
      core.cover_div.style.lineHeight = 'normal';
      var passed = WOB_RAW_REWARD_GLOBAL > 0;
      var btnId = passed ? 'wob-episode-pass' : 'wob-episode-fail';
      var label = passed
        ? 'EPISODE COMPLETE (PASS: ' + WOB_RAW_REWARD_GLOBAL.toFixed(2) + ')'
        : 'EPISODE COMPLETE (FAIL: ' + WOB_RAW_REWARD_GLOBAL.toFixed(2) + ')';
      core.cover_div.innerHTML =
        '<button id="' + btnId + '" disabled style="margin-top:80px;width:140px;height:40px;font-size:11px;">' +
        label + '</button>';
    }
  };
})();
"""


@dataclass
class MiniWobMetrics:
    mcp_name: str
    model: str
    task: str
    category: str
    seed: int
    run_index: int
    utterance: str = ""
    wall_s: float = 0.0
    retry_wait_s: float = 0.0
    sg_elapsed_ms: int = 0
    llm_calls: int = 0
    tool_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    thoughts_tokens: int = 0
    cached_tokens: int = 0
    decision_calls: int = 0
    decision_input_tokens: int = 0
    agent_cost_usd: float = 0.0
    decision_cost_usd: float = 0.0
    cost_usd: float = 0.0
    cost_cached_usd: float = 0.0
    graph_steps: int = 0
    decision_steps: int = 0
    agent_steps: int = 0
    final_layer: str = ""
    raw_reward: float = 0.0
    env_reward: float = 0.0
    episode_done: bool = False
    reward_reason: str = ""
    passed: bool = False
    error: str = ""
    params_used: dict[str, str] = field(default_factory=dict)
    trace: list[str] = field(default_factory=list)
    db_stats: dict[str, Any] = field(default_factory=dict)
    pii_audit: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _system_prompt(mcp_name: str, learned_goals: list[str]) -> str:
    base = (
        "You are a browser automation agent completing an official MiniWoB++ web task.\n"
        "Open the provided Start URL and complete the task instruction shown in the prompt and in the yellow #query box at the top of the page.\n"
        "Do NOT click outside the task area. Once EPISODE COMPLETE appears, stop immediately.\n"
    )
    if mcp_name == "stategraph-mcp":
        goals_str = ", ".join(learned_goals) if learned_goals else "(none yet)"
        base += (
            "\nYou are using stategraph-mcp (tools: run, act, observe, mark_goal, graph_info).\n"
            f"Learned goals already in graph for miniwob: {goals_str}\n"
            "Rules for stategraph-mcp:\n"
            "1. ALWAYS start immediately by calling `run(app='miniwob', url='<Start URL>', goal='<reusable_goal_name>', params={<dynamic_values>})` (do not call `graph_info` first; all learned goals are already listed above).\n"
            "   - If a learned goal above matches this task, REUSE THAT EXACT goal name (strip the '(...)' suffix) and pass the EXACT parameter slot keys shown in parentheses!\n"
            "   - If no learned goal exists yet, pick a concise snake_case goal name (e.g. 'login_user', 'choose_list', 'click_option') and extract all variable values from the task instruction into `params` with concise snake_case keys (keep exact formats from the task; only use YYYY-MM-DD / HH:MM when typing directly into an HTML5 date/time input).\n"
            "2. If `run` returns status='done', the workflow already replayed deterministically — stop immediately.\n"
            "3. If `run` returns status='need_decision', guide it with `act(session_id=..., ...)` using element `[index]` from `keypoints` (you may batch same-page steps in `steps=[...]`, e.g. fill fields and click Submit in one call).\n"
            "   - Whenever typing, selecting, or clicking a dynamic parameter value from `params`, ALWAYS pass `param_slot='<key>'` matching the key in `params` so future seeds replay deterministically in Layer 1.\n"
            "   - If a target element (such as a custom list row, icon, or tree node) is not listed in keypoints, click it by normalized `(x, y)` coordinates from the screenshot.\n"
            "4. Once you see `EPISODE COMPLETE (PASS` in the response, immediately call `mark_goal(session_id=..., ok=true)`. If you see `EPISODE COMPLETE (FAIL`, call `mark_goal(session_id=..., ok=false)`.\n"
        )
    elif mcp_name == "playwright-mcp":
        base += (
            "\nYou are using Playwright MCP. Start by calling browser_navigate to the Start URL, "
            "inspect the page snapshot, perform the required actions accurately, and stop once EPISODE COMPLETE appears."
        )
    elif mcp_name == "chrome-devtools-mcp":
        base += (
            "\nYou are using Chrome DevTools MCP. Start by navigating to the Start URL, "
            "take snapshots/interact with elements to complete the task accurately, and stop once EPISODE COMPLETE appears."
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
                "STATEGRAPH_DECISION_MODEL": "gemini-decision-1",
                "STATEGRAPH_CHROME_BIN": "/usr/bin/chromium",
            },
        )
    if mcp_name == "playwright-mcp":
        cmd = shutil.which("playwright-mcp") or shutil.which("mcp-server-playwright") or "/usr/bin/playwright-mcp"
        args = ["--headless", "--no-sandbox", "--browser", "chromium", "--isolated"]
        if not os.path.exists(cmd) and not shutil.which(cmd):
            cmd = "npx"
            args = ["-y", "@playwright/mcp@latest", "--headless", "--no-sandbox", "--browser", "chromium", "--isolated"]
        return cmd, args, {}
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


def _audit_sqlite_pii(db_path: str, observed_params: list[dict[str, str]]) -> tuple[dict[str, Any], dict[str, Any]]:
    stats: dict[str, Any] = {"states": 0, "transitions": 0, "goals": []}
    audit: dict[str, Any] = {
        "checked_values": 0,
        "leaks": [],
        "pii_pattern_hits": [],
        "states_names": [],
        "url_path_slug_hits": 0,
        "opth_locators": 0,
        "plaintext_opt_locators": 0,
        "clean": True,
    }
    if not os.path.exists(db_path):
        return stats, audit

    conn = sqlite3.connect(db_path)
    try:
        stats["states"] = conn.execute("SELECT COUNT(*) FROM states").fetchone()[0]
        stats["transitions"] = conn.execute("SELECT COUNT(*) FROM transitions").fetchone()[0]
        goals = []
        for name, slots_raw in conn.execute("SELECT name, slots FROM goals GROUP BY name ORDER BY name"):
            slots = json.loads(slots_raw or "[]")
            goals.append(f"{name}({','.join(slots)})" if slots else name)
        stats["goals"] = goals

        audit["goals_names"] = sorted({str(r[0] or "") for r in conn.execute("SELECT DISTINCT name FROM goals") if r[0]})
        state_names = sorted({str(r[0] or "") for r in conn.execute("SELECT DISTINCT name FROM states") if r[0]})
        audit["states_names"] = state_names
        audit["url_path_slug_hits"] = sum(1 for n in state_names if "/" in n or "#" in n)
        locs = [str(r[0] or "") for r in conn.execute("SELECT locator FROM transitions")]
        audit["opth_locators"] = sum(1 for loc in locs if "|opth:" in loc)
        audit["plaintext_opt_locators"] = sum(1 for loc in locs if "|opt:" in loc)

        dump_parts = []
        for table in ("states", "transitions", "goals"):
            for row in conn.execute(f"SELECT * FROM {table}"):
                dump_parts.append(" ".join("" if x is None else str(x) for x in row))
        full_dump = "\n".join(dump_parts)
    finally:
        conn.close()

    fixed_ui_words = {
        "submit", "login", "cancel", "close", "search", "yes", "no", "maybe", "ok",
        "back", "next", "prev", "one", "two", "tab", "username", "password", "miniwob",
        "options", "select", "click", "type", "button", "textbox", "radio", "checkbox",
        "combobox", "option", "html", "body", "area", "wrap", "form", "input", "dialog",
    }
    candidates = set()
    for pdict in observed_params:
        for v in pdict.values():
            val = str(v or "").strip()
            if len(val) >= 4 and val.lower() not in fixed_ui_words:
                candidates.add(val)

    audit["checked_values"] = len(candidates)
    low_dump = full_dump.lower()
    for val in sorted(candidates):
        if val.lower() in low_dump:
            audit["leaks"].append(val)

    for label, pat in [
        ("email", r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"),
        ("phone", r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b"),
    ]:
        hits = re.findall(pat, full_dump)
        if hits:
            audit["pii_pattern_hits"].append({label: hits[:5]})

    audit["clean"] = (
        len(audit["leaks"]) == 0
        and len(audit["pii_pattern_hits"]) == 0
        and audit["url_path_slug_hits"] == 0
        and audit["plaintext_opt_locators"] == 0
    )
    return stats, audit


async def _start_miniwob_server(html_root: Path) -> tuple[Any, dict[str, dict[str, Any]], dict[str, str]]:
    from aiohttp import web

    rewards: dict[str, dict[str, Any]] = {}
    utterances: dict[str, str] = {}
    core_js_patched = (html_root / "core" / "core.js").read_text(encoding="utf-8") + "\n" + BRIDGE_JS

    async def handle_core_js(_request: web.Request) -> web.Response:
        return web.Response(text=core_js_patched, content_type="application/javascript")

    async def handle_reward(request: web.Request) -> web.Response:
        try:
            data = json.loads(await request.text())
            rid = str(data.get("run_id") or "")
            if rid and rid not in rewards:
                rewards[rid] = data
        except Exception:
            pass
        return web.Response(text="ok")

    async def handle_utterance(request: web.Request) -> web.Response:
        try:
            data = json.loads(await request.text())
            rid = str(data.get("run_id") or "")
            if rid:
                utterances[rid] = str(data.get("utterance") or "")
        except Exception:
            pass
        return web.Response(text="ok")

    app_web = web.Application()
    app_web.router.add_get("/core/core.js", handle_core_js)
    app_web.router.add_post("/api/reward", handle_reward)
    app_web.router.add_post("/api/utterance", handle_utterance)
    app_web.router.add_static("/", str(html_root), show_index=False)

    runner = web.AppRunner(app_web, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 8080)
    await site.start()
    return runner, rewards, utterances


async def _probe_utterances(task: str, seeds: list[int]) -> dict[int, str]:
    from playwright.async_api import async_playwright

    out: dict[int, str] = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path="/usr/bin/chromium",
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        try:
            for s in seeds:
                page = await browser.new_page(viewport={"width": 1280, "height": 840})
                try:
                    await page.goto(
                        f"http://127.0.0.1:8080/miniwob/{task}.html?seed={s}&run_id=probe_{task}_{s}",
                        wait_until="load",
                        timeout=15000,
                    )
                    await page.wait_for_function("() => document.getElementById('query') && document.getElementById('query').textContent.trim().length > 0", timeout=5000)
                    out[s] = await page.evaluate("() => core.getUtterance()")
                finally:
                    await page.close()
        finally:
            await browser.close()
    return out


async def _generate_with_retry(client: Any, model: str, contents: Any, config: Any) -> tuple[Any, float]:
    last_err: Exception | None = None
    waited = 0.0
    for attempt in range(7):
        try:
            resp = await asyncio.to_thread(
                client.models.generate_content,
                model=model,
                contents=contents,
                config=config,
            )
            return resp, waited
        except Exception as e:
            last_err = e
            msg = str(e)
            if any(k in msg for k in ("429", "500", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE", "overloaded", "DEADLINE_EXCEEDED", "DeadlineExceeded")):
                delay = min(30.0, (2.0 * (2 ** attempt)) + random.uniform(0.2, 1.5))
                waited += delay
                await asyncio.sleep(delay)
                continue
            raise
    raise last_err or RuntimeError("generate_content failed")


async def _run_episode(
    *,
    mcp_name: str,
    server_cmd: str,
    server_args: list[str],
    server_env: dict[str, str],
    system_prompt: str,
    user_prompt: str,
    model: str,
    task: str,
    seed: int,
    run_index: int,
    run_id: str,
    utterance: str,
    rewards: dict[str, dict[str, Any]],
    max_turns: int = 25,
) -> MiniWobMetrics:
    from common.mcp_agent import _mcp_tools_to_genai, _unwrap_exc
    from google import genai
    from google.genai import types
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    metrics = MiniWobMetrics(
        mcp_name=mcp_name,
        model=model,
        task=task,
        category=TASK_CATEGORIES.get(task, "other"),
        seed=seed,
        run_index=run_index,
        utterance=utterance,
    )
    t0 = time.perf_counter()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    env = dict(os.environ)
    env.update(server_env)
    params = StdioServerParameters(command=server_cmd, args=server_args, env=env)

    sg_last_status = ""
    sg_marked = False
    sg_sessions: dict[str, tuple[int, int, int, int, int, int]] = {}

    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tool_list = (await session.list_tools()).tools
                genai_tools = _mcp_tools_to_genai(tool_list)

                contents: list[types.Content] = [
                    types.Content(role="user", parts=[types.Part.from_text(text=user_prompt)])
                ]
                config = types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    tools=genai_tools,
                    temperature=0.0,
                )

                for turn in range(max_turns):
                    resp, waited = await _generate_with_retry(client, model, contents, config)
                    metrics.retry_wait_s += waited
                    metrics.llm_calls += 1
                    um = getattr(resp, "usage_metadata", None)
                    if um:
                        metrics.input_tokens += getattr(um, "prompt_token_count", 0) or 0
                        metrics.output_tokens += getattr(um, "candidates_token_count", 0) or 0
                        metrics.thoughts_tokens += getattr(um, "thoughts_token_count", 0) or 0
                        metrics.cached_tokens += getattr(um, "cached_content_token_count", 0) or 0

                    cand = resp.candidates[0] if resp.candidates else None
                    if not cand or not cand.content or not cand.content.parts:
                        metrics.error = "empty model response"
                        break
                    contents.append(cand.content)

                    fn_calls = [p.function_call for p in cand.content.parts if p.function_call]
                    if not fn_calls:
                        break

                    resp_parts: list[types.Part] = []
                    for fc in fn_calls:
                        metrics.tool_calls += 1
                        args = dict(fc.args or {})
                        metrics.trace.append(f"t{turn}:{fc.name}({json.dumps(args)[:140]})")
                        if mcp_name == "stategraph-mcp" and fc.name == "run" and isinstance(args.get("params"), dict):
                            for pk, pv in args["params"].items():
                                metrics.params_used[str(pk)] = str(pv)
                        if mcp_name == "stategraph-mcp" and fc.name == "mark_goal":
                            sg_marked = True
                        try:
                            tool_res = await asyncio.wait_for(session.call_tool(fc.name, args), timeout=90)
                            texts = []
                            img_bytes = None
                            for item in tool_res.content:
                                if getattr(item, "type", "") == "text":
                                    texts.append(item.text)
                                elif getattr(item, "type", "") == "image" and getattr(item, "data", None):
                                    img_bytes = base64.b64decode(item.data)
                            joined = "\n".join(texts)
                            if mcp_name == "stategraph-mcp":
                                try:
                                    parsed = json.loads(joined)
                                    if isinstance(parsed, dict) and fc.name in ("run", "act", "mark_goal"):
                                        sg_last_status = str(parsed.get("status", ""))
                                        metrics.final_layer = str(parsed.get("layer", metrics.final_layer))
                                        sid = str(parsed.get("session_id") or "_default")
                                        prev = sg_sessions.get(sid, (0, 0, 0, 0, 0, 0))
                                        sg_sessions[sid] = (
                                            max(prev[0], int(parsed.get("graph_steps", 0))),
                                            max(prev[1], int(parsed.get("decision_steps", 0))),
                                            max(prev[2], int(parsed.get("agent_steps", 0))),
                                            max(prev[3], int(parsed.get("decision_calls", 0))),
                                            max(prev[4], int(parsed.get("decision_input_tokens", 0))),
                                            max(prev[5], int(parsed.get("elapsed_ms", 0))),
                                        )
                                        metrics.graph_steps = sum(v[0] for v in sg_sessions.values())
                                        metrics.decision_steps = sum(v[1] for v in sg_sessions.values())
                                        metrics.agent_steps = sum(v[2] for v in sg_sessions.values())
                                        metrics.decision_calls = sum(v[3] for v in sg_sessions.values())
                                        metrics.decision_input_tokens = sum(v[4] for v in sg_sessions.values())
                                        metrics.sg_elapsed_ms = sum(v[5] for v in sg_sessions.values())
                                except Exception:
                                    pass
                            if len(joined) > 60000:
                                joined = joined[:60000] + "\n...[truncated]"
                            is_err = bool(getattr(tool_res, "is_error", getattr(tool_res, "isError", False)))
                            resp_parts.append(
                                types.Part.from_function_response(
                                    name=fc.name,
                                    response={"result": joined, "is_error": is_err},
                                )
                            )
                            if img_bytes:
                                resp_parts.append(types.Part.from_bytes(data=img_bytes, mime_type="image/png"))
                        except Exception as e:
                            resp_parts.append(
                                types.Part.from_function_response(
                                    name=fc.name,
                                    response={"error": _unwrap_exc(e)},
                                )
                            )
                    contents.append(types.Content(role="user", parts=resp_parts))

                    await asyncio.sleep(0.05)
                    if run_id in rewards:
                        if mcp_name != "stategraph-mcp":
                            break
                        if sg_last_status in ("done", "rejected") or sg_marked:
                            break
                else:
                    if run_id not in rewards:
                        metrics.error = "max_turns reached"
    except BaseException as e:
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        metrics.error = _unwrap_exc(e)

    metrics.retry_wait_s = round(metrics.retry_wait_s, 3)
    metrics.wall_s = round(max(0.0, (time.perf_counter() - t0) - metrics.retry_wait_s), 3)
    in_price, out_price = PRICE_PER_M.get(model, (0.50, 3.00))
    billed_out = metrics.output_tokens + metrics.thoughts_tokens
    metrics.agent_cost_usd = round((metrics.input_tokens * in_price + billed_out * out_price) / 1_000_000, 6)
    uncached_in = max(0, metrics.input_tokens - metrics.cached_tokens)
    cached_agent_cost = round((uncached_in * in_price + metrics.cached_tokens * in_price * 0.10 + billed_out * out_price) / 1_000_000, 6)
    metrics.decision_cost_usd = round(metrics.decision_input_tokens * 0.10 / 1_000_000, 6)
    metrics.cost_usd = round(metrics.agent_cost_usd + metrics.decision_cost_usd, 6)
    metrics.cost_cached_usd = round(cached_agent_cost + metrics.decision_cost_usd, 6)

    rew = rewards.get(run_id)
    if rew:
        metrics.episode_done = True
        metrics.raw_reward = float(rew.get("raw_reward", 0.0))
        metrics.env_reward = float(rew.get("reward", 0.0))
        metrics.reward_reason = str(rew.get("reason", ""))
        metrics.passed = metrics.raw_reward > 0.0
    return metrics


@app.function(
    image=runner_image,
    cpu=4,
    memory=8192,
    timeout=1800,
)
def run_worker(
    mcp_name: str,
    task: str,
    seeds: list[int],
    model: str,
    gemini_api_key: str,
) -> list[dict[str, Any]]:
    os.environ["GEMINI_API_KEY"] = gemini_api_key
    sys.path.insert(0, "/bench")

    async def _run() -> list[dict[str, Any]]:
        html_root = Path("/opt/miniwob/miniwob/html")
        runner, rewards, _utterances = await _start_miniwob_server(html_root)
        db_path = f"/tmp/sg_{task}.db"
        if os.path.exists(db_path):
            os.remove(db_path)
        for suffix in ("-wal", "-shm"):
            if os.path.exists(db_path + suffix):
                os.remove(db_path + suffix)

        cmd, args, env = _mcp_server_spec(mcp_name, db_path)
        results: list[dict[str, Any]] = []
        observed_params: list[dict[str, str]] = []

        try:
            utt_map = await _probe_utterances(task, seeds)
            for idx, seed in enumerate(seeds):
                learned_goals: list[str] = []
                if mcp_name == "stategraph-mcp" and os.path.exists(db_path):
                    conn = sqlite3.connect(db_path)
                    try:
                        for name, slots_raw in conn.execute("SELECT name, slots FROM goals WHERE app='miniwob' GROUP BY name ORDER BY name"):
                            slots = json.loads(slots_raw or "[]")
                            learned_goals.append(f"{name}({','.join(slots)})" if slots else name)
                    except Exception:
                        pass
                    finally:
                        conn.close()

                run_id = f"{mcp_name}_{task}_s{seed}_{uuid.uuid4().hex[:8]}"
                url = f"http://127.0.0.1:8080/miniwob/{task}.html?seed={seed}&run_id={run_id}"
                utterance = utt_map.get(seed, "")
                sys_prompt = _system_prompt(mcp_name, learned_goals)
                user_prompt = f"Task: {utterance}\nStart URL: {url}"

                m = await _run_episode(
                    mcp_name=mcp_name,
                    server_cmd=cmd,
                    server_args=args,
                    server_env=env,
                    system_prompt=sys_prompt,
                    user_prompt=user_prompt,
                    model=model,
                    task=task,
                    seed=seed,
                    run_index=idx,
                    run_id=run_id,
                    utterance=utterance,
                    rewards=rewards,
                )
                if m.params_used:
                    observed_params.append(m.params_used)

                if mcp_name == "stategraph-mcp" and idx == len(seeds) - 1:
                    m.db_stats, m.pii_audit = _audit_sqlite_pii(db_path, observed_params)

                row = m.to_dict()
                print(
                    f"[{mcp_name:19s} {task:25s} s{seed}] "
                    f"{'PASS' if m.passed else 'FAIL'} raw={m.raw_reward:+.2f} "
                    f"wall={m.wall_s:5.2f}s llm={m.llm_calls:2d} tools={m.tool_calls:2d} "
                    f"tok={m.input_tokens}+{m.output_tokens}(th:{m.thoughts_tokens}) "
                    f"dec={m.decision_calls}/{m.decision_input_tokens}tok(${m.decision_cost_usd:.5f}) "
                    f"cost=${m.cost_usd:.5f} G:{m.graph_steps}/D:{m.decision_steps}/A:{m.agent_steps} "
                    f"layer={m.final_layer or '-'} err={m.error[:50]}",
                    flush=True,
                )
                results.append(row)
        finally:
            await runner.cleanup()
        return results

    return asyncio.run(_run())


def _row_cost_cached(r: dict[str, Any]) -> float:
    if "cost_cached_usd" in r and r["cost_cached_usd"] is not None:
        return float(r["cost_cached_usd"])
    in_price, out_price = PRICE_PER_M.get(r.get("model", "gemini-3.8-flash"), (0.50, 3.00))
    in_tok = int(r.get("input_tokens", 0))
    cached_tok = int(r.get("cached_tokens", 0))
    billed_out = int(r.get("output_tokens", 0)) + int(r.get("thoughts_tokens", 0))
    uncached_in = max(0, in_tok - cached_tok)
    cached_agent = round((uncached_in * in_price + cached_tok * in_price * 0.10 + billed_out * out_price) / 1_000_000, 6)
    dec_cost = float(r.get("decision_cost_usd", 0.0))
    return round(cached_agent + dec_cost, 6)


def _agg(rs: list[dict[str, Any]]) -> dict[str, float]:
    n = max(1, len(rs))
    passes = sum(1 for r in rs if r["passed"])
    exact_passes = sum(1 for r in rs if float(r.get("raw_reward", 0.0)) >= 0.9999)
    total_cost = sum(r["cost_usd"] for r in rs)
    total_cost_cached = sum(_row_cost_cached(r) for r in rs)
    return {
        "n": len(rs),
        "passes": passes,
        "exact_passes": exact_passes,
        "pass_rate": 100.0 * passes / n,
        "exact_pass_rate": 100.0 * exact_passes / n,
        "avg_wall": sum(r["wall_s"] for r in rs) / n,
        "avg_sg_ms": sum(r.get("sg_elapsed_ms", 0) for r in rs) / n,
        "avg_llm": sum(r["llm_calls"] for r in rs) / n,
        "avg_tools": sum(r["tool_calls"] for r in rs) / n,
        "avg_in_tok": sum(r["input_tokens"] for r in rs) / n,
        "avg_out_tok": sum(r["output_tokens"] + r.get("thoughts_tokens", 0) for r in rs) / n,
        "avg_tot_tok": sum(r["input_tokens"] + r["output_tokens"] + r.get("thoughts_tokens", 0) + r.get("decision_input_tokens", 0) for r in rs) / n,
        "avg_dec_calls": sum(r.get("decision_calls", 0) for r in rs) / n,
        "avg_dec_tok": sum(r.get("decision_input_tokens", 0) for r in rs) / n,
        "avg_dec_cost": sum(r.get("decision_cost_usd", 0.0) for r in rs) / n,
        "avg_agent_cost": sum(r.get("agent_cost_usd", r["cost_usd"]) for r in rs) / n,
        "avg_cost": total_cost / n,
        "total_cost": total_cost,
        "avg_cost_cached": total_cost_cached / n,
        "total_cost_cached": total_cost_cached,
        "cost_per_pass": (total_cost / passes) if passes > 0 else 0.0,
        "cost_cached_per_pass": (total_cost_cached / passes) if passes > 0 else 0.0,
        "cost_per_exact_pass": (total_cost / exact_passes) if exact_passes > 0 else 0.0,
        "cost_cached_per_exact_pass": (total_cost_cached / exact_passes) if exact_passes > 0 else 0.0,
        "total_dec_cost": sum(r.get("decision_cost_usd", 0.0) for r in rs),
        "avg_g": sum(r["graph_steps"] for r in rs) / n,
        "avg_d": sum(r["decision_steps"] for r in rs) / n,
        "avg_a": sum(r["agent_steps"] for r in rs) / n,
    }


def _ratio(num: float, den: float) -> str:
    if den <= 0:
        return "n/a"
    return f"{num / den:.2f}x"


def summarize(rows: list[dict[str, Any]], model: str) -> str:
    by_mcp: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_mcp[r["mcp_name"]].append(r)

    order = [m for m in ("stategraph-mcp", "playwright-mcp", "chrome-devtools-mcp") if m in by_mcp]
    for m in sorted(by_mcp):
        if m not in order:
            order.append(m)

    tasks_present = sorted({r["task"] for r in rows}, key=lambda t: ALL_TASKS.index(t) if t in ALL_TASKS else 999)
    n_seeds = len({r["seed"] for r in rows})

    lines = [
        f"# Benchmark #2: MiniWoB++ Matched MCP Smackdown ({len(tasks_present)} Tasks × {n_seeds} Seeds)",
        "",
        f"- **Calling LLM Agent (identical across all 3 MCPs):** `{model}` (`temperature=0.0`)",
        f"- **Grading:** Official Farama `miniwob-plusplus` `core.endEpisode` raw reward (`raw_reward > 0`)",
        f"- **Determinism:** Exact seeded `Math.seedrandom('miniwob-seed-<seed>')` per seed `0..{n_seeds - 1}`",
        "- **`stategraph-mcp` config:** Layer 2 `gemini-decision-1` enabled (`$0.10/1M` input tokens included in all costs); empty SQLite DB before Seed 0 of each task, persisting across Warm Seeds 1..4",
        "- **Cost accounting:** Both **Uncached** (`$0.50/1M` input, `$3.00/1M` out+thoughts) and **90% Cached** (Gemini implicit cache 90% discount on `cached_tokens`, matching `common/mcp_agent.py`) are reported alongside **Cost/Pass**.",
        "",
        "## Overall Summary (All Seeds Combined)",
        "",
        "| MCP Server | Runs | SR (`raw>0`) | Exact `1.0` SR | Avg Wall (s) | Avg LLM Calls | Avg Dec Calls | Avg Agent Tok | Avg Dec Tok | Avg Dec Cost ($) | Avg Cost ($) | Avg Cached Cost ($) | Cost/Pass (Unc / Cach) | Total Cost (Unc / Cach) | Avg G/D/A |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: |",
    ]
    overall_stats = {}
    for mcp in order:
        st = _agg(by_mcp[mcp])
        overall_stats[mcp] = st
        agent_tok = st["avg_in_tok"] + st["avg_out_tok"]
        lines.append(
            f"| **{mcp}** | {int(st['n'])} | {st['pass_rate']:.1f}% | {st['exact_pass_rate']:.1f}% | {st['avg_wall']:.2f}s | "
            f"{st['avg_llm']:.2f} | {st['avg_dec_calls']:.2f} | {agent_tok:,.0f} | "
            f"{st['avg_dec_tok']:,.0f} | ${st['avg_dec_cost']:.5f} | ${st['avg_cost']:.5f} | ${st['avg_cost_cached']:.5f} | "
            f"${st['cost_per_pass']:.5f} / ${st['cost_cached_per_pass']:.5f} | "
            f"${st['total_cost']:.4f} / ${st['total_cost_cached']:.4f} | "
            f"{st['avg_g']:.1f}/{st['avg_d']:.1f}/{st['avg_a']:.1f} |"
        )

    lines += [
        "",
        "## Cold (Seed 0) vs Warm Parameterized Seeds (Seeds 1..N)",
        "",
        "_Note: `Avg Session (ms)` reports `sg_elapsed_ms` across multi-turn sessions (which spans calling-LLM wait between `run`/`act`/`mark_goal`). Pure 1-turn Layer 1 engine execution time is shown separately in the Pure Layer 1 table below._",
        "",
        "| MCP Server | Split | Runs | SR (`raw>0`) | Exact `1.0` SR | Avg Wall (s) | Avg Session (ms) | Avg LLM Calls | Avg Dec Calls | Avg Total Tok | Avg Dec Cost ($) | Avg Cost ($) | Avg Cached Cost ($) | Cost/Pass (Unc / Cach) | Avg G/D/A |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: |",
    ]
    warm_stats = {}
    cold_stats = {}
    for mcp in order:
        rs = by_mcp[mcp]
        cold = [r for r in rs if r["run_index"] == 0]
        warm = [r for r in rs if r["run_index"] > 0]
        if cold:
            st = _agg(cold)
            cold_stats[mcp] = st
            sess_s = f"{st['avg_sg_ms']:,.0f}ms" if mcp == "stategraph-mcp" else "-"
            lines.append(
                f"| **{mcp}** | Cold (Seed 0) | {int(st['n'])} | {st['pass_rate']:.1f}% | {st['exact_pass_rate']:.1f}% | {st['avg_wall']:.2f}s | {sess_s} | "
                f"{st['avg_llm']:.2f} | {st['avg_dec_calls']:.2f} | "
                f"{st['avg_tot_tok']:,.0f} | ${st['avg_dec_cost']:.5f} | ${st['avg_cost']:.5f} | ${st['avg_cost_cached']:.5f} | "
                f"${st['cost_per_pass']:.5f} / ${st['cost_cached_per_pass']:.5f} | {st['avg_g']:.1f}/{st['avg_d']:.1f}/{st['avg_a']:.1f} |"
            )
        if warm:
            st = _agg(warm)
            warm_stats[mcp] = st
            sess_s = f"{st['avg_sg_ms']:,.0f}ms" if mcp == "stategraph-mcp" else "-"
            lines.append(
                f"| **{mcp}** | Warm (Seeds 1..{n_seeds - 1}) | {int(st['n'])} | {st['pass_rate']:.1f}% | {st['exact_pass_rate']:.1f}% | {st['avg_wall']:.2f}s | {sess_s} | "
                f"{st['avg_llm']:.2f} | {st['avg_dec_calls']:.2f} | "
                f"{st['avg_tot_tok']:,.0f} | ${st['avg_dec_cost']:.5f} | ${st['avg_cost']:.5f} | ${st['avg_cost_cached']:.5f} | "
                f"${st['cost_per_pass']:.5f} / ${st['cost_cached_per_pass']:.5f} | {st['avg_g']:.1f}/{st['avg_d']:.1f}/{st['avg_a']:.1f} |"
            )

    if "stategraph-mcp" in warm_stats:
        sg_w = warm_stats["stategraph-mcp"]
        sg_o = overall_stats["stategraph-mcp"]
        lines += [
            "",
            "## Efficiency Multipliers (`stategraph-mcp` vs Baselines)",
            "",
            "| Comparison | Split | Wall Speedup | LLM Call Reduction | Total Token Reduction | Cost Reduction (Uncached / 90% Cached) | Cost/Pass Reduction (Uncached / 90% Cached) |",
            "| :--- | :--- | ---: | ---: | ---: | :---: | :---: |",
        ]
        for base in ("playwright-mcp", "chrome-devtools-mcp"):
            if base in warm_stats:
                bw = warm_stats[base]
                lines.append(
                    f"| `stategraph-mcp` vs `{base}` | Warm (Seeds 1..{n_seeds - 1}) | "
                    f"**{_ratio(bw['avg_wall'], sg_w['avg_wall'])}** | "
                    f"**{_ratio(bw['avg_llm'], sg_w['avg_llm'])}** | "
                    f"**{_ratio(bw['avg_tot_tok'], sg_w['avg_tot_tok'])}** | "
                    f"**{_ratio(bw['avg_cost'], sg_w['avg_cost'])}** / **{_ratio(bw['avg_cost_cached'], sg_w['avg_cost_cached'])}** | "
                    f"{_ratio(bw['cost_per_pass'], sg_w['cost_per_pass'])} / {_ratio(bw['cost_cached_per_pass'], sg_w['cost_cached_per_pass'])} |"
                )
            if base in overall_stats:
                bo = overall_stats[base]
                lines.append(
                    f"| `stategraph-mcp` vs `{base}` | Overall (Seeds 0..{n_seeds - 1}) | "
                    f"{_ratio(bo['avg_wall'], sg_o['avg_wall'])} | "
                    f"{_ratio(bo['avg_llm'], sg_o['avg_llm'])} | "
                    f"{_ratio(bo['avg_tot_tok'], sg_o['avg_tot_tok'])} | "
                    f"{_ratio(bo['avg_cost'], sg_o['avg_cost'])} / {_ratio(bo['avg_cost_cached'], sg_o['avg_cost_cached'])} | "
                    f"{_ratio(bo['cost_per_pass'], sg_o['cost_per_pass'])} / {_ratio(bo['cost_cached_per_pass'], sg_o['cost_cached_per_pass'])} |"
                )

        sg_warm_rows = [r for r in by_mcp["stategraph-mcp"] if r["run_index"] > 0]
        pure_l1 = [
            r for r in sg_warm_rows
            if r.get("final_layer") == "graph"
            and r.get("graph_steps", 0) > 0
            and r.get("decision_steps", 0) == 0
            and r.get("agent_steps", 0) == 0
            and r["passed"]
        ]
        if pure_l1:
            l1_keys = {(r["task"], r["seed"]) for r in pure_l1}
            l1_sg = _agg(pure_l1)
            lines += [
                "",
                f'## Pure Layer 1 Warm Replay Subset ({len(pure_l1)}/{len(sg_warm_rows)} Warm Runs: `final_layer == "graph", G > 0, D = 0, A = 0, PASS`)',
                "",
                "_Every row in this subset completed in 1 MCP `run()` call (`llm_calls = 1`, `tool_calls = 1`), so `Avg Engine (ms)` reflects pure 1-turn Layer 1 replay latency (post-browser-open)._",
                "",
                "| MCP Server | Matched Runs | Avg Wall (s) | Avg Engine (ms) | Avg LLM Calls | Avg Total Tok | Avg Cost (Unc / Cach) | Speedup / Tok / Cost (Unc / Cach) vs Baseline |",
                "| :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: |",
                f"| **stategraph-mcp** | {len(pure_l1)} | {l1_sg['avg_wall']:.2f}s | {l1_sg['avg_sg_ms']:,.0f}ms | {l1_sg['avg_llm']:.2f} | {l1_sg['avg_tot_tok']:,.0f} | ${l1_sg['avg_cost']:.5f} / ${l1_sg['avg_cost_cached']:.5f} | baseline |",
            ]
            for base in ("playwright-mcp", "chrome-devtools-mcp"):
                matched = [r for r in by_mcp.get(base, []) if (r["task"], r["seed"]) in l1_keys]
                if matched:
                    bm = _agg(matched)
                    lines.append(
                        f"| **{base}** | {len(matched)} | {bm['avg_wall']:.2f}s | - | {bm['avg_llm']:.2f} | {bm['avg_tot_tok']:,.0f} | ${bm['avg_cost']:.5f} / ${bm['avg_cost_cached']:.5f} | "
                        f"**{_ratio(bm['avg_wall'], l1_sg['avg_wall'])}** wall / **{_ratio(bm['avg_tot_tok'], l1_sg['avg_tot_tok'])}** tok / **{_ratio(bm['avg_cost'], l1_sg['avg_cost'])}** unc (**{_ratio(bm['avg_cost_cached'], l1_sg['avg_cost_cached'])}** cach) |"
                    )

        pure_l1_exact = [r for r in pure_l1 if float(r.get("raw_reward", 0.0)) >= 0.9999]
        if pure_l1_exact and len(pure_l1_exact) != len(pure_l1):
            l1e_keys = {(r["task"], r["seed"]) for r in pure_l1_exact}
            l1e_sg = _agg(pure_l1_exact)
            lines += [
                "",
                f'### Exact-1.0 Pure Layer 1 Subset ({len(pure_l1_exact)}/{len(sg_warm_rows)} Warm Runs: `final_layer == "graph", G > 0, D = 0, A = 0, raw_reward == 1.0`)',
                "",
                "| MCP Server | Matched Runs | Avg Wall (s) | Avg Engine (ms) | Avg LLM Calls | Avg Total Tok | Avg Cost (Unc / Cach) | Speedup / Tok / Cost (Unc / Cach) vs Baseline |",
                "| :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: |",
                f"| **stategraph-mcp** | {len(pure_l1_exact)} | {l1e_sg['avg_wall']:.2f}s | {l1e_sg['avg_sg_ms']:,.0f}ms | {l1e_sg['avg_llm']:.2f} | {l1e_sg['avg_tot_tok']:,.0f} | ${l1e_sg['avg_cost']:.5f} / ${l1e_sg['avg_cost_cached']:.5f} | baseline |",
            ]
            for base in ("playwright-mcp", "chrome-devtools-mcp"):
                matched = [r for r in by_mcp.get(base, []) if (r["task"], r["seed"]) in l1e_keys]
                if matched:
                    bm = _agg(matched)
                    lines.append(
                        f"| **{base}** | {len(matched)} | {bm['avg_wall']:.2f}s | - | {bm['avg_llm']:.2f} | {bm['avg_tot_tok']:,.0f} | ${bm['avg_cost']:.5f} / ${bm['avg_cost_cached']:.5f} | "
                        f"**{_ratio(bm['avg_wall'], l1e_sg['avg_wall'])}** wall / **{_ratio(bm['avg_tot_tok'], l1e_sg['avg_tot_tok'])}** tok / **{_ratio(bm['avg_cost'], l1e_sg['avg_cost'])}** unc (**{_ratio(bm['avg_cost_cached'], l1e_sg['avg_cost_cached'])}** cach) |"
                    )

    audits = [r for r in by_mcp.get("stategraph-mcp", []) if r.get("pii_audit")]
    if audits:
        total_checked = sum(a["pii_audit"].get("checked_values", 0) for a in audits)
        total_leaks = sum(len(a["pii_audit"].get("leaks", [])) for a in audits)
        total_pat = sum(len(a["pii_audit"].get("pii_pattern_hits", [])) for a in audits)
        total_slugs = sum(a["pii_audit"].get("url_path_slug_hits", 0) for a in audits)
        total_opth = sum(a["pii_audit"].get("opth_locators", 0) for a in audits)
        total_plain_opt = sum(a["pii_audit"].get("plaintext_opt_locators", 0) for a in audits)
        state_names = sorted({n for a in audits for n in a["pii_audit"].get("states_names", [])})
        lines += [
            "",
            "## Zero-PII SQLite Audit (`stategraph-mcp`)",
            "",
            f"- Audited **{len(audits)}** task SQLite databases after Seed {n_seeds - 1}.",
            f"- Dynamic parameter values checked: **{total_checked}** | Parameter leaks: **{total_leaks}** | Email/phone regex hits: **{total_pat}**.",
            f"- Hostname-only `states.name`: `{', '.join(state_names) if state_names else 'n/a'}` | URL path/hash slug hits: **{total_slugs}** | FNV `|opth:` locators: **{total_opth}** | Plaintext `|opt:` leaks: **{total_plain_opt}**.",
        ]

    warm_label = f"Warm Seeds 1..{n_seeds - 1}" if n_seeds > 1 else "All Seeds"
    lines += [
        "",
        f"## Per-Task Breakdown ({warm_label} Matched Comparison; Pass Shown as All (Cold / Warm))",
        "",
        "| Task | Category | stategraph Pass (C/W) | stategraph Warm Wall / LLM / Tok / G:D:A | playwright Pass | playwright Warm Wall / LLM / Tok | devtools Pass | devtools Warm Wall / LLM / Tok |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    by_task_mcp: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_task_mcp[(r["task"], r["mcp_name"])].append(r)

    for task in tasks_present:
        cat = TASK_CATEGORIES.get(task, "")
        sg_rs = by_task_mcp.get((task, "stategraph-mcp"), [])
        pw_rs = by_task_mcp.get((task, "playwright-mcp"), [])
        cd_rs = by_task_mcp.get((task, "chrome-devtools-mcp"), [])

        def _pass_str(rs: list[dict[str, Any]]) -> str:
            if not rs:
                return "-"
            p = sum(1 for x in rs if x["passed"])
            return f"{p}/{len(rs)}"

        sg_c = [x for x in sg_rs if x["run_index"] == 0]
        sg_w = [x for x in sg_rs if x["run_index"] > 0]
        sg_pass = f"{_pass_str(sg_rs)} ({_pass_str(sg_c)}/{_pass_str(sg_w)})" if sg_rs else "-"
        sg_slice = sg_w if sg_w else sg_rs
        if sg_slice:
            sw = _agg(sg_slice)
            sg_stat = f"{sw['avg_wall']:.2f}s / {sw['avg_llm']:.1f} / {sw['avg_tot_tok']:,.0f} / {sw['avg_g']:.1f}:{sw['avg_d']:.1f}:{sw['avg_a']:.1f}"
        else:
            sg_stat = "-"

        pw_pass = _pass_str(pw_rs)
        pw_w = [x for x in pw_rs if x["run_index"] > 0]
        pw_slice = pw_w if pw_w else pw_rs
        pw_stat = "-"
        if pw_slice:
            po = _agg(pw_slice)
            pw_stat = f"{po['avg_wall']:.2f}s / {po['avg_llm']:.1f} / {po['avg_tot_tok']:,.0f}"

        cd_pass = _pass_str(cd_rs)
        cd_w = [x for x in cd_rs if x["run_index"] > 0]
        cd_slice = cd_w if cd_w else cd_rs
        cd_stat = "-"
        if cd_slice:
            co = _agg(cd_slice)
            cd_stat = f"{co['avg_wall']:.2f}s / {co['avg_llm']:.1f} / {co['avg_tot_tok']:,.0f}"

        lines.append(f"| `{task}` | {cat} | {sg_pass} | {sg_stat} | {pw_pass} | {pw_stat} | {cd_pass} | {cd_stat} |")

    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="Run smoke test (3 diverse tasks x 3 seeds across all 3 MCPs)")
    parser.add_argument("--tasks", nargs="+", default=None)
    parser.add_argument("--mcps", nargs="+", default=["stategraph-mcp", "playwright-mcp", "chrome-devtools-mcp"])
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--model", default="gemini-3.8-flash")
    parser.add_argument("--concurrency", type=int, default=9)
    parser.add_argument("--merge-from", default="")
    parser.add_argument("--out-name", default="")
    args = parser.parse_args()

    if args.smoke:
        tasks = args.tasks or SMOKE_TASKS
        seeds = list(range(3))
    else:
        tasks = args.tasks or ALL_TASKS
        seeds = list(range(args.seeds))

    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise SystemExit("GEMINI_API_KEY is required")

    work_items = [(mcp_name, task) for task in tasks for mcp_name in args.mcps]
    cap = max(1, args.concurrency)
    print(
        f"Launching {len(work_items)} Modal workers (concurrency={cap}: "
        f"{len(tasks)} tasks x {len(seeds)} seeds x {len(args.mcps)} MCPs = {len(work_items) * len(seeds)} runs)...",
        flush=True,
    )
    out_dir = Path(__file__).resolve().parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = args.out_name or ("smoke" if args.smoke else "miniwob_20x5")

    all_rows: list[dict[str, Any]] = []
    done_workers = 0
    with modal.enable_output():
        with app.run():
            in_flight: list[tuple[str, str, Any]] = []
            idx = 0
            while idx < len(work_items) or in_flight:
                while idx < len(work_items) and len(in_flight) < cap:
                    mcp_name, task = work_items[idx]
                    idx += 1
                    handle = run_worker.spawn(mcp_name, task, seeds, args.model, api_key)
                    in_flight.append((mcp_name, task, handle))
                done_one = False
                next_flight = []
                for mcp_name, task, handle in in_flight:
                    try:
                        rows = handle.get(timeout=0.5)
                        all_rows.extend(rows)
                        done_workers += 1
                        done_one = True
                        print(f"[PROGRESS {done_workers}/{len(work_items)}] finished {mcp_name} {task} ({len(rows)} seeds)", flush=True)
                        (out_dir / f"{tag}.partial.json").write_text(json.dumps(all_rows, indent=2))
                    except (TimeoutError, modal.exception.TimeoutError):
                        next_flight.append((mcp_name, task, handle))
                    except Exception as e:
                        done_workers += 1
                        print(f"[WORKER ERROR {mcp_name} {task}] {e}", flush=True)
                        done_one = True
                in_flight = next_flight
                if not done_one and in_flight:
                    time.sleep(0.5)

    merged_rows = all_rows
    if args.merge_from and Path(args.merge_from).exists():
        prev_rows = json.loads(Path(args.merge_from).read_text())
        replaced = {(r["mcp_name"], r["task"], r["seed"]) for r in all_rows}
        kept = []
        for r in prev_rows:
            if (r["mcp_name"], r["task"], r["seed"]) not in replaced:
                r.setdefault("decision_calls", 0)
                r.setdefault("decision_input_tokens", 0)
                r.setdefault("decision_cost_usd", 0.0)
                r.setdefault("agent_cost_usd", r.get("cost_usd", 0.0))
                r["cost_cached_usd"] = _row_cost_cached(r)
                kept.append(r)
        merged_rows = kept + all_rows

    (out_dir / f"{tag}.json").write_text(json.dumps(merged_rows, indent=2))
    partial_path = out_dir / f"{tag}.partial.json"
    if partial_path.exists():
        partial_path.unlink()
    md = summarize(merged_rows, args.model)
    (out_dir / f"{tag}.md").write_text(md)
    print("\n" + md, flush=True)


if __name__ == "__main__":
    main()
