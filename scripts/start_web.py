from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]


def main() -> None:
    subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "init_demo_data.py")], cwd=ROOT_DIR, check=True)

    host = os.getenv("HOST", "0.0.0.0")
    port = os.getenv("PORT", "8000")
    os.chdir(ROOT_DIR)
    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            "server.app.main:app",
            "--host",
            host,
            "--port",
            port,
        ],
    )


if __name__ == "__main__":
    main()
