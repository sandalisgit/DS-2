"""
Automated test script for Phase 1 Banking System
Tests all key functionality without manual interaction
"""
import Pyro5.api
import sys
import os

# Add shared directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'shared'))

from utils import format_currency


class BankingSystemTester:
    """Automated testing for the banking system"""
    
    def __init__(self):
        self.bas_server = None
        self.test_results = []
    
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
    
    def test_login(self):
        """Test user authentication"""
        print("=" * 60)
        print("TEST 1: User Authentication")
        print("=" * 60)
        
        # Test valid login (using charlie who has $50,000)
        print("\n1.1: Testing valid login (charlie/charlie_pass)...")
        result = self.bas_server.login("charlie", "charlie_pass")
        if result['success']:
            token = result['token']
            print(f"  ✓ Login successful. Token: {token[:20]}...")
            self.test_results.append(("Valid Login", "PASS"))
            
            # Test invalid password
            print("\n1.2: Testing invalid password...")
            result = self.bas_server.login("charlie", "wrong_password")
            if not result['success']:
                print(f"  ✓ Login correctly rejected")
                self.test_results.append(("Invalid Password", "PASS"))
            else:
                print(f"  ✗ Login should have failed")
                self.test_results.append(("Invalid Password", "FAIL"))
            
            # Test invalid username
            print("\n1.3: Testing invalid username...")
            result = self.bas_server.login("nonexistent", "password")
            if not result['success']:
                print(f"  ✓ Login correctly rejected")
                self.test_results.append(("Invalid Username", "PASS"))
            else:
                print(f"  ✗ Login should have failed")
                self.test_results.append(("Invalid Username", "FAIL"))
            
            return token
        else:
            print(f"  ✗ Login failed: {result['message']}")
            self.test_results.append(("Valid Login", "FAIL"))
            return None
    
    def test_balance(self, token):
        """Test balance query"""
        print("\n" + "=" * 60)
        print("TEST 2: Balance Query")
        print("=" * 60)
        
        print("\n2.1: Testing balance query...")
        result = self.bas_server.get_balance(token)
        if result['success']:
            print(f"  ✓ Balance retrieved: {format_currency(result['balance'])}")
            self.test_results.append(("Balance Query", "PASS"))
            return result['balance']
        else:
            print(f"  ✗ Balance query failed: {result['message']}")
            self.test_results.append(("Balance Query", "FAIL"))
            return None
    
    def test_transfers(self, token, initial_balance):
        """Test transfer operations"""
        print("\n" + "=" * 60)
        print("TEST 3: Transfer Operations")
        print("=" * 60)
        
        # Test 3.1: Free tier transfer
        print("\n3.1: Testing free tier transfer ($1,000)...")
        result = self.bas_server.submit_transfer(token, 1002, 1000.00, "Free tier test")
        if result['success'] and result['fee'] == 0.00:
            print(f"  ✓ Transfer successful. Fee: {format_currency(result['fee'])}")
            self.test_results.append(("Free Tier Transfer", "PASS"))
            transfer_id = result['transfer_id']
        else:
            print(f"  ✗ Transfer failed or incorrect fee")
            self.test_results.append(("Free Tier Transfer", "FAIL"))
            transfer_id = None
        
        # Test 3.2: Entry tier transfer
        print("\n3.2: Testing entry tier transfer ($3,000)...")
        result = self.bas_server.submit_transfer(token, 1002, 3000.00, "Entry tier test")
        if result['success'] and result['fee'] == 7.50:
            print(f"  ✓ Transfer successful. Fee: {format_currency(result['fee'])}")
            self.test_results.append(("Entry Tier Transfer", "PASS"))
        else:
            print(f"  ✗ Transfer failed or incorrect fee: {result['fee'] if result['success'] else 'N/A'}")
            self.test_results.append(("Entry Tier Transfer", "FAIL"))
        
        # Test 3.3: Capped fee transfer
        print("\n3.3: Testing capped fee transfer ($8,000)...")
        result = self.bas_server.submit_transfer(token, 1002, 8000.00, "Capped fee test")
        if result['success'] and result['fee'] == 20.00:
            print(f"  ✓ Transfer successful. Fee capped at: {format_currency(result['fee'])}")
            self.test_results.append(("Capped Fee Transfer", "PASS"))
            if transfer_id is None:
                transfer_id = result['transfer_id']
        else:
            print(f"  ✗ Transfer failed or incorrect fee")
            self.test_results.append(("Capped Fee Transfer", "FAIL"))
        
        # Test 3.4: Insufficient funds
        print("\n3.4: Testing insufficient funds (attempt $50,000)...")
        result = self.bas_server.submit_transfer(token, 1002, 50000.00, "Should fail")
        if not result['success']:
            print(f"  ✓ Transfer correctly rejected: {result['message'][:50]}...")
            self.test_results.append(("Insufficient Funds", "PASS"))
        else:
            print(f"  ✗ Transfer should have been rejected")
            self.test_results.append(("Insufficient Funds", "FAIL"))
        
        # Test 3.5: Invalid recipient
        print("\n3.5: Testing invalid recipient (ID: 9999)...")
        result = self.bas_server.submit_transfer(token, 9999, 100.00, "Invalid recipient")
        if not result['success']:
            print(f"  ✓ Transfer correctly rejected")
            self.test_results.append(("Invalid Recipient", "PASS"))
        else:
            print(f"  ✗ Transfer should have been rejected")
            self.test_results.append(("Invalid Recipient", "FAIL"))
        
        # Test 3.6: Transfer to self
        print("\n3.6: Testing transfer to self...")
        result = self.bas_server.submit_transfer(token, 1003, 100.00, "To self")
        if not result['success']:
            print(f"  ✓ Transfer correctly rejected")
            self.test_results.append(("Transfer to Self", "PASS"))
        else:
            print(f"  ✗ Transfer should have been rejected")
            self.test_results.append(("Transfer to Self", "FAIL"))
        
        return transfer_id
    
    def test_transfer_status(self, token, transfer_id):
        """Test transfer status query"""
        print("\n" + "=" * 60)
        print("TEST 4: Transfer Status Query")
        print("=" * 60)
        
        if transfer_id is None:
            print("  ⚠ Skipping (no valid transfer ID)")
            return
        
        print(f"\n4.1: Querying transfer status (ID: {transfer_id})...")
        result = self.bas_server.get_transfer_status(token, transfer_id)
        if result['success']:
            transfer = result['transfer']
            print(f"  ✓ Transfer status retrieved:")
            print(f"    - Amount: {format_currency(transfer['amount'])}")
            print(f"    - Fee: {format_currency(transfer['fee'])}")
            print(f"    - Status: {transfer['status']}")
            self.test_results.append(("Transfer Status Query", "PASS"))
        else:
            print(f"  ✗ Status query failed: {result['message']}")
            self.test_results.append(("Transfer Status Query", "FAIL"))
    
    def test_transfer_history(self, token):
        """Test transfer history"""
        print("\n" + "=" * 60)
        print("TEST 5: Transfer History")
        print("=" * 60)
        
        print("\n5.1: Retrieving transfer history...")
        result = self.bas_server.get_transfer_history(token, limit=5)
        if result['success']:
            transfers = result['transfers']
            print(f"  ✓ Retrieved {len(transfers)} transfer(s)")
            for t in transfers[:3]:  # Show first 3
                print(f"    - ID: {t['transfer_id']}, "
                      f"Amount: {format_currency(t['amount'])}, "
                      f"Type: {t['type'].upper()}")
            self.test_results.append(("Transfer History", "PASS"))
        else:
            print(f"  ✗ History query failed: {result['message']}")
            self.test_results.append(("Transfer History", "FAIL"))
    
    def test_balance_verification(self, token, initial_balance):
        """Verify final balance is correct"""
        print("\n" + "=" * 60)
        print("TEST 6: Balance Verification")
        print("=" * 60)
        
        print("\n6.1: Verifying final balance...")
        result = self.bas_server.get_balance(token)
        if result['success']:
            final_balance = result['balance']
            print(f"  Initial balance: {format_currency(initial_balance)}")
            print(f"  Final balance: {format_currency(final_balance)}")
            
            # Calculate expected: initial - (1000 + 0) - (3000 + 7.50) - (8000 + 20)
            expected = initial_balance - 1000.00 - 3007.50 - 8020.00
            if abs(final_balance - expected) < 0.01:
                print(f"  ✓ Balance is correct (expected: {format_currency(expected)})")
                self.test_results.append(("Balance Verification", "PASS"))
            else:
                print(f"  ✗ Balance mismatch (expected: {format_currency(expected)})")
                self.test_results.append(("Balance Verification", "FAIL"))
        else:
            print(f"  ✗ Could not retrieve balance")
            self.test_results.append(("Balance Verification", "FAIL"))
    
    def test_logout(self, token):
        """Test logout"""
        print("\n" + "=" * 60)
        print("TEST 7: Logout")
        print("=" * 60)
        
        print("\n7.1: Testing logout...")
        result = self.bas_server.logout(token)
        if result['success']:
            print(f"  ✓ Logout successful")
            self.test_results.append(("Logout", "PASS"))
            
            # Try to use token after logout
            print("\n7.2: Testing token invalidation...")
            result = self.bas_server.get_balance(token)
            if not result['success']:
                print(f"  ✓ Token correctly invalidated")
                self.test_results.append(("Token Invalidation", "PASS"))
            else:
                print(f"  ✗ Token should be invalid")
                self.test_results.append(("Token Invalidation", "FAIL"))
        else:
            print(f"  ✗ Logout failed")
            self.test_results.append(("Logout", "FAIL"))
    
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
            print("🎉 ALL TESTS PASSED!")
        else:
            print("⚠️  SOME TESTS FAILED")
        print("=" * 60)
    
    def run_all_tests(self):
        """Run all tests"""
        print("\n" + "=" * 60)
        print("BANKING SYSTEM - AUTOMATED TEST SUITE")
        print("=" * 60)
        print()
        
        if not self.connect():
            return
        
        # Run test sequence
        token = self.test_login()
        if not token:
            print("\n✗ Cannot continue without valid login")
            return
        
        initial_balance = self.test_balance(token)
        if initial_balance is None:
            print("\n✗ Cannot continue without balance")
            return
        
        transfer_id = self.test_transfers(token, initial_balance)
        self.test_transfer_status(token, transfer_id)
        self.test_transfer_history(token)
        self.test_balance_verification(token, initial_balance)
        self.test_logout(token)
        
        # Print summary
        self.print_summary()


if __name__ == "__main__":
    tester = BankingSystemTester()
    tester.run_all_tests()
