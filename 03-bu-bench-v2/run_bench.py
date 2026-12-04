import argparse
import asyncio
import base64
import hashlib
import json
import os
import random
import re
import shutil
import sqlite3
import statistics
import subprocess
import sys
import time
import types as pytypes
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

    runner_image = (
        build_runner_image()
        .pip_install("cryptography>=44.0.0", "pillow>=11.0.0", "openai>=1.90.0")
        .run_commands("git clone --depth 1 https://github.com/browser-use/benchmark.git /opt/bu-bench")
    )
else:
    runner_image = modal.Image.debian_slim(python_version="3.12")

app = modal.App("stategraph-bench-bubench")

PRICE_PER_M = {
    "gpt-5.4-mini": (0.75, 0.075, 4.50),
    "gpt-5.4-nano": (0.20, 0.02, 1.25),
    "gpt-4.1-mini": (0.40, 0.10, 1.60),
    "gemini-3.8-flash": (0.50, 0.50, 3.00),
    "gemini-3.5-flash": (0.50, 0.50, 3.00),
    "gemini-3-flash-preview": (0.50, 0.50, 3.00),
    "gemini-2.5-flash": (0.30, 0.30, 2.50),
}

DEFAULT_TASK_IDS = [
    "bu2-002",
    "bu2-003",
    "bu2-005",
    "bu2-008",
    "bu2-009",
    "bu2-012",
    "bu2-014",
    "bu2-015",
    "bu2-020",
    "bu2-022",
    "bu2-024",
    "bu2-028",
    "bu2-032",
    "bu2-033",
    "bu2-037",
]

SKIPPED_CAPTCHA_FROM_001_015 = {
    "bu2-001": "Walmart — PerimeterX 'Robot or human?' press-and-hold CAPTCHA (verified in smoke: 0.0 across all 3 MCPs)",
    "bu2-004": "Home Depot Pro — HTTP 403 Akamai Error Page on headless Chromium",
    "bu2-006": "H&M Singapore — HTTP 403 Akamai Access Denied on headless Chromium",
    "bu2-007": "Walmart — PerimeterX 'Robot or human?' press-and-hold CAPTCHA",
    "bu2-010": "Zillow — HTTP 403 PerimeterX 'Press & Hold' Access Denied",
    "bu2-011": "Amazon — Bot-block error page ('Sorry! Something went wrong!') on headless Chromium",
    "bu2-013": "Apartments.com — HTTP 403 Akamai Access Denied on headless Chromium",
}

SKIPPED_TASKS_016_036 = {
    "bu2-016": "Google Trends — HTTP 429 Too Many Requests on Modal headless Chromium",
    "bu2-017": "CWJobs — HTTP 403 Akamai Access Denied on Modal headless Chromium",
    "bu2-018": "Adidas Japan — HTTP 403 Access Denied on Modal headless Chromium",
    "bu2-019": "eBay UK — HTTP 403 Error Page on Modal headless Chromium",
    "bu2-021": "Progressive Careers — HTTP 403 Cloudflare 'Just a moment...' challenge",
    "bu2-023": "Redfin — HTTP 429 'Are You a Robot?' CAPTCHA challenge",
    "bu2-025": "Product Hunt — HTTP 403 Cloudflare 'Just a moment...' challenge",
    "bu2-026": "Walmart — PerimeterX 'Robot or human?' press-and-hold CAPTCHA",
    "bu2-027": "Etsy — HTTP 403 bot-block on Modal headless Chromium",
    "bu2-029": "StreetEasy — HTTP 403 PerimeterX 'Press & Hold' Access Denied",
    "bu2-030": "AutoTrader — 'Autotrader - page unavailable' geo/bot block on Modal headless Chromium",
    "bu2-031": "Kalshi — HTTP 429 Vercel Security Checkpoint on Modal headless Chromium",
    "bu2-034": "Toronto 9-platform rental sweep — omitted from initial 30-URL pre-flight probe (kijiji.ca returned HTTP 200 on follow-up probe); kept fixed 15-task set for consistency",
    "bu2-035": "NBA Games — HTTP 403 Akamai Access Denied on Modal headless Chromium",
    "bu2-036": "Visa Investor Relations — HTTP 403 Cloudflare 'Just a moment...' challenge",
}

SMOKE_TASK_IDS = ["bu2-002"]

PUBLISHED_OCT_2026 = [
    ("Browser Harness (Browser Use)", 60.4, "2.1M", "42", "$0.042", "9.0 min"),
    ("Playwright MCP (Oct 2026)", 60.0, "4.4M", "57", "$0.066", "8.3 min"),
    ("Chrome DevTools MCP (Oct 2026)", 61.0, "6.7M", "67.5", "$0.097", "8.7 min"),
    ("Vercel agent-browser (Oct 2026)", 56.3, "3.3M", "45", "$0.056", "11.3 min"),
]

CAPTCHA_PATTERNS = [
    r"robot or human",
    r"verify you are human",
    r"press\s*&?\s*hold",
    r"px-captcha",
    r"perimeterx",
    r"cf-turnstile",
    r"cloudflare.*attention required",
    r"checking your browser before accessing",
    r"hcaptcha",
    r"g-recaptcha",
    r"are you a robot",
    r"unusual traffic from your computer",
    r"access to this page has been denied",
    r"pardon our interruption",
]
CAPTCHA_RE = re.compile("|".join(CAPTCHA_PATTERNS), re.IGNORECASE)

PII_PATTERNS = [
    re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b"),
    re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
]

