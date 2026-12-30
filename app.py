import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sqlalchemy import select, func
from datetime import date, datetime, timedelta

from core.authentication import account_count, current_user, login_form, setup_admin_form
from core.database import init_db, db_session, Patient, Doctor, TestCatalog, Booking, BookingDetail, Sample, TestResult, LabReport, Billing, Payment
from core.ui import apply_styles, page_header

st.set_page_config(page_title="PathoInsight · Lab Intelligence", page_icon="🧪", layout="wide", initial_sidebar_state="expanded")

try:
    init_db()
except Exception as exc:
    st.error("Unable to connect to the configured database.")
    st.code(str(exc))
    st.info("The default is a local SQLite database. For MySQL, configure DATABASE_URL in .env using the setup guide.")
    st.stop()

apply_styles()
user=current_user()
if not account_count():
    st.markdown("<div style='padding:2rem 0 .8rem'><div style='color:#3269e8;font-weight:800;letter-spacing:2px;font-size:.76rem'>PATHOLOGY LAB MANAGEMENT + ANALYTICS</div><h1 style='font-size:2.55rem;margin:.4rem 0;color:#182844'>Welcome to PathoInsight</h1><p style='color:#72809a'>Create the secure first administrator account to open your lab workspace.</p></div>",unsafe_allow_html=True)
    c1,c2=st.columns([1.1,.9],gap="large")
    with c1:
        setup_admin_form()
    with c2:
        st.markdown("""<div style='min-height:300px;background:linear-gradient(145deg,#eef5ff,#f8fbff);border:1px solid #dce8fa;border-radius:22px;padding:2rem;display:grid;place-items:center;text-align:center'><svg width='300' height='210' viewBox='0 0 300 210' role='img' aria-label='Laboratory illustration'><rect x='30' y='30' width='240' height='150' rx='22' fill='#fff' stroke='#d9e5f6' stroke-width='3'/><rect x='53' y='52' width='78' height='95' rx='12' fill='#eef4ff'/><path d='M73 68h38M82 68v27l-18 33q-4 9 7 9h43q11 0 7-9l-18-33V68' fill='none' stroke='#3979ee' stroke-width='5' stroke-linejoin='round'/><path d='M72 116q23-12 45 0l8 13q3 7-7 7H72q-10 0-6-8z' fill='#80d8ca'/><rect x='153' y='55' width='92' height='18' rx='9' fill='#eaf1ff'/><rect x='153' y='88' width='72' height='10' rx='5' fill='#dbe7f8'/><rect x='153' y='107' width='88' height='10' rx='5' fill='#dbe7f8'/><rect x='153' y='126' width='60' height='10' rx='5' fill='#dbe7f8'/><circle cx='226' cy='145' r='15' fill='#e9faf5'/><path d='M219 145l5 5 9-11' fill='none' stroke='#40ad96' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'/></svg><div style='font-weight:750;color:#203458;font-size:1.1rem'>Your lab workspace starts here</div><div style='color:#71809a;font-size:.85rem'>Patients · Samples · Results · Insights</div></div>""",unsafe_allow_html=True)
    st.stop()

if not user:
    st.markdown("<div style='padding:2rem 0 .8rem'><div style='color:#3269e8;font-weight:800;letter-spacing:2px;font-size:.76rem'>PATHOLOGY LAB MANAGEMENT + ANALYTICS</div><h1 style='font-size:2.55rem;margin:.4rem 0;color:#182844'>Lab operations, in clear view.</h1><p style='color:#72809a'>Sign in to the synthetic demo workspace. All demo patient data is fictional.</p></div>",unsafe_allow_html=True)
    col1,col2=st.columns([.85,1.15],gap="large")
    with col1:
        login_form()
        st.caption("Initial setup was completed already. Ask your workspace administrator for access.")
    with col2:
        st.markdown("### Built for a modern diagnostic lab")
        st.write("Follow a sample from registration through result verification, report delivery and payment reconciliation.")
        st.info("PathoInsight is a college project demo. Reference intervals and all lab workflows must be reviewed by authorized personnel before real clinical use.")
    st.stop()

