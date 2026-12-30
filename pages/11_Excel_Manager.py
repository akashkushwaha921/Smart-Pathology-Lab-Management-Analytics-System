import io
from datetime import date,datetime
import pandas as pd
import streamlit as st
from sqlalchemy import select,func
from core.authentication import require_login
from core.database import db_session,Patient,Booking,TestCatalog,BookingDetail,Billing,AuditLog
from core.ui import page_header
from utils.validators import valid_email,valid_phone,valid_age

user=require_login(["Administrator","Receptionist","Lab Technician"])
page_header("Excel import / export","Validate patient and test workbooks before importing; export analytics-ready tables.",user["role"])
tab_import,tab_export=st.tabs(["Import and validate","Export workbooks"])
with tab_import:
    if user["role"] not in ("Administrator","Receptionist"):
        st.info("Only administrators and receptionists can import patient records.")
    else:
        upload=st.file_uploader("Upload patient data (.xlsx or .csv)",type=["xlsx","csv"],key="patient_excel_upload")
        if upload:
            try:
                frame=pd.read_csv(upload) if upload.name.lower().endswith(".csv") else pd.read_excel(upload,engine="openpyxl")
                st.session_state["excel_import_frame"]=frame
                st.session_state["excel_import_name"]=upload.name
            except Exception as exc: st.error(f"Could not read workbook: {exc}")
        frame=st.session_state.get("excel_import_frame")
        if frame is not None:
            st.caption(f"Patient file: {st.session_state.get('excel_import_name')} · {len(frame):,} rows · {len(frame.columns)} columns")
            st.dataframe(frame.head(100),width="stretch",hide_index=True)
            columns=["(not provided)"]+list(frame.columns)
            def guess(keys):
                for col in frame.columns:
                    if str(col).strip().lower() in keys:return col
                return "(not provided)"
            c1,c2,c3=st.columns(3)
            name_col=c1.selectbox("Patient name column *",columns,index=columns.index(guess({"name","full_name","patient name","patient_name"})) if guess({"name","full_name","patient name","patient_name"}) in columns else 0)
            dob_col=c2.selectbox("Date of birth column",columns,index=columns.index(guess({"dob","date_of_birth","birth date"})) if guess({"dob","date_of_birth","birth date"}) in columns else 0)
            gender_col=c3.selectbox("Gender column",columns,index=columns.index(guess({"gender","sex"})) if guess({"gender","sex"}) in columns else 0)
            c4,c5,c6=st.columns(3)
            phone_col=c4.selectbox("Phone column",columns,index=columns.index(guess({"phone","mobile","phone_number"})) if guess({"phone","mobile","phone_number"}) in columns else 0)
            email_col=c5.selectbox("Email column",columns,index=columns.index(guess({"email","email_address"})) if guess({"email","email_address"}) in columns else 0)
            address_col=c6.selectbox("Address column",columns,index=columns.index(guess({"address","locality"})) if guess({"address","locality"}) in columns else 0)
            if name_col!="(not provided)":
                preview=frame.copy();preview["_name_norm"]=preview[name_col].fillna("").astype(str).str.strip().str.lower()
                duplicate_mask=preview["_name_norm"].duplicated(keep=False)&preview["_name_norm"].ne("")
                missing_name=preview[name_col].isna()|preview[name_col].astype(str).str.strip().eq("")
                st.metric("Rows needing review",int(duplicate_mask.sum()+missing_name.sum()))
                review=preview.loc[duplicate_mask|missing_name].drop(columns=["_name_norm"],errors="ignore")
                if not review.empty:
                    st.warning("Review duplicate names and blank names; database phone/email matches will also be skipped at import time.")
                    st.dataframe(review.head(100),width="stretch",hide_index=True)
                if st.button("Import valid non-duplicate patient rows",type="primary"):
                    created=skipped=0;issues=[]
                    with db_session() as s:
                        next_id=(s.scalar(select(func.max(Patient.id))) or 0)+1
                        for idx,row in frame.iterrows():
                            name=str(row.get(name_col," ")).strip() if pd.notna(row.get(name_col)) else ""
                            if not name: skipped+=1;continue
                            raw_phone=str(row.get(phone_col,"" )).strip() if phone_col!="(not provided)" and pd.notna(row.get(phone_col)) else ""
                            raw_email=str(row.get(email_col,"" )).strip().lower() if email_col!="(not provided)" and pd.notna(row.get(email_col)) else ""
                            if raw_phone and not valid_phone(raw_phone): skipped+=1;issues.append(f"Row {idx+2}: invalid phone");continue
                            if raw_email and not valid_email(raw_email): skipped+=1;issues.append(f"Row {idx+2}: invalid email");continue
                            duplicate=bool((raw_phone and s.scalar(select(Patient.id).where(Patient.phone==raw_phone))) or (raw_email and s.scalar(select(Patient.id).where(func.lower(Patient.email)==raw_email))))
                            if duplicate: skipped+=1;continue
                            dob=None
                            if dob_col!="(not provided)" and pd.notna(row.get(dob_col)):
                                parsed=pd.to_datetime(row[dob_col],errors="coerce")
                                if pd.isna(parsed): skipped+=1;issues.append(f"Row {idx+2}: invalid date of birth");continue
                                dob=parsed.date()
                                if not valid_age(dob): skipped+=1;issues.append(f"Row {idx+2}: date of birth outside valid range");continue
                            gender=str(row.get(gender_col,"Prefer not to say")).strip() if gender_col!="(not provided)" and pd.notna(row.get(gender_col)) else "Prefer not to say"
                            if gender not in ["Female","Male","Non-binary","Prefer not to say"]: gender="Prefer not to say"
                            address=str(row.get(address_col,"" )).strip() if address_col!="(not provided)" and pd.notna(row.get(address_col)) else ""
                            patient=Patient(patient_code=f"PT-{date.today().year}-{next_id:05d}",full_name=name,dob=dob,gender=gender,phone=raw_phone,email=raw_email,address=address)
                            s.add(patient);s.flush();s.add(AuditLog(user_id=user["id"],action="PATIENT_IMPORTED",entity="patient",entity_id=str(patient.id),detail=patient.patient_code));next_id+=1;created+=1
                    st.success(f"Imported {created} patient record(s); skipped {skipped} duplicate/invalid/blank row(s).")
                    if issues: st.dataframe(pd.DataFrame({"Validation issue":issues}),width="stretch",hide_index=True)
                    st.rerun()
            else: st.error("Select a patient name column to proceed.")

    if user["role"]=="Administrator":
        with st.expander("＋ Import test catalog from Excel / CSV",expanded=False):
            test_upload=st.file_uploader("Upload test catalog workbook",type=["xlsx","csv"],key="test_excel_upload")
            if test_upload:
                try:
                    test_frame=pd.read_csv(test_upload) if test_upload.name.lower().endswith(".csv") else pd.read_excel(test_upload,engine="openpyxl")
                    st.session_state["test_import_frame"]=test_frame
                except Exception as exc: st.error(f"Could not read test file: {exc}")
            test_frame=st.session_state.get("test_import_frame")
            if test_frame is not None:
                st.dataframe(test_frame.head(100),width="stretch",hide_index=True)
                tcols=["(not provided)"]+list(test_frame.columns)
                def tguess(keys):
                    for col in test_frame.columns:
                        if str(col).strip().lower() in keys:return col
                    return "(not provided)"
                a,b,c=st.columns(3)
                tc=a.selectbox("Test code column *",tcols,index=tcols.index(tguess({"code","test_code","test id"})) if tguess({"code","test_code","test id"}) in tcols else 0)
                tn=b.selectbox("Test name column *",tcols,index=tcols.index(tguess({"name","test_name","test"})) if tguess({"name","test_name","test"}) in tcols else 0)
                tcat=c.selectbox("Category column",tcols,index=tcols.index(tguess({"category","test_category"})) if tguess({"category","test_category"}) in tcols else 0)
                d,e,f=st.columns(3)
                tprice=d.selectbox("Price column",tcols,index=tcols.index(tguess({"price","amount","price_inr"})) if tguess({"price","amount","price_inr"}) in tcols else 0)
                ttat=e.selectbox("TAT hours column",tcols,index=tcols.index(tguess({"turnaround_hours","tat_hours","tat"})) if tguess({"turnaround_hours","tat_hours","tat"}) in tcols else 0)
                tunit=f.selectbox("Unit column",tcols,index=tcols.index(tguess({"unit","units"})) if tguess({"unit","units"}) in tcols else 0)
                tref=st.selectbox("Reference text column",tcols,index=tcols.index(tguess({"reference_range","reference","range"})) if tguess({"reference_range","reference","range"}) in tcols else 0)
                st.info("Review codes and prices before import. Reference text is informational and must be verified by authorized laboratory personnel.")
                if st.button("Import valid new tests",type="primary",disabled=tc=="(not provided)" or tn=="(not provided)"):
                    inserted=skipped=0;seen=set();issues=[]
                    with db_session() as s:
                        for idx,row in test_frame.iterrows():
                            code=str(row.get(tc,"")).strip().upper() if pd.notna(row.get(tc)) else ""
                            name=str(row.get(tn,"")).strip() if pd.notna(row.get(tn)) else ""
                            if not code or not name: skipped+=1;continue
                            if code in seen or s.scalar(select(TestCatalog.id).where(TestCatalog.code==code)):
                                skipped+=1;issues.append(f"Row {idx+2}: duplicate code {code}");continue
                            try: price=float(row[tprice]) if tprice!="(not provided)" and pd.notna(row.get(tprice)) else 0.0
                            except (TypeError,ValueError): price=-1
                            try: tat=int(float(row[ttat])) if ttat!="(not provided)" and pd.notna(row.get(ttat)) else 24
                            except (TypeError,ValueError): tat=0
                            if price<0 or tat<1: skipped+=1;issues.append(f"Row {idx+2}: price must be non-negative and TAT positive");continue
                            cat=str(row[tcat]).strip() if tcat!="(not provided)" and pd.notna(row.get(tcat)) else "General"
                            unit=str(row[tunit]).strip() if tunit!="(not provided)" and pd.notna(row.get(tunit)) else ""
                            ref=str(row[tref]).strip() if tref!="(not provided)" and pd.notna(row.get(tref)) else "Configure with authorized laboratory personnel"
                            item=TestCatalog(code=code,name=name,category=cat or "General",price=price,turnaround_hours=tat,unit=unit,reference_range=ref)
                            s.add(item);s.flush();s.add(AuditLog(user_id=user["id"],action="TEST_IMPORTED",entity="test",entity_id=str(item.id),detail=code));seen.add(code);inserted+=1
                    st.success(f"Imported {inserted} new test(s); skipped {skipped} row(s).")
                    if issues: st.dataframe(pd.DataFrame({"Import issue":issues}),width="stretch",hide_index=True)
                    st.rerun()
