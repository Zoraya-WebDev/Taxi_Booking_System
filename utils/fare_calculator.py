"""
File name: fare_calculator.py
Project name: Taxi_Booking _System
Description: Database-driven zone tariff calculation for Trinidad and Tobago intra-island
             boundaries, zone matric lookups, short-hop discounts, and remote area surcharges.
"""
# Standard Library: Query active hub records and tarrif zones from SQLite
import sqlite3

# Local configuration: Import currency symbols, base rates, and zone rules
import config

# Fare Calculator Class (OOP Building Blocks & Pricing Business Logic)
class FareCalculator:
    """ Computes validated trip fares between two active locations."""
    
    def __init__(self, conn: sqlite3.Connection) -> None:
        # Dependency injection to reuse shared SQLite connection
        self.conn = conn
        # Enable column access by name (row["area_code"], row["zone"])
        self.conn.row_factory = sqlite3.Row
        
    #------------------------------------------------------------------------------------------------------------
    #  User-Defined Pricing and Boundary Validation Method
    #------------------------------------------------------------------------------------------------------------
    def calculate_zone_fare(
        self, pickup_location_id: int, dropoff_location_id: int
    ) -> tuple[bool, str, float]:
        """
        Calculates the trip fare based on the zone tier difference between two active locations.
        Formula: BASE_FARE + (abs(pickup_zone - dropoff_zone) * PER_ZONE_RATE)

        Args:
            pickup_location_id (int): _description_
            dropoff_location_id (int): _description_

        Returns:
            tuple[bool, str, float]: _description_
        """
        # Origin and Destination hubs must be distinct
        if pickup_location_id == dropoff_location_id:
            return False, "Pickup and Drop-off locations cannot be identical.", 0.0
        
        # Fetch both hubs in a single parameterized query for efficiency
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT location_id, name, area_code, zone, is_active
            FROM locations
            WHERE location_id IN (?, ?)
            """,
            (pickup_location_id, dropoff_location_id),
        )
        rows = {row["location_id"]: row for row in cursor.fetchall()}
        
        pickup = rows.get(pickup_location_id)
        dropoff = rows.get(dropoff_location_id)
        
        # Both hubs must exist and remain active in dispatch
        if pickup is None or dropoff is None:
            return False, "One or both selected locations could not be found.", 0.0
        
        if pickup["is_active"] != 1 or dropoff["is_active"] != 1:
            return False,"One or both selected locations are currently inactive.", 0.0
        
        p_code = str(pickup["area_code"]).strip().upper()
        d_code = str(dropoff["area_code"]).strip().upper()
        p_zone = int(pickup["zone"])
        d_zone = int(dropoff["zone"])
        
        # Enforce Tobago-only / Trinidad-only boundary (no ferry crossings)
        tobago_zone = getattr(config, "TOBAGO_ZONE", 7)
        p_is_tobago = p_code.startswith("TOB") or p_zone == tobago_zone
        d_is_tobago = d_code.startswith("TOB") or d_zone == tobago_zone
        
        if p_is_tobago != d_is_tobago:
            return(
                False,
                "Inter-island bookings between Trinidad and Tobago are not supported.",
                0.0,
            )
        
        # Resolve base tariff from matrix or fallback linear formula
        zone_matrix: dict[tuple[int, int], float] = getattr(
            config, "ZONE_FARE_MATRIX", {}
        )    
        base_fare = zone_matrix.get((p_zone, d_zone))
        
        if base_fare is None:
            zone_difference = abs(p_zone-d_zone)
            base_fare = float(
                config.BASE_FARE + (zone_difference * config.PER_ZONE_RATE)
            )
            
        # Apply same-area short-hop discount or remote area surcharges from 
        adjustment = -config.SAME_AREA_DISCOUNT if p_code == d_code else 0.0
        for code in {p_code, d_code}:
            adjustment += config.AREA_SURCHARGES.get(code, 0.0)
        
        # Enforce the minimum floor so discounts never go below BASE_FARE
        fare = round(max(base_fare + adjustment, float(config.BASE_FARE)), 2)
        
        island_label = "Tobago" if p_is_tobago else f"Zone {p_zone} -> Zone {d_zone}"
        breakdown = f"{config.CURRENCY_SYMBOL}{fare:.2f} ({island_label})"
        return True, breakdown, fare
        
