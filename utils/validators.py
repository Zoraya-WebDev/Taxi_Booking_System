"""
File name: validators.py
Project name: Taxi_Booking_System
Description: Centralized input validation rules for users, locations, bookings, and schedules.
"""
 # Standard Library: Compile regex patterns for email, phone, and vehicle plates
import re

# Standard Library: Parse and compare trip dates and 24-hour times
from datetime import datetime, time
import config


class Validators:
    """ Statelss validation utility enforcing domain rules across layers."""
    EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    PHONE_PATTERN = re.compile(r"^\+?[0-9\-\s]{7,15}$")
    PLATE_PATTERN = re.compile(r"^[A-Z0-9\-\s]{4,12}$")

    @classmethod
    def validate_email(cls, email: str) -> tuple[bool, str]:
        """ Verify email is non-empty and matches standard user@domain format."""
        clean = email.strip()
        if not clean:
            return False, "Email address is required."
        if not cls.EMAIL_PATTERN.match(clean):
            return False, "Please enter a valid email address (e.g., user@tbs.tt)"
        return True, "Valid"

    @classmethod
    def validate_phone(cls, phone: str) -> tuple[bool, str]:
        clean = phone.strip()
        if not clean:
            return False, "Phone number is required."
        if not cls.PHONE_PATTERN.match(clean):
            return False, "Phone number must be 7 to 15 digits (e.g., 868-776-2218)."
        return True, "Valid"

    @classmethod
    def validate_registration(
        cls,
        full_name: str,
        email: str,
        password: str,
        phone: str,
        address: str,
        national_id: str = "",
        require_national_id: bool = True,
    ) -> tuple[bool, str]:
        """ Validate common account fields and optional Customer National ID"""
        if not all([
            (full_name or "").strip(),
            (email or "").strip(),
            (password or "").strip(),
            (phone or "").strip(),
            (address or "").strip(),
        ]):
            return False, "All personal fields (Name, Email, Password, Phone, Address) are required."

        ok, msg = cls.validate_email(email)
        if not ok:
            return False, msg
        
        if len((password or "").strip()) < 6:
            return False, "Password must be at least 6 characters long."

        ok, msg = cls.validate_phone(phone)
        if not ok:
            return False, msg

        if require_national_id:
            clean_nid = (national_id or "").strip()
            if not clean_nid:
                return False, "National Identification Number is required."
            if len(clean_nid) < 5:
                return (
                    False, 
                    "National Identification Number must be at least 5 characters",
                )
            return True, "Valid"
    
    @classmethod
    def validate_driver_details(
        cls,
        license_plate: str,
        vehicle_model: str,
        license_number: str
    ) -> tuple[bool, str]:
        """ Enforces Trinidad and Tobago vehicle plate and driver license rules."""
        plate = (license_plate or "").strip().upper()
        model = (vehicle_model or "").strip()
        lic = (license_number or "").strip().upper()
        
        if not all([plate, model, lic]):
            return False, "License plate, vehicle model, and Driver's license number are required."
        
        if not cls.PLATE_PATTERN.match(plate):
            return False, "License plate must be 4 to 12 alphanumeric characters (e.g., TCD 1234)."

        if len(lic) < 4:
            return False, "Driver's license number must be at least 4 characters."
        return True, "Valid"
    
    @staticmethod
    def validate_location(
        name: str,
        city_town: str,
        street: str,
        area_code: str, 
        zone_str: str
    ) -> tuple[bool,str,int]:
        """ Validate location fields and parse tarrif zone into an integer"""
        if not all([
            name.strip(), 
            city_town.strip(), 
            street.strip(), 
            area_code.strip(), 
            zone_str.strip()
        ]):
            return False, "Location name, city/town, street, area code, and zone are required.", 0
        
        try:
            zone = int(zone_str)
            if zone < 1:
                return False, "Tariff zone must be a positive number (1 or greater).", 0
        except (ValueError, TypeError):
            return False, "Tariff zone must be a valid whole number e.g., 1, 2, 3.", 0
        return True, "Valid",zone

    @staticmethod
    def validate_booking_schedule(
        pickup_id: int | None,
        dropoff_id: int | None,
        trip_date_str: str,
        start_time_str: str,
        end_time_str: str,
    ) -> tuple[bool, str]:
        """ To verify if locations differ, formats match config.py, and pickup date is in the future"""
        if not pickup_id or not dropoff_id:
            return False, "Please select both a pickup and drop-off location."
        if pickup_id == dropoff_id:
            return False, "Pickup and drop-off locations must be different."
        
        try:
            trip_date = datetime.strptime(trip_date_str.strip(), config.DATE_FORMAT).date()
        except ValueError:
            return False, "Trip date must follow YYYY-MM-DD format (e.g., 2026-11-25)."
        
        try:
            start_time = datetime.strptime(start_time_str.strip(), config.TIME_FORMAT).time()
            end_time = datetime.strptime(end_time_str.strip(), config.TIME_FORMAT).time()
        except ValueError:
            return False, "Times must follow 24-hour HH:MM format (e.g., 14:30)."
        
        if end_time <= start_time:
            return False, "End time must be later than start time."
        
        start_dt = datetime.combine(trip_date, start_time)
        if start_dt <= datetime.now():
            return False, "Scheduled pickup date and time must be in the future."
        return True, "Valid"

    @staticmethod
    def parse_time(time_str: str) -> time:
        """ Convert a 24-hour HH:MM string into Python datetime.time object."""
        try:
            return datetime.strptime(time_str.strip(), config.TIME_FORMAT).time()
        except ValueError:
            raise ValueError(f"Time '{time_str}' does not match format {config.TIME_FORMAT}.")
