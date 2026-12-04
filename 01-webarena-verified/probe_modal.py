import time
import modal
from webarena_verified.environments.env_ctrl_client import HttpClient


def main():
    app = modal.App.lookup("stategraph-webarena-probe", create_if_missing=True)
    image = modal.Image.from_registry("am1n3e/webarena-verified-shopping_admin:latest")
    t0 = time.time()
    sb = modal.Sandbox.create(
        app=app,
        image=image,
        cpu=4,
        memory=8192,
        timeout=300,
        env={"WA_ENV_CTRL_EXTERNAL_SITE_URL": "http://127.0.0.1:80"},
        encrypted_ports=[80, 8877],
    )
    try:
        tunnels = sb.tunnels(timeout=60)
        ctrl_url = tunnels[8877].url
        print(f"Sandbox ready in {time.time() - t0:.1f}s | ctrl={ctrl_url}")
        client = HttpClient(base_url=ctrl_url)
        st = client.wait_until_ready(timeout=120.0)
        print(f"env-ctrl ready in {time.time() - t0:.1f}s: {st}")
        p = sb.exec(
            "curl", "-sS", "-L", "-w", "\nHTTP %{http_code} %{url_effective}\n",
            "-H", "X-M2-Admin-Auto-Login: admin:admin1234",
            "http://127.0.0.1:80/admin",
        )
        out = p.stdout.read()
        print("Admin curl tail:", out[-300:])
        print("Has Magento Admin / Dashboard:", ("Dashboard" in out) or ("Magento Admin" in out))
    finally:
        sb.terminate()
        print("Sandbox terminated.")


if __name__ == "__main__":
    main()
