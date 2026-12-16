"""
DigitalPersona Bridge - Custom Exceptions
"""


class DPBridgeException(Exception):
    """Base exception for all DigitalPersona Bridge errors."""
    def __init__(self, message: str, details: str = ""):
        super().__init__(message)
        self.message = message
        self.details = details

    def __str__(self):
        if self.details:
            return f"{self.message} (Details: {self.details})"
        return self.message


# Hardware Exceptions
class HardwareError(DPBridgeException):
    """Base class for hardware-related exceptions."""
    pass


class SDKNotLoadedError(HardwareError):
    """Raised when the official DigitalPersona native SDK libraries cannot be located or loaded."""
    pass


class ScannerNotFoundError(HardwareError):
    """Raised when no compatible DigitalPersona scanner is detected on the system."""
    pass


class DeviceCommunicationError(HardwareError):
    """Raised when communication with the scanner fails (USB drop, firmware error)."""
    pass


class CaptureTimeoutError(HardwareError):
    """Raised when fingerprint scan times out waiting for finger placement."""
    pass


class CaptureQualityError(HardwareError):
    """Raised when the captured fingerprint sample does not meet minimum quality criteria."""
    pass


# Biometric Exceptions
class BiometricError(DPBridgeException):
    """Base class for biometric feature extraction and matching errors."""
    pass


class TemplateExtractionError(BiometricError):
    """Raised when minutiae feature extraction fails from a raw image."""
    pass


class EnrollmentIncompleteError(BiometricError):
    """Raised when not enough samples are provided to complete enrollment."""
    pass


class DuplicateFingerprintError(BiometricError):
    """Raised when enrolling a finger that is already registered to another student or finger."""
    pass


class VerificationFailedError(BiometricError):
    """Raised when 1:1 fingerprint verification fails."""
    pass


class TemplateCorruptedError(BiometricError):
    """Raised when a stored biometric template is corrupted or cannot be parsed."""
    pass


# Database Exceptions
class DatabaseError(DPBridgeException):
    """Base class for local database operations."""
    pass


class RecordNotFoundError(DatabaseError):
    """Raised when a queried student, template, or log record is not found."""
    pass


class DuplicateRecordError(DatabaseError):
    """Raised when attempting to insert a record violating a unique constraint."""
    pass


# Security Exceptions
class SecurityError(DPBridgeException):
    """Base class for cryptographic and key management errors."""
    pass


class DecryptionError(SecurityError):
    """Raised when an encrypted biometric template cannot be decrypted."""
    pass


# API / Synchronization Exceptions
class SyncError(DPBridgeException):
    """Base class for remote REST API and synchronization errors."""
    pass


class APIConnectionError(SyncError):
    """Raised when network or HTTP server connection fails."""
    pass


class APIAuthenticationError(SyncError):
    """Raised when the API returns 401 or 403 authorization failures."""
    pass
