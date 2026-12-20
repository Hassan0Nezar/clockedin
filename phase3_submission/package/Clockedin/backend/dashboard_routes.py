from flask import Blueprint, render_template, request, redirect, session, Response
from datetime import datetime
from werkzeug.security import generate_password_hash
from db import get_db
from report import build_report
from extras import notify, log_action, attendance_rows, balances, days_left

dash_bp = Blueprint("dash", __name__)

@dash_bp.route("/dashboard")
def dashboard():
    if "e_id" not in session:
        return redirect("/login")

    e_id = session.get("e_id")
    role = session.get("role")
    msg = session.pop("msg", None)
    error = session.pop("error", None)

    conn = get_db()
    cursor = conn.cursor()

    # sysadmin: employee list and activity log
    if role == "sysadmin":
        cursor.execute("SELECT e_id, first_name, last_name, role, daily_hours, manager_id FROM Employee ORDER BY e_id")
        all_employees = cursor.fetchall()
        cursor.execute(
            "SELECT TOP 100 CONVERT(varchar(16), created_at, 120), actor_name, action, details "
            "FROM Audit_log ORDER BY log_id DESC"
        )
        audit_rows = cursor.fetchall()
        conn.close()
        return render_template(
            "dashboard.html",
            first_name=session.get("first_name"),
            role=role,
            all_employees=all_employees,
            audit_rows=audit_rows,
            msg=msg,
            error=error
        )

    cursor.execute("SELECT l_id, l_name, l_length FROM Leave_type ORDER BY l_id")
    leave_types = cursor.fetchall()

    # days left per leave type this year
    leave_balances = balances(cursor, e_id, datetime.now().year)

    cursor.execute(
        "SELECT lr.request_id, lt.l_name, CONVERT(varchar(10), lr.leave_start_date, 23), "
        "CONVERT(varchar(10), lr.leave_end_date, 23), lr.reason, lr.status, lr.manager_note "
        "FROM Leave_request lr JOIN Leave_type lt ON lr.l_id = lt.l_id "
        "WHERE lr.e_id = ? ORDER BY lr.request_id DESC",
        (e_id,)
    )
    my_leaves = cursor.fetchall()

    cursor.execute(
        "SELECT CONVERT(varchar(10), w.issued_date, 23), e.first_name, e.last_name, w.reason "
        "FROM Warning w JOIN Employee e ON w.issued_by = e.e_id "
        "WHERE w.e_id = ? ORDER BY w.warning_id DESC",
        (e_id,)
    )
    my_warnings = cursor.fetchall()

    # days where i clocked in but never clocked out
    cursor.execute(
        "SELECT CONVERT(varchar(10), att_date, 23) FROM Attendance "
        "WHERE e_id = ? AND check_out_time IS NULL ORDER BY att_date DESC",
        (e_id,)
    )
    open_days = [r[0] for r in cursor.fetchall()]

    cursor.execute(
        "SELECT CONVERT(varchar(10), att_date, 23), CONVERT(varchar(5), new_check_out, 108), reason, status "
        "FROM Correction_request WHERE e_id = ? ORDER BY c_id DESC",
        (e_id,)
    )
    my_corrections = cursor.fetchall()

    team_leaves = []
    team_corrections = []
    if role == "manager":
        cursor.execute(
            "SELECT lr.request_id, e.first_name, e.last_name, lt.l_name, "
            "CONVERT(varchar(10), lr.leave_start_date, 23), "
            "CONVERT(varchar(10), lr.leave_end_date, 23), lr.reason, lr.status, lr.manager_note "
            "FROM Leave_request lr "
            "JOIN Employee e ON lr.e_id = e.e_id "
            "JOIN Leave_type lt ON lr.l_id = lt.l_id "
            "WHERE e.manager_id = ? ORDER BY lr.request_id DESC",
            (e_id,)
        )
        team_leaves = cursor.fetchall()

        cursor.execute(
            "SELECT c.c_id, e.first_name, e.last_name, CONVERT(varchar(10), c.att_date, 23), "
            "CONVERT(varchar(5), c.new_check_out, 108), c.reason, c.status "
            "FROM Correction_request c JOIN Employee e ON c.e_id = e.e_id "
            "WHERE e.manager_id = ? ORDER BY c.c_id DESC",
            (e_id,)
        )
        team_corrections = cursor.fetchall()

    all_employees = []
    all_attendance = []
    date_from = request.args.get("from", "")
    date_to = request.args.get("to", "")
    if role == "hr_officer":
        cursor.execute("SELECT e_id, first_name, last_name, role FROM Employee ORDER BY e_id")
        all_employees = cursor.fetchall()
        all_attendance = attendance_rows(date_from, date_to)

    conn.close()
    return render_template(
        "dashboard.html",
        first_name=session.get("first_name"),
        role=role,
        leave_types=leave_types,
        leave_balances=leave_balances,
        my_leaves=my_leaves,
        my_warnings=my_warnings,
        open_days=open_days,
        my_corrections=my_corrections,
        team_leaves=team_leaves,
        team_corrections=team_corrections,
        all_employees=all_employees,
        all_attendance=all_attendance,
        date_from=date_from,
        date_to=date_to,
        msg=msg,
        error=error
    )

