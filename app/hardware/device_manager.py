"""
DigitalPersona Bridge - Hardware Device Manager
Orchestrates adapter selection, OS detection, hotplug checks, and error fallbacks.
"""
import sys
import logging
from typing import List, Dict, Optional, Tuple

from app.hardware.base_adapter import FingerprintDevice
from app.hardware.mock_adapter import MockDigitalPersonaAdapter
from app.hardware.linux_adapter import LinuxDigitalPersonaAdapter
from app.hardware.windows_adapter import WindowsDigitalPersonaAdapter
from app.hardware.sdk_types import (
    DeviceInfo,
    DeviceStatus,
    CaptureResult,
    TemplateResult,
    EnrollmentResult,
    VerificationResult,
    IdentificationResult,
)
from app.core.exceptions import (
    SDKNotLoadedError,
    ScannerNotFoundError,
    DeviceCommunicationError,
)

logger = logging.getLogger("DPBridge.DeviceManager")


class DeviceManager:
    """
    Central hardware controller for the application.
    Selects the appropriate OS adapter, manages scanner lifecycle, and handles
    transparent fallback to mock mode with honest status reporting.
    """

    def __init__(self, force_mock: bool = False, custom_sdk_path: Optional[str] = None):
        self._force_mock = force_mock
        self._custom_sdk_path = custom_sdk_path
        self._adapter: Optional[FingerprintDevice] = None
        self._sdk_available: bool = False
        self._sdk_error_reason: Optional[str] = None
        self._active_device_info: Optional[DeviceInfo] = None

        self._initialize_hardware_subsystem()

    @property
    def adapter(self) -> FingerprintDevice:
        if self._adapter is None:
            raise RuntimeError("DeviceManager adapter has not been initialized.")
        return self._adapter

    @property
    def is_mock(self) -> bool:
        return self._adapter.is_mock if self._adapter else True

    @property
    def is_sdk_available(self) -> bool:
        return self._sdk_available

    @property
    def sdk_error_reason(self) -> Optional[str]:
        return self._sdk_error_reason

    @property
    def active_device(self) -> Optional[DeviceInfo]:
        return self._active_device_info

    def _initialize_hardware_subsystem(self) -> None:
        """Determines OS, attempts native SDK binding, and falls back to mock if needed."""
        if self._force_mock:
            logger.info("Mock hardware mode explicitly requested via configuration.")
            self._adapter = MockDigitalPersonaAdapter()
            self._sdk_available = False
            self._sdk_error_reason = "Manual override: Mock Adapter enabled by operator configuration."
            self._adapter.initialize()
            return

        os_platform = sys.platform
        logger.info(f"Detecting hardware adapter for platform: {os_platform}")

        native_adapter: Optional[FingerprintDevice] = None
        if os_platform.startswith("linux"):
            native_adapter = LinuxDigitalPersonaAdapter(custom_lib_path=self._custom_sdk_path)
        elif os_platform.startswith("win32") or os_platform.startswith("cygwin"):
            native_adapter = WindowsDigitalPersonaAdapter(custom_lib_path=self._custom_sdk_path)
        else:
            logger.warning(f"Unsupported operating system for direct native driver: {os_platform}")

        if native_adapter is not None:
            try:
                native_adapter.initialize()
                self._adapter = native_adapter
                self._sdk_available = True
                self._sdk_error_reason = None
                logger.info(f"Successfully bound native DigitalPersona hardware adapter on {os_platform}.")
                return
            except SDKNotLoadedError as err:
                self._sdk_available = False
                self._sdk_error_reason = str(err)
                logger.warning(
                    f"Official DigitalPersona SDK libraries not available on this system ({err}). "
                    "Falling back to Mock Development Adapter. Physical scanner calls will be simulated."
                )
            except Exception as ex:
                self._sdk_available = False
                self._sdk_error_reason = f"Native adapter initialization failed: {ex}"
                logger.exception("Unexpected error during native adapter initialization.")

        # Fallback to Mock Development Adapter
        self._adapter = MockDigitalPersonaAdapter()
        self._adapter.initialize()

    def refresh_devices(self) -> List[DeviceInfo]:
        """Scans for connected biometric scanners."""
        try:
            devices = self.adapter.detect_device()
            return devices
        except Exception as e:
            logger.error(f"Error refreshing devices: {e}")
            return []

    def connect(self, device_id: Optional[str] = None) -> Tuple[bool, str]:
        """Connects to a scanner device."""
        try:
            devices = self.refresh_devices()
            if not devices:
                return False, "No DigitalPersona scanner detected."

            target = device_id
            target_info = None
            if target:
                for d in devices:
                    if d.device_id == target:
                        target_info = d
                        break
            else:
                target_info = devices[0]
                target = target_info.device_id

            if not target_info:
                return False, f"Target device {device_id} not found."

            success = self.adapter.connect(target)
            if success:
                self._active_device_info = target_info
                return True, f"Connected to {target_info.product_name}"
            return False, "Device connect call returned failure."
        except Exception as e:
            logger.exception("Exception in DeviceManager.connect")
            return False, str(e)

    def disconnect(self) -> None:
        """Disconnects current scanner."""
        try:
            self.adapter.disconnect()
        finally:
            self._active_device_info = None

    def get_status(self) -> DeviceStatus:
        """Queries status of connected scanner."""
        try:
            return self.adapter.get_status()
        except Exception as e:
            return DeviceStatus(
                is_connected=False,
                is_busy=False,
                finger_detected=False,
                error_code=0x1F,
                status_message=f"Error querying status: {e}",
            )

    def capture(self, timeout_ms: int = 5000) -> CaptureResult:
        """Invokes fingerprint capture."""
        return self.adapter.capture_fingerprint(timeout_ms=timeout_ms)

    def extract_template(self, sample: CaptureResult) -> TemplateResult:
        """Extracts minutiae template."""
        return self.adapter.extract_template(sample)

    def enroll(self, samples: List[CaptureResult]) -> EnrollmentResult:
        """Enrolls biometric template from collected samples."""
        return self.adapter.enroll_fingerprint(samples)

    def verify(
        self, candidate_fmd: bytes, reference_fmd: bytes, threshold: Optional[int] = None
    ) -> VerificationResult:
        """Performs 1:1 biometric comparison."""
        return self.adapter.verify_fingerprint(candidate_fmd, reference_fmd, threshold)

    def identify(
        self, candidate_fmd: bytes, gallery: Dict[str, bytes], threshold: Optional[int] = None
    ) -> IdentificationResult:
        """Performs 1:N biometric search."""
        return self.adapter.identify_fingerprint(candidate_fmd, gallery, threshold)

    def get_diagnostic_report(self) -> Dict[str, str]:
        """Generates comprehensive hardware diagnostic summary."""
        base_info = {
            "platform": sys.platform,
            "adapter_in_use": "Mock Adapter" if self.is_mock else "Official Native SDK Adapter",
            "is_mock": str(self.is_mock),
            "sdk_available": str(self._sdk_available),
            "sdk_error_reason": str(self._sdk_error_reason or "None"),
            "connected_device": str(self._active_device_info.product_name if self._active_device_info else "None"),
        }
        if self._adapter:
            base_info.update(self._adapter.get_sdk_info())
        return base_info
