"""
File name: main.py
Project name: Taxi_Booking _System
Description: Application Entry Point, Lifecycle Orchestrator and View Router
Created by: Zoraya Seeram
"""
# Standard Library: Access Windows C APIs to prevent blurry UI scaling
import ctypes

# Standard Library: Detect OS platform and route logs to stdout
import sys

# Standard Library: Resolves log directory paths safely across operating systems
from pathlib import Path

# Import SQLite3
import sqlite3

# Standard library: Parse logger_config.json when external log config exists
import json

# Standard library: Configure structured application and diagnostic logging
import logging
import logging.config

# Standard GUI toolkit: Handle low-level TclErrors, dialogs, and Treeview
import tkinter as tk
from tkinter import messagebox, ttk

# Third-party UI library: Modern themed widgets for the desktop interface
import customtkinter as ctk

# Standard Library: 
import config

# Local MVC/Utility Modules: Decouple database, auth, views and state 
from database.db_connection import DatabaseConnection 
from database.schema import DatabaseSchemaManager 

from controllers.auth_controller import AuthController # Controller handling LoginView
from controllers.admin_controller import AdminController
from controllers.driver_controller import DriverController
from controllers.customer_controller import CustomerController

from utils.session import SessionManager 

from views.login_view import LoginView
from views.admin_dashboard import AdminDashboard
from views.driver_dashboard import DriverDashboard
from views.customer_dashboard import CustomerDashboard

#==============================================================================================
# 1. Global CustomTkinter Appearance and System Configuration
#==============================================================================================
# Apply dark theme globally before instantiating any CustomTkinter widgets
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# User-defined standalone function for Display DPI scaling
def enable_high_dpi_aware() -> None:
    """ Configure Windows OS DPI awareness prior to instantiating the Tk root window.
        Calling Windows API DPI functions forces crisp vector rendering
    """
    # Prevent blurry text on high-resolution Windows display
    if sys.platform == "win32":
        try:
            # Window 8.1+ per-monitor DPI awareness (1 = PROCESS_SYSTEM_DPI_AWARE)
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                # Fallback for older Window versions 7/8 builds
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                # Fail silently if OS restricts DPI modification; app launches normally
                pass

def setup_logging() -> None:
    """ Configure application logging via logger_config.json with a safe basicConfig fallback."""
    log_cfg_path = config.BASE_DIR / "logger_config.json" 
    if log_cfg_path.exists():
        with open(log_cfg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            # Override filename with config.LOG_FILE so app.log always writes inside BASE_DIR
            cfg["handlers"]["file"]["filename"] = config.LOG_FILE
            logging.config.dictConfig(cfg)
    else: 
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            handlers=[
                logging.StreamHandler(), 
                logging.FileHandler(config.LOG_FILE, encoding="utf-8")],
        )
