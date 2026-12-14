import sqlite3
from werkzeug.security import generate_password_hash

DB = "restokin.db"

AKUN = [
    # (username, password, role)
    ("pemilik.test", "Pemilik123!", "pemilik"),
    ("raka.staf",    "Staf12345!",  "staf"),
    ("staf.kunci",   "Staf12345!",  "staf"),   # akun khusus uji kunci 5x salah
]

db = sqlite3.connect(DB)
db.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        gagal_login INTEGER NOT NULL DEFAULT 0,
        terkunci_sampai TEXT,
        role TEXT NOT NULL DEFAULT 'staf'
    )
""")

for username, password, role in AKUN:
    ada = db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
    if ada:
        print(f"Lewati (sudah ada): {username}")
        continue
    db.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, generate_password_hash(password), role),
    )
    print(f"Dibuat: {username} ({role})")

db.commit()
db.close()