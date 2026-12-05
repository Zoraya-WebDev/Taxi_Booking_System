"""
File name: session.py
Project name: Taxi_Booking _System 
Description: In-memory state management layer that tracks the currently logged-in user and 
             exposes role-based checks across GUI screens.
"""

# Built-in standard library providing generic type hints for flexible dictionary value and to improve code readability 
from typing import Any

# Session State Class (Encapsulation & SRP)
class SessionManager:
    """ 
    Stores and exposes active user session state across GUI screens
    
    Single Responsibility Principle (SRP): SessionManager handles ONLY in-memory user session state.
    It does not run SQL queries( handled by UserModel) and does not draw widgets (handled by the GUI)
    """
    def __init__(self) -> None:
        # Protected attribute prevents direct external mutation (Encapsulation)
        self._user: dict[str, Any] | None = None
    
    #===================================================================
    # USER-DEFINED LIFECYCLE METHODS
    #===================================================================
    def start_session(self, user_data: dict[str, Any]) -> None:
        self._user = dict(user_data)
    
    def login(self, user_data: dict[str, Any]) -> None:
        self.start_session(user_data)
    
    def clear_session(self) -> None:
        self._user = None
    
    def logout(self) -> None:
        self.clear_session()
    
    #===================================================================
    # ENCAPSULATED READ-ONLY PROPERTIES (SAFE STATE ACCESS)
    #===================================================================
    @property
    def is_authenticated(self) -> bool:
        """ Return True if a user is currently logged into the session."""
        return self._user is not None
    
    @property
    def current_user(self) -> dict[str, Any] | None:
        """ Return a copy of the active user dictionary, or None if logged out"""
        return self._user
    
    @property
    def user_id(self) -> int | None:
        """ Return the active account's primary key ID, if logged in."""
        return self._user.get("user_id") if self._user else None
    
    @property
    def role(self) -> str | None:
        """ Return the active user's role (Customer, Driver, Administrator)."""
        return self._user.get("role") if self._user else None
    
    @property
    def full_name(self) -> str:
        """ Return the user's display name, defaulting to 'Guest' if authenticated"""
        return self._user.get("full_name", "Guest") if self._user else "Guest"
    
    @property
    def email(self) -> str | None:
        """ Return the active user's email address, if logged in."""
        return self._user.get("email") if self._user else None
    
    @property
    def customer_id(self) -> int | None:
        """ Return the linked customer profile ID (applicable to Customer role)."""
        return self._user.get("customer_id") if self._user else None
    
    @property
    def driver_id(self) -> int | None:
        """ Return the linked driver profile ID (applicable to Driver role)."""
        return self._user.get("driver_id") if self._user else None
    
    def has_role(self, required_role: str) -> bool:
        """ Verify that a user is logged in AND holds the required role"""
        return self.is_authenticated and self.role == required_role
