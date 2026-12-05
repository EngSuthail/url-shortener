"""Short-code generation: random 7-character Base62."""
import secrets
import string

ALPHABET = string.ascii_letters + string.digits  # a-z A-Z 0-9 = 62 characters
CODE_LENGTH = 7                                  # 62^7 ≈ 3.5 trillion codes


def generate_code() -> str:
    # secrets (not random) = unpredictable, so codes can't be guessed in order
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def is_valid_code(code: str) -> bool:
    return len(code) == CODE_LENGTH and all(c in ALPHABET for c in code)