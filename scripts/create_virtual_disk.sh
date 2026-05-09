#!/usr/bin/env sh
set -eu

cat <<'EOF'
WARNING: this project never writes real disks by default.

This script is only a design placeholder for teams that want to prototype a
loop-device based backend in a separate, reviewed environment. The simulator
uses FileSystemSlotBackend and does not need a virtual disk.

No disk, partition, filesystem, mount, or block-device command will be run.
EOF

if [ "${1:-}" != "--acknowledge-reference-only" ]; then
  echo "Pass --acknowledge-reference-only to confirm you understand this is a no-op reference."
  exit 0
fi

echo "Reference acknowledged. No operation performed."
