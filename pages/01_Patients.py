import io
from datetime import date, datetime
import pandas as pd
import streamlit as st
from sqlalchemy import select, or_, func
from core.authentication import require_login
from core.database import db_session, Patient, Booking, Doctor, BookingDetail, TestCatalog, Sample, TestResult, Billing, AuditLog
from core.ui import page_header
from utils.validators import valid_email,valid_phone,valid_age

user=require_login(["Administrator","Receptionist","Lab Technician"])
page_header("Patient registration", "Register, search, update and review patient laboratory history.", user["role"])

with db_session() as s:
    q=select(Patient).order_by(Patient.created_at.desc())
    patients=s.scalars(q).all()
    total=len(patients)

if user["role"] in ("Administrator","Receptionist"):
    with st.expander("＋ Register a new patient",expanded=False):
        with st.form("patient_register",clear_on_submit=True):
            c1,c2,c3=st.columns(3)
            full_name=c1.text_input("Full name *")
            dob=c2.date_input("Date of birth",value=date(1990,1,1),min_value=date(1900,1,1),max_value=date.today())
            gender=c3.selectbox("Gender",["Female","Male","Non-binary","Prefer not to say"])
            c4,c5,c6=st.columns(3)
            phone=c4.text_input("Phone")
            email=c5.text_input("Email")
            address=c6.text_input("Address / locality")
            submit=st.form_submit_button("Create patient record",type="primary")
        if submit:
            errors=[]
            if not full_name.strip(): errors.append("Patient full name is required.")
            if email and not valid_email(email): errors.append("Enter a valid email address.")
            if phone and not valid_phone(phone): errors.append("Phone number should contain 7–15 digits.")
            if not valid_age(dob): errors.append("Date of birth is outside the supported range.")
            created=None
            with db_session() as s:
                if phone.strip() and s.scalar(select(Patient.id).where(Patient.phone==phone.strip())): errors.append("A patient with this phone number already exists.")
                if email.strip() and s.scalar(select(Patient.id).where(func.lower(Patient.email)==email.strip().lower())): errors.append("A patient with this email already exists.")
                if not errors:
                    next_id=(s.scalar(select(func.max(Patient.id))) or 0)+1
                    patient=Patient(patient_code=f"PT-{date.today().year}-{next_id:05d}",full_name=full_name.strip(),dob=dob,gender=gender,phone=phone.strip(),email=email.strip().lower(),address=address.strip())
                    s.add(patient);s.flush()
                    s.add(AuditLog(user_id=user["id"],action="PATIENT_CREATED",entity="patient",entity_id=str(patient.id),detail=patient.patient_code))
                    created=f"{patient.full_name} · {patient.patient_code}"
            if errors:
                for msg in errors: st.error(msg)
            elif created:
                st.success(f"Registered {created}")
                st.rerun()

st.markdown("#### Patient directory")
f1,f2,f3=st.columns([2,1,1])
query=f1.text_input("Search by name, ID, phone or email",placeholder="Start typing…")
active_filter=f2.selectbox("Record status",["All","Active","Inactive"])
gender_filter=f3.selectbox("Gender",["All","Female","Male","Non-binary","Prefer not to say"])
with db_session() as s:
    stmt=select(Patient)
    if query:
        like=f"%{query.strip()}%"
        stmt=stmt.where(or_(Patient.full_name.ilike(like),Patient.patient_code.ilike(like),Patient.phone.ilike(like),Patient.email.ilike(like)))
    if active_filter!="All": stmt=stmt.where(Patient.active.is_(active_filter=="Active"))
    if gender_filter!="All": stmt=stmt.where(Patient.gender==gender_filter)
    rows=s.scalars(stmt.order_by(Patient.created_at.desc()).limit(1000)).all()
    data=[{"Patient ID":p.patient_code,"Name":p.full_name,"DOB":p.dob,"Gender":p.gender,"Phone":p.phone,"Email":p.email,"Registered":p.created_at.strftime("%Y-%m-%d"),"Status":"Active" if p.active else "Inactive"} for p in rows]
    all_patients=s.scalars(select(Patient).order_by(Patient.full_name)).all()