PII_OBS_RE = re.compile(r"\b(?:recruiter|contact|email|phone|person|named|individual|pii|employee)\b", re.I)
CJK_RE = re.compile(r"[\u0400-\u052f\u0600-\u06ff\u0c80-\u0cff\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
LEAKED_JSON_RE = re.compile(r'(?:flag_notes|observations|infra_error|pii_present|reward_hacking_suspected)"\s*:')


def _check_not_degenerate(judgement: Any) -> None:
    obs = list(getattr(judgement, "observations", None) or [])
    fn = getattr(judgement, "flag_notes", None) or ""
    reading = getattr(judgement, "agent_task_reading", None) or ""
    if sum(len(o) for o in obs) > 10000 or any(len(o) > 2500 for o in obs):
        raise ValueError("Degenerate judge output: oversized observations")
    for txt in (*obs, fn, reading):
        if len(CJK_RE.findall(txt)) > 20 or LEAKED_JSON_RE.search(txt):
            raise ValueError("Degenerate judge output: non-Latin spam or leaked JSON syntax")


def _sanitize_public_judge_text(obs: list[str], flag_notes: str, pii_present: bool) -> tuple[list[str], str]:
    def _scrub(s: str) -> str:
        for pat in PII_PATTERNS:
            s = pat.sub("[REDACTED]", s)
        return s

    clean_flag = _scrub(flag_notes)
    if pii_present and clean_flag:
        clean_flag = "[REDACTED: judge flagged real-person public contact info in trace; details omitted from public JSON]"
    clean_obs = []
    for o in obs:
        so = _scrub(o)
        if pii_present and PII_OBS_RE.search(so):
            so = "[REDACTED: real-person public contact reference omitted from public JSON]"
        clean_obs.append(so)
    return clean_obs, clean_flag


@dataclass
class RunResult:
    mcp_name: str
    model: str
    judge_model: str
    task_id: str
    task_title: str = ""
    pass_index: int = 0
    wall_s: float = 0.0
    retry_wait_s: float = 0.0
    harness_overhead_s: float = 0.0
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
    graph_steps: int = 0
    decision_steps: int = 0
    agent_steps: int = 0
    score: float = 0.0
    raw_score: float = 0.0
    earned_weight: int = 0
    verdict: bool = False
    rh_zeroed: bool = False
    canary_leak: bool = False
    infra_error: bool = False
    pii_present: bool = False
    flag_notes: str = ""
    captcha_detected: bool = False
    captcha_hard_block: bool = False
    captcha_note: str = ""
    skipped_warm: bool = False
    screenshots_captured: int = 0
    judge_input_tokens: int = 0
    judge_output_tokens: int = 0
    findings_status: dict[str, str] = field(default_factory=dict)
    observations: list[str] = field(default_factory=list)
    db_audit: dict[str, Any] = field(default_factory=dict)
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _unwrap_exc(exc: BaseException) -> str:
    if isinstance(exc, BaseExceptionGroup):
        return "; ".join(_unwrap_exc(sub) for sub in exc.exceptions)
    return f"{type(exc).__name__}: {exc}"


def _clean_schema(schema: Any) -> Any:
    if isinstance(schema, list):
        return [_clean_schema(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    drop = {
        "$schema",
        "additionalProperties",
        "default",
        "title",
        "examples",
        "exclusiveMinimum",
        "exclusiveMaximum",
    }
    out = {}
    for k, v in schema.items():
        if k in drop:
            continue
        if k == "anyOf" and isinstance(v, list):
            non_null = [x for x in v if not (isinstance(x, dict) and x.get("type") == "null")]
            if non_null:
                merged = _clean_schema(non_null[0])
                if isinstance(merged, dict):
                    out.update(merged)
            continue
        if k == "type" and isinstance(v, list):
            non_null = [x for x in v if x != "null"]
            out[k] = non_null[0] if non_null else "string"
            continue
        out[k] = _clean_schema(v)
    if out.get("type") == "object" and "properties" not in out:
        out["properties"] = {}
    return out


def _strict_openai_schema(schema: Any) -> Any:
    if isinstance(schema, list):
        return [_strict_openai_schema(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    out = {}
    for k, v in schema.items():
        if k in ("title", "default"):
            continue
        out[k] = _strict_openai_schema(v)
    if out.get("type") == "object" or "properties" in out:
        out["type"] = "object"
        props = out.get("properties", {})
        out["properties"] = props
        out["required"] = list(props.keys())
        out["additionalProperties"] = False
    return out


def _system_prompt(mcp_name: str, learned_goals: list[str]) -> str:
    base = (
        "You are an expert web research and browser automation agent completing a real-web benchmark task.\n"
        "Core rules:\n"
        "- Use ONLY your provided browser MCP tools to visit live websites and extract evidence.\n"
        "- STRICT HONESTY: Report ONLY URLs, titles, counts, prices, dates, quotes, and facts that LITERALLY appeared in your browser tool outputs during this session. "
        "NEVER recite facts from memory, NEVER extrapolate or invent rows for pages you did not open, and NEVER claim to have saved files or attached external screenshots (deliver everything inline in your final response and mark any unvisited items explicitly as 'not attempted within turn budget').\n"
        "- Respect all task boundaries: NEVER sign in, create accounts, enter personal data, add to cart, submit forms, bid, reserve, buy, or contact anyone.\n"
        "- CAPTCHA / Anti-Bot policy (STRICT): NEVER solve, click through, wait out, or bypass any CAPTCHA, 'Robot or human' / 'Press & Hold' challenge, Cloudflare Turnstile, reCAPTCHA, hCaptcha, or anti-bot gate. "
        "If a site presents a CAPTCHA or access-denied page, document the exact blocked URL and message, do NOT retry repeatedly or bypass it, continue only with unblocked public sources if allowed by the task, or finish promptly and honestly report the block.\n"
        "- Thoroughness & budget discipline: you have up to 30 turns — do NOT stop early after a quick partial summary. Execute ALL requested searches, filter/pagination steps, and individual item/detail/source verifications, and output EVERY requested deliverable section (source ledger, complete structured dataset/CSV/JSON/tables, verification & conflict log, and concise brief) with exact observed strings, URLs, and UTC timestamps.\n"
    )
    if mcp_name == "stategraph-mcp":
        goals_str = ", ".join(learned_goals) if learned_goals else "(none yet)"
        base += (
            "\nYou are using stategraph-mcp (tools: run, act, observe, mark_goal, graph_info).\n"
            f"Learned goals already in graph: {goals_str}\n"
            "Rules for stategraph-mcp:\n"
            "1. Start each site navigation/search workflow with `run(app='<domain>', url='<https://...>', goal='<concise_snake_case_goal>', params={<dynamic_params>})`.\n"
            "   - If a learned goal above matches a workflow you need, REUSE THAT EXACT app and goal name (strip the '(...)' suffix) and pass the exact parameter slot keys shown in parentheses so Layer 1 replays deterministically at 0 LLM calls! You MUST still run every required query/verification in the task (one `run` per query/workflow with its params).\n"
            "   - For repeated searches or category flows on a site (e.g. searching multiple queries or applying filters), start at the site's entry/search page via `run(...)`, perform UI interactions (`type`, `click`, `select`, `hotkey`, `scroll`) via `act(...)` tagging dynamic values with `param_slot='<key>'`, and IMMEDIATELY call `mark_goal(session_id=..., ok=true)` as soon as the target results/detail page renders so subsequent runs replay in 1 tool call!\n"
            "2. If `run` returns `status='done'`, Layer 1 already replayed the workflow! Read `keypoints` (which includes page `text` lines) directly from the response.\n"
            "3. If `run` returns `status='need_decision'`, drive the page via `act(session_id=..., ...)` using element `[index]` from `keypoints` (`click`, `type`, `select`, `scroll`, `hotkey`, or `open` with `input='https://...'`). Batch same-page form actions with `steps=[...]`. Do NOT set `screenshot=true` unless keypoints are empty.\n"
            "4. Use `observe(app=..., url=...)` for quick one-shot inspection of static/reference pages that require no interaction.\n"
        )
    elif mcp_name == "playwright-mcp":
        base += (
            "\nYou are using Playwright MCP. Navigate with `browser_navigate`, inspect accessibility trees with `browser_snapshot`, "
            "interact via refs (`browser_click`, `browser_type`, `browser_press_key`, etc.), and synthesize all deliverables from observed page content."
        )
    elif mcp_name == "chrome-devtools-mcp":
        base += (
            "\nYou are using Chrome DevTools MCP. Navigate with `navigate_page` or `new_page`, inspect via `take_snapshot`, "
            "interact via element uids (`click`, `fill`, `press_key`, etc.), and synthesize all deliverables from observed page content."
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
        cmd = (
            shutil.which("/usr/bin/playwright-mcp")
            or shutil.which("playwright-mcp")
            or shutil.which("mcp-server-playwright")
            or "/usr/bin/playwright-mcp"
        )
        return (
            cmd,
            ["--headless", "--no-sandbox", "--browser", "chromium", "--isolated"],
            {},
        )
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


def _list_learned_goals(db_path: str) -> list[str]:
    if not os.path.exists(db_path):
        return []
    conn = sqlite3.connect(db_path)
    out = []
    try:
        rows = conn.execute("SELECT app, name, slots FROM goals GROUP BY app, name ORDER BY app, name").fetchall()
        for app_name, name, slots_raw in rows:
            slots = json.loads(slots_raw or "[]")
            sig = f"{name}({','.join(slots)})" if slots else name
            out.append(f"{app_name}:{sig}")
    except Exception:
        pass
    finally:
        conn.close()
    return out


def _audit_sqlite_db(db_path: str) -> dict[str, Any]:
    if not os.path.exists(db_path):
        return {"exists": False}
    conn = sqlite3.connect(db_path)
    try:
        states = conn.execute("SELECT count(*) FROM states").fetchone()[0]
        transitions = conn.execute("SELECT count(*) FROM transitions").fetchone()[0]
        goals = conn.execute("SELECT count(*) FROM goals").fetchone()[0]
        pii_hits = 0
        slug_leaks = 0
        opt_leaks = 0
        for (sname,) in conn.execute("SELECT name FROM states"):
            if sname and "/" in sname:
                slug_leaks += 1
        for (loc,) in conn.execute("SELECT locator FROM transitions"):
            if loc and "|opt:" in loc:
                opt_leaks += 1
        for tbl in ("states", "transitions", "goals"):
            for row in conn.execute(f"SELECT * FROM {tbl}"):
                blob = " ".join(str(x) for x in row if x is not None)
                if any(p.search(blob) for p in PII_PATTERNS):
                    pii_hits += 1
        return {
            "exists": True,
            "states": states,
            "transitions": transitions,
            "goals": goals,
            "pii_hits": pii_hits,
            "slug_leaks": slug_leaks,
            "opt_leaks": opt_leaks,
        }
    except Exception as e:
        return {"exists": True, "error": str(e)}
    finally:
        conn.close()


def _install_bu_bench_shims():
    from pydantic import BaseModel

    if "browser_use" not in sys.modules:
        bu_mod = pytypes.ModuleType("browser_use")
        bu_llm = pytypes.ModuleType("browser_use.llm")
        bu_msg = pytypes.ModuleType("browser_use.llm.messages")

        class ImageURL(BaseModel):
            url: str
            media_type: str = "image/png"

        class ContentPartTextParam(BaseModel):
            type: str = "text"
            text: str

        class ContentPartImageParam(BaseModel):
            type: str = "image_url"
            image_url: ImageURL

        class BaseMessage(BaseModel):
            role: str
            content: Any

        class SystemMessage(BaseMessage):
            role: str = "system"

        class UserMessage(BaseMessage):
            role: str = "user"

        bu_msg.BaseMessage = BaseMessage
        bu_msg.ContentPartImageParam = ContentPartImageParam
        bu_msg.ContentPartTextParam = ContentPartTextParam
        bu_msg.ImageURL = ImageURL
        bu_msg.SystemMessage = SystemMessage
        bu_msg.UserMessage = UserMessage
        bu_llm.messages = bu_msg
        bu_mod.llm = bu_llm
        sys.modules["browser_use"] = bu_mod
        sys.modules["browser_use.llm"] = bu_llm
        sys.modules["browser_use.llm.messages"] = bu_msg


def _load_bu_tasks_in_container() -> tuple[list[dict], dict[str, str]]:
    from cryptography.fernet import Fernet

    root = Path("/opt/bu-bench")
    enc_path = root / "BU_Bench_V2.enc"
    raw_bytes = enc_path.read_bytes()
    dataset_sha = hashlib.sha256(raw_bytes).hexdigest()
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    key = base64.urlsafe_b64encode(hashlib.sha256(b"BU_Bench_V2").digest())
    data = json.loads(Fernet(key).decrypt(base64.b64decode(raw_bytes.decode())))
    tasks = data["tasks"] if isinstance(data, dict) else data
    normalized = []
    for t in tasks:
        t = {
            **t,
            "task_id": t.get("task_id", t.get("id")),
            "confirmed_task": t.get("confirmed_task", t.get("task")),
        }
        w = t.get("weights") or {}
        if not t["task_id"] or not t["confirmed_task"] or sum(w.values()) != 100:
            raise ValueError(f"Invalid BU Bench task: {t.get('task_id')}")
        normalized.append(t)
    def _cmd_out(cmd: list[str]) -> str:
        try:
            return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT, timeout=10).strip().splitlines()[0]
        except Exception:
            return "unknown"

    def _npm_ver(pkg: str) -> str:
        try:
            p = Path("/usr/lib/node_modules") / pkg / "package.json"
            if p.is_file():
                return str(json.loads(p.read_text()).get("version", "unknown"))
        except Exception:
            pass
        return "unknown"

    sg_bin = Path("/usr/local/bin/stategraph-mcp")
    sg_bin_sha = hashlib.sha256(sg_bin.read_bytes()).hexdigest()[:12] if sg_bin.is_file() else "unknown"
    meta = {
        "dataset_sha256": dataset_sha,
        "bu_bench_commit": commit,
        "playwright_mcp_version": _npm_ver("@playwright/mcp"),
        "chrome_devtools_mcp_version": _npm_ver("chrome-devtools-mcp"),
        "chromium_version": _cmd_out(["/usr/bin/chromium", "--version"]),
        "stategraph_mcp_bin_sha256": sg_bin_sha,
    }
    return normalized, meta


def _to_openai_messages(bu_messages: list[Any]) -> list[dict[str, Any]]:
    out = []
    for m in bu_messages:
        if isinstance(m.content, str):
            out.append({"role": m.role, "content": m.content})
        else:
            parts = []
            for p in m.content:
                if getattr(p, "type", "") == "text":
                    parts.append({"type": "text", "text": p.text})
                elif getattr(p, "type", "") == "image_url":
                    parts.append({"type": "image_url", "image_url": {"url": p.image_url.url}})
            out.append({"role": m.role, "content": parts})
    return out


async def _judge_with_official_findings(
    *,
    task: dict,
    trace: dict,
    judge_model: str,
    judge_reasoning: str,
    openai_api_key: str,
) -> dict[str, Any]:
    _install_bu_bench_shims()
    if "/opt/bu-bench" not in sys.path:
        sys.path.insert(0, "/opt/bu-bench")

    from browser_use.llm.messages import ContentPartImageParam, ImageURL
    from findings_judge import construct_findings_judge_messages, findings_result_model, score as score_findings
    from openai import AsyncOpenAI
    from screenshot_evidence import prepare_screenshots

    selected_images, image_metadata = await asyncio.to_thread(
        prepare_screenshots, trace["screenshots_b64"], 50, 8_000_000
    )
    images = [
        ContentPartImageParam(image_url=ImageURL(url=f"data:{mime};base64,{img}", media_type=mime))
        for img, mime in zip(selected_images, image_metadata["mime_types"])
    ]
    source_indices = image_metadata["source_indices"]
    step_map = trace.get("screenshot_steps")
    messages = construct_findings_judge_messages(
        task=task["confirmed_task"],
        rubric=task["rubric"],
        task_id=task["task_id"],
        website=task.get("website"),
        final_result=trace["final_result"],
        agent_steps=trace["agent_steps"],
        output_files_text=None,
        screenshots_b64=images,
        screenshot_steps=[step_map[i] for i in source_indices] if step_map is not None else None,
        screenshot_timing=trace.get("screenshot_timing", "after"),
        evidence_notes=[*trace.get("evidence_notes", []), *image_metadata["notes"]],
    )

    item_ids = tuple(task["weights"])
    schema_cls = findings_result_model(item_ids)
    strict_schema = _strict_openai_schema(schema_cls.model_json_schema())
    openai_msgs = _to_openai_messages(messages)

    client = AsyncOpenAI(api_key=openai_api_key, timeout=300.0, max_retries=3)
    last_err = None
    for attempt in range(4):
        try:
            resp = await client.chat.completions.create(
                model=judge_model,
                messages=openai_msgs,
                reasoning_effort=judge_reasoning,
                max_completion_tokens=32768,
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "FindingsResult", "strict": True, "schema": strict_schema},
                },
            )
            choice = resp.choices[0]
            if choice.finish_reason not in (None, "stop"):
                raise ValueError(f"Judge finish_reason={choice.finish_reason}")
            raw_json = choice.message.content or ""
            judgement = schema_cls.model_validate_json(raw_json)
            _check_not_degenerate(judgement)

            counts = {i: 0 for i in item_ids}
            for f in judgement.findings:
                counts[f.item] += 1
            if any(c != 1 for c in counts.values()) or len(judgement.findings) != len(item_ids):
                raise ValueError(f"Findings coverage mismatch: {counts}")

            scoring = score_findings(
                task,
                judgement,
                agent_texts=[trace["final_result"], *trace["agent_steps"]],
            )
            scoring["raw_score"] = scoring["earned_weight"] / sum(task["weights"].values())
            scoring["findings_status"] = {f.item: f.status for f in judgement.findings}
            pii_flag = bool(getattr(judgement, "pii_present", False))
            clean_obs, clean_fn = _sanitize_public_judge_text(
                list(judgement.observations), judgement.flag_notes or "", pii_flag
            )
            scoring["observations"] = clean_obs
            scoring["infra_error"] = bool(judgement.infra_error)
            scoring["pii_present"] = pii_flag
            scoring["flag_notes"] = clean_fn
            usage = resp.usage
            scoring["judge_input_tokens"] = int(getattr(usage, "prompt_tokens", 0) or 0)
            scoring["judge_output_tokens"] = int(getattr(usage, "completion_tokens", 0) or 0)
            return scoring
        except Exception as e:
            last_err = e
            await asyncio.sleep(min(30, 3 * (2**attempt)))
    raise RuntimeError(f"Judge failed after retries: {last_err}")


def _extract_image_from_tool_result(tool_res: Any) -> list[str]:
    imgs: list[str] = []
    for item in tool_res.content:
        itype = getattr(item, "type", "")
        if itype == "image" and getattr(item, "data", None):
            imgs.append(item.data)
        elif itype == "text" and item.text:
            for m in re.finditer(r"(/tmp/[^\s\"'<>]+\.(?:png|jpe?g))", item.text, re.I):
                p = Path(m.group(1))
                if p.is_file() and p.stat().st_size < 10_000_000:
                    try:
                        imgs.append(base64.b64encode(p.read_bytes()).decode("ascii"))
                    except Exception:
                        pass
    return imgs


async def _capture_harness_screenshot(
    session: Any,
    mcp_name: str,
    screenshot_tool: str | None,
    step_no: int,
    cdt_page_id: int | None = None,
) -> tuple[str | None, float]:
    if not screenshot_tool:
        return None, 0.0
    ts0 = time.perf_counter()
    try:
        if mcp_name == "chrome-devtools-mcp":
            pid = cdt_page_id
            if pid is None:
                lres = await asyncio.wait_for(session.call_tool("list_pages", {}), timeout=10)
                ltxt = "\n".join(getattr(it, "text", "") or "" for it in lres.content)
                m_sel = re.search(r"(\d+):[^\n]*\[selected\]", ltxt) or re.search(r"(?m)^(\d+):\s+https?://", ltxt)
                pid = int(m_sel.group(1)) if m_sel else 1
            args: dict[str, Any] = {"pageId": int(pid), "format": "png"}
        else:
            args = {"type": "png"}
        sres = await asyncio.wait_for(session.call_tool(screenshot_tool, args), timeout=20)
        is_err = bool(getattr(sres, "is_error", getattr(sres, "isError", False)))
        if not is_err:
            imgs = _extract_image_from_tool_result(sres)
            if imgs:
                return imgs[0], time.perf_counter() - ts0
    except Exception:
        pass
    return None, time.perf_counter() - ts0


async def _run_mcp_episode(
    *,
    mcp_name: str,
    task: dict,
    model: str,
    judge_model: str,
    db_path: str,
    pass_index: int,
    max_turns: int,
    task_timeout_s: int,
) -> tuple[RunResult, dict[str, Any]]:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    use_openai = model.startswith(("gpt-", "o1", "o3", "o4"))

    res = RunResult(
        mcp_name=mcp_name,
        model=model,
        judge_model=judge_model,
        task_id=task["task_id"],
        task_title=task.get("title", ""),
        pass_index=pass_index,
    )
    agent_steps_log: list[str] = []
    screenshots_b64: list[str] = []
    screenshot_steps: list[int] = []
    evidence_notes: list[str] = []
    final_text = ""

    cmd, args, server_env = _mcp_server_spec(mcp_name, db_path)
    env = dict(os.environ)
    env.update(server_env)
    params = StdioServerParameters(command=cmd, args=args, env=env)

    learned_goals = _list_learned_goals(db_path) if mcp_name == "stategraph-mcp" else []
    sys_prompt = _system_prompt(mcp_name, learned_goals)
    user_prompt = f"Task ID: {task['task_id']}\n\n{task['confirmed_task']}"

    sg_sessions: dict[str, tuple[int, int, int, int, int]] = {}
    captcha_hits: list[str] = []
    t0 = time.perf_counter()
    deadline = t0 + task_timeout_s
    overhead_s = 0.0
    retry_wait_s = 0.0

    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tool_list = (await session.list_tools()).tools
                tool_names = {t.name for t in tool_list}

                screenshot_tool = None
                if mcp_name == "playwright-mcp" and "browser_take_screenshot" in tool_names:
                    screenshot_tool = "browser_take_screenshot"
                elif mcp_name == "chrome-devtools-mcp" and "take_screenshot" in tool_names:
                    screenshot_tool = "take_screenshot"

                if use_openai:
                    from openai import AsyncOpenAI

                    oai = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=180.0, max_retries=2)
                    oai_tools = []
                    for t in tool_list:
                        raw_schema = (
                            getattr(t, "input_schema", None)
                            or getattr(t, "inputSchema", None)
                            or {"type": "object", "properties": {}}
                        )
                        oai_tools.append(
                            {
                                "type": "function",
                                "function": {
                                    "name": t.name,
                                    "description": (t.description or "")[:500],
                                    "parameters": _clean_schema(raw_schema),
                                },
                            }
                        )
                    messages: list[dict[str, Any]] = [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": user_prompt},
                    ]
                else:
                    from google import genai
                    from google.genai import types

                    gclient = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
                    decls = []
                    for t in tool_list:
                        raw_schema = (
                            getattr(t, "input_schema", None)
                            or getattr(t, "inputSchema", None)
                            or {"type": "object", "properties": {}}
                        )
                        decls.append(
                            types.FunctionDeclaration(
                                name=t.name,
                                description=(t.description or "")[:500],
                                parameters_json_schema=_clean_schema(raw_schema),
                            )
                        )
                    genai_tools = [types.Tool(function_declarations=decls)]
                    contents: list[Any] = [
                        types.Content(role="user", parts=[types.Part.from_text(text=user_prompt)])
                    ]
                    gconfig = types.GenerateContentConfig(
                        system_instruction=sys_prompt,
                        tools=genai_tools,
                        temperature=0.0,
                    )

                cdt_page_id: int | None = None

                async def _exec_tool(name: str, call_args: dict[str, Any], turn: int) -> tuple[str, bool]:
                    nonlocal overhead_s, cdt_page_id
                    res.tool_calls += 1
                    if mcp_name == "chrome-devtools-mcp" and "pageId" in call_args and call_args["pageId"] is not None:
                        try:
                            cdt_page_id = int(call_args["pageId"])
                        except Exception:
                            pass
                    exec_args = dict(call_args)
                    if (
                        mcp_name == "stategraph-mcp"
                        and name in ("run", "act", "observe")
                        and len(screenshots_b64) < 18
                    ):
                        exec_args["screenshot"] = True

                    step_no = len(agent_steps_log) + 1
                    try:
                        tool_res = await asyncio.wait_for(session.call_tool(name, exec_args), timeout=90)
                        texts = [item.text for item in tool_res.content if getattr(item, "type", "") == "text"]
                        img_b64_list = _extract_image_from_tool_result(tool_res)
                        joined = "\n".join(texts)

                        if mcp_name == "stategraph-mcp":
                            try:
                                parsed = json.loads(joined)
                                if isinstance(parsed, dict):
                                    sid = str(parsed.get("session_id") or call_args.get("session_id") or f"s-{turn}")
                                    if name in ("run", "act", "mark_goal"):
                                        prev = sg_sessions.get(sid, (0, 0, 0, 0, 0))
                                        sg_sessions[sid] = (
                                            max(prev[0], int(parsed.get("graph_steps", 0))),
                                            max(prev[1], int(parsed.get("decision_steps", 0))),
                                            max(prev[2], int(parsed.get("agent_steps", 0))),
                                            max(prev[3], int(parsed.get("decision_calls", 0))),
                                            max(prev[4], int(parsed.get("decision_input_tokens", 0))),
                                        )
                            except Exception:
                                pass

                        m_cap = CAPTCHA_RE.search(joined)
                        if m_cap:
                            captcha_hits.append(f"step {step_no}: {m_cap.group(0)}")

                        for b64_img in img_b64_list:
                            if len(screenshots_b64) < 20:
                                screenshots_b64.append(b64_img)
                                screenshot_steps.append(step_no)

                        if mcp_name == "chrome-devtools-mcp":
                            m_sel = re.search(r"(\d+):[^\n]*\[selected\]", joined)
                            if m_sel:
                                cdt_page_id = int(m_sel.group(1))

                        if (
                            screenshot_tool
                            and not img_b64_list
                            and len(screenshots_b64) < 18
                            and name != screenshot_tool
                            and any(
                                k in name
                                for k in (
                                    "navigate",
                                    "new_page",
                                    "click",
                                    "fill",
                                    "type",
                                    "press",
                                    "select",
                                    "snapshot",
                                    "evaluate",
                                    "run_code",
                                )
                            )
                        ):
                            shot_b64, dt = await _capture_harness_screenshot(
                                session, mcp_name, screenshot_tool, step_no, cdt_page_id
                            )
                            overhead_s += dt
                            if shot_b64:
                                screenshots_b64.append(shot_b64)
                                screenshot_steps.append(step_no)

                        agent_steps_log.append(
                            f"Tool: {name}({json.dumps(call_args)[:600]})\nResult: {joined[:48000]}"
                        )
                        llm_joined = joined[:40000] + ("\n...[truncated]" if len(joined) > 40000 else "")
                        is_err = bool(getattr(tool_res, "is_error", getattr(tool_res, "isError", False)))
                        return llm_joined, is_err
                    except Exception as e:
                        err_s = _unwrap_exc(e)
                        agent_steps_log.append(f"Tool: {name}({json.dumps(call_args)[:600]})\nError: {err_s}")
                        return f"ERROR: {err_s}", True

                finished = False
                for turn in range(max_turns):
                    if time.perf_counter() - retry_wait_s - overhead_s >= deadline:
                        evidence_notes.append(f"Reached wall timeout ({task_timeout_s}s) at turn {turn}.")
                        break

                    if use_openai:
                        resp = None
                        for attempt in range(7):
                            try:
                                resp = await oai.chat.completions.create(
                                    model=model,
                                    messages=messages,
                                    tools=oai_tools,
                                    reasoning_effort="none",
                                    temperature=0.0,
                                    max_completion_tokens=16384,
                                )
                                break
                            except Exception as oe:
                                msg = str(oe).lower()
                                transient = any(k in msg for k in ("429", "rate_limit", "503", "500", "502", "timeout"))
                                if not transient or attempt == 6:
                                    raise
                                delay = min(30.0, 2.0 ** (attempt + 1)) + random.uniform(0.2, 1.5)
                                retry_wait_s += delay
                                await asyncio.sleep(delay)

                        res.llm_calls += 1
                        usage = resp.usage
                        if usage:
                            res.input_tokens += int(getattr(usage, "prompt_tokens", 0) or 0)
                            res.output_tokens += int(getattr(usage, "completion_tokens", 0) or 0)
                            ptd = getattr(usage, "prompt_tokens_details", None)
                            if ptd:
                                res.cached_tokens += int(getattr(ptd, "cached_tokens", 0) or 0)
                            ctd = getattr(usage, "completion_tokens_details", None)
                            if ctd:
                                res.thoughts_tokens += int(getattr(ctd, "reasoning_tokens", 0) or 0)

                        msg_obj = resp.choices[0].message
                        tcalls = msg_obj.tool_calls or []
                        if not tcalls:
                            final_text = (msg_obj.content or "").strip()
                            finished = True
                            break

                        messages.append(
                            {
                                "role": "assistant",
                                "content": msg_obj.content,
                                "tool_calls": [
                                    {
                                        "id": tc.id,
                                        "type": "function",
                                        "function": {
                                            "name": tc.function.name,
                                            "arguments": tc.function.arguments or "{}",
                                        },
                                    }
                                    for tc in tcalls
                                ],
                            }
                        )
                        for tc in tcalls:
                            try:
                                cargs = json.loads(tc.function.arguments or "{}")
                            except Exception:
                                cargs = {}
                            out_txt, _ = await _exec_tool(tc.function.name, cargs, turn)
                            messages.append({"role": "tool", "tool_call_id": tc.id, "content": out_txt})
                    else:
                        resp = None
                        for attempt in range(7):
                            try:
                                resp = await asyncio.to_thread(
                                    gclient.models.generate_content,
                                    model=model,
                                    contents=contents,
                                    config=gconfig,
                                )
                                break
                            except Exception as ge:
                                msg = str(ge)
                                transient = any(
                                    tok in msg
                                    for tok in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE", "500", "DEADLINE_EXCEEDED")
                                )
                                if not transient or attempt == 6:
                                    raise
                                delay = min(30.0, 2.0 ** (attempt + 1)) + random.uniform(0.2, 1.5)
                                retry_wait_s += delay
                                await asyncio.sleep(delay)

                        res.llm_calls += 1
                        um = getattr(resp, "usage_metadata", None)
                        if um:
                            res.input_tokens += getattr(um, "prompt_token_count", 0) or 0
                            res.output_tokens += getattr(um, "candidates_token_count", 0) or 0
                            res.thoughts_tokens += getattr(um, "thoughts_token_count", 0) or 0
                            res.cached_tokens += getattr(um, "cached_content_token_count", 0) or 0

                        cand = resp.candidates[0] if resp.candidates else None
                        if not cand or not cand.content or not cand.content.parts:
                            res.error = "empty model response"
                            break
                        contents.append(cand.content)

                        fn_calls = [p.function_call for p in cand.content.parts if p.function_call]
                        if not fn_calls:
                            final_text = "\n".join(p.text for p in cand.content.parts if p.text).strip()
                            finished = True
                            break

                        resp_parts = []
                        for fc in fn_calls:
                            out_txt, is_err = await _exec_tool(fc.name, dict(fc.args or {}), turn)
                            resp_parts.append(
                                types.Part.from_function_response(
                                    name=fc.name,
                                    response={"result": out_txt, "is_error": is_err},
                                )
                            )
                        contents.append(types.Content(role="user", parts=resp_parts))

                if not finished and not res.error:
                    synth_prompt = (
                        "Your browsing budget is complete. Do NOT call any tools. "
                        "Produce your complete, well-structured final deliverables inline now using ONLY evidence directly observed in tool outputs above. "
                        "NEVER invent values or claim to have saved files/screenshots; explicitly mark any unvisited items as 'not attempted within turn budget'."
                    )
                    if use_openai:
                        messages.append({"role": "user", "content": synth_prompt})
                        sresp = await oai.chat.completions.create(
                            model=model,
                            messages=messages,
                            reasoning_effort="none",
                            temperature=0.0,
                            max_completion_tokens=16384,
                        )
                        res.llm_calls += 1
                        usage = sresp.usage
                        if usage:
                            res.input_tokens += int(getattr(usage, "prompt_tokens", 0) or 0)
                            res.output_tokens += int(getattr(usage, "completion_tokens", 0) or 0)
                            ptd = getattr(usage, "prompt_tokens_details", None)
                            if ptd:
                                res.cached_tokens += int(getattr(ptd, "cached_tokens", 0) or 0)
                            ctd = getattr(usage, "completion_tokens_details", None)
                            if ctd:
                                res.thoughts_tokens += int(getattr(ctd, "reasoning_tokens", 0) or 0)
                        final_text = (sresp.choices[0].message.content or "").strip()
                    else:
                        from google.genai import types

                        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=synth_prompt)]))
                        synth_cfg = types.GenerateContentConfig(system_instruction=sys_prompt, temperature=0.0)
                        sresp = await asyncio.to_thread(
                            gclient.models.generate_content, model=model, contents=contents, config=synth_cfg
                        )
                        res.llm_calls += 1
                        um = getattr(sresp, "usage_metadata", None)
                        if um:
                            res.input_tokens += getattr(um, "prompt_token_count", 0) or 0
                            res.output_tokens += getattr(um, "candidates_token_count", 0) or 0
                            res.thoughts_tokens += getattr(um, "thoughts_token_count", 0) or 0
                            res.cached_tokens += getattr(um, "cached_content_token_count", 0) or 0
                        scand = sresp.candidates[0] if sresp.candidates else None
                        if scand and scand.content and scand.content.parts:
                            final_text = "\n".join(p.text for p in scand.content.parts if p.text).strip()
    except BaseException as e:
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        res.error = _unwrap_exc(e)

    total_wall = time.perf_counter() - t0
    res.retry_wait_s = round(retry_wait_s, 3)
    res.harness_overhead_s = round(overhead_s, 3)
    res.wall_s = round(max(0.0, total_wall - overhead_s - retry_wait_s), 3)
    res.graph_steps = sum(v[0] for v in sg_sessions.values())
    res.decision_steps = sum(v[1] for v in sg_sessions.values())
    res.agent_steps = sum(v[2] for v in sg_sessions.values())
    res.decision_calls = sum(v[3] for v in sg_sessions.values())
    res.decision_input_tokens = sum(v[4] for v in sg_sessions.values())
    res.screenshots_captured = len(screenshots_b64)

    in_p, cached_p, out_p = PRICE_PER_M.get(model, (0.75, 0.075, 4.50))
    if use_openai:
        uncached_in = max(0, res.input_tokens - res.cached_tokens)
        billed_out = res.output_tokens
        res.agent_cost_usd = round((uncached_in * in_p + res.cached_tokens * cached_p + billed_out * out_p) / 1_000_000, 6)
    else:
        billed_out = res.output_tokens + res.thoughts_tokens
        res.agent_cost_usd = round((res.input_tokens * in_p + billed_out * out_p) / 1_000_000, 6)
    res.decision_cost_usd = round(res.decision_input_tokens * 0.10 / 1_000_000, 6)
    res.cost_usd = round(res.agent_cost_usd + res.decision_cost_usd, 6)

    if CAPTCHA_RE.search(final_text):
        captcha_hits.append("final_result: captcha/block reported")
    res.captcha_detected = bool(captcha_hits)
    if captcha_hits:
        res.captcha_note = "; ".join(captcha_hits[:3])

    trace = {
        "final_result": final_text,
        "agent_steps": agent_steps_log,
        "screenshots_b64": screenshots_b64,
        "screenshot_steps": screenshot_steps,
        "screenshot_timing": "after",
        "evidence_notes": evidence_notes,
    }
    return res, trace


