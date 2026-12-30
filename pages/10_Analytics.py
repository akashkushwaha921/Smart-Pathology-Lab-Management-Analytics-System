from datetime import date,timedelta,datetime
import os
from pathlib import Path
os.environ.setdefault("MPLCONFIGDIR",str(Path(__file__).resolve().parents[1]/"data"/"mplconfig"))
import pandas as pd
import numpy as np
import plotly.express as px
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
from sqlalchemy import select,func
from core.authentication import require_login
from core.database import db_session,Patient,Booking,BookingDetail,TestCatalog,Billing,Sample,Payment
from core.ui import page_header
from analytics.eda import descriptive_statistics,frequency_table
from analytics.profiling import summary

user=require_login(["Administrator","Receptionist","Lab Technician"])
page_header("Exploratory data analysis","Demographic, test demand, financial and operational insights from the lab database.",user["role"])
c1,c2=st.columns(2);start=c1.date_input("From",value=date.today()-timedelta(days=365),key="eda_start");end=c2.date_input("To",value=date.today(),key="eda_end")
if start>end: st.error("Start date must be on or before end date.");st.stop()
start_dt=datetime.combine(start,datetime.min.time());end_dt=datetime.combine(end+timedelta(days=1),datetime.min.time())
with db_session() as s:
    patients=s.scalars(select(Patient)).all()
    bookings=s.scalars(select(Booking).where(Booking.booked_at>=start_dt,Booking.booked_at<end_dt)).all()
    booking_ids=[b.id for b in bookings]
    details=s.execute(select(BookingDetail,TestCatalog.name,TestCatalog.category).join(TestCatalog,TestCatalog.id==BookingDetail.test_id).where(BookingDetail.booking_id.in_(booking_ids))).all() if booking_ids else []
    billings=s.execute(select(Billing,Booking.booked_at).join(Booking,Booking.id==Billing.booking_id).where(Booking.booked_at>=start_dt,Booking.booked_at<end_dt)).all()
    samples=s.execute(select(Sample,Booking.booked_at).join(Booking,Booking.id==Sample.booking_id).where(Booking.booked_at>=start_dt,Booking.booked_at<end_dt)).all()

