"""
File name: customer.py
Project name: Taxi_Booking _System
Description: Data-access model handling SQLite CRUD operations for Customer
             profiles joined with base User account records.
"""
# Standard library import for SQLite3 relational database access
import sqlite3

# Built-in standard library providing type hints to improve code readability 
from typing import Any 

# Standard Library: Record authentication event and database exceptions
import logging

# Local validation utility for the self registration modal and the customer booking a taxi
from utils.validators import Validators

# Customer Data Model Class (OOP Building Blocks and Data Persistence)
class CustomerModel:
    """ Encapsulates SQL queries joining 'customers' and 'users' tables."""
    
    # Class Attribute: Shared base query avoids duplicating column lists
    _BASE_SELECT =""" 
            SELECT
            c.customer_id,
            c.user_id,
            c.national_id,
            u.full_name,
            u.email,
            u.phone,
            u.address,
            u.role,
            u.is_active,
            u.created_at
        FROM customers c
        JOIN users u ON c.user_id = u.user_id
    """
    
    def __init__(self, conn: sqlite3.Connection) -> None:
        # Dependency injection: Reuse shared SQLite connection
        self.conn = conn
        # Enable column access by name (row["national_id"])
        self.conn.row_factory = sqlite3.Row
        self.logger = logging.getLogger(__name__)
        
    #-------------------------------------------------------------------------------------
    #  User-Defined Read Methods (Queries)
    #-------------------------------------------------------------------------------------
    def get_by_customer_id(self, customer_id: int) -> dict[str, Any] | None:
        """ Return a single customer record joined with user details by customer_id."""
        cursor = self.conn.cursor()
        cursor.execute(
            f"{self._BASE_SELECT} WHERE c.customer_id = ?",
            (customer_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_by_user_id(self, user_id: int) -> dict[str, Any] | None:
        """ Return a single customer record joined with User details by user_id."""
        cursor = self.conn.cursor()
        cursor.execute(
            f"{self._BASE_SELECT} WHERE c.user_id = ?",
            (user_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_by_national_id(self, national_id: str) -> dict[str, Any] | None:
        """ Return a single customer record by national_id"""
        cursor = self.conn.cursor()
        cursor.execute(
            f"{self._BASE_SELECT} WHERE c.national_id = ?",
            (national_id.strip(),),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_customers(self, active_only: bool = False) -> list[dict[str, Any]]:
        """ Return all customer records joined with user account fields."""
        cursor = self.conn.cursor()
        sql = self._BASE_SELECT
        if active_only:
            sql += " WHERE u.is_active = 1"
        sql += " ORDER BY c.customer_id DESC"
        
        cursor.execute(sql)
        return [dict(r) for r in cursor.fetchall()]
    
    #--------------------------------------------------------------------------------
    # User-Defined Write Methods (Atomic Transactions)
    #--------------------------------------------------------------------------------        
    def create_customer_account(
        self,
        full_name: str,
        email: str,
        password: str,
        phone: str,
        address: str,
        national_id: str,
        is_active: bool = True,
    ) -> int:
        """ Create a new user and linked customer profile; return customer_id."""
        clean_name = (full_name or "").strip()
        clean_email = (email or "").strip().lower()
        clean_password = (password or"").strip()
        clean_phone = (phone or "").strip()
        clean_address = (address or "").strip()
        clean_nid = (national_id or "").strip()
        
        # Enforce centralized validation rules even when called directly
        is_valid, val_msg = Validators.validate_registration(
            full_name=clean_name,
            email=clean_email,
            password=clean_password,
            phone=clean_phone,
            address=clean_address,
            national_id=clean_nid,
            require_national_id=True,
        )
        if not is_valid:
            raise ValueError(val_msg)
        
        # Convert Python bool to SQLite integer flag ( 1 = active, 0 = inactive)
        active_flag = 1 if is_active else 0
        
        try:
            cursor = self.conn.cursor()
            # Insert base account into 'users'
            cursor.execute(
                """ 
                INSERT INTO users (full_name, email, password, phone, address, role, is_active)
                VALUES (?, ?, ?, ?, ?, 'Customer', ?)
                """,
                (clean_name, clean_email, clean_password, clean_phone, clean_address, active_flag),
            )
            user_id = int(cursor.lastrowid)
            
            # Insert linked profile into 'customers'     
            cursor.execute(
                """
                INSERT INTO customers (user_id, national_id)
                VALUES (?, ?)
                """,
                (user_id, clean_nid),
            ) 
            customer_id= int(cursor.lastrowid)
            
            # Commit both inserts together so orphan user rows never occur
            self.conn.commit()
            return customer_id
        
        except sqlite3.Error as e:
            self.conn.rollback()
            print(f"Database error in update_customer_profile: {e}")
            raise
        
    def update_customer_profile(
        self,
        customer_id: int,
        full_name: str,
        phone: str,
        address: str,
        national_id: str,
    ) -> None:
        """ Update editabe contact and national ID details for an existing customer."""
        # Confirm customer exists before attempting updates
        existing = self.get_by_customer_id(customer_id)
        if existing is None:
            raise ValueError(f"Customer #{customer_id} not found.")

        clean_name = (full_name or "").strip()
        clean_phone = (phone or "").strip()
        clean_address = (address or "").strip()
        clean_nid = (national_id or "").strip()
        
        # Enforce non-empty fields, phone regex, and ID length
        if not all([clean_name, clean_phone, clean_address, clean_nid]):
            raise ValueError("Name, phone, address, and National ID are required.")
        
        phone_ok, phone_msg = Validators.validate_phone(clean_phone)
        if not phone_ok:
            raise ValueError(phone_msg)
        
        if len(clean_nid) < 5:
            raise ValueError(
                " National Identification Number must be at least 5 characters."
            )
        
        try: 
            cursor = self.conn.cursor()
            # Update shared contact columns on 'users'
            cursor.execute(
                """ 
                UPDATE users
                SET full_name = ?, phone = ?, address = ?
                WHERE user_id = ?
                """,
                (
                    clean_name,
                    clean_phone,
                    clean_address,
                    existing["user_id"]
                    ),
            )
            
            # Update customer-specific National ID on 'customers'
            cursor.execute(
                """
                UPDATE customers
                SET national_id = ?
                WHERE customer_id =?
                """,
                (clean_nid, customer_id),
            )
            self.conn.commit()
            
        except sqlite3.Error as e:
            self.conn.rollback()
            print(f"Database error in update_customer_profile: {e}")
            raise
