import io
import pandas as pd
import streamlit as st
from sqlalchemy import select
from core.authentication import require_login
from core.database import db_session,Billing,Booking,Patient,Payment,AuditLog
from core.ui import page_header

user=require_login(["Administrator","Receptionist"])
page_header("Billing & payments","Review invoices, record collections and reconcile outstanding balances.",user["role"])
with db_session() as s:
    rows=s.execute(select(Billing,Booking.booking_code,Booking.booked_at,Patient.full_name,Patient.patient_code).join(Booking,Booking.id==Billing.booking_id).join(Patient,Patient.id==Booking.patient_id).order_by(Billing.created_at.desc())).all()

if rows:
    options={b.id:(b,code,when,name,pid) for b,code,when,name,pid in rows}
    pending=[b.id for b,*_ in rows if b.status!="Paid"]
    with st.expander("＋ Record a payment",expanded=bool(pending)):
        if pending:
            billing_id=st.selectbox("Invoice",pending,format_func=lambda i:f"{options[i][0].invoice_code} · {options[i][3]} · due ₹{options[i][0].total-options[i][0].paid_amount:,.2f}")
            bill=options[billing_id][0];balance=max(0,round(bill.total-bill.paid_amount,2))
            with st.form("payment_add"):
                amount=st.number_input("Amount received (₹)",min_value=.01,max_value=float(max(balance,.01)),value=float(max(balance,.01)),step=50.0)
                method=st.selectbox("Method",["Cash","UPI","Card","Bank transfer","Insurance","Other"])
                reference=st.text_input("Transaction reference")
                submit=st.form_submit_button("Save payment",type="primary")
            if submit:
                if amount>balance+.001: st.error("Payment cannot exceed the outstanding balance.")
                else:
                    from datetime import datetime
                    with db_session() as s:
                        b=s.get(Billing,billing_id);b.paid_amount=round(b.paid_amount+float(amount),2);b.status="Paid" if b.paid_amount>=b.total-.001 else "Partial"
                        p=Payment(billing_id=b.id,amount=float(amount),method=method,reference=reference.strip());s.add(p);s.flush()
                        s.add(AuditLog(user_id=user["id"],action="PAYMENT_RECORDED",entity="payment",entity_id=str(p.id),detail=f"{b.invoice_code} ₹{amount:.2f}"))
                    st.success("Payment posted to invoice.");st.rerun()
        else: st.success("All invoices are fully paid.")

st.markdown("#### Invoice register")
search=st.text_input("Search invoice, patient or booking")
records=[]
for b,code,when,name,pid in rows:
    if search and search.lower() not in f"{b.invoice_code} {name} {code} {pid}".lower(): continue
    records.append({"Invoice":b.invoice_code,"Booking":code,"Patient":name,"Patient ID":pid,"Created":b.created_at.strftime("%Y-%m-%d"),"Subtotal (₹)":b.subtotal,"Discount (₹)":b.discount,"Invoice total (₹)":b.total,"Paid (₹)":b.paid_amount,"Due (₹)":max(0,b.total-b.paid_amount),"Status":b.status})
df=pd.DataFrame(records)
st.dataframe(df,width="stretch",hide_index=True)
st.download_button("⬇ Export billing CSV",df.to_csv(index=False).encode("utf-8-sig"),"pathoinsight_billing.csv","text/csv",disabled=df.empty)

st.markdown("#### Payment history")
with db_session() as s:
    payments=s.execute(select(Payment, Billing.invoice_code,Patient.full_name).join(Billing, Billing.id==Payment.billing_id).join(Booking,Booking.id==Billing.booking_id).join(Patient,Patient.id==Booking.patient_id).order_by(Payment.paid_at.desc()).limit(1000)).all()
pdf=pd.DataFrame([{"Date":p.paid_at.strftime("%Y-%m-%d %H:%M"),"Invoice":invoice,"Patient":patient,"Amount (₹)":p.amount,"Method":p.method,"Reference":p.reference} for p,invoice,patient in payments])
st.dataframe(pdf,width="stretch",hide_index=True)
