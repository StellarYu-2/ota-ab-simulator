from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from client.ota_client.bootloader import default_bootloader_env
from client.ota_client.models import default_device_state, runtime_dir_from_env, save_device_state


def _clean_dir(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for child in directory.iterdir():
        if child.name == ".gitkeep":
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def reset_device(runtime_dir: Path | None = None) -> None:
    runtime = runtime_dir_from_env(runtime_dir)
    for path in [
        runtime / "partitions" / "A",
        runtime / "partitions" / "B",
        runtime / "downloads",
        runtime / "logs",
    ]:
        _clean_dir(path)

    source = ROOT_DIR / "server" / "firmware_repo" / "1.0.0"
    target = runtime / "partitions" / "B"
    if source.exists():
        for item in source.iterdir():
            if item.name == "manifest.json":
                continue
            destination = target / item.name
            if item.is_dir():
                shutil.copytree(item, destination)
            else:
                shutil.copyfile(item, destination)
    else:
        (target / "VERSION").write_text("1.0.0\n", encoding="utf-8")
        (target / "rootfs.img").write_bytes(b"factory rootfs 1.0.0\n")
        (target / "app.bin").write_bytes(b"factory app 1.0.0\n")

    state = default_device_state(runtime_dir=runtime)
    save_device_state(state, runtime_dir=runtime)

    (runtime / "bootloader_env.json").write_text(
        json.dumps(default_bootloader_env().model_dump(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (runtime / "connection.json").write_text(
        json.dumps(
            {
                "connected": False,
                "transport": "simulated-usb",
                "target": str(runtime),
                "connected_at": None,
                "last_seen": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "message": "No simulated device connected.",
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"reset device runtime at {runtime}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Reset the simulated device runtime.")
    parser.add_argument("--runtime", type=Path, help="Device runtime directory.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    reset_device(args.runtime)


if __name__ == "__main__":
    main()
