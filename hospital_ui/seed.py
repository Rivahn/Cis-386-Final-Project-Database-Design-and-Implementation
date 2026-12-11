"""Fill the MongoDB database with the same sample data used for the MySQL tests.

WARNING: this deletes the existing data in the quality_healthcare database.
Run:  python seed.py
"""
from datetime import datetime as dt

from werkzeug.security import generate_password_hash

from app import COLLECTIONS, db

for name in COLLECTIONS:
    db[name].drop()

pat = db.patients.insert_many([
    dict(first_name="Maria", last_name="Lopez", dob=dt(1985, 3, 14), gender="Female",
         phone="989-555-0101", email="maria.lopez@example.com",
         address="12 Oak St, Saginaw MI", blood_type="O+"),
    dict(first_name="James", last_name="Carter", dob=dt(1972, 11, 2), gender="Male",
         phone="989-555-0102", email="james.carter@example.com",
         address="48 Pine Ave, Bay City MI", blood_type="A-"),
    dict(first_name="Aisha", last_name="Khan", dob=dt(1999, 7, 23), gender="Female",
         phone="989-555-0103", email="aisha.khan@example.com",
         address="301 Elm Rd, Midland MI", blood_type="B+"),
]).inserted_ids

stf = db.staff.insert_many([
    dict(first_name="Susan", last_name="Nguyen", department="Cardiology", role="Doctor",
         phone="989-555-0201", email="s.nguyen@qualityhc.example",
         hire_date=dt(2015, 6, 1), address="5 Maple Ln, Saginaw MI"),
    dict(first_name="David", last_name="Brooks", department="Emergency", role="Nurse",
         phone="989-555-0202", email="d.brooks@qualityhc.example",
         hire_date=dt(2018, 9, 15), address="77 Birch Dr, Saginaw MI"),
    dict(first_name="Priya", last_name="Patel", department="Laboratory", role="Technician",
         phone="989-555-0203", email="p.patel@qualityhc.example",
         hire_date=dt(2020, 1, 20), address="9 Cedar Ct, Saginaw MI"),
]).inserted_ids

pw = generate_password_hash("password123")
db.user_accounts.insert_many([
    dict(username="snguyen", password=pw, role="Doctor", staff_id=stf[0],
         patient_id=None, last_login=dt(2026, 12, 1, 8, 30)),
    dict(username="dbrooks", password=pw, role="Nurse", staff_id=stf[1],
         patient_id=None, last_login=dt(2026, 12, 2, 7, 45)),
    dict(username="mlopez", password=pw, role="Patient", staff_id=None,
         patient_id=pat[0], last_login=dt(2026, 12, 3, 19, 10)),
])

db.appointments.insert_many([
    dict(patient_id=pat[0], staff_id=stf[0], appointment_date=dt(2026, 12, 10, 9, 0),
         status="Scheduled", reason="Chest pain follow-up"),
    dict(patient_id=pat[1], staff_id=stf[0], appointment_date=dt(2026, 11, 20, 14, 0),
         status="Completed", reason="Blood pressure check"),
    dict(patient_id=pat[0], staff_id=stf[1], appointment_date=dt(2026, 11, 25, 10, 30),
         status="Cancelled", reason="Flu symptoms"),
])

db.medical_records.insert_many([
    dict(patient_id=pat[0], staff_id=stf[0], visit_date=dt(2026, 11, 1),
         diagnosis="Hypertension", treatment="Lisinopril 10mg daily",
         clinical_notes="Monitor BP weekly", allergies=["Penicillin"],
         immunizations=["Flu 2025", "Tdap 2022"]),
    dict(patient_id=pat[1], staff_id=stf[0], visit_date=dt(2026, 11, 20),
         diagnosis="Mild hypertension", treatment="Diet and exercise",
         clinical_notes="Recheck in 3 months", allergies=[],
         immunizations=["COVID-19 2025"]),
])

db.lab_tests.insert_many([
    dict(patient_id=pat[0], staff_id=stf[0], test_name="Lipid Panel",
         request_date=dt(2026, 11, 1), result_date=dt(2026, 11, 3),
         result="LDL 130 mg/dL", status="Completed"),
    dict(patient_id=pat[1], staff_id=stf[0], test_name="CBC",
         request_date=dt(2026, 11, 20), result_date=None, result=None, status="Requested"),
])

db.admissions.insert_many([
    dict(patient_id=pat[1], admission_date=dt(2026, 10, 5, 16, 0),
         discharge_date=dt(2026, 10, 8, 11, 0), room_number="204", status="Discharged"),
    dict(patient_id=pat[2], admission_date=dt(2026, 12, 4, 22, 15),
         discharge_date=None, room_number="112", status="Admitted"),
])

print({name: db[name].count_documents({}) for name in COLLECTIONS})
