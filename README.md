# ota-ab-simulator

## Project Overview

`ota-ab-simulator` is a C/S architecture simulator for smart device OTA A/B
partition upgrades.

The OTA Server manages the firmware repository, manifests, downloads, device
events, and dashboard. The OTA Client simulates a device-side OTA agent that
checks versions, downloads firmware, verifies MD5/SHA256/size, writes the
inactive slot, simulates reboot, marks successful boot, and rolls back
automatically on failure.

The default backend is a safe `FileSystemSlotBackend`. It does not write real
disks.

## Features

- FastAPI OTA server with `/api/v1` firmware, event, and device APIs.
- Typer CLI client with `status`, `check-update`, `upgrade`, and `logs`.
- Dummy firmware repo with version directories and generated manifests.
- Zip firmware download over HTTP.
- Per-file size, MD5, and SHA256 verification before slot writes.
- File-system A/B slot simulation.
- Bootloader environment simulation.
- Success and health-check-failure rollback flows.
- JSONL server event storage and local `ota.log`.
- Jinja2 dashboard for recent fleet events.
- pytest coverage for checksum, slot writes, success, rollback, no-update, and events.

## Architecture

```mermaid
flowchart LR
  CLI[OTA Client CLI] --> Agent[OTA State Machine]
  Agent --> API[HTTP API Client]
  API --> Server[FastAPI OTA Server]
  Server --> Repo[Firmware Repo]
  Server --> Events[events.jsonl]
  Server --> Dashboard[Dashboard]
  Agent --> Backend[SlotBackend]
  Backend --> Slots[A/B Slot Directories]
  Agent --> Boot[bootloader_env.json]
  Agent --> State[state.json]
  Agent --> Log[logs/ota.log]
```

The server only publishes firmware and records events. It never writes device
partitions. The client owns all OTA-agent behavior because slot switching,
bootloader state, and rollback are device-side responsibilities.

## A/B Slot Model

Initial device state:

```text
device_id       = demo-device-001
device_type     = smart-camera-v1
active_slot     = B
last_good_slot  = B
current_version = 1.0.0
slot A          = empty / not bootable / not successful
slot B          = version 1.0.0 / bootable / successful / health ok
```

`FileSystemSlotBackend` maps slots to:

```text
client/device_runtime/partitions/A
client/device_runtime/partitions/B
```

Writing firmware copies the extracted update package into the target slot.
Slot version is read from the slot `VERSION` file.

## OTA State Machine

```mermaid
stateDiagram-v2
  [*] --> IDLE
  IDLE --> CHECKING_UPDATE
  CHECKING_UPDATE --> DOWNLOADING
  DOWNLOADING --> VERIFYING
  VERIFYING --> WRITING_SLOT
  VERIFYING --> FAILED_CHECKSUM
  WRITING_SLOT --> PENDING_REBOOT
  WRITING_SLOT --> WRITE_FAILED
  PENDING_REBOOT --> BOOTING_NEW_SLOT
  BOOTING_NEW_SLOT --> HEALTH_CHECKING
  HEALTH_CHECKING --> SUCCESS
  HEALTH_CHECKING --> BOOT_FAILED
  BOOT_FAILED --> ROLLING_BACK
  ROLLING_BACK --> ROLLBACK_SUCCESS
```

Failure rollback is real persistence: `state.json` and `bootloader_env.json`
are both restored to the last good slot.

## Quick Start

Recommended conda setup:

```bash
conda env create -f environment.yml
conda activate ota
```

Manual setup:

```bash
conda create -n ota python=3.11 -y
conda activate ota
python -m pip install -e ".[dev]"
```

Required runtime dependencies: `fastapi`, `uvicorn`, `pydantic`, `typer`,
`requests`, `rich`, and `jinja2`. Test dependencies: `pytest` and `httpx`.

Initialize demo data and reset the device:

```bash
make init
```

On Windows without `make`, use the equivalent command:

```bash
python scripts/init_demo_data.py
```

Start the server:

```bash
make server
```

Equivalent:

```bash
python -m uvicorn server.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Dashboard:

```text
http://localhost:8000/dashboard
```

## Normal Upgrade Demo

```bash
python -m client.ota_client.main status
python -m client.ota_client.main check-update --server http://localhost:8000
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A
python -m client.ota_client.main status
```

Expected final status:

```text
Active Slot: A
Current Version: 1.1.0
Last Good Slot: A
OTA State: SUCCESS
```

Installed console-script form:

```bash
ota-client status
ota-client check-update --server http://localhost:8000
ota-client upgrade --server http://localhost:8000 --target-slot A
```

## Failed Upgrade and Rollback Demo

```bash
make reset
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A --simulate-fail
python -m client.ota_client.main status
```

The CLI prints:

```text
[ROLLBACK] Slot A boot failed. Rolling back to slot B version 1.0.0.
```

Expected final status:

```text
Active Slot: B
Current Version: 1.0.0
Last Good Slot: B
OTA State: ROLLBACK_SUCCESS
```

## API Reference

- `GET /health`
- `GET /api/v1/firmwares/latest?device_type=smart-camera-v1&current_version=1.0.0`
- `GET /api/v1/firmwares/{version}/manifest`
- `GET /api/v1/firmwares/{version}/download`
- `POST /api/v1/devices/{device_id}/events`
- `GET /api/v1/devices/{device_id}`
- `GET /api/v1/events?limit=50`
- `GET /dashboard`

See [docs/api.md](docs/api.md) for request and response examples.

## Testing

```bash
make test
make lint
```

Equivalent commands without `make`:

```bash
python -m pytest
python -m compileall server client scripts tests
```

`make lint` runs Python bytecode compilation so it remains useful even when
optional lint tools are not installed.

## AI Assisted Development

This project was developed with AI assistance for requirement decomposition,
architecture design, state-machine modeling, backend abstraction, test design,
documentation drafting, and debugging. See
[docs/ai/AI_ASSISTED_DEVELOPMENT.md](docs/ai/AI_ASSISTED_DEVELOPMENT.md).

## Productionization Roadmap

This project does not write real disk partitions by default. Production OTA
should use a pre-defined A/B partition layout created during manufacturing or
provisioning. OTA should write only the inactive slot and should not repartition
the device during normal updates.

Phases:

- File-system simulation for development, demo, CI, and teaching.
- Loop-device simulation for advanced Linux demos, disabled by default.
- Real block-device integration only in a reviewed production fork.

See [docs/productionization.md](docs/productionization.md).

## Safety Notes

The default backend only writes under `client/device_runtime`. Loop-device and
block-device backends are disabled skeletons. The Makefile does not run `dd`,
`parted`, `mkfs`, `mount`, or real block-device commands.

## Limitations

- Firmware is dummy content, not signed production artifacts.
- Downloads are simple HTTP requests, not resumable transfers.
- Bootloader behavior is simulated with JSON.
- Dashboard is intentionally simple and server-rendered.

## Future Work

- Signed manifests and firmware bundles.
- TLS and device authentication.
- Resumable downloads and retry policy.
- Fleet rollout controls.
- Optional loop-device demo backend behind explicit safety gates.
