"""
Utility functions for the Banking Transfer System
"""
import hashlib
import uuid
from datetime import datetime
from typing import Optional


def generate_token() -> str:
    """Generate a unique authentication token"""
    return str(uuid.uuid4())


def hash_password(password: str) -> str:
    """
    Hash a password using SHA-256.
    Note: In production, use bcrypt or argon2 instead.
    """
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash"""
    return hash_password(password) == password_hash


def format_currency(amount: float) -> str:
    """Format an amount as currency"""
    return f"${amount:,.2f}"


def format_datetime(dt: Optional[datetime]) -> str:
    """Format a datetime object"""
    if dt is None:
        return "N/A"
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def validate_amount(amount: float) -> tuple[bool, str]:
    """
    Validate a transfer amount.
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if amount <= 0:
        return False, "Amount must be positive"
    
    if amount > 1_000_000:  # Set a reasonable upper limit
        return False, "Amount exceeds maximum limit of $1,000,000"
    
    # Check for reasonable decimal places (cents)
    if round(amount, 2) != amount:
        return False, "Amount must have at most 2 decimal places"
    
    return True, ""


def validate_username(username: str) -> tuple[bool, str]:
    """
    Validate a username.
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not username:
        return False, "Username cannot be empty"
    
    if len(username) < 3:
        return False, "Username must be at least 3 characters"
    
    if len(username) > 20:
        return False, "Username must be at most 20 characters"
    
    if not username.isalnum():
        return False, "Username must contain only letters and numbers"
    
    return True, ""
