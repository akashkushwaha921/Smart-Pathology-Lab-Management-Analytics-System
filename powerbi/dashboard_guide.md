# Power BI integration guide

PathoInsight can feed Power BI through the MySQL connector or through the analytics-ready Excel/CSV exports in **Excel Import / Export**. For a demo, use the synthetic dataset generated at first startup. Do not connect Power BI to real patient information without an approved privacy/security review and least-privilege database user.

## Connect to MySQL
1. Install Microsoft Power BI Desktop and the MySQL Connector/driver required by your Power BI version.
2. In Power BI Desktop choose **Get data → MySQL database** and enter your MySQL host and `pathology_lab` database. Use a read-only account for refresh.
3. Load `patients`, `doctors`, `tests`, `bookings`, `booking_details`, `samples`, `test_results`, `reports`, `billing`, and `payments`.
4. Create one-to-many relationships using primary and foreign keys. Suggested relationships:
   - `patients[id]` → `bookings[patient_id]`
   - `doctors[id]` → `bookings[doctor_id]`
   - `bookings[id]` → `booking_details[booking_id]`, `samples[booking_id]`, `reports[booking_id]`, `billing[booking_id]`
   - `tests[id]` → `booking_details[test_id]`
   - `booking_details[id]` → `test_results[booking_detail_id]`
   - `billing[id]` → `payments[billing_id]`
5. Create a calendar table and mark it as the date table. Relate it to `bookings[booked_at]`; use inactive relationships for payment date or sample processing date when required.
6. Use slicers for date, doctor, test category, booking status and payment status. Avoid exposing patient name, phone, email, address, or raw result values on broadly shared dashboards.

## Suggested report pages
1. **Overall laboratory performance:** patient count, bookings, tests, verified reports, average TAT, revenue collected and outstanding balance.
2. **Patient demographics:** age bands and gender distribution, using only approved aggregate views.
3. **Test popularity:** test and category volumes, top tests, average turnaround target.
4. **Monthly revenue:** invoice totals, collections, discounts, outstanding balances.
5. **Payments:** paid/partial/pending split, payment method mix and collections trend.
6. **Operations:** sample state funnel, rejection counts, result verification and report delivery status.

## Refresh / export
The app exports workbook tables with Power BI friendly column names. For scheduled refresh, use a secured MySQL deployment and a gateway where required. The included SQLite demo database is a local file and is not a recommended production Power BI refresh source.
