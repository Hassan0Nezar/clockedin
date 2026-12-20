import csv
import io
from flask import Blueprint, render_template, request, redirect, session, Response
from db import get_db

extras_bp = Blueprint("extras", __name__)

# a check in after this time counts as late (used on the reports page)
LATE_AFTER = "09:15"

# ---------- helpers used by other files ----------

def notify(cursor, e_id, message):
    # adds a message to an employee's notifications
    cursor.execute("INSERT INTO Notification (e_id, message) VALUES (?, ?)", (e_id, message))

def log_action(cursor, action, details):
    # records who did what in the activity log
    who = f"{session.get('first_name')} ({session.get('role')})"
    cursor.execute(
        "INSERT INTO Audit_log (actor_id, actor_name, action, details) VALUES (?, ?, ?, ?)",
        (session.get("e_id"), who, action, details)
    )

# sql piece: days already used (not denied) of a leave type in a given year
USED_SQL = (
    "ISNULL((SELECT SUM(DATEDIFF(day, lr.leave_start_date, lr.leave_end_date) + 1) FROM Leave_request lr "
    "WHERE lr.e_id = ? AND lr.l_id = lt.l_id AND lr.status != 'Denied' "
    "AND YEAR(lr.leave_start_date) = ?), 0)"
)

def balances(cursor, e_id, year):
    # one row per leave type: (name, days per year, used, left)
    cursor.execute(
        "SELECT lt.l_name, ISNULL(lt.days_per_year, lt.l_length), " + USED_SQL +
        " FROM Leave_type lt ORDER BY lt.l_id",
        (e_id, year)
    )
    return [(name, total, used, total - used) for name, total, used in cursor.fetchall()]

def days_left(cursor, e_id, l_id, year):
    # days left of one leave type this year (None if the type doesn't exist)
    cursor.execute(
        "SELECT ISNULL(lt.days_per_year, lt.l_length) - " + USED_SQL +
        " FROM Leave_type lt WHERE lt.l_id = ?",
        (e_id, year, l_id)
    )
    row = cursor.fetchone()
    return row[0] if row else None

def attendance_rows(start=None, end=None):
    # all employees' attendance, optionally between two dates
    sql = (
        "SELECT e.first_name, e.last_name, e.role, CONVERT(varchar(10), a.att_date, 23), "
        "CONVERT(varchar(5), a.check_in_time, 108), CONVERT(varchar(5), a.check_out_time, 108) "
        "FROM Attendance a JOIN Employee e ON a.e_id = e.e_id WHERE 1 = 1"
    )
    params = []
    if start:
        sql += " AND a.att_date >= ?"
        params.append(start)
    if end:
        sql += " AND a.att_date <= ?"
        params.append(end)
    sql += " ORDER BY a.att_date DESC"

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return rows

# ---------- template helpers ----------

@extras_bp.app_template_filter("worked")
def worked(cin, cout):
    # "09:00"|worked("17:30") -> "8h 30m"
    if not cin or not cout:
        return "--"
    in_h, in_m = cin.split(":")
    out_h, out_m = cout.split(":")
    mins = (int(out_h) * 60 + int(out_m)) - (int(in_h) * 60 + int(in_m))
    if mins < 0:
        return "--"
    return f"{mins // 60}h {mins % 60:02d}m"

@extras_bp.app_context_processor
def inject_unread():
    # unread count for the bell, shown on every page
    if "e_id" not in session or session.get("role") == "sysadmin":
        return {"unread_count": 0}
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM Notification WHERE e_id = ? AND is_read = 0", (session["e_id"],))
        (count,) = cursor.fetchone()
        conn.close()
    except Exception:
        count = 0  # table missing or db down, don't break the page
    return {"unread_count": count}

# ---------- notifications ----------

@extras_bp.route("/notifications")
def notifications():
    if "e_id" not in session or session.get("role") == "sysadmin":
        return redirect("/home")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT message, CONVERT(varchar(16), created_at, 120), is_read "
        "FROM Notification WHERE e_id = ? ORDER BY n_id DESC",
        (session["e_id"],)
    )
    rows = cursor.fetchall()

    # mark everything as read after loading it
    cursor.execute("UPDATE Notification SET is_read = 1 WHERE e_id = ?", (session["e_id"],))
    conn.commit()
    conn.close()
    return render_template("notifications.html", notes=rows)

# ---------- forgot to clock out ----------

@extras_bp.route("/corrections/create", methods=["POST"])
def create_correction():
    if "e_id" not in session or session.get("role") == "sysadmin":
        return redirect("/login")

    e_id = session["e_id"]
    att_date = request.form.get("att_date", "")
    new_out = request.form.get("new_check_out", "")
    reason = request.form.get("reason", "").strip()

    if not (att_date and new_out and reason):
        session["error"] = "Fill in every field."
        return redirect("/dashboard")

    conn = get_db()
    cursor = conn.cursor()

    # the day must exist and have no check out yet
    cursor.execute(
        "SELECT CONVERT(varchar(5), check_in_time, 108), check_out_time "
        "FROM Attendance WHERE e_id = ? AND att_date = ?",
        (e_id, att_date)
    )
    day = cursor.fetchone()
    if not day:
        conn.close()
        session["error"] = "You have no attendance record on that day."
        return redirect("/dashboard")
    if day[1] is not None:
        conn.close()
        session["error"] = "That day already has a check out time."
        return redirect("/dashboard")
    if new_out <= day[0]:
        conn.close()
        session["error"] = "Check out must be after your check in."
        return redirect("/dashboard")

    # only one pending request per day
    cursor.execute(
        "SELECT 1 FROM Correction_request WHERE e_id = ? AND att_date = ? AND status = 'Pending'",
        (e_id, att_date)
    )
    if cursor.fetchone():
        conn.close()
        session["error"] = "You already have a pending request for that day."
        return redirect("/dashboard")

    cursor.execute(
        "INSERT INTO Correction_request (e_id, att_date, new_check_out, reason) VALUES (?, ?, ?, ?)",
        (e_id, att_date, new_out, reason)
    )

    # tell the manager
    cursor.execute("SELECT manager_id FROM Employee WHERE e_id = ?", (e_id,))
    row = cursor.fetchone()
    if row and row[0]:
        notify(cursor, row[0], f"{session.get('first_name')} asked for a clock-out fix on {att_date}.")

    conn.commit()
    conn.close()
    session["msg"] = "Correction request sent to your manager."
    return redirect("/dashboard")

