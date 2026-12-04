import argparse
import base64
import concurrent.futures
import json
import os
import statistics
import time
from pathlib import Path
from typing import Any

import modal

ROOT = Path(__file__).resolve().parent.parent
THIS_DIR = Path(__file__).resolve().parent
LINUX_BIN = Path(os.environ.get("PANDAUSE_BIN") or os.environ.get("STATEGRAPH_LINUX_BIN") or str(ROOT / "stategraph-mcp-linux"))
TASK_RUNNER = THIS_DIR / "task_runner.py"
OSWORLD_LITE_IMAGE_TAG = "ghcr.io/cua-lite/lite.osworld:latest"

DEFAULT_SAMPLE = [
    ("os", "5ea617a3-0e86-4ba6-aab2-dac9aa2e8d57"),
    ("chrome", "bb5e4c0d-f964-439c-97b6-bdb9747de3f4"),
    ("vs_code", "0ed39f63-6049-43d4-ba4d-5fa2fe04a951"),
    ("vs_code", "53ad5833-3455-407b-bbc6-45b4c79ab8fb"),
    ("gimp", "7a4deb26-d57d-4ea9-9a73-630f66a7b568"),
    ("gimp", "554785e9-4523-4e7a-b8e1-8016f565f56a"),
    ("libreoffice_calc", "357ef137-7eeb-4c80-a3bb-0951f26a8aff"),
    ("libreoffice_writer", "0810415c-bde4-4443-9047-d5f70165a697"),
    ("vlc", "59f21cfb-0120-4326-b255-a5b827b38967"),
    ("thunderbird", "dfac9ee8-9bc4-4cdc-b465-4a4bfcd2f397"),
]


def build_sandbox_image() -> modal.Image:
    if not LINUX_BIN.exists():
        raise FileNotFoundError(f"Missing {LINUX_BIN}; set PANDAUSE_BIN or build linux/amd64 from https://github.com/panda-use/pandause")
    route_src = (
        "\n@app.route('/screenshot', methods=['GET'])\n"
        "def _sg_screenshot():\n"
        "    import io\n"
        "    buf = io.BytesIO()\n"
        "    pyautogui.screenshot().save(buf, format='PNG')\n"
        "    buf.seek(0)\n"
        "    return send_file(buf, mimetype='image/png')\n\n"
    )
    patch_py = (
        "p = '/home/user/server/main.py'\n"
        "src = open(p).read()\n"
        f"route = {route_src!r}\n"
        "if '/screenshot' not in src:\n"
        "    src = src.replace(\"if __name__ == '__main__':\", route + \"if __name__ == '__main__':\", 1)\n"
        "src = src.replace('app.run(debug=True, host=\"0.0.0.0\")', 'app.run(debug=False, threaded=True, host=\"0.0.0.0\")')\n"
        "open(p, 'w').write(src)\n"
        "print('PATCHED_SERVER_OK')\n"
    )
    b64 = base64.b64encode(patch_py.encode()).decode()
    pip_pkgs = " ".join([
        "'gymnasium>=0.29.0'",
        "'scikit-image>=0.24.0'",
        "'ImageHash>=4.3.1'",
        "'odfpy>=1.4.1'",
        "'PyMuPDF>=1.24.0'",
        "'PyPDF2>=3.0.1'",
        "'pypdf>=4.2.0'",
        "'pdfplumber>=0.11.0'",
        "'rapidfuzz>=3.9.0'",
        "'cssselect>=1.2.0'",
        "'xmltodict>=0.13.0'",
        "'mutagen>=1.47.0'",
        "'chardet>=5.2.0'",
        "'filelock>=3.15.0'",
        "'psutil>=6.0.0'",
        "'opencv-python-headless>=4.10.0'",
        "'backoff>=2.2.1'",
        "'formulas>=1.2.8'",
        "'fastdtw>=0.3.4'",
        "'func-timeout>=4.3.5'",
        "'wrapt-timeout-decorator>=1.4.0'",
        "'gdown>=5.2.0'",
        "'pytz>=2024.1'",
        "'pytesseract>=0.3.13'",
        "'scipy>=1.13.0'",
        "'librosa>=0.10.2'",
        "'pyacoustid>=1.3.0'",
        "'PyDrive>=1.3.1'",
        "'requests-toolbelt>=1.0.0'",
        "'python-dotenv>=1.0.1'",
        "'tldextract>=5.1.0'",
        "'loguru>=0.7.2'",
        "'json-minify>=0.3.0'",
        "'json-repair>=0.30.0'",
        "'fabric>=3.2.0'",
        "'boto3>=1.35.0'",
        "'docker>=7.1.0'",
        "'openai>=1.90.0'",
        "'google-genai>=1.40.0'",
        "'mcp>=1.20.0'",
        "'httpx>=0.28.0'",
        "'playwright>=1.52.0'",
        "'websocket-client>=1.8.0'",
        "'beautifulsoup4>=4.12.0'",
        "'PyYAML>=6.0.1'",
    ])
    return (
        modal.Image.from_registry(OSWORLD_LITE_IMAGE_TAG)
        .dockerfile_commands([
            f"RUN python3 -c \"import base64; exec(base64.b64decode('{b64}').decode())\"",
            "RUN git clone --depth 1 https://github.com/xlang-ai/OSWorld.git /opt/osworld",
            f"RUN curl -LsSf https://astral.sh/uv/install.sh | sh && \"$HOME/.local/bin/uv\" pip install --python /opt/env/venv/bin/python {pip_pkgs}",
            "RUN /opt/env/venv/bin/python -c 'import sys,types; sys.path.insert(0,\"/opt/osworld\"); sys.modules[\"easyocr\"]=types.ModuleType(\"easyocr\"); sys.modules[\"borb\"]=types.ModuleType(\"borb\"); bp=types.ModuleType(\"borb.pdf\"); bp.Document=object; bp.PDF=object; sys.modules[\"borb.pdf\"]=bp; from desktop_env.desktop_env import DesktopEnv; print(\"SANDBOX_OSWORLD_OK\")'",
            "RUN mkdir -p /opt/bench",
        ])
        .add_local_file(str(LINUX_BIN), "/usr/local/bin/stategraph-mcp", copy=True)
        .add_local_file(str(TASK_RUNNER), "/opt/bench/task_runner.py", copy=True)
        .dockerfile_commands(["RUN chmod +x /usr/local/bin/stategraph-mcp"])
    )


