import sqlite3
c = sqlite3.connect("db_restokin.db")
for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='sqlite_sequence'"):
    print(t, c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])