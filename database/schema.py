"""
File name: schema.py
Project name: Taxi_Booking _System
Description: Database Schema
"""

# Standard library import for SQLite3 relational database access
import sqlite3
# Standard library import for structured runtime logging
import logging


class DatabaseSchemaManager: 
    """ Encapsulates DDL schema creation and idempotent seed date population
        for the database"""
    def __init__(self, conn:sqlite3.Connection) -> None:
        self.conn = conn
        # Instance attribute initializing a class-scoped logger using the module name
        self.logger = logging.getLogger(__name__)
    
    # Class attribute storing the multi-statement DDL script shared across all instances
    SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

--1. Core Users Table (Shared identity, plain-text credentials & role assignments)
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    phone TEXT NOT NULL,
    address TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('Administrator', 'Driver', 'Customer')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

--2. Customers Table (Passender-specific profiled linked 1:1 to users)
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    national_id TEXT UNIQUE NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE   
);

--3. Drivers Table (Fleet and Licensing profile linked 1:1 to users)
CREATE TABLE IF NOT EXISTS drivers(
    driver_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    license_plate TEXT UNIQUE NOT NULL,
    vehicle_model TEXT NOT NULL,
    license_number TEXT UNIQUE NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 4. Locations Table (Trinidad and Tobago pickup/drop-off hubs and tariff zones)
CREATE TABLE IF NOT EXISTS locations(
    location_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    country TEXT NOT NULL DEFAULT 'Trinidad and Tobago',
    city_town TEXT NOT NULL,
    street TEXT NOT NULL,
    area_code TEXT NOT NULL,
    zone INTEGER NOT NULL CHECK (zone >= 1),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

--5. Bookings Table (Transactional reservations, schedule windows, and lifecycle states)
CREATE TABLE IF NOT EXISTS bookings (
  booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
  customer_id INTEGER NOT NULL,
  driver_id INTEGER,
  pickup_location_id INTEGER NOT NULL,
  dropoff_location_id INTEGER NOT NULL,
  trip_date TEXT NOT NULL,
  start_time TEXT NOT NULL,
  end_time TEXT NOT NULL,
  fare REAL NOT NULL CHECK (fare >= 0),
  status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Assigned', 'In-Progress', 'Completed', 'Cancelled')),
  payment_method TEXT NOT NULL DEFAULT 'Cash' CHECK (payment_method IN ('Cash', 'Card', 'Debit Card', 'Credit Card', 'Bank Transfer')),
  payment_status TEXT NOT NULL DEFAULT 'Unpaid' CHECK (payment_status IN ('Unpaid', 'Paid')),
  cancelled_by TEXT CHECK (cancelled_by IN ('Customer', 'Driver', 'Administrator') OR cancelled_by IS NULL),
  cancellation_reason TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  CHECK (pickup_location_id <> dropoff_location_id),
  CHECK (end_time > start_time),
  FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE RESTRICT,
  FOREIGN KEY (driver_id) REFERENCES drivers(driver_id) ON DELETE RESTRICT,
  FOREIGN KEY (pickup_location_id) REFERENCES locations(location_id) ON DELETE RESTRICT,
  FOREIGN KEY (dropoff_location_id) REFERENCES locations (location_id) ON DELETE RESTRICT
);

--6. Audit Logs Table (Immutable governance and security trail)
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL DEFAULT (datetime('now')), 
    actor_user_id INTEGER,
    actor_role TEXT NOT NULL CHECK (actor_role IN ('Administrator', 'Driver', 'Customer', 'System')),
    action_type TEXT NOT NULL,
    target_entity TEXT NOT NULL,
    details TEXT NOT NULL,
    FOREIGN KEY (actor_user_id) REFERENCES users(user_id) ON DELETE SET NULL
);

--Secondary Performance Indexes
CREATE INDEX IF NOT EXISTS idx_users_role_active ON users(role, is_active);
CREATE INDEX IF NOT EXISTS idx_locations_active_city ON locations(is_active, city_town);
CREATE INDEX IF NOT EXISTS idx_bookings_driver_date ON bookings(driver_id, trip_date);
CREATE INDEX IF NOT EXISTS idx_bookings_customer_date ON bookings(customer_id, trip_date);
CREATE INDEX IF NOT EXISTS idx_bookings_status_date ON bookings(status, trip_date);
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_logs_actor_action ON audit_logs(actor_user_id, action_type);
"""
    # __init__ moved above to include self.logger initialization
    
    def seed_initial_data(self, cursor: sqlite3.Cursor) -> None:
        """ 
        Instance method that populates default users, drivers, customers, and zone locations idempotently.
        
        System Logic & Idempotency:
        - Executes parameterized 'INSERT OR IGNORE' statements so default accounts and
          locations are created only once and never overwrite modified records on
          subsequent application startups.
        - Resolves 1:1 foreign keys ('user_id') dynamically via 'SELECT ... WHERE email = ?'
          subqueries rather than hardcoded integer IDs to avoid auto-increment drift.
        Args:
            cursor: An active 'sqlite3.Cursor' instance passed from 'initialize_database()'
                operating within an open database transaction.
             
        """
        # Local list of tuples containing default user credentials and role assignment
        users_seed = [
            ("System Dispatcher", "admin@tbs.tt", "admin123", "868-600-0001",
             "12 Independence Square, Port of Spain", "Administrator"),
            ("Devon Maharaj", "devon.driver@tbs.tt", "driver123", "868-712-3401",
             "45 Southern Main Road, Couva", "Driver"),
            ("Keron Baptiste", "keron.driver@tbs.tt", "driver124", "868-712-3402",
             "18 Eastern Main Road, Tunapuna", "Driver"),
            ("Marcus Ali", "marcus.driver@tbs.tt", "driver125", "868-678-1214",
             "102 Chaguanas Main Road, Chaguanas", "Driver"),
            ("Cassidy Faith Baksh", "cassidy@tbs.tt", "driver126", "868-774-4466",
             "14 High Street, San Fernando", "Driver"),
            ("Meghan Sawyer", "meghan.driver@tbs.tt", "driver127", "868-350-4320",
             "33 Diego Martin Main Road, Diego Martin", "Driver"),
            ("Timothy Mohammed", "timothy.driver@tbs.tt", "driver128", "868-286-1212",
             "15 Point Fortin Main Road, Point Fortin", "Driver"),
            ("Suresh Pierre", "suresh.driver@tbs.tt", "driver129", "868-304-1190",
             "24 Milford Road, Crown Point, Tobago", "Driver"),
            ("Alicia Ramnarine", "alicia.cust@tbs.tt", "cust123", "868-345-8890",
             "22 Freeport Mission Road, Freeport", "Customer"),
        ]
        # Execute batch parameterized insert via the injected cursor, ignoring existing unique emails
        cursor.executemany(
            """
            INSERT OR IGNORE INTO users
                (full_name, email, password, phone, address, role)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            users_seed,
        )
        # Local list of tuples mapping driver emails to vehicle and licensing metadata
        drivers_seed = [
            ("devon.driver@tbs.tt", "PCD 1234", "Toyota Corolla", "148291B"),
            ("keron.driver@tbs.tt", "PBG 5678", "Nissan AD Wagon", "084729C"),
            ("marcus.driver@tbs.tt", "HDE 2109", "Nissan Tiida", "192048B"),
            ("cassidy.driver@tbs.tt", "HDP 4482", "Hyundai Elantra", "139482B"),
            ("meghan.driver@tbs.tt", "HBT 1947", "Toyota Hilux", "118394C"),
            ("timothy.driver@tbs.tt", "HCK 6129", "Kia Cerato", "20581B"),
            ("suresh.driver@tbs.tt", "HDB 5023", "Nissan Note", "193170B"),
        ]
        # Batch INSERT driver profiles, dynamically resolving user_id via email lookup subquery.
        # NOTE: If a driver email does not match any user email, the driver will not be inserted
        # due to the foreign key constraint on user_id.
        cursor.executemany(
            """
            INSERT OR IGNORE INTO drivers
                (user_id, license_plate, vehicle_model, license_number)
            VALUES (
                (SELECT user_id FROM users WHERE email = ?), ?, ?, ?
            )
            """,
            drivers_seed,
        )
        # Execute single parameterized insert for the default customer profile linked to users
        cursor.execute(
            """
            INSERT OR IGNORE INTO customers (user_id, national_id)
            VALUES (
                (SELECT user_id FROM users WHERE email = ?),?
            )
            """,
            ("alicia.cust@tbs.tt", "19960412008"),
        )
        
        # Local list of seven (7) tuples defining default Zone 1 - Zone 7 in Trinidad and Tobago
        # representing immutable location records passed to cursor.executemany()
        locations_seed = [
            # Zone 1 : Port of Spain & West 
            ("City Fate Transit Hub", "Trinidad and Tobago", "Port of Spain", "South Quay","POS-1", 1, 1),
            ("Port of Spain Ferry Terminal", "Trinidad and Tobago", "Port of Spain", "Wrightson Road", "POS-1", 1, 1),
            ("Independence Square (Brian Lara Promenade)", "Trinidad and Tobago", "Port of Spain", "Independence Square North", "POS-1", 1, 1),
            ("Port of Spain General Hospital", "Trinidad and Tobago", "Port of Spain", "Charlotte Street", "POS-2", 1, 1),
            ("Queen's Park Savannah (Grand Stand)", "Trinidad and Tobago", "Port of Spain", "Queen's Park West", "POS-2", 1, 1), 
            ("Ariapita Avenue (The Avenue)", "Trinidad and Tobago", "Woodbrook", "Ariapita Avenue & Carlos Street", "POS-3", 1, 1),
            ("Hasley Crawford Stadium", "Trinidad and Tobago", "Woodbrook", "Wrightson Road Extension", "POS-3", 1, 1),
            ("MovieTowne Port of Spain", "Trinidad and Tobago", "Invaders Bay", "Audrey Jeffers Highway", "POS-3", 1, 1),
            ("St.James Market / Western Main Road", "Trinidad and Tobago", "St. James", "Western Main Road", "POS-4", 1, 1),
            ("Long Circular Mall", "Trinidad and Tobago", "St. James", "Long Circular Road", "POS-4", 1, 1),
            ("Belmont Circular / Jerningham Junction", "Trinidad and Tobago", "Belmont", "Belmont Circular Road", "POS-5", 1, 1),
            ("Shoppes of Maraval", "Trinidad and Tobago", "Maraval", "Saddle Road", "DM-01", 1, 1),
            ("The Falls at Westmall", "Trinidad and Tobago", "Westmoorings", "Western Main Road", "DM-02", 1, 1),
            ("Four Roads Junction", "Trinidad and Tobago", "Diego Martin", "Diego Martin Main Road", "DM-03", 1, 1),
            ("Starlite Shopping Plaza", "Trinidad and Tobago", "Diego Martin", "Diego Martin Main Road", "DM-03", 1, 1),
            ("Alyce Glen / Morne Coco Junction", "Trinidad and Tobago", "Petit Valley", "Morne Coco Road", "DM-04", 1, 1),
            ("Carenage Main Road / Police Station", "Trinidad and Tobago", "Carenage", "Western Main Road", "DM-05", 1, 1),
            ("Chaguaramas Boardwalk & Williams Bay", "Trinidad and Tobago", "Chaguaramas", "Western Main Road", "DM-06", 1, 1),
            ("Five Islands Water & Amusement Park", "Trinidad and Tobago", "Chaguaramas", "Western Main Road", "DM-06", 1, 1),
            
            # Zone 2: East-West Corridor (Morvant / San Juan to Tunapuna)
            ("Morvant Junction", "Trinidad and Tobago", "Morvant", "Lady Yound Road & Eastern Main Road", "SJL-01", 2, 1),
            ("Barataria Roundabout / PBR Stop", "Trinidad and Tobago", "Barataria", "Eastern Main Road", "SJL-02", 2, 1),
            ("Croisee (San Juan Junction)", "Trinidad and Tobago", "San Juan", "Eastern Main Road & Saddle Road", "SJL-03", 2, 1),
            ("El Socorro Highway Intersection", "Trinidad and Tobago", "El Socorro", "El Socorro Main Road", "SJL-03", 2, 1),
            ("Cantaro Village / Upper Santa Cruz", "Trinidad and Tobago", "Santa Cruz", "Saddle Road", "SJL-04", 2, 1),
            ("Maracas Beach (Bake & Shark Strip)", "Trinidad and Tobago", "Maracas Bay", "North Coast Road", "SJL-05", 2, 1),
            ("Las Cuevas Beach Facility", "Trinidad and Tobago", "Las Cuevas", "North Coast Road", "SJL-06", 2, 1),
            ("Eric Williams Medical Sciences Complex", "Trinidad and Tobago", "Mount Hope", "Uriah Butler Highway", "TP-01", 2, 1),
            ("Valpark Shopping Plaza", "Trinidad and Tobago", "Valsayn", "Morequito Avenue", "TP-01", 2, 1),
            ("Curepe Junction (PBR & SMR)", "Trinidad and Tobago", "Curepe", "Southern Main Road", "TP-02", 2, 1),
            ("UWI St. Augustine (Main Gate)", "Trinidad and Tobago", "Saint Augustine", "Circular Road", "TP-02", 2, 1),
            ("Hugh Wooding Law School / UWI South Gate", "Trinidad and Tobago", "Saint Augustine", "Gordon Street", "TP-02", 2, 1),
            ("Tunapuna Market & Bus Route", "Trinidad and Tobago", "Tunapuna", "Eastern Main Road", "TP-03", 2, 1),
            
            # Zone 3 : Piarco Airport, Arima & North-East
            ("Piarco International Airport", "Trinidad and Tobago", "Piarco", "Golden Grove Road", "TP-04", 3, 1),
            ("Piarco Plaza", "Trinidad and Tobago", "Piarco", "BWIA Boulevard", "TP-04", 3, 1),
            ("Trincity Mall", "Trinidad and Tobago", "Trincity", "Churchill Roosevelt Highway", "TP-05", 3, 1),
            ("Arouca Junction", "Trinidad and Tobago", "Arouca", "Eastern Main Road & Golden Grove Road", "TP-06", 3, 1),
            ("Arima Dial (Taxi & Maxi Stand)", "Trinidad and Tobago", "Arima", "Broadway & Queen Street", "AR-01", 3, 1),
            ("Arima General Hospital","Trinidad and Tobago", "Arima", "Queen Mary Avenue", "AR-01", 3, 1),
            ("Arima Market", "Trinidad and Tobago", "Arima", "Green Street", "AR-01", 3, 1),
            ("Shops of Arima", "Trinidad and Tobago", "O'Meara", "O'Meara Road", "AR-02", 3, 1),
            ("Santa Rosa Racing Complex", "Trinidad and Tobago", "Santa Rosa", "Churchill Roosevelt Highway", "AR-02", 3, 1),
            ("Valencia Junction", "Trinidad and Tobago", "Valencia", "Eastern Main Road", "SG-01", 3, 1),
            ("Sangre Grande Junction & Bus Terminus", "Trinidad and Tobago", "Sangre Grande", "Eastern Main Road & Toco Main Road", "SG-02", 3, 1),
            ("Sangre Grande Hospital", "Trinidad and Tobago", "Sangre Grande", "Ojoe Road", "SG-02", 3, 1),
            ("Manzanilla Beach Facility", "Trinidad and Tobago", "Manzanilla", "Eastern Main Road", "SG-03", 3, 1),
            ("Toco Ferry Terminal /Galera Point", "Trinidad and Tobago", "Toco", "Paria Main Road", "SG-04", 3, 1),
            
            # Zone 4: Central Trinidad (Chaguanas, Freeport, Couva)
            ("Charlieville Flyover", "Trinidad and Tobago", "Charlieville", "Uriah Bulter Highway", "CH-01", 4, 1),
            ("Chaguanas Market & Main Road", "Trinidad and Tobago", "Chaguanas", "Chaguanas Main Road", "CH-02", 4, 1),
            ("Mid Centre Mall", "Trinidad and Tobago", "Chaguanas", "Chaguanas Main Road", "CH-02", 4, 1),
            ("Price Plaza", "Trinidad and Tobago", "Endeavour", "Endeavour Road", "CH-03", 4, 1),
            ("Pennywise Plaza", "Trinidad and Tobago", "Endeavour", "Narsaloo Ramaya Marg Road", "CH-03", 4, 1),
            ("Montrose Junction", "Trinidad and Tobago", "Montrose", "Southern Main Road", "CH-04", 4, 1),
            ("Cunupia Junction (Chin Chin Rd.)", "Trinidad and Tobago", "Cunupia", "Southern Main Road", "CH-05", 4, 1),
            ("Enterprise Community Junction", "Trinidad and Tobago", "Enterprise", "Southern Main Road", "CH-06", 4, 1),
            ("Freeport Flyover / St. Marys Junction", "Trinidad and Tobago", "Freeport", "Sir Solomon Hochoy Highway", "CTT-01", 4, 1),
            ("Couva Shopping Complex / Point Lisas Junction", "Trinidad and Tobago", "Couva", "Southern Main Road", "CTT-02", 4, 1),
            ("Couva District Health Facility", "Trinidad and Tobago", "Couva", "Camden Road", "CTT-02", 4, 1),
            ("Ato Boldon Stadium / Cycling Velodrome", "Trinidad and Tobago", "Couva", "Balmain Main Road", "CTT-02", 4, 1),
            ("Point Lisas Industrial Estate Gate", "Trinidad and Tobago", "Point Lisas", "Goodrich Bay Road", "CTT-03", 4, 1),
            ("Claxton Bay Flyover", "Trinidad and Tobago", "Claxton Bay", "Southern Main Road", "CTT-04", 4, 1),     
            
            # Zone 5: San Fernando & South-West Peninsula
            ("Gasparillo Junction", "Trinidad and Tobago", "Gasparillo", "Bonne Aventure Road", "CTT-05", 5, 1),
            ("Marabella Market / Union Park", "Trinidad and Tobago", "Marabella", "Southern Main Road", "SF-01", 5, 1),
            ("Manny Ramjohn Stadium", "Trinidad and Tobago", "Marabella", "Rienzi Kirton Highway", "SF-01", 5, 1),
            ("Brian Lara Cricket Academy", "Trinidad and Tobago", "Tarouba", "Sir Solomon Hochoy Highway", "SF-01", 5, 1),
            ("Library Corner", "Trinidad and Tobago", "San Fernando", "High Street & Penitence Street", "SF-02", 5, 1),
            ("San Fernando Water Taxi Terminal", "Trinidad and Tobago", "San Fernando", "Lady Hailes Avenue", "SF-02", 5, 1),
            ("San Fernando General Hospital", "Trinidad and Tobago", "San Fernando", "Chancery Lane", "SF-02", 5, 1),
            ("Harris Promenade", "Trinidad and Tobago", "San Fernando", "Harris Promenade", "SF-02", 5, 1),
            ("Cross Crossing Interchange", "Trinidad and Tobago", "San Fernando", "Rienzi Kirton Highway", "SF-03", 5, 1),
            ("Gulf City Mall", "Trinidad and Tobago", "La Romaine", "South Trunk Road", "SF-04", 5, 1),
            ("C3 Centre", "Trinidad and Tobago", "Cocoyea", "Corinth Road", "SF-04", 5, 1),
            ("Debe Doubles Strip / SS Erin Junction", "Trinidad and Tobago", "Debe", "SS Erin Road", "PD-01", 5, 1),
            ("UWI South Campus", "Trinidad and Tobago", "Debe", "M2 Ring Road", "PD-01", 5, 1),
            ("Penal Junction & Market", "Trinidad and Tobago", "Penal", "SS Erin Road and Clarke Road", "PD-02", 5, 1),
            ("Siparia Market & High Street Taxi Stand", "Trinidad and Tobago", "Siparia", "Greil Street", "SP-01", 5, 1),
            ("Fyzabad Junction", "Trinidad and Tobago", "Fyzabad", "Fyzabad Guapo Road", "SP-02", 5, 1),
            ("Pitch Lake Visitor Centre", "Trinidad and Tobago", "La Brea", "Southern Main Road", "SP-03", 5, 1),
            ("Brighton Port / Labidco Estate", "Trinidad and Tobago", "La Brea", "Vessigny Main Road", "SP-03", 5, 1),
            ("Point Fortin Hospital", "Trinidad and Tobago", "Point Fortin", "Techier Road", "PF-01", 5, 1),
            ("Atlantic Plaza", "Trinidad and Tobago", "Point Fortin", "Point Fortin Main Road", "PF-01", 5, 1),
            ("Clifton Hill Beach Resort", "Trinidad and Tobago", "Guapo", "Guapo Bay Road", "PF-02", 5, 1),
            ("Cedros Ferry Terminal / Bonasse", "Trinidad and Tobago", "Cedros", "Southern Main Road", "SP-04", 5, 1),
                        
            # Zone 6: South-East Trinidad 
            ("Ste. Madeleine Junction", "Trinidad and Tobago", "Ste.Madeleine", "Manahambre Road", "PT-01", 6, 1),
            ("Princes Town Promenade & Taxi Stand", "Trinidad and Tobago", "Princes Town", "High Street", "PT-02", 6, 1),
            ("Princes Town District Health Facility", "Trinidad and Tobago", "Princes Town", "Circular Street", "PT-02", 6, 1),
            ("Gran Chemin (Moruga Beach)", "Trinidad and Tobago", "Moruga", "Moruga Road", "PT-03", 6, 1),
            ("Rio Claro Junction & Market", "Trinidad and Tobago", "Rio Claro", "Naparima Mayaro Road", "MRC-01", 6, 1),
            ("Mayaro Junction (Plaisance)", "Trinidad and Tobago", "Mayaro", "Naparima Mayaro Road", "MRC-02", 6, 1),
            ("Mayaro Beach Front", "Trinidad and Tobago", "Mayaro", "Guayaguayare Road", "MRC-02", 6, 1),
            ("Guayaguayare / Galeota Point Port", "Trinidad and Tobago", "Guayaguayare", "Guayaguayare Road", "MRC-03", 6, 1),
            
            # Zone 7: Tobago (Intra-island only)
            ("ANR Robinson International Airport (Tobago)", "Trinidad and Tobago", "Crown Point", "Airport Road", "TOB-01", 7, 1),
            ("Store Bay Beach Facility (Tobago)", "Trinidad and Tobago", "Crown Point", "Store Bay Local Road", "TOB-01", 7, 1),
            ("Scarborough General Hospital (Tobago)", "Trinidad and Tobago", "Scarborough", "Signal Hill", "TOB-02", 7, 1),
            
        ]
        # Execute batch parameterized INSERT via the injected cursor, ignoring existing unique location names
        cursor.executemany(
            """
            INSERT OR IGNORE INTO locations
                (name, country, city_town, street, area_code, zone, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            locations_seed,
        )
    
    def initialize_database(self) -> None:
        """Create the schema and seed its default data on the supplied connection."""
        try:
            # executescript() can end implicit transactions, so configure and
            # verify foreign-key enforcement again before seeding data.
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.conn.executescript(self.SCHEMA_SQL)
            # Re-enable foreign key enforcement because executescript() may reset PRAGMA settings.
            self.conn.execute("PRAGMA foreign_keys = ON")
            # Instantiate a database cursor from the injected connection to manage DML seed operations.
            cursor = self.conn.cursor()
            try:
                self.seed_initial_data(self.conn.cursor())
                self.conn.commit()
            finally:
                cursor.close()
        except sqlite3.Error as e:
            try:
                self.conn.rollback()
            # Catch secondary SQLite errors if the connection is already closed or cannot rollback
            except sqlite3.Error as rollback_error:
                self.logger.error("Rollback failed during database initialization: %s", rollback_error)
            self.logger.exception("Failed to initialize database schema")
            raise
        