def _run_one(
    *,
    vm_app: modal.App,
    sb_image: modal.Image,
    domain: str,
    task_id: str,
    agent: str,
    phase: str,
    model: str,
    max_turns: int,
    openai_key: str,
    gemini_key: str,
    anthropic_key: str = "",
    baseten_key: str = "",
    graph_db_b64: str = "",
) -> dict[str, Any]:
    sb = None
    try:
        sb = modal.Sandbox.create(
            image=sb_image,
            app=vm_app,
            timeout=900,
            cpu=4,
            memory=8192,
            runtime="vm",
            env={"VNC_RESOLUTION": "1920x1080"},
        )
        env = {
            "OPENAI_API_KEY": openai_key,
            "GEMINI_API_KEY": gemini_key,
            "ANTHROPIC_API_KEY": anthropic_key,
            "BASETEN_API_KEY": baseten_key,
            "GRAPH_DB_B64": graph_db_b64,
        }
        proc = sb.exec(
            "/opt/env/venv/bin/python",
            "/opt/bench/task_runner.py",
            "--domain",
            domain,
            "--task-id",
            task_id,
            "--agent",
            agent,
            "--phase",
            phase,
            "--model",
            model,
            "--max-turns",
            str(max_turns),
            env=env,
            timeout=780,
        )
        out = proc.stdout.read()
        err = proc.stderr.read()
        for line in reversed(out.splitlines()):
            if line.startswith("RESULT_JSON:"):
                return json.loads(line[len("RESULT_JSON:") :])
        return {
            "agent": agent,
            "phase": phase,
            "model": model,
            "domain": domain,
            "task_id": task_id,
            "score": 0.0,
            "passed": False,
            "agent_s": 0.0,
            "llm_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "graph_steps": 0,
            "decision_steps": 0,
            "agent_steps": 0,
            "cost_usd": 0.0,
            "cost_cached_usd": 0.0,
            "error": f"No RESULT_JSON (rc={proc.returncode}): {err[-600:] or out[-600:]}",
        }
    finally:
        if sb is not None:
            try:
                sb.terminate()
            except Exception:
                pass


