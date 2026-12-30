# Example DAX measures

Adjust table/column names if the Power BI model uses renamed fields. Hide personally identifying columns from reports unless access is explicitly approved.

```DAX
Patient Count = DISTINCTCOUNT(patients[id])
Active Patients = CALCULATE([Patient Count], patients[active] = TRUE())
Bookings = DISTINCTCOUNT(bookings[id])
Tests Ordered = COUNTROWS(booking_details)
Verified Reports = CALCULATE(DISTINCTCOUNT(reports[id]), reports[report_status] = "Verified")
Completed Bookings = CALCULATE(DISTINCTCOUNT(bookings[id]), bookings[status] = "Completed")
Completion Rate = DIVIDE([Completed Bookings], [Bookings], 0)
Invoice Revenue = SUM(billing[total])
Collected Revenue = SUM(billing[paid_amount])
Outstanding Balance = SUMX(billing, MAX(0, billing[total] - billing[paid_amount]))
Pending Invoices = CALCULATE(DISTINCTCOUNT(billing[id]), billing[status] = "Pending")
Partial Invoices = CALCULATE(DISTINCTCOUNT(billing[id]), billing[status] = "Partial")
Rejected Samples = CALCULATE(DISTINCTCOUNT(samples[id]), samples[status] = "Rejected")
Reports Delivered = CALCULATE(DISTINCTCOUNT(reports[id]), reports[delivery_status] <> "Not delivered")
Average TAT Hours = AVERAGEX(FILTER(samples, NOT ISBLANK(samples[collected_at]) && NOT ISBLANK(samples[processed_at])), DATEDIFF(samples[collected_at], samples[processed_at], MINUTE) / 60.0)
```

Use `bookings[booked_at]` with a dedicated Date table for time intelligence. A measure named **Average TAT Hours** reflects recorded processing timestamps, not a clinical service guarantee.
