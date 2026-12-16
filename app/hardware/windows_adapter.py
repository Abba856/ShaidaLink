"""
DigitalPersona Bridge - Windows Hardware Adapter
Communicates with official DigitalPersona U.are.U Windows DLLs (dpfpdd.dll, dpfj.dll).
"""
import os
import ctypes
import logging
from typing import List, Dict, Optional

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
    DpfpddStatus,
    DpfjStatus,
    DpQuality,
    DPFJ_PROBABILITY_ONE,
)
from app.core.exceptions import (
    SDKNotLoadedError,
    ScannerNotFoundError,
    DeviceCommunicationError,
    CaptureTimeoutError,
    CaptureQualityError,
)

logger = logging.getLogger("DPBridge.WindowsAdapter")

# Standard search paths for DigitalPersona Windows SDK DLLs
DEFAULT_WINDOWS_DLL_PATHS = [
    r"C:\Program Files\DigitalPersona\U.are.U SDK\Windows\Lib\x64\dpfpdd.dll",
    r"C:\Program Files (x86)\DigitalPersona\U.are.U SDK\Windows\Lib\win32\dpfpdd.dll",
    r"C:\Windows\System32\dpfpdd.dll",
    r"dpfpdd.dll",
]

DEFAULT_WINDOWS_DPFJ_PATHS = [
    r"C:\Program Files\DigitalPersona\U.are.U SDK\Windows\Lib\x64\dpfj.dll",
    r"C:\Program Files (x86)\DigitalPersona\U.are.U SDK\Windows\Lib\win32\dpfj.dll",
    r"C:\Windows\System32\dpfj.dll",
    r"dpfj.dll",
]


