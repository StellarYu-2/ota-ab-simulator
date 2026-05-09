from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from client.ota_client.models import runtime_dir_from_env


class BootloaderEnv(BaseModel):
    boot_slot: str = "B"
    pending_slot: Optional[str] = None
    last_good_slot: str = "B"
    boot_attempts_left: int = 0


def bootloader_path(runtime_dir: Path | None = None) -> Path:
    return runtime_dir_from_env(runtime_dir) / "bootloader_env.json"


def default_bootloader_env() -> BootloaderEnv:
    return BootloaderEnv()


class Bootloader:
    def __init__(self, runtime_dir: Path | None = None):
        self.runtime_dir = runtime_dir_from_env(runtime_dir)
        self.path = bootloader_path(self.runtime_dir)

    def load(self) -> BootloaderEnv:
        if not self.path.exists():
            env = default_bootloader_env()
            self.save(env)
            return env
        return BootloaderEnv(**json.loads(self.path.read_text(encoding="utf-8")))

    def save(self, env: BootloaderEnv) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(env.model_dump(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        tmp_path.replace(self.path)

    def prepare_boot(self, target_slot: str) -> BootloaderEnv:
        env = self.load()
        env.pending_slot = target_slot
        env.boot_attempts_left = 1
        self.save(env)
        return env

    def reboot_to_pending(self) -> BootloaderEnv:
        env = self.load()
        if env.pending_slot is None:
            raise RuntimeError("no pending slot to boot")
        env.boot_slot = env.pending_slot
        env.pending_slot = None
        self.save(env)
        return env

    def commit_boot(self, slot: str) -> BootloaderEnv:
        env = self.load()
        env.boot_slot = slot
        env.pending_slot = None
        env.last_good_slot = slot
        env.boot_attempts_left = 0
        self.save(env)
        return env

    def rollback(self) -> BootloaderEnv:
        env = self.load()
        env.boot_slot = env.last_good_slot
        env.pending_slot = None
        env.boot_attempts_left = 0
        self.save(env)
        return env
