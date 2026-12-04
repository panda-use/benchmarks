import argparse
import asyncio
import base64
import io
import json
import os
import random
import sqlite3
import sys
import time
import types as _pytypes
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, "/opt/osworld")
for _opt_mod in ("easyocr", "borb", "borb.pdf"):
    if _opt_mod not in sys.modules:
        _m = _pytypes.ModuleType(_opt_mod)
        if _opt_mod == "borb.pdf":
            _m.Document = object
            _m.PDF = object
        sys.modules[_opt_mod] = _m

import requests as req_lib
from PIL import Image
from desktop_env.controllers.python import PythonController
from desktop_env.controllers.setup import SetupController
from desktop_env.desktop_env import DesktopEnv
from mm_agents.accessibility_tree_wrap.heuristic_retrieve import filter_nodes

PRICE_PER_M = {
    "gpt-5.4-mini": (0.75, 0.075, 4.50),
    "gpt-5.4": (2.50, 0.25, 15.00),
    "gpt-5.4-nano": (0.20, 0.02, 1.25),
    "gemini-3.8-flash": (1.50, 0.15, 7.50),
    "gemini-3.7-flash": (1.50, 0.15, 7.50),
    "gemini-3.6-flash": (1.50, 0.15, 7.50),
    "gemini-3.5-flash": (1.50, 0.15, 9.00),
    "gemini-2.5-flash": (0.30, 0.03, 2.50),
    "claude-opus-5-5": (4.00, 0.20, 20.00),
    "claude-fable-5-2": (4.00, 0.20, 20.00),
    "claude-sonnet-5-5": (3.00, 0.30, 15.00),
}

CLAUDE_CUA_SYSTEM_PROMPT = """You are an expert Ubuntu desktop computer-use agent controlling an Ubuntu desktop environment via Anthropic's computer toolset.
Complete the user's task accurately and efficiently.
Start by taking a screenshot to inspect the current desktop state.
Coordinates in your tool calls map directly to pixel positions in the screenshots returned to you.
You may batch safe deterministic actions together in a single turn.
Always verify visually on a screenshot that your requested change actually took effect (and save files with ctrl+s when editing documents, spreadsheets, or code).
Once verified complete, stop calling tools and concisely summarize what you did.
"""

XKEY_MAP = {
    "return": "enter", "kp_enter": "enter", "enter": "enter",
    "backspace": "backspace", "escape": "esc", "esc": "esc", "tab": "tab", "iso_left_tab": "tab",
    "space": "space", "delete": "delete", "insert": "insert", "home": "home", "end": "end",
    "page_up": "pageup", "prior": "pageup", "pageup": "pageup",
    "page_down": "pagedown", "next": "pagedown", "pagedown": "pagedown",
    "up": "up", "down": "down", "left": "left", "right": "right",
    "control_l": "ctrl", "control_r": "ctrl", "control": "ctrl", "ctrl": "ctrl",
    "alt_l": "alt", "alt_r": "alt", "alt": "alt", "option": "alt",
    "shift_l": "shift", "shift_r": "shift", "shift": "shift",
    "super_l": "win", "super_r": "win", "super": "win", "meta_l": "win", "meta_r": "win", "meta": "win", "cmd": "win", "command": "win",
    "minus": "-", "plus": "+", "equal": "=", "slash": "/", "backslash": "\\",
    "period": ".", "comma": ",", "colon": ":", "semicolon": ";", "underscore": "_",
    "bracketleft": "[", "bracketright": "]", "braceleft": "{", "braceright": "}",
    "parenleft": "(", "parenright": ")", "quotedbl": "\"", "apostrophe": "'", "grave": "`",
}

SG_SYSTEM_PROMPT = """You are an expert Ubuntu desktop computer-use agent operating via stategraph-mcp.
Your job is to complete the user's task accurately and efficiently inside the Ubuntu 1920x1080 desktop environment.

Rules:
1. Start by calling `run(app=<domain>, goal=<short_snake_case_goal>, params={...}, screenshot=true)` to inspect the desktop and replay any known path. If the task requires typing concrete strings/values (search terms, replacement text, formulas, numbers), put them in `params` so the state graph can replay them cleanly without storing literals.
2. When `run` or `act` returns `status="need_decision"` or `status="acted"`, examine the attached desktop screenshot (and keypoints header/elements if present).
3. Act using normalized coordinates `x` and `y` in `0.0..1.0` (top-left is `0,0`, bottom-right is `1,1`) or `index=N` when listed. Supported actions: `click`, `double_click`, `right_click`, `type`, `hotkey`, `scroll`, `drag`, `open`.
   - Use `hotkey` for keyboard shortcuts like `"ctrl+s"`, `"ctrl+h"`, `"ctrl+a"`, `"enter"`, `"esc"`, `"alt+f4"`.
   - `type` clicks the target (if given) and types text WITHOUT clearing existing text first; send `hotkey="ctrl+a"` first to overwrite existing text.
   - Batch safe deterministic sequences in `steps=[...]` (omit top-level `action` when passing `steps`).
4. Always verify visually on the screenshot that the requested change took effect (and save files with `ctrl+s` when editing documents/spreadsheets/code!).
5. If `run` or `act` returns `status="done"`, the state graph ALREADY replayed the learned path and closed the session — do NOT call `act` or `mark_goal` again unless the screenshot shows the task is incomplete; simply finish and summarize.
6. Otherwise, once verified complete, call `mark_goal(session_id=..., ok=true)` and reply concisely with what you did. Do NOT call any more tools after `mark_goal`.
"""

RAW_SYSTEM_PROMPT = """You are an expert Ubuntu desktop computer-use agent controlling a 1920x1080 Ubuntu desktop.
Your job is to complete the user's task accurately using the `desktop_observe` and `desktop_act` tools.

Rules:
1. Start by calling `desktop_observe()` to get the current desktop screenshot and accessibility elements.
2. Use `desktop_act` with normalized coordinates `x, y` in `0.0..1.0` (top-left is `0,0`, bottom-right is `1,1`) or keyboard shortcuts (`hotkey`: e.g. `"ctrl+s"`, `"ctrl+h"`, `"enter"`, `"esc"`).
3. Always verify visually on the screenshot that the requested change actually took effect (and save files with `ctrl+s` when editing documents/spreadsheets/code!).
4. When finished and verified, stop calling tools and summarize what you did.
"""