p_df=pd.DataFrame([{"Patient ID":p.patient_code,"Age":(date.today()-p.dob).days//365 if p.dob else np.nan,"Gender":p.gender,"Registered":p.created_at,"Active":p.active} for p in patients])
b_df=pd.DataFrame([{"Booking":b.booking_code,"Booked at":b.booked_at,"Status":b.status,"Priority":b.priority,"Doctor ID":b.doctor_id} for b in bookings])
t_df=pd.DataFrame([{"Test":name,"Category":category,"Price (₹)":detail.price} for detail,name,category in details])
rev_df=pd.DataFrame([{"Date":when.date(),"Invoice":bill.invoice_code,"Total (₹)":bill.total,"Paid (₹)":bill.paid_amount,"Status":bill.status} for bill,when in billings])
tat_df=pd.DataFrame([{"TAT hours":(sample.processed_at-sample.collected_at).total_seconds()/3600,"Status":sample.status} for sample,_ in samples if sample.processed_at and sample.collected_at])

k1,k2,k3,k4=st.columns(4);k1.metric("Patients",f"{len(p_df):,}");k2.metric("Bookings in period",f"{len(b_df):,}");k3.metric("Tests ordered",f"{len(t_df):,}");k4.metric("Collected revenue",f"₹{rev_df['Paid (₹)'].sum():,.0f}" if not rev_df.empty else "₹0")
row1a,row1b=st.columns(2)
with row1a:
    st.markdown("#### Patient demographics")
    if not p_df.empty:
        fig=px.pie(p_df,names="Gender",hole=.55,color_discrete_sequence=["#4381f4","#4fc7a6","#a97ad9","#f3b45f"])
        fig.update_layout(height=310,margin=dict(l=5,r=5,t=10,b=5),paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig,width="stretch")
        age=p_df["Age"].dropna()
        if not age.empty:
            st.caption(f"Age profile: mean {age.mean():.1f} · median {age.median():.0f} · standard deviation {age.std():.1f} years")
            fig_age,ax_age=plt.subplots(figsize=(7,2.4))
            sns.histplot(age,bins=16,kde=True,color="#4381f4",ax=ax_age)
            ax_age.set_xlabel("Age (years)");ax_age.set_ylabel("Patient records");ax_age.grid(axis="y",alpha=.18)
            fig_age.tight_layout();st.pyplot(fig_age);plt.close(fig_age)
with row1b:
    st.markdown("#### Test demand")
    if not t_df.empty:
        top=t_df["Test"].value_counts().head(10).rename_axis("Test").reset_index(name="Orders")
        fig=px.bar(top,x="Orders",y="Test",orientation="h",color="Orders",color_continuous_scale=["#c7d8ff","#3274ef"])
        fig.update_layout(height=310,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",coloraxis_showscale=False)
        fig.update_yaxes(autorange="reversed",title=None);fig.update_xaxes(title=None,gridcolor="#e9edf4")
        st.plotly_chart(fig,width="stretch")
row2a,row2b=st.columns(2)
with row2a:
    st.markdown("#### Monthly revenue trend")
    if not rev_df.empty:
        monthly=rev_df.assign(Month=pd.to_datetime(rev_df["Date"]).dt.to_period("M").astype(str)).groupby("Month",as_index=False)[["Total (₹)","Paid (₹)"]].sum()
        fig=px.line(monthly,x="Month",y=["Total (₹)","Paid (₹)"],markers=True,color_discrete_sequence=["#3274ef","#45bea2"])
        fig.update_layout(height=300,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",legend_title=None)
        st.plotly_chart(fig,width="stretch")
    else: st.info("No revenue data in this period.")
with row2b:
    st.markdown("#### Payment status")
    if not rev_df.empty:
        status=rev_df["Status"].value_counts().rename_axis("Status").reset_index(name="Invoices")
        fig=px.pie(status,names="Status",values="Invoices",hole=.55,color_discrete_sequence=["#42bc98","#f2bf54","#5c92f5"])
        fig.update_layout(height=300,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig,width="stretch")
    else: st.info("No invoices in this period.")

st.markdown("#### Sample turnaround time")
if not tat_df.empty:
    c1,c2=st.columns([1,2]);c1.metric("Mean TAT",f"{tat_df['TAT hours'].mean():.1f} hours");c1.metric("Median TAT",f"{tat_df['TAT hours'].median():.1f} hours")
    fig=px.histogram(tat_df,x="TAT hours",color_discrete_sequence=["#4381f4"],nbins=20);fig.update_layout(height=260,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)")
    c2.plotly_chart(fig,width="stretch")
else: st.info("No processed samples are available for this period.")

with st.expander("Descriptive statistics & profile",expanded=False):
    st.markdown("**Numeric descriptive statistics**")
    numeric=pd.DataFrame({"Patient age":p_df["Age"] if not p_df.empty else pd.Series(dtype=float),"Invoice total":rev_df["Total (₹)"] if not rev_df.empty else pd.Series(dtype=float),"Amount paid":rev_df["Paid (₹)"] if not rev_df.empty else pd.Series(dtype=float)})
    st.dataframe(descriptive_statistics(numeric),width="stretch")
    st.markdown("**Patient table profile**")
    if not p_df.empty: st.dataframe(summary(p_df),width="stretch",hide_index=True)
    st.markdown("**Bookings by status**")
    if not b_df.empty: st.dataframe(frequency_table(b_df["Status"]),width="stretch",hide_index=True)

st.download_button("⬇ Export current booking analysis",b_df.to_csv(index=False).encode("utf-8-sig"),"pathoinsight_booking_eda.csv","text/csv")
st.caption("Statistics describe records in the local database; they are operational summaries, not clinical inference.")
