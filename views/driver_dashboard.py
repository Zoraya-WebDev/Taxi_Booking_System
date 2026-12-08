"""
File name: driver_dashboard.py
Project name: Taxi_Booking _System
Description:  Responsive Driver Dashboard with Left Navigation Sidebar and 
              synchronized CTkTabview, Vehicle and Permit Profile Banner, Assigned 
              Schedule Management (Start Trips, Complete Local Bank POS Terminal / Cash Payment
              Confirmation, Last-Minute Cancellation Reporting, and Logout.)
"""
# Standard Library: Type-annotate shared SQLite connection passed into view
import sqlite3

# Third-party UI Library: Modern dark-mode frames, buttons, and tabs
import customtkinter as ctk

# Standard GUI toolkit: Native Treeview tables and modal alert dialogs
import tkinter as tk
from tkinter import messagebox, ttk

# Standard library: Provides type annotations for callbacks and row dicts
from typing import Any, Callable


from models.driver import DriverModel

# Local MVC Controllers: Delegates auth and driver trip lifecycle rules
from controllers.auth_controller import AuthController
from controllers.driver_controller import DriverController

# Local View: Returns cleanly to LoginView upon driver logout
from views.login_view import LoginView

# Local configuration: Imports currency symbol (TT$) for fare formatting
import config

# Local State Manager: Accesses active driver session details
from utils.session import SessionManager


# --- Theme Palette Constants (matched with main.py, login_view.py, and the other user dashboards)
_BG_CANVAS = "#090D16"
_BG_SURFACE = "#131C2E"
_BG_ELEVATED = "#19243B"
_BORDER_COLOR = "#2A3B5C"
_SPECULAR_RIM = "#3B82F6"
_BLUE_PRIMARY = "#2563EB"
_BLUE_HOVER = "#1D4ED8"
_ORANGE_ACCENT = "#F97316"
_ORANGE_HOVER = "#EA580C"
_SUCCESS_GREEN = "#10B981"
_DANGER_RED = "#EF4444"
_TEXT_PRIMARY = "#F8FAFC"
_TEXT_MUTED = "#94A3B8"

