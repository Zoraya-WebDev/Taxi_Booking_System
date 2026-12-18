"""
File name: admin_dashboard.py
Project name: Taxi_Booking _System
Description: Responsive Glassmorphism Dark-Theme Administrator Dashboard with 
             full CRUD on Bookings, Users and Fleet and Location/Tarrif Zone, plus Overview KPI's,
             Schedule Conflict Verification on Booking Dispatch, Multi-Role User and Fleet Management,
              CRUD, Monthly Analytics, CSV Export, and Audit Trail.
"""

# Standard library: Compute default trip dates/durations and current month
from datetime import datetime, timedelta

# Standard library: Type-annotate SQLite connections passed into views
import sqlite3

# Standard library: Provide type annotations for callbacks and row dicts
from typing import Any, Callable

# Third-party UI library: Modern dark-mode frames, buttons, tabs, and inputs
import customtkinter as ctk

# Standard GUI toolkit: Native file save dialogs, alerts, and Treeview tables
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# Local configuration: Import currency symbols, buffer minutes, and formats
import config

# Local MVC Controllers: Delegates all business rules and SQL writes
from controllers.admin_controller import AdminController
from controllers.auth_controller import AuthController

# Local Data-Access Model: Direct user lookup helpers where needed
from models.user import UserModel

# Local Utilities: Zone fare previewing and centralized session state
from utils.fare_calculator import FareCalculator
from utils.session import SessionManager

# Local View: Return to LoginView cleanly upon Administrator sign-out
from views.login_view import LoginView


# --- Theme Palette Constants (Matched to main.py and login_view.py)---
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
    """ Wraps ttk.Treeview (Using 'Treeview' style from main.py) and a vertical CTkScrollbar."""
    def __init__(
        self,
        parent: tk.Misc,
        columns: list[tuple[str, str, int]],
        **kwargs: Any,
    ) -> None:
        # Inheritance; Extend CTkFrame to give ttk.Treeview rounded borders
        super().__init__(
            parent,
            fg_color= _BG_SURFACE,
            border_color= _BORDER_COLOR,
            border_width=1,
            corner_radius=12,
            **kwargs,
        )
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        
        col_ids = [c[0] for c in columns]
        # Uses the dark 'Treeview' ttk style registered in main.py
        self.tree = ttk.Treeview(self, columns=col_ids, show="headings", style="Treeview")
        
        for col_id, heading, width in columns:
            self.tree.heading(col_id, text=heading)
            self.tree.column(col_id, width=width, minwidth=65, anchor="center", stretch=True)
        
        # Attach both vertical and horizontal scrollbars for narrow windows  
        vsb = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        hsb = ctk.CTkScrollbar(self, orientation="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set) 
        
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=(6, 0))
        vsb.grid(row=0, column=1, sticky="ns", padx=(2, 4), pady=(6, 0))
        hsb.grid(row=1, column=0, sticky="ew", padx=(6, 0), pady=(2, 4))
        
        # Encapsulation: Maps Treeview item IDs (iid) back to full raw dicts
        self._row_map: dict[str, dict[str, Any]] = {}
        
    def load_rows(
        self,
        rows: list[dict[str, Any]],
        formatter: Callable[[dict[str, Any]], tuple[Any, ...]],
    ) -> None:
        """ Clear existing table rows and populate formatted records."""
        self.tree.delete(*self.tree.get_children())
        self._row_map.clear()
        for row in rows:
            iid = self.tree.insert("", "end", values=formatter(row))
            self._row_map[iid] = row
            
    def get_selected_row(self) -> dict[str, Any] | None:
        """ Return the original raw dictionary for the currently selected row"""
        selection = self.tree.selection()
        if not selection:
            return None
        return self._row_map.get(selection[0])

#=============================================================================================
#  2. MODAL POPUP: BookingConfirmationPopup (Full Booking, Customer and Driver Details)
#=============================================================================================
class BookingConfirmationPopup(ctk.CTkToplevel):
    """ Modal summary popup displaying full details for any selected or newly assigned booking."""
    def __init__(self, parent: tk.Misc, details: dict[str, Any]) -> None:
        super().__init__(parent)
        booking_id = details.get("booking_id", "N/A")
        self.title(f"Booking Details - ID #{booking_id}")
        self.geometry("460x580")
        self.resizable(False, False)
        self.configure(fg_color=_BG_CANVAS)
        
        # Keeps popup centered and modal over AdminDashboard
        self.transient(parent.winfo_toplevel())
        self.grab_set()
        self.focus_force()
        
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        
        # Top Header Banner
        header_frame = ctk.CTkFrame(
            self,
            fg_color=_BG_ELEVATED,
            border_color=_SPECULAR_RIM,
            border_width=1,
            corner_radius=12,
        )
        header_frame.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 10))
        
        ctk.CTkLabel(
            header_frame,
            text=f"Currently Viewing Booking (ID: {booking_id})",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=_ORANGE_ACCENT,
        ).pack(anchor="w", padx=16, pady=(12, 2))
        
        ctk.CTkLabel(
            header_frame,
            text=f"Booking Made: {details['created_at']}",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=_TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(0, 12))
        
        # Scrollable Details Body Card
        body = ctk.CTkScrollableFrame(
            self,
            fg_color=_BG_SURFACE,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=12,
        )
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 12))
        body.columnconfigure(0, weight=1)
        
        # Section 1: Customer Details
        self._add_section_header(body, "Customer:")
        self._add_detail_line(body, " Customer ID", str(details["customer_id"]))
        self._add_detail_line(body, "Customer's Name", str(details["customer_name"]))
        self._add_detail_line(body, "Phone number", str(details["customer_phone"]))
        self._add_detail_line(body, "Email Address", str(details["customer_email"]))
        
        self._add_divider(body)
        
        # Section 2: Assigned Driver Details
        self._add_section_header( body, "Assigned Driver:")
        if details.get("driver_id") is not None:
            self._add_detail_line(body, "Driver ID", str(details["driver_id"]))
            self._add_detail_line(body, "Driver's Name", str(details["driver_name"]))
            self._add_detail_line(body, "Phone Number", str(details["driver_phone"]))
            self._add_detail_line(body, "Email Address", str(details["driver_email"]))
            self._add_detail_line(
                body,
                "Vehicle",
                f"{details['vehicle_model']} ({details['license_plate']})",
            )
            self._add_detail_line(body, "Driver's License No.", str(details["license_number"]))
        else:
            self._add_detail_line(body, "Assignment", "Unassigned (Awaiting Driver Dispatch)")
        
        self._add_divider(body)
        
        # Section 3: Pickup, Destination/Drop-off, Schedule and Fare
        self._add_section_header(body, "Pickup Location:")
        ctk.CTkLabel(
            body,
            text=str(details["pickup_address"]),
            wraplength=380,
            justify="left",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=_TEXT_PRIMARY,
        ).pack(anchor="w", padx=14, pady=(0, 8))
        
        self._add_section_header(body, "Drop-off Location")
        ctk.CTkLabel(
            body,
            text=str(details["dropoff_address"]),
            wraplength=380,
            justify="left",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=_TEXT_PRIMARY,
        ).pack(anchor="w", padx=14, pady=(0, 10))
        
        self._add_detail_line(
            body,
            "Schedule",
            f"{details['trip_date']} | {details["start_time"]} - {details['end_time']}",
        )
        currency = getattr(config, "CURRENCY_SYMBOL", "TT$")
        fare_val = float(details["fare"])
        self._add_detail_line(
            body,
            "Fare & Payment Method",
            f"{currency}{fare_val:,.2f} ({details['payment_method']})",
        )
        
        # Status Highlight
        status_text = str(details["status"])
        status_color = _DANGER_RED if status_text == "Cancelled" else _SUCCESS_GREEN
        ctk.CTkLabel(
            body,
            text=f"Status: {status_text}",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=status_color,
        ).pack(anchor="w", padx=14, pady=(10, 12))
        
        # Bottom Exit Button
        ctk.CTkButton(
            self,
            text="Exit",
            command=self._close,
            fg_color=_BLUE_PRIMARY,
            hover_color=_BLUE_HOVER,
            height=38,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        ).grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 16))
        
        self.protocol("WM_DELETE_WINDOW", self._close)
        
    def _add_section_header(self, parent: ctk.CTkScrollableFrame, title: str) -> None:
        ctk.CTkLabel(
            parent,
            text=title,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=_ORANGE_ACCENT,
        ).pack(anchor="w", padx=14, pady=(8,2))
    
    def _add_detail_line(self, parent: ctk.CTkScrollableFrame, label:str, value:str) -> None:
        ctk.CTkLabel(
            parent,
            text=f"{label}: {value}",
            wraplength=380,
            justify="left",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=_TEXT_PRIMARY,
        ).pack(anchor="w", padx=14, pady=1)
    
    def _add_divider(self, parent:ctk.CTkScrollableFrame) -> None:
        ctk.CTkFrame(parent, height=1, fg_color=_BORDER_COLOR).pack(
            fill="x", padx=14, pady=(8, 4)
        )
    
    def _close(self) -> None:
        self.grab_release()
        self.destroy()
                