#==================================================================================================
# 2. APPLICATION CONTROLLER CLASS
#===================================================================================================
class TaxiBookingApp:
    """ Core application orchestrator responsible for bootstrapping infrastructure,
        configuring global widget styles, injecting dependencies into the initial view,
        and gracefully releasing the system upon exit.
    """
    # Class attribute: Shared background hex color for the main canvas
    _BG_CANVAS = "#090D16"
    
    # User-defined special method (constructor): _init_
    def __init__(self, root: ctk.CTk) -> None:
        """ 
        Instance Initialization to bind unique object attributes (self.root, self.db_conn,
        self.conn, self.session, self.current_view) to 'self'.
        """
        # Initialize logging first so any subsequent setup errors are captured
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Instance attributes holding core application state (OOP Composition)
        self.root: ctk.CTk | None = root 
        self.db_conn: DatabaseConnection | None = None
        self.conn: sqlite3.Connection | None = None
        self.session = SessionManager()
        self.current_view: ctk.CTkFrame | None = None
        

    def _setup_logging(self) -> None:
        """ Routes logs to both a persisent file and the console.
            OOP Concept - Encapsulation: marked private ('_setup_logging')
            because external modules should not configure/modify logging handlers
            directly.
        """
        Path(config.LOG_FILE).parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            handlers=[
                logging.FileHandler(config.LOG_FILE, encoding="utf-8"),
                logging.StreamHandler(sys.stdout),
            ],
            force = True,
        )
    
    # User-defined private helper method: _center_window
    def _center_window(self) -> None:
        """ 
        Calculate screen dimensions and position the root window dead center.
        """
        if self.root is None:
            return
        
        self.root.geometry(config.WINDOW_GEOMETRY)
        self.root.update_idletasks()
        
        width: int = self.root.winfo_width()
        height: int = self.root.winfo_height()
        x_pos: int = max((self.root.winfo_screenwidth() - width) // 2, 0)
        y_pos: int = max((self.root.winfo_screenheight() - height) // 2, 0)
        self.root.geometry(f"{width}x{height}+{x_pos}+{y_pos}")
        
    # User-defined private helper method: _configure_dark_treeview_style
    def _configure_dark_treeview_style(self) -> None:
        """ Override default light ttk.Treeview colors to match dark theme."""
        style = ttk.Style(self.root)
        
        # 'clam' theme allows custom header background colors on Windows
        if "clam" in style.theme_names():
            style.theme_use("clam")
        
        style.configure(
            "Treeview",
            background="#131C2E",
            foreground="#F8FAFC",
            fieldbackground="#2A3B5C",
            borderwidth=0,
            rowheight=30,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Treeview.Heading",
            background="#19243B",
            foreground="#F97316",
            bordercolor="#2A3B5C",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
        "Treeview",
        background=[("selected", "#2563EB")],
        foreground=[("selected", "#FFFFFF")],
    )
    
    # User-defined private helper method: _clear_current_view
    def _clear_current_view(self) -> None:
        """ 
        Destroy currently active screen frame before mounting a new view.
        To prevent overlapping UI frames and memory leaks when the users log in,
        switch dashboard, or log out back to LoginView
        """
        if self.current_view is not None:
            self.current_view.destroy()
            self.current_view = None
    
    # User-defined Public Routing Method: show_login
    def show_login(self) -> None:
        """ 
        Mount the LoginView and inject AuthController + role-routing callback.
        Invoked at application launch and whenever a user clicks "Log Out".
        Passes on on_login_success=self.route_by_role so LoginView stays
        decoupled from the dashboard classes (Single Responsibility Principle)
        """
        if self.root is None or self.conn is None:
            return
        self._clear_current_view()
        auth_controller = AuthController(self.conn, self.session)
        self.current_view = LoginView(
            root=self.root,
            auth_controller=auth_controller,
            session=self.session,
            on_login_success=self.route_by_role,
        )
    
    # User-defined public routing method: route_by_role
    def route_by_role(self) -> None:
        """ 
        Inspect the authenticated user's role in SessionManager and mount their 
        corresponding role-based dashboard with it's dedicated MVC controller.
        """
        if self.root is None or self.conn is None:
            return
        if not self.session.is_authenticated:
            self.logger.warning("Blocked unauthenticated dashboard navigation attempt.")
            self.show_login()
            return
        
        role: str = self.session.role
        self._clear_current_view()
        auth_controller =AuthController(self.conn, self.session)
        
        if role == "Customer":
            customer_controller = CustomerController(self.conn, self.session)
            self.current_view = CustomerDashboard(
                root=self.root,
                conn = self.conn,
                auth_controller=auth_controller,
                session=self.session,
                on_logout=self.handle_logout,
            )
        elif role == "Driver":
            driver_controller = DriverController(self.conn, self.session)
            self.current_view = DriverDashboard(
                root=self.root,
                conn = self.conn,
                auth_controller=auth_controller,
                session=self.session,
                on_logout=self.handle_logout,
            )
        elif role == "Administrator":
            admin_controller = AdminController(self.conn, self.session)
            self.current_view = AdminDashboard(
                root=self.root,
                conn = self.conn,
                auth_controller=auth_controller,
                session=self.session,
                on_logout=self.handle_logout,
            )
        else:
            self.logger.error("Unknown user role encountered during routing: %s", role)
            messagebox.showerror(
                "Access Error",
                f"Unrecognized account role: '{role}'. Returning to Login.",
                parent=self.root,
            )
            
            self.handle_logout()
            return
        self.logger.info("Routing user '%s' to %s dashboard.", self.session.email, role)
    
    # User defined public routing method: handle_logout
    def handle_logout(self) -> None:
        """
        Clear the active user session and return to the LoginView.
        Wipes sensitive user state (user_id, role, email) from 
        SessionManager before rendering the login screen again.
        """
        self.logger.info("User logged out: %s", getattr(self.session, "email", "unknown"))
        self.session.logout()
        self.show_login()
    
    # User-defined public lifecycle method: start
    
    def start(self) -> None:
        """Initialize the SQLite3 database connection , data persistence, verify tables exist, build the root window, and start GUI."""
        if self.root is None:
            return
        try:
            # 1. Ensure data folder exists, open SQLite3 connection and verify schema
            Path(config.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
            self.db_conn = DatabaseConnection(config.DB_PATH)
            self.conn = self.db_conn.get_connection()
            DatabaseSchemaManager(self.conn).initialize_database()
            self.logger.info("SQLite database initialized at %s", config.DB_PATH)

            # 2. Configure main CustomTkinter root window properties and clean exist hook.
            self.root.title(config.APP_TITLE)
            #self.root.geometry(config.WINDOW_GEOMETRY)
            self.root.minsize(config.MIN_WIDTH, config.MIN_HEIGHT)
            self.root.configure(fg_color=self._BG_CANVAS)
            self.root.protocol("WM_DELETE_WINDOW", self.shutdown)
            self._center_window()
            
            # 3. Configure responsive grid scaling on root window. Allow child views to expand dynamically when window resizes.
            self.root.rowconfigure(0, weight=1)
            self.root.columnconfigure(0, weight=1)
            
            # 4. Match ttk.Treeview tables to the dark glassmorphism theme
            self._configure_dark_treeview_style()
            
            # 5. Launch initial LoginView with centralized router
            self.show_login()
            self.logger.info("Taxi Booking System GUI started.")
            
        
            # Inject dependencies int AuthController and render LoginView.
           # auth_controller=AuthController(conn, self.session)
            #LoginView(root=self.root, auth_controller=auth_controller, session=self.session)
            
            # Run main event loop
            
            self.root.mainloop()
            
        except sqlite3.Error as db_err:
            self.logger.critical("Database startup error: %s", db_err, exc_info=True)
            messagebox.showerror("Database Error", f"Failed to initialize database:\n{db_err}")
            self.shutdown()
        except Exception as exc:
            self.logger.critical("Unexpected start up error: %s", exc, exc_info=True)
            messagebox.showerror("Startup Error", f"An unexpected error occurred:\n{exc}")
            self.shutdown()
    
    # User-defined public lifecycle method: shutdown
    def shutdown(self) -> None:
        """ Safely release SQLite3 locks and destroy the CustomTkinter window."""
        self.logger.info("Shutting down Taxi Booking System.")
        self._clear_current_view()
        if self.db_conn is not None:
            try:
                self.db_conn.close()
            except Exception as exc:
                self.logger.warning("Error closing database connection: %s", exc)
            finally:
                self.db_conn = None
                self.conn = None
        if self.root is not None:
            try:
                self.root.destroy()
            except tk.TclError:
                # Ignore error if window was already destroyed by the OS
                pass
            finally:
                self.root = None    # Prevent accidental reuse after destruction.
#=====================================================================================================================
# Application entry point: starts the Taxi Booking System GUI
#===================================================================================================================
if __name__ == "__main__":
    # Enable DPI scaling before creating the root Tk instance
    enable_high_dpi_aware()
    root = ctk.CTk()
    app = TaxiBookingApp(root)
    app.start()
