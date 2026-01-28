"""
Bank Application Server (BAS) - Phase 2
Handles business logic for authentication, balance queries, and transfers.
Phase 2: Connects to BDB server for persistence
"""
import Pyro5.api
import Pyro5.server
from datetime import datetime
from typing import Dict, Optional, Tuple
import sys
import os

# Add shared directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'shared'))

from models import TransferStatus
from fee_calculator import FeeCalculator
from utils import generate_token, hash_password, verify_password, format_currency


@Pyro5.api.expose
class BankApplicationServer:
    """
    Bank Application Server - handles all banking operations.
    In Phase 2, delegates persistence to BDB server.
    """
    
    def __init__(self, bdb_uri: str = "PYRO:banking.bdb@localhost:9090"):
        """Initialize the BAS with connection to BDB"""
        self.bdb_uri = bdb_uri
        self.bdb_server = None
        self.active_sessions: Dict[str, Tuple[int, datetime]] = {}  # token -> (user_id, created_at)
        
        # Connect to BDB
        self._connect_to_bdb()
        
        print("[BAS] Bank Application Server initialized (Phase 2)")
    
    def _connect_to_bdb(self):
        """Connect to the BDB server"""
        try:
            self.bdb_server = Pyro5.api.Proxy(self.bdb_uri)
            # Test connection
            stats = self.bdb_server.get_statistics()
            print(f"[BAS] Connected to BDB server")
            print(f"[BAS] Database has {stats['total_users']} users and {stats['total_transfers']} transfers")
        except Exception as e:
            print(f"[BAS] ERROR: Failed to connect to BDB server: {e}")
            print(f"[BAS] Make sure BDB server is running on localhost:9090")
            raise
    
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
        
        user_id, _ = self.active_sessions[token]
        return True, user_id, ""
    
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
        
        # Hash password and validate with BDB
        password_hash = hash_password(password)
        user_id = self.bdb_server.validate_credentials(username, password_hash)
        
        if user_id is None:
            print(f"[BAS] Login failed: Invalid credentials")
            # Log failed attempt
            self.bdb_server.log_action(None, "LOGIN_FAILED", f"Username: {username}")
            return {
                'success': False,
                'token': None,
                'user_id': None,
                'message': 'Invalid username or password'
            }
        
        # Generate token
        token = generate_token()
        self.active_sessions[token] = (user_id, datetime.now())
        
        # Log successful login
        self.bdb_server.log_action(user_id, "LOGIN_SUCCESS", f"Username: {username}")
        
        print(f"[BAS] Login successful for user: {username} (ID: {user_id})")
        return {
            'success': True,
            'token': token,
            'user_id': user_id,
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
            user_id, _ = self.active_sessions[token]
            del self.active_sessions[token]
            
            # Log logout
            self.bdb_server.log_action(user_id, "LOGOUT", None)
            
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
        
        # Get balance from BDB
        balance = self.bdb_server.get_balance(user_id)
        
        if balance is None:
            return {'success': False, 'balance': None, 'message': 'User not found'}
        
        print(f"[BAS] Balance query for user {user_id}: ${balance:,.2f}")
        return {
            'success': True,
            'balance': balance,
            'message': f'Current balance: {format_currency(balance)}'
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
        sender_info = self.bdb_server.get_user_info(sender_id)
        if not sender_info:
            return self._transfer_error("Sender account not found")
        
        # Validate recipient exists
        recipient_info = self.bdb_server.get_user_info(recipient_id)
        if not recipient_info:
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
        sender_balance = sender_info['balance']
        if sender_balance < total_deduction:
            msg = (f"Insufficient funds. Required: {format_currency(total_deduction)} "
                   f"(Amount: {format_currency(amount)} + Fee: {format_currency(fee)}), "
                   f"Available: {format_currency(sender_balance)}")
            
            # Log failed transfer
            self.bdb_server.log_action(sender_id, "TRANSFER_FAILED", 
                                       f"Insufficient funds for ${amount:.2f} to {recipient_id}")
            
            return self._transfer_error(msg)
        
        # Create transfer record (PENDING initially)
        transfer_id = self.bdb_server.create_transfer(
            from_account=sender_id,
            to_account=recipient_id,
            amount=amount,
            fee=fee,
            status="PENDING",
            reference=reference if reference else None
        )
        
        if transfer_id is None:
            return self._transfer_error("Failed to create transfer record")
        
        # Process transfer transaction atomically in BDB
        success, error_msg = self.bdb_server.process_transfer_transaction(
            from_account=sender_id,
            to_account=recipient_id,
            amount=amount,
            fee=fee
        )
        
        if success:
            # Update transfer status to COMPLETED
            self.bdb_server.update_transfer_status(
                transfer_id=transfer_id,
                status="COMPLETED",
                completed_at=datetime.now().isoformat()
            )
            
            # Get new balance
            new_balance = self.bdb_server.get_balance(sender_id)
            
            # Log successful transfer
            self.bdb_server.log_action(sender_id, "TRANSFER_SUCCESS", 
                                       f"Transferred ${amount:.2f} to {recipient_id}, Transfer ID: {transfer_id}")
            
            print(f"[BAS] Transfer {transfer_id} completed: ${amount:.2f} from {sender_id} to {recipient_id}, fee: ${fee:.2f}")
            
            return {
                'success': True,
                'transfer_id': transfer_id,
                'fee': fee,
                'total': total_deduction,
                'status': TransferStatus.COMPLETED.value,
                'new_balance': new_balance,
                'message': f'Transfer successful! {format_currency(amount)} sent to account {recipient_id}. Fee: {format_currency(fee)}'
            }
        else:
            # Update transfer status to FAILED
            self.bdb_server.update_transfer_status(
                transfer_id=transfer_id,
                status="FAILED",
                error_message=error_msg
            )
            
            # Log failed transfer
            self.bdb_server.log_action(sender_id, "TRANSFER_FAILED", 
                                       f"Transaction error: {error_msg}")
            
            print(f"[BAS] Transfer {transfer_id} failed: {error_msg}")
            return self._transfer_error(f"Transfer failed: {error_msg}")
    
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
        
        # Get transfer from BDB
        transfer = self.bdb_server.get_transfer(transfer_id)
        
        if not transfer:
            return {'success': False, 'transfer': None, 'message': 'Transfer not found'}
        
        # Check authorization (user must be sender or recipient)
        if transfer['from_account'] != user_id and transfer['to_account'] != user_id:
            return {'success': False, 'transfer': None, 'message': 'Unauthorized to view this transfer'}
        
        # Format transfer details
        transfer_info = {
            'transfer_id': transfer['transfer_id'],
            'from_account': transfer['from_account'],
            'to_account': transfer['to_account'],
            'amount': transfer['amount'],
            'fee': transfer['fee'],
            'status': transfer['status'],
            'reference': transfer['reference'],
            'created_at': transfer['created_at'],
            'completed_at': transfer['completed_at']
        }
        
        print(f"[BAS] Transfer status query for {transfer_id}: {transfer['status']}")
        return {
            'success': True,
            'transfer': transfer_info,
            'message': f'Transfer status: {transfer["status"]}'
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
        
        # Get user's transfers from BDB
        transfers = self.bdb_server.get_user_transfers(user_id, limit)
        
        # Format transfers
        transfers_list = []
        for t in transfers:
            transfers_list.append({
                'transfer_id': t['transfer_id'],
                'from_account': t['from_account'],
                'to_account': t['to_account'],
                'amount': t['amount'],
                'fee': t['fee'],
                'status': t['status'],
                'reference': t['reference'],
                'created_at': t['created_at'],
                'type': 'sent' if t['from_account'] == user_id else 'received'
            })
        
        return {
            'success': True,
            'transfers': transfers_list,
            'message': f'Found {len(transfers_list)} transfer(s)'
        }


def main():
    """Start the BAS server"""
    print("=" * 60)
    print("Bank Application Server (BAS) - Phase 2")
    print("=" * 60)
    print("\nNOTE: Make sure BDB server is running first on localhost:9090")
    print()
    
    try:
        # Create server instance
        bas_server = BankApplicationServer()
        
        # Start Pyro5 daemon
        daemon = Pyro5.server.Daemon(host="localhost", port=9091)
        uri = daemon.register(bas_server, "banking.bas")
        
        print(f"\n[BAS] Server ready. URI: {uri}")
        print(f"[BAS] Listening on localhost:9091")
        print("\nPress Ctrl+C to stop the server\n")
        
        daemon.requestLoop()
    except KeyboardInterrupt:
        print("\n[BAS] Server shutting down...")
    except Exception as e:
        print(f"\n[BAS] Fatal error: {e}")
        print("\nMake sure:")
        print("  1. BDB server is running: python bdb_server.py")
        print("  2. Port 9090 is accessible")


if __name__ == "__main__":
    main()
