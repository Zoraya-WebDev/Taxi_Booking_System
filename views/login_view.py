"""
File name: login_view.py
Project name: Taxi_Booking _System 
Description: Rendering the dark glassmorphism login screen and
            customer self-registration modal
"""
# Standard GUI toolkit: Provides StringVar state bindings for entry fields
import tkinter as tk 
from tkinter import messagebox, ttk

# Standard Library: Resolve cross-platform file paths to image assets
from pathlib import Path

# Standard Libary: Type hint for optional post-login callback functions
from typing import Callable

# Third-Party UI Library: Modern dark-mode frames, buttons, and entries
import customtkinter as ctk

# Third-party imaging library 
from PIL import Image

# Local MVC/Utility layers: Delegate auth logic, state and validation
from controllers.auth_controller import AuthController
from utils.session import SessionManager
from utils.validators import Validators

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class LoginView(ctk.CTkFrame):
    """ 
    Presentation-layer view rendering the dark glassmorphism login card and 
    modal for customer self-registration workflow.
    """
    
    # Modern Glassmorphism Dark Palette (Blue and Orange)
    _BG_CANVAS = "#090D16"
    _GLOW_BORDER = "#1D3557"
    _GLASS_SURFACE = "#131C2E"
    _GLASS_INNER = "#19243B"
    _SPECULAR_RIM = "#3B82F6"
    _INPUT_BORDER = "#2A3B5C"
    _BLUE_PRIMARY = "#2563EB"
    _BLUE_HOVER = "#1D4FD8"
    _ORANGE_ACCENT = "#F97316"
    _ORANGE_HOVER = "#EA580C"
    _TEXT_PRIMARY = "#F8FAFC"
    _TEXT_SECONDARY = "#94A3B8"


    def __init__(
        self,
        root: tk.Tk,
        auth_controller: AuthController,
        session: SessionManager,
        on_login_success: Callable[[], None] | None = None,
    ) -> None:
        # Initialize parent CTkFrame with full-bleed dark canvas (Inheritance OOP)
        super().__init__(root, fg_color=self._BG_CANVAS, corner_radius=0)
        # Dependency injection to store references without creating new instances 
        self.root = root
        self.auth_controller = auth_controller
        self.session = session
        self.on_login_success = on_login_success
        
        # Mount frame responsively across 100% of the Root Window.
        self.grid(row=0, column=0, sticky="nsew")

        # 3x3 responsive grid keeps the glass card centered when resized or maximized
        self.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=0)
        self.rowconfigure(2, weight=1)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)
        self.columnconfigure(2, weight=1)
        
        self._build_glass_login_card()
    
    def _build_glass_login_card(self) -> None:
        """ Construct the two-column frosted glass card layout"""
        # Outer ambient glow layer simulating layered glass depth
        ambient_shell = ctk.CTkFrame(
            self,
            fg_color="#0E1525",
            border_color=self._GLOW_BORDER,
            border_width=1,
            corner_radius=24,
        )
        ambient_shell.grid(row=1, column=1, padx=24, pady=24, sticky="nsew")
        ambient_shell.columnconfigure(0, weight=1)
        
        # Inner frosted glass card with specular blue rim highlight
        glass_card =ctk.CTkFrame(
            ambient_shell,
            fg_color=self._GLASS_SURFACE,
            border_color=self._SPECULAR_RIM,
            border_width=1,
            corner_radius=20,
        )
        glass_card.grid(row=0, column=0, padx=6, sticky="nsew")
        glass_card.columnconfigure(0, weight=1)  # Left Hero Image Column
        glass_card.columnconfigure(1, weight=1)   # Right Login Form Column
        
