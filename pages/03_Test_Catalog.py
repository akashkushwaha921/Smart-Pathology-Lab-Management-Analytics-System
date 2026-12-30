import pandas as pd
import streamlit as st
from sqlalchemy import select
from core.authentication import require_login
from core.database import db_session,TestCatalog,AuditLog
from core.ui import page_header
from utils.validators import positive_amount

user=require_login(["Administrator","Receptionist","Lab Technician"])
page_header("Test catalog","Configure services, price, turnaround targets and lab-approved reference text.",user["role"])
if user["role"]=="Administrator":
    with st.expander("＋ Add a test",expanded=False):
        with st.form("test_create",clear_on_submit=True):
            c1,c2,c3=st.columns(3);code=c1.text_input("Code *");name=c2.text_input("Test name *");category=c3.text_input("Category")
            c4,c5,c6=st.columns(3);price=c4.number_input("Price (₹)",min_value=0.0,step=50.0);tat=c5.number_input("Turnaround (hours)",min_value=1,value=24);unit=c6.text_input("Default unit")
            reference=st.text_input("Reference interval / notes",placeholder="Configure and verify locally with authorized laboratory personnel")
            add=st.form_submit_button("Add to catalog",type="primary")
        if add:
            if not code.strip() or not name.strip(): st.error("Test code and name are required.")
            else:
                duplicate=False
                with db_session() as s:
                    duplicate=bool(s.scalar(select(TestCatalog.id).where(TestCatalog.code==code.strip().upper())))
                    if not duplicate:
                        t=TestCatalog(code=code.strip().upper(),name=name.strip(),category=category.strip() or "General",price=float(price),turnaround_hours=int(tat),unit=unit.strip(),reference_range=reference.strip() or "Configure with authorized laboratory personnel")
                        s.add(t);s.flush();s.add(AuditLog(user_id=user["id"],action="TEST_CREATED",entity="test",entity_id=str(t.id),detail=t.name))
                if duplicate: st.error("That test code already exists.")
                else: st.success("Test added to catalog.");st.rerun()

with db_session() as s:
    tests=s.scalars(select(TestCatalog).order_by(TestCatalog.category,TestCatalog.name)).all()
st.markdown(f"**{len(tests)} tests** · update rates or deactivate a test without deleting historical bookings.")
df=pd.DataFrame([{"Code":t.code,"Test":t.name,"Category":t.category,"Price (₹)":t.price,"TAT (h)":t.turnaround_hours,"Unit":t.unit,"Reference text":t.reference_range,"Active":t.active} for t in tests])
st.dataframe(df,width="stretch",hide_index=True)
if user["role"]=="Administrator" and tests:
    st.markdown("#### Edit test details")
    test_id=st.selectbox("Select test",[t.id for t in tests],format_func=lambda i:next(f"{t.code} · {t.name}" for t in tests if t.id==i))
    current=next(t for t in tests if t.id==test_id)
    with st.form("test_update"):
        a,b,c=st.columns(3);edit_name=a.text_input("Test name",current.name);edit_category=b.text_input("Category",current.category);edit_price=c.number_input("Price (₹)",min_value=0.0,value=float(current.price),step=50.0)
        d,e,f=st.columns(3);edit_tat=d.number_input("Turnaround hours",min_value=1,value=int(current.turnaround_hours));edit_unit=e.text_input("Unit",current.unit);active=f.checkbox("Available for booking",current.active)
        edit_ref=st.text_input("Reference text",current.reference_range)
        save=st.form_submit_button("Save catalog update")
    if save:
        with db_session() as s:
            t=s.get(TestCatalog,test_id);t.name=edit_name.strip();t.category=edit_category.strip();t.price=float(edit_price);t.turnaround_hours=int(edit_tat);t.unit=edit_unit.strip();t.reference_range=edit_ref.strip();t.active=active
            s.add(AuditLog(user_id=user["id"],action="TEST_UPDATED",entity="test",entity_id=str(t.id),detail=t.name))
        st.success("Catalog updated.");st.rerun()
st.warning("Reference ranges shown in the demo are placeholders. Configure and verify all ranges with authorized laboratory personnel. The application does not diagnose or prescribe.")
