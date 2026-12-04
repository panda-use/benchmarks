import os
from pathlib import Path
import modal

ROOT = Path(__file__).resolve().parent.parent
LINUX_BIN = Path(os.environ.get("PANDAUSE_BIN") or os.environ.get("STATEGRAPH_LINUX_BIN") or str(ROOT / "stategraph-mcp-linux"))


def build_runner_image() -> modal.Image:
    if not LINUX_BIN.exists():
        raise FileNotFoundError(f"Missing {LINUX_BIN}; set PANDAUSE_BIN or build linux/amd64 from https://github.com/panda-use/pandause")
    return (
        modal.Image.debian_slim(python_version="3.12")
        .apt_install(
            "curl",
            "ca-certificates",
            "gnupg",
            "git",
            "chromium",
            "fonts-liberation",
            "libnss3",
            "libatk-bridge2.0-0",
            "libdrm2",
            "libxkbcommon0",
            "libgbm1",
            "libasound2",
        )
        .run_commands(
            "curl -fsSL https://deb.nodesource.com/setup_22.x | bash -",
            "apt-get install -y nodejs",
            "npm install -g @playwright/mcp@latest chrome-devtools-mcp@latest",
        )
        .pip_install(
            "google-genai>=1.40.0",
            "mcp>=1.20.0",
            "webarena-verified==1.2.3",
            "aiohttp>=3.11.0",
            "httpx>=0.28.0",
            "playwright>=1.52.0",
        )
        .run_commands("playwright install chromium --with-deps")
        .add_local_file(str(LINUX_BIN), "/usr/local/bin/stategraph-mcp", copy=True)
        .run_commands("chmod +x /usr/local/bin/stategraph-mcp")
        .add_local_dir(str(ROOT / "common"), "/bench/common", copy=True)
    )