@extras_bp.route("/corrections/update", methods=["POST"])
def update_correction():
    if session.get("role") != "manager":
        return redirect("/dashboard")

    c_id = request.form.get("c_id")
    new_status = request.form.get("status")
    if new_status not in ("Approved", "Denied"):
        session["error"] = "Invalid status."
        return redirect("/dashboard")

    conn = get_db()
    cursor = conn.cursor()

    # only the manager of that employee can decide
    cursor.execute(
        "SELECT c.e_id, CONVERT(varchar(10), c.att_date, 23), CONVERT(varchar(5), c.new_check_out, 108), c.status "
        "FROM Correction_request c JOIN Employee e ON c.e_id = e.e_id "
        "WHERE c.c_id = ? AND e.manager_id = ?",
        (c_id, session["e_id"])
    )
    row = cursor.fetchone()
    if not row or row[3] != "Pending":
        conn.close()
        session["error"] = "Request not found or already decided."
        return redirect("/dashboard")
    emp_id, att_date, new_out, _ = row

    cursor.execute(
        "UPDATE Correction_request SET status = ?, decided_by = ? WHERE c_id = ?",
        (new_status, session["e_id"], c_id)
    )

    # approved: write the new check out time into attendance
    if new_status == "Approved":
        cursor.execute(
            "UPDATE Attendance SET check_out_time = ? WHERE e_id = ? AND att_date = ? AND check_out_time IS NULL",
            (new_out, emp_id, att_date)
        )

    notify(cursor, emp_id, f"Your clock-out fix for {att_date} was {new_status.lower()}.")
    log_action(cursor, f"Correction {new_status}", f"request #{c_id} for employee #{emp_id} on {att_date}")
    conn.commit()
    conn.close()

    session["msg"] = f"Correction #{c_id} marked as {new_status}."
    return redirect("/dashboard")

# ---------- attendance csv (hr) ----------

@extras_bp.route("/hr/attendance.csv")
def attendance_csv():
    if session.get("role") != "hr_officer":
        return redirect("/dashboard")

    rows = attendance_rows(request.args.get("from"), request.args.get("to"))

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Employee", "Role", "Date", "Check in", "Check out", "Hours worked"])
    for fname, lname, role, adate, cin, cout in rows:
        writer.writerow([f"{fname} {lname}", role, adate, cin, cout or "", worked(cin, cout)])

    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance.csv"}
    )

# ---------- reports page ----------

def bars(rows):
    # turns (label, value) rows into (label, value, percent of the biggest)
    top = max([int(r[1]) for r in rows] + [1])
    return [(label, int(value), round(int(value) * 100 / top)) for label, value in rows]

@extras_bp.route("/reports")
def reports():
    if "e_id" not in session:
        return redirect("/login")
    role = session.get("role")
    if role not in ("manager", "hr_officer", "sysadmin"):
        return redirect("/home")

    # managers only see their team, hr and admin see everyone
    if role == "manager":
        emp_where = " WHERE e.manager_id = ?"
        leave_where = " AND e.manager_id = ?"
        params = [session["e_id"]]
        scope = "your team"
    else:
        emp_where = ""
        leave_where = ""
        params = []
        scope = "everyone"

    conn = get_db()
    cursor = conn.cursor()

    # late check ins per person
    cursor.execute(
        "SELECT e.first_name + ' ' + e.last_name, "
        "SUM(CASE WHEN a.check_in_time > CAST(? AS time) THEN 1 ELSE 0 END) "
        "FROM Employee e LEFT JOIN Attendance a ON a.e_id = e.e_id" + emp_where +
        " GROUP BY e.e_id, e.first_name, e.last_name ORDER BY 2 DESC, e.e_id",
        [LATE_AFTER] + params
    )
    late = bars(cursor.fetchall())

    # leave days per month (denied requests don't count)
    cursor.execute(
        "SELECT CONVERT(varchar(7), lr.leave_start_date, 23), "
        "SUM(DATEDIFF(day, lr.leave_start_date, lr.leave_end_date) + 1) "
        "FROM Leave_request lr JOIN Employee e ON lr.e_id = e.e_id "
        "WHERE lr.status != 'Denied'" + leave_where +
        " GROUP BY CONVERT(varchar(7), lr.leave_start_date, 23) ORDER BY 1",
        params
    )
    leave = bars(cursor.fetchall())

    # warnings per person
    cursor.execute(
        "SELECT e.first_name + ' ' + e.last_name, COUNT(w.warning_id) "
        "FROM Employee e LEFT JOIN Warning w ON w.e_id = e.e_id" + emp_where +
        " GROUP BY e.e_id, e.first_name, e.last_name ORDER BY 2 DESC, e.e_id",
        params
    )
    warnings = bars(cursor.fetchall())
    conn.close()

    return render_template(
        "reports.html",
        late=late, leave=leave, warnings=warnings,
        late_after=LATE_AFTER, scope=scope
    )
