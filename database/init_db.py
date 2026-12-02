"""Initialise the SQLite database: python database/init_db.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config  # noqa: E402
from database import db  # noqa: E402


def main(path=None):
    path = path or Config.DATABASE
    db.ensure_database(path)
    with db.connect(path) as conn:
        print("Database ready at %s (%d careers, %d rules)" % (path, db.count_rows(conn, "careers"), db.count_rows(conn, "rules")))


if __name__ == "__main__":
    main()
