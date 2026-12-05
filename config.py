"""
File name: config.py
Project name: Taxi_Booking _System
Description: Application-wide constants, database settings, UI dimensions, and business rules 
for the Taxi Booking System
"""

import os
import sqlite3

# Standard Library: Build OS-independent file and directory paths reliably
from pathlib import Path

# Root Directory  and Database Paths of the Project 
# Resolve the projec root dynamically regardless of working directory
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = str (BASE_DIR)

#Local SQLite3 database file and diagnotic log file paths (created automatically by Python's sqlite3 module)
DB_PATH = str(BASE_DIR /"taxi_booking.db")
LOG_FILE = str(BASE_DIR /"app.log")

# UI and Window Configuration 
APP_TITLE = "Taxi Booking System (TBS)"
WINDOW_GEOMETRY = "1100x700"
MIN_WIDTH = 900
MIN_HEIGHT = 600

# 'clam' theme allows custom ttk.Treeview header styling on Windows
UI_THEME = "clam"

# Zoned-based Fare calculation rules(Trinidad and Tobago)
CURRENCY_SYMBOL = "TT$"
BASE_FARE = 25.00           # Base fare for trips within the same tariff zone
PER_ZONE_RATE = 15.00       # Additional charge per zone difference
SAME_AREA_DISCOUNT = 15.00
TOBAGO_ZONE = 7

# Surcharges for remote hubs, beaches, and airports (keyed by user-defined area_code)
AREA_SURCHARGES:dict[str, float] ={
    "DM-06": 30.00,   # Chaguaramas /Five Islands
    "SJL-04": 25.00,  # Santa Cruz
    "SJL-05": 80.00,  # Maracas Bay
    "SJL-06": 80.00,  # Las Cuevas
    "TP-04": 20.00,   # Piarco International Airport / Plaza
    "SG-03": 100.00,  # Manzanilla
    "SG-04": 100.00,  # Toco
    "PD-02": 35.00,   # Penal
    "SP-01": 35.00,   # Siparia
    "SP-02": 35.00,   # Fyzabad
    "PF-01": 65.00,   # Point Fortin
    "PF-02": 65.00,   # Guapo
    "SP-03": 95.00,   # La Brea
    "SP-04": 95.00,   # Cedros
    "PT-03": 90.00,   # Moruga
    "MRC-01": 90.00,  # Rio Claro
    "MRC-02": 90.00,  # Mayaro
    "MRC-03": 90.00,  # Guayaguayare / Galeota
    "TOB-01": 10.00,  # ANR Robinson Airpoint / Crown Point
}

#  Zone-to-Zone Base Fare Matrix (in Trinidad and Tobago Dollars(TTD)) - replaces a separate SQLite matrix table
ZONE_FARE_MATRIX: dict[tuple[int, int], float] = {
    (1, 1): 45.00, (1, 2): 75.00, (1, 3): 140.00, (1, 4): 150.00, (1, 5): 240.00, (1, 6): 300.00,
    (2, 1): 75.00, (2, 2): 45.00, (2, 3): 85.00,  (2, 4): 100.00, (2, 5): 200.00, (2, 6): 260.00,
    (3, 1): 140.00,(3, 2): 85.00, (3,3): 55.00,   (3, 4): 130.00, (3, 5): 220.00, (3, 6): 250.00,
    (4, 1): 150.00,(4, 2): 110.00,(4, 3): 130.00, (4, 4): 45.00,  (4, 5): 110.00, (4, 6): 180.00,
    (5, 1): 240.00,(5, 2): 200.00,(5, 3): 220.00, (5, 4): 110.00, (5, 5): 50.00,  (5, 6): 120.00,
    (6, 1): 300.00,(6, 2): 260.00,(6, 3): 250.00, (6, 4): 180.00, (6, 5): 120.00, (6, 6): 55.00,
    (7, 7): 60.00,
}

# Driver scheduling constraints to prevent overlapping assignments
BUFFER_MINUTES = 15         # Turnaround buffer between consecutive driver trips
DEFAULT_TRIP_MINUTES = 45   #Default trip window length

# Immutable tuples enforce strict domain values across UI and database
BOOKING_STATUSES =("Pending", "Assigned", "In-Progress", "Completed", "Cancelled")
USER_ROLES =("Customer", "Driver", "Administrator")
PAYMENT_METHODS = ("Cash", "Credit Card", "Debit Card")

# Dedicated folder for generated reports/receipts; created if missing
EXPORTS_PATH = BASE_DIR / "exports"
EXPORTS_PATH.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR = str(BASE_DIR / "exports")

# Standardized ISO-like formats for consistent SQLite3 sorting and parsing
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M"