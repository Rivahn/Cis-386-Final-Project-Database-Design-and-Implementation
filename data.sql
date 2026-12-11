INSERT INTO Patient
(FName,LName,DOB,Gender,Phone,Email,Address,BloodType)
VALUES
('Maria','Lopez','1985-03-14','Female','989-555-0101','maria.lopez@example.com','12 Oak St','O+'),
('James','Carter','1972-11-02','Male','989-555-0102','james.carter@example.com','48 Pine Ave','A-'),
('Aisha','Khan','1999-07-23','Female','989-555-0103','aisha.khan@example.com','301 Elm Rd','B+'),
('Michael','Turner','1988-05-19','Male','989-555-0104','michael.turner@example.com','22 River Rd','AB+'),
('Emily','Davis','1994-09-11','Female','989-555-0105','emily.davis@example.com','71 Park St','O-'),
('Robert','Wilson','1978-01-30','Male','989-555-0106','robert.wilson@example.com','15 Lakeview Dr','A+'),
('Sophia','Martinez','1991-08-12','Female','989-555-0107','sophia.martinez@example.com','88 Forest Ln','B-'),
('Daniel','Johnson','1983-12-05','Male','989-555-0108','daniel.johnson@example.com','209 Hill St','O+'),
('Olivia','Brown','2000-04-27','Female','989-555-0109','olivia.brown@example.com','16 Valley Rd','AB-'),
('Ethan','Anderson','1996-06-18','Male','989-555-0110','ethan.anderson@example.com','55 Meadow Ct','A+');

INSERT INTO Staff
(Department,FName,LName,Phone,Email,HireDate,Role,Address)
VALUES
('Cardiology','Susan','Nguyen','989-555-0201','s.nguyen@qualityhc.com','2015-06-01','Doctor','5 Maple Ln'),
('Emergency','David','Brooks','989-555-0202','d.brooks@qualityhc.com','2018-09-15','Nurse','77 Birch Dr'),
('Laboratory','Priya','Patel','989-555-0203','p.patel@qualityhc.com','2020-01-20','Technician','9 Cedar Ct'),
('Reception','Sarah','Taylor','989-555-0204','s.taylor@qualityhc.com','2022-04-11','Receptionist','31 Cherry Rd'),
('Administration','John','Miller','989-555-0205','j.miller@qualityhc.com','2014-02-14','Administrator','44 Walnut St'),
('Pediatrics','Linda','Hall','989-555-0206','l.hall@qualityhc.com','2017-08-09','Doctor','12 Aspen Dr'),
('Radiology','Kevin','White','989-555-0207','k.white@qualityhc.com','2019-10-03','Technician','63 Willow St'),
('Emergency','Rachel','Green','989-555-0208','r.green@qualityhc.com','2021-05-17','Nurse','72 Elm Ave'),
('Reception','Thomas','Moore','989-555-0209','t.moore@qualityhc.com','2023-01-05','Receptionist','28 Oak Ct'),
('Administration','Karen','Scott','989-555-0210','k.scott@qualityhc.com','2016-11-21','Administrator','14 Pine Run');

INSERT INTO User_Account
(Username,Password,Role,StaffID,PatientID,LastLogin)
VALUES
('snguyen','hash1','Doctor',1,NULL,NOW()),
('dbrooks','hash2','Nurse',2,NULL,NOW()),
('ppatel','hash3','Technician',3,NULL,NOW()),
('staylor','hash4','Receptionist',4,NULL,NOW()),
('jmiller','hash5','Administrator',5,NULL,NOW()),
('lhall','hash6','Doctor',6,NULL,NOW()),
('kwhite','hash7','Technician',7,NULL,NOW()),
('rgreen','hash8','Nurse',8,NULL,NOW()),
('tmoore','hash9','Receptionist',9,NULL,NOW()),
('kscott','hash10','Administrator',10,NULL,NOW()),
('mlopez','hash11','Patient',NULL,1,NOW()),
('jcarter','hash12','Patient',NULL,2,NOW()),
('akhan','hash13','Patient',NULL,3,NOW()),
('mturner','hash14','Patient',NULL,4,NOW()),
('edavis','hash15','Patient',NULL,5,NOW()),
('rwilson','hash16','Patient',NULL,6,NOW()),
('smartinez','hash17','Patient',NULL,7,NOW()),
('djohnson','hash18','Patient',NULL,8,NOW()),
('obrown','hash19','Patient',NULL,9,NOW()),
('eanderson','hash20','Patient',NULL,10,NOW());

