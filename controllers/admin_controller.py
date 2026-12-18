"""
File name: admin_controller.py
Project name: Taxi_Booking _System
Description: Administrator business logic for user/driver management, 
             location and tarrif-zone configurations,conflict-checked 
             booking/driver assignment, audit trail retrieval, and CSV reporting.
"""

# Standard Library to record administrative operations and database errors
import logging

# Standard Library - Catch integrity/operational errors from SQLite models
import sqlite3

# Standard Library: Validate YYYY-MM calendar period strings
from datetime import datetime

# Standard Library: Provide type annotations for returned record dicts
from typing import Any

# Local configuration: Import app constants and standardized formats
import config

#Local Data-Access  Models : Delegate SQLite CRUD operations via composition 
from models.booking import BookingModel
from models.customer import CustomerModel
from models.driver import DriverModel
from models.location import LocationModel
from models.user import UserModel
from models.report import ReportModel

# Local Utilities: Pricing, validation, session RBAC, and CSV export
from utils.report_exporter import ReportExporter
from utils.session import SessionManager
from utils.validators import Validators
from utils.fare_calculator import FareCalculator

# Administrator Controller Class (Composition, Role-Based Access Control (RBAC) and Business Logic)
class AdminController:
    """ Coordinates privileged Administrator workflows across models and utils."""
    
    def __init__(self, conn: sqlite3.Connection, session: SessionManager) -> None:
        # Dependency injection for reuse of shared SQLite connection and session
        self.conn = conn
        self.session = session
        self.logger = logging.getLogger(__name__)
        
        # Delegate all database access to specialized models (Composition OOP)
        self.user = UserModel(conn)
        self.driver = DriverModel(conn)
        self.customer = CustomerModel(conn)
        self.location = LocationModel(conn)
        self.booking = BookingModel(conn)
        self.report = ReportModel(conn)
        
        self.fare_calculator = FareCalculator(conn)
        
    #------------------------------------------------------------------------------------------
    # Encapsulated RBAC and Period Validation Helpers
    #------------------------------------------------------------------------------------------
    def _is_authorized(self) -> bool:
        """ Verify that an authenticated Administrator owns the active session."""
        return self.session.has_role("Administrator")
    
    @staticmethod
    def _validate_year_month(year_month: str) -> tuple[bool, str]:
        """ Ensure reporting period strictly matches 'YYYY-MM' (7 chars)."""
        clean_ym = (year_month or "").strip()
        try:
            datetime.strptime(clean_ym, "%Y-%m")
            if len(clean_ym) != 7:
                return False, "Month must strictly follow YYYY-MM format (e.g., 2026-11)."
            return True, clean_ym
        except ValueError:
            return False, "Invalid month. Please enter a valid calendar month in YYYY-MM format (e.g., 2026-11). "
