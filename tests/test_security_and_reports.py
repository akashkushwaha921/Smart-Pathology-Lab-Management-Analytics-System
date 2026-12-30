from datetime import datetime
from types import SimpleNamespace
from core.authentication import hash_password,verify_password
from utils.report_generator import build_report


def test_password_hash_is_salted_and_verified():
    password="unique-demo-password-123!"
    one=hash_password(password);two=hash_password(password)
    assert one!=two
    assert verify_password(password,one)
    assert not verify_password("wrong-password",one)


def test_verified_report_generator_returns_pdf_bytes():
    patient=SimpleNamespace(full_name="Synthetic Example",patient_code="PT-DEMO-001")
    booking=SimpleNamespace(booking_code="BK-DEMO-001",booked_at=datetime(2026,1,2,9,30))
    test=SimpleNamespace(name="Synthetic test")
    result=SimpleNamespace(result_value="Demo value",unit="unit",reference_range="Locally configurable",flag="Within configured range")
    output=build_report(patient,booking,"Dr. Demo",[(test,result)])
    assert output.startswith(b"%PDF")
    assert len(output)>500
