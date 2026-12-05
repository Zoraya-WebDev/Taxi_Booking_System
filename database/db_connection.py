"""
File name: db_connection.py
Project name: Taxi_Booking _System
Description: Database Connection 
"""
import logging
import os
import sqlite3
from contextlib import contextmanager



logger = logging.getLogger(__name__)

# Keep the SQLite database alongside this module by default.  An explicit path
# can still be supplied by callers or tests.
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "taxi_booking.db")


class DatabaseConnection:
    
    def __init__(self, db_path: str = DB_PATH) -> None:
        """Create a database connection wrapper.

        The connection itself is opened lazily by ``get_connection``.  The
        database directory is expanded and normalised, and an existing
        directory-only path is rejected at construction time.
        """
        if not db_path:
            raise ValueError("db_path must be a non-empty database file path")

        db_path = os.path.abspath(os.path.expanduser(os.fspath(db_path)))
        if os.path.isdir(db_path):
            raise ValueError("db_path must point to a database file, not a directory")

        self.db_path = db_path
        self._conn: sqlite3.Connection | None = None
    
    def get_connection(self) -> sqlite3.Connection:
        if self._conn is None:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            self._conn = sqlite3.connect(self.db_path)
            #Allows accessing query columns by name (e.g., row["full_name"])
            self._conn.row_factory = sqlite3.Row
            #Must be executed per connection in Python's sqlite3 module
            self._conn.execute("PRAGMA foreign_keys = ON;")
            logger.info("Opened local SQLite3 database: %s", self.db_path)
        return self._conn
    
    
    @contextmanager
    def transaction(self):
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    
    def close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.commit()
                self._conn.close()
                logger.info("Closed SQLite3 database connection.")
            except sqlite3.Error as err:
                logger.error("Error closing SQLite3 connection: %s", err)
            finally:
                self._conn = None
