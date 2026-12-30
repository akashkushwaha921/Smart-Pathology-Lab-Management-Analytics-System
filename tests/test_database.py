from sqlalchemy import create_engine,select,func
from sqlalchemy.orm import sessionmaker
from core.database import Base,Patient,Doctor,TestCatalog,Booking,BookingDetail,Sample,Billing


def test_core_relational_workflow():
    engine=create_engine("sqlite:///:memory:",future=True)
    Base.metadata.create_all(engine)
    Session=sessionmaker(engine,expire_on_commit=False)
    with Session() as s:
        patient=Patient(patient_code="PT-TEST-1",full_name="Synthetic Example",gender="Prefer not to say")
        doctor=Doctor(full_name="Dr. Example",specialty="Pathology")
        test=TestCatalog(code="T-TEST",name="Synthetic Test",price=100,turnaround_hours=24,reference_range="Review locally")
        s.add_all([patient,doctor,test]);s.flush()
        booking=Booking(booking_code="BK-TEST-1",patient_id=patient.id,doctor_id=doctor.id)
        s.add(booking);s.flush()
        s.add(BookingDetail(booking_id=booking.id,test_id=test.id,price=100))
        s.add(Sample(sample_code="SP-TEST-1",booking_id=booking.id,status="Collected"))
        s.add(Billing(invoice_code="INV-TEST-1",booking_id=booking.id,subtotal=100,total=100,status="Pending"))
        s.commit()
        assert s.scalar(select(func.count(Booking.id)))==1
        assert s.scalar(select(func.count(Sample.id)))==1
        assert s.scalar(select(func.count(Billing.id)))==1
    engine.dispose()
