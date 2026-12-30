from contextlib import contextmanager
from datetime import datetime, date, timedelta, timezone
from functools import lru_cache
from pathlib import Path
import random
import string

from sqlalchemy import (Boolean, Date, DateTime, Float, ForeignKey, Index, Integer,
                        String, Text, UniqueConstraint, create_engine, event, select, func)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from core.config import DATABASE_URL, DATA_DIR


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(190), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(300), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="Receptionist", index=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_code: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), index=True, nullable=False)
    dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str] = mapped_column(String(30), default="Prefer not to say")
    phone: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str] = mapped_column(String(190), default="")
    address: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False, index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Doctor(Base):
    __tablename__ = "doctors"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    specialty: Mapped[str] = mapped_column(String(120), default="General Medicine")
    phone: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str | None] = mapped_column(String(190), unique=True, nullable=True, default=None)
    license_number: Mapped[str] = mapped_column(String(80), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class TestCatalog(Base):
    __test__ = False
    __tablename__ = "tests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), default="General")
    price: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    turnaround_hours: Mapped[int] = mapped_column(Integer, default=24)
    reference_range: Mapped[str] = mapped_column(String(250), default="Configure with authorized laboratory personnel")
    unit: Mapped[str] = mapped_column(String(40), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    booking_code: Mapped[str] = mapped_column(String(35), unique=True, index=True, nullable=False)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="RESTRICT"), index=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True, index=True)
    booked_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), default="Booked", index=True)
    priority: Mapped[str] = mapped_column(String(20), default="Routine")
    notes: Mapped[str] = mapped_column(Text, default="")


class BookingDetail(Base):
    __tablename__ = "booking_details"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id", ondelete="CASCADE"), index=True)
    test_id: Mapped[int] = mapped_column(ForeignKey("tests.id", ondelete="RESTRICT"), index=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    __table_args__ = (UniqueConstraint("booking_id", "test_id", name="uq_booking_test"),)


class Sample(Base):
    __tablename__ = "samples"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sample_code: Mapped[str] = mapped_column(String(35), unique=True, index=True, nullable=False)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, index=True)
    collected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="Collected", index=True)
    rejection_reason: Mapped[str] = mapped_column(String(300), default="")
    specimen_type: Mapped[str] = mapped_column(String(80), default="Blood")


class TestResult(Base):
    __tablename__ = "test_results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    booking_detail_id: Mapped[int] = mapped_column(ForeignKey("booking_details.id", ondelete="CASCADE"), unique=True, index=True)
    result_value: Mapped[str] = mapped_column(String(250), nullable=False)
    unit: Mapped[str] = mapped_column(String(60), default="")
    reference_range: Mapped[str] = mapped_column(String(250), default="")
    flag: Mapped[str] = mapped_column(String(30), default="Pending review")
    verified_by: Mapped[str] = mapped_column(String(150), default="")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    entered_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    comments: Mapped[str] = mapped_column(Text, default="")


class LabReport(Base):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, index=True)
    report_status: Mapped[str] = mapped_column(String(30), default="Pending")
    delivery_status: Mapped[str] = mapped_column(String(30), default="Not delivered")
    generated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    pdf_path: Mapped[str] = mapped_column(String(500), default="")


class Billing(Base):
    __tablename__ = "billing"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_code: Mapped[str] = mapped_column(String(35), unique=True, index=True, nullable=False)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, index=True)
    subtotal: Mapped[float] = mapped_column(Float, nullable=False)
    discount: Mapped[float] = mapped_column(Float, default=0)
    total: Mapped[float] = mapped_column(Float, nullable=False)
    paid_amount: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(30), default="Pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    billing_id: Mapped[int] = mapped_column(ForeignKey("billing.id", ondelete="CASCADE"), index=True)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    method: Mapped[str] = mapped_column(String(40), default="Cash")
    reference: Mapped[str] = mapped_column(String(100), default="")
    paid_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity: Mapped[str] = mapped_column(String(80), default="")
    entity_id: Mapped[str] = mapped_column(String(80), default="")
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False, index=True)


