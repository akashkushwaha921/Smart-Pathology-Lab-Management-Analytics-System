-- Optional demo catalog seed for MySQL only. All names and values below are fictional.
-- The application itself seeds 500 synthetic patient records plus bookings/results/billing on first launch.
USE pathology_lab;
INSERT INTO doctors(full_name,specialty,phone,email,license_number,active) VALUES
('Dr. Demo One','Pathology','','doctor1@pathoinsight.demo','LIC-DEMO-101',TRUE),
('Dr. Demo Two','Hematology','','doctor2@pathoinsight.demo','LIC-DEMO-102',TRUE)
ON DUPLICATE KEY UPDATE specialty=VALUES(specialty);
INSERT INTO tests(code,name,category,price,turnaround_hours,reference_range,unit,active) VALUES
('CBC','Complete Blood Count','Hematology',450,8,'Configure with authorized lab personnel','panel',TRUE),
('FBS','Fasting Blood Sugar','Biochemistry',180,4,'Configure with authorized lab personnel','mg/dL',TRUE),
('LIPID','Lipid Profile','Biochemistry',750,18,'Configure with authorized lab personnel','panel',TRUE),
('TFT','Thyroid Profile','Immunology',850,24,'Configure with authorized lab personnel','panel',TRUE),
('LFT','Liver Function Test','Biochemistry',900,24,'Configure with authorized lab personnel','panel',TRUE),
('KFT','Kidney Function Test','Biochemistry',800,24,'Configure with authorized lab personnel','panel',TRUE),
('URINE','Urine Routine','Clinical Pathology',250,8,'Configure with authorized lab personnel','panel',TRUE),
('HBA1C','HbA1c','Biochemistry',650,24,'Configure with authorized lab personnel','%',TRUE),
('VITD','Vitamin D','Immunology',1200,48,'Configure with authorized lab personnel','ng/mL',TRUE),
('CRP','C-reactive Protein','Immunology',500,12,'Configure with authorized lab personnel','mg/L',TRUE),
('ESR','Erythrocyte Sedimentation Rate','Hematology',220,8,'Configure with authorized lab personnel','mm/hr',TRUE)
ON DUPLICATE KEY UPDATE name=VALUES(name),category=VALUES(category),price=VALUES(price),turnaround_hours=VALUES(turnaround_hours);
