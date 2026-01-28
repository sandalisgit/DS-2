# Banking Transfer System - Phase 1

A distributed banking system implementing a two-tier client-server architecture using Pyro5 RPC framework.

## System Architecture

**Phase 1: Two-Tier Architecture**
- **BC Client (Banking Client)**: Customer-facing CLI application
- **BAS Server (Bank Application Server)**: Business logic and in-memory storage

## Features

✅ User authentication with session tokens  
✅ Balance queries  
✅ Money transfers with tiered fee calculation  
✅ Transfer status tracking  
✅ Transfer history  
✅ Error handling and validation  

## Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Or install Pyro5 directly:

```bash
pip install Pyro5
```

### 2. Verify Installation

Test the fee calculator:

```bash
python shared/fee_calculator.py
```

## Running the System

### Step 1: Start the BAS Server

Open a terminal/command prompt and run:

```bash
python bas_server.py
```

You should see:
```
============================================================
Bank Application Server (BAS) - Phase 1
============================================================
[BAS] Bank Application Server initialized
[BAS] Mock users created: 3
...
[BAS] Server ready. URI: PYRO:banking.bas@localhost:9091
```

**Keep this terminal open** - the server must be running for clients to connect.

### Step 2: Start the BC Client

Open a **new** terminal/command prompt in the same directory and run:

```bash
python bc_client.py
```

## Demo Accounts

Use these credentials to log in:

| Username | Password      | Initial Balance |
|----------|---------------|-----------------|
| alice    | alice_pass    | $15,000.00      |
| bob      | bob_pass      | $25,000.00      |
| charlie  | charlie_pass  | $50,000.00      |

## Usage Guide

### 1. Login

Enter your username and password when prompted.

### 2. View Balance

Select option `1` from the menu to view your current account balance.

### 3. Submit Transfer

Select option `2` and provide:
- Recipient Account ID (e.g., 1002 for bob)
- Transfer Amount (e.g., 5000.00)
- Reference (optional)

The system will:
- Calculate the transfer fee based on the amount
- Validate sufficient balance
- Process the transfer
- Display the results

### 4. Check Transfer Status

Select option `3` and enter a transfer ID to view detailed transfer information.

### 5. View Transfer History

Select option `4` to see your recent transfers (sent and received).

## Transfer Fee Structure

| Transfer Amount | Fee Percentage | Maximum Fee |
|----------------|----------------|-------------|
| $0 - $2,000 | 0% | Free |
| $2,000.01 - $10,000 | 0.25% | $20.00 |
| $10,000.01 - $20,000 | 0.20% | $25.00 |
| $20,000.01 - $50,000 | 0.125% | $40.00 |
| $50,000.01 - $100,000 | 0.08% | $50.00 |
| $100,000.01+ | 0.05% | $100.00 |

### Fee Calculation Examples:

- Transfer $1,500: Fee = $0.00 (free tier)
- Transfer $5,000: Fee = $12.50 (0.25% of $5,000)
- Transfer $10,000: Fee = $20.00 (capped at $20)
- Transfer $50,000: Fee = $40.00 (capped at $40)
- Transfer $150,000: Fee = $75.00 (0.05% of $150,000)

## Testing

### Test Scenarios

1. **Valid Login**
   - Username: `alice`, Password: `alice_pass`
   - Expected: Login successful

2. **Invalid Login**
   - Username: `alice`, Password: `wrong`
   - Expected: Login failed

3. **Free Tier Transfer**
   - Amount: $1,000
   - Expected: Fee = $0.00

4. **Entry Tier Transfer**
   - Amount: $5,000
   - Expected: Fee = $12.50

5. **Capped Fee Transfer**
   - Amount: $10,000
   - Expected: Fee = $20.00 (capped)

6. **Insufficient Funds**
   - Transfer amount + fee > balance
   - Expected: Transfer rejected

7. **Invalid Recipient**
   - Recipient ID: 9999
   - Expected: Transfer rejected

8. **Transfer to Self**
   - Recipient ID = sender ID
   - Expected: Transfer rejected

## Project Structure

```
phase1/
├── bc_client.py           # Banking Client (CLI)
├── bas_server.py          # Bank Application Server
├── shared/
│   ├── __init__.py        # Package initializer
│   ├── models.py          # Data models (User, Transfer, etc.)
│   ├── fee_calculator.py  # Fee calculation logic
│   └── utils.py           # Utility functions
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## Troubleshooting

### "Failed to connect to server"

**Problem**: Client cannot connect to BAS server.

**Solution**: 
1. Make sure the BAS server is running
2. Check that it's listening on `localhost:9091`
3. Check firewall settings

### "Invalid or expired token"

**Problem**: Session token is invalid.

**Solution**: 
1. Select option `5` (Logout) then login again
2. Restart the client if the issue persists

### "ModuleNotFoundError: No module named 'Pyro5'"

**Problem**: Pyro5 is not installed.

**Solution**:
```bash
pip install Pyro5
```

## Technical Details

### Communication Protocol

- **Framework**: Pyro5 (Python Remote Objects)
- **Port**: 9091
- **Host**: localhost
- **Style**: Synchronous RPC (Request/Response)

### Authentication

- Token-based authentication using UUID
- Tokens stored in-memory on the server
- Each request requires a valid token

### Data Storage

Phase 1 uses **in-memory storage**:
- User accounts
- Account balances
- Transfer records
- Active sessions

**Note**: All data is lost when the server restarts.

## Next Steps: Phase 2

Phase 2 will add:
- **BDB Server**: SQLite database for persistent storage
- Three-tier architecture (BC → BAS → BDB)
- Persistent data storage
- Transaction support with rollback
- Audit logging

## Author

CSI3344 Distributed Systems - Assignment 2  
Phase 1 Implementation

## License

Educational use only.
