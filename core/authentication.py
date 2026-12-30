import hashlib
import hmac
import secrets
from datetime import datetime
import streamlit as st
from sqlalchemy import select
from core.config import DEFAULT_ADMIN_EMAIL
from core.database import db_session, User, AuditLog

ROLES = ["Administrator", "Receptionist", "Lab Technician"]


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        salt_hex, digest_hex = encoded.split("$", 1)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 310_000)
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def account_count() -> int:
    with db_session() as s:
        return s.scalar(select(User.id).limit(1)) is not None


def setup_admin_form():
    st.markdown("### First-time administrator setup")
    st.info("Create the first owner account. Passwords are one-way hashed; they are never written to the project files.")
    with st.form("initial_admin"):
        name=st.text_input("Administrator name", value="PathoInsight Administrator")
        email=st.text_input("Administrator email", value=DEFAULT_ADMIN_EMAIL).strip().lower()
        password=st.text_input("Create a strong password (12+ characters)", type="password")
        confirm=st.text_input("Confirm password", type="password")
        submitted=st.form_submit_button("Create administrator", type="primary", width="stretch")
    if submitted:
        if not name.strip() or "@" not in email:
            st.error("Enter a valid administrator name and email.")
        elif len(password)<12:
            st.error("Use a unique password with at least 12 characters.")
        elif password != confirm:
            st.error("The password confirmation does not match.")
        else:
            created=None
            with db_session() as s:
                if s.scalar(select(User.id).where(User.email==email)):
                    duplicate=True
                else:
                    duplicate=False
                    user=User(full_name=name.strip(),email=email,password_hash=hash_password(password),role="Administrator",active=True)
                    s.add(user); s.flush()
                    s.add(AuditLog(user_id=user.id,action="INITIAL_ADMIN_CREATED",entity="user",entity_id=str(user.id),detail="First administrator setup"))
                    created={"id":user.id,"name":user.full_name,"email":user.email,"role":user.role}
            if duplicate:
                st.error("That email is already registered. Sign in instead.")
            elif created:
                st.session_state["user"]=created
                st.success("Admin account created. Opening your dashboard…")
                st.rerun()


def login_form():
    st.markdown("### Sign in")
    with st.form("login_form"):
        email=st.text_input("Email", value=DEFAULT_ADMIN_EMAIL).strip().lower()
        password=st.text_input("Password", type="password")
        submitted=st.form_submit_button("Sign in", type="primary", width="stretch")
    if submitted:
        logged_in=None
        with db_session() as s:
            user=s.scalar(select(User).where(User.email==email,User.active.is_(True)))
            if user and verify_password(password,user.password_hash):
                logged_in={"id":user.id,"name":user.full_name,"email":user.email,"role":user.role}
                s.add(AuditLog(user_id=user.id,action="LOGIN",entity="session",detail="Successful login"))
        if logged_in:
            st.session_state["user"]=logged_in
            st.rerun()
        st.error("Email or password is incorrect, or this account is inactive.")


def logout():
    user=st.session_state.get("user")
    if user:
        with db_session() as s:
            s.add(AuditLog(user_id=user["id"],action="LOGOUT",entity="session",detail="User signed out"))
    st.session_state.pop("user",None)
    st.rerun()


def current_user():
    return st.session_state.get("user")


def require_login(allowed_roles=None):
    user=current_user()
    if not user:
        st.warning("Please sign in from the PathoInsight home page to continue.")
        st.stop()
    if allowed_roles and user["role"] not in allowed_roles:
        st.error("Your account role does not have permission to view this module.")
        st.stop()
    return user


def log_action(user_id, action, entity="", entity_id="", detail=""):
    with db_session() as s:
        s.add(AuditLog(user_id=user_id,action=action,entity=entity,entity_id=str(entity_id),detail=detail))