RAW_TOOLS_OAI = [
    {
        "type": "function",
        "function": {
            "name": "desktop_observe",
            "description": "Capture the current desktop screenshot and accessibility tree.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "desktop_act",
            "description": "Perform a desktop GUI action and return the updated screenshot and accessibility tree.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["click", "double_click", "right_click", "type", "hotkey", "scroll", "drag", "wait"],
                    },
                    "x": {"type": "number", "description": "Normalized x coordinate in 0..1"},
                    "y": {"type": "number", "description": "Normalized y coordinate in 0..1"},
                    "to_x": {"type": "number", "description": "Normalized drag target x in 0..1"},
                    "to_y": {"type": "number", "description": "Normalized drag target y in 0..1"},
                    "text": {"type": "string", "description": "Text to type or hotkey combo (e.g. 'ctrl+s', 'enter')"},
                    "delta_y": {"type": "integer", "description": "Scroll amount (positive scrolls down, negative scrolls up)"},
                },
                "required": ["action"],
            },
        },
    },
]


@dataclass
class TaskResult:
    agent: str
    phase: str
    model: str
    domain: str
    task_id: str
    instruction: str = ""
    score: float = 0.0
    passed: bool = False
    vm_boot_s: float = 0.0
    setup_s: float = 0.0
    agent_s: float = 0.0
    eval_s: float = 0.0
    wall_s: float = 0.0
    llm_calls: int = 0
    tool_calls: int = 0
    input_tokens: int = 0
    cached_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int = 0
    thoughts_tokens: int = 0
    decision_calls: int = 0
    decision_input_tokens: int = 0
    agent_cost_usd: float = 0.0
    decision_cost_usd: float = 0.0
    cost_usd: float = 0.0
    cost_cached_usd: float = 0.0
    graph_steps: int = 0
    decision_steps: int = 0
    agent_steps: int = 0
    pii_hits: int = 0
    trace: list[str] = field(default_factory=list)
    final_answer: str = ""
    error: str = ""
    graph_db_b64: str = ""


