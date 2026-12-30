import streamlit as st
from core.authentication import current_user, logout

CSS = """
<style>
:root{--pi-blue:#2563eb;--pi-ink:#17223b;--pi-muted:#70809b;--pi-line:#e8edf5;--pi-bg:#f4f7fb}
[data-testid="stAppViewContainer"]{background:linear-gradient(135deg,#f7f9fc 0%,#f2f6fb 100%);color:var(--pi-ink)}
[data-testid="stHeader"]{background:rgba(255,255,255,.78)}
[data-testid="stSidebar"]{background:#fff;border-right:1px solid var(--pi-line)}
[data-testid="stSidebar"]>div:first-child{padding-top:1.1rem}
.block-container{padding-top:1.7rem;padding-bottom:2.5rem;max-width:1500px}
[data-testid="stMetric"]{background:white;border:1px solid var(--pi-line);padding:18px 20px;border-radius:14px;box-shadow:0 7px 22px rgba(34,55,89,.045)}
[data-testid="stMetricLabel"]{color:#71809a;font-weight:600}
[data-testid="stMetricValue"]{color:#182844;font-weight:800}
.stButton>button,.stFormSubmitButton>button{border-radius:9px;border:1px solid #dce5f2;font-weight:650;min-height:2.55rem;transition:.18s}
.stButton>button:hover,.stFormSubmitButton>button:hover{border-color:#6c93f2;color:#1e57c8;transform:translateY(-1px)}
.stFormSubmitButton>button[kind="primary"],.stButton>button[kind="primary"]{background:linear-gradient(120deg,#2563eb,#4c85f5);border:0;color:#fff}
div[data-testid="stDataFrame"]{border:1px solid var(--pi-line);border-radius:12px;overflow:hidden;background:white}
[data-testid="stExpander"]{border:1px solid var(--pi-line);border-radius:11px;background:white}
.pi-brand{font:800 1.24rem/1.1 system-ui;color:#162847;letter-spacing:-.5px;padding:.35rem .15rem .15rem}
.pi-brand span{color:#3269e8}.pi-subbrand{color:#8c9ab0;font-size:.65rem;letter-spacing:1.6px;font-weight:700;padding:0 .15rem .7rem}
.pi-side-label{font-size:.62rem;color:#9aa7bb;letter-spacing:1.35px;font-weight:800;margin:.8rem 0 .35rem}
.pi-top{background:#fff;border:1px solid #e8edf5;padding:1.05rem 1.3rem;border-radius:15px;display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem;box-shadow:0 6px 18px #17223b08}
.pi-top h1{font-size:1.45rem;margin:0;color:#1a2a48;letter-spacing:-.5px}.pi-top p{margin:.25rem 0 0;color:#8290a7;font-size:.88rem}
.pi-pill{color:#2161d8;background:#edf3ff;border-radius:20px;padding:.45rem .75rem;font-size:.75rem;font-weight:700}
.pi-note{padding:.8rem 1rem;background:#eef5ff;border:1px solid #dbe8ff;color:#496386;border-radius:10px;font-size:.82rem}
[data-testid="stSidebar"] [data-testid="stPageLink"]{border-radius:9px;margin:2px 0}
[data-testid="stSidebar"] [data-testid="stPageLink"]:hover{background:#eff5ff}
</style>
"""

NAV = [
    ("LAB WORKSPACE", [
        ("app.py", "Overview", "📊"),
        ("pages/01_Patients.py", "Patient registration", "🧑‍🤝‍🧑"),
        ("pages/02_Doctors.py", "Doctors", "🩺"),
        ("pages/03_Test_Catalog.py", "Test catalog", "🧪"),
        ("pages/04_Bookings.py", "Bookings", "📋"),
        ("pages/05_Samples.py", "Sample tracking", "🧫"),
        ("pages/06_Results.py", "Test results", "🔬"),
        ("pages/08_Reports.py", "Reports", "📄"),
        ("pages/07_Billing.py", "Billing & payments", "💳"),
    ]),
    ("DATA & INSIGHTS", [
        ("pages/09_Data_Cleaning.py", "Data cleaning", "🧹"),
        ("pages/10_Analytics.py", "Analytics & EDA", "📈"),
        ("pages/11_Excel_Manager.py", "Excel import / export", "📊"),
        ("pages/12_Settings.py", "Settings & users", "⚙️"),
    ]),
]


def apply_styles():
    st.markdown(CSS, unsafe_allow_html=True)
    with st.sidebar:
        st.markdown('<div class="pi-brand"><span>✳</span> PathoInsight</div><div class="pi-subbrand">SMART LAB OPERATIONS</div>', unsafe_allow_html=True)
        for group, items in NAV:
            st.markdown(f'<div class="pi-side-label">{group}</div>',unsafe_allow_html=True)
            for path,label,icon in items:
                st.page_link(path,label=label,icon=icon)
        st.divider()
        user=current_user()
        if user:
            st.caption(f"Signed in as **{user['name']}** · {user['role']}")
            if st.button("Sign out",width="stretch"):
                logout()
        st.toggle("Dark appearance",key="dark_mode",help="Switch the dashboard to a darker palette.")
    if st.session_state.get("dark_mode"):
        st.markdown("<style>[data-testid='stAppViewContainer']{background:#101827;color:#e4ebf5}[data-testid='stSidebar']{background:#151f30}[data-testid='stMetric'],[data-testid='stExpander'],div[data-testid='stDataFrame']{background:#1b273a;border-color:#2c3a50}[data-testid='stMetricValue'],.pi-top h1{color:#edf3ff}.pi-top{background:#1b273a;border-color:#2c3a50}.pi-top p{color:#a0b0c8}.pi-brand{color:#f2f6ff}</style>",unsafe_allow_html=True)


def page_header(title, subtitle="", role_label=None):
    pill=f'<span class="pi-pill">{role_label}</span>' if role_label else ''
    st.markdown(f'<div class="pi-top"><div><h1>{title}</h1><p>{subtitle}</p></div>{pill}</div>',unsafe_allow_html=True)


def require_roles(roles=None):
    from core.authentication import require_login
    user=require_login(roles)
    apply_styles()
    return user
