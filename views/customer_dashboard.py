"""
File name: customer_dashboard.py
Project name: Taxi_Booking _System
Description: Responsive Customer Dashboard with Left Navigation Sidebar and 
synchronized CTkTabview, Live Zone Fare and Fleet Availability Estimator, Ride Booking
(with In-Car Bank POS Card payment support), Trip Monitoring, and Upcoming Ride Cancellation
"""

# Standard library: Compute default trip dates and durations for booking form
from datetime import datetime, timedelta

# Standard library: Type-annotate shared SQLite connection passed into view
import sqlite3

# Third -party UI library: Modern dark-mode frames, buttons, tabs amd inputs
import customtkinter as ctk

# Standard GUI Toolkit: Native Treeview tables, listbox popup, and alerts
import tkinter as tk
from tkinter import messagebox, ttk

# Standard library: Provide type annotations for callbacks and row dicts
from typing import Any, Callable

# Local configuration: Import currency symbol, formats, and payment methods
import config

# Local MVC Data-Access Model: Retrieve customer profile metadata for the header
from models.customer import CustomerModel

# Local MVC Controllers: Delegate auth and customer booking business rules
from controllers.auth_controller import AuthController
from controllers.customer_controller import CustomerController

# Local View: Return cleanly to the LoginView upon Customer logout 
from views.login_view import LoginView

# Local Utilities: Fare previewing, session state, and input validators
from utils.session import SessionManager
from utils.fare_calculator import FareCalculator
from utils.validators import Validators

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
# 1A. REUSABABLE U.I. HELPER : StyledTreeview
#===================================================================================================================================
class StyledTreeview(ctk.CTkFrame):
    """ Wraps ttk.Treeview (using 'Treeview' style from main.py) with scrollbars."""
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
        
        # Bind scrollbars bi-directionally so dragging or wheeling stays
        vsb = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        hsb = ctk.CTkScrollbar(self, orientation="horizontal", command=self.tree.xview)
        
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=(6, 0))
        vsb.grid(row=0, column=1, sticky="ns", padx=(2, 4), pady=(6, 0))
        hsb.grid(row=1, column=0, sticky="ew", padx=(6, 0), pady=(2, 4))
        
        # Encapsulation: Maps Treeview item IDs back to full raw dictionaries
        self._row_map: dict[str, dict[str, Any]] = {}
    
    def load_rows(
        self,
        rows: list[dict[str, Any]],
        formatter: Callable[[dict[str, Any]], tuple[Any, ...]],
    ) -> None:
        """ Clear existing table rows and insert newly formatted records."""
        self.tree.delete(*self.tree.get_children())
        self._row_map.clear()
        for row in rows:
            iid = self.tree.insert("", "end", values=formatter(row))
            self._row_map[iid] = row
    
    def get_selected_row(self) -> dict[str, Any] | None:
        """ Return the original raw dictionary for the currently selected row."""
        selection = self.tree.selection()
        if not selection:
            return None
        return self._row_map.get(selection[0])
    

