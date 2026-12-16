"""
DigitalPersona Bridge - Device Service
High-level service interface for hardware management and status monitoring.
"""
import logging
from typing import List, Dict, Optional, Tuple, Callable
from app.hardware.device_manager import DeviceManager
from app.hardware.sdk_types import DeviceInfo, DeviceStatus, CaptureResult
from app.database.repositories import DeviceRepository

logger = logging.getLogger("DPBridge.DeviceService")


class DeviceService:
    """Provides high-level hardware device operations and event notifications."""

    def __init__(self, device_manager: DeviceManager, device_repo: DeviceRepository):
        self.manager = device_manager
        self.device_repo = device_repo
        self._on_status_changed: Optional[Callable[[DeviceStatus], None]] = None

    def set_status_callback(self, callback: Callable[[DeviceStatus], None]):
        self._on_status_changed = callback

    def detect_scanners(self) -> List[DeviceInfo]:
        devices = self.manager.refresh_devices()
        for d in devices:
            self.device_repo.upsert_device(
                device_id=d.device_id,
                product_name=d.product_name,
                vendor_name=d.vendor_name,
                serial_number=d.serial_number,
                modality=d.modality,
                firmware_version=d.firmware_version,
            )
        return devices

    def connect(self, device_id: Optional[str] = None) -> Tuple[bool, str]:
        success, message = self.manager.connect(device_id)
        if self._on_status_changed:
            self._on_status_changed(self.get_status())
        return success, message

    def disconnect(self) -> None:
        self.manager.disconnect()
        if self._on_status_changed:
            self._on_status_changed(self.get_status())

    def get_status(self) -> DeviceStatus:
        return self.manager.get_status()

    def get_diagnostics(self) -> Dict[str, str]:
        return self.manager.get_diagnostic_report()
