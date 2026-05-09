from __future__ import annotations

from client.ota_client.bootloader import Bootloader
from client.ota_client.models import load_device_state
from tests.test_state_machine_success import _prepare_machine


def test_failed_health_check_rolls_back_to_B(tmp_path):
    machine, reporter = _prepare_machine(tmp_path)

    result = machine.upgrade(target_slot="A", simulate_fail=True)

    state = load_device_state(tmp_path)
    bootloader = Bootloader(tmp_path).load()
    assert result.success is False
    assert result.rolled_back is True
    assert state.active_slot == "B"
    assert state.current_version == "1.0.0"
    assert state.last_good_slot == "B"
    assert state.slots["B"].successful is True
    assert state.slots["A"].successful is False
    assert state.slots["A"].health == "failed"
    assert state.ota_state == "ROLLBACK_SUCCESS"
    assert bootloader.boot_slot == "B"
    assert bootloader.last_good_slot == "B"
    assert result.message == "[ROLLBACK] Slot A boot failed. Rolling back to slot B version 1.0.0."
    assert any(event["event_type"] == "ROLLBACK_SUCCESS" for event in reporter.events)
