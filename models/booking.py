"""
File name: booking.py
Project name: Taxi_Booking _System
Description: Data-access model handling Booking C.R.U.D. operations, buffered 
             driver schedule conflict checking/detection, and booking lifecycle 
             state transitions.
"""
# Standard Library: Record database exceptions into the application log (app.log)
import logging

# Standard library import for SQLite3 relational database access
import sqlite3

# Standard Library: Parse trip dates/times and apply turnaround buffer math
from datetime import datetime, timedelta

# Built-in standard library providing type hints to improve code readability
from typing import Any

# Local configuration to import buffer minutes, payment methods, and formats
import config

# Booking Data Model Class (OOP, Scheduling Math and State Transitions)
class BookingModel:
    """ Encapsulates SQL queries and scheduling conflict rules for 'bookings'. """
    
    def __init__(self, conn: sqlite3.Connection) -> None:
        # Dependency injection to reuse shared SQLite connection
        self.conn = conn
        # Enable column access by name (row["status"], row["fare"])
        self.conn.row_factory = sqlite3.Row 
        self.logger = logging.getLogger(__name__)
        
    #-------------------------------------------------------------------------------
    # User-Defined Write Method (Booking Creation)
    #------------------------------------------------------------------------------
    def create_booking(
        self,
        customer_id: int,
        pickup_location_id: int,
        dropoff_location_id: int,
        trip_date: str,
        start_time: str,
        end_time: str,
        fare: float,
        payment_method: str = "Cash",
    ) -> int:
        """ Insert a new 'Pending' booking record and return its booking_id."""
        if payment_method not in config.PAYMENT_METHODS:
            raise ValueError(
                f"Invalid payment method '{payment_method}'."
                f"Must be one of: {', '.join(config.PAYMENT_METHODS)}."
            )
        if fare <= 0:
            raise ValueError("Trip fare must be greater than zero.")
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                """
                INSERT INTO bookings (
                    customer_id, pickup_location_id, dropoff_location_id,
                    trip_date, start_time, end_time, fare, status, payment_method, payment_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', ?, 'Unpaid')
                """,
                (
                    customer_id,
                    pickup_location_id,
                    dropoff_location_id,
                    trip_date.strip(),
                    start_time.strip(),
                    end_time.strip(),
                    round(float(fare), 2),
                    payment_method,
                ),
            )
            self.conn.commit()
            return int(cursor.lastrowid)
        except sqlite3.Error:
            self.conn.rollback()
            self.logger.exception(
                "Database error creating booking for customer #%s.",
                customer_id,
            )
            raise
        
    # Scheduling and Fleet Availability
    def check_driver_conflict(
        self,
        driver_id: int,
        trip_date: str,
        start_time: str,
        end_time: str,
        buffer_minutes: int = config.BUFFER_MINUTES,
        exclude_booking_id: int | None =None,
    ) -> tuple[bool, str]:
        """ 
        Detects schedule collisions on trip_date by padding [start_time, end_time]
        with buffer_minutes on both sides and checking active driver assignments.
        """
        fmt = f"{config.DATE_FORMAT} {config.TIME_FORMAT}"
        
        # Pad requested window on both sides to guarantee driver travel buffer 
        req_start = datetime.strptime(f"{trip_date} {start_time}", fmt) - timedelta(minutes=buffer_minutes)
        req_end = datetime.strptime(f"{trip_date} {end_time}",fmt) + timedelta(minutes=buffer_minutes)
        
        # Query only active commitments; ignore 'Completed' or 'Cancelled'
        query = """ 
             SELECT booking_id, start_time, end_time, status
             FROM bookings
             WHERE driver_id = ?
               AND trip_date =?
               AND status IN ('Assigned', 'In-Progress')
        """
        params: list[Any] = [driver_id, trip_date.strip()]
        
        # Exclude current booking when re-validating an existing assignment
        if exclude_booking_id is not None:
            query += " AND booking_id <> ?"
            params.append(exclude_booking_id)
        
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        
        for row in cursor.fetchall():
            exist_start = datetime.strptime(f"{trip_date} {row['start_time']}", fmt)
            exist_end = datetime.strptime(f"{trip_date} {row['end_time']}", fmt)
            
            # Standard half-open interval intersection test
            if req_start < exist_end and req_end > exist_start:
                return(
                    True,
                    f"Conflict with Booking #{row['booking_id']} ({row['start_time']}-{row['end_time']},"
                    f"{row['status']}) within {buffer_minutes}-min buffer."
                )
        
        return False, "Driver schedule is available."
    
    def is_any_driver_available(
        self,
        trip_date: str,
        start_time: str,
        end_time: str,
        buffer_minutes: int = config.BUFFER_MINUTES,
    ) -> bool:
        """ Return True if at least one active driver has no schedule conflict."""
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            SELECT d.driver_id
            FROM drivers d
            INNER JOIN users u on d.user_id = u.user_id
            WHERE u.is_active = 1
            """
        )
        active_driver_ids = [row["driver_id"] for row in cursor.fetchall()]
        if not active_driver_ids:
            return False 
        
        # Short-circuit on first conflict-free driver found
        for drv_id in active_driver_ids:
            conflict, _ = self.check_driver_conflict(drv_id, trip_date, start_time, end_time, buffer_minutes)
            if not conflict:
                return True
            
        return False
    
    #---------------------------------------------------------------------------------
    #  User-Defined Read Methods (Joined Booking Queries)
    #----------------------------------------------------------------------------------
    def get_by_id(self, booking_id: int) -> dict[str, Any] | None:
        """ Return full booking details joined with locations, customer, and driver."""
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            SELECT b.*,
                   p.name AS pickup_name, d_loc.name AS dropoff_name,
                   cu_u.full_name AS customer_name, cu_u.phone AS customer_phone,
                   dr_u.full_name AS driver_name, dr.license_plate
            FROM bookings b
            INNER JOIN locations p ON b.pickup_location_id = p.location_id
            INNER JOIN locations d_loc ON b.dropoff_location_id = d_loc.location_id
            INNER JOIN customers c ON b.customer_id = c.customer_id
            INNER JOIN users cu_u ON c.user_id = cu_u.user_id
            LEFT JOIN drivers dr ON b.driver_id = dr.driver_id
            LEFT JOIN users dr_u ON dr.user_id = dr_u.user_id
            WHERE b.booking_id = ?
            """,
            (booking_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_by_customer(self, customer_id: int) -> list[dict[str, Any]]:
        """ Return all bookings for a specific customer ordered newest - first."""
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            SELECT b.booking_id, p.name AS pickup_name, d_loc.name AS dropoff_name,
                   b.trip_date, b.start_time, b.end_time, b.fare, b.status,
                   b.payment_method, b.payment_status,
                   COALESCE(dr_u.full_name, 'Unassigned') AS driver_name,
                   COALESCE(dr.license_plate, '--') AS license_plate
            FROM bookings b
            INNER JOIN locations p ON b.pickup_location_id = p.location_id
            INNER JOIN locations d_loc ON b.dropoff_location_id = d_loc.location_id
            LEFT JOIN drivers dr ON b.driver_id = dr.driver_id
            LEFT JOIN users dr_u ON dr.user_id = dr_u.user_id
            WHERE b.customer_id = ?
            ORDER BY b.trip_date DESC, b.start_time DESC
            """,
            (customer_id,),
        )
        return [dict(r) for r in cursor.fetchall()]
    
    def get_by_driver(self, driver_id: int) -> list[dict[str, Any]]:
        """ Return chronological trip schedule assigned to a specific driver."""
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            SELECT b.booking_id, cu_u.full_name AS customer_name, cu_u.phone AS customer_phone,
                   p.name AS pickup_name, d_loc.name AS dropoff_name,
                   b.trip_date, b.start_time, b.end_time, b.fare, b.status,
                   b.payment_method, b.payment_status
            FROM bookings b
            INNER JOIN customers c ON b.customer_id = c.customer_id
            INNER JOIN users cu_u ON c.user_id = cu_u.user_id
            INNER JOIN locations p ON b.pickup_location_id = p.location_id
            INNER JOIN locations d_loc ON b.dropoff_location_id = d_loc.location_id
            WHERE b.driver_id = ?
            ORDER BY b.trip_date ASC, b.start_time ASC
            """,
            (driver_id,),
        )
        return [dict(r) for r in cursor.fetchall()]
    
    def get_all_bookings(self, status_filter: str | None = None) -> list[dict[str, Any]]:
        """ Return all bookings across the system, optionally filtered by status."""
        cursor = self.conn.cursor()
        sql = """ 
            SELECT b.booking_id, cu_u.full_name AS customer_name,
                   COALESCE(dr_u.full_name, 'Unassigned') AS driver_name,
                   p.name AS pickup_name, d_loc.name AS dropoff_name,
                   b.trip_date, b.start_time, b.end_time, b.fare, b.status,
                   b.payment_status
            FROM bookings b
            INNER JOIN customers c ON b.customer_id = c.customer_id
            INNER JOIN users cu_u ON c.user_id = cu_u.user_id
            INNER JOIN locations p ON b.pickup_location_id = p.location_id
            INNER JOIN locations d_loc ON b.dropoff_location_id = d_loc.location_id
            LEFT JOIN drivers dr ON b.driver_id = dr.driver_id
            LEFT JOIN users dr_u ON dr.user_id = dr_u.user_id
        """
        if status_filter and status_filter != "All":
            cursor.execute(sql + "WHERE b.status = ? ORDER BY b.trip_date DESC, b.start_time DESC", (status_filter,))
        else:
            cursor.execute(sql + "ORDER BY b.trip_date DESC, b.start_time DESC")
        return [dict(r) for r in cursor.fetchall()]
    
    #--------------------------------------------------------------------------------
    # User-Defined Lifecycle State Transition Methods (Business Rules)
    #--------------------------------------------------------------------------------
    def assign_driver(self, booking_id: int, driver_id: int) -> None:
        """ Assign a conflict-free driver and transition status to 'Assigned'. """
        booking = self.get_by_id(booking_id)
        if booking is None:
            raise ValueError(f"Booking #{booking_id} is not found")
        
        if booking["status"] in ("Completed", "Cancelled"):
            raise ValueError(
                f"Cannot assign a driver to a {booking['status']} booking."
            )
        
        # Enforce buffered schedule conflict check at model level
        has_conflict, conflict_msg = self.check_driver_conflict(
            driver_id=driver_id,
            trip_date=booking["trip_date"],
            start_time=booking["start_time"],
            end_time=booking["end_time"],
            exclude_booking_id=booking_id,
        )
        if has_conflict:
            raise ValueError(conflict_msg)
        
        try:
            self.conn.execute(
                "UPDATE bookings SET driver_id = ?, status = 'Assigned' WHERE booking_id = ?",
                (driver_id, booking_id),
            )
            self.conn.commit()
        except sqlite3.Error:
            self.conn.rollback()
            self.logger.exception(
                "Database error assigning driver #%s to booking #%s.",
                driver_id,
                booking_id,
            )
            raise
        
    def update_status(self, booking_id: int, new_status: str) -> None:
        """ Validate domain status and advance a booking's lifecycle state."""
        # Restrict status to config.BOOKING_STATUSES
        if new_status not in config.BOOKING_STATUSES:
            raise ValueError(
                f"Invalid booking status '{new_status}'."
                f"Must be one of: {', '.join(config.BOOKING_STATUSES)}."
            )
            
        try:
            self.conn.execute(
                "UPDATE bookings SET status = ? WHERE booking_id = ?",
                (new_status, booking_id),
            )
            self.conn.commit()
        except sqlite3.Error:
            self.conn.rollback()
            self.logger.exception(
                "Database error updating status for booking #%s.", booking_id
            )
            raise
    
    def confirm_payment(self, booking_id: int) -> None:
        """ Mark a booking's payment_status as 'Paid' (Point of Sale(POS) or Cash settled)."""
        try:
            self.conn.execute(
                "UPDATE bookings SET payment_status = 'Paid' WHERE booking_id = ?",
                (booking_id,),
                )
            self.conn.commit()
        except sqlite3.Error:
            self.conn.rollback()
            self.logger.exception(
                "Database error confirming payment for booking #%s.",
                booking_id,
            )
            raise
    
    def cancel_booking(self, booking_id: int, cancelled_by: str, reason: str) -> None:
        """ Cancel an active booking and record who cancelled and why."""
        booking = self.get_by_id(booking_id)
        if booking is None:
            raise ValueError(f"Booking #{booking_id} is not found.")
        
        # Completed or already cancelled trips cannot be cancelled
        if booking["status"] in ("Completed", "Cancelled"):
            raise ValueError(
                f"Booking #{booking_id} is already {booking['status']}."
            )
        
        clean_reason = (reason or "").strip() or "No reason provided."
        
        try:
            self.conn.execute(
                """ 
                UPDATE bookings
                SET status = 'Cancelled', cancelled_by = ?, cancellation_reason = ?
                WHERE booking_id = ?
                """,
                (cancelled_by.strip(), clean_reason, booking_id),
            )
            self.conn.commit()
        except sqlite3.Error:
            self.conn.rollback()
            self.logger.exception(
                "Database error cancelling booking#%s.", booking_id
            )
            raise
