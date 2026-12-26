# FinValue HR & Payroll Mobile Preview

This folder contains a responsive mobile-first UI prototype.

## Preview
Open `index.html` in a browser or publish this folder with GitHub Pages to view the layout. The figures are sample values.

## Important status
This is a visual prototype only. It does not authenticate users, store attendance, read payroll records, or issue payslips. Do not enter real employee or payroll information.

## Required before live use
- A hosted backend and shared database so Windows and mobile use the same records.
- Secure HR/admin and employee authentication with role-based access.
- HTTPS, password reset, audit logs, backups and access controls.
- Migration and reconciliation of existing employee, attendance and payroll data.
- Validation of salary rules, PF, ESI, TDS and other applicable statutory calculations.

The current Windows app uses a local SQLite database. It cannot automatically share that local database with phones. A controlled migration and backend connection are required before production use.
