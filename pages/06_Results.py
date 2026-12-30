from datetime import datetime
import pandas as pd
import streamlit as st
from sqlalchemy import select
from core.authentication import require_login
from core.database import db_session,Booking,Patient,BookingDetail,TestCatalog,TestResult,Sample,LabReport,AuditLog
from core.ui import page_header

user=require_login(["Administrator","Lab Technician"])
page_header("Result entry & verification","Record laboratory values and maintain a separate authorization/verification step.",user["role"])
with db_session() as s:
    joined=s.execute(select(BookingDetail,Booking,Patient,TestCatalog,TestResult).join(Booking,Booking.id==BookingDetail.booking_id).join(Patient,Patient.id==Booking.patient_id).join(TestCatalog,TestCatalog.id==BookingDetail.test_id).outerjoin(TestResult,TestResult.booking_detail_id==BookingDetail.id).order_by(Booking.booked_at.desc())).all()

pending=[row for row in joined if row[4] is None]
existing=[row for row in joined if row[4] is not None]
tab1,tab2=st.tabs([f"Enter a result · {len(pending)} pending",f"Review / edit results · {len(existing)} recorded"])
with tab1:
    if pending:
        choices={row[0].id:row for row in pending}
        detail_id=st.selectbox("Booking · patient · test",list(choices),format_func=lambda i:f"{choices[i][1].booking_code} · {choices[i][2].full_name} · {choices[i][3].name}",key="pending_detail")
        detail,booking,patient,test,_=choices[detail_id]
        st.caption(f"Patient ID: {patient.patient_code} · Sample reference: configured on booking · Lab reference text: {test.reference_range}")
        with st.form("result_entry"):
            c1,c2,c3=st.columns(3);value=c1.text_input("Result value *");unit=c2.text_input("Unit",value=test.unit or "");flag=c3.selectbox("Result review annotation",["Within configured range","Review required","Critical review required","Pending review"])
            ref=st.text_input("Reference interval shown on report",value=test.reference_range or "")
            comments=st.text_area("Technical comments")
            verified=st.checkbox("Authorized reviewer has independently verified this result",value=False)
            submit=st.form_submit_button("Save result",type="primary")
        if submit:
            if not value.strip(): st.error("Result value is required.")
            else:
                with db_session() as s:
                    result=TestResult(booking_detail_id=detail_id,result_value=value.strip(),unit=unit.strip(),reference_range=ref.strip(),flag=flag,verified_by=user["name"] if verified else "",verified_at=datetime.now() if verified else None,comments=comments.strip())
                    s.add(result);s.flush()
                    current_booking=s.get(Booking,booking.id)
                    details=s.scalars(select(BookingDetail).where(BookingDetail.booking_id==booking.id)).all()
                    all_verified=True
                    for d in details:
                        r=s.scalar(select(TestResult).where(TestResult.booking_detail_id==d.id))
                        if not r or not r.verified_by: all_verified=False
                    if all_verified:
                        current_booking.status="Completed"
                        sample=s.scalar(select(Sample).where(Sample.booking_id==booking.id))
                        if sample: sample.status="Completed";sample.processed_at=sample.processed_at or datetime.now()
                        report=s.scalar(select(LabReport).where(LabReport.booking_id==booking.id))
                        if not report: s.add(LabReport(booking_id=booking.id,report_status="Verified",delivery_status="Not delivered"))
                        else: report.report_status="Verified"
                    else: current_booking.status="In Progress"
                    s.add(AuditLog(user_id=user["id"],action="TEST_RESULT_ENTERED",entity="test_result",entity_id=str(result.id),detail=f"{booking.booking_code} · {test.code}; verified={verified}"))
                st.success("Result recorded. Report verification state updated from all tests in the booking.");st.rerun()
    else: st.success("All booked tests currently have a result entry.")
with tab2:
    if existing:
        choices={row[4].id:row for row in existing}
        result_id=st.selectbox("Recorded result",list(choices),format_func=lambda i:f"{choices[i][1].booking_code} · {choices[i][2].full_name} · {choices[i][3].name}",key="existing_result")
        detail,booking,patient,test,result=choices[result_id]
        with st.form("result_edit"):
            a,b,c=st.columns(3);value=a.text_input("Result value",result.result_value);unit=b.text_input("Unit",result.unit or "");flag=c.selectbox("Review annotation",["Within configured range","Review required","Critical review required","Pending review"],index=["Within configured range","Review required","Critical review required","Pending review"].index(result.flag if result.flag in ["Within configured range","Review required","Critical review required","Pending review"] else "Pending review"))
            ref=st.text_input("Reference text",result.reference_range or "");comments=st.text_area("Technical comments",result.comments or "")
            verify=st.checkbox("Mark independently verified",value=bool(result.verified_by))
            save=st.form_submit_button("Save / verify result",type="primary")
        if save:
            with db_session() as s:
                r=s.get(TestResult,result_id);r.result_value=value.strip();r.unit=unit.strip();r.flag=flag;r.reference_range=ref.strip();r.comments=comments.strip();r.verified_by=user["name"] if verify else "";r.verified_at=datetime.now() if verify else None
                details=s.scalars(select(BookingDetail).where(BookingDetail.booking_id==booking.id)).all()
                all_verified=all((s.scalar(select(TestResult).where(TestResult.booking_detail_id==d.id)) is not None and bool(s.scalar(select(TestResult).where(TestResult.booking_detail_id==d.id)).verified_by)) for d in details)
                current_booking=s.get(Booking,booking.id)
                if all_verified:
                    current_booking.status="Completed";report=s.scalar(select(LabReport).where(LabReport.booking_id==booking.id))
                    if not report: s.add(LabReport(booking_id=booking.id,report_status="Verified",delivery_status="Not delivered"))
                    else: report.report_status="Verified"
                else: current_booking.status="In Progress"
                s.add(AuditLog(user_id=user["id"],action="TEST_RESULT_UPDATED",entity="test_result",entity_id=str(result_id),detail=f"Verified={verify}"))
            st.success("Result updated.");st.rerun()
    else: st.info("No result entries have been recorded yet.")

st.divider()
result_rows=[]
for d,b,p,t,r in joined:
    if r:
        result_rows.append({"Booking":b.booking_code,"Patient ID":p.patient_code,"Patient":p.full_name,"Test":t.name,"Result":r.result_value,"Unit":r.unit,"Reference":r.reference_range,"Annotation":r.flag,"Verification":"Verified" if r.verified_by else "Pending","Verified by":r.verified_by or "—"})
st.markdown("#### Result register")
st.dataframe(pd.DataFrame(result_rows),width="stretch",hide_index=True)
st.warning("All values and reference intervals must be reviewed by authorized laboratory personnel. Annotation labels are workflow flags, not diagnoses or treatment advice.")