#===================================================================================================================================
# 1B. REUSABABLE U.I. HELPER : SearchableLocationBox (Type-Ahead Dropdown Menu)
#===================================================================================================================================
class SearchableLocationBox(ctk.CTkFrame):
    """ Type-ahead entry that opens a live-filtered dropdown menu as the customer types."""
    def __init__(
        self,
        parent: tk.Misc,
        placeholder: str ="Type to search location...",
        on_select: Callable[[str], None] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.on_select = on_select
        self._choices: list[str] = []
        self._popup: tk.Toplevel | None = None
        self._listbox: tk.Listbox | None = None
        
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)
        
        self.entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            fg_color=_BG_CANVAS,
            border_color=_BORDER_COLOR,
            height=38,
            corner_radius=9,
            font=ctk.CTkFont(family="Segoe UI", size=12),
        )
        self.entry.grid(row=0, column=0, sticky="ew")
        
        self.drop_btn = ctk.CTkButton(
            self,
            text="▼",
            width=36,
            height=38,
            corner_radius=9,
            fg_color=_BLUE_PRIMARY,
            hover_color=_BLUE_HOVER,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            command=self._toggle_dropdown,
        )
        self.drop_btn.grid(row=0, column=1, padx=(6, 0))
        
        # Bind keyboard and focus for smooth mouse and keyboard navigation
        self.entry.bind("<KeyRelease>", self._on_key_release)
        self.entry.bind("<FocusIn>", lambda _: self._show_dropdown(self._filter_options()))
        self.entry.bind("<Down>", self._focus_listbox)
        self.entry.bind("<Escape>", lambda _: self._close_dropdown())
        self.entry.bind("<FocusOut>", self._on_focus_out)
    
    def set_options(self, options: list[str]) -> None:
        """ Populate available local hub labels for live substring filtering."""
        self._choices = list(options)
        self.options = list(options)
    
    def get(self) -> str:
        """ Returns trimmed text currently entered in the search box"""
        return self.entry.get().strip()
    
    def set(self, value: str) -> None:
        """ Programmatically set entry text and dismiss any open popup."""
        self.entry.delete(0, "end")
        self.entry.insert(0, value)
        self._close_dropdown()
    
    def _filter_options(self) -> list[str]:
        """ Return all hub choices matching the current substring (case-insensitive)"""
        query = self.entry.get().strip().lower()
        if not query:
            return self._choices
        return [opt for opt in self._choices if query in opt.lower()]
    
    def _on_key_release(self, event: tk.Event) -> None:
        """ Filtered popup list as user types and auto-preview on exact match."""
        if event.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        matches = self._filter_options()
        self._show_dropdown(matches)
        # If user typed an exact match, trigger auto-preview immediately
        typed = self.get()
        if typed in self._choices and self.on_select is not None:
            self.on_select(typed)
    
    def _toggle_dropdown(self) -> None:
        """ Open or close the full hub dropdown when the arrow button is clicked,"""
        if self._popup is not None and self._popup.winfo_exists():
            self._close_dropdown()
        else:
            self.entry.focus_set()
            self._show_dropdown(self._choices)
    
    def _show_dropdown(self, items: list[str]) -> None:
        """ Position and render a borderless floating Listbox below the entry."""
        if not items:
            self._close_dropdown()
            return
        
        self.update_idletasks()
        x = self.entry.winfo_rootx()
        y = self.entry.winfo_rooty() + self.entry.winfo_height() + 3
        width = self.entry.winfo_width() + self.drop_btn.winfo_width() + 6
        visible_rows = min(len(items), 6)
        
        if self._popup is None or not self._popup.winfo_exists():
            self._popup = tk.Toplevel(self)
            # Removes OS title bar so popups looks like an integrated dropdown
            self._popup.wm_overrideredirect(True)
            self._popup.configure(bg=_SPECULAR_RIM, padx=1, pady=1)
            
            self._listbox = tk.Listbox(
                self._popup, 
                bg=_BG_ELEVATED,
                fg=_TEXT_PRIMARY,
                selectbackground=_BLUE_PRIMARY,
                selectforeground="#FFFFFF",
                activestyle="none",
                borderwidth=0,
                highlightthickness=0,
                font=("Segoe UI", 11),
                exportselection=False,
            )
            self._listbox.pack(fill="both", expand=True)
            self._listbox.bind("<ButtonRelease-1>", self._on_listbox_click)
            self._listbox.bind("<Return>", self._on_listbox_click)
            self._listbox.bind("<Escape>", lambda _: self._close_dropdown())
            
        assert self._listbox is not None
        self._listbox.delete(0, "end")
        for item in items:
            self._listbox.insert("end", f"  {item}")
        
        self._listbox.configure(height=visible_rows)
        self._popup.geometry(f"{width}x{visible_rows * 28 + 4}+{x}+{y}")
        self._popup.lift()
        
    def _focus_listbox(self, _event: tk.Event) -> str:
        """ Transfer keyboard focus to the first item when the Down arrow is pressed."""
        if self._popup is None or not self._popup.winfo_exists():
            self._show_dropdown(self._filter_options())
        if self._listbox is not None and self._listbox.size() > 0:
            self._listbox.focus_set()
            self._listbox.selection_clear(0, "end")
            self._listbox.selection_set(0)
        return "break"
    
    def _on_listbox_click(self, _event: tk.Event) -> None:
        """ Apply selected dropdown item to entry and notify parent callback."""
        if self._listbox is None:
            return
        sel = self._listbox.curselection()
        if not sel:
            return
        chosen = self._listbox.get(sel[0]).strip()
        self.set(chosen)
        if self.on_select is not None:
            self.on_select(chosen)
    
    def _on_focus_out(self, _event: tk.Event) -> None:
        """ Delay blur check slightly so clicks inside the popup register first."""
        self.after(160, self._check_close_on_blur)
    
    def _check_close_on_blur(self) -> None:
        """ Dismiss popup if focus moved outside both entry and listbox."""
        if self._popup is None or not self._popup.winfo_exists():
            return
        focused = self.focus_get()
        if focused is not self.entry and focused is not self._listbox:
            self._close_dropdown()
    
    def _close_dropdown(self) -> None:
        """ Destroy floating popup Toplevel cleanly and reset references."""
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.destroy()
        self._popup = None
        self._listbox = None
        
        
