# Productionization Roadmap

This project does not write real disk partitions by default.

The default `FileSystemSlotBackend` is designed for safe simulation, CI, local
demo, and teaching.

A production OTA implementation should normally use a pre-defined A/B partition
layout created during manufacturing or provisioning. OTA should write only the
inactive slot and should not repartition the device during normal updates.

## Phase 1: FileSystemSlotBackend

- Safe folder simulation.
- No root permission required.
- Suitable for development, demo, and tests.

## Phase 2: LoopDeviceSlotBackend

- Use a virtual disk image.
- Use a loop device to simulate real block partitions.
- Suitable for advanced Linux demos.
- Not enabled by default.

## Phase 3: BlockDeviceSlotBackend

- Use real devices such as `/dev/mmcblk0pX`, `/dev/sdX`, MTD, or UBI.
- Requires bootloader integration such as U-Boot, GRUB, EFI, or vendor boot control.
- Requires root permission.
- Disabled by default to avoid destructive writes.

## Additional Production Requirements

- Signed manifests and update bundles.
- TLS and device authentication.
- Anti-rollback policy.
- Resumable downloads.
- Power-loss testing at every state transition.
- Fleet rollout control and staged deployment.
- Metrics and audit trails.
