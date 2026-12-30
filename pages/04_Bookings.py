from datetime import date,datetime,time
import pandas as pd
import streamlit as st
from sqlalchemy import select,func
from core.authentication import require_login
from core.database import db_session,Patient,Doctor,TestCatalog,Booking,BookingDetail,Sample,Billing,AuditLog
from core.ui import page_header

user=require_login(["Administrator","Receptionist","Lab Technician"])
page_header("Test bookings","Create a patient test order and automatically open its sample and invoice records.",user["role"])

if user["role"] in ("Administrator","Receptionist"):
    with st.expander("＋ Create test booking",expanded=True):
        with db_session() as s:
            patients=s.scalars(select(Patient).where(Patient.active.is_(True)).order_by(Patient.full_name)).all()
            doctors=s.scalars(select(Doctor).where(Doctor.active.is_(True)).order_by(Doctor.full_name)).all()
            tests=s.scalars(select(TestCatalog).where(TestCatalog.active.is_(True)).order_by(TestCatalog.name)).all()
        if not patients or not tests:
            st.warning("Add an active patient and active test catalog entries before creating a booking.")
        else:
            patient_map={p.id:p for p in patients};doctor_map={d.id:d for d in doctors};test_map={t.id:t for t in tests}
            with st.form("booking_create"):
                c1,c2,c3=st.columns(3)
                patient_id=c1.selectbox("Patient *",list(patient_map),format_func=lambda i:f"{patient_map[i].patient_code} · {patient_map[i].full_name}")
                doctor_id=c2.selectbox("Referring doctor",[None]+list(doctor_map),format_func=lambda i:"Not specified" if i is None else f"{doctor_map[i].full_name} · {doctor_map[i].specialty}")
                priority=c3.selectbox("Priority",["Routine","Urgent","STAT"])
                selected_tests=st.multiselect("Tests *",list(test_map),format_func=lambda i:f"{test_map[i].name} · ₹{test_map[i].price:,.0f}")
                c4,c5=st.columns(2);book_date=c4.date_input("Booking date",value=date.today());book_time=c5.time_input("Booking time",value=datetime.now().time().replace(second=0,microsecond=0))
                discount=c4.number_input("Discount (₹)",min_value=0.0,step=50.0)
                specimen=c5.selectbox("Specimen type",["Blood","Serum","Urine","Swab","Other"])
                notes=st.text_area("Order notes")
                submit=st.form_submit_button("Create booking, sample & invoice",type="primary")
            if submit:
                if not selected_tests: st.error("Select at least one test.")
                else:
                    subtotal=sum(test_map[i].price for i in selected_tests)
                    if discount>subtotal: st.error("Discount cannot exceed the subtotal.")
                    else:
                        with db_session() as s:
                            bnum=(s.scalar(select(func.max(Booking.id))) or 0)+1
                            booking=Booking(booking_code=f"BK-{date.today().year}-{bnum:06d}",patient_id=patient_id,doctor_id=doctor_id,booked_at=datetime.combine(book_date,book_time),status="Booked",priority=priority,notes=notes.strip())
                            s.add(booking);s.flush()
                            for tid in selected_tests: s.add(BookingDetail(booking_id=booking.id,test_id=tid,price=test_map[tid].price))
                            s.flush()
                            snum=(s.scalar(select(func.max(Sample.id))) or 0)+1
                            s.add(Sample(sample_code=f"SP-{date.today().year}-{snum:06d}",booking_id=booking.id,collected_at=datetime.combine(book_date,book_time),status="Collected",specimen_type=specimen))
                            invnum=(s.scalar(select(func.max(Billing.id))) or 0)+1
                            total=round(subtotal-float(discount),2)
                            s.add(Billing(invoice_code=f"INV-{date.today().year}-{invnum:06d}",booking_id=booking.id,subtotal=subtotal,discount=float(discount),total=total,paid_amount=0,status="Pending"))
                            s.add(AuditLog(user_id=user["id"],action="BOOKING_CREATED",entity="booking",entity_id=str(booking.id),detail=booking.booking_code))
                            created=booking.booking_code
                        st.success(f"Booking {created} created. Sample and invoice are ready.");st.rerun()

st.markdown("#### Booking register")
f1,f2=st.columns([1,1]); status_filter=f1.selectbox("Status",["All","Booked","In Progress","Completed","Cancelled"]); search=f2.text_input("Search booking / patient")
with db_session() as s:
    query=select(Booking,Patient.full_name,Patient.patient_code,Doctor.full_name.label("doctor_name"),Sample.sample_code,Sample.status.label("sample_status"),Billing.invoice_code,Billing.status.label("payment_status")).join(Patient,Patient.id==Booking.patient_id).outerjoin(Doctor,Doctor.id==Booking.doctor_id).outerjoin(Sample,Sample.booking_id==Booking.id).outerjoin(Billing,Billing.booking_id==Booking.id).order_by(Booking.booked_at.desc())
    rows=s.execute(query).all()
data=[]
for b,pname,pcode,doctor,sample_code,sample_status,invoice,pay_status in rows:
    if status_filter!="All" and b.status!=status_filter: continue
    if search and search.lower() not in f"{b.booking_code} {pname} {pcode}".lower(): continue
    data.append({"Booking ID":b.booking_code,"Patient":pname,"Patient ID":pcode,"Doctor":doctor or "—","Date":b.booked_at.strftime("%Y-%m-%d %H:%M"),"Priority":b.priority,"Booking status":b.status,"Sample ID":sample_code or "—","Sample status":sample_status or "—","Payment":pay_status or "—"})
df=pd.DataFrame(data)
st.dataframe(df,width="stretch",hide_index=True)
st.download_button("⬇ Download booking CSV",df.to_csv(index=False).encode("utf-8-sig"),"pathoinsight_bookings.csv","text/csv",disabled=df.empty)