if user["role"] not in ("Administrator","Receptionist","Lab Technician"):
    st.error("Unknown role. Contact your administrator.")
    st.stop()

page_header("Laboratory overview", "A real-time snapshot of lab operations, patient activity and revenue.", user["role"])
with st.container():
    f1,f2,f3=st.columns([1,1,2])
    with f1: start=st.date_input("From",value=date.today()-timedelta(days=180),key="dash_start")
    with f2: end=st.date_input("To",value=date.today(),key="dash_end")
    with f3: st.caption("Date filter applies to bookings, throughput, turnaround time and collected revenue.")
if start>end:
    st.error("Start date must be before the end date."); st.stop()

with db_session() as s:
    total_patients=s.scalar(select(func.count(Patient.id))) or 0
    total_doctors=s.scalar(select(func.count(Doctor.id)).where(Doctor.active.is_(True))) or 0
    tests_performed=s.scalar(select(func.count(TestResult.id)).join(BookingDetail).join(Booking).where(Booking.booked_at>=datetime.combine(start,datetime.min.time()),Booking.booked_at<datetime.combine(end+timedelta(days=1),datetime.min.time()))) or 0
    completed_reports=s.scalar(select(func.count(LabReport.id)).join(Booking).where(LabReport.report_status=="Verified",Booking.booked_at>=datetime.combine(start,datetime.min.time()),Booking.booked_at<datetime.combine(end+timedelta(days=1),datetime.min.time()))) or 0
    pending_reports=s.scalar(select(func.count(LabReport.id)).join(Booking).where(LabReport.report_status!="Verified",Booking.booked_at>=datetime.combine(start,datetime.min.time()),Booking.booked_at<datetime.combine(end+timedelta(days=1),datetime.min.time()))) or 0
    revenue=float(s.scalar(select(func.coalesce(func.sum(Payment.amount),0)).join(Billing).join(Booking).where(Booking.booked_at>=datetime.combine(start,datetime.min.time()),Booking.booked_at<datetime.combine(end+timedelta(days=1),datetime.min.time()))) or 0)
    pending=float(s.scalar(select(func.coalesce(func.sum(Billing.total-Billing.paid_amount),0)).where(Billing.status!="Paid")) or 0)
    bookings=s.scalars(select(Booking).where(Booking.booked_at>=datetime.combine(start,datetime.min.time()),Booking.booked_at<datetime.combine(end+timedelta(days=1),datetime.min.time()))).all()
    booking_ids=[b.id for b in bookings]
    samples=s.scalars(select(Sample).where(Sample.booking_id.in_(booking_ids))).all() if booking_ids else []
    tats=[(sample.processed_at-sample.collected_at).total_seconds()/3600 for sample in samples if sample.processed_at and sample.collected_at]
    avg_tat=sum(tats)/len(tats) if tats else 0
    status_counts={status:sum(1 for b in bookings if b.status==status) for status in ["Booked","In Progress","Completed","Cancelled"]}
    month_rows=[]
    for i in range(11,-1,-1):
        m=(end.replace(day=1)-timedelta(days=i*30)).replace(day=1)
        count=sum(1 for b in bookings if b.booked_at.year==m.year and b.booked_at.month==m.month)
        month_rows.append({"Month":m.strftime("%b %y"),"Bookings":count})
    top_test_rows=s.execute(select(TestCatalog.name,func.count(BookingDetail.id).label("count")).join(BookingDetail,BookingDetail.test_id==TestCatalog.id).join(Booking,Booking.id==BookingDetail.booking_id).where(Booking.booked_at>=datetime.combine(start,datetime.min.time()),Booking.booked_at<datetime.combine(end+timedelta(days=1),datetime.min.time())).group_by(TestCatalog.name).order_by(func.count(BookingDetail.id).desc()).limit(5)).all()
    doctor_rows=s.execute(select(Doctor.full_name,func.count(Booking.id).label("count")).outerjoin(Booking,Booking.doctor_id==Doctor.id).group_by(Doctor.full_name).order_by(func.count(Booking.id).desc()).limit(5)).all()

