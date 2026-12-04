import argparse
import json
import os
import sys
import time
import types as _pytypes
from pathlib import Path

sys.path.insert(0, "/opt/osworld")
for _opt_mod in ("easyocr", "borb", "borb.pdf"):
    if _opt_mod not in sys.modules:
        _m = _pytypes.ModuleType(_opt_mod)
        if _opt_mod == "borb.pdf":
            _m.Document = object
            _m.PDF = object
        sys.modules[_opt_mod] = _m

import requests as req_lib
from desktop_env.controllers.python import PythonController
from desktop_env.controllers.setup import SetupController
from desktop_env.desktop_env import DesktopEnv

TRIGGER_FILE = "/tmp/osworld_eval_trigger"


class LocalDesktopEnv(DesktopEnv):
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
    parser.add_argument("--wait-timeout", type=int, default=600)
    args = parser.parse_args()

    if os.path.exists(TRIGGER_FILE):
        os.remove(TRIGGER_FILE)

    task_path = Path(f"/opt/osworld/evaluation_examples/examples/{args.domain}/{args.task_id}.json")
    task_config = json.loads(task_path.read_text())
    base_url = "http://127.0.0.1:5000"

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
        time.sleep(1.0)
    if not ready:
        print("ERROR_JSON:" + json.dumps({"error": "osworld-server /screenshot timeout"}), flush=True)
        sys.exit(1)
    vm_boot_s = round(time.perf_counter() - t_boot, 2)

    sw, sh = 1920, 1080
    try:
        sz = req_lib.post(f"{base_url}/screen_size", timeout=5).json()
        if sz.get("width") and sz.get("height"):
            sw, sh = int(sz["width"]), int(sz["height"])
    except Exception:
        pass

    env = LocalDesktopEnv(sw, sh, task_config["id"])
    env._set_task_info(task_config)

    t_setup = time.perf_counter()
    if env.setup_controller.setup(task_config.get("config", []), False) is False:
        print("ERROR_JSON:" + json.dumps({"error": "setup_controller.setup returned False"}), flush=True)
        sys.exit(1)
    time.sleep(3)
    setup_s = round(time.perf_counter() - t_setup, 2)

    print(
        "READY_JSON:"
        + json.dumps({
            "instruction": task_config.get("instruction", ""),
            "sw": sw,
            "sh": sh,
            "vm_boot_s": vm_boot_s,
            "setup_s": setup_s,
        }),
        flush=True,
    )

    wait_deadline = time.time() + args.wait_timeout
    while time.time() < wait_deadline:
        if os.path.exists(TRIGGER_FILE):
            break
        time.sleep(0.25)

    t_eval = time.perf_counter()
    try:
        raw_score = float(env.evaluate())
        eval_s = round(time.perf_counter() - t_eval, 2)
        out = {
            "score": round(raw_score, 4),
            "passed": raw_score >= 1.0,
            "eval_s": eval_s,
        }
    except Exception as e:
        eval_s = round(time.perf_counter() - t_eval, 2)
        out = {
            "score": 0.0,
            "passed": False,
            "eval_s": eval_s,
            "error": f"{type(e).__name__}: {e}",
        }
    Path("/tmp/osworld_eval.json.tmp").write_text(json.dumps(out))
    os.replace("/tmp/osworld_eval.json.tmp", "/tmp/osworld_eval.json")
    print("EVAL_JSON:" + json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
