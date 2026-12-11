CREATE DATABASE quality_healthcare;
USE quality_healthcare;


CREATE TABLE Patient (
	PatientID INT AUTO_INCREMENT PRIMARY KEY,
	FName VARCHAR(50) NOT NULL,
	LName VARCHAR(50) NOT NULL,
	DOB DATE NOT NULL,
	Gender ENUM('Male','Female','Other'),
	Phone VARCHAR(20),
	Email VARCHAR(100) UNIQUE,
	Address VARCHAR(200),
	BloodType ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-')
);


CREATE TABLE Staff (
	StaffID INT AUTO_INCREMENT PRIMARY KEY,
	Department VARCHAR(50),
	FName VARCHAR(50) NOT NULL,
	LName VARCHAR(50) NOT NULL,
	Phone VARCHAR(20),
	Email VARCHAR(100) UNIQUE,
	HireDate DATE NOT NULL,
	Role ENUM(
    	'Doctor',
    	'Nurse',
    	'Technician',
    	'Receptionist',
    	'Administrator'
	) NOT NULL,
	Address VARCHAR(200)
);


CREATE TABLE User_Account (
	UserID INT AUTO_INCREMENT PRIMARY KEY,
	Username VARCHAR(50) UNIQUE NOT NULL,
	Password VARCHAR(255) NOT NULL,
	Role ENUM(
    	'Patient',
    	'Doctor',
    	'Nurse',
    	'Technician',
    	'Receptionist',
    	'Administrator'
	) NOT NULL,
	StaffID INT UNIQUE,
	PatientID INT UNIQUE,
	LastLogin DATETIME,
	FOREIGN KEY (StaffID) REFERENCES Staff(StaffID),
	FOREIGN KEY (PatientID) REFERENCES Patient(PatientID)
);

CREATE TABLE Appointment (
	AppointmentID INT AUTO_INCREMENT PRIMARY KEY,
	PatientID INT NOT NULL,
	StaffID INT NOT NULL,
	AppointmentDate DATETIME NOT NULL,
	Status ENUM(
    	'Scheduled',
    	'Completed',
    	'Cancelled',
    	'No-Show'
	) DEFAULT 'Scheduled',
	Reason VARCHAR(255),
	FOREIGN KEY (PatientID) REFERENCES Patient(PatientID),
	FOREIGN KEY (StaffID) REFERENCES Staff(StaffID)
);


CREATE TABLE Medical_Record (
	RecordID INT AUTO_INCREMENT PRIMARY KEY,
	PatientID INT NOT NULL,
	StaffID INT NOT NULL,
	VisitDate DATE NOT NULL,
	Diagnosis VARCHAR(255),
	Treatment VARCHAR(255),
	ClinicalNotes TEXT,
	Allergies TEXT,
	Immunizations TEXT,
	FOREIGN KEY (PatientID) REFERENCES Patient(PatientID),
	FOREIGN KEY (StaffID) REFERENCES Staff(StaffID)
);


CREATE TABLE Lab_Test (
	LabTestID INT AUTO_INCREMENT PRIMARY KEY,
	PatientID INT NOT NULL,
	StaffID INT NOT NULL,
	TestName VARCHAR(100) NOT NULL,
	RequestDate DATE NOT NULL,
	ResultDate DATE,
	Result TEXT,
	Status ENUM(
    	'Requested',
    	'In Progress',
    	'Completed',
    	'Cancelled'
	) DEFAULT 'Requested',
	FOREIGN KEY (PatientID) REFERENCES Patient(PatientID),
	FOREIGN KEY (StaffID) REFERENCES Staff(StaffID)
);


CREATE TABLE Admission (
	AdmissionID INT AUTO_INCREMENT PRIMARY KEY,
	PatientID INT NOT NULL,
	AdmissionDate DATETIME NOT NULL,
	DischargeDate DATETIME,
	RoomNumber VARCHAR(10),
	Status ENUM(
    	'Admitted',
    	'Discharged'
	) DEFAULT 'Admitted',
	FOREIGN KEY (PatientID) REFERENCES Patient(PatientID)
);