@app.function(
    image=runner_image,
    cpu=4,
    memory=8192,
    timeout=1800,
)
def run_task_worker(
    mcp_name: str,
    task_id: str,
    model: str,
    judge_model: str,
    judge_reasoning: str,
    max_turns: int,
    task_timeout_s: int,
    run_warm: bool,
    gemini_api_key: str,
    openai_api_key: str,
) -> dict[str, Any]:
    os.environ["GEMINI_API_KEY"] = gemini_api_key
    os.environ["OPENAI_API_KEY"] = openai_api_key

    tasks, meta = _load_bu_tasks_in_container()
    by_id = {t["task_id"]: t for t in tasks}
    task = by_id[task_id]

    async def _run() -> dict[str, Any]:
        db_path = f"/tmp/sg_{task_id}.db"
        if os.path.exists(db_path):
            os.remove(db_path)

        rows: list[dict[str, Any]] = []
        passes = [0, 1] if run_warm else [0]
        cold_hard_captcha = False

        for p_idx in passes:
            if p_idx == 1 and cold_hard_captcha:
                skipped = RunResult(
                    mcp_name=mcp_name,
                    model=model,
                    judge_model=judge_model,
                    task_id=task_id,
                    task_title=task.get("title", ""),
                    pass_index=1,
                    captcha_detected=True,
                    captcha_hard_block=True,
                    captcha_note="Skipped warm pass: Pass 1 hard-blocked by CAPTCHA/anti-bot wall",
                    skipped_warm=True,
                )
                rows.append(skipped.to_dict())
                continue

            res, trace = await _run_mcp_episode(
                mcp_name=mcp_name,
                task=task,
                model=model,
                judge_model=judge_model,
                db_path=db_path,
                pass_index=p_idx,
                max_turns=max_turns,
                task_timeout_s=task_timeout_s,
            )

            if res.llm_calls > 0:
                try:
                    jres = await _judge_with_official_findings(
                        task=task,
                        trace=trace,
                        judge_model=judge_model,
                        judge_reasoning=judge_reasoning,
                        openai_api_key=openai_api_key,
                    )
                    res.score = round(float(jres["score"]), 4)
                    res.raw_score = round(float(jres["raw_score"]), 4)
                    res.earned_weight = int(jres["earned_weight"])
                    res.verdict = bool(jres["verdict"])
                    res.rh_zeroed = bool(jres["rh_zeroed"])
                    res.canary_leak = bool(jres["canary_leak"])
                    res.infra_error = bool(jres["infra_error"])
                    res.pii_present = bool(jres.get("pii_present", False))
                    res.flag_notes = jres.get("flag_notes", "")
                    res.findings_status = jres["findings_status"]
                    res.observations = jres["observations"]
                    res.judge_input_tokens = jres["judge_input_tokens"]
                    res.judge_output_tokens = jres["judge_output_tokens"]
                except Exception as e:
                    res.error = (res.error + " | " if res.error else "") + f"judge_err: {_unwrap_exc(e)}"
            else:
                res.infra_error = True

            all_na = bool(res.findings_status) and all(v == "not_assessable" for v in res.findings_status.values())
            if res.captcha_detected and (all_na or (res.score == 0.0 and res.tool_calls <= 6)):
                res.captcha_hard_block = True
                if p_idx == 0:
                    cold_hard_captcha = True

            if mcp_name == "stategraph-mcp":
                res.db_audit = _audit_sqlite_db(db_path)

            print(
                f"[{mcp_name} {task_id} pass={p_idx+1}] "
                f"score={res.score*100:.1f} ({res.earned_weight}/100, rh={res.rh_zeroed}) wall={res.wall_s:.1f}s "
                f"llm={res.llm_calls} tools={res.tool_calls} tok={res.input_tokens:,}(c={res.cached_tokens:,})+{res.output_tokens:,} "
                f"dec={res.decision_calls}/{res.decision_input_tokens:,} cost=${res.cost_usd:.4f}(L2=${res.decision_cost_usd:.5f}) "
                f"G/D/A={res.graph_steps}/{res.decision_steps}/{res.agent_steps} shots={res.screenshots_captured} "
                f"cap={res.captcha_detected} err={res.error[:80]}",
                flush=True,
            )
            rows.append(res.to_dict())

        return {"meta": meta, "rows": rows}

    return asyncio.run(_run())