#===========================================================================================================
# LEFT COLUMN: Taxi Booking Illustration Card
#===========================================================================================================
        hero_panel = ctk.CTkFrame(
            glass_card,
            fg_color=self._GLASS_INNER,
            border_color=self._INPUT_BORDER,
            border_width=1,
            corner_radius=16,
        )
        hero_panel.grid(row=0,column=0, sticky="nsew", padx=(24, 12), pady=24)
        hero_panel.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            hero_panel,
            text="Street Wise Taxi App",
            fg_color=self._GLASS_SURFACE,
            text_color=self._ORANGE_ACCENT,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            corner_radius=12,
            padx=14,
            height=30,
        ).grid(row=0, column=0, pady=(24, 14))
        
        # Resolve  image path relative to project root so Current Working Directory (CWD) does not matter
        project_root= Path(__file__).resolve().parent.parent
        image_path = project_root / "assets" / "tbs_login.jpg"
        self._hero_ctk_image: ctk.CTkImage | None = None
        
        if image_path.exists():
            pil_img = Image.open(image_path).convert("RGBA")
            self._hero_ctk_image = ctk.CTkImage(
                light_image=pil_img,
                dark_image=pil_img,
                size=(360, 240),
            )
            img_frame = ctk.CTkFrame(
                hero_panel,
                fg_color="#F4F6F9",
                border_color=self._SPECULAR_RIM,
                border_width=2,
                corner_radius=14,
            )
            img_frame.grid(row=1, column=0, padx=22, pady=(0, 16))
            
            ctk.CTkLabel(
                img_frame,
                text="",
                image=self._hero_ctk_image,
            ).pack(padx=6, pady=6)
        else:
            ctk.CTkLabel(
                hero_panel,
                text="[Place tbs_login.jpf in assets/]",
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                text_color=self._TEXT_SECONDARY,
            ).grid(row=1, column=0, padx=24, pady=40)
            
            ctk.CTkLabel(
                hero_panel,
                text="Fast, Reliable Taxi Service Across \nTrinidad & Tobago (Zones 1-7)",
                font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
                text_color=self._TEXT_PRIMARY,
                justify="center",
            ).grid(row=2, column=0, padx=22, pady=(0, 6))
            
            ctk.CTkLabel(
                hero_panel,
                text="Instant zone fare previews, verified driver, \nand in-taxi Local Bank POS card payments.",
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=self._TEXT_SECONDARY,
                justify="center",
            ).grid(row=3, column=0, padx=22, pady=(0, 24))
                 
