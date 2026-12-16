"""
DigitalPersona Bridge - Base Hardware Device Interface
Defines the abstract interface for all platform-specific and mock hardware adapters.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from app.hardware.sdk_types import (
    DeviceInfo,
    DeviceStatus,
    CaptureResult,
    TemplateResult,
    EnrollmentResult,
    VerificationResult,
    IdentificationResult,
)


class FingerprintDevice(ABC):
    """
    Abstract Hardware Adapter for DigitalPersona Biometric Scanners.
    Maps high-level application operations to native SDK driver and matching engine calls.
    """

    @abstractmethod
    def initialize(self) -> bool:
        """Initializes the native SDK runtime, dynamically loads symbols, and checks drivers."""
        pass

    @abstractmethod
    def detect_device(self) -> List[DeviceInfo]:
        """Queries the hardware bus and returns a list of detected biometric readers."""
        pass

    @abstractmethod
    def connect(self, device_id: Optional[str] = None) -> bool:
        """Opens a hardware handle to the specified or default connected scanner."""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Releases the hardware handle and powers down optical sensor LEDs."""
        pass

    @abstractmethod
    def get_status(self) -> DeviceStatus:
        """Queries current scanner status (finger presence, hardware health, busy state)."""
        pass

    @abstractmethod
    def capture_fingerprint(self, timeout_ms: int = 5000) -> CaptureResult:
        """
        Puts reader into capture mode, waits for finger placement, captures raw grayscale
        image frame, and assesses optical quality.
        """
        pass

    @abstractmethod
    def extract_template(self, sample: CaptureResult) -> TemplateResult:
        """Extracts minutiae feature set (FMD) from raw image data."""
        pass

    @abstractmethod
    def enroll_fingerprint(self, samples: List[CaptureResult]) -> EnrollmentResult:
        """
        Orchestrates multi-sample enrollment (typically 4 samples) and generates
        a canonical enrolled template (DPFJ_FMD_DP_REG_FEATURES).
        """
        pass

    @abstractmethod
    def verify_fingerprint(
        self, candidate_template: bytes, reference_template: bytes, far_threshold: Optional[int] = None
    ) -> VerificationResult:
        """Performs 1:1 biometric comparison between candidate sample and stored reference."""
        pass

    @abstractmethod
    def identify_fingerprint(
        self,
        candidate_template: bytes,
        gallery: Dict[str, bytes],
        far_threshold: Optional[int] = None
    ) -> IdentificationResult:
        """
        Performs 1:N biometric search comparing candidate sample against a dictionary
        of {identifier: enrolled_template_bytes}.
        """
        pass

    @property
    @abstractmethod
    def is_mock(self) -> bool:
        """Returns True if this is a development mock adapter, False for actual hardware."""
        pass

    @abstractmethod
    def get_sdk_info(self) -> Dict[str, str]:
        """Returns diagnostic details regarding loaded driver versions, library paths, and OS bridge."""
        pass
