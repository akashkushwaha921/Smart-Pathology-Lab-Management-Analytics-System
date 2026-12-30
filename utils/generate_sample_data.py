"""Generate the 500-patient synthetic demo dataset in the configured database.

This is safe to run again: once patient data exists, the seeder does not overwrite it.
Set DATABASE_URL first if you want the records in MySQL instead of SQLite.
"""
from core.database import init_db,db_session,Patient,Doctor,TestCatalog,Booking
from sqlalchemy import select,func

if __name__=="__main__":
    init_db()
    with db_session() as session:
        counts={"patients":session.scalar(select(func.count(Patient.id))),"doctors":session.scalar(select(func.count(Doctor.id))),"tests":session.scalar(select(func.count(TestCatalog.id))),"bookings":session.scalar(select(func.count(Booking.id)))}
    print("PathoInsight synthetic dataset is ready:")
    for label,count in counts.items():print(f"  {label}: {count:,}")
