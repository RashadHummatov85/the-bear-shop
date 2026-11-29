import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")


def connect(path=":memory:"):
    con = sqlite3.connect(str(path), check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def create_tables(con):
    con.executescript(SCHEMA.read_text(encoding="utf-8"))


def is_empty(con):
    row = con.execute("SELECT name FROM sqlite_master WHERE name = 'products'").fetchone()
    return row is None
