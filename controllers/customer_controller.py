"""
File name: customer_controller.py
Project name: Taxi_Booking _System
Description:  Customer business logic for fare estimates, fleet slow verification,
              taxi bookings, trip history, and cancellations by the Customer.
"""
# Standard library: Record customer booking actions and database errors
import logging

# Standard Library: Catch SQLite exceptions during booking writes/cancels
import sqlite3

# Standard Library: Provide type annotations for returned record dicts
from typing import Any

# Local configuration: Import currency symbols and valid payment methods
import config

# Local Data-Access Models: Delegate SQLite CRUD operations via composition
from models.customer import CustomerModel
from models.booking import BookingModel
from models.location import LocationModel
from models.report import ReportModel

# Local Utilities: Pricing engine, session RBAC, and input validators
from utils.session import SessionManager
from utils.validators import Validators
from utils.fare_calculator import FareCalculator

# Customer Controller Class (Composition, RBAC and Booking Rules)
class CustomerController:
    """ Coordinates authenticated Customer workflows across models and utils."""
    
    def __init__(self, conn: sqlite3.Connection, session: SessionManager) -> None:
        # Dependency injection: Reuse shared SQLite connection and session
        self.conn = conn
        self.conn.row_factory = sqlite3.Row
        self.session = session
        self.logger = logging.getLogger(__name__)
        
        # Instantiate specialized data models and fare calculator (Composition)
        self.customer = CustomerModel(conn)
        self.booking = BookingModel(conn)
        self.location = LocationModel(conn)
        self.report = ReportModel(conn)
        self.fare_calculator = FareCalculator(conn)
        
#--------------------------------------------------------------------------------------------------------
# Encapsulated RBAC Helper
#--------------------------------------------------------------------------------------------------------
    def _is_authorized(self) -> bool:
        """ Verify an authenticated Customer with a valid customer_id is active."""
        return (
            self.session.has_role("Customer")
            and self.session.customer_id is not None
        )
    
    def get_active_locations(self) -> list[dict[str,Any]]:
        """ Return active Trinidad and Tobago pickup/drop-off locations for dropdowns."""
        return self.location.get_active_locations()

#--------------------------------------------------------------------------------------------------------------------
# 1. Zone Fare Estimate & Slot Availability Preview
#--------------------------------------------------------------------------------------------------------------------
    def estimate_fare_and_availability(
        self,
        pickup_location_id: int | None,
        dropoff_location_id: int | None,
        trip_date: str,
        start_time: str,
        end_time: str,
    ) -> tuple[bool, str, float]:
        """ Validate schedule, compute zone tariff, and check fleet capacity."""
        # Validate locations, date/time format, and future timestamp
        valid, msg = Validators.validate_booking_schedule(
            pickup_location_id, dropoff_location_id, trip_date, start_time, end_time
        )
        if not valid:
            return False, msg, 0.0
        
        # Calculate intra-island zone tariff via FareCalculator
        ok, fare_summary, fare = self.fare_calculator.calculate_zone_fare(
            pickup_location_id, dropoff_location_id  # type: ignore[arg-type]
        )
        if not ok:
            return False, fare_summary, 0.0
        
        # Verify at least one active driver is free in requested slot
        slot_open = self.booking.is_any_driver_available(
            trip_date.strip(), start_time.strip(), end_time.strip()
        )
        if not slot_open:
            return (
                False,
                f"Fare Estimate: {fare_summary} - Unavailable: All active drivers are booked during this window.",
                fare,
            )

        return True, f"Fare Estimate: {fare_summary} - Available", fare

#--------------------------------------------------------------------------------------------------------------------
# 2. Confirm Taxi Booking 
#--------------------------------------------------------------------------------------------------------------------
    def create_booking(
        self,
        pickup_location_id: int | None,
        dropoff_location_id: int | None,
        trip_date: str,
        start_time: str,
        end_time: str,
        payment_method: str = "Cash",
    ) -> tuple[bool, str]:
        """ Validate rules, create a 'Pending' taxi ride, and log customer audit."""
        if not self.session.has_role("Customer") or self.session.customer_id is None:
            return False, "Unauthorized: Active Customer account required."
        
        # Restrict payment method to config.PAYMENT_METHODS
        if payment_method not in config.PAYMENT_METHODS:
            return (
                False,
                "Please choose a valid payment method"
                f"({', '.join(config.PAYMENT_METHODS)}).",
            )
        
        # Re-verify schedule, zone fare, and driver availability    
        ok, msg, fare = self.estimate_fare_and_availability(
            pickup_location_id, dropoff_location_id, trip_date, start_time, end_time,
        )
        if not ok:
            return False, msg
        
        try:
            booking_id = self.booking.create_booking(
                customer_id=self.session.customer_id,    #type: ignore[arg-type]
                pickup_location_id=pickup_location_id,   #type: ignore[arg-type]
                dropoff_location_id=dropoff_location_id, #type: ignore[arg-type]
                trip_date=trip_date.strip(),
                start_time=start_time.strip(),
                end_time=end_time.strip(),
                fare=fare,
                payment_method=payment_method,
            )
            self.report.log_audit(
                self.session.user_id,
                "Customer",
                "BOOKING_CREATED",
                f"bookings:{booking_id}",
                f"Customer created Booking #{booking_id} on {trip_date.strip()} ({start_time.strip()}-{end_time.strip()}), {config.CURRENCY_SYMBOL}{fare:.2f}.",
            )
            self.logger.info("Customer #%s created Booking #%s", self.session.customer_id, booking_id)
            return True, f"Booking #{booking_id} confirmed! Estimated fare: {config.CURRENCY_SYMBOL}{fare:.2f}"
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error creating booking")
            return False, f"Database error: {err}"
        
#--------------------------------------------------------------------------------------------------------------------
# 3. View Customer Trip History
#--------------------------------------------------------------------------------------------------------------------
    def get_my_bookings(self) -> list[dict[str,Any]]:
        """ Return all bookings belonging to the currently logged-in customer."""
        if not self._is_authorized():
            return []
        return self.booking.get_by_customer(self.session.customer_id)

#--------------------------------------------------------------------------------------------------------------------
# 4. Cancel Upcoming Trip
#--------------------------------------------------------------------------------------------------------------------
    def cancel_booking(self, booking_id: int, reason: str ="Cancelled by customer") -> tuple[bool, str]:
        """ Allow a customer to cancel their own Pending or Assigned trip."""
        if not self.session.has_role("Customer") or self.session.customer_id is None:
            return False, "Unauthorized: Active Customer account required."
        
        # Ownership check: Prevent one customer from cancelling another's taxi ride
        booking = self.booking.get_by_id(booking_id)
        if booking is None or booking["customer_id"] != self.session.customer_id:
            return False, "Selected booking could not be found."
        
        # Trips already In-Progress or Completed cannot be cancelled by customer
        if booking["status"] not in ("Pending", "Assigned"):
            return False, f"Trip with status '{booking['status']}' can no longer be cancelled."
        
        clean_reason = reason.strip() or "Cancelled by customer"
        try:
            self.booking.cancel_booking(booking_id, "Customer", clean_reason)
            self.report.log_audit(
                self.session.user_id,
                "Customer",
                "CUSTOMER_CANCELLED_BOOKING",
                f"bookings:{booking_id}",
                f"Customer cancelled Booking #{booking_id}. Reason: {clean_reason}",
            )
            return True, f"Booking #{booking_id} has been cancelled."
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error cancelling booking #%s", booking_id)
            return False, f"Database error: {err}"