#--------------------------------------------------------------------------------------------------------------------
# 𝟭. 𝗨𝘀𝗲𝗿 & 𝗗𝗿𝗶𝘃𝗲𝗿 𝗠𝗮𝗻𝗮𝗴𝗲𝗺𝗲𝗻𝘁
#--------------------------------------------------------------------------------------------------------------------
    def get_all_users(self, role_filter: str = "All") -> list[dict[str, Any]]:
        """ Return system user accounts filtered by role for admin inspection."""
        if not self._is_authorized():
            return []
        return self.user.get_all_users(role_filter)
    
    def get_all_customers(self, active_only: bool = False) -> list[dict[str, Any]]:
        """Return registered customer profiles for admin lookup and booking creation."""
        if not self._is_authorized():
            return []
        return self.customer.get_all_customers(active_only=active_only)
    
    def get_all_drivers(self) -> list[dict[str, Any]]:
        """ Return all registered drivers (active and deactivated)."""
        if not self._is_authorized():
            return []
        return self.driver.get_all_drivers()
    
    def get_active_drivers(self) -> list[dict[str, Any]]:
        """ Return only active drivers eligible for trip dispatch."""
        if not self._is_authorized():
            return []
        return self.driver.get_active_drivers()
    
    def update_driver_vehicle(
        self,
        driver_id: int,
        license_plate: str,
        vehicle_model: str,
        license_number: str,
    ) -> tuple[bool, str]:
        """ Validate and update a driver's assigned vehicle and license info."""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."
        
        valid, msg = Validators.validate_driver_details(license_plate, vehicle_model, license_number)
        if not valid:
            return False, msg
        
        try:
            self.driver.update_driver_vehicle(driver_id, license_plate, vehicle_model, license_number)
            self.report.log_audit(
                self.session.user_id,
                "Administrator",
                "DRIVER_VEHICLE_UPDATED",
                f"drivers:{driver_id}",
                f"Updated Driver #{driver_id} vehicle to"
                f"{vehicle_model.strip()} ({license_plate.strip().upper()}).",
            )
            return True, f"Driver #{driver_id} fleet details updated."
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.IntegrityError:
            self.logger.exception("Integrity error updating driver vehicle details.")
            self.conn.rollback()
            return False, "Update failed: License plate or driver's license number already belongs to another driver."
        except sqlite3.Error as err:
            self.logger.exception(f"Error updating driver vehicle details for driver #{driver_id}")
            return False, f"Database error: {err}"
    
    def set_user_active_status(self, target_user_id: int, is_active: bool) -> tuple[bool, str]:
        """ Activate or deactivate a user account while preventing self-lockout."""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."
        
        try:
            self.user.set_active_status(target_user_id, is_active, acting_user_id=self.session.user_id)
        except ValueError as err:
            return False, str(err)
        
        action_label = "activated" if is_active else "deactivated"
        self.report.log_audit(
            self.session.user_id,
            "Administrator",
            "USER_STATUS_UPDATED",
            f"users:{target_user_id}",
            f"Administrator {action_label} user account #{target_user_id}."
        )
        return True, f"User #{target_user_id} has been {action_label}."

#--------------------------------------------------------------------------------------------------------------------
# 2. Location and Fare-zone Management 
#--------------------------------------------------------------------------------------------------------------------
    def get_all_locations(self) -> list[dict[str, Any]]:
        """ Return all configured Trinidad and Tobago pickup/drop-off locations/hubs."""
        return self.location.get_all_locations()

    def create_location(
        self,
        name: str,
        city_town: str,
        street: str,
        area_code: str, 
        zone_str: str,
    ) -> tuple[bool, str]:
        """ Validate hub attributes and add a new active tariff-zone location."""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."
        
        valid, msg, zone = Validators.validate_location(name, city_town, street, area_code, zone_str)
        if not valid:
            return False, msg 
        
        try:
            loc_id = self.location.create_location(name, city_town, street, area_code, zone)
            self.report.log_audit(
                self.session.user_id,
                "Administrator",
                "LOCATION_CREATED",
                f"locations: {loc_id}",
                f"Added Location '{name.strip()}' in {city_town.strip()} (Tariff Zone {zone})."
            )
            return True, f"Location '{name.strip()}' (Zone {zone}) created successfully."
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.IntegrityError:
            self.conn.rollback()
            return False, f"A location named '{name.strip()}' already exists."
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error creating location")
            return False, f"Database error: {err}"
        
    def update_location(
        self,
        location_id: int,
        name: str,
        city_town: str,
        street: str,
        area_code: str,
        zone_str: str,
        is_active: bool,
    ) -> tuple[bool, str]:
        """ Validate and update an existing hub's address, zone or active state."""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."

        if self.location.get_by_id(location_id) is None:
            return False, f"Location #{location_id} could not be found."

        valid, msg, zone = Validators.validate_location(name, city_town, street, area_code, zone_str)
        if not valid:
            return False, msg

        try:
            self.location.update_location(location_id, name, city_town, street, area_code, zone, is_active)
            self.report.log_audit(
                self.session.user_id,
                "Administrator",
                "LOCATION_UPDATED",
                f"locations:{location_id}",
                f"Updated Location #{location_id} ('{name.strip()}', Zone {zone}, Active={is_active}).",
            )
            return True, f"Location '{name.strip()}' updated successfully."
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.IntegrityError:
            self.conn.rollback()
            return False, "Update failed: Another location already uses that name."
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error updating location")
            return False, f"Database error: {err}"
        
    def delete_location(self, location_id: int) -> tuple[bool, str]:
        """  Delete an unused or unwanted location hub, or deactivate it if referenced by trips."""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges are required."
        
        loc = self.location.get_by_id(location_id)
        if loc is None: 
            return False, f"Location #{location_id} could not be found."
        
        # Check if any existing bookings reference this location
        usage_row = self.conn.execute(
            """ 
            SELECT COUNT(*) AS cnt
            FROM bookings
            WHERE pickup_location_id = ? OR dropoff_location_id = ?
            """,
            (location_id, location_id),
        ).fetchone()
        in_use = int(usage_row["cnt"]) > 0 if usage_row else False
        
        try: 
            if in_use:
                # Preserve referential integrity by soft-deactivating used locatio hubs
                self.conn.execute(
                    "UPDATE locations SET is_active = 0 WHERE location_id = ?",
                    (location_id,),
                )
                self.conn.commit()
                self.report.log_audit(
                    self.session.user_id,
                    "Administrator",
                    "LOCATION_DEACTIVATED",
                    f"locations:{location_id}",
                    f"Deactivated Location #{location_id} ('{loc['name']}') because it has an existing booking history.",
                )
                return (
                    True,
                    f"Location '{loc['name']}' has an existing trip history and was set to Inactive.",
                )
            self.conn.execute(
                "DELETE FROM locations WHERE location_id =?",
                (location_id,),
            )
            self.conn.commit()
            self.report.log_audit(
                self.session.user_id,
                "Administrator",
                "LOCATION_DELETED",
                f"locations: {location_id}",
                f"Deleted unused Location #{location_id} ('{loc['name']}')",
            )
            return True, f"Location '{loc['name']}' deleted permanently."
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception(
                "Database error in deleting location #%s", location_id
            )
            return False, f"Database error: {err}"

