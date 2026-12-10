"""
File name: driver.py
Project name: Taxi_Booking _System
Description: Data-access model handling SQLite CRUD operations for Driver
             accounts, vehicle details, and licensing records
"""
# Standard library import for SQLite3 relational database access
import sqlite3

# Built-in standard library providing type hints to improve code readability
from typing import Any

# Standard Library: Record database exceptions into the application log (app.log)
import logging

# Local validation utility to enforce driver plate, license, and user rules
from utils.validators import Validators

# Driver Data Model Class (OOP Building blocks and Data Persistence)
class DriverModel:
    """ Encapsulates SQL queries joining 'drivers' and 'users' tables"""
    
    # Class Attribute: Shared base query avoids duplicating column lists
    _BASE_SELECT ="""
        SELECT
            d.driver_id, 
            d.user_id, 
            u.full_name, 
            u.email, 
            u.phone, 
            d.license_plate, 
            d.vehicle_model, 
            d.license_number, 
            u.is_active
            FROM drivers d
            INNER JOIN users u ON d.user_id = u.user_id
    """
    
    def __init__(self, conn: sqlite3.Connection) -> None:
        # Dependency injection: Reuse shared SQLite connection
        self.conn = conn
        # Enable column access by name (row["license_plate"]) before cursors run
        self.conn.row_factory = sqlite3.Row # Set row_factory before any cursor is created
        self.logger = logging.getLogger(__name__)
    
    #-----------------------------------------------------------------------------
    # User-Defined Write Methods (Atomic Transactions)
    #-----------------------------------------------------------------------------
    def create_driver_account(
        self,
        full_name: str,
        email: str,
        password: str,
        phone: str,
        address: str,
        license_plate: str,
        vehicle_model: str,
        license_number: str,
    ) -> int:
        """ Validate and atomically insert User + Driver; return driver_id"""
        clean_name = (full_name or "").strip()
        clean_email = (email or "").strip().lower()
        clean_password = (password or"").strip()
        clean_phone = (phone or "").strip()
        clean_address = (address or "").strip()
        clean_plate = (license_plate or "").strip().upper()
        clean_model = (vehicle_model or "").strip()
        clean_license = (license_number or "").strip().upper()
        
        # Validate personal account fields via Validators (validator.py)
        is_valid, val_msg = Validators.validate_registration(
            full_name=clean_name,
            email=clean_email,
            password=clean_password,
            phone=clean_phone,
            address=clean_address,
            require_national_id=False,
        )
        if not is_valid:
            raise ValueError(val_msg)
        
        # Validate Trinidad and Tobago plate and license format
        drv_valid, drv_msg = Validators.validate_driver_details(
            license_plate=clean_plate,
            vehicle_model=clean_model,
            license_number=clean_license,
        )
        if not drv_valid:
            raise ValueError(drv_msg)
        try:
            cursor = self.conn.cursor()

            # Insert base account record with role='Driver'
            cursor.execute(
                """
                INSERT INTO users (full_name, email, password, phone, address, role, is_active)
                VALUES (?, ?, ?, ?, ?, 'Driver', 1)
                """,
                (clean_name, clean_email, clean_password, clean_phone, clean_address),
            )
            new_user_id = int(cursor.lastrowid)

            # Insert linked vehicle and licensing record into 'drivers'
            cursor.execute(
                """
                INSERT INTO drivers (user_id, license_plate, vehicle_model, license_number)
                VALUES (?, ?, ?, ?)
                """,
                (
                    new_user_id,
                    clean_plate,
                    clean_model,
                    clean_license,
                ),
            )
            new_driver_id = int(cursor.lastrowid)

            # Commit both inserts together so partial account cannot exist
            self.conn.commit()
            return new_driver_id
        except sqlite3.Error as exc:
            self.conn.rollback()
            self.logger.exception("Failed to create driver account")
            raise ValueError(f"Database error: {exc}") from exc
    
    def update_driver_vehicle(
        self, driver_id: int, license_plate: str, vehicle_model: str, license_number: str
    ) -> None:
        """ Validate and update a driver's assigned vehicle and license info."""
        # Confirm driver exists before updating
        if self.get_by_driver_id(driver_id) is None:
            raise ValueError(f"Driver #{driver_id} not found.")
        
        clean_plate = (license_plate or "").strip().upper()
        clean_model = (vehicle_model or "").strip()
        clean_license = (license_number or "").strip().upper()
        
        # Enforce plate and license formatting rules
        drv_valid, drv_msg = Validators.validate_driver_details(
            license_plate=clean_plate,
            vehicle_model=clean_model,
            license_number=clean_license,
        )
        if not drv_valid:
            raise ValueError(drv_msg)
        try:
            self.conn.execute(
                """
                UPDATE drivers
                SET license_plate = ?, vehicle_model = ?, license_number = ?
                WHERE driver_id = ?
                """,
                (clean_plate, clean_model, clean_license, driver_id),
            )
            self.conn.commit()
        except sqlite3.Error as exc:
            self.conn.rollback()
            self.logger.exception(
                "Database error in update_driver_vehicle for driver #%s",
                driver_id,
            )
            raise ValueError(f"Database error: {exc}") from exc
    
    #--------------------------------------------------------------------------------------
    #  User-defined Read Methods (Fleet & Profile Queries)
    #--------------------------------------------------------------------------------------
    def get_by_user_id(self, user_id: int) -> dict[str, Any] | None:
        """ Return a single joined driver record by foreign key user_id."""
        cursor = self.conn.cursor()
        cursor.execute(
            f"{self._BASE_SELECT} WHERE d.user_id = ?",
            (user_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_by_driver_id(self, driver_id: int) -> dict[str, Any] | None:
        """ Return a single joined driver record by primary driver_id."""
        cursor = self.conn.cursor()
        cursor.execute(
            f"{self._BASE_SELECT} WHERE d.driver_id = ?",
            (driver_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_active_drivers(self) -> list[dict[str, Any]]:
        """ Return all active drivers sorted alphabetically for dispatch dropdowns"""
        cursor = self.conn.cursor()
        cursor.execute(
            f""" 
            {self._BASE_SELECT}
            WHERE u.is_active = 1
            ORDER BY u.full_name ASC
            """
        )
        return [dict(r) for r in cursor.fetchall()]
    
    def get_all_drivers(self) -> list[dict[str, Any]]:
        """ Return all drivers with active accounts listed first."""
        cursor = self.conn.cursor()
        cursor.execute(
            f"""
            {self._BASE_SELECT} 
            ORDER BY u.is_active DESC, u.full_name ASC
            """
        )
        return [dict(r) for r in cursor.fetchall()]