INSERT INTO Appointment
(PatientID,StaffID,AppointmentDate,Status,Reason)
VALUES
(1,1,'2026-12-10 09:00:00','Scheduled','Checkup'),
(2,1,'2026-12-11 10:00:00','Completed','Follow-up'),
(3,2,'2026-12-12 11:00:00','Cancelled','Flu symptoms'),
(4,1,'2026-12-13 08:30:00','Scheduled','Heart screening'),
(5,2,'2026-12-14 13:00:00','No-Show','Consultation'),
(6,6,'2026-12-15 09:15:00','Scheduled','Pediatric exam'),
(7,1,'2026-12-16 14:00:00','Completed','Blood pressure review'),
(8,8,'2026-12-17 10:45:00','Scheduled','Emergency follow-up'),
(9,6,'2026-12-18 11:30:00','Cancelled','Routine physical'),
(10,1,'2026-12-19 15:00:00','Scheduled','Annual checkup');

INSERT INTO Medical_Record
(PatientID,StaffID,VisitDate,Diagnosis,Treatment)
VALUES
(1,1,'2026-11-01','Hypertension','Medication'),
(2,1,'2026-11-02','Diabetes','Diet Plan'),
(3,2,'2026-11-03','Migraine','Pain Relief'),
(4,1,'2026-11-04','High Cholesterol','Diet Change'),
(5,2,'2026-11-05','Influenza','Rest and Fluids'),
(6,6,'2026-11-06','Asthma','Inhaler Prescription'),
(7,1,'2026-11-07','Hypertension','Lifestyle Changes'),
(8,2,'2026-11-08','Sprained Ankle','Bandaging'),
(9,6,'2026-11-09','Allergies','Antihistamines'),
(10,1,'2026-11-10','Routine Examination','No Treatment Required');

INSERT INTO Lab_Test
(PatientID,StaffID,TestName,RequestDate,ResultDate,Result,Status)
VALUES
(1,3,'CBC','2026-11-01','2026-11-02','Normal','Completed'),
(2,3,'Lipid Panel','2026-11-03','2026-11-05','Elevated LDL','Completed'),
(3,3,'Blood Sugar','2026-11-06',NULL,NULL,'Requested'),
(4,3,'Urinalysis','2026-11-07',NULL,NULL,'In Progress'),
(5,3,'COVID Test','2026-11-08','2026-11-09','Negative','Completed'),
(6,7,'Thyroid Panel','2026-11-10','2026-11-11','Normal','Completed'),
(7,7,'Liver Function','2026-11-12',NULL,NULL,'Requested'),
(8,3,'CBC','2026-11-13','2026-11-14','Mild Anemia','Completed'),
(9,7,'Allergy Test','2026-11-15',NULL,NULL,'In Progress'),
(10,3,'Blood Sugar','2026-11-16','2026-11-17','Normal','Completed');

INSERT INTO Admission
(PatientID,AdmissionDate,DischargeDate,RoomNumber,Status)
VALUES
(1,'2026-10-01 08:00:00','2026-10-04 10:00:00','101','Discharged'),
(2,'2026-10-15 09:00:00','2026-10-18 11:00:00','102','Discharged'),
(3,'2026-12-01 14:00:00',NULL,'201','Admitted'),
(4,'2026-11-20 07:00:00','2026-11-22 09:00:00','103','Discharged'),
(5,'2026-12-03 16:00:00',NULL,'202','Admitted'),
(6,'2026-09-10 11:00:00','2026-09-13 08:00:00','104','Discharged'),
(7,'2026-11-01 13:00:00','2026-11-05 09:00:00','105','Discharged'),
(8,'2026-12-04 17:00:00',NULL,'203','Admitted'),
(9,'2026-10-22 10:00:00','2026-10-24 08:30:00','106','Discharged'),
(10,'2026-12-06 12:00:00',NULL,'204','Admitted');