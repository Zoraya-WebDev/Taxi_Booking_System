"""
File name: location.py
Project name: Taxi_Booking _System
Description: Data-access model handling SQLite CRUD operations 
             for Trinidad and Tobago pickup/drop-off hubs and their tariff zones.
"""

import logging
import sqlite3
from typing import Any
from utils.validators import Validators

class LocationModel:
    """ Encapsulates SQL queries and tarrif zone rules for 'locations'."""
    
    # Class attribute
    _BASE_SELECT = """
        SELECT
            location_id,
            name,
            country, 
            city_town, 
            street, 
            area_code, 
            zone, 
            is_active
            FROM locations
        """
    
    def __init__(self, conn: sqlite3.Connection) -> None:
        # Dependency injection: Resuse shared SQLite connection
        self.conn = conn 
        # Ensure rows convert cleanly to dicts even if called standalone
        self.conn.row_factory = sqlite3.Row
        self.logger = logging.getLogger(__name__)
    
    #----------------------------------------------------------------------
    # User-defined Read Methods (Hub & Tarrif Zone Queries)
    #----------------------------------------------------------------------
    def get_by_id(self, location_id: int) -> dict[str, Any] | None:
        """ Return a single location hub record by primary location_id."""
        cursor = self.conn.cursor()
        cursor.execute(
            
            f"{self._BASE_SELECT} WHERE location_id = ?",
            (location_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_active_locations(self) -> list[dict[str, Any]]:
        """ Return active hubs ordered by tarrif zone then hub name"""
        cursor = self.conn.cursor()
        cursor.execute(
            f""" 
            {self._BASE_SELECT}
            WHERE is_active = 1
            ORDER BY zone ASC, name ASC
            """
        )
        return [dict(r) for r in cursor.fetchall()]
    
    def get_all_locations(self) -> list[dict[str,Any]]:
        """ Return all hubs with active locations listed first."""
        cursor = self.conn.cursor()
        cursor.execute(
            f""" 
            {self._BASE_SELECT}
            ORDER BY is_active DESC, zone ASC, name ASC
            """
        )
        return [dict(r) for r in cursor.fetchall()]
    
    #-------------------------------------------------------------------
    # User-Defined Write Methods (Validation & Atomic Persistence)
    #-------------------------------------------------------------------
    def create_location(
        self,
        name: str,
        city_town: str,
        street: str,
        area_code: str,
        zone: int,
        country: str = "Trinidad and Tobago",
    ) -> int:
        """ Validate hub attributes and insert a new active location record"""
        clean_name=(name or "").strip()
        clean_city=(city_town or "").strip()
        clean_street=(street or "").strip()
        clean_area =(area_code or "").strip().upper()
        clean_country=(country or "").strip()
        
        # Enforce non-empty address fields and zone >= 1
        is_valid, val_msg, parsed_zone = Validators.validate_location(
            name=clean_name,
            city_town=clean_city,
            street=clean_street,
            area_code=clean_area,
            zone_str=str(zone),
        )
        if not is_valid:
            raise ValueError(val_msg)
        try:
            cursor = self.conn.cursor()
            cursor.execute(
            """ 
            INSERT INTO locations (name, country, city_town, street, area_code, zone, is_active)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (clean_name, clean_country, clean_city, clean_street, clean_area, parsed_zone,),
        )
            self.conn.commit()
            return int(cursor.lastrowid)
    
        except sqlite3.Error:
            self.conn.rollback()
            self.logger.exception("Database error in create_location for hub '%s'", clean_name)
            raise
    
    def update_location(
        self,
        location_id: int,
        name: str,
        city_town: str,
        street: str,
        area_code: str,
        zone: int,
        is_active: bool,
    ) -> None: 
        """ Validate and update an existing location hub and its tarrif zone"""
        # Confirm hub exists before updating
        if self.get_by_id(location_id) is None:
            raise ValueError(f"Location #{location_id} is not found.")
        
        clean_name=(name or "").strip()
        clean_city=(city_town or "").strip()
        clean_street=(street or "").strip()
        clean_area =(area_code or "").strip().upper()
        
        # Enforce non-empty address fields and zone >= 1
        is_valid, val_msg, parsed_zone = Validators.validate_location(
            name=clean_name,
            city_town=clean_city,
            street=clean_street,
            area_code=clean_area,
            zone_str=str(zone),
        )
        if not is_valid:
            raise ValueError(val_msg)
        
        # Convert Python bool to SQLite integer flag ( 1 = active, 0 = inactive)
        active_flag = 1 if is_active else 0
        
        try: 
            self.conn.execute(
        """
        UPDATE locations
        SET name = ?, city_town = ?, street = ?, area_code = ?, zone = ?, is_active = ?
        WHERE location_id = ?
        """,
        (clean_name, clean_city, clean_street, clean_area, parsed_zone, active_flag, location_id,),
    )
            self.conn.commit()
        except sqlite3.Error:
            self.conn.rollback()
            self.logger.exception(
                "Database error in update_location for location #%s.",
                location_id,
            )
            raise
