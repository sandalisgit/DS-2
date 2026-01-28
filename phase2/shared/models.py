"""
Data models for the Banking Transfer System
"""
from enum import Enum
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional


class TransferStatus(Enum):
    """Status of a transfer transaction"""
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass
class User:
    """Represents a bank account user"""
    user_id: int
    username: str
    password_hash: str  # In production, use proper hashing (bcrypt, etc.)
    balance: float
    created_at: datetime = field(default_factory=datetime.now)
    
    def __repr__(self):
        return f"User(id={self.user_id}, username='{self.username}', balance=${self.balance:.2f})"


@dataclass
class Transfer:
    """Represents a money transfer transaction"""
    transfer_id: int
    from_account: int
    to_account: int
    amount: float
    fee: float
    status: TransferStatus
    reference: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    def __repr__(self):
        return (f"Transfer(id={self.transfer_id}, from={self.from_account}, "
                f"to={self.to_account}, amount=${self.amount:.2f}, "
                f"fee=${self.fee:.2f}, status={self.status.value})")


@dataclass
class AuthToken:
    """Represents an authentication token"""
    token: str
    user_id: int
    created_at: datetime = field(default_factory=datetime.now)
    
    def __repr__(self):
        return f"AuthToken(token={self.token[:8]}..., user_id={self.user_id})"
