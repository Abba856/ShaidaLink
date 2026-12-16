"""
Automated Pytest Suite - Cryptographic Security Subsystem
"""
import pytest
from pathlib import Path
from app.security.crypto import BiometricCrypto
from app.core.exceptions import DecryptionError, SecurityError


def test_crypto_encryption_and_decryption(tmp_path: Path):
    key_file = tmp_path / "master.key"
    crypto = BiometricCrypto(key_file_path=key_file)

    plaintext = b"SECRET_BIOMETRIC_MINUTIAE_TEMPLATE_BYTES_12345"
    aad = b"student_101:Right Index"

    # Encrypt
    ciphertext = crypto.encrypt_template(plaintext, associated_data=aad)
    assert ciphertext != plaintext
    assert len(ciphertext) > len(plaintext)

    # Decrypt
    decrypted = crypto.decrypt_template(ciphertext, associated_data=aad)
    assert decrypted == plaintext


def test_crypto_tamper_detection(tmp_path: Path):
    key_file = tmp_path / "master.key"
    crypto = BiometricCrypto(key_file_path=key_file)

    plaintext = b"SENSITIVE_TEMPLATE_DATA"
    aad = b"student_101:Right Index"
    ciphertext = bytearray(crypto.encrypt_template(plaintext, associated_data=aad))

    # Tamper with a single byte in ciphertext
    ciphertext[-5] ^= 0xFF

    # Must raise DecryptionError because of AES-GCM authentication tag failure
    with pytest.raises(DecryptionError):
        crypto.decrypt_template(bytes(ciphertext), associated_data=aad)


def test_crypto_aad_mismatch(tmp_path: Path):
    key_file = tmp_path / "master.key"
    crypto = BiometricCrypto(key_file_path=key_file)

    plaintext = b"SENSITIVE_TEMPLATE_DATA"
    ciphertext = crypto.encrypt_template(plaintext, associated_data=b"student_A:Thumb")

    # Attempting to decrypt with different student ID (tampered binding)
    with pytest.raises(DecryptionError):
        crypto.decrypt_template(ciphertext, associated_data=b"student_B:Thumb")
