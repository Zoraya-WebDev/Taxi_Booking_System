"""
File name: driver_controller.py
Project name: Taxi_Booking _System
Description:  Driver business logic for viewing assigned schedules,
              advancing trip lifecycle statuses, confirming Cash/POS 
              payments, and reporting last-minute cancellations received.
"""

# Standard library: Record drive trip transitions and database errors
import logging

# Standard library: Catch SQLite exceptions during status/payment updates
import sqlite3

# Standardlibrary: Provide type annotations for returned schedule dicts
from typing import Any

# Local configuration: Import currency symbol (TT$) for payment logs
import config

# Local Data-Access Models: Delegate booking queries and audit persistence
from models.booking import BookingModel
from models.report import ReportModel

# Local state manager to verify Driver role and ownership via driver_id
from utils.session import SessionManager

# Driver Controller Class (Composition, Ownership RBAC and Trip Rules)
class DriverController:
    """ Coordinates authenticated Driver workflows across Booking and Report models."""
    
    def __init__(self, conn: sqlite3.Connection, session: SessionManager) -> None:
        # Dependency inject: Reuse shared SQLite connection and session
        self.conn = conn
        self.conn.row_factory = sqlite3.Row
        self.session = session
        self.logger = logging.getLogger(__name__)
        
        # Instantiate only the models needed for driver tasks (Composition)
        self.booking = BookingModel(conn)
        self.report = ReportModel(conn)
        
    #-----------------------------------------------------------------------------------------
    # Encapsulated RBAC & Trip Ownership Helper
    #-----------------------------------------------------------------------------------------
    def _get_owned_booking(self, booking_id: int) -> tuple[bool, str, dict[str, Any] | None]:
        """ Verify Driver role and confirm booking_id is assigned to this driver."""
        if not self.session.has_role("Driver") or self.session.driver_id is None:
            return False, "Unauthorized: Active Driver account required.", None
        
        booking = self.booking.get_by_id(booking_id)
        if booking is None or booking["driver_id"] != self.session.driver_id:
            return False, "Booking not found in your assigned schedule.", None
        
        return True, "OK", booking
    
#--------------------------------------------------------------------------------------------------------------------
# 1. View Assigned Jobs 
#--------------------------------------------------------------------------------------------------------------------
    def get_assigned_jobs(self) -> list[dict[str, Any]]:
        """ Return chronological trip schedule assigned to the logged-in driver."""
        if (
            not self.session.has_role("Driver")
            or self.session.driver_id is None
        ):
            return []
        return self.booking.get_by_driver(self.session.driver_id)

#--------------------------------------------------------------------------------------------------------------------
# 2. Start and Complete Assigned Trips (Lifecycle Transitions)
#--------------------------------------------------------------------------------------------------------------------
    def start_trip(self, booking_id: int) -> tuple[bool, str]:
        """ Transition an 'Assigned' trip to 'In-Progress' upon passenger pickup."""
        ok, msg, booking = self._get_owned_booking(booking_id)
        if not ok or booking is None:
            return False, msg
        
        # Only Assigned trips can be started
        if booking["status"] != "Assigned":
            return False, f"Only 'Assigned' trips can be started (current status: {booking['status']})."
        try:
            self.booking.update_status(booking_id, "In-Progress")
            self.report.log_audit(
                self.session.user_id,
                "Driver",
                "TRIP_STARTED",
                f"bookings:{booking_id}",
                f"Driver #{self.session.driver_id} started Booking #{booking_id}.",
            )
            return True, f"Booking #{booking_id} is now In-Progress."
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error starting trip #%s", booking_id)
            return False, f"Database error: {err}"
    
    def complete_trip(self, booking_id: int) -> tuple[bool, str]:
        """ Mark an 'Assigned' or 'In-Progress' trip as 'Completed' at drop-off."""
        ok, msg, booking = self._get_owned_booking(booking_id)
        if not ok or booking is None:
            return False, msg
        
        # Prevent completing Pending, Completed, or Cancelled trips
        if booking["status"] not in ("Assigned", "In-Progress"):
            return False, f"Cannot complete a booking with status '{booking['status']}'."
        try:
            self.booking.update_status(booking_id, "Completed")
            self.report.log_audit(
                self.session.user_id,
                "Driver",
                "TRIP_COMPLETED",
                f"bookings:{booking_id}",
                f"Driver #{self.session.driver_id} completed Booking #{booking_id}."
            )
            return True, f"Booking #{booking_id} marked as Completed."
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error in completing trip #%s", booking_id)
            return False, f"Database error: {err}"

#--------------------------------------------------------------------------------------------------------------------
# 3. Confirm Trip Payment
#--------------------------------------------------------------------------------------------------------------------
    def confirm_payment(self, booking_id: int) -> tuple[bool, str]:
        """Record fare settlement ('Paid') for a non-cancelled assigned trip."""
        ok, msg, booking = self._get_owned_booking(booking_id)
        if not ok or booking is None:
            return False, msg

        # For cancelled rides never collect fare payment
        if booking["status"] == "Cancelled":
            return False, "Cannot confirm payment for a cancelled trip."

        # Prevent duplicate payment confirmation logs
        if booking["payment_status"] == "Paid":
            return False, f"Payment for Booking #{booking_id} is already marked as Paid."

        try:
            self.booking.confirm_payment(booking_id)

            # Tag Credit/Debit Card payments with Local POS (Point of Sale) context
            raw_method = str(booking["payment_method"])
            method_label = (
                f"{raw_method} (Local Bank POS)"
                if raw_method in ("Credit Card", "Debit Card", "Card")
                else raw_method
            )

            self.report.log_audit(
                self.session.user_id,
                "Driver",
                "PAYMENT_CONFIRMED",
                f"bookings:{booking_id}",
                f"Driver confirmed {config.CURRENCY_SYMBOL}{booking['fare']:.2f} ({method_label}) payment for Booking #{booking_id}.",
            )
            return True, f"Payment of {config.CURRENCY_SYMBOL}{booking['fare']:.2f} confirmed for Booking #{booking_id}."
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error confirming payment for #%s", booking_id)
            return False, f"Database error: {err}"
#--------------------------------------------------------------------------------------------------------------------
# 4. Report Last-Minute Cancellation
#--------------------------------------------------------------------------------------------------------------------
    def report_cancellation(self, booking_id: int, reason: str) -> tuple[bool, str]:
        """ Cancel an active assigned trip with a manadatory driver explanation."""
        ok, msg, booking = self._get_owned_booking(booking_id)
        if not ok or booking is None:
            return False, msg
        
        if booking["status"] not in ("Assigned", "In-Progress"):
            return False, f"Cannot cancel a trip with status '{booking['status']}'."
        
        # Drivers must supply a meaningful reason (>= 5 chars)
        clean_reason = (reason or "").strip()
        if len(clean_reason) < 5:
            return False, "Please provide a clear cancellation reason (at least 5 characters )."
        try:
            self.booking.cancel_booking(booking_id, "Driver", clean_reason)
            self.report.log_audit(
                self.session.user_id,
                "Driver",
                "DRIVER_CANCELLED_BOOKING",
                f"bookings:{booking_id}",
                f"Driver #{self.session.driver_id} reported last-minute cancellation on Booking #{booking_id}: {clean_reason}",
            )
            return True, f"Last-minute cancellation recorded for Booking #{booking_id}."
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error recording driver cancellation for #%s", booking_id)
            return False, f"Database error: {err}"
