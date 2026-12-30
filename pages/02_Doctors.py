import pandas as pd
import streamlit as st
from sqlalchemy import select,func
from core.authentication import require_login
from core.database import db_session,Doctor,Booking,AuditLog
from core.ui import page_header
from utils.validators import valid_email,valid_phone

user=require_login(["Administrator","Receptionist","Lab Technician"])
page_header("Doctor directory","Manage referring clinicians and see booking volumes.",user["role"])
if user["role"]=="Administrator":
    with st.expander("＋ Add doctor",expanded=False):
        with st.form("doctor_add",clear_on_submit=True):
            c1,c2=st.columns(2); name=c1.text_input("Doctor name *"); specialty=c2.text_input("Specialty",value="Pathology")
            c3,c4=st.columns(2); email=c3.text_input("Email"); phone=c4.text_input("Phone")
            license_number=st.text_input("Registration / license number")
            save=st.form_submit_button("Save doctor",type="primary")
        if save:
            if not name.strip(): st.error("Doctor name is required.")
            elif email and not valid_email(email): st.error("Enter a valid email.")
            elif phone and not valid_phone(phone): st.error("Enter a valid phone number.")
            else:
                duplicate=False
                with db_session() as s:
                    duplicate=bool(email.strip() and s.scalar(select(Doctor.id).where(func.lower(Doctor.email)==email.strip().lower())))
                    if not duplicate:
                        doctor=Doctor(full_name=name.strip(),specialty=specialty.strip() or "General Medicine",email=email.strip().lower() or None,phone=phone.strip(),license_number=license_number.strip())
                        s.add(doctor);s.flush();s.add(AuditLog(user_id=user["id"],action="DOCTOR_CREATED",entity="doctor",entity_id=str(doctor.id),detail=doctor.full_name))
                if duplicate: st.error("That doctor email is already registered.")
                else: st.success("Doctor added.");st.rerun()

with db_session() as s:
    rows=s.execute(select(Doctor.id,Doctor.full_name,Doctor.specialty,Doctor.phone,Doctor.email,Doctor.license_number,Doctor.active,func.count(Booking.id).label("bookings")).outerjoin(Booking,Booking.doctor_id==Doctor.id).group_by(Doctor.id).order_by(Doctor.full_name)).all()
df=pd.DataFrame([dict(r._mapping) for r in rows]).rename(columns={"full_name":"Doctor","specialty":"Specialty","phone":"Phone","email":"Email","license_number":"License","active":"Active","bookings":"Bookings"})
st.dataframe(df,width="stretch",hide_index=True)

if user["role"]=="Administrator" and rows:
    st.markdown("#### Update doctor profile")
    ids=[r.id for r in rows]
    selected=st.selectbox("Doctor",ids,format_func=lambda i: next(r.full_name for r in rows if r.id==i))
    current=next(r for r in rows if r.id==selected)
    with st.form("doctor_edit"):
        c1,c2=st.columns(2); new_name=c1.text_input("Name",current.full_name); new_specialty=c2.text_input("Specialty",current.specialty or "")
        c3,c4=st.columns(2); new_phone=c3.text_input("Phone",current.phone or ""); new_email=c4.text_input("Email",current.email or "")
        new_license=st.text_input("License number",current.license_number or ""); active=st.checkbox("Active",current.active)
        save=st.form_submit_button("Update doctor")
    if save:
        if new_email and not valid_email(new_email): st.error("Invalid email.")
        elif new_phone and not valid_phone(new_phone): st.error("Invalid phone.")
        else:
            duplicate=False
            with db_session() as s:
                duplicate=bool(new_email.strip() and s.scalar(select(Doctor.id).where(Doctor.id!=selected,func.lower(Doctor.email)==new_email.strip().lower())))
                if not duplicate:
                    d=s.get(Doctor,selected);d.full_name=new_name.strip();d.specialty=new_specialty.strip();d.phone=new_phone.strip();d.email=new_email.strip().lower() or None;d.license_number=new_license.strip();d.active=active
                    s.add(AuditLog(user_id=user["id"],action="DOCTOR_UPDATED",entity="doctor",entity_id=str(d.id),detail=d.full_name))
            if duplicate: st.error("That doctor email is already registered.")
            else: st.success("Doctor profile updated.");st.rerun()