def main():
    parser = argparse.ArgumentParser(description="OSWorld-Verified (Lite.OSWorld) Modal sample benchmark")
    parser.add_argument("--model", default="gpt-5.4-mini")
    parser.add_argument("--agents", default="stategraph-mcp,baseline")
    parser.add_argument("--tasks", type=int, default=10)
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--max-turns", type=int, default=20)
    parser.add_argument("--warm", action="store_true")
    parser.add_argument("--out", default=str(THIS_DIR / "results" / "osworld_sample.json"))
    args = parser.parse_args()

    openai_key = os.environ.get("OPENAI_API_KEY", "")
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "")
    baseten_key = os.environ.get("BASETEN_API_KEY", "")
    if args.model.startswith("gpt-") and not openai_key:
        raise SystemExit("OPENAI_API_KEY required")
    if args.model.startswith("claude-") and not anthropic_key:
        raise SystemExit("ANTHROPIC_API_KEY required")
    if not gemini_key and not baseten_key:
        raise SystemExit("BASETEN_API_KEY or GEMINI_API_KEY required")

    agents = [a.strip() for a in args.agents.split(",") if a.strip()]
    tasks = DEFAULT_SAMPLE[: args.tasks]
    vm_app = modal.App.lookup("osworld-lite-bench", create_if_missing=True)
    sb_image = build_sandbox_image()

    all_rows: list[dict[str, Any]] = []
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    print(
        f"Launching OSWorld-Verified (Lite.OSWorld on Modal) pilot: "
        f"{len(tasks)} tasks × {agents} (model={args.model}, conc={args.concurrency})...",
        flush=True,
    )
    with modal.enable_output():
        jobs = [(ag, dom, tid) for ag in agents for dom, tid in tasks]
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            fut_map = {
                ex.submit(
                    _run_one,
                    vm_app=vm_app,
                    sb_image=sb_image,
                    domain=dom,
                    task_id=tid,
                    agent=ag,
                    phase="cold",
                    model=args.model,
                    max_turns=args.max_turns,
                    openai_key=openai_key,
                    gemini_key=gemini_key,
                    anthropic_key=anthropic_key,
                    baseten_key=baseten_key,
                ): (ag, dom, tid)
                for ag, dom, tid in jobs
            }
            for fut in concurrent.futures.as_completed(fut_map):
                ag, dom, tid = fut_map[fut]
                try:
                    row = fut.result()
                except Exception as e:
                    row = {
                        "agent": ag,
                        "phase": "cold",
                        "model": args.model,
                        "domain": dom,
                        "task_id": tid,
                        "score": 0.0,
                        "passed": False,
                        "agent_s": 0.0,
                        "llm_calls": 0,
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "graph_steps": 0,
                        "decision_steps": 0,
                        "agent_steps": 0,
                        "cost_usd": 0.0,
                        "cost_cached_usd": 0.0,
                        "error": str(e),
                    }
                all_rows.append(row)
                print(
                    f"[{row['agent']:19s} cold] {dom:18s} {tid[:8]} | score={row['score']:.2f} "
                    f"boot={row.get('vm_boot_s',0):4.1f}s agent={row['agent_s']:5.1f}s calls={row['llm_calls']:2d} "
                    f"tok={row['input_tokens']+row['output_tokens']:6d} "
                    f"G/D/A={row['graph_steps']}/{row['decision_steps']}/{row['agent_steps']} "
                    f"cost=${row['cost_cached_usd']:.4f} (raw=${row['cost_usd']:.4f}) err={str(row.get('error',''))[:80]}",
                    flush=True,
                )

        if args.warm and "stategraph-mcp" in agents:
            warm_targets = [r for r in all_rows if r["agent"] == "stategraph-mcp" and r["passed"] and r.get("graph_db_b64")]
            if warm_targets:
                print(f"\nLaunching Warm stategraph-mcp replay on {len(warm_targets)} Cold-passing tasks...", flush=True)
                with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
                    fut_map = {
                        ex.submit(
                            _run_one,
                            vm_app=vm_app,
                            sb_image=sb_image,
                            domain=r["domain"],
                            task_id=r["task_id"],
                            agent="stategraph-mcp",
                            phase="warm",
                            model=args.model,
                            max_turns=args.max_turns,
                            openai_key=openai_key,
                            gemini_key=gemini_key,
                            anthropic_key=anthropic_key,
                            baseten_key=baseten_key,
                            graph_db_b64=r["graph_db_b64"],
                        ): r
                        for r in warm_targets
                    }
                    for fut in concurrent.futures.as_completed(fut_map):
                        cold_r = fut_map[fut]
                        try:
                            row = fut.result()
                        except Exception as e:
                            row = {
                                "agent": "stategraph-mcp",
                                "phase": "warm",
                                "model": args.model,
                                "domain": cold_r["domain"],
                                "task_id": cold_r["task_id"],
                                "score": 0.0,
                                "passed": False,
                                "agent_s": 0.0,
                                "llm_calls": 0,
                                "input_tokens": 0,
                                "output_tokens": 0,
                                "graph_steps": 0,
                                "decision_steps": 0,
                                "agent_steps": 0,
                                "cost_usd": 0.0,
                                "cost_cached_usd": 0.0,
                                "error": str(e),
                            }
                        all_rows.append(row)
                        print(
                            f"[stategraph-mcp      warm] {row['domain']:18s} {row['task_id'][:8]} | score={row['score']:.2f} "
                            f"boot={row.get('vm_boot_s',0):4.1f}s agent={row['agent_s']:5.1f}s calls={row['llm_calls']:2d} "
                            f"tok={row['input_tokens']+row['output_tokens']:6d} "
                            f"G/D/A={row['graph_steps']}/{row['decision_steps']}/{row['agent_steps']} "
                            f"cost=${row['cost_cached_usd']:.4f} (raw=${row['cost_usd']:.4f}) err={str(row.get('error',''))[:80]}",
                            flush=True,
                        )

    for r in all_rows:
        r.pop("graph_db_b64", None)

    out_path.write_text(json.dumps({"model": args.model, "tasks": tasks, "results": all_rows}, indent=2))
    print(f"\nSaved {len(all_rows)} rows to {out_path}")


if __name__ == "__main__":
    main()
