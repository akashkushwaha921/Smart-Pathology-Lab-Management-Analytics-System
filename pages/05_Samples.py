import pandas as pd
import streamlit as st
from sqlalchemy import select
from core.authentication import require_login
from core.database import db_session,Sample,Booking,Patient,AuditLog
from core.ui import page_header

user=require_login(["Administrator","Lab Technician"])
page_header("Sample tracking","Track collection and processing status with traceable sample IDs.",user["role"])
with db_session() as s:
    rows=s.execute(select(Sample,Booking.booking_code,Patient.full_name,Patient.patient_code,Booking.status).join(Booking,Booking.id==Sample.booking_id).join(Patient,Patient.id==Booking.patient_id).order_by(Sample.id.desc())).all()
df=pd.DataFrame([{"Sample ID":x.sample_code,"Booking":code,"Patient":name,"Patient ID":pid,"Specimen":x.specimen_type,"Collected":x.collected_at.strftime("%Y-%m-%d %H:%M") if x.collected_at else "—","Processed":x.processed_at.strftime("%Y-%m-%d %H:%M") if x.processed_at else "—","Sample status":x.status,"Booking status":booking_status,"Rejection reason":x.rejection_reason or "—"} for x,code,name,pid,booking_status in rows])
st.dataframe(df,width="stretch",hide_index=True)
if rows:
    options={x.id:x for x,*_ in rows}
    st.markdown("#### Update sample status")
    sample_id=st.selectbox("Sample",list(options),format_func=lambda i:f"{options[i].sample_code} · {next(name for x,code,name,pid,bs in rows if x.id==i)}")
    chosen=options[sample_id]
    with st.form("sample_update"):
        c1,c2=st.columns(2);status=c1.selectbox("Status",["Collected","Processing","Completed","Rejected"],index=["Collected","Processing","Completed","Rejected"].index(chosen.status))
        specimen=c2.selectbox("Specimen type",["Blood","Serum","Urine","Swab","Other"],index=["Blood","Serum","Urine","Swab","Other"].index(chosen.specimen_type if chosen.specimen_type in ["Blood","Serum","Urine","Swab","Other"] else "Other"))
        reason=st.text_input("Rejection reason (required if Rejected)",value=chosen.rejection_reason or "")
        submit=st.form_submit_button("Save sample update",type="primary")
    if submit:
        if status=="Rejected" and not reason.strip(): st.error("Please enter the rejection reason.")
        else:
            from datetime import datetime
            with db_session() as s:
                sample=s.get(Sample,sample_id);sample.status=status;sample.specimen_type=specimen;sample.rejection_reason=reason.strip() if status=="Rejected" else ""
                if status=="Processing" and not sample.processed_at: sample.processed_at=datetime.now()
                booking=s.get(Booking,sample.booking_id)
                if status in ("Processing","Completed","Rejected"): booking.status="In Progress"
                elif status=="Collected": booking.status="Booked"
                s.add(AuditLog(user_id=user["id"],action="SAMPLE_STATUS_UPDATED",entity="sample",entity_id=str(sample.id),detail=f"{sample.sample_code}: {status}"))
            st.success("Sample status saved.");st.rerun()
else: st.info("No samples yet. Create a booking to start sample tracking.")
