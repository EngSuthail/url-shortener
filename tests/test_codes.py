"""Unit tests: small pure functions, no app, no database."""
from app.codes import ALPHABET, CODE_LENGTH, generate_code, is_valid_code


def test_generated_code_has_right_length_and_characters():
    code = generate_code()
    assert len(code) == CODE_LENGTH == 7
    assert all(c in ALPHABET for c in code)


def test_generated_codes_are_random():
    codes = {generate_code() for _ in range(1000)}
    assert len(codes) == 1000  # 1000 draws from 3.5 trillion -> a repeat would mean a bug


def test_is_valid_code():
    assert is_valid_code("abcDEF1")
    assert not is_valid_code("abc")            # too short
    assert not is_valid_code("abcDEF12")       # too long
    assert not is_valid_code("abc-EF1")        # '-' is not Base62
    assert not is_valid_code("")