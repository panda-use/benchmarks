import glob
import os
import shutil
import subprocess
import urllib.request
import modal

VOLUME_NAME = "osworld-vm-images"
UBUNTU_QCOW2 = "Ubuntu.qcow2"
UBUNTU_URL = "https://huggingface.co/datasets/xlangai/ubuntu_osworld/resolve/main/Ubuntu.qcow2.zip"
VM_VOLUME_MOUNT_DIR = "/vm"

volume = modal.Volume.from_name(VOLUME_NAME, version=2, create_if_missing=True)
app = modal.App("osworld-staging-app")


@app.function(
    name="osworld-staging-image-downloader",
    image=modal.Image.debian_slim().apt_install("unzip", "curl").pip_install("tqdm"),
    volumes={VM_VOLUME_MOUNT_DIR: volume},
    cpu=4,
    memory=8192,
    timeout=3600,
    serialized=True,
)
def stage_ubuntu():
    target = f"{VM_VOLUME_MOUNT_DIR}/{UBUNTU_QCOW2}"
    if os.path.exists(target) and os.path.getsize(target) > 1_000_000_000:
        print(f"[modal] {UBUNTU_QCOW2} already present ({os.path.getsize(target)/1e9:.2f} GB)")
        return os.path.getsize(target)

    zip_path = "/tmp/Ubuntu.qcow2.zip"
    print(f"[modal] downloading {UBUNTU_URL} ...", flush=True)
    subprocess.run(["curl", "-fL", "--retry", "5", "--retry-delay", "3", "-o", zip_path, UBUNTU_URL], check=True)
    print(f"[modal] downloaded zip: {os.path.getsize(zip_path)/1e9:.2f} GB", flush=True)

    print("[modal] unzipping ...", flush=True)
    subprocess.run(["unzip", "-o", zip_path, "-d", "/tmp/stage"], check=True)
    os.remove(zip_path)

    matches = glob.glob("/tmp/stage/**/*.qcow2", recursive=True)
    if not matches:
        raise FileNotFoundError("No .qcow2 found after unzipping")
    src = matches[0]
    sz = os.path.getsize(src)
    print(f"[modal] copying {src} ({sz/1e9:.2f} GB) to {target} ...", flush=True)
    shutil.copyfile(src, target)
    os.remove(src)

    print(f"[modal] committing volume '{VOLUME_NAME}' ...", flush=True)
    volume.commit()
    print(f"[modal] DONE staging {UBUNTU_QCOW2} ({sz/1e9:.2f} GB)", flush=True)
    return sz


if __name__ == "__main__":
    with modal.enable_output():
        with app.run():
            sz = stage_ubuntu.remote()
            print(f"STAGED_BYTES={sz}")