@dash_bp.route("/leave/create", methods=["POST"])
def create_leave():
    if "e_id" not in session or session.get("role") == "sysadmin":
        return redirect("/login")

    e_id = session.get("e_id")
    l_id = request.form.get("l_id")
    start_str = request.form.get("start_date")
    end_str = request.form.get("end_date")
    reason = request.form.get("reason", "").strip()

    if not reason:
        session["error"] = "Reason cannot be empty."
        return redirect("/dashboard")

    start_dt = datetime.strptime(start_str, "%Y-%m-%d").date()
    end_dt = datetime.strptime(end_str, "%Y-%m-%d").date()

    if end_dt < start_dt:
        session["error"] = "End date cannot be earlier than start date."
        return redirect("/dashboard")

    days_requested = (end_dt - start_dt).days + 1

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT l_name, l_length FROM Leave_type WHERE l_id = ?", (l_id,))
    lt = cursor.fetchone()
    if not lt:
        conn.close()
        session["error"] = "Invalid leave type selected."
        return redirect("/dashboard")

    l_name, l_length = lt
    if days_requested > l_length:
        conn.close()
        session["error"] = f"{l_name} allows a maximum of {l_length} days (you requested {days_requested} days)."
        return redirect("/dashboard")

    # yearly balance check
    left = days_left(cursor, e_id, l_id, start_dt.year)
    if days_requested > left:
        conn.close()
        session["error"] = f"You only have {left} days of {l_name} left in {start_dt.year} (you requested {days_requested})."
        return redirect("/dashboard")

    cursor.execute(
        "SELECT 1 FROM Leave_request WHERE e_id = ? AND status != 'Denied' "
        "AND leave_start_date <= ? AND leave_end_date >= ?",
        (e_id, end_str, start_str)
    )
    if cursor.fetchone():
        conn.close()
        session["error"] = "You already have an active or pending leave request overlapping those dates."
        return redirect("/dashboard")

    cursor.execute(
        "INSERT INTO Leave_request (request_date, reason, status, leave_start_date, leave_end_date, e_id, l_id) "
        "VALUES (CAST(GETDATE() AS DATE), ?, 'Pending', ?, ?, ?, ?)",
        (reason, start_str, end_str, e_id, l_id)
    )

    # tell the manager there is something to review
    cursor.execute("SELECT manager_id FROM Employee WHERE e_id = ?", (e_id,))
    row = cursor.fetchone()
    if row and row[0]:
        notify(cursor, row[0], f"{session.get('first_name')} requested {l_name} ({start_str} to {end_str}).")

    conn.commit()
    conn.close()

    session["msg"] = "Leave request submitted successfully!"
    return redirect("/dashboard")

@dash_bp.route("/leave/update", methods=["POST"])
def update_leave():
    if session.get("role") != "manager":
        return redirect("/dashboard")

    request_id = request.form.get("request_id")
    new_status = request.form.get("status")
    note = request.form.get("note", "").strip()[:500] or None
    if new_status not in ("Approved", "Denied"):
        session["error"] = "Invalid status."
        return redirect("/dashboard")

    conn = get_db()
    cursor = conn.cursor()

    # must be a pending request from one of my team
    cursor.execute(
        "SELECT lr.e_id, lt.l_name FROM Leave_request lr "
        "JOIN Employee e ON lr.e_id = e.e_id JOIN Leave_type lt ON lr.l_id = lt.l_id "
        "WHERE lr.request_id = ? AND e.manager_id = ? AND lr.status = 'Pending'",
        (request_id, session.get("e_id"))
    )
    row = cursor.fetchone()
    if not row:
        conn.close()
        session["error"] = "Request not found or already reviewed."
        return redirect("/dashboard")
    emp_id, l_name = row

    cursor.execute(
        "UPDATE Leave_request SET status = ?, reviewed_by = ?, reviewed_at = GETDATE(), manager_note = ? "
        "WHERE request_id = ?",
        (new_status, session.get("e_id"), note, request_id)
    )

    text = f"Your {l_name} request #{request_id} was {new_status.lower()}."
    if note:
        text += f" Note: {note}"
    notify(cursor, emp_id, text)
    log_action(cursor, f"Leave {new_status}", f"request #{request_id} for employee #{emp_id}")

    conn.commit()
    conn.close()

    session["msg"] = f"Leave request #{request_id} marked as {new_status}."
    return redirect("/dashboard")

@dash_bp.route("/leave/delete", methods=["POST"])
def delete_leave():
    if "e_id" not in session:
        return redirect("/login")

    request_id = request.form.get("request_id")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM Leave_request WHERE request_id = ? AND e_id = ? AND status = 'Pending'",
        (request_id, session.get("e_id"))
    )
    conn.commit()
    conn.close()

    session["msg"] = f"Leave request #{request_id} canceled and deleted."
    return redirect("/dashboard")