#===================================================================================================================================
# 1. REUSABABLE U.I. HELPER : StyledTreeview
#===================================================================================================================================
class StyledTreeview(ctk.CTkFrame):
    """ Wraps ttk.Treeview (using 'Treeview' style from main.py) with scrollbars """
    def __init__(
        self,
        parent: tk.Misc,
        columns: list[tuple[str, str, int]],
        **kwargs: Any,
    ) -> None:
        super().__init__(
            parent,
            fg_color=_BG_SURFACE,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=12,
            **kwargs,
        )
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        
        col_ids = [c[0] for c in columns]
        self.tree = ttk.Treeview(self, columns=col_ids, show="headings", style="Treeview")
        
        for col_id, heading, width in columns:
            self.tree.heading(col_id, text=heading)
            self.tree.column(col_id, width=width, minwidth=65, anchor="center", stretch=True)
        
        # Binds scrollbars bi-directionally so dragging or wheeling stays synced
        vsb = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        hsb = ctk.CTkScrollbar(self, orientation="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=(6, 0))
        vsb.grid(row=0, column=1, sticky="ns", padx=(2, 4), pady=(6,0))
        hsb.grid(row=1, column=0, sticky="ew", padx=(6, 0), pady=(2, 4))
        
        # Encapsulation: Maps Treeview item IDs back to full raw dictionaries
        self._row_map: dict[str, dict[str, Any]] ={}
        
    def load_rows(
        self,
        rows: list[dict[str, Any]],
        formatter: Callable[[dict[str, Any]], tuple[Any, ...]],
    ) -> None:
        """ Clears existing table rows and inserts newly formatted records."""
        self.tree.delete(*self.tree.get_children())
        self._row_map.clear()
        for row in rows:
            iid = self.tree.insert("", "end", values=formatter(row))
            self._row_map[iid] = row        
    
    def get_selected_row(self) -> dict[str, Any] | None:
        """ Returns the original raw dictionary for the currently selected row."""
        selection = self.tree.selection()
        if not selection:
            return None
        return self._row_map.get(selection[0])
        
#===================================================================================================================================
# 2A. ActiveScheduleTab(Assigned Trips, Status Updates, POS Payment and Cancel)
#===================================================================================================================================       
class ActiveScheduleTab(ctk.CTkFrame):
    """ Displays active/upcoming driver trips, payment confirmation, completion, and cancellations."""
    def __init__(
        self, 
        parent: tk.Misc,
        driver_controller: DriverController,
        driver_profile: dict[str, Any] | None,
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.driver_controller = driver_controller
        self.driver_profile = driver_profile or {}
        
        self.rowconfigure(3, weight=1)
        self.columnconfigure(0, weight=1)
        
        # Top header and manual refresh button
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        top_bar.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            top_bar,
            text="Assigned Trip Schedule & Operations",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w")
        
        ctk.CTkButton(
            top_bar,
            text="Refresh Schedule",
            width=135,
            fg_color=_BG_ELEVATED,
            hover_color="#24324D",
            border_color=_BORDER_COLOR,
            border_width=1,
            command=self.refresh,
        ).grid(row=0, column=1, sticky="e")
        
        # Vehicle & Local Bank Point of Sale (POS) Terminal Info Strip
        info_card = ctk.CTkFrame(
            self,
            fg_color=_BG_ELEVATED,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=12,
        )
        info_card.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        
        plate = self.driver_profile.get("license_plate", "Unassigned")
        model = self.driver_profile.get("vehicle_model", "Standard Taxi")
        permit = self.driver_profile.get("license_number", "-")
        
        ctk.CTkLabel(
            info_card,
            text=(
                f"Vehicle: {model} ({plate})  |  Permit #: {permit}  |   "
                "Local Bank POS Terminal Active (LINX Debit / Visa / Mastercard)"
            ),
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=_ORANGE_ACCENT,
        ).pack(anchor="w", padx=16, pady=10)
        
        # Trip Lifecycle & Payment Confirmation Action Bar
        action_bar = ctk.CTkFrame(
            self,
            fg_color=_BG_SURFACE,
            border_color=_SPECULAR_RIM,
            border_width=1,
            corner_radius=12,
        )
        action_bar.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        
        ctk.CTkButton(
            action_bar,
            text="Start Trip",
            command=self._handle_start_trip,
            fg_color=_BLUE_PRIMARY,
            hover_color=_BLUE_HOVER,
            width=115,
            height=36,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="left", padx=(14, 6), pady=10)
        
        ctk.CTkButton(
            action_bar,
            text="Mark Trip Completed",
            command=self._handle_complete_trip,
            fg_color=_SUCCESS_GREEN,
            hover_color="#059669",
            width=165,
            height=36,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="left", padx=6, pady=10)
        
        ctk.CTkButton(
            action_bar,
            text="Confirm Payment (Card/Cash)",
            command=self._handle_confirm_payment,
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            width=120,
            height=36,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="left", padx=6, pady=10)
        
        ctk.CTkButton(
            action_bar,
            text="Report Last-Minute Cancellation",
            command=self._handle_report_cancellation,
            fg_color=_DANGER_RED,
            hover_color="#DC2626",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold")
        ).pack(side="right", padx=14, pady=10)
        
        # Assigned Schedule Table
        currency = getattr(config, "CURRENCY_SYMBOL", "TT$")
        cols = [
            ("booking_id", "ID", 60),
            ("trip_date", "Date", 100),
            ("start_time", "Start", 80),
            ("end_time", "End", 80),
            ("customer_name", "Customer", 145),
            ("customer_phone", "Phone", 115),
            ("pickup_name", "Pickup Location", 150),
            ("dropoff_name", "Drop-off Location", 150),
            ("payment_method", "Payment Method", 95),
            ("payment_status", "Paid?", 80),
            ("fare", f"Fare ({currency})", 85),
            ("status", "Status", 100),
        ]
        self.schedule_table = StyledTreeview(self, cols)
        self.schedule_table.grid(row=3, column=0, sticky="nsew")
    
    def refresh(self) -> None:
        """ Loads Assigned, In-Progress, and unpaid Completed trips for the Driver"""
        all_jobs = self.driver_controller.get_assigned_jobs()
        active_jobs = [
            j for j in all_jobs
            if j.get("status") in ("Assigned", "In-Progress")
            or (j.get("status") == "Completed" and j.get("payment_status") == "Unpaid")
        ]
        self.schedule_table.load_rows(
            active_jobs,
            lambda j: (
                j["booking_id"],
                j["trip_date"],
                j["start_time"],
                j.get("end_time", "-"),
                j["customer_name"],
                j.get("customer_phone", "-"),
                j["pickup_name"],
                j["dropoff_name"],
                j.get("payment_method", "Cash"),
                j.get("payment_status", "Unpaid"),
                f"{j['fare']:.2f}",
                j["status"],
            ),
        )
    
    def _handle_start_trip(self) -> None:
        """ Transitions selected 'Assigned' trip to 'In-Progress'."""
        job = self.schedule_table.get_selected_row()
        if not job:
            messagebox.showwarning("No Selection", "Please select an 'Assigned' trip to start.", parent=self)
            return
        
        ok, msg = self.driver_controller.start_trip(job["booking_id"])
        if ok:
            messagebox.showinfo("Trip Started", msg, parent=self)
            self.refresh()
        else:
            messagebox.showerror("Cannot Start Trip", msg, parent=self)
    
    def _handle_complete_trip(self) -> None:
        """ Marks selected active trip as 'Completed' at passenger drop-off location."""
        job = self.schedule_table.get_selected_row()
        if not job:
            messagebox.showwarning("No Selection", "Please select an Active trip to mark as Completed.", parent=self)
            return
        
        ok, msg = self.driver_controller.complete_trip(job["booking_id"])
        if ok:
            messagebox.showinfo("Trip Completed", msg, parent=self)
            self.refresh()
        else:
            messagebox.showerror("Cannot Complete Trip", msg, parent=self)
    
    def _handle_confirm_payment(self) -> None:
        """ Confirms Cash or Local Bank POS Card settlement for the selected trip."""
        job = self.schedule_table.get_selected_row()
        if not job:
            messagebox.showwarning("No Selection", "Please select a trip to confirm payment.", parent=self)
            return
        
        currency = getattr(config, "CURRENCY_SYMBOL", "TT$")
        method = job.get("payment_method", "Cash")
        fare_txt = f"{currency}{job['fare']:.2f}"
        
        if method == ("Credit Card", "Debit Card", "Card"):
            prompt_msg = (
                f"Confirm Local Bank POS Terminal approval for {fare_txt}?\n\n"
                f"Passenger: {job['customer_name']}\n"
                "Verfiy LINX Debit / Visa / Mastercard approval on your POS terminal before confirming."
            )
        else: 
            prompt_msg = (
                f"Confirm Cash payment of {fare_txt} received from {job['customer_name']}?"
            )
        if not messagebox.askyesno("Confirm Trip Payment", prompt_msg, parent=self):
                return
        ok, msg = self.driver_controller.confirm_payment(job["booking_id"])
        if ok:
            messagebox.showinfo("Payment Confirmed", msg, parent=self)
            self.refresh()
        else:
            messagebox.showerror("Payment Error", msg, parent=self)
    
    def _handle_report_cancellation(self) -> None:
        """ Prompts for an explanation and records a driver-reported cancellation."""
        job = self.schedule_table.get_selected_row()
        if not job:
            messagebox.showwarning(
                "No Selection",
                "Please select an assigned trip to report a last-minute cancellation.", 
                parent=self,
            )
            return
        
        dialog=ctk.CTkInputDialog(
            text=f"Enter reason for last-minute cancellation on Booking #{job['booking_id']} (min 5 characters):",
            title= "Report Last-Minute Cancellation",
        )
        reason = dialog.get_input()
        if reason is None:
            return
        
        ok, msg = self.driver_controller.report_cancellation(job["booking_id"], reason)
        if ok:
            messagebox.showinfo("Trip Cancellation Recorded", msg, parent=self)
            self.refresh()
        else:
            messagebox.showerror("Cancellation Error", msg, parent=self)

#===================================================================================================================================
# 2B. TripHistoryTab(Complete Assigned Schedule & Collected Fares Summary)
#===================================================================================================================================      
class TripHistoryTab(ctk.CTkFrame):
    """ Displays all assigned, completed and cancelled trips along with the collected fares."""
    def __init__(
        self, 
        parent: tk.Misc,
        driver_controller: DriverController
        ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.driver_controller = driver_controller
        
        self.rowconfigure(2, weight=1)
        self.columnconfigure(0, weight=1)
        
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        top_bar.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            top_bar,
            text="Complete Trip Log & Collect Taxi Fares",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w")
        
        ctk.CTkButton(
            top_bar,
            text="Refresh Log",
            width=125,
            fg_color=_BG_ELEVATED,
            hover_color="#24324D",
            border_color=_BORDER_COLOR,
            border_width=1,
            command=self.refresh,
        ).grid(row=0, column=1, sticky="e")
        
        summary_card = ctk.CTkFrame(
            self, 
            fg_color=_BG_ELEVATED,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=12,
        )
        summary_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        
        currency = getattr(config, "CURRENCY_SYMBOL", "TT$")
        self.summary_lbl = ctk.CTkLabel(
            summary_card,
            text=(
                f"Total Assigned Trips: 0 | Completed: 0 |" 
                f"Confirmed Collected Taxi Fares:{currency}0.00",
            ),
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=_SUCCESS_GREEN,
        )
        self.summary_lbl.pack(anchor="w",padx=16, pady=10)
        
        cols = [
            ("booking_id", "ID", 65),
            ("trip_date", "Date", 100),
            ("start_time", "Start", 80),
            ("end_time", "End", 80),
            ("customer_name", "Customer", 150),
            ("pickup_name", "Pickup Location", 155),
            ("dropoff_name", "Drop-off Location", 155),
            ("payment_method", "Payment Method", 100),
            ("payment_status", "Payment", 90),
            ("fare", f"Taxi Fare ({currency})", 90),
            ("status", "Status", 105),
        ]
        self.history_table = StyledTreeview(self, cols)
        self.history_table.grid(row=2, column=0, sticky="nsew")
    
    def refresh(self) -> None:
        """ Reloads full driver trip history and recomputes collected fare totals."""
        jobs = self.driver_controller.get_assigned_jobs()
        completed_count = sum(1 for j in jobs if j.get("status") == "Completed")
        collected_sum = sum(
            float(j.get("fare", 0.0)) for j in jobs if j.get("payment_status") == "Paid"
        )
        currency = getattr(config, "CURRENCY_SYMBOL", "TT$")
        
        self.summary_lbl.configure(
            text=(
                f"Total Assigned Trips: {len(jobs)} |"
                f"Completed: {completed_count} |"
                f"Confirmed Collected Taxi Fares: {currency}{collected_sum:,.2f}"
            )
        )
        
        self.history_table.load_rows(
            jobs,
            lambda j:(
             j["booking_id"],
             j["trip_date"],
             j["start_time"],
             j.get("end_time", "-"),
             j["customer_name"],
             j["pickup_name"],
             j["dropoff_name"],
             j.get("payment_method", "Cash"),
             j.get("payment_status", "Unpaid"),
             f"{j['fare']:.2f}",
             j["status"],   
            ),
        )
        
#===================================================================================================================================
# 3. MAIN DASHBOARD SHELL (DriverDashboard with Left Sidebar and CTKTabview)
#===================================================================================================================================
class DriverDashboard(ctk.CTkFrame):
    """ Driver Workspace combining a persistent Left Navigation Sidebar with a 
        synchronized CustomTkinter CTkTabview for managing assigned trips, POS/Cash
        payments, trip completion, last-minute cancellations, and logout.
    """
    def __init__(self,
        root: tk.Misc,
        conn: sqlite3.Connection,
        auth_controller: AuthController,
        session: SessionManager,
        on_logout: Callable[[], None] | None = None,
        ) -> None:
        super().__init__(root, fg_color=_BG_CANVAS, corner_radius=0)
        self.root = root
        self.conn = conn
        self.auth_controller = auth_controller
        self.session = session
        self.on_logout = on_logout
        self.driver_controller = DriverController(conn, session)
        
        driver_model = DriverModel(conn)
        self.driver_profile = (
            driver_model.get_by_driver_id(session.driver_id)
            if getattr(session, "driver_id", None) is not None
            else None
        )
        
        # Mounts dashboard responsively across 100% of the root window
        self.grid(row=0, column=0, sticky="nsew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=0)          # Fixed-width Left Navigation Sidebar
        self.columnconfigure(1, weight=1)          # Expanding Main Workspace + CTkTabview
        
        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        self.tabs: dict[str, Any] = {}
        
        self._build_sidebar()
        self._build_main_tabview()
        self.select_section("Active Schedule")
    
    #-----------------------------------------------------------------------
    # Left Navigation Sidebar
    #-----------------------------------------------------------------------
    def _build_sidebar(self) -> None:
        """ Builds persistent left sidebar with driver identity and logout."""
        sidebar = ctk.CTkFrame(
            self,
            width=235,
            fg_color=_BG_SURFACE,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=0,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.columnconfigure(0, weight=1)
        # Flexible spacer row pushes Log Out button to the bottom of the sidebar
        sidebar.rowconfigure(5, weight=1)
        
        ctk.CTkLabel(
            sidebar,
            text="STREET WISE APP",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=_ORANGE_ACCENT,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(22, 2))
        
        driver_name = getattr(self.session, "full_name", None) or getattr(self.session, "email", "Driver")
        plate = (self.driver_profile or {}).get("license_plate", "")
        subtitle = (f"({plate})" if plate else f"Driver • {driver_name}")
        
        ctk.CTkLabel(
            sidebar,
            text=subtitle,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=_TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w", padx=20, pady=(0, 20))
        
        nav_items = [
            ("Active Schedule", "📅 Active Schedule"),
            ("Trip History", " 🕰️ Trip History"),
        ]
        
        for idx, (tab_key, display_text) in enumerate(nav_items, start=2):
            btn = ctk.CTkButton(
                sidebar,
                text=display_text,
                anchor="w",
                height=42,
                corner_radius=10,
                fg_color="transparent",
                hover_color=_BG_ELEVATED,
                text_color=_TEXT_PRIMARY,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                command=lambda k=tab_key: self.select_section(k),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=14, pady=4)
            self.nav_buttons[tab_key] = btn
            
        ctk.CTkButton(
            sidebar,
            text="Log Out",
            height=40,
            corner_radius=10,
            fg_color=_BG_ELEVATED,
            hover_color=_DANGER_RED,
            border_color=_BORDER_COLOR,
            border_width=1,
            text_color=_TEXT_PRIMARY,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command=self._handle_logout,
        ).grid(row=6, column=0, sticky="ew", padx=14, pady=20)
    
    #-------------------------------------------------------------------------
    # Main Workspace Tabview
    #-------------------------------------------------------------------------
    def _build_main_tabview(self) -> None:
        """ Builds CTkTabview workspace hosting the ActiveScheduleTab and TripHistoryTab."""
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.grid(row=0, column=1, sticky="nsew", padx=20, pady=16) 
        workspace.rowconfigure(0, weight=1)
        workspace.columnconfigure(0, weight=1) 
        
        self.tabview = ctk.CTkTabview(
            workspace,
            fg_color=_BG_CANVAS,
            segmented_button_fg_color=_BG_SURFACE,
            segmented_button_selected_color=_BLUE_PRIMARY,
            segmented_button_selected_hover_color=_BLUE_HOVER,
            segmented_button_unselected_color=_BG_SURFACE,
            segmented_button_unselected_hover_color=_BG_ELEVATED,
            text_color=_TEXT_PRIMARY,
            corner_radius=14,
            command=self._on_tab_clicked,
        )
        self.tabview.grid(row=0, column=0, sticky="nsew")
        
        for name in ["Active Schedule", "Trip History"]:
            tab_frame = self.tabview.add(name)
            tab_frame.rowconfigure(0, weight=1)
            tab_frame.columnconfigure(0, weight=1)
            
            if name == "Active Schedule":
                self.tabs["Active Schedule"] = ActiveScheduleTab(
                    self.tabview.tab("Active Schedule"),
                    self.driver_controller,
                    self.driver_profile,
                )
                self.tabs["Active Schedule"].grid(row=0, column=0, sticky="nsew", padx=6, pady=8)
            elif name == "Trip History":
                self.tabs["Trip History"] = TripHistoryTab(
                    self.tabview.tab("Trip History"),
                    self.driver_controller,
                )
                self.tabs["Trip History"].grid(row=0, column=0, sticky="nsew", padx=6, pady=8)
    
    #---------------------------------------------------------------------------------
    # Sidebar <-> Tabview Synchronization and Logout
    #---------------------------------------------------------------------------------
    def select_section(self, tab_key:str) -> None:
        """ Switches CTkTabview programmatically when a sidebar button is clicked."""
        self.tabview.set(tab_key)
        self._highlight_nav_button(tab_key)
        self._refresh_tab(tab_key)
        
    def _on_tab_clicked(self) -> None:
        """ Syncs sidebar highlight and reloads data when a tab header is clicked."""
        active_tab = self.tabview.get()
        self._highlight_nav_button(active_tab)
        self._refresh_tab(active_tab)
    
    def _highlight_nav_button(self, active_key:str) -> None:
        """ Highlights the active sidebar navigation item in the color Primary Blue."""
        for key, btn in self.nav_buttons.items():
            if key == active_key:
                btn.configure(fg_color=_BLUE_PRIMARY, text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=_TEXT_PRIMARY)
    
    def _refresh_tab(self, tab_key:str) -> None:
        """ Reloads live SQLite data inside the newly activated tab."""
        tab_widget = self.tabs.get(tab_key)  
        if tab_widget is not None and hasattr(tab_widget, "refresh"):
            tab_widget.refresh() 
    
    def _handle_logout(self) -> None:
        """ Records the logout audit entry, clears session, and returns to LoginView."""
        if self.on_logout is not None:
            self.on_logout()
        else:
            self.session.logout()
            self.session.logout()
            self.destroy()
        
        LoginView(
            root=self.root,
            auth_controller=self.auth_controller,
            session=self.session
        )   
        
