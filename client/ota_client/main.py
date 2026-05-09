from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from client.ota_client.api_client import APIClient, OTAApiError
from client.ota_client.bootloader import Bootloader
from client.ota_client.checksum import ChecksumMismatch
from client.ota_client.models import load_device_state, runtime_dir_from_env
from client.ota_client.state_machine import OTAStateMachine

app = typer.Typer(no_args_is_help=True, help="Device-side OTA A/B simulator client.")
console = Console()


def _runtime(runtime: Optional[Path]) -> Path:
    return runtime_dir_from_env(runtime)


@app.command()
def status(runtime: Optional[Path] = typer.Option(None, "--runtime", help="Device runtime directory.")) -> None:
    runtime_dir = _runtime(runtime)
    state = load_device_state(runtime_dir)
    bootloader = Bootloader(runtime_dir).load()

    table = Table(title="OTA Device Status")
    table.add_column("Field", style="cyan")
    table.add_column("Value")
    table.add_row("Device ID", state.device_id)
    table.add_row("Device Type", state.device_type)
    table.add_row("Active Slot", state.active_slot)
    table.add_row("Current Version", state.current_version)
    table.add_row("Last Good Slot", state.last_good_slot)
    table.add_row("OTA State", state.ota_state)
    table.add_row("Boot Slot", bootloader.boot_slot)
    table.add_row("Pending Slot", bootloader.pending_slot or "")
    table.add_row("Boot Attempts Left", str(bootloader.boot_attempts_left))
    console.print(table)

    slots = Table(title="Slots")
    slots.add_column("Slot", style="cyan")
    slots.add_column("Version")
    slots.add_column("Bootable")
    slots.add_column("Successful")
    slots.add_column("Health")
    for slot, slot_state in sorted(state.slots.items()):
        slots.add_row(
            slot,
            slot_state.version or "",
            str(slot_state.bootable),
            str(slot_state.successful),
            slot_state.health,
        )
    console.print(slots)


@app.command("check-update")
def check_update(
    server: str = typer.Option("http://localhost:8000", "--server", help="OTA server base URL."),
    runtime: Optional[Path] = typer.Option(None, "--runtime", help="Device runtime directory."),
) -> None:
    runtime_dir = _runtime(runtime)
    state = load_device_state(runtime_dir)
    machine = OTAStateMachine(APIClient(server), runtime_dir=runtime_dir)
    try:
        latest = machine.check_update()
    except OTAApiError as exc:
        console.print(f"[red]check-update failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if latest.update_available:
        console.print(f"Update available: {state.current_version} -> {latest.version}")
    else:
        console.print("No update available. Current version is already latest.")


@app.command()
def upgrade(
    server: str = typer.Option("http://localhost:8000", "--server", help="OTA server base URL."),
    target_slot: Optional[str] = typer.Option(None, "--target-slot", help="Inactive slot to write. Defaults to inactive slot."),
    simulate_fail: bool = typer.Option(False, "--simulate-fail", help="Fail health check and roll back."),
    runtime: Optional[Path] = typer.Option(None, "--runtime", help="Device runtime directory."),
) -> None:
    runtime_dir = _runtime(runtime)
    machine = OTAStateMachine(APIClient(server), runtime_dir=runtime_dir)
    try:
        result = machine.upgrade(target_slot=target_slot, simulate_fail=simulate_fail)
    except (OTAApiError, ChecksumMismatch, ValueError, RuntimeError) as exc:
        console.print(f"[red]upgrade failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    if result.rolled_back:
        console.print(f"[yellow]{result.message}[/yellow]")
    elif result.success:
        console.print(f"[green]{result.message}[/green]: active slot {result.active_slot}, version {result.version}")
    else:
        console.print(f"[red]{result.message}[/red]")


@app.command()
def logs(
    runtime: Optional[Path] = typer.Option(None, "--runtime", help="Device runtime directory."),
    lines: int = typer.Option(50, "--lines", "-n", min=1, help="Number of log lines to show."),
) -> None:
    log_path = _runtime(runtime) / "logs" / "ota.log"
    if not log_path.exists():
        console.print("No local OTA log found.")
        return
    entries = log_path.read_text(encoding="utf-8").splitlines()[-lines:]
    for entry in entries:
        console.print(entry)


if __name__ == "__main__":
    app()