#===================================================================================================================================
# 3A. OverviewTab (KPIs & Urget Dispatch Queue) 
#===================================================================================================================================
class OverviewTab(ctk.CTkFrame):
    """ Displays monthly operational KPIs and urgent unassigned bookings."""
    
    def __init__(
        self,
        parent: tk.Misc,
        admin_controller: AdminController,
        on_open_dispatch: Callable[[], None],
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.admin_controller = admin_controller
        self.on_open_dispatch = on_open_dispatch
        
        self.rowconfigure(2, weight=1)
        self.columnconfigure(0, weight=1)
        
        # Top header bar with quick-jump shortcut to Dispatch Tab
        title_bar = ctk.CTkFrame(self, fg_color="transparent")
        title_bar.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        title_bar.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            title_bar,
            text="Operations Overview",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w")
        
        ctk.CTkButton(
            title_bar,
            text="Open Dispatch Console →",
            command=self.on_open_dispatch,
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            height=36,
            corner_radius=9,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).grid(row=0, column=1, sticky="e")
        
        # 4-column reponsive KPI Summary Card
        kpi_grid = ctk.CTkFrame(self, fg_color="transparent")
        kpi_grid.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        kpi_grid.columnconfigure((0, 1, 2, 3), weight=1)
        
        self.kpi_revenue_lbl = self._create_kpi_card(
            kpi_grid, 0, "COLLECTED REVENUE (MONTH)", f"{config.CURRENCY_SYMBOL}0.00", _ORANGE_ACCENT
        )
        self.kpi_pending_lbl = self._create_kpi_card(
            kpi_grid, 1, "PENDING DISPATCH", "0", "#F59E0B"
        )
        self.kpi_drivers_lbl = self._create_kpi_card(
            kpi_grid, 2, "ACTIVE DRIVERS", "0", _SUCCESS_GREEN
        )
        self.kpi_bookings_lbl = self._create_kpi_card(
            kpi_grid, 3, "MONTHLY BOOKINGS", "0", _SPECULAR_RIM
        )
        
        # Unassigned ('Pending') Bookings Table Card
        queue_card = ctk.CTkFrame(
            self,
            fg_color=_BG_SURFACE,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=14,
        )
        queue_card.grid(row=2, column=0, sticky="nsew")
        queue_card.rowconfigure(1, weight=1)
        queue_card.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            queue_card,
            text= "Unassigned Bookings Queue (Pending)",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))
        
        cols = [
            ("booking_id", "Booking ID", 85),
            ("trip_date", "Trip Date", 105),
            ("start_time", "Start Time", 95),
            ("customer_name", "Customer", 150),
            ("pickup_name", "Pickup Location", 160),
            ("dropoff_name", "Drop-off Location", 160),
            ("fare", f"Fare({config.CURRENCY_SYMBOL})", 95),
        ]
        self.pending_table = StyledTreeview(queue_card, cols)
        self.pending_table.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.pending_table.tree.bind("<Double-1>", lambda _: self._view_selected_pending_booking())
    
    def _view_selected_pending_booking(self) -> None:
        """ Opens BookingConfirmationPopup when Admin double-clicks a pending booking row."""
        booking = self.pending_table.get_selected_row()
        if not booking:
            return
        details = self.admin_controller.get_booking_confirmation_details(int(booking["booking_id"]))
        if details:
            BookingConfirmationPopup(self, details)
    
    def _create_kpi_card(
        self, parent: ctk.CTkFrame, col: int, title: str, initial_val: str, accent: str
    ) -> ctk.CTkLabel:
        """ Builds a styled metric card and returns its dynamic value label."""
        card = ctk.CTkFrame(
            parent,
            fg_color=_BG_ELEVATED,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=14,
        )
        padx = (0, 8) if col < 3 else (0, 0)
        card.grid(row=0, column=col, sticky="nsew", padx=padx)
        
        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(14, 4))
        
        val_lbl = ctk.CTkLabel(
            card,
            text=initial_val,
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=accent,
        )
        val_lbl.pack(anchor="w", padx=16, pady=(0, 14))
        return val_lbl
    
    def refresh(self) -> None:
        """ Fetch the latest monthly KPIs, active driver count, and Pending queue."""
        current_ym = datetime.now().strftime("%Y-%m")
        ok, _, kpis =self.admin_controller.get_monthly_kpis(current_ym)
        collected = kpis.get("collected_revenue", 0.0) if ok else 0.00
        total_month = kpis.get("total_bookings", 0) if ok else 0
         
        pending_rows = self.admin_controller.get_all_bookings("Pending")
        active_drivers = self.admin_controller.get_active_drivers()
        
        self.kpi_revenue_lbl.configure(text=f"{config.CURRENCY_SYMBOL}{collected:,.2f}")
        self.kpi_pending_lbl.configure(text=str(len(pending_rows)))
        self.kpi_drivers_lbl.configure(text=str(len(active_drivers)))
        self.kpi_bookings_lbl.configure(text=str(total_month))
        
        self.pending_table.load_rows(
            pending_rows,
            lambda r:(
                r["booking_id"],
                r["trip_date"],
                r["start_time"],
                r["customer_name"],
                r["pickup_name"],
                r["dropoff_name"],
                f"{r['fare']:.2f}",
            ),
        )
    