#--------------------------------------------------------------------------------------------------------------------
# 3. Booking Dispatch, Conflict Verification & Unassignment
#--------------------------------------------------------------------------------------------------------------------
    def create_booking(
        self,
        customer_id: int,
        pickup_location_id: int,
        dropoff_location_id:int,
        trip_date: str,
        start_time: str,
        end_time: str,
        payment_method: str ="Cash",
    ) -> tuple[bool, str]:
        """Allow an Administrator to create a valid booking for a customer. """
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."
        
        # 1. Verify customer exists and is active
        customer=self.user.get_by_id(customer_id) 
        if customer is None:
            return False, f"Customer #{customer_id}does not exist."
        if customer["is_active"] != 1:
            return False, f"Customer #{customer_id} account is deactivated."
        customer_name = customer["full_name"]
        
        
        # 2. Verfify pickup and drop-off locations exist and are active
        pickup_loc = self.location.get_by_id(pickup_location_id)
        dropoff_loc = self.location.get_by_id(dropoff_location_id)
        if pickup_loc is None or dropoff_loc is None:
            return False, "Invalid Pickup or Drop-off Location ID."
        if pickup_location_id == dropoff_location_id:
            return False, "Pickup and Drop-off locations cannot be the same."
        if pickup_loc["is_active"] != 1 or dropoff_loc["is_active"] != 1:
            return False, "Both Pickup and Drop-off locations must be active."
        
        
        # 3. Validate date and time format
        valid, msg = Validators.validate_booking_schedule(
            pickup_id = pickup_location_id,
            dropoff_id = dropoff_location_id,
            trip_date_str = trip_date,
            start_time_str = start_time,
            end_time_str = end_time,
        )
        if not valid:
            return False, msg
        
        # 4. Calculate trip fare from pickup & dropoff zones
        fare_ok, fare_msg, fare = self.fare_calculator.calculate_zone_fare(
            pickup_location_id, dropoff_location_id
        )
        if not fare_ok:
            return False, fare_msg
        
        # 5. Insert booking and record audit trails
        try:
            booking_id = self.booking.create_booking(
                customer_id=customer_id,
                pickup_location_id=pickup_location_id,
                dropoff_location_id=dropoff_location_id,
                trip_date=trip_date.strip(),
                start_time=start_time.strip(),
                end_time=end_time.strip(),
                fare=fare,
                payment_method=payment_method,
            )
            self.report.log_audit(
                self.session.user_id,
                "Administrator",
                "ADMIN_CREATED_BOOKING",
                f"bookings:{booking_id}",
                (
                    f"Admin created Booking #{booking_id} for {customer_name}"
                    f"Customer #{customer_id} on {trip_date.strip()}"
                    f"({start_time.strip()} - {end_time.strip()})."
                ),
            )
            return(
                True,
                f"Booking #{booking_id} created for {customer_name}"
                f"(Fare: {config.CURRENCY_SYMBOL}{fare:.2f}).",
            )
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error creating booking as an Administrator")
            return False, f"Database error: {err}"
    
    def get_all_bookings(self, status_filter: str = "All") -> list[dict[str, Any]]:
        """ Return all system bookings optionally filtered by lifecycle status."""
        if not self._is_authorized():
            return []
        return self.booking.get_all_bookings(status_filter)

    def verify_driver_availability(
        self,
        driver_id: int,
        booking_id: int,
        buffer_minutes: int = config.BUFFER_MINUTES,
    ) -> tuple[bool, str]:
        """ Check driver active status and buffered schedule conflicts for a trip."""
        if not isinstance(buffer_minutes, int) or buffer_minutes < 0:
            return False, "Turnaround buffer must be a non-negative whole number of minutes (0 or greater)."
        
        driver = self.driver.get_by_driver_id(driver_id)
        if driver is None:
            return False, f"Driver #{driver_id} does not exist."
        
        if driver["is_active"] != 1:
            return False, f"Driver '{driver['full_name']}' (#{driver_id}) is currently deactivated."
        
        booking = self.booking.get_by_id(booking_id)
        if booking is None:
            return False, "Booking record not found."
        
        has_conflict, reason = self.booking.check_driver_conflict(
            driver_id=driver_id,
            trip_date=booking["trip_date"],
            start_time=booking["start_time"],
            end_time=booking["end_time"],
            buffer_minutes=buffer_minutes,
            exclude_booking_id=booking_id,
        )
        return (not has_conflict), reason

    def assign_driver(
        self,
        booking_id: int,
        driver_id: int,
        buffer_minutes: int = config.BUFFER_MINUTES,
    ) -> tuple[bool, str]:
        """ Assign an available driver to a Pending/Assigned booking with audit log."""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."
        
        booking = self.booking.get_by_id(booking_id)
        if booking is None:
            return False, "Selected booking does not exist."
        
        if booking["status"] not in ("Pending", "Assigned"):
            return False, f"Cannot assign or reassign a driver to a '{booking['status']}' booking."
        
        available, reason = self.verify_driver_availability(driver_id, booking_id, buffer_minutes)
        if not available:
            return False, f"Assignment Blocked: {reason}"
        
        try:
            self.booking.assign_driver(booking_id, driver_id)
            self.report.log_audit(
                self.session.user_id,
                "Administrator",
                "DRIVER_ASSIGNED",
                f"bookings:{booking_id}",
                f"Assigned Driver #{driver_id} to Booking#{booking_id}" 
                f"({booking['trip_date']} {booking['start_time']}-"
                f"{booking['end_time']}, buffer={buffer_minutes}m).",
            )
            return True, f"Driver #{driver_id} assigned to Booking #{booking_id}."
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error assigning driver to booking")
            return False, f"Database error: {err}"
    
    # Confirmation popup window
    def get_booking_confirmation_details(self, booking_id:int) -> dict[str, Any] | None:
        """ Fetches full booking, customer and assigned driver, and route details for the confirmation popup."""
        if not self._is_authorized():
            return None
        
        self.conn.row_factory = sqlite3.Row
        row = self.conn.execute(
            """ 
            SELECT
                b.booking_id,
                b.created_at,
                b.trip_date,
                b.start_time,
                b.end_time,
                b.fare,
                b.payment_method,
                b.status,
                c.customer_id,
                cu.full_name AS customer_name,
                cu.phone AS customer_phone,
                cu.email AS customer_email,
                d.driver_id,
                du.full_name AS driver_name,
                du.phone AS driver_phone,
                du.email AS driver_email,
                d.license_plate,
                d.vehicle_model,
                d.license_number,
                p.name AS pickup_name,
                p.street AS pickup_street,
                p.city_town AS pickup_city,
                p.zone AS pickup_zone,
                dl.name AS dropoff_name,
                dl.street AS dropoff_street,
                dl.city_town AS dropoff_city,
                dl.zone AS dropoff_zone
            FROM bookings b
            JOIN customers c ON b.customer_id = c.customer_id
            JOIN users cu ON c.user_id = cu.user_id
            LEFT JOIN drivers d ON b.driver_id = d.driver_id
            LEFT JOIN users du ON d.user_id = du.user_id
            JOIN locations p ON b.pickup_location_id = p.location_id
            JOIN locations dl ON b.dropoff_location_id = dl.location_id
            WHERE b.booking_id = ?
            """,
            (booking_id,),
        ).fetchone()
        if row is None:
            return None
        
        data = dict(row)
        data["created_at"] = data.get("created_at") or "Recorded at Booking"
        data["pickup_address"] = (
            f"{data['pickup_name']} - {data['pickup_street']}, {data['pickup_city']} (Zone {data['pickup_zone']})"
        )
        data["dropoff_address"] = (
            f"{data['dropoff_name']} - {data['dropoff_street']}, {data['dropoff_city']} (Zone {data['dropoff_zone']})"    
        )
        return data
        
    def unassign_driver(self, booking_id:int, reason: str ="Driver unassigned by Administrator") -> tuple[bool, str]:
        """ Clears the assigned driver from an 'Assigned' booking and reverts status to 'Pending'. """  
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."
        
        booking = self.booking.get_by_id(booking_id)
        if booking is None:
            return False, "Selected booking does not exist."
        
        if booking["status"] != "Assigned" or booking["driver_id"] is None:
            return False, f"Only 'Assigned' bookings with an active driver can be unassigned (current: {booking['status']})."
        
        previous_driver_id = booking["driver_id"]
        clean_reason = (reason or"").strip() or "Driver unassigned by Administrator"
        
        try:
            self.conn.execute(
                "UPDATE bookings SET driver_id = NULL, status = 'Pending' WHERE booking_id = ?",
                (booking_id,),
            )
            self.conn.commit()
            self.report.log_audit(
                self.session.user_id,
                "Administrator",
                "DRIVER_UNASSIGNED",
                f"bookings:{booking_id}",
                f"Unassigned Driver #{previous_driver_id} from Booking #{booking_id} (reverted to Pending). Reason: {clean_reason}",
            )
            return True, f"Driver #{previous_driver_id} unassigned from Booking #{booking_id}; status reverted to Pending."
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error unassigning driver from booking")
            return False, f"Database error: {err}"

    def cancel_booking(self, booking_id: int, reason: str) -> tuple[bool, str]:
        """ Cancel an active booking on behalf of an Administrator with audit log."""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."
        
        booking = self.booking.get_by_id(booking_id)
        if booking is None:
            return False, "Booking not found."
        
        if booking["status"] in ("Completed", "Cancelled"):
            return False, f"Cannot cancel a '{booking['status']}' booking."
        
        clean_reason = (reason or "").strip() or "Cancelled by the Administrator"
        try:
            self.booking.cancel_booking(booking_id, "Administrator", clean_reason)
            self.report.log_audit(
                self.session.user_id,
                "Administrator",
                "ADMIN_CANCELLED_BOOKING",
                f"bookings:{booking_id}",
                f"Administrator cancelled Booking #{booking_id}. Reason:{clean_reason}",
            )
            return True, f"Booking #{booking_id} has been cancelled."
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error in cancelling booking")
            return False, f"Database error: {err}"
    
    def update_booking_status(self, booking_id: int, new_status: str) -> tuple[bool, str]:
        """ Update the lifecycle status of a booking with business-rule validation and audit logging."""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."
        
        if new_status not in config.BOOKING_STATUSES:
            return(
                False,
                f"Invalid Status '{new_status}'."
                f"Allowed values: {', '.join(config.BOOKING_STATUSES)}.",
            )
        
        booking = self.booking.get_by_id(booking_id)
        if booking is None:
            return False, f"Booking #{booking_id} is not found."
        
        old_status = booking["status"]
        if old_status == new_status:
            return False, f"Booking #{booking_id} is already set to '{new_status}'."
               
        # Prevent advancing a ride that has no assigned driver
        if new_status in ("Assigned", "In-Progress", "Completed") and booking["driver_id"] is None:
            return False, f"Cannot set Booking #{booking_id} to '{new_status}' without an assigned driver."
        
        try:
            if new_status == "Pending":
                # Reverting to Pending also releases the assigned driver
                self.conn.execute(
                    "UPDATE bookings SET driver_id = NULL, status  = 'Pending' WHERE booking_id = ?",
                    (booking_id,),
                )
            elif new_status == "Cancelled":
                self.booking.cancel_booking(
                    booking_id, 
                    "Administrator",
                    "Status updated to Cancelled by Administrator"
                )
            else: 
                self.conn.execute(
                    "UPDATE bookings SET status = ? WHERE booking_id = ?",
                    (new_status, booking_id),
                )               
                
            self.conn.commit()
            self.report.log_audit(
            self.session.user_id,
            "Administrator",
            "BOOKING_STATUS_UPDATED",
            f"bookings: {booking_id}",
            f"Administrator updated Booking #{booking_id} status from '{old_status}' to '{new_status}'.",
        )
            return True, f"Booking #{booking_id} status updated to '{new_status}'."
        except ValueError as val_err:
            return False, str(val_err)
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error updating booking status for #%s", booking_id)
            return False, f"Database error: {err}"