#===================================================================================================================================
# 2A. BookTaxiTab (Zone Fare Estimate, Fleet Availability Slot Check and Taxi Ride Booking)
#===================================================================================================================================
class BookTaxiTab(ctk.CTkFrame):
    """ Allows customers to select active zones, preview zone fare/availability, and book a taxi"""
    
    #Maps user-friendly UI labels to exact SQLite schema CHECK values ('Cash', 'Debit Card', 'Credit Card')
    _PAYMENT_OPTIONS: dict[str, str] = {
        "Cash" : "Cash",
        "Debit Card(In-Taxi Local Bank POS - LINX/Debit)" : "Debit Card",
        "Credit Card(In-Taxi Local Bank POS - Visa/MC)" : "Credit Card",
    }
    
    # Human-readable Trinidad and Tobago tariff zone descriptions
    _ZONE_TITLES: dict[int, str] ={
        1: "Zone 1 - Port of Spain & West",
        2: "Zone 2 - East-West Corridor (Morvant / San Juan to Tunapuna)",
        3: "Zone 3 - Piarco Airport, Arima & North-East",
        4: "Zone 4 - Central Trinidad (Chaguanas, Freeport & Couva)",
        5: "Zone 5 - San Fernando & South-West Peninsula",
        6: "Zone 6 - South-East",
        7: "Zone 7 - Tobago (Intra-Island Only)"
    }
    
    def __init__(
        self,
        parent: tk.Misc,
        customer_controller: CustomerController,
        on_booking_confirmed: Callable[[], None],
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.customer_controller = customer_controller
        self.on_booking_confirmed = on_booking_confirmed
        
        # Lookup structures synchronizing type-ahead search and cascading menus
        self._locations: list[dict[str, Any]] = []
        self.location_map: dict[str, int] = {}
        self._id_to_loc: dict[int, dict[str, Any]] = {}
        self._id_to_search_label: dict[int, str] = {}
        
        # Cascading maps: zone_label -> {city_town -> {street_label -> location_id}}
        self._pickup_tree: dict[str, dict[str, dict[str, int]]] = {}
        self._dropoff_tree: dict[str, dict[str, dict[str, int]]] = {}
        
        
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        
        #Header
        ctk.CTkLabel(
            self,
            text="Book a Taxi Ride",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        
        #Left Glass Card: Trip Details Form and scrollable route
        form_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=_BG_SURFACE,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=14,
        )
        form_scroll.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        form_scroll.columnconfigure(0, weight=1, uniform="route_cols")
        form_scroll.columnconfigure(1, weight=1, uniform="route_cols")
        
        ctk.CTkLabel(
            form_scroll,
            text=" Trip Route & Schedule",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=_ORANGE_ACCENT,
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=22, pady=(12, 10))
        
        # Pickup Location: Quick type-ahead search and Zone/City/Street cascade
        ctk.CTkLabel(
            form_scroll,
            text="PICKUP LOCATION",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=1, column=0, columnspan=2, sticky="w", padx=18, pady=(4, 4))
        
        self.pickup_search = SearchableLocationBox(
            form_scroll,
            placeholder="Quick search pickup (e.g., Piarco, Port of Spain, South Quay...)",
            on_select=self._on_pickup_search_selected,
        )
        self.pickup_search.grid(row=2, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 8))
        
        ctk.CTkLabel(
            form_scroll,
            text="PICKUP ZONE",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=3, column=0, sticky="w", padx=(18, 6), pady=(0, 2))
        
        ctk.CTkLabel(
            form_scroll,
            text="PICKUP CITY / TOWN",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=3, column=1, sticky="w", padx=(6, 18), pady=(0, 2))
        
        
        self.pickup_zone_menu = ctk.CTkOptionMenu(
            form_scroll,
            values=["Select Zone"],
            command= self._on_pickup_zone_changed,
            fg_color=_BG_CANVAS,
            button_color=_BLUE_PRIMARY,
            button_hover_color=_BLUE_HOVER,
            height=34,
            corner_radius=9,
            font=ctk.CTkFont(family="Segoe UI", size=11),
        )
        self.pickup_zone_menu.grid(row=4, column=0, sticky="ew", padx=(18, 6), pady=(0, 8))
        
        self.pickup_city_menu = ctk.CTkOptionMenu(
            form_scroll,
            values=["Select City/Town"],
            command= self._on_pickup_city_changed,
            fg_color=_BG_CANVAS,
            button_color=_BLUE_PRIMARY,
            button_hover_color=_BLUE_HOVER,
            height=34,
            corner_radius=9,
            font=ctk.CTkFont(family="Segoe UI", size=11),
        )
        self.pickup_city_menu.grid(row=4, column=1, sticky="ew", padx=(6, 18), pady=(0,8))
        
        ctk.CTkLabel(
            form_scroll,
            text="PICKUP STREET",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=5, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 2))
        
        self.pickup_street_menu = ctk.CTkOptionMenu(
            form_scroll,
            values=["Select Street / Hub"],
            command= self._on_pickup_street_changed,
            dynamic_resizing=False,
            fg_color=_BG_CANVAS,
            button_color=_BLUE_PRIMARY,
            button_hover_color=_BLUE_HOVER,
            height=34,
            corner_radius=9,
            font=ctk.CTkFont(family="Segoe UI", size=11),
        )
        self.pickup_street_menu.grid(row=6, column=0, columnspan=2,  sticky="ew", padx=18, pady=(0, 14))
        
        # Drop-off Location: Quick type-ahead search and Zone/City/Street cascade
        ctk.CTkLabel(
            form_scroll,
            text="DROP-OFF LOCATION (TYPE TO SEARCH OR FILTER BY ZONE)",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=7, column=0, columnspan=2, sticky="w", padx=18, pady=(2, 4))
        
        self.dropoff_search = SearchableLocationBox(
           form_scroll,
           placeholder="Quick search drop-off (e.g., San Fernando, Crown Point)",
           on_select=self._on_dropoff_search_selected,
        )
        self.dropoff_search.grid(row=8, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 8))
        
        ctk.CTkLabel(
            form_scroll,
            text="DROP-OFF ZONE",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=9, column=0, sticky="w", padx=(18, 6), pady=(0, 2))
                
        ctk.CTkLabel(
            form_scroll,
            text="DROP-OFF CITY / TOWN",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=9, column=1, sticky="w", padx=(6, 18), pady=(0, 2))
        
        self.dropoff_zone_menu = ctk.CTkOptionMenu(
            form_scroll,
            values=["Select Zone"],
            command= self._on_dropoff_zone_changed,
            dynamic_resizing= False, 
            fg_color=_BG_CANVAS,
            button_color=_BLUE_PRIMARY,
            button_hover_color=_BLUE_HOVER,
            height=34,
            corner_radius=9,
            font=ctk.CTkFont(family="Segoe UI", size=11),
        )
        self.dropoff_zone_menu.grid(row=10, column=0, sticky="ew", padx=(18, 6), pady=(0, 8))
        
        self.dropoff_city_menu = ctk.CTkOptionMenu(
            form_scroll,
            values=["Select City/Town"],
            command=self._on_dropoff_city_changed,
            dynamic_resizing=False,
            fg_color=_BG_CANVAS,
            button_color=_BLUE_PRIMARY,
            button_hover_color=_BLUE_HOVER,
            height=34,
            corner_radius=9,
            font=ctk.CTkFont(family="Segoe UI", size=11),
        )
        self.dropoff_city_menu.grid(row=10, column=1, sticky="ew", padx=(6, 18), pady=(0, 8))

        ctk.CTkLabel(
            form_scroll,
            text="DROP-OFF STREET",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=11, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 2))
        
        self.dropoff_street_menu = ctk.CTkOptionMenu(
            form_scroll,
            values=["Select Street / Hub"],
            command= self._on_dropoff_street_changed,
            dynamic_resizing=False,
            fg_color=_BG_CANVAS,
            button_color=_BLUE_PRIMARY,
            button_hover_color=_BLUE_HOVER,
            height=34,
            corner_radius=9,
            font=ctk.CTkFont(family="Segoe UI", size=11),
        )
        self.dropoff_street_menu.grid(row=12, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 14))
        
        # Trip Date & Payment Method Row (Cash or In-Taxi Local Bank POS)
        ctk.CTkLabel(
            form_scroll,
            text="TRIP DATE (YYYY-MM-DD)",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=13, column=0, sticky="w", padx=(18, 6), pady=(2, 2))
        
        ctk.CTkLabel(
            form_scroll,
            text="PAYMENT METHOD",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=13, column=1, sticky="w", padx=(6, 18), pady=(2, 2))
        
        tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        self.date_entry = ctk.CTkEntry(
            form_scroll,
            placeholder_text="YYYY-MM-DD",
            fg_color=_BG_CANVAS,
            border_color=_BORDER_COLOR,
            height=36,
            corner_radius=9,
        )
        self.date_entry.insert(0, tomorrow_str)
        self.date_entry.grid(row=14, column=0, sticky="ew", padx=(18, 6), pady=(0, 10))
        # Re-check fleet availability automatically when date input loses focus
        self.date_entry.bind("<FocusOut>", lambda _: self._auto_preview_if_ready())
        
        payment_labels = list(self._PAYMENT_OPTIONS.keys())
        self.payment_menu= ctk.CTkOptionMenu(
            form_scroll,
            values=payment_labels,
            dynamic_resizing=False,
            fg_color=_BG_CANVAS,
            button_color=_ORANGE_ACCENT,
            button_hover_color=_ORANGE_HOVER,
            height=36,
            corner_radius=9,
            font=ctk.CTkFont(family="Segoe UI", size=11),
        )
        self.payment_menu.set(payment_labels[0])
        self.payment_menu.grid(row=14, column=1, sticky="ew", padx=(6, 18), pady=(0, 10))
        
        # Start time and estimated end time row (24-hour HH:MM format)
        ctk.CTkLabel(
            form_scroll,
            text="START TIME (24H HH:MM)",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=15, column=0, sticky="w", padx=(18, 6), pady=(2, 2))
        
        ctk.CTkLabel(
            form_scroll,
            text="ESTIMATED END TIME (HH:MM)",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).grid(row=15, column=1, sticky="w", padx=(6, 18), pady=(2, 2))
        
        self.start_time_entry = ctk.CTkEntry(
            form_scroll,
            placeholder_text="e.g. 09:30",
            fg_color=_BG_CANVAS,
            border_color=_BORDER_COLOR,
            height=36,
            corner_radius=9,
        )
        self.start_time_entry.insert(0, "09:30")
        self.start_time_entry.grid(row=16, column=0, sticky="ew", padx=(18, 6), pady=(0, 14))
        self.start_time_entry.bind("<FocusOut>", lambda _:self._auto_preview_if_ready())
        
        self.end_time_entry = ctk.CTkEntry(
            form_scroll,
            placeholder_text="e.g. 10:15",
            fg_color=_BG_CANVAS,
            border_color=_BORDER_COLOR,
            height=36,
            corner_radius=9,
        )
        self.end_time_entry.insert(0, "10:15")
        self.end_time_entry.grid(row=16, column=1, sticky="ew", padx=(6, 18), pady=(0, 14))
        self.end_time_entry.bind("<FocusOut>", lambda _:self._auto_preview_if_ready())
        
        # Primary action buttons: Preview tariff/slot vs. Confirm booking
        ctk.CTkButton(
            form_scroll,
            text="Check Fare & Fleet Availability",
            command=self._check_estimate,
            fg_color=_BLUE_PRIMARY,
            hover_color=_BLUE_HOVER,
            height=40,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        ).grid(row=17, column=0, sticky="ew", padx=(18, 6), pady=(4, 16))
        
        ctk.CTkButton(
            form_scroll,
            text="Confirm Taxi Booking",
            command=self._confirm_booking,
            fg_color=_ORANGE_ACCENT,
            hover_color=_ORANGE_HOVER,
            height=40,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        ).grid(row=17, column=1, sticky="ew", padx=(6, 18), pady=(4, 16))
        
        # Right Glass Card: Live fare and fleet availability preview summary
        preview_card = ctk.CTkFrame(
            self,
            fg_color=_BG_ELEVATED,
            border_color=_SPECULAR_RIM,
            border_width=1,
            corner_radius=14
        )
        preview_card.grid(row=1, column=1, sticky="nsew", padx=(12, 0))
        preview_card.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            preview_card,
            text="Fare & Slot Preview",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w", padx=22, pady=(20, 6))
        
        ctk.CTkLabel(
            preview_card,
            text=(
                "Filter by Zone -> City/Town -> Street or use the quick search bar"
                "to automatically preview tariff pricing and driver availability"
            ),
            wraplength=290,
            justify="left",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=_TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w", padx=22, pady=(0, 16))
        
        # Highlighted TT$ fare display box
        fare_box = ctk.CTkFrame(
            preview_card,
            fg_color=_BG_CANVAS,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=12,
        )
        fare_box.grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 14))
        
        ctk.CTkLabel(
            fare_box,
            text="ESTIMATED ZONE FARE",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=_TEXT_MUTED,
        ).pack(anchor="w", padx=18, pady=(14, 2))
        
        currency = getattr(config, "CURRENCY_SYMBOL", "TT$")
        self.fare_amount_lbl = ctk.CTkLabel(
            fare_box,
            text =f"{currency}0.00",
            font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
            text_color=_ORANGE_ACCENT,
        )
        self.fare_amount_lbl.pack(anchor="w", padx=18, pady=(0, 14))
        
        # Dynamic slot availability and error status badge
        self.status_badge = ctk.CTkLabel(
            preview_card,
            text="Select Pickup and Drop-off Locations to preview fare.",
            wraplength=280,
            justify="left",
            fg_color=_BG_SURFACE,
            text_color=_TEXT_MUTED,
            corner_radius=10,
            padx=14,
            pady=12,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        )
        self.status_badge.grid(row=3, column=0, sticky="ew", padx=22, pady=(0, 14))
        
        # Local Bank POS Terminal Information Note
        ctk.CTkLabel(
            preview_card,
            text=(
            " Card Payments: Drivers are equipped with Local Bank POS Terminals"
            "accepting LINX Debit and Visa/Mastercard Credit Cards at drop-off."
            ),
            wraplength=280,
            justify="left",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=_TEXT_MUTED,
        ).grid(row=4, column=0, sticky="w", padx=22, pady=(0, 20))
    
    #---------------------------------------------------------------------------------
    # Data Loading and Cascading  Location Hierarchy Builder
    #---------------------------------------------------------------------------------
    def refresh(self) -> None:
       """ Load active location hubs and build Zone -> City/Town -> Street lookups"""
       self._locations = self.customer_controller.get_active_locations()
       self.location_map.clear()
       self._id_to_loc.clear()
       self._id_to_search_label.clear()
       
       tree: dict[str, dict[str, dict[str, int]]] = {}
       for loc in self._locations:
           loc_id = int(loc["location_id"])
           z = int(loc["zone"])
           city = loc.get("city_town", "General").strip()
           street = loc.get("street", "").strip()
           name = loc["name"].strip()
           
           zone_label = self._ZONE_TITLES.get(z, f"Zone {z}")
           street_label = f"{street} ({name})" if street else name
           search_label = f"{name} - {street}, {city} ({zone_label})"
           
           self._id_to_loc[loc_id] = {
               **loc,
               "_zone_label": zone_label,
               "_city_label": city,
               "_street_label": street_label,
           }
           self._id_to_search_label[loc_id] = search_label
           self.location_map[search_label] = loc_id
           
           tree.setdefault(zone_label, {}).setdefault(city, {})[street_label] = loc_id
           
           # Outside the loop: populate dropdowns and search boxes once
           self._pickup_tree = tree
           self._dropoff_tree = tree
           
           search_labels = list(self.location_map.keys())
           self.pickup_search.set_options(search_labels)
           self.dropoff_search.set_options(search_labels)
           
           zone_labels = list(tree.keys())
           if zone_labels:
               self.pickup_zone_menu.configure(values=zone_labels)
               self.pickup_zone_menu.set(zone_labels[0])
               self._on_pickup_zone_changed(zone_labels[0], auto_preview=False)
               
               default_drop_zone = zone_labels[3] if len(zone_labels) > 3 else zone_labels[-1]
               self.dropoff_zone_menu.configure(values=zone_labels)
               self.dropoff_zone_menu.set(default_drop_zone)
               self._on_dropoff_zone_changed(default_drop_zone, auto_preview=False)
               
               # Enforce island filter for the default pickup zone and preview fare
               self._sync_dropoff_island(zone_labels[0], auto_preview=False)        
               self._auto_preview_if_ready()
           else:
               for menu, empty_txt in [
                   (self.pickup_zone_menu, "No Zones"),
                   (self.pickup_city_menu, "No Cities"),
                   (self.pickup_street_menu, "No Streets"),
                   (self.dropoff_zone_menu, "No Zones"),
                   (self.dropoff_city_menu, "No Cities"),
                   (self.dropoff_street_menu, "No Streets"),
               ]:
                   menu.configure(values=[empty_txt])
                   menu.set(empty_txt)
                   
    def _sync_dropoff_island(self, pickup_zone_label: str, auto_preview: bool = True) -> None:
        """ Restricts drop-off zone drop-down and quick-search options to the same island as pickup."""
        tobago_label = self._ZONE_TITLES.get(
            config.TOBAGO_ZONE, "Zone 7 - Tobago (Intra-Island Only)"
        )
        is_tobago = pickup_zone_label == tobago_label
        
        if is_tobago:
            allowed_zones = [tobago_label] if tobago_label in self._dropoff_tree else []
        else: 
            allowed_zones = [z for z in self._dropoff_tree.keys() if z != tobago_label]
        
        if not allowed_zones:
            return
        
        self.dropoff_zone_menu.configure(values=allowed_zones)
        
        # Keep quick-search drop-off options matched to the active island 
        filtered_search = [
            self._id_to_search_label[loc_id]
            for loc_id, meta in self._id_to_loc.items()
            if (int(meta["zone"]) == config.TOBAGO_ZONE) == is_tobago
        ]
        self.dropoff_search.set_options(filtered_search)
        
        current_drop_zone = self.dropoff_zone_menu.get()
        if current_drop_zone not in allowed_zones:
            default_drop = allowed_zones[3] if len(allowed_zones) > 3 else allowed_zones[-1]
            self.dropoff_zone_menu.set(default_drop)
            self._on_dropoff_zone_changed(default_drop, auto_preview=auto_preview)
    #-------------------------------------------------------------------------------------  
    # Pickup Cascading and Search Sync Handlers
    #-------------------------------------------------------------------------------------
    def _on_pickup_zone_changed(self, zone_label:str, auto_preview: bool = True) -> None:
        """ Updates pickup cities and enforces island boundary on zone change."""
        self._sync_dropoff_island(zone_label, auto_preview=False)
        cities = list(self._pickup_tree.get(zone_label, {}).keys())
        if not cities:
            return
        self.pickup_city_menu.configure(values=cities)
        self.pickup_city_menu.set(cities[0])
        self._on_pickup_city_changed(cities[0], auto_preview=auto_preview)
    
    def _on_pickup_city_changed(self, city_label:str, auto_preview:bool = True) -> None:
        """ Updates pickup street hubs when pickup city/town selection changes."""
        zone_label = self.pickup_zone_menu.get()
        streets = list(self._pickup_tree.get(zone_label, {}).get(city_label, {}).keys())
        if not streets:
            return
        self.pickup_street_menu.configure(values=streets)
        self.pickup_street_menu.set(streets[0])
        self._on_pickup_street_changed(streets[0], auto_preview=auto_preview)
    
    def _on_pickup_street_changed(self, street_label:str, auto_preview:bool=True) -> None:
        """ Syncs pickup search bar with cascading dropdowns and refresh preview."""
        zone_label = self.pickup_zone_menu.get()
        city_label = self.pickup_city_menu.get()
        loc_id = self._pickup_tree.get(zone_label, {}).get(city_label, {}).get(street_label)
        if loc_id is not None and loc_id in self._id_to_search_label:
            self.pickup_search.set(self._id_to_search_label[loc_id])
            if auto_preview:
                self._auto_preview_if_ready()
    
    def _on_pickup_search_selected(self, chosen:str) -> None:
        """ Syncs Zone/City/Street menues when the customer picks from the search box."""
        loc_id = self.location_map.get(chosen)
        meta = self._id_to_loc.get(loc_id) if loc_id is not None else None
        if meta:
            z_lbl = meta["_zone_label"]
            c_lbl = meta["_city_label"]
            s_lbl = meta["_street_label"]
            
            self._sync_dropoff_island(z_lbl, auto_preview=False)
            self.pickup_zone_menu.set(z_lbl)
            self.pickup_city_menu.configure(values=list(self._pickup_tree.get(z_lbl, {}).keys()))
            self.pickup_city_menu.set(c_lbl)
            self.pickup_street_menu.configure(
                values=list(self._pickup_tree.get(z_lbl, {}).get(c_lbl, {}).keys())
            )
            self.pickup_street_menu.set(s_lbl)
            self._auto_preview_if_ready()
    #------------------------------------------------------------------------------------       
    # Drop-off Cascading and Search Sync Handlers  
    #------------------------------------------------------------------------------------
    def _on_dropoff_zone_changed(self, zone_label: str, auto_preview:bool=True) -> None:   
        """ Populates drop-off cities when drop-off tariff zone changes."""
        cities = list(self._dropoff_tree.get(zone_label, {}).keys())
        if not cities:
            return
        self.dropoff_city_menu.configure(values=cities)
        self.dropoff_city_menu.set(cities[0])
        self._on_dropoff_city_changed(cities[0], auto_preview=auto_preview)
    
    def _on_dropoff_city_changed(self, city_label: str, auto_preview:bool=True) -> None:
        """ Populates drop-off street hubs when drop-off city/town changes."""
        zone_label = self.dropoff_zone_menu.get()
        streets = list(self._dropoff_tree.get(zone_label, {}).get(city_label, {}).keys())
        if not streets:
            return
        self.dropoff_street_menu.configure(values=streets) 
        self.dropoff_street_menu.set(streets[0])
        self._on_dropoff_street_changed(streets[0], auto_preview=auto_preview)
    
    def _on_dropoff_street_changed(self, street_label: str, auto_preview:bool=True) -> None:
        """ Syncs drop-off search bar with cascading dropdowns and preview fare"""
        zone_label= self.dropoff_zone_menu.get()
        city_label = self.dropoff_city_menu.get()
        loc_id = self._dropoff_tree.get(zone_label, {}).get(city_label, {}).get(street_label)
        if loc_id is not None and loc_id in self._id_to_search_label:
            self.dropoff_search.set(self._id_to_search_label[loc_id])
        if auto_preview:
            self._auto_preview_if_ready()
    
    def _on_dropoff_search_selected(self, chosen:str) -> None:
        """ Syncs drop-off Zone/City/Street menus when chosen via quick search."""
        loc_id = self.location_map.get(chosen)
        meta = self._id_to_loc.get(loc_id) if loc_id is not None else None
        if meta:
            z_lbl = meta["_zone_label"]
            c_lbl = meta["_city_label"]
            s_lbl = meta["_street_label"]
            self.dropoff_zone_menu.set(z_lbl)
            self.dropoff_city_menu.configure(values=list(self._dropoff_tree.get(z_lbl, {}).keys()))
            self.dropoff_city_menu.set(c_lbl)
            self.dropoff_street_menu.configure(
                values = list(self._dropoff_tree.get(z_lbl, {}).get(c_lbl, {}).keys())
            )
            self.dropoff_street_menu.set(s_lbl)
            self._auto_preview_if_ready()        
    #-----------------------------------------------------------------               
    # Resolve Selected IDs, Auto-preview and Booking Confirmtion     
    #-----------------------------------------------------------------
    def _resolve_selected_ids(self) -> tuple[int | None, int | None]:
        """ Resolves pickup and drop-off location_ids from search or menus."""
        pickup_id = self.location_map.get(self.pickup_search.get())
        if pickup_id is None:
            pickup_id = (
                self._pickup_tree.get(self.pickup_zone_menu.get(), {})
                .get(self.pickup_city_menu.get(), {})
                .get(self.pickup_street_menu.get()) 
            )
        
        dropoff_id = self.location_map.get(self.dropoff_search.get())
        if dropoff_id is None:
            dropoff_id = (
                self._dropoff_tree.get(self.dropoff_zone_menu.get(), {})
                .get(self.dropoff_city_menu.get(), {})
                .get(self.dropoff_street_menu.get())
            )
        return pickup_id, dropoff_id
    
        
    def _check_estimate(self) -> None:
        """ Validates schedule inputs and displays full fare and fleet slot status."""
        pickup_id, dropoff_id = self._resolve_selected_ids()
        trip_date = self.date_entry.get().strip()
        start_time = self.start_time_entry.get().strip()
        end_time = self.end_time_entry.get().strip()
        
        valid, val_msg = Validators.validate_booking_schedule(
            pickup_id, dropoff_id, trip_date, start_time, end_time
        )
        currency = getattr(config, "CURRENCY_SYMBOL", "TT$")
        if not valid:
            self.fare_amount_lbl.configure(text=f"{currency}0.00")
            self.status_badge.configure(text=f"⚠ {val_msg}", text_color=_DANGER_RED)
            return
            
        ok, msg, fare = self.customer_controller.estimate_fare_and_availability(
            pickup_location_id=pickup_id,
            dropoff_location_id=dropoff_id,
            trip_date=trip_date,
            start_time=start_time,
            end_time=end_time,
        )
        
        self.fare_amount_lbl.configure(text=f"{currency}{fare:,.2f}")
        if ok:
            self.status_badge.configure(text=f"✔{msg}", text_color=_SUCCESS_GREEN)
        else:
            self.status_badge.configure(text=f"⚠{msg}", text_color=_DANGER_RED)
    
    def _auto_preview_if_ready(self) -> None:
        """ Immediately calculate and display zone fare when Pickup and Drop-off Locations are selected"""
        pickup_id, dropoff_id = self._resolve_selected_ids()
        if pickup_id is None or dropoff_id is None:
            return
        
        currency = getattr(config, "CURRENCY_SYMBOL", "TT$")
        
        # 1. Calculate and display the zone fare immediately
        fare_calc = FareCalculator(self.customer_controller.conn)
        fare_ok, fare_msg, fare = fare_calc.calculate_zone_fare(pickup_id, dropoff_id)
        self.fare_amount_lbl.configure(text=f"{currency}{fare:,.2f}")
        
        if not fare_ok:
            self.status_badge.configure(text=f"⚠ {fare_msg}", text_color=_DANGER_RED)
            return 
             
        # 2. Checks schedule validity and active fleet slot availability
        trip_date = self.date_entry.get().strip()
        start_time = self.start_time_entry.get().strip()
        end_time = self.end_time_entry.get().strip()
        
        ok, msg, _ = self.customer_controller.estimate_fare_and_availability(
            pickup_location_id=pickup_id,
            dropoff_location_id=dropoff_id,
            trip_date=trip_date,
            start_time=start_time,
            end_time=end_time,
        )
        if ok:
            self.status_badge.configure(text=f"✔ {msg}", text_color=_SUCCESS_GREEN)
        else: 
            self.status_badge.configure(text=f"⚠ {msg}", text_color=_DANGER_RED)
    
    def _confirm_booking(self) -> None:
        """ Validates selections and submits confirmed taxi booking to the controller."""
        pickup_id, dropoff_id = self._resolve_selected_ids()
        if pickup_id is None or dropoff_id is None:
            err_msg = "Please select both a valid Pickup and Drop-off Location."
            messagebox.showerror("Booking Error", err_msg, parent=self)
            self.status_badge.configure(text=f"⚠ {err_msg}", text_color=_DANGER_RED)
            return
      
        trip_date = self.date_entry.get().strip()
        start_time = self.start_time_entry.get().strip()
        end_time = self.end_time_entry.get().strip()
        payment_method = self._PAYMENT_OPTIONS.get(self.payment_menu.get(), "Cash")
        
        ok, msg = self.customer_controller.create_booking(
            pickup_location_id=pickup_id,
            dropoff_location_id=dropoff_id,
            trip_date=trip_date,
            start_time=start_time,
            end_time=end_time,
            payment_method=payment_method,
        )
        
        if ok:
            messagebox.showinfo("Booking Confirmed", msg, parent=self)
            self.status_badge.configure(text=f"✔ {msg}", text_color=_SUCCESS_GREEN)
            self.on_booking_confirmed()
        else:
            messagebox.showerror("Booking Error", msg, parent=self)
            self.status_badge.configure(text=f"⚠ {msg}", text_color=_DANGER_RED)

