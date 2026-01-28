"""
Automated test script for Phase 2 Banking System (Three-tier)
Tests all key functionality without manual interaction
"""
import Pyro5.api
import sys
import os
import time
import subprocess

# Add shared directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'shared'))

from utils import format_currency


class Phase2Tester:
    """Automated testing for Phase 2 banking system"""
    
    def __init__(self):
        self.bas_server = None
        self.test_results = []
        self.bdb_process = None
        self.bas_process = None
    
    def start_servers(self):
        """Start BDB and BAS servers"""
        print("Starting servers...")
        print()
        
        # Start BDB server
        print("[1/2] Starting BDB Server...")
        if os.name == 'nt':  # Windows
            self.bdb_process = subprocess.Popen(
                ['python', 'bdb_server.py'],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
        else:
            self.bdb_process = subprocess.Popen(
                ['python', 'bdb_server.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
        
        time.sleep(3)  # Wait for BDB to initialize
        
        # Start BAS server
        print("[2/2] Starting BAS Server...")
        if os.name == 'nt':  # Windows
            self.bas_process = subprocess.Popen(
                ['python', 'bas_server.py'],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
        else:
            self.bas_process = subprocess.Popen(
                ['python', 'bas_server.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
        
        time.sleep(3)  # Wait for BAS to initialize
        print()
    
    def stop_servers(self):
        """Stop both servers"""
        print("\nStopping servers...")
        
        if self.bas_process:
            self.bas_process.terminate()
            try:
                self.bas_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.bas_process.kill()
            print("  BAS Server stopped")
        
        if self.bdb_process:
            self.bdb_process.terminate()
            try:
                self.bdb_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.bdb_process.kill()
            print("  BDB Server stopped")
    
    def connect(self):
        """Connect to the BAS server"""
        try:
            uri = "PYRO:banking.bas@localhost:9091"
            self.bas_server = Pyro5.api.Proxy(uri)
            self.bas_server._pyroBind()
            print("✓ Connected to BAS Server\n")
            return True
        except Exception as e:
            print(f"✗ Failed to connect: {e}")
            return False
    
    def run_tests(self):
        """Run all Phase 2 tests"""
        print("=" * 60)
        print("PHASE 2 - THREE-TIER BANKING SYSTEM TEST")
        print("=" * 60)
        print()
        
        # Test login
        print("TEST 1: Authentication with Persistent Storage")
        print("-" * 60)
        result = self.bas_server.login("charlie", "charlie_pass")
        if result['success']:
            token = result['token']
            print(f"✓ Login successful (User ID: {result['user_id']})")
            self.test_results.append(("Authentication", "PASS"))
        else:
            print(f"✗ Login failed")
            self.test_results.append(("Authentication", "FAIL"))
            return
        
        # Test balance
        print("\nTEST 2: Balance Query from Database")
        print("-" * 60)
        result = self.bas_server.get_balance(token)
        if result['success']:
            initial_balance = result['balance']
            print(f"✓ Balance retrieved: {format_currency(initial_balance)}")
            self.test_results.append(("Balance Query", "PASS"))
        else:
            print(f"✗ Balance query failed")
            self.test_results.append(("Balance Query", "FAIL"))
            return
        
        # Test transfer (persisted to database)
        print("\nTEST 3: Transfer with Database Persistence")
        print("-" * 60)
        result = self.bas_server.submit_transfer(token, 1002, 5000.00, "Phase 2 Test Transfer")
        if result['success']:
            transfer_id = result['transfer_id']
            print(f"✓ Transfer successful (ID: {transfer_id})")
            print(f"  Amount: {format_currency(5000.00)}")
            print(f"  Fee: {format_currency(result['fee'])}")
            print(f"  New Balance: {format_currency(result['new_balance'])}")
            self.test_results.append(("Persistent Transfer", "PASS"))
        else:
            print(f"✗ Transfer failed: {result['message']}")
            self.test_results.append(("Persistent Transfer", "FAIL"))
            transfer_id = None
        
        # Test transfer status query
        if transfer_id:
            print("\nTEST 4: Transfer Status from Database")
            print("-" * 60)
            result = self.bas_server.get_transfer_status(token, transfer_id)
            if result['success']:
                transfer = result['transfer']
                print(f"✓ Transfer status retrieved from database")
                print(f"  Status: {transfer['status']}")
                print(f"  Created: {transfer['created_at']}")
                self.test_results.append(("Status Query", "PASS"))
            else:
                print(f"✗ Status query failed")
                self.test_results.append(("Status Query", "FAIL"))
        
        # Test transfer history
        print("\nTEST 5: Transfer History from Database")
        print("-" * 60)
        result = self.bas_server.get_transfer_history(token, limit=5)
        if result['success']:
            transfers = result['transfers']
            print(f"✓ Retrieved {len(transfers)} transfer(s) from database")
            self.test_results.append(("Transfer History", "PASS"))
        else:
            print(f"✗ History query failed")
            self.test_results.append(("Transfer History", "FAIL"))
        
        # Test logout
        print("\nTEST 6: Logout")
        print("-" * 60)
        result = self.bas_server.logout(token)
        if result['success']:
            print(f"✓ Logout successful")
            self.test_results.append(("Logout", "PASS"))
        else:
            print(f"✗ Logout failed")
            self.test_results.append(("Logout", "FAIL"))
        
        # Test data persistence (login again)
        print("\nTEST 7: Data Persistence Verification")
        print("-" * 60)
        result = self.bas_server.login("charlie", "charlie_pass")
        if result['success']:
            token2 = result['token']
            result = self.bas_server.get_balance(token2)
            if result['success']:
                new_balance = result['balance']
                expected = initial_balance - 5012.50  # 5000 + 12.50 fee
                if abs(new_balance - expected) < 0.01:
                    print(f"✓ Balance correctly persisted: {format_currency(new_balance)}")
                    self.test_results.append(("Data Persistence", "PASS"))
                else:
                    print(f"✗ Balance mismatch (expected: {format_currency(expected)}, got: {format_currency(new_balance)})")
                    self.test_results.append(("Data Persistence", "FAIL"))
            self.bas_server.logout(token2)
        else:
            print(f"✗ Re-login failed")
            self.test_results.append(("Data Persistence", "FAIL"))
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        
        passed = sum(1 for _, result in self.test_results if result == "PASS")
        total = len(self.test_results)
        
        print(f"\nTotal Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total*100):.1f}%\n")
        
        if total - passed > 0:
            print("Failed Tests:")
            for test_name, result in self.test_results:
                if result == "FAIL":
                    print(f"  ✗ {test_name}")
        
        print("\n" + "=" * 60)
        if passed == total:
            print("🎉 ALL PHASE 2 TESTS PASSED!")
            print("Three-tier architecture working correctly!")
        else:
            print("⚠️  SOME TESTS FAILED")
        print("=" * 60)
    
    def run(self):
        """Main test execution"""
        try:
            self.start_servers()
            
            if not self.connect():
                print("\n✗ Cannot connect to servers")
                return
            
            self.run_tests()
            self.print_summary()
            
        except KeyboardInterrupt:
            print("\n\nTest interrupted by user")
        except Exception as e:
            print(f"\n✗ Test error: {e}")
        finally:
            self.stop_servers()


if __name__ == "__main__":
    tester = Phase2Tester()
    tester.run()
