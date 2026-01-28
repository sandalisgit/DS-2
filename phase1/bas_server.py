"""
Bank Application Server (BAS)
Handles business logic for authentication, balance queries, and transfers.
Phase 1: Uses in-memory storage
"""
import Pyro5.api
import Pyro5.server
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import sys
import os

# Add shared directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'shared'))

from models import User, Transfer, TransferStatus, AuthToken
from fee_calculator import FeeCalculator
from utils import generate_token, hash_password, verify_password, format_currency


@Pyro5.api.expose
class BankApplicationServer:
    """
    Bank Application Server - handles all banking operations.
    In Phase 1, maintains state in-memory.
    """
    
    def __init__(self):
        """Initialize the BAS with mock data"""
        # Storage dictionaries
        self.users: Dict[int, User] = {}
        self.active_sessions: Dict[str, AuthToken] = {}  # token -> AuthToken
        self.transfers: Dict[int, Transfer] = {}
        self.transfer_counter = 1000  # Start transfer IDs from 1000
        
        # Initialize mock users
        self._initialize_mock_data()
        
        print("[BAS] Bank Application Server initialized")
        print(f"[BAS] Mock users created: {len(self.users)}")
    
    def _initialize_mock_data(self):
        """Create mock users for testing"""
        mock_users = [
            User(
                user_id=1001,
                username="alice",
                password_hash=hash_password("alice_pass"),
                balance=15000.00
            ),
            User(
                user_id=1002,
                username="bob",
                password_hash=hash_password("bob_pass"),
                balance=25000.00
            ),
            User(
                user_id=1003,
                username="charlie",
                password_hash=hash_password("charlie_pass"),
                balance=50000.00
            )
        ]
        
        for user in mock_users:
            self.users[user.user_id] = user
            print(f"[BAS] Created user: {user.username} (ID: {user.user_id}) with balance ${user.balance:,.2f}")
    
    def _get_user_by_username(self, username: str) -> Optional[User]:
        """Find a user by username"""
        for user in self.users.values():
            if user.username == username:
                return user
        return None
    
    def _validate_token(self, token: str) -> Tuple[bool, Optional[int], str]:
        """
        Validate an authentication token.
        
        Returns:
            tuple: (is_valid, user_id, error_message)
        """
        if not token:
            return False, None, "Token is required"
        
        if token not in self.active_sessions:
            return False, None, "Invalid or expired token"
        
        auth_token = self.active_sessions[token]
        return True, auth_token.user_id, ""
    
    # ===== Authentication Operations =====
    
    def login(self, username: str, password: str) -> dict:
        """
        Authenticate a user and create a session.
        
        Args:
            username: The username
            password: The password
            
        Returns:
            dict with 'success', 'token' (if success), 'user_id', 'message'
        """
        print(f"[BAS] Login attempt for user: {username}")
        
        # Find user
        user = self._get_user_by_username(username)
        if not user:
            print(f"[BAS] Login failed: User not found")
            return {
                'success': False,
                'token': None,
                'user_id': None,
                'message': 'Invalid username or password'
            }
        
        # Verify password
        if not verify_password(password, user.password_hash):
            print(f"[BAS] Login failed: Invalid password")
            return {
                'success': False,
                'token': None,
                'user_id': None,
                'message': 'Invalid username or password'
            }
        
        # Generate token
        token = generate_token()
        auth_token = AuthToken(token=token, user_id=user.user_id)
        self.active_sessions[token] = auth_token
        
        print(f"[BAS] Login successful for user: {username} (ID: {user.user_id})")
        return {
            'success': True,
            'token': token,
            'user_id': user.user_id,
            'message': f'Welcome, {username}!'
        }
    
    def logout(self, token: str) -> dict:
        """
        End a user session.
        
        Args:
            token: The authentication token
            
        Returns:
            dict with 'success' and 'message'
        """
        if token in self.active_sessions:
            user_id = self.active_sessions[token].user_id
            del self.active_sessions[token]
            print(f"[BAS] User {user_id} logged out")
            return {'success': True, 'message': 'Logged out successfully'}
        
        return {'success': False, 'message': 'Invalid token'}
    
    # ===== Balance Operations =====
    
    def get_balance(self, token: str) -> dict:
        """
        Get the current balance for the authenticated user.
        
        Args:
            token: The authentication token
            
        Returns:
            dict with 'success', 'balance', 'message'
        """
        # Validate token
        is_valid, user_id, error_msg = self._validate_token(token)
        if not is_valid:
            return {'success': False, 'balance': None, 'message': error_msg}
        
        # Get balance
        user = self.users.get(user_id)
        if not user:
            return {'success': False, 'balance': None, 'message': 'User not found'}
        
        print(f"[BAS] Balance query for user {user_id}: ${user.balance:,.2f}")
        return {
            'success': True,
            'balance': user.balance,
            'message': f'Current balance: {format_currency(user.balance)}'
        }
    
    # ===== Transfer Operations =====
    
    def submit_transfer(self, token: str, recipient_id: int, amount: float, reference: str = "") -> dict:
        """
        Submit a transfer request.
        
        Args:
            token: The authentication token
            recipient_id: The recipient's user ID
            amount: The transfer amount
            reference: Optional reference message
            
        Returns:
            dict with 'success', 'transfer_id', 'fee', 'total', 'status', 'message'
        """
        print(f"[BAS] Transfer request: to={recipient_id}, amount=${amount:.2f}")
        
        # Validate token
        is_valid, sender_id, error_msg = self._validate_token(token)
        if not is_valid:
            return self._transfer_error(error_msg)
        
        # Validate sender exists
        sender = self.users.get(sender_id)
        if not sender:
            return self._transfer_error("Sender account not found")
        
        # Validate recipient exists
        recipient = self.users.get(recipient_id)
        if not recipient:
            return self._transfer_error("Recipient account not found")
        
        # Validate not transferring to self
        if sender_id == recipient_id:
            return self._transfer_error("Cannot transfer to your own account")
        
        # Validate amount
        if amount <= 0:
            return self._transfer_error("Transfer amount must be positive")
        
        if round(amount, 2) != amount:
            return self._transfer_error("Amount must have at most 2 decimal places")
        
        # Calculate fee
        try:
            fee = FeeCalculator.calculate_fee(amount)
        except ValueError as e:
            return self._transfer_error(str(e))
        
        total_deduction = amount + fee
        
        # Check sufficient balance
        if sender.balance < total_deduction:
            msg = (f"Insufficient funds. Required: {format_currency(total_deduction)} "
                   f"(Amount: {format_currency(amount)} + Fee: {format_currency(fee)}), "
                   f"Available: {format_currency(sender.balance)}")
            return self._transfer_error(msg)
        
        # Process transfer (atomically update both accounts)
        try:
            # Deduct from sender
            sender.balance -= total_deduction
            sender.balance = round(sender.balance, 2)
            
            # Add to recipient
            recipient.balance += amount
            recipient.balance = round(recipient.balance, 2)
            
            # Create transfer record
            transfer_id = self.transfer_counter
            self.transfer_counter += 1
            
            transfer = Transfer(
                transfer_id=transfer_id,
                from_account=sender_id,
                to_account=recipient_id,
                amount=amount,
                fee=fee,
                status=TransferStatus.COMPLETED,
                reference=reference if reference else None,
                completed_at=datetime.now()
            )
            
            self.transfers[transfer_id] = transfer
            
            print(f"[BAS] Transfer {transfer_id} completed: ${amount:.2f} from {sender_id} to {recipient_id}, fee: ${fee:.2f}")
            
            return {
                'success': True,
                'transfer_id': transfer_id,
                'fee': fee,
                'total': total_deduction,
                'status': TransferStatus.COMPLETED.value,
                'new_balance': sender.balance,
                'message': f'Transfer successful! {format_currency(amount)} sent to account {recipient_id}. Fee: {format_currency(fee)}'
            }
            
        except Exception as e:
            # Rollback would happen here in a real system
            print(f"[BAS] Transfer error: {str(e)}")
            return self._transfer_error(f"Transfer failed: {str(e)}")
    
    def _transfer_error(self, message: str) -> dict:
        """Helper to create a failed transfer response"""
        return {
            'success': False,
            'transfer_id': None,
            'fee': None,
            'total': None,
            'status': TransferStatus.FAILED.value,
            'message': message
        }
    
    def get_transfer_status(self, token: str, transfer_id: int) -> dict:
        """
        Query the status of a transfer.
        
        Args:
            token: The authentication token
            transfer_id: The transfer ID to query
            
        Returns:
            dict with 'success', 'transfer', 'message'
        """
        # Validate token
        is_valid, user_id, error_msg = self._validate_token(token)
        if not is_valid:
            return {'success': False, 'transfer': None, 'message': error_msg}
        
        # Get transfer
        transfer = self.transfers.get(transfer_id)
        if not transfer:
            return {'success': False, 'transfer': None, 'message': 'Transfer not found'}
        
        # Check authorization (user must be sender or recipient)
        if transfer.from_account != user_id and transfer.to_account != user_id:
            return {'success': False, 'transfer': None, 'message': 'Unauthorized to view this transfer'}
        
        # Return transfer details
        transfer_info = {
            'transfer_id': transfer.transfer_id,
            'from_account': transfer.from_account,
            'to_account': transfer.to_account,
            'amount': transfer.amount,
            'fee': transfer.fee,
            'status': transfer.status.value,
            'reference': transfer.reference,
            'created_at': transfer.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            'completed_at': transfer.completed_at.strftime("%Y-%m-%d %H:%M:%S") if transfer.completed_at else None
        }
        
        print(f"[BAS] Transfer status query for {transfer_id}: {transfer.status.value}")
        return {
            'success': True,
            'transfer': transfer_info,
            'message': f'Transfer status: {transfer.status.value}'
        }
    
    def get_transfer_history(self, token: str, limit: int = 10) -> dict:
        """
        Get transfer history for the authenticated user.
        
        Args:
            token: The authentication token
            limit: Maximum number of transfers to return
            
        Returns:
            dict with 'success', 'transfers', 'message'
        """
        # Validate token
        is_valid, user_id, error_msg = self._validate_token(token)
        if not is_valid:
            return {'success': False, 'transfers': [], 'message': error_msg}
        
        # Get user's transfers
        user_transfers = [
            t for t in self.transfers.values()
            if t.from_account == user_id or t.to_account == user_id
        ]
        
        # Sort by created_at (most recent first)
        user_transfers.sort(key=lambda t: t.created_at, reverse=True)
        
        # Limit results
        user_transfers = user_transfers[:limit]
        
        # Format transfers
        transfers_list = []
        for t in user_transfers:
            transfers_list.append({
                'transfer_id': t.transfer_id,
                'from_account': t.from_account,
                'to_account': t.to_account,
                'amount': t.amount,
                'fee': t.fee,
                'status': t.status.value,
                'reference': t.reference,
                'created_at': t.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                'type': 'sent' if t.from_account == user_id else 'received'
            })
        
        return {
            'success': True,
            'transfers': transfers_list,
            'message': f'Found {len(transfers_list)} transfer(s)'
        }


def main():
    """Start the BAS server"""
    print("=" * 60)
    print("Bank Application Server (BAS) - Phase 1")
    print("=" * 60)
    
    # Create server instance
    bas_server = BankApplicationServer()
    
    # Start Pyro5 daemon
    daemon = Pyro5.server.Daemon(host="localhost", port=9091)
    uri = daemon.register(bas_server, "banking.bas")
    
    print(f"\n[BAS] Server ready. URI: {uri}")
    print(f"[BAS] Listening on localhost:9091")
    print("\nPress Ctrl+C to stop the server\n")
    
    try:
        daemon.requestLoop()
    except KeyboardInterrupt:
        print("\n[BAS] Server shutting down...")


if __name__ == "__main__":
    main()
