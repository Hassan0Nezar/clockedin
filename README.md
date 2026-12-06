# Clockedin — Enterprise Attendance & Leave Management System

**Clockedin** is a role-based client–server web application built with **Python (Flask)** and **Microsoft SQL Server** for managing employee attendance, leave requests, HR warnings, and system user administration.

---

## Architecture Overview

The application follows a three-tier **Client – Server – Database** architecture:
- **Client (Frontend):** Server-side rendered HTML5/Jinja2 templates (`templates/`) styled with custom CSS (`static/`).
- **Server (Backend):** Modular Flask application (`backend/`) using Blueprints (`auth_routes.py`, `dashboard_routes.py`), session-based authentication, `scrypt` password verification (`Werkzeug`), and server-side input validation.
- **Database:** Microsoft SQL Server (`Clockedin`) accessed via parameterized `pyodbc` queries to prevent SQL injection and maintain referential integrity.

---

## Project Structure

```text
CLOCKEDIN/
├── backend/
│   ├── app.py               # Flask application entry point & blueprint registration
│   ├── db.py                # SQL Server connection helper (pyodbc)
│   ├── auth_routes.py       # Authentication, Home, Clock-In/Out, Password routes
│   └── dashboard_routes.py  # Leave CRUD, Manager approvals, HR warnings, Sysadmin routes
├── templates/
│   ├── login.html           # Shared login page (Employees & Sysadmin)
│   ├── home.html            # Daily clock-in/out & attendance log view
│   ├── dashboard.html       # Role-specific workflows (Employee, Manager, HR, Sysadmin)
│   ├── profile.html         # Employee profile & reporting hierarchy
│   ├── change_password.html # Password update form
│   └── about.html           # Project overview
├── static/
│   ├── *.css                # Page stylesheets
│   └── misc/                # Application branding assets
├── notes.sql                # Database schema & sample seed data script
└── README.md                # Setup and usage documentation
```

---

## Prerequisites

- **Python 3.10+**
- **Microsoft SQL Server** (e.g., `localhost\SQLEXPRESS`) & **SQL Server Management Studio (SSMS)**
- **ODBC Driver 17 for SQL Server**
- Python packages:
  ```bash
  pip install flask pyodbc werkzeug
  ```

---

## Database Setup

1. Open **SQL Server Management Studio (SSMS)** and connect to `localhost\SQLEXPRESS`.
2. Create a new database named **`Clockedin`**:
   ```sql
   CREATE DATABASE Clockedin;
   GO
   USE Clockedin;
   GO
   ```
3. Open `notes.sql` in SSMS and execute the script to create all tables (`Employee`, `Attendance`, `Leave_type`, `Leave_request`, `Warning`, `sysadmin`) and insert the sample records.
4. *(Optional)* If your SQL Server instance uses a different server name than `localhost\SQLEXPRESS`, update `SERVER=...` inside `backend/db.py`.

---

## Running the Application

1. Open a terminal inside the `CLOCKEDIN` root folder.
2. *(Optional)* Activate your virtual environment:
   ```bash
   .\venv\Scripts\activate
   ```
3. Start the Flask server:
   ```bash
   python backend/app.py
   ```
4. Open your browser and navigate to:
   ```text
   http://127.0.0.1:5000
   ```

---

## Sample Test Accounts

All sample accounts use the password **`pass123`**:

| Role | Login ID | Password | Capabilities |
| :--- | :--- | :--- | :--- |
| **Manager** | `1` | `pass123` | Clock in/out, submit/delete own leaves, **Approve/Deny** team leave requests |
| **HR Officer** | `2` | `pass123` | Clock in/out, submit/delete own leaves, **issue warnings**, view all attendance logs |
| **Employee** | `3` | `pass123` | Clock in/out, view attendance history, submit/cancel pending leave requests, view warnings |
| **Sysadmin** | `100` | `pass123` | **Create** employee accounts, **update** employee roles, **delete** accounts |

---

## Main Workflows Implemented

1. **Authentication & Role-Based Access Control:** Unified login verifying hashed passwords (`scrypt`) across `Employee` and `sysadmin` tables using signed session cookies.
2. **Daily Attendance Tracking:** One-click **Clock In** (`INSERT`) and **Clock Out** (`UPDATE`) restricted to one shift per calendar date (`PRIMARY KEY (e_id, att_date)`).
3. **Complete Leave Request Workflow (Full CRUD + Validation):**
   - **Create (`POST /leave/create`):** Validates non-empty reason, valid date ordering (`end_date >= start_date`), maximum allowed days per `Leave_type`, and prevents overlapping active/pending requests.
   - **Read (`GET /dashboard`):** Displays personal leave history and manager team queues via SQL `JOIN`s.
   - **Update (`POST /leave/update`):** Allows managers to approve or deny pending requests from their direct reports.
   - **Delete (`POST /leave/delete`):** Allows employees to cancel and delete their own `Pending` requests.
