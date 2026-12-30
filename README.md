# 🧪 PathoInsight – Smart Pathology Lab Management System

**PathoInsight** is a Python-based Pathology Lab Management and Analytics System developed using Streamlit. It helps manage daily laboratory operations, including patient registration, test bookings, sample tracking, test results, billing, and data analysis through a centralized dashboard.

## 🚀 Key Features

### 1. Lab Management
- Patient registration and management
- Doctor management
- Pathology test catalog management
- Test booking and appointment management
- Sample collection and tracking
- Test result entry and management
- PDF report generation
- Billing and payment management

### 2. Authentication & Security
- Secure admin login system
- Password hashing
- Role-based access control
- User account management
- Session management

### 3. Data Cleaning & Management
- Excel and CSV file upload
- Missing value detection
- Duplicate record detection
- Data cleaning and preprocessing
- Cleaned data export
- Excel import and export functionality

### 4. Data Analytics & Visualization
- Dashboard with key performance indicators
- Patient and booking analysis
- Test-wise analysis
- Revenue and billing analysis
- Statistical analysis
- Exploratory Data Analysis (EDA)
- Interactive charts and graphs

### 5. Reporting & Integration
- PDF report generation
- Excel data export
- Power BI integration support
- Database management

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Database | SQLite / MySQL |
| ORM | SQLAlchemy |
| Data Analysis | Pandas, NumPy |
| Visualization | Plotly, Matplotlib, Seaborn |
| Excel Handling | OpenPyXL |
| PDF Generation | ReportLab |
| Environment | Python Virtual Environment |
| Version Control | Git & GitHub |

## 📁 Project Structure

```text
PathoInsight/
│
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── core/
│   ├── authentication.py
│   ├── config.py
│   ├── database.py
│   └── session.py
│
├── pages/
│   ├── 01_Overview.py
│   ├── 02_Patients.py
│   ├── 03_Doctors.py
│   ├── 04_Test_Catalog.py
│   ├── 05_Bookings.py
│   ├── 06_Samples.py
│   ├── 07_Results.py
│   ├── 08_Reports.py
│   ├── 09_Billing.py
│   ├── 10_Analytics.py
│   ├── 11_Data_Cleaning.py
│   ├── 12_Excel_Manager.py
│   └── 13_Settings.py
│
├── analytics/
│   ├── profiling.py
│   ├── cleaning.py
│   ├── statistics.py
│   ├── eda.py
│   └── visualization.py
│
├── utils/
│   ├── file_handler.py
│   ├── report_generator.py
│   └── helpers.py
│
├── data/
│   ├── uploads/
│   ├── sample/
│   └── pathoinsight.db
│
├── sql/
│
├── powerbi/
│
└── tests/
```

## ⚙️ Installation & Setup

### Step 1: Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
cd PathoInsight
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv
```

Activate environment:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment

Create a `.env` file in the project root and configure the required environment variables.

```env
DATABASE_URL=sqlite:///data/pathoinsight.db
```

### Step 5: Run the Application

```bash
streamlit run app.py
```

Open the application in your browser:

`http://localhost:8501`

## 🔄 Application Workflow

1. Admin logs into the application.
2. Patients and doctors are registered.
3. Pathology tests are managed through the test catalog.
4. Test bookings are created.
5. Samples are collected and tracked.
6. Test results are entered and reports are generated.
7. Billing and payment records are maintained.
8. Dashboard analytics provide insights into lab operations.
9. Excel and CSV files can be uploaded for data cleaning and analysis.

## 🗄️ Database

The application uses SQLAlchemy for database operations and supports SQLite by default, with MySQL configuration support.

Database records include:
- User and authentication details
- Patient information
- Doctor information
- Test catalog
- Bookings
- Samples
- Test results
- Billing and payment records

## 🔐 Security

- Passwords are stored using secure password hashing.
- Role-based access is used to manage application permissions.
- Database operations use SQLAlchemy sessions.
- Environment variables can be used for configuration.

## 🎯 Project Objectives

- Simplify pathology laboratory operations.
- Maintain organized patient and test records.
- Reduce manual data management.
- Provide useful business and laboratory insights.
- Demonstrate Python-based database management and data analytics.

## 📌 Future Improvements

- Advanced analytics and automated insights
- Machine learning-based analysis
- Email and notification integration
- Cloud database support
- Advanced report customization

## ⚠️ Disclaimer

This project is developed for educational and academic purposes. Demo patient records are fictional. The application is not intended for real clinical diagnosis or patient-care decisions.

## 👨‍💻 Author

**Akash Kushwaha**

GitHub: https://github.com/akashkushwaha921

---

⭐ If you find this project useful, consider giving it a star!