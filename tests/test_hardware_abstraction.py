"""
Automated Pytest Suite - Hardware Abstraction and Mock Adapter
"""
import pytest
from app.hardware.mock_adapter import MockDigitalPersonaAdapter
from app.hardware.device_manager import DeviceManager
from app.hardware.sdk_types import DpQuality


def test_mock_adapter_lifecycle():
    adapter = MockDigitalPersonaAdapter(simulate_latency=False)
    assert adapter.is_mock is True

    # 1. Initialize
    assert adapter.initialize() is True

    # 2. Detect
    devices = adapter.detect_device()
    assert len(devices) > 0
    assert "U.are.U 4500" in devices[0].product_name

    # 3. Connect
    assert adapter.connect(devices[0].device_id) is True
    status = adapter.get_status()
    assert status.is_connected is True

    # 4. Capture
    res = adapter.capture_fingerprint(timeout_ms=1000)
    assert res.success is True
    assert res.score > 70
    assert len(res.raw_image_data) > 0

    # 5. Extract
    t_res = adapter.extract_template(res)
    assert t_res.success is True
    assert len(t_res.fmd_bytes) > 0

    # 6. Disconnect
    adapter.disconnect()
    assert adapter.get_status().is_connected is False


def test_mock_adapter_error_simulation():
    adapter = MockDigitalPersonaAdapter(simulate_latency=False)
    adapter.connect()

    # Simulate timeout
    adapter.force_timeout = True
    t_res = adapter.capture_fingerprint(timeout_ms=500)
    assert t_res.success is False
    assert t_res.quality_name == "TIMED_OUT"
    adapter.force_timeout = False

    # Simulate quality failure
    adapter.force_quality_fail = True
    q_res = adapter.capture_fingerprint(timeout_ms=500)
    assert q_res.success is False
    assert q_res.score < 50
    adapter.force_quality_fail = False


def test_device_manager_initialization():
    # Test forced mock mode
    dm = DeviceManager(force_mock=True)
    assert dm.is_mock is True
    ok, msg = dm.connect()
    assert ok is True
    assert dm.active_device is not None
    dm.disconnect()