class WindowsDigitalPersonaAdapter(FingerprintDevice):
    """
    Windows Native Adapter for DigitalPersona U.are.U 4500 and 5000 Series readers.
    Binds directly to dpfpdd.dll and dpfj.dll using ctypes.
    """

    def __init__(self, custom_lib_path: Optional[str] = None):
        self._custom_lib_path = custom_lib_path
        self._dpfpdd_dll = None
        self._dpfj_dll = None
        self._initialized = False
        self._device_handle = None
        self._active_device_name: Optional[str] = None

    @property
    def is_mock(self) -> bool:
        return False

    def get_sdk_info(self) -> Dict[str, str]:
        return {
            "adapter_type": "Windows Native C DLL Adapter (ctypes)",
            "os": "Windows",
            "dpfpdd_loaded": str(self._dpfpdd_dll is not None),
            "dpfj_loaded": str(self._dpfj_dll is not None),
            "device_open": str(self._device_handle is not None),
            "active_device": str(self._active_device_name or "None"),
        }

    def _locate_dll(self, dll_name: str, fallback_paths: List[str]) -> Optional[str]:
        if self._custom_lib_path and os.path.exists(os.path.join(self._custom_lib_path, dll_name)):
            return os.path.join(self._custom_lib_path, dll_name)
        for p in fallback_paths:
            if os.path.isfile(p):
                return p
        # Try system load
        try:
            ctypes.cdll.LoadLibrary(dll_name)
            return dll_name
        except Exception:
            return None

    def initialize(self) -> bool:
        dpfpdd_path = self._locate_dll("dpfpdd.dll", DEFAULT_WINDOWS_DLL_PATHS)
        dpfj_path = self._locate_dll("dpfj.dll", DEFAULT_WINDOWS_DPFJ_PATHS)

        if not dpfpdd_path or not dpfj_path:
            missing = []
            if not dpfpdd_path:
                missing.append("dpfpdd.dll (Device Driver DLL)")
            if not dpfj_path:
                missing.append("dpfj.dll (Feature Extraction & Matching DLL)")
            err_msg = (
                f"DigitalPersona Windows SDK DLLs not found: {', '.join(missing)}. "
                "Please install the official DigitalPersona U.are.U SDK for Windows and drivers."
            )
            logger.error(err_msg)
            raise SDKNotLoadedError(err_msg)

        try:
            self._dpfpdd_dll = ctypes.cdll.LoadLibrary(dpfpdd_path)
            self._dpfj_dll = ctypes.cdll.LoadLibrary(dpfj_path)

            self._dpfpdd_dll.dpfpdd_init.restype = ctypes.c_int
            self._dpfpdd_dll.dpfpdd_init.argtypes = []
            res = self._dpfpdd_dll.dpfpdd_init()
            if res != DpfpddStatus.DPFPDD_SUCCESS:
                raise DeviceCommunicationError(f"dpfpdd_init failed: 0x{res:x}")

            if hasattr(self._dpfj_dll, "dpfj_init"):
                self._dpfj_dll.dpfj_init.restype = ctypes.c_int
                self._dpfj_dll.dpfj_init.argtypes = []
                self._dpfj_dll.dpfj_init()

            self._initialized = True
            logger.info("Windows DigitalPersona SDK successfully initialized.")
            return True
        except Exception as e:
            logger.exception("Failed to initialize Windows DigitalPersona DLLs.")
            raise SDKNotLoadedError(f"Windows Native SDK load failure: {e}")

    def detect_device(self) -> List[DeviceInfo]:
        if not self._initialized:
            self.initialize()

        class DPFPDD_DEV_DESCR(ctypes.Structure):
            _fields_ = [
                ("vendor_name", ctypes.c_char * 256),
                ("product_name", ctypes.c_char * 256),
                ("serial_num", ctypes.c_char * 256),
            ]

        class DPFPDD_DEV_INFO(ctypes.Structure):
            _fields_ = [
                ("size", ctypes.c_uint),
                ("name", ctypes.c_char * 1024),
                ("descr", DPFPDD_DEV_DESCR),
                ("modality", ctypes.c_int),
                ("technology", ctypes.c_int),
            ]

        dev_count = ctypes.c_uint(0)
        self._dpfpdd_dll.dpfpdd_query_devices.restype = ctypes.c_int
        self._dpfpdd_dll.dpfpdd_query_devices.argtypes = [
            ctypes.POINTER(ctypes.c_uint),
            ctypes.c_void_p,
        ]
        res = self._dpfpdd_dll.dpfpdd_query_devices(ctypes.byref(dev_count), None)
        if res != DpfpddStatus.DPFPDD_SUCCESS and res != DpfpddStatus.DPFPDD_E_MORE_DATA:
            return []

        if dev_count.value == 0:
            return []

        dev_array = (DPFPDD_DEV_INFO * dev_count.value)()
        for d in dev_array:
            d.size = ctypes.sizeof(DPFPDD_DEV_INFO)

        res = self._dpfpdd_dll.dpfpdd_query_devices(
            ctypes.byref(dev_count), ctypes.cast(dev_array, ctypes.c_void_p)
        )
        if res != DpfpddStatus.DPFPDD_SUCCESS:
            return []

        devices = []
        for i in range(dev_count.value):
            d = dev_array[i]
            devices.append(
                DeviceInfo(
                    device_id=d.name.decode("utf-8", errors="replace"),
                    product_name=d.descr.product_name.decode("utf-8", errors="replace") or "DigitalPersona Reader",
                    vendor_name=d.descr.vendor_name.decode("utf-8", errors="replace") or "DigitalPersona / HID Global",
                    serial_number=d.descr.serial_num.decode("utf-8", errors="replace") or "N/A",
                    modality="Optical",
                    is_supported=True,
                )
            )
        return devices

    def connect(self, device_id: Optional[str] = None) -> bool:
        if not self._initialized:
            self.initialize()

        devices = self.detect_device()
        if not devices:
            raise ScannerNotFoundError("No DigitalPersona scanner connected.")

        target = device_id or devices[0].device_id
        self._dpfpdd_dll.dpfpdd_open.restype = ctypes.c_int
        self._dpfpdd_dll.dpfpdd_open.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_void_p)]

        dev_handle = ctypes.c_void_p()
        res = self._dpfpdd_dll.dpfpdd_open(target.encode("utf-8"), ctypes.byref(dev_handle))
        if res != DpfpddStatus.DPFPDD_SUCCESS:
            raise DeviceCommunicationError(f"Failed to open scanner handle (0x{res:x})")

        self._device_handle = dev_handle
        self._active_device_name = target
        return True

    def disconnect(self) -> None:
        if self._device_handle and self._dpfpdd_dll:
            self._dpfpdd_dll.dpfpdd_close.restype = ctypes.c_int
            self._dpfpdd_dll.dpfpdd_close.argtypes = [ctypes.c_void_p]
            self._dpfpdd_dll.dpfpdd_close(self._device_handle)
            self._device_handle = None
            self._active_device_name = None

    def get_status(self) -> DeviceStatus:
        if not self._device_handle:
            return DeviceStatus(False, False, False, 0x15, "Disconnected")

        class DPFPDD_DEV_STATUS(ctypes.Structure):
            _fields_ = [
                ("size", ctypes.c_uint),
                ("status", ctypes.c_int),
                ("finger_detected", ctypes.c_int),
                ("data", ctypes.c_ubyte * 16),
            ]

        status = DPFPDD_DEV_STATUS()
        status.size = ctypes.sizeof(DPFPDD_DEV_STATUS)
        self._dpfpdd_dll.dpfpdd_get_device_status.restype = ctypes.c_int
        self._dpfpdd_dll.dpfpdd_get_device_status.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(DPFPDD_DEV_STATUS),
        ]
        res = self._dpfpdd_dll.dpfpdd_get_device_status(self._device_handle, ctypes.byref(status))
        if res != DpfpddStatus.DPFPDD_SUCCESS:
            return DeviceStatus(False, False, False, res, f"Error: 0x{res:x}")

        return DeviceStatus(
            is_connected=True,
            is_busy=(status.status == 1),
            finger_detected=(status.finger_detected != 0),
            error_code=0,
            status_message="Ready",
        )

    def capture_fingerprint(self, timeout_ms: int = 5000) -> CaptureResult:
        if not self._device_handle:
            raise ScannerNotFoundError("Scanner not connected.")

        class DPFPDD_CAPTURE_PARAM(ctypes.Structure):
            _fields_ = [
                ("size", ctypes.c_uint),
                ("image_fmt", ctypes.c_int),
                ("image_proc", ctypes.c_int),
                ("image_res", ctypes.c_uint),
            ]

        class DPFPDD_IMAGE_INFO(ctypes.Structure):
            _fields_ = [
                ("size", ctypes.c_uint),
                ("width", ctypes.c_uint),
                ("height", ctypes.c_uint),
                ("res", ctypes.c_uint),
                ("bpp", ctypes.c_uint),
            ]

        class DPFPDD_CAPTURE_RESULT(ctypes.Structure):
            _fields_ = [
                ("size", ctypes.c_uint),
                ("success", ctypes.c_int),
                ("quality", ctypes.c_int),
                ("score", ctypes.c_uint),
                ("info", DPFPDD_IMAGE_INFO),
            ]

        param = DPFPDD_CAPTURE_PARAM()
        param.size = ctypes.sizeof(DPFPDD_CAPTURE_PARAM)
        param.image_fmt = 0
        param.image_proc = 0
        param.image_res = 500

        result = DPFPDD_CAPTURE_RESULT()
        result.size = ctypes.sizeof(DPFPDD_CAPTURE_RESULT)
        result.info.size = ctypes.sizeof(DPFPDD_IMAGE_INFO)

        max_buffer_size = 1024 * 1024
        img_buffer = (ctypes.c_ubyte * max_buffer_size)()
        img_size = ctypes.c_uint(max_buffer_size)

        self._dpfpdd_dll.dpfpdd_capture.restype = ctypes.c_int
        self._dpfpdd_dll.dpfpdd_capture.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(DPFPDD_CAPTURE_PARAM),
            ctypes.c_uint,
            ctypes.POINTER(DPFPDD_CAPTURE_RESULT),
            ctypes.POINTER(ctypes.c_uint),
            ctypes.POINTER(ctypes.c_ubyte),
        ]

        ret = self._dpfpdd_dll.dpfpdd_capture(
            self._device_handle,
            ctypes.byref(param),
            ctypes.c_uint(timeout_ms),
            ctypes.byref(result),
            ctypes.byref(img_size),
            img_buffer,
        )

        if ret != DpfpddStatus.DPFPDD_SUCCESS:
            if ret == DpfpddStatus.DPFPDD_E_FAILURE or result.quality == DpQuality.DPFPDD_QUALITY_TIMED_OUT:
                raise CaptureTimeoutError(f"Capture timed out ({timeout_ms}ms).")
            raise DeviceCommunicationError(f"Hardware capture error: 0x{ret:x}")

        if result.success == 0:
            quality_desc = DpQuality(result.quality).name if result.quality in DpQuality.__members__.values() else "UNKNOWN"
            raise CaptureQualityError(f"Capture failed quality assessment: {quality_desc}")

        raw_bytes = bytes(img_buffer[: img_size.value])

        fmd_bytes = None
        try:
            fmd_buf = (ctypes.c_ubyte * 4096)()
            fmd_size = ctypes.c_uint(4096)
            self._dpfj_dll.dpfj_create_fmd_from_raw.restype = ctypes.c_int
            self._dpfj_dll.dpfj_create_fmd_from_raw.argtypes = [
                ctypes.POINTER(ctypes.c_ubyte),
                ctypes.c_uint,
                ctypes.c_uint,
                ctypes.c_uint,
                ctypes.c_uint,
                ctypes.c_uint,
                ctypes.c_uint,
                ctypes.c_uint,
                ctypes.POINTER(ctypes.c_ubyte),
                ctypes.POINTER(ctypes.c_uint),
            ]
            fmd_res = self._dpfj_dll.dpfj_create_fmd_from_raw(
                img_buffer,
                img_size.value,
                result.info.width,
                result.info.height,
                result.info.res,
                0,
                0,
                DpfjFmdFormat.DPFJ_FMD_DP_PRE_REG_FEATURES,
                fmd_buf,
                ctypes.byref(fmd_size),
            )
            if fmd_res == DpfjStatus.DPFJ_SUCCESS:
                fmd_bytes = bytes(fmd_buf[: fmd_size.value])
        except Exception as e:
            logger.warning(f"Windows FMD extraction notice: {e}")

        return CaptureResult(
            success=True,
            quality=result.quality,
            quality_name="GOOD" if result.quality == 0 else f"QUALITY_{result.quality}",
            score=int(result.score) if result.score > 0 else 90,
            width=result.info.width,
            height=result.info.height,
            dpi=result.info.res,
            raw_image_data=raw_bytes,
            fmd_candidate=fmd_bytes,
        )

    def extract_template(self, sample: CaptureResult) -> TemplateResult:
        if sample.fmd_candidate:
            return TemplateResult(
                success=True,
                fmd_bytes=sample.fmd_candidate,
                format=DpfjFmdFormat.DPFJ_FMD_DP_PRE_REG_FEATURES,
                view_count=1,
                size_bytes=len(sample.fmd_candidate),
            )
        raise CaptureQualityError("Sample has no valid minutiae features.")

    def enroll_fingerprint(self, samples: List[CaptureResult]) -> EnrollmentResult:
        valid_samples = [s for s in samples if s.success and s.fmd_candidate]
        if len(valid_samples) < 4:
            return EnrollmentResult(
                success=False,
                enrolled_fmd=None,
                samples_required=4,
                samples_collected=len(valid_samples),
                quality_score=0,
                error_message=f"DigitalPersona enrollment requires 4 samples (received {len(valid_samples)}).",
            )

        self._dpfj_dll.dpfj_start_enrollment.restype = ctypes.c_int
        self._dpfj_dll.dpfj_start_enrollment.argtypes = [ctypes.c_uint]
        self._dpfj_dll.dpfj_start_enrollment(DpfjFmdFormat.DPFJ_FMD_DP_REG_FEATURES)

        for s in valid_samples[:4]:
            fmd_arr = (ctypes.c_ubyte * len(s.fmd_candidate)).from_buffer_copy(s.fmd_candidate)
            self._dpfj_dll.dpfj_add_to_enrollment.restype = ctypes.c_int
            self._dpfj_dll.dpfj_add_to_enrollment.argtypes = [
                ctypes.c_uint,
                ctypes.POINTER(ctypes.c_ubyte),
                ctypes.c_uint,
                ctypes.c_uint,
            ]
            self._dpfj_dll.dpfj_add_to_enrollment(
                DpfjFmdFormat.DPFJ_FMD_DP_PRE_REG_FEATURES,
                fmd_arr,
                len(s.fmd_candidate),
                0,
            )

        enrolled_buf = (ctypes.c_ubyte * 4096)()
        enrolled_size = ctypes.c_uint(4096)
        self._dpfj_dll.dpfj_create_enrollment_fmd.restype = ctypes.c_int
        self._dpfj_dll.dpfj_create_enrollment_fmd.argtypes = [
            ctypes.POINTER(ctypes.c_ubyte),
            ctypes.POINTER(ctypes.c_uint),
        ]
        ret = self._dpfj_dll.dpfj_create_enrollment_fmd(enrolled_buf, ctypes.byref(enrolled_size))
        if ret != DpfjStatus.DPFJ_SUCCESS:
            return EnrollmentResult(
                success=False,
                enrolled_fmd=None,
                samples_required=4,
                samples_collected=len(valid_samples),
                quality_score=0,
                error_message=f"dpfj_create_enrollment_fmd failed: 0x{ret:x}",
            )

        enrolled_bytes = bytes(enrolled_buf[: enrolled_size.value])
        avg_score = sum(s.score for s in valid_samples) // len(valid_samples)
        return EnrollmentResult(
            success=True,
            enrolled_fmd=enrolled_bytes,
            samples_required=4,
            samples_collected=len(valid_samples),
            quality_score=avg_score,
        )

    def verify_fingerprint(
        self, candidate_template: bytes, reference_template: bytes, far_threshold: Optional[int] = None
    ) -> VerificationResult:
        threshold = far_threshold or 21474
        score = ctypes.c_uint(DPFJ_PROBABILITY_ONE)

        cand_arr = (ctypes.c_ubyte * len(candidate_template)).from_buffer_copy(candidate_template)
        ref_arr = (ctypes.c_ubyte * len(reference_template)).from_buffer_copy(reference_template)

        self._dpfj_dll.dpfj_compare.restype = ctypes.c_int
        self._dpfj_dll.dpfj_compare.argtypes = [
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_ubyte),
            ctypes.c_uint,
            ctypes.c_uint,
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_ubyte),
            ctypes.c_uint,
            ctypes.c_uint,
            ctypes.POINTER(ctypes.c_uint),
        ]

        ret = self._dpfj_dll.dpfj_compare(
            DpfjFmdFormat.DPFJ_FMD_DP_PRE_REG_FEATURES,
            cand_arr,
            len(candidate_template),
            0,
            DpfjFmdFormat.DPFJ_FMD_DP_REG_FEATURES,
            ref_arr,
            len(reference_template),
            0,
            ctypes.byref(score),
        )

        if ret != DpfjStatus.DPFJ_SUCCESS:
            return VerificationResult(False, DPFJ_PROBABILITY_ONE, 1.0, 0.0)

        dissimilarity = score.value
        matched = dissimilarity < threshold
        confidence = max(0.0, min(100.0, (1.0 - (dissimilarity / DPFJ_PROBABILITY_ONE)) * 100))
        return VerificationResult(
            matched=matched,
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
        import time
        t0 = time.time()
        threshold = far_threshold or 21474
        candidates: List[IdentificationCandidate] = []

        for student_key, ref_fmd in gallery.items():
            res = self.verify_fingerprint(candidate_template, ref_fmd, threshold)
            if res.matched:
                parts = student_key.split(":")
                std_id = parts[0]
                finger_name = parts[1] if len(parts) > 1 else "Unknown"
                candidates.append(
                    IdentificationCandidate(
                        student_id=std_id,
                        finger=finger_name,
                        dissimilarity_score=res.dissimilarity_score,
                        confidence_percentage=res.confidence_percentage,
                    )
                )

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