with tab_export:
    st.markdown("#### Build analytics-ready Excel workbook")
    with db_session() as s:
        patients=s.scalars(select(Patient).order_by(Patient.id)).all()
        bookings=s.execute(select(Booking.booking_code,Booking.booked_at,Booking.status,Booking.priority,Patient.patient_code,Patient.full_name).join(Patient,Patient.id==Booking.patient_id).order_by(Booking.booked_at.desc())).all()
        tests=s.scalars(select(TestCatalog).order_by(TestCatalog.name)).all()
        bills=s.execute(select(Billing.invoice_code,Billing.subtotal,Billing.discount,Billing.total,Billing.paid_amount,Billing.status,Booking.booking_code).join(Booking,Booking.id==Billing.booking_id)).all()
    sheets={
      "Patients":pd.DataFrame([{"patient_id":p.patient_code,"full_name":p.full_name,"dob":p.dob,"gender":p.gender,"phone":p.phone,"email":p.email,"created_at":p.created_at,"active":p.active} for p in patients]),
      "Bookings":pd.DataFrame([dict(r._mapping) for r in bookings]),
      "Tests":pd.DataFrame([{"code":t.code,"name":t.name,"category":t.category,"price":t.price,"turnaround_hours":t.turnaround_hours,"active":t.active} for t in tests]),
      "Billing":pd.DataFrame([dict(r._mapping) for r in bills]),
    }
    for name,frame in sheets.items(): st.caption(f"{name}: {len(frame):,} rows")
    output=io.BytesIO()
    with pd.ExcelWriter(output,engine="openpyxl") as writer:
        for name,frame in sheets.items(): frame.to_excel(writer,index=False,sheet_name=name)
    st.download_button("⬇ Download full Excel workbook",output.getvalue(),"pathoinsight_analytics_export.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",type="primary")
    patients_df=sheets["Patients"]
    st.download_button("⬇ Download patient CSV",patients_df.to_csv(index=False).encode("utf-8-sig"),"pathoinsight_patients_export.csv","text/csv")
