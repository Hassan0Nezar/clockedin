# clockedin notes

- flask + pyodbc + sql server (localhost\SQLEXPRESS, db Clockedin), jinja templates, plain css
- no json api yet, all routes return pages or redirects (see backend/*_routes.py)
- gui polish done: shared styles in static/base.css, shared nav in templates/_nav.html, logo svg in templates/_logo.html, dropdown script in static/app.js
- page css files (home, dashboard, profile, login) only hold page specific rules
- user wants: minimal look (not "ai looking"), teal accent kept, short lowercase comments, code easy to read
- dark mode: variables in base.css ([data-theme="dark"]), static/theme.js sets the theme in the head, toggle button in _nav.html, saved in localStorage
- nav shows the role under the name, hover/fade transitions are in base.css (respects reduced motion)
- logo.jpeg is no longer used in the pages (still on disk)
- email: Employee.email column (email_update.sql, run in ssms), backend/emailer.py (smtplib), sender login in backend/mail_config.py (gitignored, empty = emails off)
- hr report: backend/report.py builds the txt report, routes /hr/report/download and /hr/report/email in dashboard_routes.py, warning form has an "also email" checkbox
- db_update_2.sql (run in ssms after email_update.sql): leave notes + days_per_year, Notification, Audit_log, Correction_request tables
- backend/extras.py: helpers (notify, log_action, balances), notifications page, clock-out fixes, attendance csv, reports page, "worked" template filter
- dashboard has per-table search (app.js), leave balances check, manager notes, hr date filter, admin activity log; late = check in after 09:15 (LATE_AFTER in extras.py)
- later ideas: new functionality, json api routes, host on laptop for the TA (turn off debug and move secret key first)
- python/venv was not runnable at the end of the gui polish session, so the new pages were not fully test-rendered