k1,k2,k3,k4=st.columns(4)
k1.metric("Registered patients",f"{total_patients:,}",help="Synthetic demo patients; all are fictional")
k2.metric("Tests performed",f"{tests_performed:,}",help=f"Test results recorded between {start} and {end}")
k3.metric("Doctors",f"{total_doctors:,}")
k4.metric("Revenue collected",f"₹{revenue:,.0f}")
k5,k6,k7,k8=st.columns(4)
k5.metric("Pending payments",f"₹{pending:,.0f}")
k6.metric("Verified reports",f"{completed_reports:,}")
k7.metric("Reports needing review",f"{pending_reports:,}")
k8.metric("Average TAT",f"{avg_tat:.1f} hrs",help="Collection-to-processing time in recorded samples")

left,right=st.columns([1.75,1],gap="medium")
with left:
    st.markdown("#### 📈 Lab activity")
    df=pd.DataFrame(month_rows)
    fig=px.line(df,x="Month",y="Bookings",markers=True,line_shape="spline",color_discrete_sequence=["#3478f6"])
    fig.update_layout(height=325,margin=dict(l=5,r=12,t=15,b=5),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color="#71809a",xaxis_title=None,yaxis_title="Bookings",showlegend=False)
    fig.update_traces(line_width=3,marker_size=7,fill="tozeroy",fillcolor="rgba(52,120,246,.08)")
    fig.update_yaxes(gridcolor="#e8edf5",zeroline=False)
    fig.update_xaxes(showgrid=False)
    st.plotly_chart(fig,width="stretch")
with right:
    st.markdown("#### 🧪 Lab test status")
    status_colors={"Booked":"#f3c75b","In Progress":"#5792f4","Completed":"#48c5a0","Cancelled":"#e78a8a"}
    total_status=max(sum(status_counts.values()),1)
    for status,count in status_counts.items():
        pct=count/total_status
        st.markdown(f"<div style='display:flex;justify-content:space-between;margin:19px 0 6px;font-size:.83rem'><b>{status}</b><span style='color:#8491a7'>{count} · {pct:.0%}</span></div><div style='height:8px;background:#e9edf4;border-radius:8px;overflow:hidden'><div style='width:{pct*100:.1f}%;height:100%;background:{status_colors[status]};border-radius:8px'></div></div>",unsafe_allow_html=True)
    st.caption(f"{sum(status_counts.values()):,} bookings in the selected date range")

c1,c2=st.columns(2,gap="medium")
with c1:
    st.markdown("#### 🧫 Most requested tests")
    if top_test_rows:
        fig=px.pie(names=[r[0] for r in top_test_rows],values=[r[1] for r in top_test_rows],hole=.62,color_discrete_sequence=["#5f86f5","#bd68df","#47c7a1","#66bce6","#f4a94a"])
        fig.update_layout(height=300,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)",legend_title=None)
        st.plotly_chart(fig,width="stretch")
    else: st.info("No tests in the selected date range.")
with c2:
    st.markdown("#### 🩺 Doctor-wise bookings")
    if doctor_rows:
        docdf=pd.DataFrame([{"Doctor":r[0],"Bookings":r[1]} for r in doctor_rows])
        fig=px.bar(docdf,x="Bookings",y="Doctor",orientation="h",color="Bookings",color_continuous_scale=["#bcd0ff","#376ff0"])
        fig.update_layout(height=300,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",coloraxis_showscale=False)
        fig.update_yaxes(autorange="reversed",title=None);fig.update_xaxes(title=None,gridcolor="#edf1f7")
        st.plotly_chart(fig,width="stretch")
    else: st.info("No doctor booking data available.")

st.caption("All records in the included database are synthetic demonstration data. Reference intervals and medical decisions require authorized laboratory review.")
