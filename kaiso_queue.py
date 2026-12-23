"""Private, local host-stand queue. Use opaque tickets, never phone numbers."""
import sqlite3
from uuid import uuid4


class Waitlist:
    def __init__(self, path, restaurant):
        if not restaurant:
            raise ValueError("Restaurant required")
        self.restaurant = restaurant
        self.db = sqlite3.connect(path, timeout=5)
        self.db.execute("""CREATE TABLE IF NOT EXISTS waiting (
            id INTEGER PRIMARY KEY, restaurant TEXT NOT NULL, ticket TEXT UNIQUE,
            guests INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'waiting',
            table_id TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        self.db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS active_seats
            ON waiting(restaurant,table_id) WHERE state='seated'""")

    def join(self, guests):
        if type(guests) is not int or guests < 1:
            raise ValueError("Positive party size required")
        ticket = uuid4().hex
        with self.db:
            self.db.execute("INSERT INTO waiting(restaurant,ticket,guests) VALUES (?,?,?)",
                            (self.restaurant, ticket, guests))
        return ticket

    def pending(self):
        return self.db.execute("""SELECT ticket,guests,state FROM waiting
            WHERE restaurant=? AND state IN ('waiting','called') ORDER BY id""",
                               (self.restaurant,)).fetchall()

    def call_next(self, capacity):
        if type(capacity) is not int or capacity < 1:
            raise ValueError("Positive table capacity required")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("""SELECT ticket FROM waiting WHERE restaurant=?
                AND state='waiting' AND guests<=? ORDER BY id LIMIT 1""",
                                  (self.restaurant, capacity)).fetchone()
            if row:
                self.db.execute("UPDATE waiting SET state='called' WHERE ticket=?", row)
                return row[0]

    def transition(self, ticket, state, table_id=None):
        allowed = {"seated": ("called",), "cancelled": ("waiting","called"),
                   "finished": ("seated",), "waiting": ("called",)}
        if state not in allowed or (state == "seated" and not table_id):
            raise ValueError("Invalid transition or missing table")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT state FROM waiting WHERE restaurant=? AND ticket=?",
                                  (self.restaurant, ticket)).fetchone()
            if not row or row[0] not in allowed[state]:
                raise ValueError("Unknown ticket or invalid transition")
            self.db.execute("UPDATE waiting SET state=?,table_id=? WHERE ticket=?",
                            (state, table_id if state == "seated" else None, ticket))

    def close(self):
        self.db.close()
