"""
File name: auth_controller.py
Project name: Taxi_Booking _System
Description:  Business logic layer handling user authentication, 
              session initialization, audit logging, and account registration.
"""

# Standard Library: Record authentication event and database exceptions
import logging

# Standard Library: Validate phone number formats using regular expressions
import re

# Standard library import for SQLite3 relational database access
# Executes the parameterized SQLite queries and catch errors
import sqlite3

# Standard Library: Provide strong type hints and lightweight result tuples
from typing import Any, NamedTuple

# Local state manager: stores authenticated user context across views
from utils.session  import SessionManager

# Local validation utility: enforces single source truth input rules
from utils.validators import Validators

class ValidationResult(NamedTuple):
    """ Immutable value object pairing a validation flag with feedback text."""
    valid: bool
    msg: str

class AuthController:
    """ Coordinates authentication, registration, and audit trail business rules."""
    def __init__(self, conn:sqlite3.Connection, session: SessionManager) -> None:
        # Dependency injection - reuse shared SQLite connection and session state
        self.conn = conn
        self.conn.row_factory = sqlite3.Row  # Ensure rows are dict-like
        self.session = session
        self.logger = logging.getLogger(__name__)
#===================================================================================
# Encapsulated Helper Methods (Internal Audit & Input Validation)
#===================================================================================
    
    def _log_audit(
        self,
        actor_user_id: int | None,
        actor_role: str,
        action_type: str,
        target_entity: str,
        details: str,
    ) -> None:
        """ Queues an audit trail record in SQLite (caller handles commit)."""
        # Parameterized (?) placeholders prevent SQL injection
        self.conn.execute(
            """
            INSERT INTO audit_logs (actor_user_id, actor_role, action_type, target_entity, details)
            VALUES (?, ?, ?, ?, ?)
            """,
            (actor_user_id, actor_role, action_type, target_entity, details),
        )
        
    def _validate_common_fields(
        self,
        full_name: str, email: str, password: str, phone: str, address: str
    ) -> ValidationResult:
        """ Enforce shared business rules across all user registration flows."""
        if not all([full_name, email, password, phone, address]):
            return ValidationResult(False, "All fields are required.")
        
        if len(password) < 6:
            return ValidationResult(False, "Password must be at least 6 characters long.")
        
        # Allow optional (+) prefix so both '868-776-2218' and '+1-868-776-2218' work
        if not re.match(r"^\+?[0-9\-\s]{7,15}$", phone):
            return ValidationResult(False, "Phone number must be 7 to 15 digits (e.g. +868-555-0199)")
        return ValidationResult(True, "Valid")
    
    #----------------------------------------------------------------------------------------
    # 𝟭. 𝗨𝗻𝗶𝗳𝗶𝗲𝗱 𝗟𝗼𝗴𝗶𝗻
    #----------------------------------------------------------------------------------------
    def login(self, email: str, password: str) -> tuple[bool, str, dict[str, Any] | None]:
        """
        Authenticates a user and attaches their role-specific profile ID
        (customer_id or driver_id) to the returned session dictionary.
        """
        # Normalize email casing/whitespace so login matches stored records
        clean_email = (email or "").strip().lower()
        clean_password =(password or "").strip()
        
        valid_email, email_msg = Validators.validate_email(clean_email)
        if not valid_email:
            return False, email_msg, None
        
        if not clean_password:
            return False, "Please enter your password", None
        
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT user_id, full_name, email, password, phone, address, role, is_active
            FROM users
            WHERE LOWER(email) = ?
            """,
            (clean_email,),
        )
        row =cursor.fetchone()
        
        # WARNING: Plain-text comparison is used here strictly for academic demo purposes
        # Production systems must use salted password hashes (e.g. bcrypt).
        if row is None or row["password"] != clean_password:
            self._log_audit(None, "System", "LOGIN_FAILED", "users", f"Failed login attempt for '{clean_email}'.")
            self.conn.commit()
            return False, "Invalid email or password.", None
        
        # Block deactivated accounts from accessing a dashboard
        if row["is_active"] != 1:
            self._log_audit(row["user_id"], row["role"], "LOGIN_BLOCKED", "users", "Deactivated account attempted to login.")
            self.conn.commit()
            return (
                False, 
                "Your account is deactivated. Contact an Administrator.", 
                None,
            )
        
        # Converts sqlite3.Row to a mutable dict and strip sensitive credentials
        user_session: dict[str, Any] = dict(row)
        user_session.pop("password", None) # Never keep plain-text password in memory session
        
        # Attach session dictionary with role-specific foreign key IDs for downstream controllers
        if row["role"] == "Customer":
            cursor.execute("SELECT customer_id, national_id FROM customers WHERE user_id = ?", (row["user_id"],))
            cust = cursor.fetchone()
            if cust:
                user_session["customer_id"] = cust["customer_id"]
                user_session["national_id"] = cust["national_id"]
        
        elif row["role"] == "Driver":
            cursor.execute(
                "SELECT driver_id, license_plate, vehicle_model, license_number FROM drivers WHERE user_id = ?",
                (row["user_id"],),
            )
            drv = cursor.fetchone()
            if drv:
                user_session["driver_id"] = drv["driver_id"]
                user_session["license_plate"] = drv["license_plate"]
                user_session["vehicle_model"] = drv["vehicle_model"]
                user_session["license_number"] = drv["license_number"]
        
        # Persist audit log before activating the in-memory session
        self._log_audit(row["user_id"], row["role"], "LOGIN_SUCCESS", "users", f"{row['full_name']} logged in.")
        self.conn.commit()
        
        # Store in centralized SessionManager only after successful commit
        self.session.start_session(user_session)
        self.logger.info("User '%s' (%s) logged in.", row["email"], row["role"])
        
        return True, f"Welcome back, {row['full_name']}!", user_session
    
    #-------------------------------------------------------------------------------------------------------------
    # 𝟮. 𝗟𝗼𝗴 𝗢𝘂𝘁
    #-------------------------------------------------------------------------------------------------------------
    def logout(self) -> None:
        """ Record logout audit trail and clear active user session state."""
        if self.session.is_authenticated:
            user_email = self.session.email
            try:
                self._log_audit(
                    self.session.user_id,
                    self.session.role or "System",
                    "LOGOUT",
                    "users",
                    f"{self.session.full_name} logged out.",
                    )
                self.conn.commit()
            except sqlite3.Error:
                self.conn.rollback()
                self.logger.exception("Error writing logout audit entry.")
            finally:
                # Always clear session in memory even if audit DB write fails
                self.session.clear_session()
                self.logger.info("User '%s' logged out.", user_email)
        else:
            self.logger.info("Logout attempted with no authenticated session.")
                                
    #--------------------------------------------------------------------------------------------
    # 𝟯. 𝗖𝘂𝘀𝘁𝗼𝗺𝗲𝗿 𝗦𝗲𝗹𝗳-𝗥𝗲𝗴𝗶𝘀𝘁𝗿𝗮𝘁𝗶𝗼𝗻 
    #--------------------------------------------------------------------------------------------
    def register_customer(
        self,
        full_name: str,
        email: str,
        password: str,
        phone: str, 
        address: str,
        national_id: str,
    ) -> tuple[bool, str]:
        """ Validate inputs and atomically create a User + Customer profile."""
        # Normalize inputs prior to validation and database insertion
        
        clean_name = (full_name or "").strip()
        clean_email = (email or "").strip().lower()
        clean_password =(password or "").strip()
        clean_phone = (phone or "").strip()
        clean_address = (phone or "").strip()
        clean_nid = (national_id or "").strip()
        
        is_valid, val_msg = Validators.validate_registration(
            full_name=clean_name,
            email=clean_email,
            password=clean_password,
            phone=clean_phone,
            address=clean_address,
            national_id=clean_nid,
            require_national_id=True,
        )
        if not is_valid:
            return False, val_msg
        
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                """ 
                INSERT INTO users (full_name, email, password, phone, address, role)
                VALUES (?, ?, ?, ?, ?, 'Customer')
                """,
                (clean_name, clean_email, clean_password, clean_phone, clean_address),
            )
            new_user_id = cursor.lastrowid

            cursor.execute(
                "INSERT INTO customers (user_id, national_id) VALUES (?, ?)",
                (new_user_id, clean_nid),
            )

            self._log_audit(
                new_user_id,
                "Customer",
                "CUSTOMER_REGISTERED",
                f"customers:{new_user_id}",
                f"Customer self-registered:{full_name} ({email}).",
            )
            self.conn.commit()
            self.logger.info("New Customer registered: %s", email)
            return True, "Registration successful! You can now sign in."

        except sqlite3.IntegrityError as err:
            self.conn.rollback()
            err_msg = str(err).lower()
            if "email" in err_msg:
                return False, "An account with this email address already exists."
            if "national_id" in err_msg:
                return False, "A customer with this national identification number already exists."
            return False, "Could not complete registration due to a data conflict."
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error during customer registration")
            return False, f"Database error:{err}"
    
    #-------------------------------------------------------------------------------------------------------------------
    # 𝟰. 𝗔𝗱𝗺𝗶𝗻𝗶𝘀𝘁𝗿𝗮𝘁𝗼𝗿 𝗨𝘀𝗲𝗿 𝗥𝗲𝗴𝗶𝘀𝘁𝗿𝗮𝘁𝗶𝗼𝗻 (𝗖𝘂𝘀𝘁𝗼𝗺𝗲𝗿, 𝗗𝗿𝗶𝘃𝗲𝗿, 𝗼𝗿 𝗔𝗱𝗺𝗶𝗻𝗶𝘀𝘁𝗿𝗮𝘁𝗼𝗿)
    #-------------------------------------------------------------------------------------------------------------------
    def register_user_by_admin(
        self,
        role: str,
        full_name: str,
        email: str,
        password: str, 
        phone: str,
        address: str,
        national_id: str = "",
        license_plate: str = "",
        vehicle_model: str = "",
        license_number: str = "",
    ) -> tuple[bool,str]:
        """
        Allows an authenticated Administrator to create Customer, Driver, or Administrator accounts along with their required role profile.
        """
        # Enforce Role-Based Access Control (RBAC)
        if not self.session.is_authenticated or not self.session.has_role("Administrator"):
            return False, "Unauthorized: Only an authenticated Administrator can register new system accounts"
        # Restrict role to valid domain values
        if role not in ("Customer", "Driver", "Administrator"):
            return False, "Role must be 'Customer', 'Driver', or 'Administrator'."
        
        clean_name = (full_name or "").strip()
        clean_email = (email or "").strip().lower()
        clean_password = (password or "").strip()
        clean_phone = (phone or "").strip()
        clean_address = (address or "").strip()
        clean_nid = (national_id or "").strip()
        
        # Validate common fields; require National ID only for Customers
        is_valid, val_msg = Validators.validate_registration(
            full_name= clean_name, 
            email = clean_email,
            password= clean_password, 
            phone = clean_phone, 
            address= clean_address,
            national_id=clean_nid,
            require_national_id=(role=="Customer"),
            )
        if not is_valid:
            return False, val_msg
        
        # Validate Trinidad and Tobago vehicle/license details
        if role == "Driver": 
            drv_valid, drv_msg = Validators.validate_driver_details(
                license_plate=license_plate,
                vehicle_model=vehicle_model,
                license_number=license_number,
            )
            if not drv_valid:
                return False, drv_msg
            
        try:
            cursor = self.conn.cursor()
            # Insert base account ( 7 columns match 7 values)
            cursor.execute(
                """
                INSERT INTO users(full_name, email, password, phone, address, role, is active)
                VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                (clean_name, clean_email, clean_password, clean_phone, clean_address, role),
            )
            new_user_id = cursor.lastrowid
            # Insert role-specific child record when applicable
            if role == "Customer":
                cursor.execute(
                    "INSERT INTO customers (user_id, national_id) VALUES (?, ?)",
                    (new_user_id, clean_nid),
                )
            elif role == "Driver":
                cursor.execute(
                    """
                    INSERT INTO drivers (user_id, license_plate, vehicle_model, license_number)
                    VALUES (?, ?, ?, ?)
                    """,
                    (new_user_id, license_plate.strip(), vehicle_model.strip(), license_number.strip()),
                )
            # Record Admin action in audit_logs for accountability
            self._log_audit(
                self.session.user_id, 
                "Administrator",
                "ADMIN_CREATED_USER",
                f"users:{new_user_id}",
                f"Administrator ({self.session.email}) created {role} account for {full_name} ({email}).",
            )
            # Commit base user, child profile, and audit log atomically
            self.conn.commit()
            self.logger.info("Administrator %s created %s account: %s", self.session.email, role, email)
            return True, f"{role} account for {full_name} registered successfully."

        except sqlite3.IntegrityError as err:
            # Roll back partial writes if UNIQUE constraints are violated
            self.conn.rollback()
            err_msg = str(err).lower()
            if "email" in err_msg:
                return False, "An account with this email address already exists."
            if "national_id" in err_msg:
                return False, "A customer with this national identification number already exists."
            if "license_plate" in err_msg or "license_number" in err_msg:
                return False, "A driver with this license plate or license number already exists."
            return False, "Could not create the account due to a data conflict."
        except sqlite3.Error as err:
            self.conn.rollback()
            self.logger.exception("Database error during administrator registration")
            return False, f"Database error: {err}"
        
