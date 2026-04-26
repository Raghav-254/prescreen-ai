import hashlib
import hmac


def verify_signature(body: bytes, signature: str | None, secret: str) -> bool:
    """HMAC-SHA256 verification for Bolna webhooks (design_doc §3.1 N3, §8.4).

    Accepts hex-encoded signatures, optionally prefixed with 'sha256='.
    Constant-time comparison to avoid timing attacks.
    """
    if not signature:
        return False

    provided = signature.strip()
    if provided.startswith("sha256="):
        provided = provided[7:]

    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(provided, expected)
