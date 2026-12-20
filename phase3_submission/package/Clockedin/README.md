<p align="center">
  <img src="static/misc/logo.jpeg" alt="Clockedin logo" width="220">
</p>

<h1 align="center">Clockedin</h1>
<p align="center">Attendance and leave management for small teams.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/Jinja-B41717?logo=jinja&logoColor=white" alt="Jinja">
  <img src="https://img.shields.io/badge/SQL%20Server-CC2927?logo=microsoftsqlserver&logoColor=white" alt="SQL Server">
  <img src="https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white" alt="HTML5">
  <img src="https://img.shields.io/badge/CSS3-1572B6?logo=css3&logoColor=white" alt="CSS3">
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black" alt="JavaScript">
</p>

---

## What it does

Employees clock in and out and request leave. Managers approve their team's requests. HR issues warnings and looks at attendance. An admin manages accounts.

| Role | Can do |
| :--- | :--- |
| **Employee** | Clock in/out, see hours worked, request leave (with days left per type), see warnings, ask for a clock-out fix, get notifications |
| **Manager** | Everything above, plus approve or deny team leave (with a note) and team clock-out fixes, and a team reports page |
| **HR Officer** | Everything above, plus issue warnings, filter all attendance by date, download it as CSV, download a text report per employee |
| **Admin** | Create employees, change roles, delete accounts, read the activity log |

Other details: dark mode, a search box on every table, a reports page (late arrivals, leave per month, warnings per person), notifications with an unread bell.

---

## Tech stack

| Part | Used |
| :--- | :--- |
| Language | Python 3 |
| Web framework | Flask (routes grouped with Blueprints) |
| Templates | Jinja2, server-side rendered HTML |
| Database | Microsoft SQL Server, accessed with `pyodbc` |
| Passwords | Werkzeug (hashed, never stored as plain text) |
| Frontend | HTML5, plain CSS (with dark mode variables), a little vanilla JavaScript |
| Production server | Waitress |

Architecture: one Flask app (a monolith) that renders pages itself and talks to the database. There is no separate frontend and no JSON API.

---

## Project structure

```text
CLOCKEDIN/
├── backend/
│   ├── app.py                # creates the Flask app, registers the route files
│   ├── serve.py              # starts the app with Waitress (for other devices)
│   ├── db.py                 # get_db(): connection to SQL Server
│   ├── auth_routes.py        # login, logout, home, clock in/out, change password
│   ├── dashboard_routes.py   # dashboard per role, leave, warnings, reports, admin, profile
│   ├── extras.py             # notifications, clock-out fixes, CSV, reports page, helpers
│   └── report.py             # builds the per-employee text report
├── templates/                # Jinja pages (_nav and _logo are shared pieces)
├── static/
│   ├── base.css              # shared styles and dark mode colours
│   ├── *.css                 # page specific styles
│   ├── app.js                # dropdown menu and table search
│   ├── theme.js              # dark mode toggle
│   └── misc/logo.jpeg
├── notes.sql                 # tables and sample data
├── email_update.sql          # older update (email column, Hassan Nezar)
├── db_update_2.sql           # notes, leave days, notifications, activity log, fixes
├── admin_update.sql          # adds the admin with id 999
└── requirements.txt
```

---

## Setup

**1. Install**

You need Python 3.10+, SQL Server (e.g. `localhost\SQLEXPRESS`), SSMS and the ODBC Driver 17 for SQL Server.

```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

**2. Database** (in SSMS)

```sql
CREATE DATABASE Clockedin;
GO
```

Then open and execute these files, in this order:

1. `notes.sql`
2. `email_update.sql` (only if the Employee table has no `email` column or Hassan Nezar is missing)
3. `db_update_2.sql`
4. `admin_update.sql`

If your server name is not `localhost\SQLEXPRESS`, change it in `backend/db.py`.

---

## Running

**Development** (one machine, auto reload):

```bash
python backend/app.py
```

Open http://127.0.0.1:5000

**Server mode** (other devices on the same network can open it):

```bash
python backend/serve.py
```

1. Find the laptop's address: run `ipconfig` and look for the IPv4 address, e.g. `192.168.1.23`.
2. Allow the port once, in PowerShell opened as administrator:
   ```powershell
   netsh advfirewall firewall add rule name="Clockedin" dir=in action=allow protocol=TCP localport=5000
   ```
3. On the other device, open `http://192.168.1.23:5000`.

The laptop has to stay on, awake and connected to the same network. SQL Server uses Windows login, so the app must run on the laptop that has the database.

---

## Test accounts

The password for all of them is **`pass123`**.

| Role | Login ID |
| :--- | :--- |
| Manager | `1` |
| HR Officer | `2` |
| Employee | `3` |
| Employee (Hassan Nezar) | `6` |
| Admin | `999` |

---

## How a request flows

1. The browser sends a request, for example the Clock In button posts to `/clock-in`.
2. Flask runs the matching function in `backend/`. It checks the session, so only logged-in users get in.
3. The function runs a SQL query through `get_db()`. All queries use `?` placeholders, which protects against SQL injection.
4. The function either redirects (with a message stored in the session) or renders a template with the data.
5. Jinja fills the HTML and the browser shows it.
