# FinValue HR & Payroll

Windows desktop, single-user HR and payroll application.

## Initial development setup
- Python 3.11 or later
- Tkinter (included with standard Windows Python installation)
- SQLite (included with Python)

## Run
```bash
python app.py
```

## Current MVP scope
- Employee master
- Daily attendance entry
- Monthly payroll calculation with paid-day proration
- Individual payslip export as HTML (opens in a browser and can be printed to PDF)
- Local SQLite database

## Important
This is the first working foundation, not a production payroll release. Before live salary processing, configure and validate statutory rules (PF, ESI, professional tax, TDS, wage ceilings, rounding and applicable state rules) against FinValue's approved payroll policy. Back up the database before upgrades or payroll runs.

## Data location
The application creates `data/finvalue_payroll.db` beside the application.