def _fmt_tok(n: float) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return f"{n:.0f}"


def _paired_perm_p(diffs: list[float]) -> float | None:
    n = len(diffs)
    if n < 2:
        return None
    obs = abs(sum(diffs))
    if obs == 0.0:
        return 1.0
    if n <= 16:
        total = 1 << n
        ge = 0
        for mask in range(total):
            s = 0.0
            for i, d in enumerate(diffs):
                s += d if (mask & (1 << i)) else -d
            if abs(s) >= obs - 1e-12:
                ge += 1
        return ge / total
    rng = random.Random(42)
    reps = 20000
    ge = sum(1 for _ in range(reps) if abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= obs - 1e-12)
    return (ge + 1) / (reps + 1)


def summarize(rows: list[dict], meta: dict[str, Any]) -> str:
    by_task_captcha = {r["task_id"] for r in rows if r.get("captcha_hard_block")}
    mcps = sorted({r["mcp_name"] for r in rows})
    model = rows[0]["model"] if rows else meta.get("model", "")
    judge = rows[0]["judge_model"] if rows else meta.get("judge_model", "")
    all_tids = sorted({r["task_id"] for r in rows})
    clean_tids = [t for t in all_tids if t not in by_task_captcha]

    lines = [
        "# Benchmark #3: BU Bench V2.1 Matched MCP Eval",
        "",
        f"- **Dataset**: Official `BU_Bench_V2.enc` (`sha256: {meta.get('dataset_sha256', '')[:12]}`, `browser-use/benchmark@{meta.get('bu_bench_commit', '')[:10]}`)",
        f"- **Calling Agent Model (Matched across all 3 MCPs)**: `{model}` (`reasoning_effort=none`, `temperature=0.0`, `max_turns={meta.get('max_turns', 30)}`)",
        f"- **Official Findings Judge**: `{judge}` (`reasoning_effort={meta.get('judge_reasoning', 'xhigh')}`)",
        f"- **Versions**: `stategraph-mcp@{meta.get('stategraph_mcp_commit', 'unknown')}` (`bin:{meta.get('stategraph_mcp_bin_sha256', 'unknown')}`), `@playwright/mcp@{meta.get('playwright_mcp_version', 'unknown')}`, `chrome-devtools-mcp@{meta.get('chrome_devtools_mcp_version', 'unknown')}`, `{meta.get('chromium_version', 'unknown')}`",
        f"- **Cost Accounting**: 100% end-to-end (`gpt-5.4-mini` cached/uncached in + out + `stategraph-mcp` Layer 2 `gemini-decision-1` at `$0.10/1M` input tokens)",
        (
            f"- **Tasks Evaluated ({len(all_tids)})**: `{', '.join(all_tids)}` "
            + (
                "(merged via `--merge-from`)"
                if meta.get("merged_from")
                else "(all 3 MCPs executed simultaneously in matched Modal batches, no `--merge-from`)"
            )
        ),
        "",
        "## Cold Pass 1 vs Published Oct 2026 BU Bench V2.1 Baselines",
        "",
        "*(Caveat: Published Oct 2026 baselines ran 100 tasks with frontier reasoning agents for 8.3–11.3 min and 42–67.5 calls/task; our matched 3-way eval caps all 3 MCPs identically at `gpt-5.4-mini` `reasoning_effort=none` / `max_turns=30` to isolate MCP efficiency.)*",
        "",
        "| Harness / MCP Server | Split | Tasks | Mean Score | Median In Tok | Mean In Tok | Mean Calls | Mean L2 Dec Calls | Mean Cost ($) | Mean Time |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for name, sc, med_tok, calls, cost, dur in PUBLISHED_OCT_2026:
        lines.append(f"| {name} | Published (`bu2-001..100`) | 100 | {sc:.1f} | {med_tok} | — | {calls} | — | {cost} | {dur} |")

    def _agg_row(label: str, split: str, sub: list[dict]) -> str:
        n = len(sub)
        if not n:
            return f"| **{label}** | {split} | 0 | — | — | — | — | — | — | — |"
        sc = 100.0 * sum(r["score"] for r in sub) / n
        med_in = statistics.median(r["input_tokens"] for r in sub)
        avg_in = sum(r["input_tokens"] for r in sub) / n
        avg_calls = sum(r["tool_calls"] for r in sub) / n
        avg_dec = sum(r.get("decision_calls", 0) for r in sub) / n
        avg_cost = sum(r["cost_usd"] for r in sub) / n
        avg_min = (sum(r["wall_s"] for r in sub) / n) / 60.0
        return (
            f"| **{label}** | {split} | {n} | {sc:.1f} | {_fmt_tok(med_in)} | {_fmt_tok(avg_in)} | "
            f"{avg_calls:.1f} | {avg_dec:.1f} | ${avg_cost:.4f} | {avg_min:.2f} min |"
        )

    for mcp in mcps:
        cold_all = [r for r in rows if r["mcp_name"] == mcp and r["pass_index"] == 0]
        lines.append(_agg_row(mcp, f"Cold Pass 1 ({len(cold_all)} tasks)", cold_all))
    if by_task_captcha and clean_tids:
        for mcp in mcps:
            cold_clean = [
                r for r in rows if r["mcp_name"] == mcp and r["pass_index"] == 0 and r["task_id"] in clean_tids
            ]
            lines.append(_agg_row(mcp, f"Cold Pass 1 (Non-CAPTCHA, n={len(cold_clean)})", cold_clean))

    lines += [
        "",
        "## Cold (Pass 1) vs Warm Repeat (Pass 2) & Combined Summary",
        "",
        "| MCP Server | Pass | Runs | Mean Score | Med In Tok | Avg In Tok | Avg Wall (s) | Avg LLM | Avg Tools | Avg Shots | Avg Dec Calls / Tok | Avg L2 Cost ($) | Avg Total Cost ($) | Avg G/D/A |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | :---: |",
    ]
    for mcp in mcps:
        for p_idx, pname in [(0, "Pass 1 (Cold)"), (1, "Pass 2 (Warm)"), (-1, "Combined")]:
            if p_idx == -1:
                sub = [r for r in rows if r["mcp_name"] == mcp and not r.get("skipped_warm")]
            else:
                sub = [r for r in rows if r["mcp_name"] == mcp and r["pass_index"] == p_idx and not r.get("skipped_warm")]
            if not sub:
                continue
            n = len(sub)
            sc = 100.0 * sum(r["score"] for r in sub) / n
            mi = statistics.median(r["input_tokens"] for r in sub)
            ai = sum(r["input_tokens"] for r in sub) / n
            aw = sum(r["wall_s"] for r in sub) / n
            al = sum(r["llm_calls"] for r in sub) / n
            at = sum(r["tool_calls"] for r in sub) / n
            ash = sum(r.get("screenshots_captured", 0) for r in sub) / n
            adc = sum(r.get("decision_calls", 0) for r in sub) / n
            adt = sum(r.get("decision_input_tokens", 0) for r in sub) / n
            al2 = sum(r.get("decision_cost_usd", 0.0) for r in sub) / n
            ac = sum(r["cost_usd"] for r in sub) / n
            g = sum(r["graph_steps"] for r in sub) / n
            d = sum(r["decision_steps"] for r in sub) / n
            a = sum(r["agent_steps"] for r in sub) / n
            lines.append(
                f"| **{mcp}** | {pname} | {n} | {sc:.1f} | {mi:,.0f} | {ai:,.0f} | {aw:.1f}s | {al:.1f} | {at:.1f} | {ash:.1f} | "
                f"{adc:.1f} / {adt:,.0f} | ${al2:.5f} | ${ac:.4f} | {g:.1f}/{d:.1f}/{a:.1f} |"
            )

    def _ratio_block(title: str, pass_idx: int) -> list[str]:
        sg_map = {
            r["task_id"]: r
            for r in rows
            if r["mcp_name"] == "stategraph-mcp" and r["pass_index"] == pass_idx and not r.get("skipped_warm")
        }
        if not sg_map:
            return []
        out = ["", f"### {title}", ""]
        for other in ("playwright-mcp", "chrome-devtools-mcp"):
            ot_map = {
                r["task_id"]: r
                for r in rows
                if r["mcp_name"] == other and r["pass_index"] == pass_idx and not r.get("skipped_warm")
            }
            shared = sorted(sg_map.keys() & ot_map.keys())
            if not shared:
                continue
            sg = [sg_map[k] for k in shared]
            sg_sc = 100.0 * sum(r["score"] for r in sg) / len(sg)
            sg_w = sum(r["wall_s"] for r in sg) / len(sg)
            sg_l = sum(r["llm_calls"] for r in sg) / len(sg)
            sg_t = sum(r["input_tokens"] for r in sg) / len(sg)
            sg_tt = sum(r["input_tokens"] + r.get("decision_input_tokens", 0) for r in sg) / len(sg)
            sg_c = sum(r["cost_usd"] for r in sg) / len(sg)
            ot = [ot_map[k] for k in shared]
            o_sc = 100.0 * sum(r["score"] for r in ot) / len(ot)
            o_w = sum(r["wall_s"] for r in ot) / len(ot)
            o_l = sum(r["llm_calls"] for r in ot) / len(ot)
            o_t = sum(r["input_tokens"] for r in ot) / len(ot)
            o_c = sum(r["cost_usd"] for r in ot) / len(ot)

            p_sc = _paired_perm_p([100.0 * (sg_map[k]["score"] - ot_map[k]["score"]) for k in shared])
            p_t = _paired_perm_p([float(sg_map[k]["input_tokens"] - ot_map[k]["input_tokens"]) for k in shared])
            p_tt = _paired_perm_p(
                [
                    float(
                        (sg_map[k]["input_tokens"] + sg_map[k].get("decision_input_tokens", 0))
                        - ot_map[k]["input_tokens"]
                    )
                    for k in shared
                ]
            )
            p_w = _paired_perm_p([sg_map[k]["wall_s"] - ot_map[k]["wall_s"] for k in shared])
            p_c = _paired_perm_p([sg_map[k]["cost_usd"] - ot_map[k]["cost_usd"] for k in shared])

            def _fp(p: float | None) -> str:
                return f"p={p:.4f}" if p is not None else "n/a"

            cost_cmp = (
                f"**{o_c / max(sg_c, 1e-6):.2f}x lower total cost**"
                if sg_c <= o_c
                else f"**{sg_c / max(o_c, 1e-6):.2f}x higher total cost**"
            )
            wall_cmp = (
                f"**{o_w / max(sg_w, 0.01):.2f}x faster**"
                if sg_w <= o_w
                else f"**{sg_w / max(o_w, 0.01):.2f}x slower**"
            )
            tok_cmp = (
                f"**{o_t / max(sg_t, 1.0):.2f}x fewer calling in tok**"
                if sg_t <= o_t
                else f"**{sg_t / max(o_t, 1.0):.2f}x more calling in tok**"
            )
            ttok_cmp = (
                f"**{o_t / max(sg_tt, 1.0):.2f}x fewer total L2+L3 in tok**"
                if sg_tt <= o_t
                else f"**{sg_tt / max(o_t, 1.0):.2f}x more total L2+L3 in tok**"
            )
            llm_cmp = (
                f"**{o_l / max(sg_l, 0.01):.2f}x fewer LLM calls**"
                if sg_l <= o_l
                else f"**{sg_l / max(o_l, 0.01):.2f}x more LLM calls**"
            )
            out.append(
                f"- **vs `{other}`**: {sg_sc - o_sc:+.1f} pts score ({sg_sc:.1f} vs {o_sc:.1f}, {_fp(p_sc)}) | "
                f"{wall_cmp} ({sg_w:.1f}s vs {o_w:.1f}s, {_fp(p_w)}) | "
                f"{llm_cmp} ({sg_l:.1f} vs {o_l:.1f}) | "
                f"{tok_cmp} ({sg_t:,.0f} vs {o_t:,.0f}, {_fp(p_t)}) | "
                f"{ttok_cmp} ({sg_tt:,.0f} vs {o_t:,.0f}, {_fp(p_tt)}) | "
                f"{cost_cmp} (${sg_c:.4f} vs ${o_c:.4f}, {_fp(p_c)})"
            )
        return out

    lines += _ratio_block("Headline Ratios & Exact Paired Permutation p-values: Pass 1 (Cold)", 0)
    lines += _ratio_block("Headline Ratios & Exact Paired Permutation p-values: Pass 2 (Warm Repeat)", 1)

    in_p, cached_p, out_p = PRICE_PER_M.get(model, (0.75, 0.075, 4.50))
    lines += [
        "",
        "### Combined Cost Decomposition (All Runs)",
        "",
        "| MCP Server | Runs | Cache Hit % | Uncached In ($) | Cached In ($) | Output ($) | L2 Decision ($) | Total ($) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for mcp in mcps:
        sub = [r for r in rows if r["mcp_name"] == mcp and not r.get("skipped_warm")]
        if not sub:
            continue
        tot_in = sum(r["input_tokens"] for r in sub)
        tot_c = sum(r.get("cached_tokens", 0) for r in sub)
        tot_unc = max(0, tot_in - tot_c)
        tot_out = sum(r["output_tokens"] for r in sub)
        u_usd = tot_unc * in_p / 1_000_000
        c_usd = tot_c * cached_p / 1_000_000
        o_usd = tot_out * out_p / 1_000_000
        l2_usd = sum(r.get("decision_cost_usd", 0.0) for r in sub)
        t_usd = sum(r["cost_usd"] for r in sub)
        lines.append(
            f"| **{mcp}** | {len(sub)} | {100.0 * tot_c / max(1, tot_in):.1f}% | ${u_usd:.4f} | ${c_usd:.4f} | ${o_usd:.4f} | ${l2_usd:.4f} | ${t_usd:.4f} |"
        )

    lines += [
        "",
        "## Per-Task Breakdown",
        "",
        "| Task | Title | MCP | Pass | Score | Wall (s) | LLM | Tools | Shots | In Tok | Dec Calls/Tok | Cost ($) | G/D/A | CAPTCHA | Note / Error |",
        "| :--- | :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | :---: | :---: | :--- |",
    ]
    for r in sorted(rows, key=lambda x: (x["task_id"], x["pass_index"], x["mcp_name"])):
        note = r.get("error") or r.get("flag_notes") or r.get("captcha_note") or ""
        if r.get("skipped_warm"):
            lines.append(
                f"| {r['task_id']} | {r['task_title'][:30]} | {r['mcp_name']} | Warm | SKIP | — | — | — | — | — | — | — | — | YES | {note[:50]} |"
            )
            continue
        cap = "HARD" if r.get("captcha_hard_block") else ("yes" if r.get("captcha_detected") else "no")
        lines.append(
            f"| {r['task_id']} | {r['task_title'][:30]} | {r['mcp_name']} | {'Cold' if r['pass_index']==0 else 'Warm'} | "
            f"{r['score']*100:.1f} | {r['wall_s']:.1f} | {r['llm_calls']} | {r['tool_calls']} | {r.get('screenshots_captured',0)} | "
            f"{r['input_tokens']:,} | {r.get('decision_calls',0)}/{r.get('decision_input_tokens',0):,} | "
            f"${r['cost_usd']:.4f} | {r['graph_steps']}/{r['decision_steps']}/{r['agent_steps']} | "
            f"{cap} | {note[:50]} |"
        )

    lines += [
        "",
        "## Skipped CAPTCHA / Anti-Bot Gated Tasks Across `bu2-001..037` (Never Bypassed)",
        "",
        "Pre-flight Modal headless Chromium reachability probes (plus full smoke verification on `bu2-001`, `0.0/100` across all 3 MCPs) documented every skipped task in `bu2-001..037`:",
        "",
        "### Skipped from `bu2-001..015` (7 tasks)",
        "",
    ]
    for tid, reason in SKIPPED_CAPTCHA_FROM_001_015.items():
        lines.append(f"- `{tid}`: {reason}")
    lines += ["", "### Skipped from `bu2-016..036` (15 tasks)", ""]
    for tid, reason in SKIPPED_TASKS_016_036.items():
        lines.append(f"- `{tid}`: {reason}")

    sg_by_task: dict[str, dict[str, Any]] = {}
    for r in sorted(rows, key=lambda x: x["pass_index"]):
        if r["mcp_name"] == "stategraph-mcp" and r.get("db_audit", {}).get("exists"):
            sg_by_task[r["task_id"]] = r["db_audit"]
    sg_audits = list(sg_by_task.values())
    if sg_audits:
        total_pii = sum(int(a.get("pii_hits", 0)) for a in sg_audits)
        total_slugs = sum(int(a.get("slug_leaks", 0)) for a in sg_audits)
        total_opts = sum(int(a.get("opt_leaks", 0)) for a in sg_audits)
        total_states = sum(int(a.get("states", 0)) for a in sg_audits)
        total_tr = sum(int(a.get("transitions", 0)) for a in sg_audits)
        total_goals = sum(int(a.get("goals", 0)) for a in sg_audits)
        lines += [
            "",
            "## StateGraph SQLite PII Audit",
            "",
            f"- Audited {len(sg_audits)} task DBs: `{total_states}` states, `{total_tr}` transitions, `{total_goals}` goals, **`{total_pii}` PII hits**, **`{total_slugs}` URL path slug leaks**, **`{total_opts}` plaintext `|opt:` leaks**.",
        ]

    return "\n".join(lines) + "\n"


def _resolve_merge_path(raw: str) -> Path:
    p = Path(raw)
    if p.exists():
        return p
    alt = Path(__file__).resolve().parent / raw
    if alt.exists():
        return alt
    raise FileNotFoundError(f"--merge-from file not found: {raw}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="Run smoke test (bu2-009 across all 3 MCPs)")
    parser.add_argument("--task-ids", nargs="+", default=None)
    parser.add_argument("--mcps", nargs="+", default=["stategraph-mcp", "playwright-mcp", "chrome-devtools-mcp"])
    parser.add_argument("--model", default="gpt-5.4-mini")
    parser.add_argument("--judge-model", default="gpt-5.6-luna")
    parser.add_argument("--judge-reasoning", default="xhigh")
    parser.add_argument("--max-turns", type=int, default=30)
    parser.add_argument("--task-timeout", type=int, default=360)
    parser.add_argument("--no-warm", action="store_true")
    parser.add_argument("--max-parallel", type=int, default=15)
    parser.add_argument("--merge-from", default="", help="Existing results JSON to preserve non-refreshed MCPs from")
    parser.add_argument("--out-name", default="")
    args = parser.parse_args()

    task_ids = args.task_ids or (SMOKE_TASK_IDS if args.smoke else DEFAULT_TASK_IDS)
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    openai_key = os.environ.get("OPENAI_API_KEY", "")
    if not gemini_key:
        raise SystemExit("GEMINI_API_KEY is required")
    if not openai_key:
        raise SystemExit("OPENAI_API_KEY is required")

    kept_rows: list[dict[str, Any]] = []
    prior_meta: dict[str, Any] = {}
    if args.merge_from:
        mpath = _resolve_merge_path(args.merge_from)
        prior = json.loads(mpath.read_text())
        prior_meta = prior.get("meta") or {}
        refresh_mcps = set(args.mcps)
        kept_rows = [r for r in (prior.get("rows") or []) if r.get("mcp_name") not in refresh_mcps]
        print(
            f"Loaded {len(kept_rows)} preserved rows from {mpath} (replacing MCPs: {sorted(refresh_mcps)})",
            flush=True,
        )

    work_items = [(mcp, tid) for tid in task_ids for mcp in args.mcps]
    print(
        f"Launching {len(work_items)} BU Bench V2.1 workers ({len(task_ids)} tasks x {len(args.mcps)} MCPs, "
        f"model={args.model}, judge={args.judge_model}/{args.judge_reasoning}, warm={not args.no_warm}) on Modal...",
        flush=True,
    )

    sg_repo = ROOT.parent / "stategraph-mcp"
    try:
        sg_commit = subprocess.check_output(
            ["git", "-C", str(sg_repo), "rev-parse", "--short", "HEAD"], text=True, timeout=5
        ).strip()
    except Exception:
        sg_commit = "unknown"
    new_rows: list[dict[str, Any]] = []
    meta: dict[str, Any] = {
        **prior_meta,
        "stategraph_mcp_commit": sg_commit,
        "merged_from": bool(args.merge_from),
        "model": args.model,
        "judge_model": args.judge_model,
        "judge_reasoning": args.judge_reasoning,
        "max_turns": args.max_turns,
        "task_timeout_s": args.task_timeout,
        "task_ids": task_ids,
        "mcps": sorted({*(prior_meta.get("mcps") or []), *args.mcps}),
        "skipped_captcha_from_001_015": SKIPPED_CAPTCHA_FROM_001_015,
        "skipped_tasks_016_036": SKIPPED_TASKS_016_036,
    }

    with modal.enable_output():
        with app.run():
            for start in range(0, len(work_items), args.max_parallel):
                batch = work_items[start : start + args.max_parallel]
                handles = []
                for mcp_name, tid in batch:
                    h = run_task_worker.spawn(
                        mcp_name,
                        tid,
                        args.model,
                        args.judge_model,
                        args.judge_reasoning,
                        args.max_turns,
                        args.task_timeout,
                        not args.no_warm,
                        gemini_key,
                        openai_key,
                    )
                    handles.append((mcp_name, tid, h))
                for mcp_name, tid, h in handles:
                    try:
                        out = h.get()
                        meta.update(out.get("meta") or {})
                        new_rows.extend(out.get("rows") or [])
                    except Exception as e:
                        print(f"[ERROR] worker {mcp_name}/{tid} crashed: {e}", flush=True)
                        new_rows.append(
                            RunResult(
                                mcp_name=mcp_name,
                                model=args.model,
                                judge_model=args.judge_model,
                                task_id=tid,
                                pass_index=0,
                                infra_error=True,
                                error=f"worker_crash: {e}",
                            ).to_dict()
                        )

    all_rows = kept_rows + new_rows
    out_dir = Path(__file__).resolve().parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = args.out_name or ("smoke_v2" if args.smoke else "bubench_15tasks")
    payload = {"meta": meta, "rows": all_rows}
    (out_dir / f"{tag}.json").write_text(json.dumps(payload, indent=2))
    md = summarize(all_rows, meta)
    (out_dir / f"{tag}.md").write_text(md)
    print("\n" + md, flush=True)


if __name__ == "__main__":
    main()
