import asyncio
import json
import os
import random
import time
from dataclasses import dataclass, field, asdict
from typing import Any

from google import genai
from google.genai import types
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PRICE_PER_M = {
    "gemini-3.8-flash": (0.50, 3.00),
    "gemini-3.5-flash": (0.50, 3.00),
    "gemini-3-flash-preview": (0.50, 3.00),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-pro": (1.25, 10.00),
}


@dataclass
class RunMetrics:
    mcp_name: str
    model: str
    task_id: str | int
    group_id: str = ""
    run_index: int = 0
    wall_s: float = 0.0
    retry_wait_s: float = 0.0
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
    final_answer: Any = None
    passed: bool = False
    score: float = 0.0
    error: str = ""
    trace: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _unwrap_exc(exc: BaseException) -> str:
    if isinstance(exc, BaseExceptionGroup):
        parts = [_unwrap_exc(sub) for sub in exc.exceptions]
        return "; ".join(parts)
    return f"{type(exc).__name__}: {exc}"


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


def _mcp_tools_to_genai(mcp_tools: list[Any]) -> list[types.Tool]:
    decls = []
    for t in mcp_tools:
        raw_schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {"type": "object", "properties": {}}
        params = _clean_schema(raw_schema)
        decls.append(
            types.FunctionDeclaration(
                name=t.name,
                description=(t.description or "")[:500],
                parameters_json_schema=params,
            )
        )
    return [types.Tool(function_declarations=decls)]


def _extract_json_answer(text: str) -> Any:
    text = (text or "").strip()
    if "```json" in text:
        text = text.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in text:
        text = text.split("```", 1)[1].split("```", 1)[0].strip()
    try:
        return json.loads(text)
    except Exception:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except Exception:
                pass
    return text


async def run_mcp_task(
    *,
    mcp_name: str,
    server_cmd: str,
    server_args: list[str],
    server_env: dict[str, str],
    system_prompt: str,
    user_prompt: str,
    model: str = "gemini-3.8-flash",
    max_turns: int = 35,
    task_id: str | int = "",
    group_id: str = "",
    run_index: int = 0,
    session_holder: dict | None = None,
) -> RunMetrics:
    metrics = RunMetrics(mcp_name=mcp_name, model=model, task_id=task_id, group_id=group_id, run_index=run_index)
    t0 = time.perf_counter()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    env = dict(os.environ)
    env.update(server_env)
    params = StdioServerParameters(command=server_cmd, args=server_args, env=env)
    sg_sessions: dict[str, tuple[int, int, int, int, int]] = {}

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
                    resp = None
                    for attempt in range(7):
                        try:
                            resp = await asyncio.to_thread(
                                client.models.generate_content,
                                model=model,
                                contents=contents,
                                config=config,
                            )
                            break
                        except Exception as ge:
                            msg = str(ge)
                            transient = any(tok in msg for tok in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE", "500", "DEADLINE_EXCEEDED"))
                            if not transient or attempt == 6:
                                raise
                            delay = min(30.0, (2.0 ** (attempt + 1))) + random.uniform(0.2, 1.5)
                            metrics.retry_wait_s = round(metrics.retry_wait_s + delay, 3)
                            await asyncio.sleep(delay)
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
                        final_text = "\n".join(p.text for p in cand.content.parts if p.text)
                        metrics.final_answer = _extract_json_answer(final_text)
                        break

                    resp_parts: list[types.Part] = []
                    for fc in fn_calls:
                        metrics.tool_calls += 1
                        args = dict(fc.args or {})
                        metrics.trace.append(f"t{turn}:{fc.name}({json.dumps(args)[:120]})")
                        try:
                            tool_res = await asyncio.wait_for(session.call_tool(fc.name, args), timeout=90)
                            texts = []
                            img_bytes = None
                            for item in tool_res.content:
                                if getattr(item, "type", "") == "text":
                                    texts.append(item.text)
                                elif getattr(item, "type", "") == "image" and getattr(item, "data", None):
                                    import base64
                                    img_bytes = base64.b64decode(item.data)
                            joined = "\n".join(texts)
                            if mcp_name == "stategraph-mcp":
                                try:
                                    parsed = json.loads(joined)
                                    if isinstance(parsed, dict):
                                        if parsed.get("session_id") and session_holder is not None:
                                            session_holder["session_id"] = parsed["session_id"]
                                        if fc.name in ("run", "act", "mark_goal"):
                                            sid = str(parsed.get("session_id") or "_default")
                                            prev = sg_sessions.get(sid, (0, 0, 0, 0, 0))
                                            sg_sessions[sid] = (
                                                max(prev[0], int(parsed.get("graph_steps", 0))),
                                                max(prev[1], int(parsed.get("decision_steps", 0))),
                                                max(prev[2], int(parsed.get("agent_steps", 0))),
                                                max(prev[3], int(parsed.get("decision_calls", 0))),
                                                max(prev[4], int(parsed.get("decision_input_tokens", 0))),
                                            )
                                            metrics.graph_steps = sum(v[0] for v in sg_sessions.values())
                                            metrics.decision_steps = sum(v[1] for v in sg_sessions.values())
                                            metrics.agent_steps = sum(v[2] for v in sg_sessions.values())
                                            metrics.decision_calls = sum(v[3] for v in sg_sessions.values())
                                            metrics.decision_input_tokens = sum(v[4] for v in sg_sessions.values())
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
                else:
                    metrics.error = "max_turns reached"
    except BaseException as e:
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        metrics.error = _unwrap_exc(e)

    metrics.wall_s = round(max(0.0, (time.perf_counter() - t0) - metrics.retry_wait_s), 3)
    in_price, out_price = PRICE_PER_M.get(model, (0.50, 3.00))
    billed_out = metrics.output_tokens + metrics.thoughts_tokens
    metrics.agent_cost_usd = round((metrics.input_tokens * in_price + billed_out * out_price) / 1_000_000, 6)
    uncached_in = max(0, metrics.input_tokens - metrics.cached_tokens)
    cached_agent_cost = (uncached_in * in_price + metrics.cached_tokens * in_price * 0.10 + billed_out * out_price) / 1_000_000
    metrics.decision_cost_usd = round(metrics.decision_input_tokens * 0.10 / 1_000_000, 6)
    metrics.cost_usd = round(metrics.agent_cost_usd + metrics.decision_cost_usd, 6)
    metrics.cost_cached_usd = round(cached_agent_cost + metrics.decision_cost_usd, 6)
    return metrics