#--------------------------------------------------------------------------------------------------------------------
# 𝟰. 𝗥𝗲𝗽𝗼𝗿𝘁𝘀, 𝗔𝗻𝗮𝗹𝘆𝘁𝗶𝗰𝘀, 𝗔𝘂𝗱𝗶𝘁 𝗟𝗼𝗴𝘀 & 𝗖𝗦𝗩 𝗘𝘅𝗽𝗼𝗿𝘁
#--------------------------------------------------------------------------------------------------------------------

    def get_monthly_kpis(self, year_month: str) -> tuple[bool, str, dict[str, Any]]:
        """ Return monthly TT$ revenue and trip KPIs for a validated 'YYYY-MM'."""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required.", {}
        
        valid, result = self._validate_year_month(year_month)
        if not valid:
            return False, result, {}
        
        try:
            kpis = self.report.get_monthly_kpis(result)
            return True, f"Loaded analytics for {result}.", kpis
        except ValueError as err:
            return False, str(err), {}

    def get_recent_audit_logs(self, limit: int = 100) -> list[dict[str, Any]]:
        """ Return recent system and user audit trail entries for admin review."""
        if not self._is_authorized():
            return []
        safe_limit = max(1, min(int(limit), 1000))
        return self.report.get_recent_audit_logs(safe_limit)
    
    def export_report_csv(
        self,
        report_type: str,
        year_month: str,
        filepath: str | None = None,
    ) -> tuple[bool, str]:
        """ Export Monthly Bookings, Monthly Revenue, or System Audit reports to CSV and log the action"""
        if not self._is_authorized():
            return False, "Unauthorized: Administrator privileges required."
        
        valid, result = self._validate_year_month(year_month)
        if not valid:
            return False, result
        
        report_map ={
            "Monthly Bookings":(
                "tbs_bookings",
                "bookings",
                self.report.get_monthly_export_rows,
            ),
            "Monthly Revenue":(
                "tbs_revenue",
                "bookings",
                self.report.get_monthly_revenue_export_rows,
            ),
            "System Audit Trail":(
                "tbs_audit",
                "audit_logs",
                self.report.get_audit_export_rows,
            ),
        }
        if report_type not in report_map:
            return False, f"Invalid report type selected: '{report_type}'."    
        
        prefix, target_entity, query_fn = report_map[report_type]
        try:
            headers, rows = query_fn(result)
        except ValueError as err:
            return False, str(err)
        
        if not rows:
            return False, f"No {report_type.lower()} records found for {result}."
        try:
            saved_path = ReportExporter.export_to_csv(
                headers=headers,
                rows=rows,
                filepath=filepath,
                prefix=f"{prefix}_{result}",
            )
        except OSError as io_err:
            self.logger.exception("File I/O error exporting %s CSV report", report_type)
            return (
                False, 
                f"Unable to save CSV file (close the file if open in Excel and verify folder permissions):\n{io_err}",
            )
        try:
             self.report.log_audit(
                 self.session.user_id,
                 "Administrator",
                 "CSV_REPORT_EXPORTED",
                 target_entity,
                 f"Exported {report_type} report for {result} to '{saved_path}'.",
            )
        except sqlite3.Error:
             self.conn.rollback()
             self.logger.exception("Failed to log CSV export audit entry")
        
        return True, f"Monthly {report_type} report exported to:\n{saved_path}"
        
    
    def export_monthly_csv(self, year_month:str, filepath: str | None = None) -> tuple[bool,str]:
        """ Backward-compatible wrapper for exporting monthly bookings records. Export a month's booking records to CSV and log the export action."""
        return self.export_report_csv("Monthly Bookings", year_month, filepath)
    
