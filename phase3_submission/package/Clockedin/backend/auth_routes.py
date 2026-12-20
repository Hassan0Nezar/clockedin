from flask import Blueprint, render_template, request, redirect, session
from datetime import datetime
from werkzeug.security import check_password_hash
from db import get_db

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/", methods=["GET", "POST"])
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user_id = request.form.get("e_id", "").strip() # these 2 lines fetch the user input into user_id and password variables
        password = request.form.get("password", "")

        if not user_id.isdigit(): # checks if input is a number and not characters
            return render_template("login.html", error="ID must be a number.")

        conn = get_db() # uses function to fetch the SQL server process and connects to it
        cursor = conn.cursor() # creates a cursors (the way flask writes to databases) and uses conn to connect to our database

        cursor.execute("SELECT e_id, first_name, role, password FROM Employee WHERE e_id = ?", (user_id,)) # sends query to database
        user = cursor.fetchone() # fetches the valid record and places it inside user variable, if not valid it puts None inside it
        if user: # checks if it returned None or data
            uid, fname, urole, db_pass = user # parses db returned tuple
            if check_password_hash(db_pass, password): # checks if password matches the hash
                conn.close() # closes connection with db

                # writes some user data to session so it can remember user because https is statless
                session["e_id"] = uid 
                session["first_name"] = fname
                session["role"] = urole
                return redirect("/home") # redirects user to home page (code 302)

        # runs sysadmin check lineary right after employee check assuming it doesnt work
        cursor.execute("SELECT s_id, name, password FROM sysadmin WHERE s_id = ?", (user_id,))
        admin = cursor.fetchone()
        conn.close()

        #same shit as above
        if admin:
            sid, sname, spass = admin
            if check_password_hash(spass, password):
                session["e_id"] = sid
                session["first_name"] = sname
                session["role"] = "sysadmin"
                return redirect("/home")

        return render_template("login.html", error="Invalid ID or password.") # if both checks fail it reloads page and sends an error message

    return render_template("login.html") # مش عارف القحبنة دي معناها ايه

@auth_bp.route("/logout") # حاجة بنت مرا قبل الدالة عشان تروح لصفحة تانية
def logout():
    session.clear()
    return redirect("/login")

@auth_bp.route("/home")
def home():
    if "e_id" not in session: # if session ends return to login page
        return redirect("/login")

    e_id = session.get("e_id")
    role = session.get("role")
    msg = session.pop("msg", None) # incase u do an action that requires showing message on screen. the handler takes it from session, deletes it and then dispalys it
    error = session.pop("error", None) # same ass message
    today_date = datetime.now().strftime("%A, %B %d, %Y") # uses builtin function to get the machines current date

    conn = get_db()
    cursor = conn.cursor()

    #retrieves statistical data to display on sysadmin home page
    if role == "sysadmin":
        cursor.execute("SELECT COUNT(*) FROM Employee")
        (total_employees,) = cursor.fetchone()
        cursor.execute("SELECT COUNT(*) FROM Leave_request WHERE status = 'Pending'")
        (pending_leaves,) = cursor.fetchone()
        cursor.execute("SELECT COUNT(*) FROM Warning")
        (warning_count,) = cursor.fetchone()
        conn.close()

        # loads the actual home html page and puts all this data inside it
        return render_template(
            "home.html",
            first_name=session.get("first_name"),
            role=role,
            today_date=today_date,
            total_employees=total_employees,
            pending_leaves=pending_leaves,
            warning_count=warning_count,
            msg=msg,
            error=error
        )

    cursor.execute(
        "SELECT CONVERT(varchar(5), check_in_time, 108), CONVERT(varchar(5), check_out_time, 108) "
        "FROM Attendance WHERE e_id = ? AND att_date = CAST(GETDATE() AS DATE)",
        (e_id,)
    )
    today_att = cursor.fetchone()

    cursor.execute(
        "SELECT CONVERT(varchar(10), att_date, 23), "
        "CONVERT(varchar(5), check_in_time, 108), "
        "CONVERT(varchar(5), check_out_time, 108) "
        "FROM Attendance WHERE e_id = ? ORDER BY att_date DESC",
        (e_id,)
    )
    attendance_records = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) FROM Leave_request WHERE e_id = ? AND status = 'Pending'", (e_id,))
    (pending_leaves,) = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) FROM Warning WHERE e_id = ?", (e_id,))
    (warning_count,) = cursor.fetchone()

    conn.close()

    return render_template(
        "home.html",
        first_name=session.get("first_name"),
        role=role,
        today_date=today_date,
        today_att=today_att,
        attendance_records=attendance_records,
        pending_leaves=pending_leaves,
        warning_count=warning_count,
        msg=msg,
        error=error
    )

@auth_bp.route("/clock-in", methods=["POST"])
def clock_in():
    if "e_id" not in session or session.get("role") == "sysadmin":
        return redirect("/login")

    e_id = session.get("e_id")
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT 1 FROM Attendance WHERE e_id = ? AND att_date = CAST(GETDATE() AS DATE)", (e_id,))
    if cursor.fetchone():
        session["error"] = "You have already clocked in today."
    else:
        cursor.execute(
            "INSERT INTO Attendance (e_id, att_date, check_in_time) "
            "VALUES (?, CAST(GETDATE() AS DATE), CAST(GETDATE() AS TIME(0)))",
            (e_id,)
        )
        conn.commit()
        session["msg"] = "Clocked in successfully!"

    conn.close()
    return redirect("/home")

@auth_bp.route("/clock-out", methods=["POST"])
def clock_out():
    if "e_id" not in session or session.get("role") == "sysadmin":
        return redirect("/login")

    e_id = session.get("e_id")
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT check_out_time FROM Attendance WHERE e_id = ? AND att_date = CAST(GETDATE() AS DATE)",
        (e_id,)
    )
    row = cursor.fetchone()

    if not row:
        session["error"] = "You have not clocked in today."
    else:
        (out_time,) = row
        if out_time is not None:
            session["error"] = "You have already clocked out today."
        else:
            cursor.execute(
                "UPDATE Attendance SET check_out_time = CAST(GETDATE() AS TIME(0)) "
                "WHERE e_id = ? AND att_date = CAST(GETDATE() AS DATE)",
                (e_id,)
            )
            conn.commit()
            session["msg"] = "Clocked out successfully!"

    conn.close()
    return redirect("/home")


@auth_bp.route("/about")
def about():
    if "e_id" not in session:
        return redirect("/login")
    return render_template("about.html", first_name=session.get("first_name"), role=session.get("role"))

@auth_bp.route("/change-password", methods=["GET", "POST"])
def change_password():
    if "e_id" not in session:
        return redirect("/login")
    if request.method == "POST":
        from werkzeug.security import generate_password_hash
        new_pass = request.form.get("new_password", "").strip()
        if len(new_pass) < 4:
            return render_template("change_password.html", error="Password must be at least 4 characters.")
        hashed = generate_password_hash(new_pass)
        conn = get_db()
        cursor = conn.cursor()
        if session.get("role") == "sysadmin":
            cursor.execute("UPDATE sysadmin SET password = ? WHERE s_id = ?", (hashed, session.get("e_id")))
        else:
            cursor.execute("UPDATE Employee SET password = ? WHERE e_id = ?", (hashed, session.get("e_id")))
        conn.commit()
        conn.close()
        session["msg"] = "Password updated successfully!"
        return redirect("/home")
    return render_template("change_password.html")