@dash_bp.route("/hr/issue-warning", methods=["POST"])
def issue_warning():
    if session.get("role") != "hr_officer":
        return redirect("/dashboard")

    target_e_id = request.form.get("target_e_id")
    reason = request.form.get("reason", "").strip()

    if not reason:
        session["error"] = "Warning reason cannot be empty."
        return redirect("/dashboard")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO Warning (e_id, issued_by, reason) VALUES (?, ?, ?)",
        (target_e_id, session.get("e_id"), reason)
    )
    notify(cursor, target_e_id, f"You received a warning from HR: {reason}")
    log_action(cursor, "Warning issued", f"to employee #{target_e_id}: {reason}")
    conn.commit()
    conn.close()

    session["msg"] = f"Warning issued to Employee #{target_e_id}."
    return redirect("/dashboard")

@dash_bp.route("/hr/report/download", methods=["POST"])
def download_report():
    if session.get("role") != "hr_officer":
        return redirect("/dashboard")

    emp_id = request.form.get("emp_id")
    text = build_report(emp_id)
    if not text:
        session["error"] = "Employee not found."
        return redirect("/dashboard")

    # send the text back as a file download
    return Response(
        text,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename=report_employee_{emp_id}.txt"}
    )

@dash_bp.route("/admin/create-employee", methods=["POST"])
def admin_create_employee():
    if session.get("role") != "sysadmin":
        return redirect("/dashboard")

    first_name = request.form.get("first_name", "").strip()
    last_name = request.form.get("last_name", "").strip()
    role = request.form.get("role")
    daily_hours = request.form.get("daily_hours")
    manager_id = request.form.get("manager_id", "").strip() or None
    password_hash = generate_password_hash(request.form.get("password", ""))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT ISNULL(MAX(e_id), 0) + 1 FROM Employee")
    (next_e_id,) = cursor.fetchone()

    cursor.execute(
        "INSERT INTO Employee (e_id, first_name, last_name, role, daily_hours, password, manager_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (next_e_id, first_name, last_name, role, daily_hours, password_hash, manager_id)
    )
    log_action(cursor, "Employee created", f"#{next_e_id} {first_name} {last_name} ({role})")
    conn.commit()
    conn.close()

    session["msg"] = f"Employee #{next_e_id} ({first_name} {last_name}) created!"
    return redirect("/dashboard")

@dash_bp.route("/admin/update-role", methods=["POST"])
def admin_update_role():
    if session.get("role") != "sysadmin":
        return redirect("/dashboard")

    emp_id = request.form.get("emp_id")
    new_role = request.form.get("role")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE Employee SET role = ? WHERE e_id = ?", (new_role, emp_id))
    log_action(cursor, "Role changed", f"employee #{emp_id} is now {new_role}")
    conn.commit()
    conn.close()

    session["msg"] = f"Updated Employee #{emp_id} role to {new_role}."
    return redirect("/dashboard")

@dash_bp.route("/admin/delete-employee", methods=["POST"])
def admin_delete_employee():
    if session.get("role") != "sysadmin":
        return redirect("/dashboard")

    emp_id = request.form.get("emp_id")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Warning WHERE e_id = ? OR issued_by = ?", (emp_id, emp_id))
    cursor.execute("DELETE FROM Attendance WHERE e_id = ?", (emp_id,))
    cursor.execute("UPDATE Employee SET manager_id = NULL WHERE manager_id = ?", (emp_id,))
    cursor.execute("DELETE FROM Employee WHERE e_id = ?", (emp_id,))
    log_action(cursor, "Employee deleted", f"employee #{emp_id}")
    conn.commit()
    conn.close()

    session["msg"] = f"Employee #{emp_id} deleted."
    return redirect("/dashboard")

@dash_bp.route("/profile")
def profile():
    if "e_id" not in session or session.get("role") == "sysadmin":
        return redirect("/home")

    e_id = session.get("e_id")
    conn = get_db()
    cursor = conn.cursor()

    # the template uses emp[0..4], the manager name comes after
    cursor.execute(
        "SELECT e.e_id, e.first_name, e.last_name, e.role, e.daily_hours, "
        "m.first_name, m.last_name "
        "FROM Employee e LEFT JOIN Employee m ON e.manager_id = m.e_id "
        "WHERE e.e_id = ?",
        (e_id,)
    )
    emp = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) FROM Attendance WHERE e_id = ?", (e_id,))
    (total_days,) = cursor.fetchone()
    conn.close()

    emp_id, fname, lname, erole, dhours, m_fname, m_lname = emp
    manager_name = f"{m_fname} {m_lname}" if m_fname else "None (Top Management)"
    hourly_rates = {"manager": 35, "hr_officer": 25, "employee": 18}
    rate = hourly_rates.get(erole, 18)
    salary = dhours * 22 * rate

    return render_template(
        "profile.html",
        emp=emp,
        manager_name=manager_name,
        salary=salary,
        total_days=total_days
    )