#===================================================================================================================================
# 3B. DispatchTab (Full Booking CRUD, Conflict Verification & Assignment). 
#===================================================================================================================================
class DispatchTab(ctk.CTkFrame):
    """ Provides booking CRUD, status filtering, and conflict-checked dispatch."""
    def __init__(self, parent: tk.Misc, admin_controller: AdminController) -> None:
        super().__init__(parent, fg_color="transparent")
        self.admin_controller = admin_controller
        self.fare_calculator = FareCalculator(admin_controller.conn)
        # Maps dropdown display labels ("Name - Plate (#ID)" to driver_id)
        self.driver_option_map: dict[str, int] = {}
        
        self.rowconfigure(2, weight=1)
        self.columnconfigure(0, weight=1)
        
        # Top Header bar with status filter, "+ New Booking", and Refresh
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))  
        top_bar.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            top_bar,
            text="Dispatch Console and Booking CRUD",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w")
        
        filter_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        filter_box.grid(row=0, column=1, sticky="e")
        
        ctk.CTkLabel(
            filter_box, 
            text="Filter Status:", 
            text_color=_TEXT_MUTED).pack(side="left", padx=(0, 6))
        
        #Uses config.BOOKING_STATUSES so 'In-Progress' matches SQLite values
        status_options = ["All", *config.BOOKING_STATUSES]
        self.status_filter = ctk.CTkOptionMenu(
            filter_box,
            values=status_options,
            command=lambda _:self.refresh(),
            fg_color=_BG_ELEVATED,
            button_color=_BLUE_PRIMARY,
            width=140,
        )
        self.status_filter.set("All")
        self.status_filter.pack(side="left", padx=(0, 8))
        
        ctk.CTkButton(
            filter_box,
            text="+ New Booking",
            width=120,
            fg_color=_SUCCESS_GREEN,
            hover_color="#059669",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command=self._open_create_booking_modal,
        ).pack(side="left", padx=(0, 6))
        
        ctk.CTkButton(
            filter_box,
            text="↻ Refresh",
            width=85,
            fg_color=_BG_ELEVATED,
            hover_color="#24324D",
            border_color=_BORDER_COLOR,
            border_width=1,
            command=self.refresh,
        ).pack(side="left")
        
        # Driver Dispatch & Conflict Check Action Strip
        dispatch_card = ctk.CTkFrame(
            self,
            fg_color=_BG_ELEVATED,
            border_color=_SPECULAR_RIM,
            border_width=1,
            corner_radius=12,
        )
        dispatch_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        
        ctk.CTkLabel(
            dispatch_card,
            text="Assign Driver:",
            font = ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).pack(side="left", padx=(14, 8), pady=10)
        
        self.driver_menu = ctk.CTkOptionMenu(
            dispatch_card,
            values=["No Active Drivers"],
            width=250,
            fg_color=_BG_CANVAS,
            button_color=_ORANGE_ACCENT,
        )
        self.driver_menu.pack(side="left", padx=4, pady=10)
        
        ctk.CTkButton(
            dispatch_card,
            text="Verify Conflict & Dispatch",
            command=self._assign_selected_driver,
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="left", padx=8, pady=10)
        
        ctk.CTkButton(
            dispatch_card,
            text="Delete / Cancel",
            command=self._cancel_selected_booking,
            fg_color=_DANGER_RED,
            hover_color="#DC2626",
            width=125,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="right", padx=(6, 14), pady=10)
        
        ctk.CTkButton(
            dispatch_card,
            text="Edit Status",
            command=self._open_edit_status_modal,
            fg_color=_BLUE_PRIMARY,
            hover_color=_BLUE_HOVER,
            width=110,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="right", padx=6, pady=10)
        
        ctk.CTkButton(
            dispatch_card,
            text="View Details",
            command= self._view_selected_booking,
            fg_color=_BG_SURFACE,
            hover_color="#24324D",
            border_color=_SPECULAR_RIM,
            border_width=1,
            width=115,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="right", padx=6, pady=10)
        
        # Master Bookings Table
        cols =[
            ("booking_id", "ID", 65),
            ("trip_date", "Date", 100),
            ("start_time", "Time", 85),
            ("customer_name", "Customer", 145),
            ("pickup_name", "Pickup Location", 150),
            ("dropoff_name", "Drop-off Location", 150),
            ("driver_name", "Assigned Driver", 145),
            ("fare", f"Fare({config.CURRENCY_SYMBOL})", 90),
            ("status", "Status", 105),
        ]
        self.bookings_table = StyledTreeview(self, cols)
        self.bookings_table.grid(row=2, column=0, sticky="nsew")
        self.bookings_table.tree.bind("<Double-1>", lambda _: self._view_selected_booking())
        
    
    def refresh(self) -> None:
        """ Reloads active driver dropdown options and filtered booking rows."""
        # Populate active drivers dropdown: "Full Name - PLATE (#ID)"
        drivers = self.admin_controller.get_active_drivers()
        self.driver_option_map = {f"{d['full_name']}-{d.get('license_plate') or 'N/A'} (#{d['driver_id']})": int(d["driver_id"]) for d in drivers}
        if self.driver_option_map:
            labels = list(self.driver_option_map.keys())
            self.driver_menu.configure(values=labels)
            if self.driver_menu.get() not in self.driver_option_map:
                self.driver_menu.set(labels[0])
        else:
            self.driver_menu.configure(values=["No Active Drivers"])
            self.driver_menu.set("No Active Drivers")
            
        # Load bookings filtered by the active status  dropdown seleection    
        selected_status = self.status_filter.get() 
        rows = self.admin_controller.get_all_bookings(selected_status)
        self.bookings_table.load_rows(
            rows,
            lambda b: (
                b["booking_id"],
                b["trip_date"],
                b["start_time"],
                b["customer_name"],
                b["pickup_name"],
                b["dropoff_name"],
                b["driver_name"],
                f"{b['fare']:.2f}",
                b["status"],
            ),
        )
        
        # Match the exact label format shown in the dropdown: "Name - Plate (#ID)"
        drivers = self.admin_controller.get_active_drivers()
        self.driver_option_map = {
            f"{d['full_name']} - {d.get('license_plate' or 'N/A')} (#{d['driver_id']})": int (d["driver_id"])
            for d in drivers
        }
        if self.driver_option_map:
            labels = list(self.driver_option_map.keys())
            self.driver_menu.configure(values=labels)
            if self.driver_menu.get() not in self.driver_option_map:
                self.driver_menu.set(labels[0])
        else:
            self.driver_menu.configure(values=["No Active Drivers"])
            self.driver_menu.set("No Active Drivers")

        selected_status = self.status_filter.get()
        status_arg = None if selected_status == "All" else selected_status
        rows = self.admin_controller.get_all_bookings(status_arg)

        self.bookings_table.load_rows(
            rows,
            lambda r:(
             r["booking_id"],
             r["trip_date"],
             r["start_time"],
             r["customer_name"],
             r["pickup_name"],
             r["dropoff_name"],
             r.get("driver_name") or "Unassigned",
             f"{r['fare']:.2f}",
             r["status"],   
            ),
        )
    
    def  _verify_and_dispatch(self) -> None:
        booking = self.admin_controller.get_selected_row()
        if not booking:
            messagebox.showwarning(
                "No Booking Selected",
                "Please select a booking row in the table first.",
                parent=self,
            )
            return
        
        selected_label = self.driver_menu.get()
        driver_id = self.driver_option_map.get(selected_label)
        
        # Fallback: parse (#ID) directly from the dropdown text if map keys ever differ
        if driver_id is None and "(#" in selected_label and selected_label.endswith(")"):
            try:
                driver_id = int(selected_label.split("(#")[-1].rstrip(")"))
            except ValueError:
                driver_id = None
                
        if driver_id is None: 
            messagebox.showwarning(
                "No Driver Selected",
                "Please select an active driver from the Assign Driver dropdown.",
                parent=self,
            )
            return
        
        ok, msg = self.admin_controller.assign_driver(
            booking_id=int(booking["booking_id"]),
            driver_id=driver_id,
        )
        if ok: 
            messagebox.showinfo("Dispatch Confirmed", msg, parent=self)
            self.refresh()
        else:
            messagebox.showerror("Dispatch Conflict / Error", msg, parent=self)
    
    def _view_selected_booking(self) -> None:
        """ Opens the BookingConfirmationPopup for any selected Customer or Administrator booking."""
        booking = self.bookings_table.get_selected_row()
        if not booking:
            messagebox.showwarning(
                "No Selection",
                "Please select a booking row in the table first.",
                parent=self,
            )
            return
        booking_id = int(booking["booking_id"])
        details = self.admin_controller.get_booking_confirmation_details(booking_id)
        if details:
            BookingConfirmationPopup(self, details)
        else:
            messagebox.showerror(
                "Not Found",
                f"Could not load details for Booking #{booking_id}.",
                parent=self,
            )
        
    def _assign_selected_driver(self) -> None:
        """ Verify schedule conflicts and dispatch selected driver to booking."""
        booking = self.bookings_table.get_selected_row()
        if not booking:
            messagebox.showwarning("No Selection", "Please select a booking from the table.",
            parent=self)
            return
        
        selected_label = self.driver_menu.get()
        driver_id = self.driver_option_map.get(selected_label)
        
        # Fallback: Parse (#ID) directly from label text if dropdown refreshed
        if (
            driver_id is None 
            and "(#" in selected_label
            and selected_label.endswith(")")
        ):
            try:
                driver_id = int(selected_label.split("(#")[-1].rstrip(")"))
            except ValueError:
                driver_id = None
        
        if driver_id is None:
            messagebox.showwarning("No Driver", "Please select an active driver.", parent=self)
            return
        
        booking_id = int(booking["booking_id"])
        ok, msg = self.admin_controller.assign_driver(booking_id=int(booking["booking_id"]), driver_id=driver_id,)
        if ok:
            self.refresh()
            details = self.admin_controller.get_booking_confirmation_details(booking_id)
            if details:
                BookingConfirmationPopup(self, details)
            else:
                messagebox.showinfo("Dispatch Confirmed", msg, parent=self)
        else:
            messagebox.showerror("Schedule Conflict or Dispatch Error", msg, parent=self)
    
    def _open_create_booking_modal(self) -> None:
        """ Modal allowing the Administrator to create a phone/Walk-in booking on behalf of a customer. """
        modal = ctk.CTkToplevel(self)
        modal.title("Create a New Booking")
        modal.geometry("500x600")
        modal.resizable(False, False)
        modal.configure(fg_color=_BG_CANVAS)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()
        
        
        modal.rowconfigure(0, weight=1)
        modal.rowconfigure(1, weight=0)
        modal.columnconfigure(0, weight=1)
        
        # Scrollable form area so all fields remain reachable on any screen height
        card = ctk.CTkScrollableFrame(
            modal, fg_color=_BG_SURFACE, border_color=_SPECULAR_RIM, border_width=1,
            corner_radius=14,
        )
        card.grid(row=0, column=0, sticky="nsew", padx=16, pady=(16, 8))
        card.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            card,
            text="Create Booking Record",
            font=ctk.CTkFont(family="Segoe UI", size=17, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid( row=0, column=0, sticky="w", padx=22, pady=(12, 10))
        
        
        tomorrow_str = (datetime.now() + timedelta(days=1)).strftime(config.DATE_FORMAT)
        fields= [
            ("CUSTOMER ID", "customer_id", "e.g. 1", ""),
            ("PICKUP LOCATION ID", "pickup_id", "e.g. 1", ""),
            ("DROP-OFF LOCATION ID", "dropoff_id", "e.g. 2", ""),
            ("TRIP DATE (YYYY-MM-DD)", "trip_date", "YYYY-MM-DD", tomorrow_str),
            ("START TIME (24H HH:MM)", "start_time","HH:MM", "14:30"),
            ("END TIME (24H HH:MM)", "end_time", "HH:MM", "15:15"),
        ]
        
        entries: dict[str, ctk.CTkEntry] = {}
        row_idx = 1
        for label_txt, key, ph, default_val in fields:
            ctk.CTkLabel(
                card,
                text=label_txt,
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                text_color=_TEXT_MUTED,
            ).grid(row=row_idx, column=0, sticky="w", padx=22, pady=(4, 2))
            row_idx += 1

            ent = ctk.CTkEntry(
                card,
                placeholder_text=ph,
                fg_color=_BG_CANVAS,
                border_color=_BORDER_COLOR,
                height=34,
            )
            if default_val:
                ent.insert(0, default_val)
            ent.grid(row=row_idx, column=0, sticky="ew", padx=22, pady=(0, 4))
            entries[key] = ent
            row_idx += 1

         # Payment Method selector aligned with config.PAYMENT_METHODS
        ctk.CTkLabel(
             card,
             text="PAYMENT METHOD",
             font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
             text_color=_TEXT_MUTED,
         ).grid(row=row_idx, column=0, sticky="w", padx=22, pady=(4, 2))
        row_idx += 1
        
        payment_menu = ctk.CTkOptionMenu(
            card,
            values=list(config.PAYMENT_METHODS),
            fg_color=_BG_CANVAS,
            button_color=_ORANGE_ACCENT,
            button_hover_color=_ORANGE_HOVER,
            height=34,
        )
        payment_menu.set(config.PAYMENT_METHODS[0])
        payment_menu.grid(row=row_idx, column=0, sticky="ew", padx=22, pady=(0, 12))
         
        def save_booking() -> None:
            """ Validate integer IDs and submit booking creation to controller."""
            try:
                customer_id = int(entries["customer_id"].get().strip())
                pickup_id = int(entries["pickup_id"].get().strip())
                dropoff_id = int(entries["dropoff_id"].get().strip())
            except (ValueError, TypeError):
                messagebox.showerror(
                    "Invalid Input",
                    "Customer and location IDs must be whole numbers.",
                    parent=modal,
                )
                return

            trip_date = entries["trip_date"].get().strip()
            start_time = entries["start_time"].get().strip()
            end_time = entries["end_time"].get().strip()
            payment_method = payment_menu.get()
            
            ok, msg = self.admin_controller.create_booking(
                customer_id=customer_id,
                pickup_location_id=pickup_id,
                dropoff_location_id=dropoff_id,
                trip_date=trip_date,
                start_time=start_time,
                end_time=end_time,
                payment_method=payment_method,
            )
            if ok:
                modal.destroy()
                self.refresh()
                # Extracts the new booking ID from "Booking #123 created for..."
                new_id = None
                if "#" in msg:
                    try:
                        new_id = int(msg.split("#")[1].split()[0])
                    except (IndexError, ValueError):
                        new_id = None
                details = (
                    self.admin_controller.get_booking_confirmation_details(new_id)
                    if new_id is not None
                    else None
                )
                if details:
                    BookingConfirmationPopup(self, details)
                else:
                    messagebox.showinfo("Booking Created", msg, parent=modal)             
            else:
                messagebox.showerror("Booking Error", msg, parent=modal)
                
        # Pinned bottom Saving Booking button (always visible without scrolling)
        footer = ctk.CTkFrame(modal, fg_color="transparent")
        footer.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))
        footer.columnconfigure(0, weight=1)
            
        ctk.CTkButton(
            footer,
            text="Save Booking",
            command=save_booking,
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            height=40,
        ).grid(row=0, column=0, sticky="ew")
    
    def _open_edit_status_modal(self) -> None:
        """ Open modal to manually advance or revert a booking's status"""
        booking = self.bookings_table.get_selected_row()
        if not booking:
            messagebox.showwarning("No Selection", "Please select a booking to update.", parent=self)
            return
        
        modal = ctk.CTkToplevel(self)
        modal.title(f"Edit Booking #{booking['booking_id']}")
        modal.geometry("360x230")
        modal.resizable(False, False)
        modal.configure(fg_color=_BG_CANVAS)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()
        
        card = ctk.CTkFrame(
            modal, fg_color=_BG_SURFACE, border_color=_SPECULAR_RIM, border_width=1, 
            corner_radius=14,
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)
        
        ctk.CTkLabel(
            card,
            text= f"Update Booking #{booking['booking_id']} Status",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).pack(pady=(18,2))
        
        status_menu = ctk.CTkOptionMenu(
            card,
            values=list(config.BOOKING_STATUSES),
            width=220,
            fg_color=_BG_CANVAS,
            button_color=_BLUE_PRIMARY,
        )
        status_menu.set(booking["status"])
        status_menu.pack(pady=8)

        def apply_update() -> None:
            """ Submit selected status transition to AdminController."""
            new_status = status_menu.get()
            ok, msg = self.admin_controller.update_booking_status(booking["booking_id"], new_status)
            if ok:
                messagebox.showinfo("Status Updated", msg, parent=modal)
                modal.destroy()
                self.refresh()
            else:
                messagebox.showerror("Status Update Error", msg, parent=modal)

        ctk.CTkButton(
            card,
            text="Save Status",
            command=apply_update,
            fg_color=_BLUE_PRIMARY,
            hover_color=_BLUE_HOVER,
            width=220,
            height=36,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(pady=(14, 10))
    
    def _cancel_selected_booking(self) -> None:
        """ Confirm and cancel the selected active booking as the Administrator"""
        booking = self.bookings_table.get_selected_row()
        if not booking:
            messagebox.showwarning("No Selection", "Select a booking to cancel.", parent=self)
            return
        
        if not messagebox.askyesno(
            "Confirm Cancellation",
            f"Cancel Booking #{booking['booking_id']} for {booking['customer_name']}?", parent=self
        ):
            return
        
        # Pass explicit reason string required by AdminController.cancel_booking()
        ok, msg = self.admin_controller.cancel_booking(booking["booking_id"], "Cancelled by an Administrator")
        if ok: 
            messagebox.showinfo("Cancelled", msg, parent=self)
            self.refresh()
        else:
            messagebox.showerror("Error", msg, parent=self)
#===================================================================================================================================
# 3C. UsersFleetTab(Multi-Role User & Fleet Management)
#===================================================================================================================================
class UsersFleetTab(ctk.CTkFrame):
    """ Provides multi-role user registration and account status toggling."""
    
    def __init__(
        self,
        parent: tk.Misc,
        admin_controller: AdminController,
        auth_controller: AuthController,
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.admin_controller = admin_controller
        self.auth_controller = auth_controller
        
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            header,
            text="Multi-role Users & Fleet Management",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w")
        
        btn_bar = ctk.CTkFrame(header, fg_color="transparent")
        btn_bar.grid(row=0, column=1, sticky="e")
        
        
        ctk.CTkButton(
            btn_bar,
            text=" + Register New User",
            command=self._open_register_user_modal,
            width=165,
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="left", padx=(0, 8))
        
        ctk.CTkButton(
            btn_bar,
            text="Toggle Active / Suspended",
            command=self._toggle_user_status,
            fg_color=_BLUE_PRIMARY,
            hover_color=_BLUE_HOVER,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="left")
        
        cols = [
            ("user_id", "User ID", 75),
            ("full_name", "Full Name", 180),
            ("email", "Email Address", 210),
            ("role", "System Role", 120),
            ("phone", "Phone No.", 130),
            ("is_active", "Account Status", 115),
        ]
        self.users_table = StyledTreeview(self, cols)
        self.users_table.grid(row=1, column=0, sticky="nsew")
    
    def _open_register_user_modal(self) -> None:
        """ Open modal for the Administrator to create a new Customer, Driver, or Administrator."""
        modal = ctk.CTkToplevel(self)
        modal.title("Register New System User")
        modal.geometry("500x600")
        modal.configure(fg_color=_BG_CANVAS)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()
        modal.resizable(True, True)
        
        modal.rowconfigure(0, weight=1)
        modal.rowconfigure(1, weight=0)
        modal.columnconfigure(0, weight=1)
        
        card = ctk.CTkScrollableFrame(
            modal,
            fg_color=_BG_SURFACE,
            border_color=_SPECULAR_RIM,
            border_width=1,
            corner_radius=14,
        )
        card.grid(row=0, column=0, sticky="nsew", padx=18, pady=(18, 10))
        card.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            card,
            text="Register User Account",
            font= ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).pack(pady=(12, 10))
    
        def _field(label: str, placeholder: str = "", show: str = "") -> ctk.CTkEntry:
            """ Create a labeled input entru inside the scrollable card."""
            ctk.CTkLabel(
                card,
                text=label,
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                text_color=_TEXT_MUTED,
            ).pack(anchor="w", padx=20, pady=(6, 2))
            
            entry = ctk.CTkEntry(
                card,
                placeholder_text=placeholder,
                show=show,
                fg_color=_BG_CANVAS,
                border_color=_BORDER_COLOR,
                height=36,
            )
            entry.pack(fill="x", padx=20, pady=(0, 4))
            return entry
        
        # System Role Selector
        ctk.CTkLabel(
            card,
            text="SYSTEM ROLE",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).pack(anchor="w", padx=20, pady=(6, 2))
        
        role_menu = ctk.CTkOptionMenu(
            card,
            values=list(config.USER_ROLES),
            fg_color=_BG_CANVAS,
            button_color=_BLUE_PRIMARY,
            button_hover_color=_BLUE_HOVER,
            height=36,
        )
        role_menu.set("Driver")
        role_menu.pack(fill="x", padx=20, pady=(0, 6))
        
        # Common Personal Fields
        name_entry = _field("FULL NAME", "e.g. Matthew Chung")
        email_entry = _field("EMAIL ADDRESS", "e.g. matthew.driver@tbs.tt")
        pass_entry = _field("TEMPORARY PASSWORD (MIN 6 CHARS)", "Enter Password", show="*")
        phone_entry = _field("PHONE NUMBER", "e.g. 868-712-4500")
        addr_entry = _field("RESIDENTIAL ADDRESS", "e.g. San Fernando, South-West Trinidad")
        
        # Dynamic Role-Specific Frame
        extra_frame = ctk.CTkFrame(card, fg_color="transparent")
        extra_frame.pack(fill="x", pady=(4, 12))
        
        # Dynamic role-specific widgets packed/unpacked based on selected role
        nat_id_lbl = ctk.CTkLabel(
            extra_frame,
            text="NATIONAL ID / DP NUMBER (CUSTOMERS)",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_ORANGE_ACCENT,
        )
        nat_id_entry = ctk.CTkEntry(
            extra_frame,
            placeholder_text="e.g. 19950814002",
            fg_color=_BG_CANVAS,
            border_color=_BORDER_COLOR,
            height=36,
        )
        
        plate_lbl = ctk.CTkLabel(
            extra_frame,
            text="TAXI LICENSE PLATE",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_ORANGE_ACCENT,
        )
        plate_entry = ctk.CTkEntry(
            extra_frame,
            placeholder_text="e.g. HCD 4821",
            fg_color=_BG_CANVAS,
            border_color=_BORDER_COLOR,
            height=36,
        )
        
        model_lbl = ctk.CTkLabel(
            extra_frame,
            text="VEHICLE MODEL & COLOR",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_ORANGE_ACCENT,
        )
        model_entry = ctk.CTkEntry(
            extra_frame,
            placeholder_text="e.g. White Nissan Tida",
            fg_color=_BG_CANVAS,
            border_color=_BORDER_COLOR,
            height=36,
        )
        
        lic_lbl = ctk.CTkLabel(
            extra_frame,
            text="TAXI DRIVER PERMIT / LICENSE NUMBER",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_ORANGE_ACCENT,
        )
        lic_entry = ctk.CTkEntry(
            extra_frame,
            placeholder_text="e.g. 937154B",
            fg_color=_BG_CANVAS,
            border_color=_BORDER_COLOR,
            height=36,
        )
    
        def _update_role_fields(selected_role: str) -> None:
            """ Swap role-specific profile inputs dynamically on dropdown change"""
            for widget in extra_frame.winfo_children():
                widget.pack_forget()
                
            if selected_role == "Customer":
                nat_id_lbl.pack(anchor="w", padx=20, pady=(4, 2))
                nat_id_entry.pack(fill="x", padx=20, pady=(0, 4))
            elif selected_role == "Driver":
                plate_lbl.pack(anchor="w", padx=20, pady=(4, 2))
                plate_entry.pack(fill="x", padx=20, pady=(0, 4))
                model_lbl.pack(anchor="w", padx=20, pady=(4, 2))
                model_entry.pack(fill="x", padx=20, pady=(0, 4))
                lic_lbl.pack(anchor="w", padx=20, pady=(4, 2))
                lic_entry.pack(fill="x", padx=20, pady=(0, 4))

        role_menu.configure(command=_update_role_fields)
        _update_role_fields(role_menu.get())
        
        # Pinned Bottom Action Bar
        footer = ctk.CTkFrame(modal, fg_color="transparent")
        footer.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 16))
        footer.columnconfigure(0, weight=1)
        footer.columnconfigure(1, weight=1)
    
        def _submit() -> None:
            """ Delegate multi-role account creation to AuthController."""
            role = role_menu.get()
            full_name = name_entry.get().strip()
            email = email_entry.get().strip()
            password = pass_entry.get().strip()
            phone = phone_entry.get().strip()
            address = addr_entry.get().strip()
            
            if role == "Customer":
                ok, msg = self.auth_controller.register_customer(
                    full_name=full_name,
                    email=email,
                    password=password,
                    phone=phone, 
                    address=address,
                    national_id=nat_id_entry.get().strip(),
                )
            elif role == "Driver":
                ok, msg = self.auth_controller.register_user_by_admin(
                    full_name=full_name,
                    email=email, 
                    password=password,
                    phone=phone,
                    address=address,
                    license_plate=plate_entry.get().strip(),
                    vehicle_model=model_entry.get().strip(),
                    license_number=lic_entry.get().strip(),
                )
            else:
                ok, msg =self.auth_controller.register_user_by_admin(
                    full_name=full_name,
                    email=email, 
                    password=password,
                    phone=phone,
                    address=address,
                )
                
            if ok:
                messagebox.showinfo("User Registered", msg, parent=modal)
                modal.destroy()
                self.refresh()
            else: 
                messagebox.showerror("Registration Error", msg, parent=modal)
        
        ctk.CTkButton(
            footer,
            text="Cancel",
            fg_color=_BG_ELEVATED,
            hover_color="#24324D",
            border_color=_BORDER_COLOR,
            border_width=1,
            height=40,
            command=modal.destroy,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        
        ctk.CTkButton(
            footer,
            text="Create User Account",
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            height=40,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=_submit,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def refresh(self) -> None:
        """ Reload all registered user accounts into the table."""
        users = self.admin_controller.get_all_users() if hasattr(self.admin_controller, "get_all_users") else []
        self.users_table.load_rows(
            users,
            lambda u: (
                u["user_id"],
                u["full_name"],
                u["email"],
                u["role"],
                u.get("phone", "-"),
                "Active" if u.get("is_active") else "Suspended",
            ),
        )

    def _toggle_user_status(self) -> None:
        """ Activate or suspend the selected user account via AdminController."""
        user = self.users_table.get_selected_row()
        if not user:
            messagebox.showwarning("No Selection", "Please select a user account first.", parent=self)
            return
        
       
        new_active_state = not bool(user.get("is_active"))
        ok, msg = self.admin_controller.set_user_active_status(
            target_user_id=int(user["user_id"]),
            is_active=new_active_state,
        )
        if ok:
            messagebox.showinfo("Account Status Updated", msg, parent=self)
            self.refresh()
        else:
            messagebox.showerror("Status Update Error", msg, parent=self)
            
#===================================================================================================================================
# 3D. Locations Tab (Location & Tariff Zone Management)
#===================================================================================================================================
class LocationsTab(ctk.CTkFrame):
    """ Displays Trinidad and Tobago hub locations and their tariff zones."""
    
    def __init__(self, parent: tk.Misc, admin_controller: AdminController) -> None:
        super().__init__(parent, fg_color="transparent")
        self.admin_controller = admin_controller
        
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        
        # Top header bar with title on the left and Add/Delete buttons on the right
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            self,
            text="Pickup / Drop-off Locations & Tariff Zones",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=_TEXT_PRIMARY,            
        ).grid(row=0, column=0, sticky="w", pady=(0, 12))
        
        btn_bar = ctk.CTkFrame(header, fg_color="transparent")
        btn_bar.grid(row=0, column=1, sticky="e")
        
        ctk.CTkButton(
            btn_bar,
            text="+ Add Location",
            command=self._open_add_location_modal,
            width=145,
            height=36,
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), 
        ).pack(side="left", padx=(0, 8))
        
        ctk.CTkButton(
            btn_bar,
            text="Delete Location",
            command=self._delete_selected_location,
            width=145,
            height=36,
            fg_color=_DANGER_RED,
            hover="#DC2626",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="left", padx=(0, 8))
        
        ctk.CTkButton(
            btn_bar,
            text="Refresh",
            command=self.refresh,
            width=90,
            height=36,
            fg_color=_BG_ELEVATED,
            hover_color="#24324D",
            border_color=_BORDER_COLOR,
            border_width=1,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="left")
        
        # Columns aligned with the 'locations' table schema in models/location.py
        cols = [
            ("location_id", "Zone ID", 80),
            ("name", "Location Name", 240),
            ("city_town", "City / Town", 150),
            ("street", "Street Address", 200),
            ("area_code", "Area Code", 95),
            ("zone", "Region/Zone", 95,),
            ("is_active", "Status", 95),
        ]
        self.locations_table = StyledTreeview(self, cols)
        self.locations_table.grid(row=1, column=0, sticky="nsew")
    
    def refresh(self) -> None:
        """Reload all configured locations and tariff zones into the table."""
        locations =(
            self.admin_controller.get_all_locations()
            if hasattr(self.admin_controller, "get_all_locations")
            else []
        )
        self.locations_table.load_rows(
            locations,
            lambda loc:(
                loc.get("location_id", ""),
                loc.get("name", ""),
                loc.get("street", ""),
                loc.get("city_town", ""),
                loc.get("area_code", ""),
                loc.get("zone", ""),
                "Active" if loc.get("is_active") == 1 else "Inactive",
            ),
        )
    
    def _open_add_location_modal(self) -> None:
        """ Open modal dialog to add a new Trinidad and Tobago location hub and tarrif zone."""
        modal = ctk.CTkToplevel(self)
        modal.title("Add Pickup / Drop-off Location")
        modal.geometry("460x510")
        modal.resizable(False, False)
        modal.configure(fg_color=_BG_CANVAS)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()
        
        modal.rowconfigure(0, weight=1)
        modal.rowconfigure(1, weight=0)
        modal.columnconfigure(0, weight=1)
        
        card = ctk.CTkFrame(
            modal,
            fg_color=_BG_SURFACE,
            border_color=_SPECULAR_RIM,
            border_width=1,
            corner_radius=14,
        )
        card.grid(row=0, column=0, sticky="nsew", padx=18, pady=(18, 10))
        
        ctk.CTkLabel(
            card,
            text="Add New Hub Location",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(16, 10))
        
        fields = [
            ("LOCATION NAME", "name", "e.g. Couva Market Hub"),
            ("CITY / TOWN", "city_town", "e.g. Couva"),
            ("STREET ADDRESS", "street", "e.g. Southern Main Road"),
            ("AREA_CODE", "area_code", "e.g. COV-01"),
            ("TARRIF ZONE (1-7)", "zone", "e.g. 4"),
        ]
        
        entries: dict[str, ctk.CTkEntry] = {}
        row_idx = 1
        for label_txt, key, placeholder in fields:
            ctk.CTkLabel(
                card,
                text=label_txt,
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                text_color=_TEXT_MUTED,
            ).grid(row=row_idx, column=0, sticky="w", padx=20, pady=(6, 2))
            row_idx += 1
            
            entry = ctk.CTkEntry(
                card,
                placeholder_text=placeholder,
                fg_color=_BG_CANVAS,
                border_color=_BORDER_COLOR,
                height=36,
                corner_radius=9,
            )
            entry.grid(row=row_idx, column=0, sticky="ew", padx=20, pady=(0, 4))
            entries[key] = entry
            row_idx += 1
            
        entries["name"].focus_set()
        
        def save_location() -> None:
            ok, msg = self.admin_controller.create_location(
                name=entries["name"].get(),
                city_town=entries["city_town"].get(),
                street=entries["street"].get(),
                area_code=entries["area_code"].get(),
                zone_str=entries["zone"].get(),
            )
            if ok:
                messagebox.showinfo("Location Added", msg, parent=modal)
                modal.destroy()
                self.refresh()
            else:
                messagebox.showerror("Validation / Save Error", msg, parent=modal)
        
        # Pinned bottom action buttons
        footer = ctk.CTkFrame(modal, fg_color="transparent")
        footer.grid(row=1, column=0, sticky="ew", padx=18, pady=(0,16))
        footer.columnconfigure(0, weight=1)
        footer.columnconfigure(1, weight=1)
        
        ctk.CTkButton(
            footer,
            text="Cancel",
            command=modal.destroy,
            fg_color=_BG_ELEVATED,
            hover_color="#24324D",
            border_color=_BORDER_COLOR,
            border_width=1,
            height=40,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        
        ctk.CTkButton(
            footer,
            text="Save Location",
            command=save_location,
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            height=40,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))
    
    def _delete_selected_location(self) -> None:
        """ Confirm and delete (or deactivate if in use) the selected location."""
        loc = self.locations_table.get_selected_row()
        if not loc:
            messagebox.showwarning(
                "No Selection",
                "Please select a location row from the table first.",
                parent=self,
            )
            return
        if not messagebox.askyesno(
            "Confirm Delete Location",
            f"Delete location '{loc['name']}' (Zone{loc['zone']})?\n\n"
            "Note: Locations linked to existing bookings will be marked Inactive"
            " to preserve trip history.",
            parent=self,
        ):
            return
        
        ok, msg = self.admin_controller.delete_location(
            int(loc["location_id"])
        )
        if not ok:
            messagebox.showinfo("Location Updated", msg, parent=self)
            self.refresh()
        else:
            messagebox.showerror("Delete Error", msg, parent=self)
           
