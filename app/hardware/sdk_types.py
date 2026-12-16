"""
DigitalPersona Bridge - Official SDK Constants, Enums, and Ctypes Definitions
Corresponds to official DigitalPersona U.are.U SDK C headers (dpfpdd.h, dpfj.h, dpfj_quality.h).
"""
import ctypes
from enum import Enum, IntEnum
from typing import NamedTuple, Optional, List, Dict


# ==========================================
# Official DigitalPersona Return Status Codes
# ==========================================

class DpfpddStatus(IntEnum):
    DPFPDD_SUCCESS = 0
    DPFPDD_E_NOT_IMPLEMENTED = 0x0a
    DPFPDD_E_FAILURE = 0x0b
    DPFPDD_E_NO_DATA = 0x0c
    DPFPDD_E_MORE_DATA = 0x0d
    DPFPDD_E_INVALID_PARAMETER = 0x14
    DPFPDD_E_INVALID_DEVICE = 0x15
    DPFPDD_E_DEVICE_BUSY = 0x1e
    DPFPDD_E_DEVICE_FAILURE = 0x1f
    DPFPDD_E_PAD_LIBRARY = 0x20
    DPFPDD_E_PAD_DATA = 0x21
    DPFPDD_E_PAD_LICENSE = 0x22
    DPFPDD_E_PAD_FAILURE = 0x23


class DpfjStatus(IntEnum):
    DPFJ_SUCCESS = 0
    DPFJ_E_NOT_IMPLEMENTED = 0x0a
    DPFJ_E_FAILURE = 0x0b
    DPFJ_E_NO_DATA = 0x0c
    DPFJ_E_MORE_DATA = 0x0d
    DPFJ_E_INVALID_PARAMETER = 0x14
    DPFJ_E_INVALID_FID = 0x65
    DPFJ_E_TOO_SMALL_AREA = 0x66
    DPFJ_E_INVALID_FMD = 0xc9
    DPFJ_E_ENROLLMENT_IN_PROGRESS = 0x12d
    DPFJ_E_ENROLLMENT_NOT_STARTED = 0x12e
    DPFJ_E_ENROLLMENT_NOT_READY = 0x12f
    DPFJ_E_ENROLLMENT_RE_ENROLL = 0x130


# ==========================================
# Image Formats and Processing Enums
# ==========================================

class DpfpddImgFmt(IntEnum):
    DPFPDD_IMG_FMT_PIXEL_BUFFER = 0
    DPFPDD_IMG_FMT_ANSI381 = 1
    DPFPDD_IMG_FMT_ISO19794 = 2


class DpfpddImgProc(IntEnum):
    DPFPDD_IMG_PROC_DEFAULT = 0
    DPFPDD_IMG_PROC_PIV = 1
    DPFPDD_IMG_PROC_ENHANCED = 2
    DPFPDD_IMG_PROC_UNPROCESSED = 3


class DpQuality(IntEnum):
    DPFPDD_QUALITY_GOOD = 0
    DPFPDD_QUALITY_TIMED_OUT = 1
    DPFPDD_QUALITY_CANCELED = 2
    DPFPDD_QUALITY_TOO_LIGHT = 3
    DPFPDD_QUALITY_TOO_DARK = 4
    DPFPDD_QUALITY_TOO_NOISY = 5
    DPFPDD_QUALITY_LOW_CONTRAST = 6
    DPFPDD_QUALITY_NOT_ENOUGH_FEATURES = 7
    DPFPDD_QUALITY_NOT_CENTERED = 8
    DPFPDD_QUALITY_NOT_A_FINGER = 9
    DPFPDD_QUALITY_TOO_SKEWED = 10
    DPFPDD_QUALITY_TOO_SHORT = 11
    DPFPDD_QUALITY_TOO_FAST = 12
    DPFPDD_QUALITY_FAKE_FINGER = 13


# ==========================================
# FMD Formats (Fingerprint Minutiae Data)
# ==========================================

class DpfjFmdFormat(IntEnum):
    DPFJ_FMD_ANSI_378_2004 = 0x001B0001
    DPFJ_FMD_ISO_19794_2_2005 = 0x01010001
    DPFJ_FMD_DP_PRE_REG_FEATURES = 0  # Intermediate features
    DPFJ_FMD_DP_REG_FEATURES = 1      # Enrolled template


# Probability constant for FAR calculation
# 0x7fffffff = 2147483647
DPFJ_PROBABILITY_ONE = 2147483647


# ==========================================
# High-Level Data Models for Python Layer
# ==========================================

class DeviceModality(str, Enum):
    OPTICAL = "Optical"
    CAPACITIVE = "Capacitive"
    THERMAL = "Thermal"
    PRESSURE = "Pressure"
    UNKNOWN = "Unknown"


class FingerPosition(str, Enum):
    RIGHT_THUMB = "Right Thumb"
    LEFT_THUMB = "Left Thumb"
    RIGHT_INDEX = "Right Index"
    LEFT_INDEX = "Left Index"
    RIGHT_MIDDLE = "Right Middle"
    LEFT_MIDDLE = "Left Middle"
    RIGHT_RING = "Right Ring"
    LEFT_RING = "Left Ring"
    RIGHT_LITTLE = "Right Little"
    LEFT_LITTLE = "Left Little"


class DeviceInfo(NamedTuple):
    device_id: str
    product_name: str
    vendor_name: str
    serial_number: str
    modality: str
    is_supported: bool
    firmware_version: Optional[str] = None


class DeviceStatus(NamedTuple):
    is_connected: bool
    is_busy: bool
    finger_detected: bool
    error_code: int = 0
    status_message: str = "Ready"


class CaptureResult(NamedTuple):
    success: bool
    quality: int
    quality_name: str
    score: int  # 0 to 100 quality score
    width: int
    height: int
    dpi: int
    raw_image_data: bytes  # 8-bit grayscale pixel buffer
    fmd_candidate: Optional[bytes] = None  # Pre-extracted minutiae FMD if available


class TemplateResult(NamedTuple):
    success: bool
    fmd_bytes: bytes
    format: DpfjFmdFormat
    view_count: int = 1
    size_bytes: int = 0


class EnrollmentResult(NamedTuple):
    success: bool
    enrolled_fmd: Optional[bytes]
    samples_required: int
    samples_collected: int
    quality_score: int
    error_message: Optional[str] = None


class VerificationResult(NamedTuple):
    matched: bool
    dissimilarity_score: int  # Lower is closer match
    false_match_rate: float
    confidence_percentage: float
    matched_student_id: Optional[str] = None


class IdentificationCandidate(NamedTuple):
    student_id: str
    finger: str
    dissimilarity_score: int
    confidence_percentage: float


class IdentificationResult(NamedTuple):
    matched: bool
    best_candidate: Optional[IdentificationCandidate]
    all_candidates: List[IdentificationCandidate]
    candidates_searched: int
    execution_time_ms: float
