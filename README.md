# Student Complaint Management System – CampusCare Edition

A Flask + MySQL student complaint portal with a refreshed responsive interface.

## Features
- Student registration and login with hashed passwords
- Complaint submission with category and priority
- Unique complaint ticket numbers and status history
- Student dashboard with complaint summary cards and live table search
- Admin dashboard with status counts, status filters and complaint search
- Admin status updates with remarks
- Responsive blue-and-white interface, password visibility toggle, character counter and dismissible messages

## Technologies
Python, Flask, MySQL, HTML, CSS and vanilla JavaScript.

## Requirements
- Python 3.9+
- MySQL Server 8+

## Setup on Windows PowerShell
Open this folder in VS Code and run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DB_PASSWORD="your_mysql_password"
flask --app app init-db
flask --app app create-admin
python app.py
```

If your MySQL server uses a different host, port or username, set `DB_HOST`, `DB_PORT` or `DB_USER` before running Flask. Set a fixed `SECRET_KEY` for deployments.

Open http://127.0.0.1:5000 in your browser. Students can register through the sign-in page. The administrator signs in using the account created by `flask --app app create-admin`.

## Project structure

```text
app.py
schema.sql
requirements.txt
README.md
templates/
  base.html
  auth.html
  dashboard.html
  admin.html
  _table.html
  new.html
  detail.html
static/
  style.css
  app.js
```

## Notes
The visual upgrade preserves the existing Flask routes, MySQL schema and form field names. JavaScript enhancements are progressive: core submission and status management continue to work without them. Before real deployment, use a production WSGI server, HTTPS, a fixed secret key and a restricted MySQL account.
