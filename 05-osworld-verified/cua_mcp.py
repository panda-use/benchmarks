import base64
import io
import json
import os
import time

import requests
from mcp.server.mcpserver import MCPServer
from mcp.types import ImageContent, TextContent
from PIL import Image

BASE_URL = os.environ.get("OSWORLD_URL", "").rstrip("/")
SESSION = requests.Session()
IMG_W = 1280
IMG_H = 720
SCREEN_W = 1920
SCREEN_H = 1080

PY_PREF = (
    "import base64,json,subprocess,time,pyautogui\n"
    "pyautogui.FAILSAFE=False\n"
    "pyautogui.PAUSE=0\n"
    "_s='~!@#$%^&*()_+'+chr(123)+chr(125)+'|\":>?'\n"
    "pyautogui.isShiftCharacter=lambda c:c.isupper() or c in _s\n"
)

KEY_ALIASES = {
    "control": "ctrl",
    "control_l": "ctrl",
    "control_r": "ctrl",
    "ctrl": "ctrl",
    "alt": "alt",
    "alt_l": "alt",
    "alt_r": "alt",
    "option": "alt",
    "shift": "shift",
    "shift_l": "shift",
    "shift_r": "shift",
    "meta": "win",
    "meta_l": "win",
    "meta_r": "win",
    "cmd": "win",
    "command": "win",
    "super": "win",
    "super_l": "win",
    "super_r": "win",
    "win": "win",
    "return": "enter",
    "kp_enter": "enter",
    "enter": "enter",
    "escape": "esc",
    "esc": "esc",
    "arrowup": "up",
    "arrowdown": "down",
    "arrowleft": "left",
    "arrowright": "right",
    "backspace": "backspace",
    "delete": "delete",
    "del": "delete",
    "tab": "tab",
    "iso_left_tab": "tab",
    "space": "space",
    "page_up": "pageup",
    "prior": "pageup",
    "pageup": "pageup",
    "page_down": "pagedown",
    "next": "pagedown",
    "pagedown": "pagedown",
    "home": "home",
    "end": "end",
    "insert": "insert",
}


def _init_screen_size():
    global SCREEN_W, SCREEN_H, IMG_H
    if not BASE_URL:
        return
    try:
        r = SESSION.post(f"{BASE_URL}/screen_size", timeout=10)
        if r.status_code == 200:
            d = r.json()
            if d.get("width") and d.get("height"):
                SCREEN_W = int(d["width"])
                SCREEN_H = int(d["height"])
                IMG_H = int(round(SCREEN_H * IMG_W / SCREEN_W))
    except Exception:
        pass


def _pt(x: int, y: int) -> tuple[int, int]:
    px = max(0, min(SCREEN_W - 1, int(round(x * SCREEN_W / IMG_W))))
    py = max(0, min(SCREEN_H - 1, int(round(y * SCREEN_H / IMG_H))))
    return px, py


def _exec_py(script: str) -> str:
    r = SESSION.post(
        f"{BASE_URL}/execute",
        json={"command": ["python3", "-c", PY_PREF + script], "shell": False},
        timeout=45,
    )
    if r.status_code >= 400:
        return f"HTTP {r.status_code}: {r.text[:300]}"
    return "ok"


