""" 
File name: test_booking_workflows.py
Project name: Taxi_Booking_System
Description: Unit test suite verifying the four core booking workflows against
             the production DatabaseSchemaManager DDL schema:
             1. Booking a trip (zone fare calculation and persistence)
             2. Cancelling a trip:
                 - Customer cancellation for upcoming Pending/Assigned trips
                 - Administrator at any active stage
                 - Driver last-minute cancellation on active assigned trips
             3. Assigning a driver ( conflict-free dispatch and status update)
             4. Prevent overlapping bookings (time-window & buffer collisions)
             5. Multi-Report CSV Exports & Period Validation
"""
# Standard library: Provide structured unit test assertions and fixtures
import unittest

# Standard library: Spin up isolated in-memory SQLite databases per test
import sqlite3

# Standard library: Generate valid future dates and temporary export paths
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile

# Local Controller and State Manager under test
from database.schema import DatabaseSchemaManager
from controllers.admin_controller import AdminController
from controllers.customer_controller import CustomerController
from controllers.driver_controller import DriverController
from utils.session import SessionManager

#==============================================================
# CORE BOOKING WORKFLOW TEST SUITE
# =============================================================
class TestBookingWorkflows(unittest.TestCase):
    """ Tests booking, role-based cancellations, driver dispatch, and overlaps."""
    
    def setUp(self) -> None:
        self.conn= sqlite3.connect(":memory:")
        self.conn.row_factory=sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        
        # Apply the exact production DDL schema (including CHECK constraints)
        # NOTE: DatabaseSchemaManager.SCHEMMA_SQL must match the current production schema for test validity.
        self.conn.executescript(DatabaseSchemaManager.SCHEMA_SQL)
        self.conn.execute("PRAGMA foreign_keys = ON;")
        
        
        # Seed 1 Administrator, 1 Customer, 1 Driver, 2 Trinidad location hubs
        self.conn.execute(
            """ 
            INSERT INTO users (user_id, full_name, email, password, phone, address, role)
            VALUES
                (1, 'System Dispatcher', 'admin@tbs.tt', 'admin123', '868-600-0001',
                '12 Independence Square, Port of Spain', 'Administrator'),
                (4, 'Alicia Ramnarine', 'alicia.cust@tbs.tt', 'cust123', '868-345-8890',
                '22 Freeport Mission Road, Freeport', 'Customer'),
                (2, 'Devon Maharaj', 'devon.driver@tbs.tt', 'driver123', '868-712-3401',
                '45 Southern Main Road, Couva', 'Driver')
            """
        )
        self.conn.execute(
            "INSERT INTO customers(customer_id, user_id, national_id) VALUES (1, 4, '19960412008')"
        )
        self.conn.execute(
            """ 
            INSERT INTO drivers (driver_id, user_id, license_plate, vehicle_model, license_number)
            VALUES (1, 2, 'PCD 1234', 'Toyota Corolla', '148291B')
            """
        )
        self.conn.execute(
            """ 
            INSERT INTO locations (location_id, name, city_town, street, area_code, zone)
            VALUES
                (1, 'City Fate Transit Hub', 'Port of Spain', 'South Quay', 'POS-1', 1),
                (55, 'Freeport Flyover / St. Marys Junction', 'Freeport', 'Sir Solomon Hochoy Highway', 'CTT-01', 4)
            """
        )
        self.conn.commit()
        
        # Initialize role-specific sessions and controllers matched to seeded user_ids
        self.admin_session = SessionManager()
        self.admin_session.start_session(
            {
                "user_id": 1,
                "full_name": "System Dispatcher",
                "email": "admin@tbs.tt",
                "role": "Administrator",
            }
        )
        self.admin_ctrl = AdminController(self.conn, self.admin_session)
        
        self.customer_session = SessionManager()
        self.customer_session.start_session(
            {
                "user_id": 4,
                "customer_id": 1,
                "full_name": "Alicia Ramnarine",
                "email": "alicia.cust@tbs.tt",
                "role": "Customer",
            }
        )
        self.customer_ctrl = CustomerController(self.conn, self.customer_session)
        
        self.driver_session = SessionManager()
        self.driver_session.start_session(
            {
                "user_id": 2,
                "driver_id": 1,
                "full_name": "Devon Maharaj",
                "email": "devon.driver@tbs.tt",
                "role": "Driver",
            }
        )
        self.driver_ctrl = DriverController(self.conn, self.driver_session)
        
        # Guarantees all test trip date are in the future
        self.trip_date = (datetime.now()+ timedelta(days=1)).strftime("%Y-%m-%d")
    
    def tearDown(self) -> None:
        """ Closes the in-memory SQLite connection after each test."""
        self.conn.close()
    
    #=====================================================================
    #  TEST CASE 1: BOOKING A TRIP
    #=====================================================================
    def test_01_booking_a_trip_succeeds_with_calculated_fare(self) -> None:
        """ Customer can book a valid future trip and receive calculated TT$ fare."""
        ok, msg = self.customer_ctrl.create_booking(
            pickup_location_id=1,          # Zone 1 (Port of Spain)
            dropoff_location_id=55,        # Zone 4 (Freeport)
            trip_date=self.trip_date,
            start_time="09:00",
            end_time="09:45",
            payment_method="Cash",
        )
        
        self.assertTrue(ok, F"Expected booking to succeed, got: {msg}")
        self.assertIn("Booking #1 confirmed", msg)
        
        row = self.conn.execute(
            "SELECT * FROM bookings WHERE booking_id = 1"
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["status"], "Pending")
        self.assertEqual(row["payment_method"], "Cash")
        self.assertGreater(float(row["fare"]), 0.0)
    
    #===================================================================================
    # TEST CASE 2A: CANCELLING A TRIP (ADMINISTRATOR)
    #===================================================================================
    def test_02a_admin_cancels_trip(self) -> None:
        """ Administrator can cancel Pending, Assigned, or In-Progress trips at any time"""
        self.customer_ctrl.create_booking(
            pickup_location_id=1,          # Zone 1 (Port of Spain)
            dropoff_location_id=55,        # Zone 4 (Freeport)
            trip_date=self.trip_date,
            start_time="10:00",
            end_time="10:45",
        )
        self.admin_ctrl.assign_driver(booking_id=1, driver_id=1)
        self.driver_ctrl.start_trip(booking_id=1)
        
        # Even while In-Progress, Administrator cancellation succeeds
        admin_ok, admin_msg = self.admin_ctrl.cancel_booking(
            booking_id=1,
            reason="Highway closure emergency override",
        )
        self.assertTrue(admin_ok)
        self.assertIn("cancelled", admin_msg.lower())
        
        row = self.conn.execute(
            "SELECT status, cancelled_by, cancellation_reason FROM bookings WHERE booking_id = 1"
        ).fetchone()
        self.assertEqual(row["status"], "Cancelled")
        self.assertEqual(row["cancelled_by"], "Administrator")
        self.assertEqual(
            row["cancellation_reason"], "Highway closure emergency override"
        )
   
    
    #========================================================================
    # TEST CASE 2B: CANCELLING A TRIP (CUSTOMER - UPCOMING RIDES)
    #========================================================================
    def test_02b_customer_cancels_upcoming_trip_and_blocked_once_started(self) -> None:
        """ Customer can cancel an upcoming Pending/Assigned rides, but not In-Progress."""
        # Booking #1: Upcoming ride cancelled by Customer
        self.customer_ctrl.create_booking(
            pickup_location_id=1,          # Zone 1 (Port of Spain)
            dropoff_location_id=55,        # Zone 4 (Freeport)
            trip_date=self.trip_date,
            start_time="11:00",
            end_time="11:45",  
            payment_method="Cash",
        )
        
        cancel_ok, cancel_msg = self.customer_ctrl.cancel_booking(
            booking_id=1,
            reason="Family Emergency.",
        )
        self.assertTrue(cancel_ok)
        self.assertIn("cancelled", cancel_msg.lower())
        
        row1 = self.conn.execute(
            " SELECT status, cancelled_by, cancellation_reason FROM bookings WHERE booking_id = 1"
        ).fetchone()
        self.assertEqual(row1["status"], "Cancelled")
        self.assertEqual(row1["cancelled_by"], "Customer")
        self.assertEqual(row1["cancellation_reason"], "Family Emergency.")
        
        # Booking # 2: Started ('In-Progress') -> Customer cancellation blocked
        self.customer_ctrl.create_booking(
            pickup_location_id=1,          # Zone 1 (Port of Spain)
            dropoff_location_id=55,        # Zone 4 (Freeport)
            trip_date=self.trip_date,
            start_time="12:00",
            end_time="12:45",          
        )
        self.admin_ctrl.assign_driver(booking_id=2, driver_id=1)
        self.driver_ctrl.start_trip(booking_id=2)
        
        blocked_ok, blocked_msg = self.customer_ctrl.cancel_booking(
            booking_id=2, reason="Changed my mind"
        )
        self.assertFalse(blocked_ok)
        self.assertIn("In-Progress", blocked_msg)
    
    #========================================================================
    # TEST CASE 2C: CANCELLING A TRIP (DRIVER - LAST-MINUTE CANCELLATIONS)
    #========================================================================
    def test_02c_driver_reports_last_minute_cancellation(self) -> None:
        """ Driver can report a last-minute cancellation with a valid reason."""
        self.customer_ctrl.create_booking(
            pickup_location_id=1,          # Zone 1 (Port of Spain)
            dropoff_location_id=55,        # Zone 4 (Freeport)
            trip_date=self.trip_date,
            start_time="13:00",
            end_time="13:45", 
        )
        self.admin_ctrl.assign_driver(booking_id=1, driver_id=1)
        
        # Reason under 5 characters must be rejected
        short_ok, short_msg = self.driver_ctrl.report_cancellation(
            booking_id=1, reason="Flat"
        )
        self.assertFalse(short_ok)
        self.assertIn("at least 5 characters", short_msg)
        
        # Valid last-minute cancellation reason succeeds
        drv_ok, drv_msg = self.driver_ctrl.report_cancellation(
            booking_id=1,
            reason="Unexpected vehicle tyre blowout en route to pickup passenger",
        )
        self.assertTrue(drv_ok)
        self.assertIn("cancellation recorded", drv_msg.lower())
        
        row = self.conn.execute(
            "SELECT status, cancelled_by, cancellation_reason FROM bookings WHERE booking_id = 1"
        ).fetchone()
        self.assertEqual(row["status"], "Cancelled")
        self.assertEqual(row["cancelled_by"], "Driver")
        self.assertEqual(
            row["cancellation_reason"],
            "Unexpected vehicle tyre blowout en route to pickup passenger",
        )
    
    #===========================================================================
    # TEST CASE 3: ASSIGN A DRIVER
    #===========================================================================
    def test_03_assigning_a_driver_transitions_booking_to_assigned(self) -> None:
        """ Administrator can assign an available driver to a Pending booking."""
        self.customer_ctrl.create_booking(
            pickup_location_id=1,          # Zone 1 (Port of Spain)
            dropoff_location_id=55,        # Zone 4 (Freeport)
            trip_date=self.trip_date,
            start_time="15:00",
            end_time="15:45",
        )
        
        assign_ok, assign_msg = self.admin_ctrl.assign_driver(
            booking_id=1,
            driver_id=1,
        )
        self.assertTrue(assign_ok)
        self.assertIn("assigned", assign_msg.lower())
        
        row = self.conn.execute(
            "SELECT driver_id, status FROM bookings WHERE booking_id = 1"
        ).fetchone()
        self.assertEqual(row["driver_id"], 1)
        self.assertEqual(row["status"], "Assigned")
    
    #====================================================================
    # TEST CASE 4: PREVENTING OVERLAPPING BOOKINGS
    #====================================================================
    def test_04_preventing_overlapping_bookings_for_driver_and_fleet(self) -> None:
        """ System blocks overlapping bookings and assignments within buffer window (15-minutes)"""
        # Step 1: Book and assign Driver #1 from 16:00 to 16:45
        ok1, _ =self.customer_ctrl.create_booking(
            pickup_location_id=1,          # Zone 1 (Port of Spain)
            dropoff_location_id=55,        # Zone 4 (Freeport)
            trip_date=self.trip_date,
            start_time="16:00",
            end_time="16:45",
        )
        self.assertTrue(ok1)
        
        assign1_ok, _=self.admin_ctrl.assign_driver(booking_id=1, driver_id=1)
        self.assertTrue(assign1_ok)
        
        # Step 2 : Only 1 Active Driver exists and is booked 16:00-16:45 (+15m buffer);
        # second customer booking at 16:30-17:14 must be rejected as unavailable
        ok2, msg2 = self.customer_ctrl.create_booking(
            pickup_location_id=55,          # Zone 1 (Port of Spain)
            dropoff_location_id=1,        # Zone 4 (Freeport)
            trip_date=self.trip_date,
            start_time="16:30",
            end_time="17:15",
        )
        self.assertFalse(ok2)
        self.assertIn("Unavailable", msg2)
        
        # Step 3: Even if Admin creates a booking at 16:50 (inside the 15-min)
        #         turnaround buffer after 16:45), assigning Driver #1 must be blocked
        admin_ok, _ =self.admin_ctrl.create_booking(
            customer_id=1,
            pickup_location_id=55,          # Zone 1 (Port of Spain)
            dropoff_location_id=1,        # Zone 4 (Freeport)
            trip_date=self.trip_date,
            start_time="16:30",
            end_time="17:30",
        )
        self.assertTrue(admin_ok)
        
        assign2_ok, assign2_msg = self.admin_ctrl.assign_driver(
            booking_id=2, driver_id=1
        )
        self.assertFalse(assign2_ok)
        self.assertIn("Assignment Blocked", assign2_msg)
        
    #====================================================================
    # TEST CASE 5: MULTI-REPORT CSV EXPORTS & PERIOD VALIDATION
    #====================================================================
    def test_05_multi_report_csv_exports(self) -> None:
        """ Admin can export Bookings, Revenue, and Audit CSVs and invalid period are rejected."""
        ym = self.trip_date[:7]  # Extracts 'YYYY-MM' from self.trip_date
        
        # Create and complete a paid booking so Bookings, Revenue, and Audit logs all have rows
        self.customer_ctrl.create_booking(
            pickup_location_id=1,
            dropoff_location_id=55,
            trip_date=self.trip_date,
            start_time="08:00",
            end_time="08:45",
            payment_method="Debit Card",
        )
        self.admin_ctrl.assign_driver(booking_id=1, driver_id=1)
        self.driver_ctrl.start_trip(booking_id=1)
        self.driver_ctrl.complete_trip(booking_id=1)
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path= Path(tmp_dir)
            
            # 1. Monthly Booking CSV
            b_path = tmp_path / f"tbs_bookings_{ym}.csv"
            ok_b, _ = self.admin_ctrl.export_report_csv("Monthly Bookings", ym, str(b_path))
            self.assertTrue(ok_b)
            self.assertTrue(b_path.exists())
            self.assertIn("Booking ID,Trip Date", b_path.read_text(encoding="utf-8"))
            
            # 2. Monthly Revenue CSV
            r_path = tmp_path / f"tbs_revenue_{ym}.csv"
            ok_r, _ = self.admin_ctrl.export_report_csv("Monthly Revenue", ym, str(r_path))
            self.assertTrue(ok_r)
            self.assertTrue(r_path.exists())
            self.assertIn("Collected Revenue (TT$)", r_path.read_text(encoding="utf-8"))
            
            # 3. System Audit Trail CSV (uses current UTC YYYY-MM from SQLite datetime('now'))
            audit_ym = datetime.now(timezone.utc).strftime("%Y-%m")
            a_path = tmp_path / f"tbs_audit_{audit_ym}.csv"
            ok_a, _ = self.admin_ctrl.export_report_csv("System Audit Trail", audit_ym, str(a_path))
            self.assertTrue(ok_a)
            self.assertTrue(a_path.exists())
            self.assertIn("CSV_REPORT_EXPORTED", a_path.read_text(encoding="utf-8"))
            
            # 4. Invalid YYYY-MM format (e.g., month '13') is cleanly rejected
            bad_ok, bad_msg = self.admin_ctrl.export_report_csv("Monthly Bookings", "2026-13")
            self.assertFalse(bad_ok)
            self.assertIn("YYYY-MM", bad_msg)
        
if __name__ == "__main__": 
    unittest.main()
