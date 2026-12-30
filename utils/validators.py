import re
from datetime import date


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def valid_email(email: str) -> bool:
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", normalize_email(email)))


def valid_phone(phone: str) -> bool:
    digits=re.sub(r"\D","",phone or "")
    return not digits or 7 <= len(digits) <= 15


def valid_age(dob: date | None, today: date | None = None) -> bool:
    if dob is None:
        return True
    return dob <= (today or date.today()) and dob >= date(1900,1,1)


def positive_amount(value: float) -> bool:
    try:
        return float(value) >= 0
    except (TypeError,ValueError):
        return False


def safe_filename(name: str) -> str:
    name=re.sub(r"[^A-Za-z0-9_.-]+","_",name or "export")
    return name.strip("._") or "export"
