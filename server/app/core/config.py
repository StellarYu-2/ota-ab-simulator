from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _resolve_path(value: str | None, default: Path, root: Path) -> Path:
    path = Path(value) if value else default
    if not path.is_absolute():
        path = root / path
    return path.resolve()


@dataclass(frozen=True)
class Settings:
    root_dir: Path
    firmware_repo: Path
    data_dir: Path
    public_base_url: str = "http://localhost:8000"

    @classmethod
    def from_env(cls) -> "Settings":
        root = repo_root()
        return cls(
            root_dir=root,
            firmware_repo=_resolve_path(
                os.getenv("OTA_FIRMWARE_REPO"),
                root / "server" / "firmware_repo",
                root,
            ),
            data_dir=_resolve_path(
                os.getenv("OTA_SERVER_DATA_DIR"),
                root / "server" / "data",
                root,
            ),
            public_base_url=os.getenv("OTA_PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/"),
        )

    def ensure_dirs(self) -> None:
        self.firmware_repo.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
