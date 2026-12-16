"""
DigitalPersona Bridge - Mock Hardware Adapter
A high-fidelity hardware simulation adapter for development, automated testing, and CI/CD
when physical DigitalPersona hardware or native drivers are unavailable.
"""
import time
import hashlib
import random
from typing import List, Dict, Optional
import logging

from app.hardware.base_adapter import FingerprintDevice
from app.hardware.sdk_types import (
    DeviceInfo,
    DeviceStatus,
    CaptureResult,
    TemplateResult,
    EnrollmentResult,
    VerificationResult,
    IdentificationResult,
    IdentificationCandidate,
    DpfjFmdFormat,
    DpQuality,
    DPFJ_PROBABILITY_ONE,
)

logger = logging.getLogger("DPBridge.MockAdapter")


class MockDigitalPersonaAdapter(FingerprintDevice):
    """
    Simulation adapter designed specifically for testing and UI development.
    All operations are clearly tagged as simulated.
    """

    def __init__(self, simulate_latency: bool = True):
        self._initialized = False
        self._connected = False
        self._active_device_id: Optional[str] = None
        self._simulate_latency = simulate_latency

        # Test hook controls
        self.force_timeout = False
        self.force_quality_fail = False
        self.force_disconnect = False
        self.simulated_finger_identity: Optional[str] = None  # student_id to simulate
        self.simulated_finger_position: str = "Right Index"

        # Mock Device Specifications (Simulates DigitalPersona U.are.U 4500)
        self._mock_devices = [
            DeviceInfo(
                device_id="MOCK-DP-4500-001",
                product_name="DigitalPersona U.are.U 4500 Reader [MOCK SIMULATOR]",
                vendor_name="DigitalPersona / HID Global (Simulated)",
                serial_number="MOCK-SN-99887766",
                modality="Optical",
                is_supported=True,
                firmware_version="24.4 (Simulated)",
            )
        ]

    @property
    def is_mock(self) -> bool:
        return True

    def get_sdk_info(self) -> Dict[str, str]:
        return {
            "adapter_type": "Mock Development Simulator",
            "driver_status": "Simulated (Native SDK Not Connected)",
            "supported_models": "DigitalPersona U.are.U 4500, 5100, 5200, 5300 (Simulated)",
            "native_libraries": "None (Pure Python Mock)",
            "is_hardware_verified": "False (Mock Adapter)",
        }

    def initialize(self) -> bool:
        logger.info("[MOCK] Initializing Mock DigitalPersona Adapter runtime environment...")
        self._initialized = True
        return True

    def detect_device(self) -> List[DeviceInfo]:
        if not self._initialized:
            self.initialize()
        if self.force_disconnect:
            return []
        return list(self._mock_devices)

    def connect(self, device_id: Optional[str] = None) -> bool:
        if not self._initialized:
            self.initialize()
        if self.force_disconnect:
            logger.warning("[MOCK] Cannot connect: force_disconnect flag is active.")
            self._connected = False
            return False

        self._active_device_id = device_id or self._mock_devices[0].device_id
        self._connected = True
        logger.info(f"[MOCK] Connected to simulated device: {self._active_device_id}")
        return True

    def disconnect(self) -> None:
        logger.info("[MOCK] Disconnecting simulated scanner...")
        self._connected = False
        self._active_device_id = None

    def get_status(self) -> DeviceStatus:
        if not self._connected or self.force_disconnect:
            return DeviceStatus(
                is_connected=False,
                is_busy=False,
                finger_detected=False,
                error_code=0x15,
                status_message="Device Disconnected / Unavailable",
            )
        return DeviceStatus(
            is_connected=True,
            is_busy=False,
            finger_detected=True if self.simulated_finger_identity else False,
            error_code=0,
            status_message="Scanner Ready [MOCK MODE]",
        )

    def _generate_synthetic_image(self, seed: str, width: int = 290, height: int = 384) -> bytes:
        """Generates a synthetic grayscale fingerprint ridge image."""
        header = f"DP_MOCK_IMAGE:{seed}:".encode("utf-8")
        data = bytearray(width * height)
        # Produce concentric ridge rings pattern perturbed by seed
        h_val = int(hashlib.md5(seed.encode("utf-8")).hexdigest()[:8], 16)
        cx, cy = width // 2 + (h_val % 30 - 15), height // 2 + ((h_val >> 4) % 30 - 15)
        for y in range(height):
            dy = y - cy
            for x in range(width):
                dx = x - cx
                r = int((dx * dx + dy * dy) ** 0.5)
                # Alternating dark/light concentric ridge pattern
                val = 128 + int(60 * (1.0 if (r // 6) % 2 == 0 else -0.8))
                data[y * width + x] = max(0, min(255, val))
        return bytes(data)

    def _generate_synthetic_fmd(self, seed: str, is_enrollment: bool = False) -> bytes:
        """
        Creates a deterministic synthetic FMD minutiae structure formatted with
        standard DigitalPersona headers.
        """
        fmd_type = b"DPFJ_FMD_REG" if is_enrollment else b"DPFJ_FMD_PRE"
        digest = hashlib.sha256(f"DP_MINUTIAE:{seed}".encode("utf-8")).digest()
        # Header + seed digest + synthetic minutiae points
        return fmd_type + b"\x00\x01\x00\x00" + digest + (digest * 4)

    def capture_fingerprint(self, timeout_ms: int = 5000) -> CaptureResult:
        if not self._connected:
            return CaptureResult(
                success=False,
                quality=DpQuality.DPFPDD_QUALITY_TIMED_OUT,
                quality_name="DEVICE_NOT_CONNECTED",
                score=0,
                width=0,
                height=0,
                dpi=0,
                raw_image_data=b"",
                fmd_candidate=None,
            )

        if self.force_timeout:
            if self._simulate_latency:
                time.sleep(0.05)
            return CaptureResult(
                success=False,
                quality=DpQuality.DPFPDD_QUALITY_TIMED_OUT,
                quality_name="TIMED_OUT",
                score=0,
                width=290,
                height=384,
                dpi=500,
                raw_image_data=b"",
                fmd_candidate=None,
            )

        if self.force_quality_fail:
            return CaptureResult(
                success=False,
                quality=DpQuality.DPFPDD_QUALITY_LOW_CONTRAST,
                quality_name="LOW_CONTRAST",
                score=25,
                width=290,
                height=384,
                dpi=500,
                raw_image_data=b"\x80" * (290 * 384),
                fmd_candidate=None,
            )

        if self._simulate_latency:
            time.sleep(0.1)

        identity_seed = self.simulated_finger_identity or f"finger_{random.randint(1000, 9999)}"
        image_bytes = self._generate_synthetic_image(identity_seed)
        fmd_candidate = self._generate_synthetic_fmd(identity_seed, is_enrollment=False)

        return CaptureResult(
            success=True,
            quality=DpQuality.DPFPDD_QUALITY_GOOD,
            quality_name="GOOD",
            score=92,
            width=290,
            height=384,
            dpi=500,
            raw_image_data=image_bytes,
            fmd_candidate=fmd_candidate,
        )

    def extract_template(self, sample: CaptureResult) -> TemplateResult:
        if not sample.success or not sample.fmd_candidate:
            return TemplateResult(
                success=False,
                fmd_bytes=b"",
                format=DpfjFmdFormat.DPFJ_FMD_DP_PRE_REG_FEATURES,
                view_count=0,
                size_bytes=0,
            )

        return TemplateResult(
            success=True,
            fmd_bytes=sample.fmd_candidate,
            format=DpfjFmdFormat.DPFJ_FMD_DP_PRE_REG_FEATURES,
            view_count=1,
            size_bytes=len(sample.fmd_candidate),
        )

    def enroll_fingerprint(self, samples: List[CaptureResult]) -> EnrollmentResult:
        """Enrolls a fingerprint template requiring 4 valid samples as in standard DP SDK."""
        valid_samples = [s for s in samples if s.success and s.fmd_candidate]
        if len(valid_samples) < 4:
            return EnrollmentResult(
                success=False,
                enrolled_fmd=None,
                samples_required=4,
                samples_collected=len(valid_samples),
                quality_score=0,
                error_message=f"Insufficient samples: {len(valid_samples)}/4 collected.",
            )

        # Average quality score
        avg_score = sum(s.score for s in valid_samples) // len(valid_samples)

        # Create master enrolled FMD using the first sample's seed identifier
        # In mock mode, we fuse the samples into a master DPFJ_FMD_DP_REG_FEATURES template
        base_seed = self.simulated_finger_identity or "enrolled_finger"
        enrolled_fmd = self._generate_synthetic_fmd(base_seed, is_enrollment=True)

        logger.info(f"[MOCK] Enrolled fingerprint successfully with {len(valid_samples)} samples.")
        return EnrollmentResult(
            success=True,
            enrolled_fmd=enrolled_fmd,
            samples_required=4,
            samples_collected=len(valid_samples),
            quality_score=avg_score,
            error_message=None,
        )

    def verify_fingerprint(
        self, candidate_template: bytes, reference_template: bytes, far_threshold: Optional[int] = None
    ) -> VerificationResult:
        """
        1:1 Biometric Comparison.
        In DP SDK, dissimilarity score: 0 = exact identity, DPFJ_PROBABILITY_ONE = total mismatch.
        A match occurs when dissimilarity_score < far_threshold (default 21474 for 1/100,000 FAR).
        """
        threshold = far_threshold or 21474

        if not candidate_template or not reference_template:
            return VerificationResult(
                matched=False,
                dissimilarity_score=DPFJ_PROBABILITY_ONE,
                false_match_rate=1.0,
                confidence_percentage=0.0,
            )

        # Compare minutiae payloads: in mock mode, check shared digest prefix
        cand_digest = candidate_template[-64:] if len(candidate_template) >= 64 else candidate_template
        ref_digest = reference_template[-64:] if len(reference_template) >= 64 else reference_template

        # Calculate simulated distance
        mismatches = sum(1 for a, b in zip(cand_digest, ref_digest) if a != b)
        diff_ratio = mismatches / max(1, len(cand_digest))

        if diff_ratio == 0:
            dissimilarity = 1200  # Strong match
            matched = True
        elif diff_ratio < 0.15:
            dissimilarity = 8500  # Acceptable match
            matched = True
        else:
            dissimilarity = int(DPFJ_PROBABILITY_ONE * 0.8)
            matched = False

        confidence = max(0.0, min(100.0, (1.0 - (dissimilarity / DPFJ_PROBABILITY_ONE)) * 100))
        return VerificationResult(
            matched=matched and (dissimilarity < threshold),
            dissimilarity_score=dissimilarity,
            false_match_rate=dissimilarity / DPFJ_PROBABILITY_ONE,
            confidence_percentage=round(confidence, 2),
        )

    def identify_fingerprint(
        self,
        candidate_template: bytes,
        gallery: Dict[str, bytes],
        far_threshold: Optional[int] = None
    ) -> IdentificationResult:
        """
        1:N Biometric Identification across a gallery of {student_id: template_bytes}.
        """
        t0 = time.time()
        threshold = far_threshold or 21474
        candidates: List[IdentificationCandidate] = []

        for student_key, ref_fmd in gallery.items():
            v_res = self.verify_fingerprint(candidate_template, ref_fmd, threshold)
            if v_res.matched:
                student_id = student_key.split(":")[0] if ":" in student_key else student_key
                finger_name = student_key.split(":")[1] if ":" in student_key else "Finger"
                candidates.append(
                    IdentificationCandidate(
                        student_id=student_id,
                        finger=finger_name,
                        dissimilarity_score=v_res.dissimilarity_score,
                        confidence_percentage=v_res.confidence_percentage,
                    )
                )

        # Sort candidate matches by lowest dissimilarity score (best first)
        candidates.sort(key=lambda c: c.dissimilarity_score)
        best = candidates[0] if candidates else None
        elapsed_ms = (time.time() - t0) * 1000

        return IdentificationResult(
            matched=best is not None,
            best_candidate=best,
            all_candidates=candidates,
            candidates_searched=len(gallery),
            execution_time_ms=round(elapsed_ms, 2),
        )