#===================================================================================================================================
# 3F. ReportsTab (Monthly Analytics, CSV Export & Audit Trail)
#===================================================================================================================================
class ReportsTab(ctk.CTkFrame):
    """ Displays chronological audit logs and exports monthly CSV reports"""
    
    def __init__(self, parent:tk.Misc, admin_controller: AdminController) -> None:
        super().__init__(parent, fg_color="transparent")
        self.admin_controller = admin_controller
        
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            header,
            text="Monthly Analytics, CSV Export & Audit Trail",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w")
        
        # Export toolbar allowing section of any YYYY-MM reporting period
        export_box = ctk.CTkFrame(header, fg_color="transparent")
        export_box.grid(row=0, column=1, sticky="e")
        
        ctk.CTkLabel(
            export_box,
            text="Report:",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=_TEXT_MUTED,
        ).pack(side="left", padx=(0, 6))
        
        self.report_type_menu = ctk.CTkOptionMenu(
            export_box,
            values=["Monthly Bookings", "Monthly Revenue", "System Audit Trail"],
            width=165,
            height=34,
            fg_color=_BG_ELEVATED,
            button_color=_BLUE_PRIMARY,
            button_hover_color=_BLUE_HOVER,
            text_color=_TEXT_PRIMARY,
            font=ctk.CTkFont(family="Segoe UI", size=12),
        )
        self.report_type_menu.set("Monthly Bookings")
        self.report_type_menu.pack(side="left", padx=(0, 10))
        
        ctk.CTkLabel(
            export_box,
            text="Period(YYYY-MM):",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=_TEXT_MUTED,
        ).pack(side="left", padx=(0, 6))
        
        self.month_entry = ctk.CTkEntry(
            export_box,
            width=95,
            height=34,
            fg_color=_BG_ELEVATED,
            border_color=_BORDER_COLOR,
            text_color=_TEXT_PRIMARY,
        )
        self.month_entry.insert(0, datetime.now().strftime("%Y-%m"))
        self.month_entry.pack(side="left", padx=(0, 8))
        
        ctk.CTkButton(
            export_box,
            text="Export to CSV",
            command=self._export_csv,
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(side="left")
        
        cols = [
            ("timestamp", "Timestamp", 170),
            ("actor", "User/Role", 190),
            ("action", "Action", 190),
            ("details", "Audit Trail Details", 360),
        ]
        self.audit_table = StyledTreeview(self, cols)
        self.audit_table.grid(row=1, column=0, sticky="nsew")
        
    def refresh(self) -> None:
        """ Fetches the 100 most recent audit log records from ReportModel."""
        logs = self.admin_controller.get_recent_audit_logs(limit=100)
        # Keys match ReportModel.get_recent_audit_logs(): actor_name, actor_role, action_type
        self.audit_table.load_rows(
            logs,
            lambda item:(
                item.get("timestamp", ""),
                f"{item.get('actor_name', 'System')} ({item.get('actor_role', '')})",
                item.get("action_type", ""),
                item.get("details", "",)
                ),
            )  
    
    def _export_csv(self) -> None:
        """ Prompts for save location and exports the selected YYYY-MM report."""
        report_type = self.report_type_menu.get()
        ym = self.month_entry.get().strip() or datetime.now().strftime("%Y-%m")
        
        slug_map = {
            "Monthly Bookings": "tbs_bookings",
            "Monthly Revenue": "tbs_revenue",
            "System Audit Trail": "tbs_audit",
        }
        prefix = slug_map.get(report_type, "tbs_report")
        
        filepath = filedialog.asksaveasfilename(
            parent=self,
            initialdir=config.EXPORTS_DIR,
            defaultextension=".csv",
            initialfile=f"{prefix}_{ym}.csv",
            filetypes=[("CSV File", "*.csv")],
            title=f"Export {report_type} Report",
        )
        if not filepath:
            return
      
        ok, msg = self.admin_controller.export_report_csv(report_type, ym, filepath)
        if ok:
            self.refresh()
            messagebox.showinfo("Export Complete", msg, parent=self)
        else:
            messagebox.showerror("Export Failed", msg, parent=self)

#===================================================================================================================================
# 2. MAIN DASHBOARD SHELL(AdminDashboard)
#===================================================================================================================================
class AdminDashboard(ctk.CTkFrame):
    """ 
    Administrator Control Center combining a persistent Left Navigation Sidebar
    with a synchronized CustomTkinter CTkTabview.
    """
    def __init__(self, root:tk.Misc, conn:sqlite3.Connection, auth_controller: AuthController, session: SessionManager, on_logout: Callable[[], None] | None = None,) -> None:
        super().__init__(root,fg_color=_BG_CANVAS, corner_radius=0)
        self.root = root
        self.conn = conn
        self.auth_controller = auth_controller
        self.session = session
        self.on_logout = on_logout
        self.admin_controller = AdminController(conn, session)
        
        user_model = UserModel(conn)
        self.user_profile = (
        user_model.get_by_id(session.user_id)
        if getattr(session, "user_id", None) is not None
        else None
        )
        
        # Mount frame across 100% of root window
        self.grid(row=0, column=0, sticky="nsew")
        self.rowconfigure(0, weight=1)              #Fixed-width Left Navigation Sidebar
        self.columnconfigure(1, weight=1)           #Expanding Main Workspace + CTkTabview
        
        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        self.tabs: dict[str, Any] = {}
        
        self._build_sidebar()
        self._build_main_tabview()
        self.select_section("Overview")

#===================================================================================================================================
# LEFT NAVIGATION SIDEBAR
#===================================================================================================================================
    def _build_sidebar(self) -> None:
        """ Build persistent left sidebar with section links and logout"""
        sidebar = ctk.CTkFrame(
            self,
            width=235,
            fg_color=_BG_SURFACE,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=0
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.columnconfigure(0, weight=1)
        
        # Push Log Out button cleanly to the bottom of the sidebar
        sidebar.rowconfigure(7, weight=1)
        
        #Brand Header
        ctk.CTkLabel(
            sidebar,
            text=" STREET WISE TAXI APP",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=_ORANGE_ACCENT,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(22, 2))
        
        admin_label = getattr(self.session, "full_name", None) or getattr(self.session, "email", "Administrator")
        ctk.CTkLabel(
            sidebar,
            text=f"Admin {admin_label}",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=_TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w", padx=20, pady=(0, 20))
        
        # Navigation Menu Buttons ( 1-to-1 mapped with CTkTabview tab keys)
        nav_items =[
            ("Overview", "🏠 Overview"),
            ("Dispatch", "🚕 Dispatch"),
            ("Users & Fleet", " 🧑🏽 Users & Fleet"),
            ("Tariff Zones", "🗺️Tariff Zones"),
            ("Reports", " 📑 Reports and Audit"),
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
                command=lambda k=tab_key:self.select_section(k),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=14, pady=4)
            self.nav_buttons[tab_key] = btn

        # Bottom Log out Button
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
        ).grid(row=8, column=0, sticky="ew", padx=14, pady=20)
       
    #--------------------------------------------------------------------------------
    # Main Workspace Tabview
    #--------------------------------------------------------------------------------
    def _build_main_tabview(self) -> None:
        """ Build CTkTabview workspace and mount all five operational tabs."""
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
        
        for name in ["Overview", "Dispatch", "Users & Fleet", "Tariff Zones", "Reports"]:
            tab_frame=self.tabview.add(name)
            tab_frame.rowconfigure(0, weight=1)
            tab_frame.columnconfigure(0, weight=1)
            
        self.tabs["Overview"] = OverviewTab(
            self.tabview.tab("Overview"),
            self.admin_controller,
            on_open_dispatch=lambda: self.select_section("Dispatch"),   
        )
        self.tabs["Overview"].grid(row=0,column=0, sticky="nsew", padx=6, pady=8)
            
        self.tabs["Dispatch"] = DispatchTab(
            self.tabview.tab("Dispatch"),
            self.admin_controller,
        )
        self.tabs["Dispatch"].grid(row=0, column=0, sticky="nsew", padx=6, pady=8)
         
         # Passes auth_controller so multi-role sign-up delegates to register_user_by_admin   
        self.tabs["Users & Fleet"] = UsersFleetTab(
            self.tabview.tab("Users & Fleet"),
            self.admin_controller,
            self.auth_controller,
        )
        self.tabs["Users & Fleet"].grid(row=0, column=0, sticky="nsew", padx=6, pady=8)
            
        self.tabs["Tariff Zones"]= LocationsTab(
            self.tabview.tab("Tariff Zones"),
            self.admin_controller,
        )
        self.tabs["Tariff Zones"].grid(row=0, column=0, sticky="nsew", padx=6, pady=8)
            
        self.tabs["Reports"] = ReportsTab(
            self.tabview.tab("Reports"),
            self.admin_controller,
        )
        self.tabs["Reports"].grid(row=0, column=0, sticky="nsew", padx=6, pady=8)
            
#===================================================================================================================================
# SIDEBAR <-> TABVIEW SYNCHRONIZATION & LOGOUT 
#===================================================================================================================================            
    def select_section(self, tab_key: str) -> None:
        """ Switch CTkTabview programmatically when a side button is clicked."""
        self.tabview.set(tab_key)
        self._highlight_nav_button(tab_key)
        self._refresh_tab(tab_key)
        
    def _on_tab_clicked(self) -> None:
        """ Sync sidebar highlight and refresh data when user clicks a CTkTabview tab."""
        active_tab = self.tabview.get()
        self._highlight_nav_button(active_tab)
        self._refresh_tab(active_tab)
    
    def _highlight_nav_button(self, active_key: str) -> None:
        for key, btn in self.nav_buttons.items():
            if key == active_key:
                btn.configure(fg_color=_BLUE_PRIMARY, text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=_TEXT_PRIMARY)
    
    def _refresh_tab(self, tab_key: str) -> None:
        """ Triggers live SQLite reload on the newly activated tab."""
        tab_widget = self.tabs.get(tab_key)
        if tab_widget is not None and hasattr(tab_widget, "refresh"):
            tab_widget.refresh()
    
    def _handle_logout(self) -> None:
        """ Clear SessionManager and return to LoginView cleanly."""
        self.auth_controller.logout()
        if self.on_logout is not None:
            self.on_logout()
        else:
            self.session.logout()
            self.destroy()
       
        LoginView(
            root=self.root,
            auth_controller=self.auth_controller,
            session=self.session,
        )

