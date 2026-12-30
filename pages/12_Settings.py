import pandas as pd
import streamlit as st
from sqlalchemy import select
from sqlalchemy.engine import make_url
from core.authentication import require_login,hash_password,ROLES
from core.config import DATABASE_URL
from core.database import db_session,User,AuditLog
from core.ui import page_header
from utils.validators import valid_email

user=require_login(["Administrator"])
page_header("Settings & access control","Create team accounts, review audit activity and inspect database configuration.",user["role"])
setup,users_tab,audit_tab=st.tabs(["Workspace","User accounts","Audit log"])
with setup:
    st.markdown("#### Database connection")
    try:
        parsed=make_url(DATABASE_URL)
        st.write({"Database type":parsed.get_backend_name(),"Host":parsed.host or "Local file", "Database":parsed.database or "Configured by connection URL","Credentials": "Not displayed"})
    except Exception: st.info("Database URL is configured in the environment.")
    st.markdown("#### Access roles")
    st.write("**Administrator** · configuration, catalog, users and all operational workflows")
    st.write("**Receptionist** · patient registration, bookings, reports and billing")
    st.write("**Lab Technician** · sample processing, result entry and report workflows")
    st.info("Set DATABASE_URL in your private .env file. Never commit real credentials or patient exports to Git.")
with users_tab:
    with st.expander("＋ Create team account",expanded=False):
        with st.form("user_create",clear_on_submit=True):
            name=st.text_input("Full name");email=st.text_input("Work email");role=st.selectbox("Role",ROLES[1:]);password=st.text_input("Temporary password (12+ characters)",type="password")
            create=st.form_submit_button("Create account",type="primary")
        if create:
            if not name.strip() or not valid_email(email): st.error("Enter a name and valid email.")
            elif len(password)<12: st.error("Use a unique temporary password of at least 12 characters.")
            else:
                duplicate=False
                with db_session() as s:
                    duplicate=bool(s.scalar(select(User.id).where(User.email==email.strip().lower())))
                    if not duplicate:
                        account=User(full_name=name.strip(),email=email.strip().lower(),password_hash=hash_password(password),role=role,active=True)
                        s.add(account);s.flush();s.add(AuditLog(user_id=user["id"],action="USER_CREATED",entity="user",entity_id=str(account.id),detail=f"{role}: {email.strip().lower()}"))
                if duplicate: st.error("An account with this email already exists.")
                else: st.success("Account created. Share the temporary password over a secure channel.");st.rerun()
    with db_session() as s: accounts=s.scalars(select(User).order_by(User.role,User.full_name)).all()
    u_df=pd.DataFrame([{"Name":u.full_name,"Email":u.email,"Role":u.role,"Active":u.active,"Created":u.created_at.strftime("%Y-%m-%d")} for u in accounts])
    st.dataframe(u_df,width="stretch",hide_index=True)
    manageable=[u for u in accounts if u.id!=user["id"]]
    if manageable:
        ids=[u.id for u in manageable];by_id={u.id:u for u in manageable}
        target=st.selectbox("Account to activate/deactivate",ids,format_func=lambda i:f"{by_id[i].full_name} · {by_id[i].role} · {'Active' if by_id[i].active else 'Inactive'}")
        if st.button("Toggle selected account active status"):
            with db_session() as s:
                account=s.get(User,target);account.active=not account.active
                s.add(AuditLog(user_id=user["id"],action="USER_ACCESS_TOGGLED",entity="user",entity_id=str(target),detail=f"active={account.active}"))
            st.success("Account status updated.");st.rerun()
with audit_tab:
    with db_session() as s:
        logs=s.execute(select(AuditLog,User.full_name).outerjoin(User,User.id==AuditLog.user_id).order_by(AuditLog.created_at.desc()).limit(500)).all()
    audit=pd.DataFrame([{"When":log.created_at.strftime("%Y-%m-%d %H:%M:%S"),"Actor":actor or "System","Action":log.action,"Entity":log.entity,"Record ID":log.entity_id,"Details":log.detail} for log,actor in logs])
    st.caption(f"Most recent {len(audit)} audit events")
    st.dataframe(audit,width="stretch",hide_index=True)
    st.download_button("⬇ Export audit log",audit.to_csv(index=False).encode("utf-8-sig"),"pathoinsight_audit_log.csv","text/csv",disabled=audit.empty)
