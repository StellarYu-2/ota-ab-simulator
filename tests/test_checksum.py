from __future__ import annotations

import hashlib

import pytest

from client.ota_client.checksum import ChecksumMismatch, calculate_checksums, verify_checksums


def test_checksum_success(tmp_path):
    payload = b"firmware payload"
    firmware = tmp_path / "rootfs.img"
    firmware.write_bytes(payload)

    checksums = calculate_checksums(firmware)

    assert checksums["md5"] == hashlib.md5(payload).hexdigest()
    assert checksums["sha256"] == hashlib.sha256(payload).hexdigest()
    assert verify_checksums(
        firmware,
        checksums["md5"],
        checksums["sha256"],
        expected_size=len(payload),
    ) == checksums


def test_checksum_failure(tmp_path):
    firmware = tmp_path / "rootfs.img"
    firmware.write_bytes(b"bad payload")

    checksums = calculate_checksums(firmware)

    with pytest.raises(ChecksumMismatch):
        verify_checksums(firmware, checksums["md5"], "0" * 64, expected_size=firmware.stat().st_size)
