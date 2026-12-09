"""
File name: user.py
Project name: Taxi_Booking _System
Description: Data Access Layer (DAL) for authentication, user accounts, and role profile lookups.
"""
# Standard library import for SQLite3 relational database access
import sqlite3

# Built-in standard library providing type hints to improve code readability 
from typing import Any

# Abstraction (OOP Pillar), hides complex SQL queries and cursor management behind clean, simple methods
class UserModel:
    """ Single Responsibility Principle (SRP): UserModel class acts as the Data Access Layer,
        handling database interactions for users, keeping SQL completely separate from the GUI.
    """
    # Constructor (__init__) automatically  executes when a UserModel object is instantiated.
    def __init__(self, conn: sqlite3.Connection) -> None:
        # Encapsulation (OOP Pillar) - binds the database connection to this specific object instance ('self')
        self.conn = conn
        # Configures SQLite to return rows as dictionary- like objects instead of plain tuples, making it easier for the GUI to read the data
        self.conn.row_factory = sqlite3.Row
        
    # Instance Methods and SQL Date Query Language (DQL - SELECT)
    def get_by_id(self, user_id: int) -> dict[str, Any] | None:
        """ Retrieves a single user recordby their primary key (user_id)."""
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            SELECT user_id, full_name, email, password, phone, address, role, is_active, created_at
            FROM users
            WHERE user_id = ?
            """,
            (user_id,),
        )
        row =cursor.fetchone()
        return dict(row) if row else None
    
    def get_by_email(self, email: str) -> dict[str, Any] | None:
        """ Retrieves a user record using a case-insensitive email lookup"""
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            SELECT user_id, full_name, email, password, phone, address, role, is_active, created_at
            FROM users
            WHERE LOWER(email) = ?
            """,
            (email.strip().lower(),),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def authenticate(self, email: str, password: str) -> dict[str, Any] | None:
        """ Verifies email and password and returns the user dictionary if matched.
        Expects the user dictionary to contain a 'password' key"""
        user = self.get_by_email(email)
        if user is None or user["password"] != password.strip():
            return None
        # Strips the sensitive 'password' key before passing user data back to the GUI Layer
        user.pop("password", None)
        return user
    
    
    def get_customer_profile(self, user_id: int) -> dict[str, Any] | None:
        cursor = self.conn.cursor()
        cursor.execute(
           "SELECT customer_id, user_id, national_id FROM customers WHERE user_id = ?",
           (user_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    #  .
    def create_customer_account(
        self,
        full_name: str,
        email: str,
        password: str,
        phone: str,
        address: str,
        national_id: str,
    ) -> int:
        """ Creates a new Customer across two related tables ('users' and 'customers').
            GUI Integration called when a user submits the Registration Form.
        """
        cursor = self.conn.cursor()
        # SQL INSERT into the parent 'users' table
        cursor.execute(
            """ 
            INSERT INTO users (full_name, email, password, phone, address, role)
            VALUES (?, ?, ?, ?, ?, 'Customer')
            """,
            (full_name.strip(), email.strip().lower(), password.strip(), phone.strip(), address.strip()),
        )
        # Retrieves the auto-generated Primary Key ('user_id') from the previous INSERT
        new_user_id = int(cursor.lastrowid)
        # SQL INSERT into the child 'customers' table using 'new_user_id' as a Foreign Key
        cursor.execute(
            "INSERT INTO customers (user_id, national_id) VALUES (?, ?)",
            (new_user_id, national_id.strip()),
        )
        # SQL Transaction Commit, saves both inserts permanently to the database file atomically
        self.conn.commit()
        return new_user_id
    
    def create_admin_account(
        self,
        full_name: str,
        email: str,
        password: str,
        phone: str,
        address: str,
    ) -> int:
        """ Inserts a new Administrator record into the 'users' table."""
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            INSERT INTO users (full_name, email, password, phone, address, role)
            VALUES (?, ?, ?, ?, ?, 'Administrator')
            """,
            (full_name.strip(), email.strip().lower(), password.strip(), phone.strip(), address.strip()),
        )
        new_user_id = int(cursor.lastrowid)
        self.conn.commit()
        return new_user_id
    
    def get_all_users(self, role_filter: str | None = None) -> list[dict[str, Any]]:
        """Return all users, optionally filtered by system role. 
           GUI Integration: Populates an Administrator Dashboard table or drop-down filter."""
        cursor = self.conn.cursor()
        # Conditional SQL execution based on GUI filter selection
        if role_filter and role_filter != "All":
            cursor.execute(
                """
                SELECT user_id, full_name, email, phone, address, role, is_active, created_at
                FROM users
                WHERE role = ?
                ORDER BY user_id DESC
                """,
                (role_filter,),
            )
        else:
            cursor.execute(
                """
                SELECT user_id, full_name, email, phone, address, role, is_active, created_at
                FROM users
                ORDER BY user_id ASC
                """
            )
        # Converts all fetched sqlite3.Row items into a list of dicts
        return [dict(r) for r in cursor.fetchall()]

    def set_active_status(
        self,
        user_id: int,
        is_active: bool,
        acting_user_id: int | None = None,
    ) -> None:
        """Activate or suspend a user account while preventing self-lockout."""
        if (
            acting_user_id is not None
            and int(user_id) == int(acting_user_id)
            and not is_active
        ):
            raise ValueError(
                "You cannot suspend your own active Administrator account."
            )

        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT user_id FROM users WHERE user_id = ?",
            (user_id,),
        )
        if cursor.fetchone() is None:
            raise ValueError(f"User account #{user_id} was not found.")

        active_flag = 1 if is_active else 0
        try:
            self.conn.execute(
                "UPDATE users SET is_active = ? WHERE user_id = ?",
                (active_flag, user_id),
            )
            self.conn.commit()
        except sqlite3.Error:
            self.conn.rollback()
            raise
