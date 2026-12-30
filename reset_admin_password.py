
import hashlib
import secrets
import getpass

from sqlalchemy import select
from core.config import DEFAULT_ADMIN_EMAIL
from core.database import db_session, User, AuditLog


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 310_000
    )
    return f"{salt.hex()}${digest.hex()}"


print("\n===== PATHOINSIGHT ADMIN PASSWORD RESET =====")

email = input(
    f"Admin email [{DEFAULT_ADMIN_EMAIL}]: "
).strip().lower() or DEFAULT_ADMIN_EMAIL

password = getpass.getpass("New password (12+ characters): ")
confirm = getpass.getpass("Confirm password: ")

if len(password) < 12:
    raise SystemExit("Password must be at least 12 characters.")

if password != confirm:
    raise SystemExit("Passwords do not match.")

with db_session() as session:
    user = session.scalar(select(User).where(User.email == email))

    if not user:
        raise SystemExit("Admin account not found.")

    if user.role != "Administrator":
        raise SystemExit("This account is not an Administrator.")

    user.password_hash = hash_password(password)
    user.active = True

    session.add(AuditLog(
        user_id=user.id,
        action="ADMIN_PASSWORD_RESET",
        entity="user",
        entity_id=str(user.id),
        detail="Administrator password reset"
    ))

print("\nSUCCESS: Admin password reset completed!")
print("Email:", email)
