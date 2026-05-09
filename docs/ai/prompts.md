# AI Prompts

## Prompt 1: Requirement Decomposition

I need to build a C/S OTA A/B partition upgrade simulator for smart hardware.
It must check version, download dummy firmware, verify MD5/SHA256, write
inactive slot A, simulate reboot and rollback to B on failure. Please decompose
the requirements and propose a professional architecture.

## Prompt 2: Architecture Design

Design a Python FastAPI + CLI architecture for an OTA A/B simulator. The server
manages firmware, manifests and events. The client simulates a device OTA agent.
Please include SlotBackend abstraction for FileSystem, LoopDevice and
BlockDevice backends.

## Prompt 3: State Machine

Design an OTA state machine with states: IDLE, CHECKING_UPDATE, DOWNLOADING,
VERIFYING, WRITING_SLOT, PENDING_REBOOT, BOOTING_NEW_SLOT, HEALTH_CHECKING,
SUCCESS, BOOT_FAILED, ROLLING_BACK, ROLLBACK_SUCCESS.

## Prompt 4: Checksum Verification

Implement MD5 and SHA256 verification for downloaded firmware files based on
manifest metadata.

## Prompt 5: Rollback Debugging

The simulated upgrade writes slot A and switches active_slot to A, but after
health check failure the state does not roll back to B. Please identify the root
cause and propose a fix.
