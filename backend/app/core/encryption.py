"""
Credential encryption using Fernet symmetric encryption.
Camera ONVIF passwords are encrypted at rest.
"""
import base64
import os
from cryptography.fernet import Fernet
from app.core.config import get_settings

settings = get_settings()

_fernet: Fernet = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        key = settings.CREDENTIAL_ENCRYPTION_KEY
        if not key:
            # Generate a key and warn — in production set CREDENTIAL_ENCRYPTION_KEY
            key = Fernet.generate_key().decode()
            import warnings
            warnings.warn(
                "CREDENTIAL_ENCRYPTION_KEY not set. Using ephemeral key — "
                "camera credentials will not survive restarts. Set the key in .env.",
                RuntimeWarning,
            )
        else:
            # Ensure it is valid Fernet key (32 url-safe base64 bytes)
            try:
                key = key.encode() if isinstance(key, str) else key
                # pad if needed
                Fernet(key)
            except Exception:
                key = Fernet.generate_key()
        _fernet = Fernet(key if isinstance(key, bytes) else key.encode())
    return _fernet


def encrypt_credential(plaintext: str) -> str:
    if not plaintext:
        return ""
    return _get_fernet().encrypt(plaintext.encode()).decode()


def decrypt_credential(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    try:
        return _get_fernet().decrypt(ciphertext.encode()).decode()
    except Exception:
        return ""
