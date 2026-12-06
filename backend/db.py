import pyodbc

def get_db():
    return pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=localhost\\SQLEXPRESS;"
        "DATABASE=Clockedin;"
        "Trusted_Connection=yes;"
    )
