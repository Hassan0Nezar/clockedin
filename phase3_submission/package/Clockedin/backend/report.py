from datetime import datetime
from db import get_db

def minutes(t):
    # "09:15" -> 555
    h, m = t.split(":")
    return int(h) * 60 + int(m)

def build_report(e_id):
    # returns the report text, or None if the employee isn't found
    try:
        e_id = int(e_id)
    except (TypeError, ValueError):
        return None

    conn = get_db()
    cursor = conn.cursor()

    # basic info
    cursor.execute(
        "SELECT e.first_name, e.last_name, e.role, e.daily_hours, m.first_name, m.last_name "
        "FROM Employee e LEFT JOIN Employee m ON e.manager_id = m.e_id WHERE e.e_id = ?",
        (e_id,)
    )
    emp = cursor.fetchone()
    if not emp:
        conn.close()
        return None
    first, last, role, daily_hours, m_first, m_last = emp
    manager = f"{m_first} {m_last}" if m_first else "None"

    # attendance, oldest first
    cursor.execute(
        "SELECT CONVERT(varchar(10), att_date, 23), CONVERT(varchar(5), check_in_time, 108), "
        "CONVERT(varchar(5), check_out_time, 108) FROM Attendance WHERE e_id = ? ORDER BY att_date",
        (e_id,)
    )
    attendance = cursor.fetchall()

    # leave requests
    cursor.execute(
        "SELECT lt.l_name, CONVERT(varchar(10), lr.leave_start_date, 23), "
        "CONVERT(varchar(10), lr.leave_end_date, 23), lr.status, lr.reason "
        "FROM Leave_request lr JOIN Leave_type lt ON lr.l_id = lt.l_id "
        "WHERE lr.e_id = ? ORDER BY lr.leave_start_date",
        (e_id,)
    )
    leaves = cursor.fetchall()

    # warnings
    cursor.execute(
        "SELECT CONVERT(varchar(10), w.issued_date, 23), i.first_name, i.last_name, w.reason "
        "FROM Warning w JOIN Employee i ON w.issued_by = i.e_id "
        "WHERE w.e_id = ? ORDER BY w.warning_id",
        (e_id,)
    )
    warnings = cursor.fetchall()
    conn.close()

    # work out the attendance numbers
    total_min = 0
    completed = 0
    short_days = 0
    open_days = 0
    day_lines = []
    for adate, cin, cout in attendance:
        if cout:
            worked = minutes(cout) - minutes(cin)
            total_min += worked
            completed += 1
            note = ""
            if worked < daily_hours * 60:
                short_days += 1
                note = "  (under required hours)"
            day_lines.append(f"  {adate}  {cin} - {cout}  {worked / 60:.1f} h{note}")
        else:
            open_days += 1
            day_lines.append(f"  {adate}  {cin} - --:--  no clock-out")

    # put the text together
    out = []
    out.append("CLOCKEDIN - EMPLOYEE REPORT")
    out.append(f"Generated: {datetime.now().strftime('%Y-%m-%d')}")
    out.append("")
    out.append("EMPLOYEE")
    out.append(f"  Name:         {first} {last}")
    out.append(f"  ID:           {e_id}")
    out.append(f"  Role:         {role}")
    out.append(f"  Manager:      {manager}")
    out.append(f"  Daily hours:  {daily_hours}")
    out.append("")
    out.append("ATTENDANCE SUMMARY")
    out.append(f"  Days logged:         {len(attendance)}")
    out.append(f"  Hours worked:        {total_min / 60:.1f} h (required for finished days: {completed * daily_hours} h)")
    out.append(f"  Days under hours:    {short_days}")
    out.append(f"  Days with no clock-out: {open_days}")
    out.append("")
    out.append("ATTENDANCE DETAILS")
    out.extend(day_lines if day_lines else ["  none"])
    out.append("")
    out.append("LEAVE REQUESTS")
    if leaves:
        for l_name, start, end, status, reason in leaves:
            out.append(f"  {start} to {end}  {l_name}  [{status}]  {reason}")
    else:
        out.append("  none")
    out.append("")
    out.append(f"WARNINGS ({len(warnings)})")
    if warnings:
        for w_date, i_first, i_last, reason in warnings:
            out.append(f"  {w_date}  from {i_first} {i_last}: {reason}")
    else:
        out.append("  none")

    return "\n".join(out) + "\n"
