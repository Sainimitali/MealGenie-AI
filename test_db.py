# test_db.py
from db import get_connection

try:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT VERSION();")
    print("Connected to MySQL, version:", cur.fetchone())
    cur.close()
    conn.close()
except Exception as e:
    print("Connection failed:", e)