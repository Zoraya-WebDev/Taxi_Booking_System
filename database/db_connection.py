"""
File name: db_connection.py
Project name: Taxi_Booking _System
Description: Database Connection 
"""

# Standard library import for structured runtime logging
import logging
# Standard library import for OS-agnostic file path manipulation
import os
# Standard library import for SQLite3 relational database access
import sqlite3
# Decorator utility to turn a generator method into a 'with'-statement context manager 
from contextlib import contextmanager

#  Instantiate a module-level logger named after this module (__name__)
logger = logging.getLogger(__name__)

"""Keep the SQLite database alongside this module by default.  
   An explicit path can still be supplied by callers or tests."""
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "taxi_booking.db")

class DatabaseConnection:
    """ Encapsulates the SQLite3 database connection lifecycle and transaction management"""
    def __init__(self, db_path: str = DB_PATH) -> None:
        """ Constructor Method that validates the database path and initializes instance state 
            
            The connection itself is opened lazily by ``get_connection``.  
            The database directory is expanded and normalised, and an existing
            directory-only path is rejected at construction time.
        """
        # Guard clause: reject empty or None path arguements before setting instance attributes
        if not db_path:
            raise ValueError("db_path must be a non-empty database file path")
        
        # Normalize, expand user home and convert path to an absolute filesystem path
        db_path = os.path.abspath(os.path.expanduser(os.fspath(db_path)))
        # Ensure the resolved path does not point to an existing folder instead of a file
        if os.path.isdir(db_path):
            raise ValueError("db_path must point to a database file, not a directory")
        
        # Public instance attribute storing the validated database file path
        self.db_path = db_path
        # Protected instance attribute (encapsulation) holding the connection object until lazily initialized
        self._conn: sqlite3.Connection | None = None
    
    def get_connection(self) -> sqlite3.Connection:
        """ 
        Accessor method implementing  lazy initialization to return the active SQLite3 connection,
        creating it on first request and to avoid locking the database file or slowing down
        UI startup until a query actually runs. Automatically creates the missing parent
        directories and configures row access and foreign key enforcement on connect.
        """
        if self._conn is None:
            # Ensure the parent directory exists before SQLite attempts to create the file
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            # Instantiate and store the sqlite3.Connection object in the protected attribute 
            self._conn = sqlite3.connect(self.db_path)
            # Allows accessing query columns by name (e.g., row["full_name"])
            self._conn.row_factory = sqlite3.Row
            # Explicitly enable foreign key constraint enforcement for this connection session
            self._conn.execute("PRAGMA foreign_keys = ON;")
            # Log successful database initialization for auditing and debugging
            logger.info("Opened local SQLite3 database: %s", self.db_path)
        return self._conn
    
    
    @contextmanager
    def transaction(self):
        """ Context manager method providing atomic commit/rollback behaviour 
            for database operations"""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    
    def close(self) -> None:
        """ Teardown method that safely commits, closes, and resets
            the encapsulated connection"""
        if self._conn is not None:
            try:
                self._conn.commit()
                self._conn.close()
                logger.info("Closed SQLite3 database connection.")
            except sqlite3.Error as err:
                logger.error("Error closing SQLite3 connection: %s", err)
            finally:
                self._conn = None
