"""Security integration placeholders; no authentication is implemented yet."""


def hash_password(password: str) -> str:
    """TODO: Use a maintained password-hashing library before production."""
    raise NotImplementedError("Password hashing has not been implemented.")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """TODO: Verify a password using the selected password-hashing library."""
    raise NotImplementedError("Password verification has not been implemented.")


def create_access_token(subject: str) -> str:
    """TODO: Sign a JWT using the configured secret and expiration."""
    raise NotImplementedError("JWT creation has not been implemented.")


def verify_access_token(token: str) -> str:
    """TODO: Validate a JWT and return its subject."""
    raise NotImplementedError("JWT verification has not been implemented.")