df=pd.DataFrame(data)
st.caption(f"Showing {len(df):,} records · {total:,} patients in database")
st.dataframe(df,width="stretch",hide_index=True)
if not df.empty:
    b1,b2=st.columns(2)
    b1.download_button("⬇ Export CSV",df.to_csv(index=False).encode("utf-8-sig"),"pathoinsight_patients.csv","text/csv")
    out=io.BytesIO()
    with pd.ExcelWriter(out,engine="openpyxl") as writer: df.to_excel(writer,index=False,sheet_name="Patients")
    b2.download_button("⬇ Export Excel",out.getvalue(),"pathoinsight_patients.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.divider()
st.markdown("#### Update profile or view patient history")
if all_patients:
    patient_options={p.id:p for p in all_patients}
    selected_id=st.selectbox("Choose patient",list(patient_options),format_func=lambda pid:f"{patient_options[pid].patient_code} · {patient_options[pid].full_name}")
    selected=patient_options[selected_id]
    left,right=st.columns([1,1.5])
    with left:
        if user["role"] in ("Administrator","Receptionist"):
            with st.form("edit_patient"):
                e_name=st.text_input("Full name",value=selected.full_name)
                e_phone=st.text_input("Phone",value=selected.phone or "")
                e_email=st.text_input("Email",value=selected.email or "")
                e_address=st.text_input("Address",value=selected.address or "")
                e_active=st.checkbox("Active patient",value=selected.active)
                save=st.form_submit_button("Save profile",type="primary")
            if save:
                if not valid_email(e_email) and e_email: st.error("Enter a valid email address.")
                elif not valid_phone(e_phone): st.error("Enter a valid phone number.")
                else:
                    duplicate=False
                    with db_session() as s:
                        p=s.get(Patient,selected.id)
                        duplicate=bool(e_phone.strip() and s.scalar(select(Patient.id).where(Patient.id!=selected.id,Patient.phone==e_phone.strip())))
                        duplicate_email=bool(e_email.strip() and s.scalar(select(Patient.id).where(Patient.id!=selected.id,func.lower(Patient.email)==e_email.strip().lower())))
                        if not duplicate and not duplicate_email:
                            p.full_name=e_name.strip();p.phone=e_phone.strip();p.email=e_email.strip().lower();p.address=e_address.strip();p.active=e_active
                            s.add(AuditLog(user_id=user["id"],action="PATIENT_UPDATED",entity="patient",entity_id=str(p.id),detail=p.patient_code))
                    if duplicate: st.error("That phone number belongs to another patient.")
                    elif duplicate_email: st.error("That email belongs to another patient.")
                    else: st.success("Patient profile saved.");st.rerun()
    with right:
        st.markdown(f"**{selected.full_name}** · `{selected.patient_code}`")
        with db_session() as s:
            history=s.execute(select(Booking.booking_code,Booking.booked_at,Booking.status,Booking.priority,Doctor.full_name,TestCatalog.name,BookingDetail.price,Sample.status.label("sample_status"),TestResult.result_value,TestResult.unit,TestResult.flag).join(BookingDetail,BookingDetail.booking_id==Booking.id).join(TestCatalog,TestCatalog.id==BookingDetail.test_id).outerjoin(Doctor,Doctor.id==Booking.doctor_id).outerjoin(Sample,Sample.booking_id==Booking.id).outerjoin(TestResult,TestResult.booking_detail_id==BookingDetail.id).where(Booking.patient_id==selected.id).order_by(Booking.booked_at.desc())).all()
        hdf=pd.DataFrame([dict(r._mapping) for r in history])
        if hdf.empty: st.info("No bookings or test history found for this patient.")
        else: st.dataframe(hdf,width="stretch",hide_index=True)
else:
    st.info("No patient records yet. Register a patient to get started.")
