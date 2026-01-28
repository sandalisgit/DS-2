"""
Quick test runner - Starts server and runs tests
"""
import subprocess
import time
import sys
import os

def main():
    print("=" * 60)
    print("Quick Test - Phase 1 Banking System")
    print("=" * 60)
    print()
    
    # Start server in background
    print("[1/3] Starting BAS server...")
    if os.name == 'nt':  # Windows
        server_process = subprocess.Popen(
            ['python', 'bas_server.py'],
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
    else:  # Linux/Mac
        server_process = subprocess.Popen(
            ['python', 'bas_server.py'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
    
    # Wait for server to start
    print("[2/3] Waiting for server to initialize...")
    time.sleep(3)
    
    # Run tests
    print("[3/3] Running automated tests...\n")
    try:
        result = subprocess.run(['python', 'test_system.py'], check=True)
        return_code = result.returncode
    except subprocess.CalledProcessError as e:
        return_code = e.returncode
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        return_code = 1
    finally:
        # Cleanup
        print("\n" + "=" * 60)
        print("Cleaning up...")
        server_process.terminate()
        try:
            server_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_process.kill()
        print("Server stopped.")
    
    return return_code

if __name__ == "__main__":
    sys.exit(main())