@lru_cache(maxsize=1)
def get_engine():
    if DATABASE_URL.startswith("sqlite"):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        engine = create_engine(DATABASE_URL, future=True, connect_args={"check_same_thread": False})
        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection, _):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
        return engine
    return create_engine(DATABASE_URL, pool_pre_ping=True, future=True)


@lru_cache(maxsize=1)
def get_session_factory():
    return sessionmaker(bind=get_engine(), expire_on_commit=False, future=True)


@contextmanager
def db_session():
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db():
    Base.metadata.create_all(get_engine())
    seed_demo_data()


def _id(prefix: str, number: int, width: int = 6) -> str:
    return f"{prefix}-{number:0{width}d}"


def seed_demo_data():
    """Create clearly synthetic analytics data; no patient login accounts are seeded."""
    rng = random.Random(20261223)
    first_names = ["Aarav","Aditi","Kabir","Meera","Rohan","Sara","Ishaan","Nisha","Dev","Fatima","Anaya","Vikram","Tara","Neel","Pooja","Arjun","Diya","Kunal","Mira","Reyansh","Sana","Vivaan","Ira","Zoya","Manav","Kiara","Aditya","Anika","Rahul","Leela"]
    last_names = ["Sharma","Verma","Gupta","Khan","Patel","Rao","Mehta","Iyer","Singh","Das","Kapoor","Nair","Joshi","Reddy","Bose","Mishra","Ali","Chawla","Saxena","Bhat"]
    specialties = ["Pathology","Hematology","Biochemistry","Microbiology","General Medicine","Endocrinology"]
    test_specs = [
      ("CBC","Complete Blood Count","Hematology",450,8,"Configure with authorized lab personnel","panel"),
      ("FBS","Fasting Blood Sugar","Biochemistry",180,4,"Configure with authorized lab personnel","mg/dL"),
      ("LIPID","Lipid Profile","Biochemistry",750,18,"Configure with authorized lab personnel","panel"),
      ("TFT","Thyroid Profile","Immunology",850,24,"Configure with authorized lab personnel","panel"),
      ("LFT","Liver Function Test","Biochemistry",900,24,"Configure with authorized lab personnel","panel"),
      ("KFT","Kidney Function Test","Biochemistry",800,24,"Configure with authorized lab personnel","panel"),
      ("URINE","Urine Routine","Clinical Pathology",250,8,"Configure with authorized lab personnel","panel"),
      ("HBA1C","HbA1c","Biochemistry",650,24,"Configure with authorized lab personnel","%"),
      ("VITD","Vitamin D","Immunology",1200,48,"Configure with authorized lab personnel","ng/mL"),
      ("CRP","C-reactive Protein","Immunology",500,12,"Configure with authorized lab personnel","mg/L"),
      ("ESR","Erythrocyte Sedimentation Rate","Hematology",220,8,"Configure with authorized lab personnel","mm/hr"),
    ]
    with db_session() as s:
        if s.scalar(select(func.count(Patient.id))) > 0:
            return
        doctors=[]
        for i in range(8):
            email=f"doctor{i+1}@pathoinsight.demo"
            d=s.scalar(select(Doctor).where(Doctor.email==email))
            if not d:
                d=Doctor(full_name=f"Dr. {first_names[(i*3+4)%len(first_names)]} {last_names[(i*2+3)%len(last_names)]}", specialty=specialties[i%len(specialties)], phone=f"+91-98{rng.randint(10000000,99999999)}", email=email, license_number=f"LIC-DEMO-{i+101}")
                s.add(d)
            doctors.append(d)
        tests=[]
        for code,name,category,price,tat,reference,unit in test_specs:
            t=s.scalar(select(TestCatalog).where(TestCatalog.code==code))
            if not t:
                t=TestCatalog(code=code,name=name,category=category,price=price,turnaround_hours=tat,reference_range=reference,unit=unit)
                s.add(t)
            tests.append(t)
        s.flush()
        patients=[]
        base_date=date.today()
        for i in range(1,501):
            full_name=f"{first_names[(i*7)%len(first_names)]} {last_names[(i*11)%len(last_names)]}"
            age=rng.randint(1,90)
            dob=base_date-timedelta(days=age*365+rng.randint(0,364))
            p=Patient(patient_code=_id("PT",i),full_name=full_name,dob=dob,gender=rng.choice(["Female","Male","Female","Male","Non-binary","Prefer not to say"]),phone=f"+91-9{rng.randint(100000000,999999999)}",email=f"patient{i}@synthetic.pathoinsight.test",address=f"Sector {rng.randint(1,80)}, Sample City",created_at=datetime.combine(base_date-timedelta(days=rng.randint(0,730)),datetime.min.time()),active=rng.random()>.04)
            s.add(p); patients.append(p)
        s.flush()
        for i in range(1,901):
            patient=patients[rng.randrange(len(patients))]
            doctor=doctors[rng.randrange(len(doctors))]
            when=utc_now()-timedelta(days=rng.randint(0,540),hours=rng.randint(0,23))
            status=rng.choices(["Completed","In Progress","Booked","Cancelled"],[.60,.16,.20,.04])[0]
            booking=Booking(booking_code=_id("BK",i),patient_id=patient.id,doctor_id=doctor.id,booked_at=when,status=status,priority=rng.choices(["Routine","Urgent","STAT"],[.82,.14,.04])[0],notes="Synthetic demonstration booking")
            s.add(booking); s.flush()
            chosen=rng.sample(tests,k=rng.randint(1,3))
            total=0
            for test in chosen:
                s.add(BookingDetail(booking_id=booking.id,test_id=test.id,price=test.price)); total+=test.price
            sample_status={"Completed":"Completed","In Progress":"Processing","Booked":"Collected","Cancelled":"Rejected"}[status]
            s.add(Sample(sample_code=_id("SP",i),booking_id=booking.id,collected_at=when,processed_at=when+timedelta(hours=rng.randint(2,36)) if status=="Completed" else None,status=sample_status,rejection_reason="Synthetic sample rejection" if status=="Cancelled" else "",specimen_type=rng.choice(["Blood","Serum","Urine","Swab"])))
            s.flush()
            if status=="Completed":
                for test in chosen:
                    # Synthetic display values are placeholders, not clinical reference guidance.
                    val=round(rng.uniform(4.1,9.8),1) if test.code in ("FBS","CRP","ESR") else round(rng.uniform(60,150),1)
                    s.add(TestResult(booking_detail_id=s.scalar(select(BookingDetail).where(BookingDetail.booking_id==booking.id,BookingDetail.test_id==test.id)).id,result_value=str(val),unit=test.unit,reference_range=test.reference_range,flag=rng.choices(["Within configured range","Review required"],[.9,.1])[0],verified_by="Synthetic demo reviewer",verified_at=when+timedelta(hours=8),entered_at=when+timedelta(hours=6),comments="Synthetic example only"))
                s.add(LabReport(booking_id=booking.id,report_status="Verified",delivery_status="Not delivered",generated_at=None))
            subtotal=total
            discount=round(subtotal*rng.choice([0,.05,.1]),2)
            grand=round(subtotal-discount,2)
            paid=grand if status=="Completed" and rng.random()>.15 else (round(grand*.5,2) if rng.random()>.7 else 0)
            bill=Billing(invoice_code=_id("INV",i),booking_id=booking.id,subtotal=subtotal,discount=discount,total=grand,paid_amount=paid,status="Paid" if paid>=grand else "Partial" if paid>0 else "Pending",created_at=when)
            s.add(bill); s.flush()
            if paid>0:
                s.add(Payment(billing_id=bill.id,amount=paid,method=rng.choice(["Cash","UPI","Card","Bank transfer"]),reference=f"SYN-{i:05d}",paid_at=when+timedelta(hours=2)))
        s.add(AuditLog(action="DEMO_DATA_SEEDED",entity="database",detail="Generated 500 synthetic patient records and related demo lab workflows."))