def _capture(status: str) -> list:
    r = SESSION.get(f"{BASE_URL}/screenshot", timeout=30)
    if r.status_code != 200 or not r.content:
        return [TextContent(type="text", text=json.dumps({"status": status, "error": f"screenshot HTTP {r.status_code}"}))]
    img = Image.open(io.BytesIO(r.content)).convert("RGB")
    if img.width != IMG_W or img.height != IMG_H:
        img = img.resize((IMG_W, IMG_H), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return [
        TextContent(type="text", text=json.dumps({"status": status, "width": IMG_W, "height": IMG_H})),
        ImageContent(type="image", data=b64, mimeType="image/png"),
    ]


_init_screen_size()
mcp = MCPServer("cua-desktop")


@mcp.tool()
def screenshot() -> list:
    """Capture a 1280x720 screenshot of the Ubuntu desktop."""
    return _capture("ok")


@mcp.tool()
def click(x: int, y: int) -> list:
    """Left-click at pixel coordinates (x, y) in the 1280x720 desktop screenshot and return the updated screenshot."""
    px, py = _pt(x, y)
    st = _exec_py(f"pyautogui.click({px},{py})\ntime.sleep(0.25)\n")
    return _capture(st)


@mcp.tool()
def double_click(x: int, y: int) -> list:
    """Double-click at pixel coordinates (x, y) in the 1280x720 desktop screenshot and return the updated screenshot."""
    px, py = _pt(x, y)
    st = _exec_py(f"pyautogui.doubleClick({px},{py})\ntime.sleep(0.25)\n")
    return _capture(st)


@mcp.tool()
def triple_click(x: int, y: int) -> list:
    """Triple-click at pixel coordinates (x, y) in the 1280x720 desktop screenshot and return the updated screenshot."""
    px, py = _pt(x, y)
    st = _exec_py(f"pyautogui.tripleClick({px},{py})\ntime.sleep(0.25)\n")
    return _capture(st)


@mcp.tool()
def right_click(x: int, y: int) -> list:
    """Right-click at pixel coordinates (x, y) in the 1280x720 desktop screenshot and return the updated screenshot."""
    px, py = _pt(x, y)
    st = _exec_py(f"pyautogui.rightClick({px},{py})\ntime.sleep(0.25)\n")
    return _capture(st)


@mcp.tool()
def type_text(text: str, x: int = -1, y: int = -1) -> list:
    """Type text into the focused field (optionally clicking (x, y) in 1280x720 coordinates first) and return the updated screenshot."""
    b64 = base64.b64encode(text.encode("utf-8")).decode("ascii")
    pre = ""
    if x >= 0 and y >= 0:
        px, py = _pt(x, y)
        pre = f"pyautogui.click({px},{py})\ntime.sleep(0.15)\n"
    script = (
        pre
        + f"t=base64.b64decode({b64!r}).decode('utf-8')\n"
        + "parts=t.split('\\n')\n"
        + "for i,p in enumerate(parts):\n"
        + " if p:\n"
        + "  if all(32<=ord(c)<=126 for c in p): pyautogui.write(p,interval=0.02)\n"
        + "  else:\n"
        + "   subprocess.run(['xclip','-selection','clipboard'],input=p.encode())\n"
        + "   pyautogui.hotkey('ctrl','v')\n"
        + " if i<len(parts)-1: pyautogui.press('enter')\n"
        + "time.sleep(0.2)\n"
    )
    st = _exec_py(script)
    return _capture(st)


@mcp.tool()
def hotkey(keys: str) -> list:
    """Press a key or key combination such as 'ctrl+s', 'ctrl+h', 'ctrl+alt+enter', 'enter', 'esc', 'alt+f4' and return the updated screenshot."""
    parts = [KEY_ALIASES.get(k.strip().lower(), k.strip().lower()) for k in keys.split("+") if k.strip()]
    if not parts:
        return _capture("empty keys")
    b64 = base64.b64encode(json.dumps(parts).encode()).decode("ascii")
    if len(parts) == 1:
        script = f"pyautogui.press(json.loads(base64.b64decode({b64!r}))[0])\ntime.sleep(0.2)\n"
    else:
        script = f"pyautogui.hotkey(*json.loads(base64.b64decode({b64!r})))\ntime.sleep(0.2)\n"
    st = _exec_py(script)
    return _capture(st)


@mcp.tool()
def scroll(x: int, y: int, delta_y: int) -> list:
    """Move mouse to (x, y) in 1280x720 coordinates and scroll vertically (positive delta_y scrolls down, negative scrolls up) and return the updated screenshot."""
    px, py = _pt(x, y)
    clicks = -delta_y if abs(delta_y) <= 20 else -delta_y // 100
    if clicks == 0:
        clicks = -3 if delta_y >= 0 else 3
    st = _exec_py(f"pyautogui.moveTo({px},{py})\npyautogui.scroll({clicks})\ntime.sleep(0.2)\n")
    return _capture(st)


@mcp.tool()
def drag(start_x: int, start_y: int, end_x: int, end_y: int) -> list:
    """Left-click drag from (start_x, start_y) to (end_x, end_y) in 1280x720 coordinates and return the updated screenshot."""
    sx, sy = _pt(start_x, start_y)
    ex, ey = _pt(end_x, end_y)
    st = _exec_py(f"pyautogui.moveTo({sx},{sy})\npyautogui.dragTo({ex},{ey},duration=0.4,button='left')\ntime.sleep(0.25)\n")
    return _capture(st)


@mcp.tool()
def wait(seconds: float = 2.0) -> list:
    """Wait for the specified seconds (0.2..15.0) and return the updated screenshot."""
    time.sleep(max(0.2, min(15.0, float(seconds))))
    return _capture("ok")


if __name__ == "__main__":
    mcp.run(transport="stdio")
