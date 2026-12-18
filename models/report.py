"""
File name: report.py
Project name: Taxi_Booking _System
Description: Data-access model handling SQLite audit trail persistence,
             monthly revenue reports, trip analytics, and CSV export queries.
"""

# Standard Library: Record database exceptions into the application log (app.log)
import logging

# Standard Library to validate YYYY-MM period strings before LIKE queries
import re

# Standard library import for SQLite3 relational database access
import sqlite3

# Built-in standard library providing type hints to improve code readability
from typing import Any 

from datetime import datetime

import config

#  Report Data Model Class (OOP Building Blocks & Analytics Queries)
class ReportModel:
    """ Encapsulates SQL queries for audit logs, KPI metrics, and CSV exports."""
    
    # Class attribute: Enforces strict 'YYYY-MM' month filter formatting
    _YEAR_MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

    
    def __init__(self, conn: sqlite3.Connection) -> None:
        # Dependency injection to reuse shared SQLite connection
        self.conn = conn 
        # Enforce column access by name (row["collected_revenue"])
        self.conn.row_factory = sqlite3.Row
        self.logger = logging.getLogger(__name__)
    
    #-----------------------------------------------------------------------------
    # Encapsulated Helper Method
    #-----------------------------------------------------------------------------
    @classmethod
    def _normalize_year_month(cls, year_month: str) -> str:
        """ Validate and strip a 'YYYY-MM'string to prevent wildcard injection"""
        clean_ym = (year_month or "").strip()
        if not cls._YEAR_MONTH_PATTERN.match(clean_ym):
            raise ValueError(
                f"Invalid reporting period '{year_month}'."
                "Expected format: YYYY-MM (e.g., 2026-11)."
            )
        return clean_ym
    
    #-----------------------------------------------------------------------------
    # User-Defined Write Method (Audit Trail Persistence)
    #-----------------------------------------------------------------------------
    def log_audit(
        self,
        actor_user_id: int | None,
        actor_role: str,
        action_type: str,
        target_entity: str,
        details: str,
    ) -> None:
        """ Insert and commit a system or user audit log entry."""
        try:
            self.conn.execute(
                """ 
                INSERT INTO audit_logs (actor_user_id, actor_role, action_type, target_entity, details)
                VALUES (?, ?, ?, ?, ?)
                """,
                (actor_user_id, actor_role.strip(), action_type.strip().upper(), target_entity.strip(), details.strip(),),
            )
            self.conn.commit()
        except sqlite3.Error:
            self.conn.rollback()
            self.logger.exception(
                "Database error writing audit log (%s on %s).",
                action_type,
                target_entity,
            )
            raise
        
    #-----------------------------------------------------------------------------
    # User-Defined Reporting and Analytics Queries (Business Logic)
    #-----------------------------------------------------------------------------           
    def get_monthly_kpis(self, year_month: str) -> dict[str, Any]:
        """ Returns aggregated trip counts and TT$ revenue metrics for 'YYYY-MM'."""
        clean_ym = self._normalize_year_month(year_month)
        
        cursor = self.conn.cursor()
        # Using COALESCE so empty months return 0 / 0.0 instead of SQL NULL
        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_bookings,
                COALESCE(SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END), 0) AS completed_trips,
                COALESCE(SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END), 0) AS cancelled_trips,
                COALESCE(SUM(CASE WHEN status IN('Pending', 'Assigned', 'In-Progress') THEN 1 ELSE 0 END),0) AS active_trips,
                COALESCE(SUM(CASE WHEN status = 'Completed' AND payment_status = 'Paid' THEN fare ELSE 0.0 END), 0.0) AS collected_revenue,
                COALESCE(SUM(CASE WHEN status = 'Completed' AND payment_status = 'Unpaid' THEN fare ELSE 0.0 END), 0.0) AS pending_revenue
            FROM bookings
            WHERE trip_date LIKE ?
            """,
            (f"{clean_ym}%",),
        )
        row = cursor.fetchone()
        return dict(row) if row else {}
    
    def get_monthly_export_rows(self, year_month: str) -> tuple[list[str], list[list[Any]]]:
        """ Returns (headers, rows) for CSV export of a month's bookings"""
        clean_ym = self._normalize_year_month(year_month)
        
        headers = [
            "Booking ID",
            "Trip Date",
            "Start Time",
            "End Time",
            "Customer",
            "Driver",
            "Pickup Location",
            "Drop-off Location",
            "Fare (TT$)",
            "Status",
            "Payment Method",
            "Payment Status",
            "Cancelled By",
            "Cancellation Reason",
        ]
        
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            SELECT b.booking_id, b.trip_date, b.start_time, b.end_time,
                   cu_u.full_name AS customer_name,
                   COALESCE(dr_u.full_name, 'Unassigned') AS driver_name,
                   p.name AS pickup_name, d_loc.name AS dropoff_name,
                   b.fare, b.status, b.payment_method, b.payment_status,
                   COALESCE(b.cancelled_by, ''), COALESCE(b.cancellation_reason, '')
            FROM bookings b
            INNER JOIN customers c ON b.customer_id = c.customer_id
            INNER JOIN users cu_u ON c.user_id = cu_u.user_id
            INNER JOIN locations p on b.pickup_location_id = p.location_id
            INNER JOIN locations d_loc ON b.dropoff_location_id = d_loc.location_id
            LEFT JOIN drivers dr ON b.driver_id = dr.driver_id
            LEFT JOIN users dr_u ON dr.user_id = dr_u.user_id
            WHERE b.trip_date LIKE ?
            ORDER BY b.trip_date ASC, b.start_time ASC
            """,
            (f"{clean_ym}%",),
        )
        
        # Convert sqlite.Row objects into plain lists for csv.writerows()
        rows = [list(r) for r in cursor.fetchall()]
        return headers, rows
    
    def get_monthly_revenue_export_rows(self, year_month: str) -> tuple[list[str], list[list[Any]]]:
        """Returns (headers, rows) for daily revenue and trip status breakdown in 'YYYY-MM"""
        clean_ym= self._normalize_year_month(year_month)
        
        headers =[
            "Trip Date",
            "Total Bookings",
            "Completed Trips",
            "Cancelled Trips",
            "Active Trips",
            "Collected Revenue (TT$)",
            "Pending Revenue (TT$)",
            "Total Billed (TT$)"
        ]
        
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            SELECT
                trip_date,
                COUNT(*) AS total_bookings,
                COALESCE(SUM (CASE WHEN status = 'Completed' THEN 1 ELSE 0 END),0) AS completed_trips,
                COALESCE(SUM (CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END),0) AS cancelled_trips,
                COALESCE(SUM (CASE WHEN status IN ('Pending', 'Assigned', 'In-Progress') THEN 1 ELSE 0 END), 0) AS active_trips,
                ROUND(COALESCE(SUM (CASE WHEN status = 'Completed' AND payment_status = 'Paid' THEN fare ELSE 0.0 END), 0.0), 2) AS collected_revenue,
                ROUND(COALESCE(SUM (CASE WHEN status = 'Completed' AND payment_status = 'Unpaid' THEN fare ELSE 0.0 END), 0.0), 2) AS pending_revenue,
                ROUND(COALESCE(SUM (CASE WHEN status != 'Cancelled' THEN fare ELSE 0.0 END), 0.0), 2) AS total_billed
            FROM bookings
            WHERE trip_date LIKE ?
            GROUP BY trip_date
            ORDER BY trip_date ASC
            """,
            (f"{clean_ym}%",),
        )
        rows = [list(r) for r in cursor.fetchall()]
        return headers, rows
        
    def get_recent_audit_logs (self, limit: int = 100) -> list[dict[str, Any]]:
        """ Return the most recent audit trail entries with resolved actor names. Populates the on-screen StyleTreeview table."""
        # Safe limit between 1 and 1000 to protect UI memory
        safe_limit = max(1, min(int(limit), 1000))
        
        cursor = self.conn.cursor()
        cursor.execute(
            """ 
            SELECT a.log_id, a.timestamp,
                   COALESCE(u.full_name, 'System') AS actor_name,
                   a.actor_role, a.action_type, a.target_entity, a.details
            FROM audit_logs a
            LEFT JOIN users u ON a.actor_user_id = u.user_id
            ORDER BY a.log_id DESC
            LIMIT ?
            """,
            (safe_limit,),
        )
        return [dict(r) for r in cursor.fetchall()]
     
    def  get_audit_export_rows(self, year_month: str) -> tuple[list[str], list[list[Any]]]:
     """ Returns (headers, rows) for the system audit trail entries in 'YYYY-MM'. Generates the monthly CSV file /exports"""
     clean_ym = self._normalize_year_month(year_month)
     
     headers = [
         "Log ID",
         "Timestamp",
         "User Name",
         "Role",
         "Action Type",
         "Target Entity",
         "Details",
     ]
     cursor = self.conn.cursor()
     cursor.execute(
             """ 
            SELECT a.log_id, a.timestamp,
                   COALESCE(u.full_name, 'System') AS actor_name,
                   a.actor_role, a.action_type, a.target_entity, a.details
            FROM audit_logs a
            LEFT JOIN users u ON a.actor_user_id = u.user_id
            WHERE a.timestamp LIKE?
            ORDER BY a.log_id ASC
            """,
            (f"{clean_ym}%",),
     )
     rows = [list(r) for r in cursor.fetchall()]
     return headers, rows 