def _downscale_jpeg_b64(png_bytes: bytes, max_w: int = 1280) -> str:
    img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    if img.width > max_w:
        h = int(img.height * max_w / img.width)
        img = img.resize((max_w, h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _crop_zoom_jpeg_b64(png_bytes: bytes, region: list[Any], img_w: int, img_h: int) -> str:
    img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    sx, sy = img.width / max(1, img_w), img.height / max(1, img_h)
    x0 = max(0, min(img.width - 1, int(round(float(region[0]) * sx))))
    y0 = max(0, min(img.height - 1, int(round(float(region[1]) * sy))))
    x1 = max(x0 + 1, min(img.width, int(round(float(region[2]) * sx))))
    y1 = max(y0 + 1, min(img.height, int(round(float(region[3]) * sy))))
    crop = img.crop((x0, y0, x1, y1))
    buf = io.BytesIO()
    crop.save(buf, format="JPEG", quality=88)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _map_xkeys(spec: str) -> list[str]:
    out = []
    for raw in (spec or "").split("+"):
        k = raw.strip()
        if not k:
            continue
        low = k.lower()
        out.append(XKEY_MAP.get(low, low if len(k) == 1 else low))
    return out


async def _anthropic_call(
    client: Any,
    api_key: str,
    model: str,
    system_prompt: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
) -> dict[str, Any]:
    req_msgs = []
    for i, m in enumerate(messages):
        content = m["content"]
        if i == len(messages) - 1 and m["role"] == "user":
            if isinstance(content, str):
                content = [{"type": "text", "text": content, "cache_control": {"type": "ephemeral"}}]
            elif isinstance(content, list) and content:
                content = [dict(b) for b in content]
                content[-1]["cache_control"] = {"type": "ephemeral"}
        req_msgs.append({"role": m["role"], "content": content})
    payload = {
        "model": model,
        "max_tokens": 4096,
        "thinking": {"type": "adaptive"},
        "output_config": {"effort": "medium"},
        "system": [{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}],
        "tools": tools,
        "messages": req_msgs,
    }
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    for attempt in range(6):
        try:
            r = await client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
            if r.status_code in (429, 500, 502, 503, 529) and attempt < 5:
                await asyncio.sleep(min(30.0, 2.0 ** (attempt + 1)) + random.uniform(0.2, 1.0))
                continue
            if r.status_code >= 400:
                raise RuntimeError(f"Anthropic HTTP {r.status_code}: {r.text[:600]}")
            return r.json()
        except Exception as e:
            msg = str(e).lower()
            if not any(k in msg for k in ("429", "500", "502", "503", "529", "timeout", "overloaded")) or attempt == 5:
                raise
            await asyncio.sleep(min(30.0, 2.0 ** (attempt + 1)) + random.uniform(0.2, 1.0))
    raise RuntimeError("Anthropic call exhausted retries")


def _acc_anthropic_usage(res: TaskResult, usage: dict[str, Any] | None):
    if not usage:
        return
    in_tok = int(usage.get("input_tokens", 0) or 0)
    cw_tok = int(usage.get("cache_creation_input_tokens", 0) or 0)
    cr_tok = int(usage.get("cache_read_input_tokens", 0) or 0)
    res.input_tokens += in_tok + cw_tok + cr_tok
    res.cache_write_tokens += cw_tok
    res.cached_tokens += cr_tok
    res.output_tokens += int(usage.get("output_tokens", 0) or 0)
    otd = usage.get("output_tokens_details") or {}
    res.thoughts_tokens += int(otd.get("thinking_tokens", 0) or 0)


def _clean_schema(schema: Any) -> Any:
    if isinstance(schema, list):
        return [_clean_schema(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    drop = {"$schema", "additionalProperties", "default", "title", "examples", "exclusiveMinimum", "exclusiveMaximum"}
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


async def _oai_call(oai, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]], reasoning: str = "none"):
    for attempt in range(6):
        try:
            kwargs: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "tools": tools,
                "max_completion_tokens": 4096,
            }
            if model.startswith("gpt-5"):
                kwargs["reasoning_effort"] = reasoning
                if reasoning == "none":
                    kwargs["temperature"] = 0.0
            else:
                kwargs["temperature"] = 0.0
            return await oai.chat.completions.create(**kwargs)
        except Exception as e:
            msg = str(e).lower()
            if not any(k in msg for k in ("429", "rate_limit", "503", "500", "502", "timeout")) or attempt == 5:
                raise
            await asyncio.sleep(min(30.0, 2.0 ** (attempt + 1)) + random.uniform(0.2, 1.0))


async def _genai_call(gclient, model: str, contents: list[Any], gconfig: Any):
    from google.genai import types

    img_turns = [
        i
        for i, c in enumerate(contents)
        if getattr(c, "role", "") == "user"
        and any(getattr(p, "inline_data", None) is not None for p in (getattr(c, "parts", None) or []))
    ]
    for old_i in img_turns[:-3]:
        new_parts = []
        for p in contents[old_i].parts:
            if getattr(p, "inline_data", None) is not None:
                new_parts.append(types.Part.from_text(text="[earlier desktop screenshot omitted]"))
            else:
                new_parts.append(p)
        contents[old_i] = types.Content(role="user", parts=new_parts)
    for attempt in range(6):
        try:
            return await asyncio.to_thread(gclient.models.generate_content, model=model, contents=contents, config=gconfig)
        except Exception as e:
            msg = str(e)
            if not any(k in msg for k in ("429", "RESOURCE_EXHAUSTED", "503", "500", "DEADLINE")) or attempt == 5:
                raise
            await asyncio.sleep(min(30.0, 2.0 ** (attempt + 1)) + random.uniform(0.2, 1.0))


def _acc_oai_usage(res: TaskResult, usage: Any):
    if not usage:
        return
    res.input_tokens += int(getattr(usage, "prompt_tokens", 0) or 0)
    res.output_tokens += int(getattr(usage, "completion_tokens", 0) or 0)
    ptd = getattr(usage, "prompt_tokens_details", None)
    if ptd:
        res.cached_tokens += int(getattr(ptd, "cached_tokens", 0) or 0)
    ctd = getattr(usage, "completion_tokens_details", None)
    if ctd:
        res.thoughts_tokens += int(getattr(ctd, "reasoning_tokens", 0) or 0)


def _acc_genai_usage(res: TaskResult, um: Any):
    if not um:
        return
    res.input_tokens += int(getattr(um, "prompt_token_count", 0) or 0)
    res.output_tokens += int(getattr(um, "candidates_token_count", 0) or 0)
    res.thoughts_tokens += int(getattr(um, "thoughts_token_count", 0) or 0)
    res.cached_tokens += int(getattr(um, "cached_content_token_count", 0) or 0)


def _acc_sg_stats(sg_sessions: dict, res: TaskResult, name: str, cargs: dict, joined: str, turn: int):
    try:
        parsed = json.loads(joined)
        if isinstance(parsed, dict) and name in ("run", "act", "mark_goal"):
            sid = str(parsed.get("session_id") or cargs.get("session_id") or f"s-{turn}")
            prev = sg_sessions.get(sid, (0, 0, 0, 0, 0))
            sg_sessions[sid] = (
                max(prev[0], int(parsed.get("graph_steps", 0))),
                max(prev[1], int(parsed.get("decision_steps", 0))),
                max(prev[2], int(parsed.get("agent_steps", 0))),
                max(prev[3], int(parsed.get("decision_calls", 0))),
                max(prev[4], int(parsed.get("decision_input_tokens", 0))),
            )
            res.graph_steps = sum(v[0] for v in sg_sessions.values())
            res.decision_steps = sum(v[1] for v in sg_sessions.values())
            res.agent_steps = sum(v[2] for v in sg_sessions.values())
            res.decision_calls = sum(v[3] for v in sg_sessions.values())
            res.decision_input_tokens = sum(v[4] for v in sg_sessions.values())
    except Exception:
        pass


class _LocalDesktopEnv(DesktopEnv):
    @property
    def vm_platform(self):
        return "Linux"

    @property
    def vm_machine(self):
        return "x86_64"

    def __init__(self, sw: int = 1920, sh: int = 1080, task_id: str = ""):
        self.region = None
        self.provider_name = "docker"
        self.enable_proxy = False
        self.current_use_proxy = False
        self.os_type = "Ubuntu"
        self.client_password = "password"
        self.screen_width = sw
        self.screen_height = sh
        self.vm_ip = "127.0.0.1"
        self.server_port = 5000
        self.chromium_port = 9222
        self.vnc_port = 6901
        self.vlc_port = 8080
        self.cache_dir_base = "/tmp/osworld_cache"
        self.cache_dir = os.path.join(self.cache_dir_base, task_id) if task_id else self.cache_dir_base
        os.makedirs(self.cache_dir, exist_ok=True)
        self.headless = True
        self.require_a11y_tree = True
        self.require_terminal = False
        self.action_space = "pyautogui"
        self.is_environment_used = False
        self._traj_no = 0
        self._step_no = 0
        self.action_history = []
        self.controller = PythonController(vm_ip=self.vm_ip, server_port=self.server_port)
        self.setup_controller = SetupController(
            vm_ip=self.vm_ip,
            server_port=self.server_port,
            chromium_port=self.chromium_port,
            vlc_port=self.vlc_port,
            cache_dir=self.cache_dir,
            client_password=self.client_password,
            screen_width=self.screen_width,
            screen_height=self.screen_height,
            os_type=self.os_type,
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--agent", required=True, choices=["stategraph-mcp", "baseline", "claude-computer-use"])
    parser.add_argument("--phase", default="cold")
    parser.add_argument("--model", default="gpt-5.4-mini")
    parser.add_argument("--max-turns", type=int, default=20)
    args = parser.parse_args()

    openai_api_key = os.environ.get("OPENAI_API_KEY", "")
    gemini_api_key = os.environ.get("GEMINI_API_KEY", "")
    anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    graph_db_b64 = os.environ.get("GRAPH_DB_B64", "")

    task_path = Path(f"/opt/osworld/evaluation_examples/examples/{args.domain}/{args.task_id}.json")
    task_config = json.loads(task_path.read_text())
    res = TaskResult(
        agent=args.agent,
        phase=args.phase,
        model=args.model,
        domain=args.domain,
        task_id=args.task_id,
        instruction=task_config.get("instruction", ""),
    )

    t_total = time.perf_counter()
    base_url = "http://127.0.0.1:5000"

    try:
        t_boot = time.perf_counter()
        deadline = time.time() + 120
        ready = False
        while time.time() < deadline:
            try:
                r = req_lib.get(f"{base_url}/screenshot", timeout=5)
                if r.status_code == 200 and len(r.content) > 1000:
                    ready = True
                    break
            except Exception:
                pass
            time.sleep(1.5)
        if not ready:
            raise RuntimeError("osworld-server on 127.0.0.1:5000 timed out waiting for /screenshot")
        res.vm_boot_s = round(time.perf_counter() - t_boot, 2)

        sw, sh = 1920, 1080
        try:
            sz = req_lib.post(f"{base_url}/screen_size", timeout=5).json()
            if sz.get("width") and sz.get("height"):
                sw, sh = int(sz["width"]), int(sz["height"])
        except Exception:
            pass

        env = _LocalDesktopEnv(sw, sh, task_config["id"])
        env._set_task_info(task_config)

        t_setup = time.perf_counter()
        if env.setup_controller.setup(task_config.get("config", []), False) is False:
            raise RuntimeError("OSWorld task setup_controller.setup returned False")
        time.sleep(3)
        res.setup_s = round(time.perf_counter() - t_setup, 2)

        t_agent = time.perf_counter()
        db_path = "/tmp/sg.db"
        if graph_db_b64:
            Path(db_path).write_bytes(base64.b64decode(graph_db_b64))
        elif os.path.exists(db_path):
            os.remove(db_path)

        use_openai = args.model.startswith("gpt-") or args.model.startswith("o3") or args.model.startswith("o4")
        use_anthropic = args.model.startswith("claude-")

        async def _run_stategraph():
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client

            sg_env = dict(os.environ)
            sg_env["STATEGRAPH_OSWORLD_URL"] = base_url
            sg_env["STATEGRAPH_DB"] = db_path
            sg_env["GEMINI_API_KEY"] = gemini_api_key
            params = StdioServerParameters(command="/usr/local/bin/stategraph-mcp", args=[], env=sg_env)
            sg_sessions: dict[str, tuple[int, int, int, int, int]] = {}

            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tool_list = (await session.list_tools()).tools
                    goal_name = f"osworld_{args.domain}_{args.task_id[:8]}"
                    user_prompt = (
                        f"Domain: {args.domain}\n"
                        f"Suggested goal name for run/mark_goal: {goal_name}\n"
                        f"Task instruction:\n{res.instruction}\n\n"
                        f"Complete this task on the Ubuntu desktop now."
                    )

                    if use_openai:
                        from openai import AsyncOpenAI

                        oai = AsyncOpenAI(api_key=openai_api_key, timeout=180.0, max_retries=2)
                        oai_tools = []
                        for t in tool_list:
                            raw_schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {"type": "object", "properties": {}}
                            oai_tools.append({
                                "type": "function",
                                "function": {
                                    "name": t.name,
                                    "description": (t.description or "")[:500],
                                    "parameters": _clean_schema(raw_schema),
                                },
                            })
                        messages: list[dict[str, Any]] = [
                            {"role": "system", "content": SG_SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ]
                        for turn in range(args.max_turns):
                            img_idxs = [i for i, m in enumerate(messages) if m.get("role") == "user" and isinstance(m.get("content"), list)]
                            for old_i in img_idxs[:-3]:
                                messages[old_i] = {"role": "user", "content": "[earlier desktop screenshot omitted]"}
                            resp = await _oai_call(oai, args.model, messages, oai_tools)
                            res.llm_calls += 1
                            _acc_oai_usage(res, resp.usage)
                            msg_obj = resp.choices[0].message
                            tcalls = msg_obj.tool_calls or []
                            if not tcalls:
                                res.final_answer = (msg_obj.content or "").strip()
                                break
                            messages.append({
                                "role": "assistant",
                                "content": msg_obj.content or "",
                                "tool_calls": [
                                    {
                                        "id": tc.id,
                                        "type": "function",
                                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                                    }
                                    for tc in tcalls
                                ],
                            })
                            latest_img_b64 = None
                            for tc in tcalls:
                                res.tool_calls += 1
                                try:
                                    cargs = json.loads(tc.function.arguments or "{}")
                                except Exception:
                                    cargs = {}
                                if tc.function.name in ("run", "act", "observe"):
                                    cargs["screenshot"] = True
                                res.trace.append(f"t{turn}:{tc.function.name}({json.dumps(cargs)[:140]})")
                                try:
                                    tr = await asyncio.wait_for(session.call_tool(tc.function.name, cargs), timeout=90)
                                    texts = [it.text for it in tr.content if getattr(it, "type", "") == "text"]
                                    joined = "\n".join(texts)
                                    for it in tr.content:
                                        if getattr(it, "type", "") == "image" and getattr(it, "data", None):
                                            raw_png = base64.b64decode(it.data) if isinstance(it.data, str) else bytes(it.data)
                                            latest_img_b64 = _downscale_jpeg_b64(raw_png)
                                    _acc_sg_stats(sg_sessions, res, tc.function.name, cargs, joined, turn)
                                except Exception as e:
                                    joined = f"ERROR: {e}"
                                messages.append({
                                    "role": "tool",
                                    "tool_call_id": tc.id,
                                    "content": joined[:32000],
                                })
                            if latest_img_b64:
                                messages.append({
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": "Current Ubuntu desktop screenshot (normalized coordinates 0..1):"},
                                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{latest_img_b64}", "detail": "high"}},
                                    ],
                                })
                    elif use_anthropic:
                        import httpx

                        ant_tools = []
                        for t in tool_list:
                            raw_schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {"type": "object", "properties": {}}
                            ant_tools.append({
                                "name": t.name,
                                "description": (t.description or "")[:500],
                                "input_schema": _clean_schema(raw_schema),
                            })
                        messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]
                        async with httpx.AsyncClient(timeout=180.0) as hclient:
                            for turn in range(args.max_turns):
                                resp = await _anthropic_call(hclient, anthropic_api_key, args.model, SG_SYSTEM_PROMPT, messages, ant_tools)
                                res.llm_calls += 1
                                _acc_anthropic_usage(res, resp.get("usage"))
                                blocks = resp.get("content") or []
                                messages.append({"role": "assistant", "content": blocks})
                                tuses = [b for b in blocks if b.get("type") == "tool_use"]
                                if not tuses:
                                    res.final_answer = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
                                    break
                                results_blocks = []
                                for tu in tuses:
                                    res.tool_calls += 1
                                    tname = tu["name"]
                                    cargs = dict(tu.get("input") or {})
                                    if tname in ("run", "act", "observe"):
                                        cargs["screenshot"] = True
                                    res.trace.append(f"t{turn}:{tname}({json.dumps(cargs)[:140]})")
                                    img_b64 = None
                                    try:
                                        tr = await asyncio.wait_for(session.call_tool(tname, cargs), timeout=90)
                                        texts = [it.text for it in tr.content if getattr(it, "type", "") == "text"]
                                        joined = "\n".join(texts)
                                        for it in tr.content:
                                            if getattr(it, "type", "") == "image" and getattr(it, "data", None):
                                                raw_png = base64.b64decode(it.data) if isinstance(it.data, str) else bytes(it.data)
                                                img_b64 = _downscale_jpeg_b64(raw_png)
                                        _acc_sg_stats(sg_sessions, res, tname, cargs, joined, turn)
                                    except Exception as e:
                                        joined = f"ERROR: {e}"
                                    tr_content: list[dict[str, Any]] = [{"type": "text", "text": joined[:32000]}]
                                    if img_b64:
                                        tr_content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": img_b64}})
                                    results_blocks.append({"type": "tool_result", "tool_use_id": tu["id"], "content": tr_content})
                                messages.append({"role": "user", "content": results_blocks})
                    else:
                        from google import genai
                        from google.genai import types

                        gclient = genai.Client(api_key=gemini_api_key)
                        decls = []
                        for t in tool_list:
                            raw_schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {"type": "object", "properties": {}}
                            decls.append(types.FunctionDeclaration(
                                name=t.name,
                                description=(t.description or "")[:500],
                                parameters_json_schema=_clean_schema(raw_schema),
                            ))
                        gconfig = types.GenerateContentConfig(
                            system_instruction=SG_SYSTEM_PROMPT,
                            tools=[types.Tool(function_declarations=decls)],
                            temperature=0.0,
                        )
                        contents: list[Any] = [types.Content(role="user", parts=[types.Part.from_text(text=user_prompt)])]
                        for turn in range(args.max_turns):
                            resp = await _genai_call(gclient, args.model, contents, gconfig)
                            res.llm_calls += 1
                            _acc_genai_usage(res, resp.usage_metadata)
                            cand = resp.candidates[0] if resp.candidates else None
                            if not cand or not cand.content or not cand.content.parts:
                                res.error = "empty model response"
                                break
                            contents.append(cand.content)
                            fcs = [p.function_call for p in cand.content.parts if p.function_call]
                            if not fcs:
                                res.final_answer = "\n".join(p.text for p in cand.content.parts if p.text).strip()
                                break
                            resp_parts: list[types.Part] = []
                            for fc in fcs:
                                res.tool_calls += 1
                                cargs = dict(fc.args or {})
                                if fc.name in ("run", "act", "observe"):
                                    cargs["screenshot"] = True
                                res.trace.append(f"t{turn}:{fc.name}({json.dumps(cargs)[:140]})")
                                img_bytes = None
                                try:
                                    tr = await asyncio.wait_for(session.call_tool(fc.name, cargs), timeout=90)
                                    texts = [it.text for it in tr.content if getattr(it, "type", "") == "text"]
                                    joined = "\n".join(texts)
                                    for it in tr.content:
                                        if getattr(it, "type", "") == "image" and getattr(it, "data", None):
                                            raw_png = base64.b64decode(it.data) if isinstance(it.data, str) else bytes(it.data)
                                            img_bytes = base64.b64decode(_downscale_jpeg_b64(raw_png))
                                    _acc_sg_stats(sg_sessions, res, fc.name, cargs, joined, turn)
                                except Exception as e:
                                    joined = f"ERROR: {e}"
                                resp_parts.append(types.Part.from_function_response(name=fc.name, response={"result": joined[:32000]}))
                                if img_bytes:
                                    resp_parts.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))
                            contents.append(types.Content(role="user", parts=resp_parts))

        async def _run_baseline():
            def _obs_desktop() -> tuple[str, str]:
                png = env.controller.get_screenshot() or b""
                at = env.controller.get_accessibility_tree() or ""
                lines = []
                if at:
                    try:
                        nodes = filter_nodes(ET.fromstring(at), "ubuntu")
                        cns = "https://accessibility.ubuntu.example.org/ns/component"
                        for n in nodes[:250]:
                            name = (n.get("name") or "").strip()
                            txt = (n.text or "").strip()
                            pos = n.get(f"{{{cns}}}screencoord", "")
                            sz = n.get(f"{{{cns}}}size", "")
                            lines.append(f"{n.tag}\t{name[:60]}\t{txt[:60]}\t{pos}\t{sz}")
                    except Exception:
                        pass
                return "\n".join(lines)[:28000], (_downscale_jpeg_b64(png) if png else "")

            def _exec_desktop(cargs: dict[str, Any]) -> str:
                act = cargs.get("action", "")
                px = int(max(0, min(sw - 1, float(cargs.get("x", 0)) * sw)))
                py = int(max(0, min(sh - 1, float(cargs.get("y", 0)) * sh)))
                if act == "click":
                    cmd = f"pyautogui.click({px},{py}); time.sleep(0.3)"
                elif act == "double_click":
                    cmd = f"pyautogui.doubleClick({px},{py}); time.sleep(0.3)"
                elif act == "right_click":
                    cmd = f"pyautogui.rightClick({px},{py}); time.sleep(0.3)"
                elif act == "type":
                    b64 = base64.b64encode((cargs.get("text") or "").encode()).decode()
                    click_pre = f"pyautogui.click({px},{py}); time.sleep(0.15); " if (cargs.get("x") or cargs.get("y")) else ""
                    cmd = (
                        f"import base64; {click_pre}"
                        f"t=base64.b64decode({b64!r}).decode(); "
                        "pyautogui.write(t, interval=0.02); time.sleep(0.2)"
                    )
                elif act == "hotkey":
                    keys = [k.strip().lower() for k in (cargs.get("text") or "").split("+") if k.strip()]
                    aliases = {"control": "ctrl", "return": "enter", "escape": "esc", "super": "win", "meta": "win"}
                    keys = [aliases.get(k, k) for k in keys]
                    if len(keys) == 1:
                        cmd = f"pyautogui.press({keys[0]!r}); time.sleep(0.25)"
                    else:
                        cmd = f"pyautogui.hotkey(*{keys!r}); time.sleep(0.25)"
                elif act == "scroll":
                    dy = int(cargs.get("delta_y", 3))
                    clicks = -dy if abs(dy) <= 20 else -dy // 100
                    cmd = f"pyautogui.moveTo({px},{py}); pyautogui.scroll({clicks or -3}); time.sleep(0.25)"
                elif act == "drag":
                    tx = int(max(0, min(sw - 1, float(cargs.get("to_x", 0)) * sw)))
                    ty = int(max(0, min(sh - 1, float(cargs.get("to_y", 0)) * sh)))
                    cmd = f"pyautogui.moveTo({px},{py}); pyautogui.dragTo({tx},{ty}, duration=0.4, button='left'); time.sleep(0.3)"
                elif act == "wait":
                    time.sleep(2)
                    return "waited 2s"
                else:
                    return f"unknown action {act}"
                env.controller.execute_python_command(cmd)
                return "ok"

            user_prompt = f"Domain: {args.domain}\nTask instruction:\n{res.instruction}\n\nComplete this task on the Ubuntu desktop now."
            if use_openai:
                from openai import AsyncOpenAI

                oai = AsyncOpenAI(api_key=openai_api_key, timeout=180.0, max_retries=2)
                messages: list[dict[str, Any]] = [
                    {"role": "system", "content": RAW_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ]
                for turn in range(args.max_turns):
                    img_idxs = [i for i, m in enumerate(messages) if m.get("role") == "user" and isinstance(m.get("content"), list)]
                    for old_i in img_idxs[:-3]:
                        messages[old_i] = {"role": "user", "content": "[earlier desktop screenshot omitted]"}
                    resp = await _oai_call(oai, args.model, messages, RAW_TOOLS_OAI)
                    res.llm_calls += 1
                    _acc_oai_usage(res, resp.usage)
                    msg_obj = resp.choices[0].message
                    tcalls = msg_obj.tool_calls or []
                    if not tcalls:
                        res.final_answer = (msg_obj.content or "").strip()
                        break
                    messages.append({
                        "role": "assistant",
                        "content": msg_obj.content or "",
                        "tool_calls": [
                            {
                                "id": tc.id,
                                "type": "function",
                                "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                            }
                            for tc in tcalls
                        ],
                    })
                    latest_img = None
                    for tc in tcalls:
                        res.tool_calls += 1
                        try:
                            cargs = json.loads(tc.function.arguments or "{}")
                        except Exception:
                            cargs = {}
                        res.trace.append(f"t{turn}:{tc.function.name}({json.dumps(cargs)[:140]})")
                        if tc.function.name == "desktop_act":
                            status = _exec_desktop(cargs)
                            at_text, latest_img = _obs_desktop()
                            out_text = f"action_status={status}\n{at_text}"
                        else:
                            at_text, latest_img = _obs_desktop()
                            out_text = at_text
                        messages.append({"role": "tool", "tool_call_id": tc.id, "content": out_text})
                    if latest_img:
                        messages.append({
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "Current Ubuntu desktop screenshot (normalized coordinates 0..1):"},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{latest_img}", "detail": "high"}},
                            ],
                        })
            else:
                from google import genai
                from google.genai import types

                gclient = genai.Client(api_key=gemini_api_key)
                decls = [
                    types.FunctionDeclaration(
                        name=t["function"]["name"],
                        description=t["function"]["description"],
                        parameters_json_schema=_clean_schema(t["function"]["parameters"]),
                    )
                    for t in RAW_TOOLS_OAI
                ]
                gconfig = types.GenerateContentConfig(
                    system_instruction=RAW_SYSTEM_PROMPT,
                    tools=[types.Tool(function_declarations=decls)],
                    temperature=0.0,
                )
                contents: list[Any] = [types.Content(role="user", parts=[types.Part.from_text(text=user_prompt)])]
                for turn in range(args.max_turns):
                    resp = await _genai_call(gclient, args.model, contents, gconfig)
                    res.llm_calls += 1
                    _acc_genai_usage(res, resp.usage_metadata)
                    cand = resp.candidates[0] if resp.candidates else None
                    if not cand or not cand.content or not cand.content.parts:
                        res.error = "empty model response"
                        break
                    contents.append(cand.content)
                    fcs = [p.function_call for p in cand.content.parts if p.function_call]
                    if not fcs:
                        res.final_answer = "\n".join(p.text for p in cand.content.parts if p.text).strip()
                        break
                    resp_parts: list[types.Part] = []
                    for fc in fcs:
                        res.tool_calls += 1
                        cargs = dict(fc.args or {})
                        res.trace.append(f"t{turn}:{fc.name}({json.dumps(cargs)[:140]})")
                        if fc.name == "desktop_act":
                            status = _exec_desktop(cargs)
                            at_text, img_b64 = _obs_desktop()
                            out_text = f"action_status={status}\n{at_text}"
                        else:
                            at_text, img_b64 = _obs_desktop()
                            out_text = at_text
                        resp_parts.append(types.Part.from_function_response(name=fc.name, response={"result": out_text}))
                        if img_b64:
                            resp_parts.append(types.Part.from_bytes(data=base64.b64decode(img_b64), mime_type="image/jpeg"))
                    contents.append(types.Content(role="user", parts=resp_parts))

        async def _run_claude_computer_use():
            import httpx

            img_w = min(sw, 1280)
            img_h = int(sh * img_w / sw)
            py_pref = (
                "import base64,subprocess,time,pyautogui\n"
                "pyautogui.FAILSAFE=False\n"
                "pyautogui.PAUSE=0\n"
                "_s='~!@#$%^&*()_+'+chr(123)+chr(125)+'|\":>?'\n"
                "pyautogui.isShiftCharacter=lambda c:c.isupper() or c in _s\n"
            )

            def _pt(coord: list[Any]) -> tuple[int, int]:
                px = int(max(0, min(sw - 1, round(float(coord[0]) * sw / img_w))))
                py = int(max(0, min(sh - 1, round(float(coord[1]) * sh / img_h))))
                return px, py

            def _wrap_mods(mods_str: str, body: str) -> str:
                mods = _map_xkeys(mods_str)
                if not mods:
                    return body
                downs = "".join(f"pyautogui.keyDown({m!r})\n" for m in mods)
                ups = "".join(f"pyautogui.keyUp({m!r})\n" for m in reversed(mods))
                return downs + body + ups

            def _exec_cua(name: str, inp: dict[str, Any]) -> list[dict[str, Any]]:
                if name == "screenshot":
                    png = env.controller.get_screenshot() or b""
                    if not png:
                        return [{"type": "text", "text": "screenshot failed"}]
                    return [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _downscale_jpeg_b64(png, img_w)}}]
                if name == "zoom":
                    png = env.controller.get_screenshot() or b""
                    reg = inp.get("region") or [0, 0, img_w, img_h]
                    if not png or len(reg) != 4:
                        return [{"type": "text", "text": "zoom failed"}]
                    return [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _crop_zoom_jpeg_b64(png, reg, img_w, img_h)}}]
                if name == "cursor_position":
                    out = env.controller.execute_python_command("import pyautogui; p=pyautogui.position(); print(f'{p.x},{p.y}')")
                    raw = (out.get("output") if isinstance(out, dict) else str(out or "")).strip()
                    if "," in raw:
                        a, b = raw.split(",", 1)
                        return [{"type": "text", "text": f"X={int(round(float(a)*img_w/sw))},Y={int(round(float(b)*img_h/sh))}"}]
                    return [{"type": "text", "text": raw or "X=0,Y=0"}]
                if name == "wait":
                    time.sleep(max(0.1, min(30.0, float(inp.get("duration", 1.0)))))
                    return [{"type": "text", "text": "ok"}]

                coord = inp.get("coordinate")
                mods = inp.get("text") or ""
                script = ""
                if name == "mouse_move" and coord:
                    px, py = _pt(coord)
                    script = f"pyautogui.moveTo({px},{py})\n"
                elif name == "left_mouse_down":
                    script = "pyautogui.mouseDown(button='left')\n"
                elif name == "left_mouse_up":
                    script = "pyautogui.mouseUp(button='left')\n"
                elif name in ("left_click", "right_click", "middle_click", "double_click", "triple_click"):
                    xy = f"{_pt(coord)[0]},{_pt(coord)[1]}" if coord else ""
                    if name == "left_click":
                        call = f"pyautogui.click({xy})\n"
                    elif name == "right_click":
                        call = f"pyautogui.rightClick({xy})\n"
                    elif name == "middle_click":
                        call = f"pyautogui.middleClick({xy})\n"
                    elif name == "double_click":
                        call = f"pyautogui.doubleClick({xy})\n"
                    else:
                        call = f"pyautogui.tripleClick({xy})\n"
                    script = _wrap_mods(mods, call) + "time.sleep(0.2)\n"
                elif name == "left_click_drag":
                    sc = inp.get("start_coordinate")
                    ec = inp.get("coordinate")
                    if sc and ec:
                        sx, sy = _pt(sc)
                        ex, ey = _pt(ec)
                        script = _wrap_mods(mods, f"pyautogui.moveTo({sx},{sy})\npyautogui.dragTo({ex},{ey},duration=0.4,button='left')\n") + "time.sleep(0.25)\n"
                elif name == "type":
                    b64 = base64.b64encode((inp.get("text") or "").encode()).decode()
                    script = (
                        f"t=base64.b64decode({b64!r}).decode('utf-8')\n"
                        "parts=t.split('\\n')\n"
                        "for i,p in enumerate(parts):\n"
                        " if p:\n"
                        "  if all(32<=ord(c)<=126 for c in p): pyautogui.write(p,interval=0.02)\n"
                        "  else:\n"
                        "   subprocess.run(['xclip','-selection','clipboard'],input=p.encode())\n"
                        "   pyautogui.hotkey('ctrl','v')\n"
                        " if i<len(parts)-1: pyautogui.press('enter')\n"
                        "time.sleep(0.15)\n"
                    )
                elif name == "key":
                    rep = max(1, min(100, int(inp.get("repeat", 1))))
                    lines = []
                    for _ in range(rep):
                        for tok in (inp.get("text") or "").split():
                            keys = _map_xkeys(tok)
                            if len(keys) == 1:
                                lines.append(f"pyautogui.press({keys[0]!r})\n")
                            elif len(keys) > 1:
                                lines.append(f"pyautogui.hotkey(*{keys!r})\n")
                    script = "".join(lines) + "time.sleep(0.2)\n"
                elif name == "hold_key":
                    keys = _map_xkeys(inp.get("text") or "")
                    dur = max(0.05, min(30.0, float(inp.get("duration", 0.5))))
                    if keys:
                        script = "".join(f"pyautogui.keyDown({k!r})\n" for k in keys) + f"time.sleep({dur})\n" + "".join(f"pyautogui.keyUp({k!r})\n" for k in reversed(keys))
                elif name == "scroll":
                    direction = (inp.get("scroll_direction") or "down").lower()
                    amt = max(1, int(inp.get("scroll_amount", 3)))
                    move = f"pyautogui.moveTo({_pt(coord)[0]},{_pt(coord)[1]})\n" if coord else ""
                    if direction == "up":
                        sc_cmd = f"pyautogui.scroll({amt})\n"
                    elif direction == "down":
                        sc_cmd = f"pyautogui.scroll({-amt})\n"
                    elif direction == "left":
                        sc_cmd = f"pyautogui.hscroll({-amt})\n"
                    else:
                        sc_cmd = f"pyautogui.hscroll({amt})\n"
                    script = move + _wrap_mods(mods, sc_cmd) + "time.sleep(0.2)\n"
                if script:
                    env.controller.execute_python_command(py_pref + script)
                return [{"type": "text", "text": "ok"}]

            user_prompt = f"Domain: {args.domain}\nTask instruction:\n{res.instruction}\n\nComplete this task on the Ubuntu desktop now."
            cua_tools = [{"type": "computer_toolset_20260801"}]
            messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]
            async with httpx.AsyncClient(timeout=180.0) as hclient:
                for turn in range(args.max_turns):
                    resp = await _anthropic_call(hclient, anthropic_api_key, args.model, CLAUDE_CUA_SYSTEM_PROMPT, messages, cua_tools)
                    res.llm_calls += 1
                    _acc_anthropic_usage(res, resp.get("usage"))
                    blocks = resp.get("content") or []
                    messages.append({"role": "assistant", "content": blocks})
                    tuses = [b for b in blocks if b.get("type") == "tool_use"]
                    if not tuses:
                        res.final_answer = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
                        break
                    has_visual = any(tu["name"] in ("screenshot", "zoom") for tu in tuses)
                    results_blocks = []
                    for idx, tu in enumerate(tuses):
                        res.tool_calls += 1
                        tname = tu["name"]
                        inp = dict(tu.get("input") or {})
                        res.trace.append(f"t{turn}:{tname}({json.dumps(inp)[:120]})")
                        if tname not in ("screenshot", "zoom", "cursor_position", "wait"):
                            res.agent_steps += 1
                        content_blocks = _exec_cua(tname, inp)
                        if not has_visual and idx == len(tuses) - 1:
                            time.sleep(0.25)
                            png = env.controller.get_screenshot() or b""
                            if png:
                                content_blocks.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _downscale_jpeg_b64(png, img_w)}})
                        tr_block: dict[str, Any] = {"type": "tool_result", "tool_use_id": tu["id"], "content": content_blocks}
                        if tu.get("toolset_name"):
                            tr_block["toolset_name"] = tu["toolset_name"]
                        results_blocks.append(tr_block)
                    messages.append({"role": "user", "content": results_blocks})

        if args.agent == "stategraph-mcp":
            asyncio.run(_run_stategraph())
            if os.path.exists(db_path):
                raw_db = Path(db_path).read_bytes()
                res.graph_db_b64 = base64.b64encode(raw_db).decode("ascii")
                res.pii_hits = sum(1 for c in (b"anonym-x2024@outlook.com", b"Ex@mpleP@55w0rd!", b"\x89PNG\r\n\x1a\n") if c in raw_db)
        elif args.agent == "claude-computer-use":
            asyncio.run(_run_claude_computer_use())
        else:
            asyncio.run(_run_baseline())
        res.agent_s = round(time.perf_counter() - t_agent, 2)

        t_eval = time.perf_counter()
        raw_score = env.evaluate()
        res.score = round(float(raw_score), 4)
        res.passed = res.score >= 1.0
        res.eval_s = round(time.perf_counter() - t_eval, 2)

    except Exception as e:
        import traceback

        res.error = f"{type(e).__name__}: {e}\n{traceback.format_exc()[-800:]}"

    res.wall_s = round(time.perf_counter() - t_total, 2)
    in_p, cached_p, out_p = PRICE_PER_M.get(args.model, (0.75, 0.075, 4.50))
    billed_out = res.output_tokens if args.model.startswith("claude-") else (res.output_tokens + res.thoughts_tokens)
    res.agent_cost_usd = round((res.input_tokens * in_p + billed_out * out_p) / 1_000_000, 6)
    uncached_in = max(0, res.input_tokens - res.cached_tokens - res.cache_write_tokens)
    cache_write_p = in_p * 1.25 if args.model.startswith("claude-") else in_p
    cached_agent = (uncached_in * in_p + res.cache_write_tokens * cache_write_p + res.cached_tokens * cached_p + billed_out * out_p) / 1_000_000
    res.decision_cost_usd = round(res.decision_input_tokens * 0.10 / 1_000_000, 6)
    res.cost_usd = round(res.agent_cost_usd + res.decision_cost_usd, 6)
    res.cost_cached_usd = round(cached_agent + res.decision_cost_usd, 6)
    print("RESULT_JSON:" + json.dumps(asdict(res)), flush=True)


if __name__ == "__main__":
    main()
