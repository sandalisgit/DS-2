"""
Banking Client (BC)
Customer-facing client for banking operations.
Phase 1: Connects to BAS server via Pyro5
"""
import Pyro5.api
import sys
import os
from typing import Optional

# Add shared directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'shared'))

from utils import format_currency


class BankingClient:
    """Banking Client - provides CLI interface for customers"""
    
    def __init__(self):
        """Initialize the client"""
        self.bas_server = None
        self.token: Optional[str] = None
        self.user_id: Optional[int] = None
        self.username: Optional[str] = None
    
    def connect(self):
        """Connect to the BAS server"""
        try:
            uri = "PYRO:banking.bas@localhost:9091"
            self.bas_server = Pyro5.api.Proxy(uri)
            # Test connection
            self.bas_server._pyroBind()
            print("[Client] Connected to Bank Application Server")
            return True
        except Exception as e:
            print(f"[Client] Failed to connect to server: {e}")
            print("[Client] Make sure the BAS server is running (python bas_server.py)")
            return False
    
    def login(self):
        """Handle user login"""
        print("\n" + "=" * 50)
        print("LOGIN")
        print("=" * 50)
        
        username = input("Username: ").strip()
        password = input("Password: ").strip()
        
        if not username or not password:
            print("❌ Username and password are required")
            return False
        
        try:
            result = self.bas_server.login(username, password)
            
            if result['success']:
                self.token = result['token']
                self.user_id = result['user_id']
                self.username = username
                print(f"\n✓ {result['message']}")
                return True
            else:
                print(f"\n❌ {result['message']}")
                return False
        except Exception as e:
            print(f"❌ Login error: {e}")
            return False
    
    def logout(self):
        """Handle user logout"""
        if not self.token:
            return
        
        try:
            result = self.bas_server.logout(self.token)
            if result['success']:
                print(f"\n✓ {result['message']}")
        except Exception as e:
            print(f"❌ Logout error: {e}")
        finally:
            self.token = None
            self.user_id = None
            self.username = None
    
    def view_balance(self):
        """View account balance"""
        print("\n" + "=" * 50)
        print("VIEW BALANCE")
        print("=" * 50)
        
        try:
            result = self.bas_server.get_balance(self.token)
            
            if result['success']:
                print(f"\n💰 Current Balance: {format_currency(result['balance'])}")
            else:
                print(f"\n❌ {result['message']}")
        except Exception as e:
            print(f"❌ Error retrieving balance: {e}")
    
    def submit_transfer(self):
        """Submit a money transfer"""
        print("\n" + "=" * 50)
        print("SUBMIT TRANSFER")
        print("=" * 50)
        
        try:
            # Get recipient ID
            recipient_input = input("Recipient Account ID: ").strip()
            if not recipient_input:
                print("❌ Recipient ID is required")
                return
            
            try:
                recipient_id = int(recipient_input)
            except ValueError:
                print("❌ Invalid recipient ID. Must be a number.")
                return
            
            # Get amount
            amount_input = input("Transfer Amount ($): ").strip()
            if not amount_input:
                print("❌ Amount is required")
                return
            
            try:
                amount = float(amount_input)
            except ValueError:
                print("❌ Invalid amount. Must be a number.")
                return
            
            # Get optional reference
            reference = input("Reference (optional): ").strip()
            
            # Confirm transfer
            print(f"\n⚠️  You are about to transfer {format_currency(amount)} to account {recipient_id}")
            confirm = input("Confirm? (yes/no): ").strip().lower()
            
            if confirm not in ['yes', 'y']:
                print("❌ Transfer cancelled")
                return
            
            # Submit transfer
            print("\nProcessing transfer...")
            result = self.bas_server.submit_transfer(self.token, recipient_id, amount, reference)
            
            if result['success']:
                print(f"\n✓ {result['message']}")
                print(f"   Transfer ID: {result['transfer_id']}")
                print(f"   Amount: {format_currency(amount)}")
                print(f"   Fee: {format_currency(result['fee'])}")
                print(f"   Total Deducted: {format_currency(result['total'])}")
                print(f"   New Balance: {format_currency(result['new_balance'])}")
                print(f"   Status: {result['status']}")
            else:
                print(f"\n❌ Transfer failed: {result['message']}")
        
        except Exception as e:
            print(f"❌ Transfer error: {e}")
    
    def check_transfer_status(self):
        """Check the status of a transfer"""
        print("\n" + "=" * 50)
        print("CHECK TRANSFER STATUS")
        print("=" * 50)
        
        try:
            transfer_id_input = input("Transfer ID: ").strip()
            if not transfer_id_input:
                print("❌ Transfer ID is required")
                return
            
            try:
                transfer_id = int(transfer_id_input)
            except ValueError:
                print("❌ Invalid transfer ID. Must be a number.")
                return
            
            result = self.bas_server.get_transfer_status(self.token, transfer_id)
            
            if result['success']:
                transfer = result['transfer']
                print(f"\n📋 Transfer Details:")
                print(f"   Transfer ID: {transfer['transfer_id']}")
                print(f"   From Account: {transfer['from_account']}")
                print(f"   To Account: {transfer['to_account']}")
                print(f"   Amount: {format_currency(transfer['amount'])}")
                print(f"   Fee: {format_currency(transfer['fee'])}")
                print(f"   Status: {transfer['status']}")
                print(f"   Reference: {transfer['reference'] or 'N/A'}")
                print(f"   Created: {transfer['created_at']}")
                if transfer['completed_at']:
                    print(f"   Completed: {transfer['completed_at']}")
            else:
                print(f"\n❌ {result['message']}")
        
        except Exception as e:
            print(f"❌ Error checking transfer status: {e}")
    
    def view_transfer_history(self):
        """View transfer history"""
        print("\n" + "=" * 50)
        print("TRANSFER HISTORY")
        print("=" * 50)
        
        try:
            result = self.bas_server.get_transfer_history(self.token, limit=20)
            
            if result['success']:
                transfers = result['transfers']
                if not transfers:
                    print("\nNo transfers found.")
                    return
                
                print(f"\n{result['message']}:\n")
                for t in transfers:
                    transfer_type = "📤 SENT" if t['type'] == 'sent' else "📥 RECEIVED"
                    print(f"{transfer_type} | ID: {t['transfer_id']}")
                    print(f"   From: {t['from_account']} → To: {t['to_account']}")
                    print(f"   Amount: {format_currency(t['amount'])} | Fee: {format_currency(t['fee'])}")
                    print(f"   Status: {t['status']} | Date: {t['created_at']}")
                    if t['reference']:
                        print(f"   Reference: {t['reference']}")
                    print()
            else:
                print(f"\n❌ {result['message']}")
        
        except Exception as e:
            print(f"❌ Error retrieving transfer history: {e}")
    
    def show_menu(self):
        """Display the main menu"""
        print("\n" + "=" * 50)
        print(f"BANKING SYSTEM - Welcome, {self.username}!")
        print("=" * 50)
        print("1. View Balance")
        print("2. Submit Transfer")
        print("3. Check Transfer Status")
        print("4. View Transfer History")
        print("5. Logout")
        print("6. Exit")
        print("=" * 50)
    
    def run(self):
        """Main client loop"""
        print("=" * 60)
        print("Banking Client (BC) - Phase 1")
        print("=" * 60)
        
        # Connect to server
        if not self.connect():
            return
        
        # Login
        print("\nPlease login to continue.")
        print("Demo accounts:")
        print("  - alice / alice_pass (Balance: $15,000)")
        print("  - bob / bob_pass (Balance: $25,000)")
        print("  - charlie / charlie_pass (Balance: $50,000)")
        
        login_success = False
        for attempt in range(3):
            if self.login():
                login_success = True
                break
            else:
                remaining = 2 - attempt
                if remaining > 0:
                    print(f"\nRemaining attempts: {remaining}")
        
        if not login_success:
            print("\n❌ Maximum login attempts reached. Exiting.")
            return
        
        # Main menu loop
        while True:
            self.show_menu()
            choice = input("\nSelect an option: ").strip()
            
            if choice == '1':
                self.view_balance()
            elif choice == '2':
                self.submit_transfer()
            elif choice == '3':
                self.check_transfer_status()
            elif choice == '4':
                self.view_transfer_history()
            elif choice == '5':
                self.logout()
                print("\nPlease login again to continue.")
                if not self.login():
                    break
            elif choice == '6':
                print("\nThank you for using our banking system!")
                self.logout()
                break
            else:
                print("\n❌ Invalid option. Please try again.")
            
            input("\nPress Enter to continue...")


def main():
    """Entry point"""
    client = BankingClient()
    try:
        client.run()
    except KeyboardInterrupt:
        print("\n\nExiting...")
        if client.token:
            client.logout()
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")


if __name__ == "__main__":
    main()
