PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 20


def validate_new_password(value, *, label="Mật khẩu"):
    if not isinstance(value, str) or not PASSWORD_MIN_LENGTH <= len(value) <= PASSWORD_MAX_LENGTH:
        raise ValueError(f"{label} phải có từ {PASSWORD_MIN_LENGTH} đến {PASSWORD_MAX_LENGTH} ký tự.")
    return value