#===================================================================================================================================
# 2B. MyTripsTab (Monitor Booking Statuses, Trip History and Cancellations)
#===================================================================================================================================
class MyTripsTab(ctk.CTkFrame):
    """ Displays customer booking history, status monitoring, and upcoming ride
        cancellation."""
    
    def __init__(self, parent: tk.Misc, customer_controller: CustomerController) -> None:
        super().__init__(parent, fg_color="transparent")
        self.customer_controller = customer_controller
        
        self.rowconfigure(2, weight=1)
        self.columnconfigure(0, weight=1)
        
        # Headers & action toolbar
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        top_bar.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            top_bar,
            text="My Bookings & Trip History",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=_TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w")
        
        btn_bar = ctk.CTkFrame(top_bar, fg_color="transparent")
        btn_bar.grid(row=0, column=1, sticky="e")
        
        ctk.CTkButton(
            btn_bar,
            text =" ↻ Refresh Trips",
            width=125,
            fg_color=_BG_ELEVATED,
            hover_color="#24324D",
            border_color=_BORDER_COLOR,
            border_width=1,
            command=self.refresh,
        ).pack(side="left", padx=(0, 8))
        
        ctk.CTkButton(
            btn_bar,
            text="Cancel Upcoming Trip",
            width=165,
            fg_color=_DANGER_RED,
            hover_color="#DC2626",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            command= self._cancel_selected_trip,
        ).pack(side="left")
        
        # Quick Trip Summary Banner
        summary_bar = ctk.CTkFrame(
            self,
            fg_color=_BG_ELEVATED,
            border_color=_BORDER_COLOR,
            border_width=1,
            corner_radius=12,
        )
        summary_bar.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        
        self.summary_lbl = ctk.CTkLabel(
            summary_bar,
            text="Total Trips: 0 | Active / Upcoming: 0 | Completed: 0",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=_ORANGE_ACCENT,
        )
        self.summary_lbl.pack(anchor="w", padx=16, pady=10)
        
        # Customer Bookings/Trips Table
        currency = getattr(config, "CURRENCY_SYMBOL", "TT$")
        cols = [
            ("booking_id", "Booking ID", 65,),
            ("trip_date", "Trip Date", 100),
            ("start_time", "Start Time", 80),
            ("end_time", "End Time", 80),
            ("pickup_name", "Pickup Location", 150),
            ("dropoff_name", "Drop-off Location", 150),
            ("driver_name", "Assigned Driver", 145),
            ("payment_method", "Payment", 95),
            ("payment_status", "Payment Status", 100),
            ("fare", f"Fare ({currency})", 90),
            ("status", "Status", 105),
        ]
        self.trips_table = StyledTreeview(self, cols)
        self.trips_table.grid(row=2, column=0, sticky="nsew")
        
    def refresh(self) -> None:
        """ Reloads customer trip history and recomputes summary counters."""
        trips = self.customer_controller.get_my_bookings()
        upcoming = sum(
            1 for t in trips if t.get("status") in ("Pending", "Assigned", "In-Progress")
        )
        completed = sum(1 for t in trips if t.get("status") == "Completed")
        
        self.summary_lbl.configure(
            text= f"Total Trips: {len(trips)} | Active / Upcoming: {upcoming} | Completed: {completed}"
        )
        
        self.trips_table.load_rows(
            trips,
            lambda t:(
                t["booking_id"],
                t["trip_date"],
                t["start_time"],
                t.get("end_time", "-"),
                t["pickup_name"],
                t["dropoff_name"],
                t.get("driver_name") or "Awaiting Dispatch",
                t.get("payment_method", "Cash"),
                t.get("payment_status", "Unpaid"),
                f"{t['fare']:.2f}",
                t["status"],
            ),
        )
    
    def _cancel_selected_trip(self) -> None:
        """ Prompts for an optional reason and cancels selected Pending/Assigned ride."""
        trip = self.trips_table.get_selected_row()
        if not trip:
            messagebox.showwarning(
                "No Selection",
                "Please select an upcoming trip from the table to cancel.",
                parent=self,
            )   
            return
        
        if trip.get("status") not in ("Pending", "Assigned"):
            messagebox.showwarning(
                "Cannot Cancel Trip",
                f"Trips with status '{trip.get('status')}' can no longer be cancelled.",
                parent=self,
            )
            return
        
        dialog = ctk.CTkInputDialog(
            text=f"Reason for cancelling Booking #{trip['booking_id']} (optional):",
            title= "Cancel Taxi Booking",
        )
        reason = dialog.get_input()
        # User clocked Cancel on the Input Dialog
        if reason is None:
            return
        
        ok, msg = self.customer_controller.cancel_booking(
            booking_id=trip["booking_id"],
            reason=reason or "Cancelled by customer",
        )
        if ok:
            messagebox.showinfo("Booking Cancelled", msg, parent=self)
            self.refresh()
        else:
            messagebox.showerror("Cancellation Failed", msg, parent=self)