#===========================================================================================================
# RIGHT SIDE: Login Form Card and Action Controls
#===========================================================================================================
        right_panel = ctk.CTkFrame(glass_card, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(12, 24), pady=24)
        right_panel.columnconfigure(0, weight=1)
        
        # Title and Subtitle
        ctk.CTkLabel(
            right_panel,
            text="Taxi Booking Application",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=self._TEXT_PRIMARY,  
        ).grid(row=0, column=0, padx=16, pady=(12, 4))
        
        ctk.CTkLabel(
            right_panel,
            text="Sign In to access your dashboard",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=self._TEXT_SECONDARY,
        ).grid(row=1, column=0, padx=16, pady=(0, 20))
        
        # Frosted Inner Form Container grouping the credential inputs
        form_panel= ctk.CTkFrame(
            right_panel,
            fg_color=self._GLASS_INNER,
            border_color=self._INPUT_BORDER,
            border_width=1,
            corner_radius=14,
        )
        form_panel.grid(row=2, column=0, padx=8, pady=(0, 8), sticky="ew")
        form_panel.columnconfigure(0, weight=1)
        
        # Email Input
        ctk.CTkLabel(
            form_panel,
            text="EMAIL ADDRESS",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=self._TEXT_SECONDARY,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(16, 4))
        
        self.email_var = tk.StringVar()
        self.email_entry = ctk.CTkEntry(
            form_panel,
            textvariable=self.email_var,
            placeholder_text="",
            fg_color=self._BG_CANVAS,
            border_color=self._INPUT_BORDER,
            text_color=self._TEXT_PRIMARY,
            width=360,
            height=42,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=13),
        )
        self.email_entry.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 14))
        # Place cursor in email field immediately so user can type on Launch
        self.email_entry.focus_set()
        
        # Password Input (plain password)
        # Masked by default (show="*") for protection from persons standing over their shoulder)
        ctk.CTkLabel(
            form_panel,
            text="PASSWORD",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=self._TEXT_SECONDARY,
        ).grid(row=2, column=0, sticky="w", padx=20, pady=(0, 4))
        
        self.password_var = tk.StringVar()
        self.password_entry = ctk.CTkEntry(
            form_panel,
            textvariable=self.password_var,
            placeholder_text="********",
            show="*",
            fg_color=self._BG_CANVAS,
            border_color=self._INPUT_BORDER,
            text_color=self._TEXT_PRIMARY,
            width=360,
            height=42,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=13),
        )
        self.password_entry.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 10))
        
        # Show Password Toggle mask character between "*" and plain text
        self.show_pw_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            form_panel,
            text="Show Password",
            variable=self.show_pw_var,
            command=self._toggle_password_visibility,
            fg_color=self._ORANGE_ACCENT,
            hover_color=self._ORANGE_HOVER,
            border_color=self._SPECULAR_RIM,
            text_color=self._TEXT_SECONDARY,
            font=ctk.CTkFont(family="Segoe UI", size=12),
        ).grid(row=4, column=0, sticky="w", padx=20, pady=(0, 18))
        
        # Interactive Focus Glow on Inputs (Highlight border in Blue/Orange on focus)
        # Attached visual focus rings for keyboard accessibility
        self._bind_focus_glow(self.email_entry, self._SPECULAR_RIM)
        self._bind_focus_glow(self.password_entry, self._ORANGE_ACCENT)
        
        # Primary Action Buttons (Electric Blue User Log In | Taxi Orange Sign Up for Customer Registration)
        btn_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        btn_frame.grid(row=3, column=0, sticky="ew", padx=8, pady=(0, 12))
        btn_frame.columnconfigure(0, weight=1)
        btn_frame.columnconfigure(1, weight=1)
        
        ctk.CTkButton(
            btn_frame,
            text="Log In",
            command=self._handle_login,
            fg_color=self._BLUE_PRIMARY,
            hover_color=self._BLUE_HOVER,
            border_color="#60A5FA",
            border_width=1,
            text_color="#FFFFFF",
            height=44,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        
        ctk.CTkButton(
            btn_frame,
            text="Sign Up",
            command=self._open_customer_registration,
            fg_color=self._ORANGE_ACCENT,
            hover_color=self._ORANGE_HOVER,
            border_color="#FDBA74",
            border_width=1,
            text_color="#FFFFFF",
            height=44,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        ).grid(row=0, column=1, sticky="ew", padx=(0, 8))
    
        # Allows Enter key in either input field to submit credentials
        self.email_entry.bind("<Return>", self._handle_login)
        self.password_entry.bind("<Return>", self._handle_login)

#===========================================================================================================
# USER-DEFINED EVENT HANDLERS & UI HELPERS
#===========================================================================================================
    def _bind_focus_glow(self, entry: ctk.CTkEntry, focus_color: str) -> None:
        entry.bind("<FocusIn>", lambda _e: entry.configure(border_color=focus_color, border_width=2))
        entry.bind("<FocusOut>", lambda _e: entry.configure(border_color=self._INPUT_BORDER, border_width=1))

    def _toggle_password_visibility(self) -> None:
        self.password_entry.configure(show="" if self.show_pw_var.get() else "*")

    def _handle_login(self, _event=None) -> None:
        """ Pre-validate email via Validators, then authenticate via Controller"""
        email = self.email_var.get()
        password = self.password_var.get()
        
        #Pre-check using centralized Validators
        valid_email, email_msg = Validators.validate_email(email)
        if not valid_email:
            messagebox.showwarning("Invalid Input", email_msg, parent=self.root)
            self.email_entry.focus_set()
            return
        if not password.strip():
            messagebox.showwarning(
                "Invalid Input", "Password is required.", parent=self.root
            )
            self.password_entry.focus_set()
            return
        
        # Delegate credential verification to AuthController
        success, message, user_session = self.auth_controller.login(email, password)
        if not success:
            messagebox.showerror("Authentication Failed", message, parent=self.root)
            return
        # Populate centralized SessionManager with verified user profile
        if user_session:
            self.session.start_session(user_session)
        
        if not self.session.is_authenticated:
            messagebox.showerror("Authentication Failed", "Session could not be established", parent=self.root)
            return
        
        # Trigger parent callback to swap LoginView for role dashboard
        # Delegate dashboard routing to TaxiBookingApp in main.py
        if self.on_login_success is not None:
            self.on_login_success()
            
        """
        Customer Self-Registration Modal ("Sign Up")
        """
    def _open_customer_registration(self) -> None:
        """ Opening a blocking modal dialog for new customer account creation."""
        modal =ctk.CTkToplevel(self.root)
        modal.title("Customer Sign Up - Street Wise Taxi App")
        modal.resizable(True, True)
        modal.configure(fg_color=self._BG_CANVAS)
        
        # Keep modal on the top of main window and block background clicks
        modal.transient(self.root)
        modal.grab_set()
        
        # Calculates screen coordinates to center modal over the parent root window
        modal_w, modal_h = 480, 620
        self.root.update_idletasks()
        x = self.root.winfo_x() + max((self.root.winfo_width() - modal_w) // 2, 0)
        y = self.root.winfo_y() + max((self.root.winfo_height() - modal_h) // 2, 0)
        modal.geometry(f"{modal_w}x{modal_h}+{x}+{y}")
        
        modal.rowconfigure(0, weight=1)
        modal.rowconfigure(1, weight=0)
        modal.columnconfigure(0, weight=1)
                
        glass_modal = ctk.CTkFrame(
            modal,
            fg_color=self._GLASS_SURFACE,
            border_color=self._SPECULAR_RIM,
            border_width=1,
            corner_radius=18,
        )
        glass_modal.grid(row=0, column=0, sticky="nsew", padx=16, pady=(16, 10))
        glass_modal.columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            glass_modal,
            text="Create your Customer Account",
            font=ctk.CTkFont(family="Segoe UI", size=19, weight="bold"),
            text_color=self._TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="ew", padx=20, pady=(14, 2))
        
        ctk.CTkLabel(
            glass_modal,
            text="Self-register to book rides and track trips in real time",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold")
        ).grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 12))
        
        # Data-driven field schema avoids repetitive widget boilerplate
        fields =[
            ("FULL NAME", "full_name", "e.g.Alicia Ramnarine",False),
            ("EMAIL ADDRESS", "email", "e.g. alicia@tbs.tt",False),
            ("PASSWORD(MIN 6 CHARS)", "password", "Create a password", True),
            ("PHONE NUMBER", "phone", "e.g. +868-123-4567", False),
            ("ADDRESS", "address", "22 Freeport Mission Road, Freeport",False),
            ("NATIONAL ID NUMBER", "national_id", "e.g. 19960412008",False),
            ]
        
        # Store StringVars by field key for a clean lookup during submission
        vars_map: dict[str, tk.StringVar] = {}
        pw_entry_ref: ctk.CTkEntry | None = None
        current_row = 2
        
        for label_text, key, placeholder, is_secret in fields:
            ctk.CTkLabel(
                glass_modal,
                text=label_text,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color=self._TEXT_SECONDARY,
            ).grid(row=current_row, column=0, sticky="w", padx=20, pady=(6, 2))
            current_row += 1
                        
            var = tk.StringVar()
            entry = ctk.CTkEntry(
                glass_modal,
                textvariable=var,
                placeholder_text=placeholder,
                show="*" if is_secret else "",
                fg_color=self._BG_CANVAS, 
                border_color=self._INPUT_BORDER,
                text_color=self._TEXT_PRIMARY,
                height=36,
                corner_radius=9,
                font =ctk.CTkFont(family="Segoe UI", size=12)
            )
            entry.grid(row=current_row, column=0, sticky="ew", padx=20, pady=(0, 4))
            self._bind_focus_glow(entry,self._SPECULAR_RIM)
            
            vars_map[key] = var
            # Captures password widget reference so toggle checkbox can unmask it
            if is_secret:
                pw_entry_ref = entry
            current_row +=1
        # Show Password Toggle for Registration Modal
        reg_show_pw = tk.BooleanVar(value=False)
        
        def toggle_reg_pw() -> None:
            """ Reveal or mask the registration password entry"""
            if pw_entry_ref is not None:
                pw_entry_ref.configure(show="" if reg_show_pw.get() else "*")
        
        ctk.CTkCheckBox(
            glass_modal,
            text="Show Password",
            variable=reg_show_pw,
            command=toggle_reg_pw,
            fg_color=self._ORANGE_ACCENT,
            hover_color=self._ORANGE_HOVER,
            border_color=self._SPECULAR_RIM,
            text_color=self._TEXT_SECONDARY,
            font=ctk.CTkFont(family="Segoe UI", size=11)
        ).grid(row=current_row, column=0, sticky="w", padx=24, pady=(6, 8))
        current_row += 1
                
        def submit_registration() -> None:
            """Prevalidate via Validators, then create account via controller"""
            full_name=vars_map["full_name"].get()
            email=vars_map["email"].get()
            password=vars_map["password"].get()
            phone=vars_map["phone"].get()
            address=vars_map["address"].get()
            national_id=vars_map["national_id"].get()
            
            # Presentation-layer validation using centralized Validators
            is_valid, val_msg = Validators.validate_registration(
                full_name=full_name,
                email=email,
                password=password,
                phone=phone,
                address=address,
                national_id=national_id,
                require_national_id = True,
            )
            if not is_valid:
                messagebox.showwarning("Sign Up Error", val_msg, parent=modal)
                return
            
            # Sends form inputs to AuthController and pre-fill login on success.
            ok, msg = self.auth_controller.register_customer(
                full_name=full_name,
                email=email,
                password=password,
                phone=phone,
                address=address,
                national_id=national_id,
            )
            if ok:
                messagebox.showinfo("Account Created", msg, parent=modal)
                # Pre-fill normalized email on login screen for smooth UX
                self.email_var.set(email.strip().lower())
                self.password_var.set("")
                # Wipes plain-text password from memory before closing modal
                vars_map["password"].set("")  # Clear registration modal password field
                modal.destroy()
            else:
                # Keep modal open with user's inputs intact so they can fix the errors
                messagebox.showwarning("Sign Up Error", msg, parent=modal)
        
        # Mount on 'modal' (row=1) rather than 'glass_modal' to prevent overlapping 
        # the subtitle label at glass_modal row=1 and keep buttons pinneds at the bottom
        # action row (always visible without scrolling)
        btn_row=ctk.CTkFrame(modal, fg_color="transparent")
        btn_row.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 16))
        btn_row.columnconfigure(0, weight=1)
        btn_row.columnconfigure(1, weight=1)
        
        ctk.CTkButton(
            btn_row,
            text="Complete Sign Up",
            command=submit_registration,
            fg_color=self._ORANGE_ACCENT,
            hover_color=self._ORANGE_HOVER,
            border_color="#FDBA74",
            border_width=1,
            height=42,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        
        ctk.CTkButton(
            btn_row,
            text="Cancel",
            command=modal.destroy,
            fg_color=self._GLASS_INNER,
            hover_color="#24324D",
            border_color=self._INPUT_BORDER,
            border_width=1,
            height=42,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))
        
