from __future__ import annotations

from client.ota_client.backends.filesystem_backend import FileSystemSlotBackend
from client.ota_client.models import default_device_state, load_device_state, save_device_state


def test_write_to_inactive_slot(tmp_path):
    save_device_state(default_device_state(runtime_dir=tmp_path), tmp_path)
    source = tmp_path / "downloaded" / "1.1.0"
    source.mkdir(parents=True)
    (source / "VERSION").write_text("1.1.0\n", encoding="utf-8")
    (source / "rootfs.img").write_bytes(b"new rootfs")
    (source / "app.bin").write_bytes(b"new app")
    (tmp_path / "partitions" / "B").mkdir(parents=True)
    (tmp_path / "partitions" / "B" / "VERSION").write_text("1.0.0\n", encoding="utf-8")

    backend = FileSystemSlotBackend(tmp_path)
    backend.write_firmware("A", source)
    backend.mark_slot_bootable("A")

    state = load_device_state(tmp_path)
    assert (tmp_path / "partitions" / "A" / "VERSION").read_text(encoding="utf-8").strip() == "1.1.0"
    assert (tmp_path / "partitions" / "B" / "VERSION").read_text(encoding="utf-8").strip() == "1.0.0"
    assert state.slots["A"].version == "1.1.0"
    assert state.slots["A"].bootable is True
    assert state.slots["A"].successful is False