#===================================================================================================================================
# 3. MAIN DASHBOARD SHELL (CustomerDashboard with Left Sidebar and CTKTabview)
#===================================================================================================================================

class CustomerDashboard(ctk.CTkFrame):
    """ 
    Customer Portal combining a persistent Left Navigation Sidebar with a synchronized 
    CustomTkinter CTkTabview for booking rides and tracking trips.
    """
    def __init__(
        self,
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
        self.customer_controller = CustomerController(conn, session)
        
        customer_model = CustomerModel(conn)
        self.customer_profile = (
            customer_model.get_by_customer_id(session.customer_id)
            if getattr(session, "customer_id", None) is not None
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
        self.select_section("Book a Taxi")
    
    #----------------------------------------------------------------
    # Left Navigation Sidebar
    #----------------------------------------------------------------
    def _build_sidebar(self) -> None:
        """ Builds persistent left navigation sidebar with a passenger/customer header."""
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
        # Flexble spacer row pushes Log Out button to the bottom of the sidebar
        sidebar.rowconfigure(5, weight=1)
        
        ctk.CTkLabel(
            sidebar,
            text="STREET WISE TAXI APP",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=_ORANGE_ACCENT,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(22, 2))
        
        customer_name = getattr(self.session, "full_name", None) or getattr(self.session, "email", "Customer")
        ctk.CTkLabel(
            sidebar,
            text=f"Passenger • {customer_name}",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=_TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w", padx=20, pady=(0, 20))
        
        nav_items = [
            ("Book a Taxi", "🚕 Book a Taxi"),
            ("My Trips", "📋 My Trips"),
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
                command= lambda k=tab_key: self.select_section(k),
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

    #-----------------------------------------------------------------------
    # Main Workspace Tabview
    #-----------------------------------------------------------------------
    def _build_main_tabview(self) -> None:
        """ Builds CTkTabview workspace hosting BookTaxiTab and MyTripsTab."""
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
        
        for name in ["Book a Taxi", "My Trips"]:
            tab_frame = self.tabview.add(name)
            tab_frame.rowconfigure(0, weight=1)
            tab_frame.columnconfigure(0, weight=1)
        
        self.tabs["Book a Taxi"] = BookTaxiTab(
            self.tabview.tab("Book a Taxi"),
            self.customer_controller,
            on_booking_confirmed=lambda: self.select_section("My Trips"),
        )
        self.tabs["Book a Taxi"].grid(row=0, column=0, sticky="nsew", padx=6, pady=8)
        
        self.tabs["My Trips"] = MyTripsTab(
            self.tabview.tab("My Trips"),
            self.customer_controller,
        )
        self.tabs["My Trips"].grid(row=0, column=0, sticky="nsew", padx=6, pady=8)
       
    #-----------------------------------------------------------------------------
    # Sidebar <-> Tabview Synchronization and Log Out    
    #----------------------------------------------------------------------------
    def select_section(self, tab_key: str) -> None:
        """ Switches CTkTabview programmatically when a sidebar button is clicked."""
        self.tabview.set(tab_key)
        self._highlight_nav_button(tab_key)
        self._refresh_tab(tab_key) 
               
    def _on_tab_clicked(self) -> None:
        """ Syncs sidebar highlight and reloads data when a tab header is clicked."""
        active_tab = self.tabview.get()
        self._highlight_nav_button(active_tab)
        self._refresh_tab(active_tab)
    
    def _highlight_nav_button(self, active_key: str) -> None:
        """ Highlights the active sidebar navigation item in the color primary blue."""
        for key, btn in self.nav_buttons.items():
            if key == active_key:
                btn.configure(fg_color=_BLUE_PRIMARY, text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=_TEXT_PRIMARY)
        
    def _refresh_tab(self, tab_key: str) -> None:
        """ Reloads live SQLite data inside the newly activated tab."""
        tab_widget = self.tabs.get(tab_key) 
        if tab_widget is not None and hasattr(tab_widget, "refresh"):
            tab_widget.refresh()
        
           
    def _handle_logout(self) -> None:
        """ Records logout audit entry, clears session, and returns to LoginView."""
        if self.on_logout is not None:
            self.on_logout()
        else:
            self.session.logout()
            self.destroy()
            LoginView(
            root=self.root,
            auth_controller= self.auth_controller,
            session=self.session,
        )
