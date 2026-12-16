"""
DigitalPersona Bridge - Cryptographic Security Subsystem
Provides AES-256-GCM authenticated encryption for biometric templates and credentials.
"""
import os
import sys
import secrets
import base64
import logging
from pathlib import Path
from typing import Optional, Tuple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

from app.core.exceptions import SecurityError, DecryptionError

logger = logging.getLogger("DPBridge.Crypto")


class BiometricCrypto:
    """
    Handles authenticated encryption (AES-256-GCM) for biometric templates at rest.
    Prevents template tampering, replay attacks, and unauthorized extraction.
    """

    KEY_LENGTH_BYTES = 32  # 256 bits
    NONCE_LENGTH_BYTES = 12  # 96 bits recommended for AES-GCM
    KDF_SALT_LENGTH_BYTES = 16
    PBKDF2_ITERATIONS = 200_000

    def __init__(self, key_file_path: Optional[Path] = None, env_key: Optional[str] = None):
        self._key_file_path = key_file_path or (Path.home() / ".digitalpersona-bridge" / ".master.key")
        self._env_key = env_key
        self._master_key: bytes = self._load_or_generate_key()
        self._aesgcm = AESGCM(self._master_key)

    def _load_or_generate_key(self) -> bytes:
        """Loads master key from environment, keyfile, or generates a new one with strict permissions."""
        # 1. Environment variable
        if self._env_key:
            try:
                raw_key = base64.b64decode(self._env_key)
                if len(raw_key) == self.KEY_LENGTH_BYTES:
                    logger.info("Loaded master cryptographic key from environment variable.")
                    return raw_key
            except Exception as e:
                logger.warning(f"Failed to decode key from environment variable: {e}")

        # 2. Key file on disk
        if self._key_file_path.exists():
            try:
                with open(self._key_file_path, "rb") as f:
                    raw_key = f.read().strip()
                if len(raw_key) == self.KEY_LENGTH_BYTES:
                    return raw_key
                # If stored as base64
                decoded = base64.b64decode(raw_key)
                if len(decoded) == self.KEY_LENGTH_BYTES:
                    return decoded
            except Exception as e:
                logger.error(f"Error reading master key file: {e}")

        # 3. Generate new random 256-bit key
        logger.warning(f"Generating new AES-256 master cryptographic key at: {self._key_file_path}")
        new_key = secrets.token_bytes(self.KEY_LENGTH_BYTES)

        try:
            self._key_file_path.parent.mkdir(parents=True, exist_ok=True)
            # Write with restricted file permissions (owner read/write only)
            flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
            mode = 0o600  # Owner RW only on POSIX
            fd = os.open(str(self._key_file_path), flags, mode)
            with os.fdopen(fd, "wb") as f:
                f.write(new_key)

            if not sys.platform.startswith("win32"):
                try:
                    os.chmod(self._key_file_path, 0o600)
                except Exception:
                    pass
            logger.info("Master cryptographic key persisted with protected permissions.")
        except Exception as e:
            logger.exception("Failed to persist master key to filesystem.")
            raise SecurityError(f"Cannot secure key file: {e}")

        return new_key

    def encrypt_template(self, template_bytes: bytes, associated_data: Optional[bytes] = None) -> bytes:
        """
        Encrypts biometric template bytes with AES-256-GCM.
        Returns: Nonce (12 bytes) + Ciphertext + Auth Tag (16 bytes).
        """
        if not template_bytes:
            raise SecurityError("Cannot encrypt empty biometric template.")

        nonce = secrets.token_bytes(self.NONCE_LENGTH_BYTES)
        try:
            # AESGCM automatically appends 16-byte authentication tag to ciphertext
            ciphertext = self._aesgcm.encrypt(nonce, template_bytes, associated_data)
            return nonce + ciphertext
        except Exception as e:
            logger.error("Template encryption failed.")
            raise SecurityError(f"Encryption error: {e}")

    def decrypt_template(self, encrypted_payload: bytes, associated_data: Optional[bytes] = None) -> bytes:
        """
        Decrypts biometric template bytes and validates integrity tag.
        Raises DecryptionError if the template has been tampered with or corrupted.
        """
        if len(encrypted_payload) < (self.NONCE_LENGTH_BYTES + 16):
            raise DecryptionError("Encrypted payload length is invalid or truncated.")

        nonce = encrypted_payload[: self.NONCE_LENGTH_BYTES]
        ciphertext = encrypted_payload[self.NONCE_LENGTH_BYTES :]

        try:
            decrypted = self._aesgcm.decrypt(nonce, ciphertext, associated_data)
            return decrypted
        except Exception as e:
            logger.error("Template decryption or integrity verification failed.")
            raise DecryptionError("Biometric template integrity check failed (possible tampering or wrong key).")


# Global module singleton helper
_crypto_instance: Optional[BiometricCrypto] = None


def get_crypto_service() -> BiometricCrypto:
    global _crypto_instance
    if _crypto_instance is None:
        from app.core.config import config
        _crypto_instance = BiometricCrypto(
            key_file_path=config.key_file_path,
            env_key=config.ENCRYPTION_KEY_ENV,
        )
    return _crypto_instance
