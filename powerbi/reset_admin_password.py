
import hashlib
import secrets
import getpass

from sqlalchemy import select
from core.config import DEFAULT_ADMIN_EMAIL
from core.database import db_session, User, AuditLog


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        310_000
    )
    return f"{salt.hex()}${digest.hex()}"


print("\n===== PATHOINSIGHT ADMIN PASSWORD RESET =====")

email = input(
    f"Admin email [{DEFAULT_ADMIN_EMAIL}]: "
).strip().lower() or DEFAULT_ADMIN_EMAIL

password = getpass.getpass("Enter new password (12+ characters): ")
confirm = getpass.getpass("Confirm new password: ")

if len(password) < 12:
    print("ERROR: Password must contain at least 12 characters.")
    raise SystemExit

if password != confirm:
    print("ERROR: Passwords do not match.")
    raise SystemExit

with db_session() as session:
    user = session.scalar(
        select(User).where(User.email == email)
    )

    if not user:
        print("ERROR: Admin account not found.")
        raise SystemExit

    if user.role != "Administrator":
        print("ERROR: This account is not an Administrator.")
        raise SystemExit

    user.password_hash = hash_password(password)

    if not user.active:
        choice = input(
            "Account is inactive. Reactivate it? (yes/no): "
        ).strip().lower()

        if choice != "yes":
            print("Password reset cancelled.")
            raise SystemExit

        user.active = True

    session.add(
        AuditLog(
            user_id=user.id,
            action="ADMIN_PASSWORD_RESET",
            entity="user",
            entity_id=str(user.id),
            detail="Administrator password reset"
        )
    )

print("\nSUCCESS: Admin password reset completed!")
print("Email:", email)
print("You can now sign in to PathoInsight.")
