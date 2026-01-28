"""
Bank Database Server (BDB)
Manages all persistent data using SQLite.
Phase 2: Three-tier architecture
"""
import Pyro5.api
import Pyro5.server
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Tuple
import os
import sys

# Add shared directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'shared'))


@Pyro5.api.expose
class BankDatabaseServer:
    """
    Bank Database Server - handles all data persistence operations.
    Uses SQLite for storage.
    """
    
    def __init__(self, db_path: str = "bank_system.db"):
        """Initialize the database server"""
        self.db_path = db_path
        self._initialize_database()
        self._create_mock_users()
        print("[BDB] Bank Database Server initialized")
        print(f"[BDB] Database: {os.path.abspath(self.db_path)}")
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get a new database connection"""
        conn = sqlite3.Connection(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        return conn
    
    def _initialize_database(self):
        """Create tables if they don't exist"""
        schema_file = os.path.join(os.path.dirname(__file__), 'database_schema.sql')
        
        with open(schema_file, 'r') as f:
            schema_sql = f.read()
        
        conn = self._get_connection()
        try:
            conn.executescript(schema_sql)
            conn.commit()
            print("[BDB] Database schema initialized")
        except Exception as e:
            print(f"[BDB] Error initializing schema: {e}")
            raise
        finally:
            conn.close()
    
    def _create_mock_users(self):
        """Create mock users if database is empty"""
        conn = self._get_connection()
        try:
            cursor = conn.execute("SELECT COUNT(*) as count FROM users")
            count = cursor.fetchone()['count']
            
            if count == 0:
                # Import here to avoid circular dependency
                from utils import hash_password
                
                mock_users = [
                    (1001, "alice", hash_password("alice_pass"), 15000.00),
                    (1002, "bob", hash_password("bob_pass"), 25000.00),
                    (1003, "charlie", hash_password("charlie_pass"), 50000.00),
                ]
                
                for user_id, username, password_hash, balance in mock_users:
                    conn.execute(
                        "INSERT INTO users (user_id, username, password_hash, balance) VALUES (?, ?, ?, ?)",
                        (user_id, username, password_hash, balance)
                    )
                    print(f"[BDB] Created user: {username} (ID: {user_id}) with balance ${balance:,.2f}")
                
                conn.commit()
                print(f"[BDB] Created {len(mock_users)} mock users")
        except Exception as e:
            print(f"[BDB] Error creating mock users: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    # ===== User Operations =====
    
    def validate_credentials(self, username: str, password_hash: str) -> Optional[int]:
        """
        Validate user credentials.
        
        Args:
            username: The username
            password_hash: The hashed password
            
        Returns:
            user_id if valid, None otherwise
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "SELECT user_id FROM users WHERE username = ? AND password_hash = ?",
                (username, password_hash)
            )
            row = cursor.fetchone()
            if row:
                user_id = row['user_id']
                print(f"[BDB] Credentials validated for user {username} (ID: {user_id})")
                return user_id
            else:
                print(f"[BDB] Invalid credentials for username: {username}")
                return None
        finally:
            conn.close()
    
    def get_user_info(self, user_id: int) -> Optional[Dict]:
        """Get user information"""
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "SELECT user_id, username, balance, created_at FROM users WHERE user_id = ?",
                (user_id,)
            )
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        finally:
            conn.close()
    
    def get_balance(self, user_id: int) -> Optional[float]:
        """Get user's current balance"""
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "SELECT balance FROM users WHERE user_id = ?",
                (user_id,)
            )
            row = cursor.fetchone()
            if row:
                balance = row['balance']
                print(f"[BDB] Balance query for user {user_id}: ${balance:,.2f}")
                return balance
            return None
        finally:
            conn.close()
    
    def update_balance(self, user_id: int, new_balance: float) -> bool:
        """Update user's balance"""
        conn = self._get_connection()
        try:
            conn.execute(
                "UPDATE users SET balance = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?",
                (new_balance, user_id)
            )
            conn.commit()
            print(f"[BDB] Updated balance for user {user_id}: ${new_balance:,.2f}")
            return True
        except Exception as e:
            print(f"[BDB] Error updating balance: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def process_transfer_transaction(self, from_account: int, to_account: int, amount: float, fee: float) -> Tuple[bool, str]:
        """
        Process a transfer transaction atomically.
        Updates both account balances within a transaction.
        
        Returns:
            tuple: (success, error_message)
        """
        conn = self._get_connection()
        try:
            # Begin transaction
            conn.execute("BEGIN TRANSACTION")
            
            # Get sender balance
            cursor = conn.execute("SELECT balance FROM users WHERE user_id = ?", (from_account,))
            row = cursor.fetchone()
            if not row:
                conn.rollback()
                return False, "Sender account not found"
            
            sender_balance = row['balance']
            total_deduction = amount + fee
            
            if sender_balance < total_deduction:
                conn.rollback()
                return False, f"Insufficient funds: have ${sender_balance:.2f}, need ${total_deduction:.2f}"
            
            # Get recipient balance
            cursor = conn.execute("SELECT balance FROM users WHERE user_id = ?", (to_account,))
            row = cursor.fetchone()
            if not row:
                conn.rollback()
                return False, "Recipient account not found"
            
            recipient_balance = row['balance']
            
            # Update balances
            new_sender_balance = round(sender_balance - total_deduction, 2)
            new_recipient_balance = round(recipient_balance + amount, 2)
            
            conn.execute(
                "UPDATE users SET balance = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?",
                (new_sender_balance, from_account)
            )
            
            conn.execute(
                "UPDATE users SET balance = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?",
                (new_recipient_balance, to_account)
            )
            
            # Commit transaction
            conn.commit()
            print(f"[BDB] Transfer transaction completed: ${amount:.2f} from {from_account} to {to_account}")
            return True, ""
            
        except Exception as e:
            conn.rollback()
            error_msg = f"Transaction failed: {str(e)}"
            print(f"[BDB] {error_msg}")
            return False, error_msg
        finally:
            conn.close()
    
    # ===== Transfer Operations =====
    
    def create_transfer(self, from_account: int, to_account: int, amount: float, fee: float, 
                       status: str, reference: Optional[str] = None) -> Optional[int]:
        """Create a new transfer record"""
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                """INSERT INTO transfers 
                   (from_account, to_account, amount, fee, status, reference, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
                (from_account, to_account, amount, fee, status, reference)
            )
            transfer_id = cursor.lastrowid
            conn.commit()
            print(f"[BDB] Created transfer record: ID={transfer_id}, Status={status}")
            return transfer_id
        except Exception as e:
            print(f"[BDB] Error creating transfer: {e}")
            conn.rollback()
            return None
        finally:
            conn.close()
    
    def update_transfer_status(self, transfer_id: int, status: str, 
                              completed_at: Optional[str] = None, 
                              error_message: Optional[str] = None) -> bool:
        """Update transfer status"""
        conn = self._get_connection()
        try:
            conn.execute(
                """UPDATE transfers 
                   SET status = ?, completed_at = ?, error_message = ?
                   WHERE transfer_id = ?""",
                (status, completed_at, error_message, transfer_id)
            )
            conn.commit()
            print(f"[BDB] Updated transfer {transfer_id} status to {status}")
            return True
        except Exception as e:
            print(f"[BDB] Error updating transfer status: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def get_transfer(self, transfer_id: int) -> Optional[Dict]:
        """Get transfer details"""
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                """SELECT transfer_id, from_account, to_account, amount, fee, status, 
                          reference, error_message, created_at, completed_at
                   FROM transfers WHERE transfer_id = ?""",
                (transfer_id,)
            )
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        finally:
            conn.close()
    
    def get_user_transfers(self, user_id: int, limit: int = 10) -> List[Dict]:
        """Get transfers for a user (sent or received)"""
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                """SELECT transfer_id, from_account, to_account, amount, fee, status, 
                          reference, created_at, completed_at
                   FROM transfers 
                   WHERE from_account = ? OR to_account = ?
                   ORDER BY created_at DESC
                   LIMIT ?""",
                (user_id, user_id, limit)
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
    
    # ===== Audit Operations =====
    
    def log_action(self, user_id: Optional[int], action: str, details: Optional[str] = None) -> bool:
        """Log an action to the audit log"""
        conn = self._get_connection()
        try:
            conn.execute(
                "INSERT INTO audit_log (user_id, action, details, timestamp) VALUES (?, ?, ?, CURRENT_TIMESTAMP)",
                (user_id, action, details)
            )
            conn.commit()
            return True
        except Exception as e:
            print(f"[BDB] Error logging action: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def get_audit_logs(self, user_id: Optional[int] = None, limit: int = 50) -> List[Dict]:
        """Get audit logs"""
        conn = self._get_connection()
        try:
            if user_id is not None:
                cursor = conn.execute(
                    "SELECT * FROM audit_log WHERE user_id = ? ORDER BY timestamp DESC LIMIT ?",
                    (user_id, limit)
                )
            else:
                cursor = conn.execute(
                    "SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT ?",
                    (limit,)
                )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
    
    # ===== Utility Operations =====
    
    def get_statistics(self) -> Dict:
        """Get database statistics"""
        conn = self._get_connection()
        try:
            stats = {}
            
            # User count
            cursor = conn.execute("SELECT COUNT(*) as count FROM users")
            stats['total_users'] = cursor.fetchone()['count']
            
            # Transfer count
            cursor = conn.execute("SELECT COUNT(*) as count FROM transfers")
            stats['total_transfers'] = cursor.fetchone()['count']
            
            # Completed transfers
            cursor = conn.execute("SELECT COUNT(*) as count FROM transfers WHERE status = 'COMPLETED'")
            stats['completed_transfers'] = cursor.fetchone()['count']
            
            # Total volume
            cursor = conn.execute("SELECT SUM(amount) as total FROM transfers WHERE status = 'COMPLETED'")
            row = cursor.fetchone()
            stats['total_volume'] = row['total'] if row['total'] else 0.0
            
            # Total fees collected
            cursor = conn.execute("SELECT SUM(fee) as total FROM transfers WHERE status = 'COMPLETED'")
            row = cursor.fetchone()
            stats['total_fees'] = row['total'] if row['total'] else 0.0
            
            return stats
        finally:
            conn.close()


def main():
    """Start the BDB server"""
    print("=" * 60)
    print("Bank Database Server (BDB) - Phase 2")
    print("=" * 60)
    
    # Create server instance
    bdb_server = BankDatabaseServer()
    
    # Print statistics
    stats = bdb_server.get_statistics()
    print(f"\n[BDB] Database Statistics:")
    print(f"  - Users: {stats['total_users']}")
    print(f"  - Transfers: {stats['total_transfers']}")
    print(f"  - Completed: {stats['completed_transfers']}")
    print(f"  - Total Volume: ${stats['total_volume']:,.2f}")
    print(f"  - Total Fees: ${stats['total_fees']:,.2f}")
    
    # Start Pyro5 daemon
    daemon = Pyro5.server.Daemon(host="localhost", port=9090)
    uri = daemon.register(bdb_server, "banking.bdb")
    
    print(f"\n[BDB] Server ready. URI: {uri}")
    print(f"[BDB] Listening on localhost:9090")
    print("\nPress Ctrl+C to stop the server\n")
    
    try:
        daemon.requestLoop()
    except KeyboardInterrupt:
        print("\n[BDB] Server shutting down...")


if __name__ == "__main__":
    main()
