# Quality HealthCare - MongoDB web interface

A small Flask web app for the MongoDB part of the final project.

## Setup
1. Install MongoDB Community Server and make sure it is running (default: localhost:27017).
2. Install Python 3.9+ and run: `pip install -r requirements.txt`
3. Load sample data: `python seed.py`   (this erases the quality_healthcare database)
4. Start the app: `python app.py`
5. Open http://localhost:5000

To use another server, set `MONGO_URI` (for example a MongoDB Atlas connection string).

## Collections (database: quality_healthcare)
patients, staff, appointments, medical_records, lab_tests, admissions, user_accounts.
Allergies and immunizations are arrays inside each medical record. Other links use ObjectId references.
Sample logins all use the password `password123` (stored hashed).
