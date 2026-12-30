from datetime import datetime
from pathlib import Path
import pandas as pd
import streamlit as st
from sqlalchemy import select
from core.authentication import require_login
from core.config import DATA_DIR
from core.database import db_session,LabReport,Booking,Patient,Doctor,BookingDetail,TestCatalog,TestResult,AuditLog
from core.ui import page_header
from utils.report_generator import build_report

user=require_login(["Administrator","Receptionist","Lab Technician"])
page_header("Reports & delivery","Generate a PDF only after every result in a booking has been independently verified.",user["role"])
with db_session() as s:
    rows=s.execute(select(LabReport,Booking,Patient,Doctor).join(Booking,Booking.id==LabReport.booking_id).join(Patient,Patient.id==Booking.patient_id).outerjoin(Doctor,Doctor.id==Booking.doctor_id).order_by(Booking.booked_at.desc())).all()

report_ids={r.id:(r,b,p,d) for r,b,p,d in rows}
if rows:
    df=pd.DataFrame([{"Report ID":r.id,"Booking":b.booking_code,"Patient":p.full_name,"Patient ID":p.patient_code,"Clinician":d.full_name if d else "—","Verification":r.report_status,"Delivery":r.delivery_status,"Generated":r.generated_at.strftime("%Y-%m-%d %H:%M") if r.generated_at else "Not generated"} for r,b,p,d in rows])
    st.dataframe(df,width="stretch",hide_index=True)
    report_id=st.selectbox("Select report",list(report_ids),format_func=lambda i:f"{report_ids[i][1].booking_code} · {report_ids[i][2].full_name} · {report_ids[i][0].report_status}")
    report,booking,patient,doctor=report_ids[report_id]
    with db_session() as s:
        result_rows=s.execute(select(TestCatalog,TestResult).join(BookingDetail,BookingDetail.test_id==TestCatalog.id).join(TestResult,TestResult.booking_detail_id==BookingDetail.id).where(BookingDetail.booking_id==booking.id)).all()
    all_verified=bool(result_rows) and all(r.verified_by for _,r in result_rows)
    if not all_verified or report.report_status!="Verified":
        st.warning("This report cannot be generated until all test results are entered and verified.")
    else:
        if user["role"] in ("Administrator","Lab Technician") and st.button("Generate / refresh verified PDF",type="primary"): 
            pdf=build_report(patient,booking,doctor.full_name if doctor else "",result_rows)
            export_dir=DATA_DIR/"exports"/"reports";export_dir.mkdir(parents=True,exist_ok=True)
            path=export_dir/f"{booking.booking_code}.pdf";path.write_bytes(pdf)
            with db_session() as s:
                r=s.get(LabReport,report_id);r.generated_at=datetime.now();r.pdf_path=str(path.resolve());r.report_status="Verified"
                s.add(AuditLog(user_id=user["id"],action="REPORT_GENERATED",entity="report",entity_id=str(report_id),detail=booking.booking_code))
            st.session_state[f"report_pdf_{report_id}"]=pdf
            st.success("PDF report generated.")
        pdf=st.session_state.get(f"report_pdf_{report_id}")
        if pdf is None and report.pdf_path:
            p=Path(report.pdf_path)
            if not p.is_absolute(): p=DATA_DIR.parent/p
            if p.exists(): pdf=p.read_bytes()
        if pdf:
            st.download_button("⬇ Download verified report PDF",pdf,f"{booking.booking_code}.pdf","application/pdf")
    if user["role"] in ("Administrator","Lab Technician"):
        with st.form("delivery_update"):
            delivery=st.selectbox("Report delivery status",["Not delivered","Delivered","Patient portal"],index=["Not delivered","Delivered","Patient portal"].index(report.delivery_status if report.delivery_status in ["Not delivered","Delivered","Patient portal"] else "Not delivered"))
            update=st.form_submit_button("Save delivery status")
        if update:
            with db_session() as s:
                r=s.get(LabReport,report_id);r.delivery_status=delivery;r.delivered_at=datetime.now() if delivery!="Not delivered" else None
                s.add(AuditLog(user_id=user["id"],action="REPORT_DELIVERY_UPDATED",entity="report",entity_id=str(report_id),detail=delivery))
            st.success("Report delivery status saved.");st.rerun()
else: st.info("No report records yet. Verify all results in a completed booking to make it report-ready.")

st.info("Patient reports contain sensitive laboratory data. Use appropriate access controls and secure delivery channels in a real deployment.")
