# Banking Transfer System - Phase 2 (Three-Tier Architecture)

A distributed banking system implementing a **three-tier client-server architecture** using Pyro5 RPC framework and SQLite database.

## System Architecture

**Phase 2: Three-Tier Architecture**
- **BC Client (Banking Client)**: Customer-facing CLI application
- **BAS Server (Bank Application Server)**: Business logic tier
- **BDB Server (Bank Database Server)**: Data persistence tier with SQLite

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│  BC Client   │────────▶│  BAS Server  │────────▶│  BDB Server  │
│  (Port N/A)  │  Pyro5  │  (Port 9091) │  Pyro5  │  (Port 9090) │
│              │◀────────│              │◀────────│              │
└──────────────┘         └──────────────┘         └──────────────┘
                                                          │
                                                          ▼
                                                   ┌──────────────┐
                                                   │   SQLite DB  │
                                                   │ (bank_system │
                                                   │     .db)     │
                                                   └──────────────┘
```

## Features

✅ **Three-tier architecture** with clear separation of concerns  
✅ **Persistent data storage** using SQLite database  
✅ **Atomic transactions** with rollback support  
✅ **Audit logging** for all operations  
✅ **User authentication** with session tokens  
✅ **Balance queries** from database  
✅ **Money transfers** with tiered fee calculation  
✅ **Transfer status tracking** with history  
✅ **Error handling** and validation  
✅ **Database export** to CSV for submission  

## Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

## Installation

### Install Dependencies

```bash
cd phase2
pip install -r requirements.txt
```

Or install Pyro5 directly:

```bash
pip install Pyro5
```

## Running the System

### Automated Testing (Recommended)

The easiest way to test Phase 2:

```bash
python test_phase2.py
```

This script:
1. Starts BDB server automatically
2. Starts BAS server automatically
3. Runs all automated tests
4. Verifies data persistence
5. Cleans up and stops servers

### Manual Operation

#### Step 1: Start the BDB Server (Database)

Open a terminal:
```bash
python bdb_server.py
```

You should see:
```
============================================================
Bank Database Server (BDB) - Phase 2
============================================================
[BDB] Created user: alice (ID: 1001) with balance $15,000.00
[BDB] Created user: bob (ID: 1002) with balance $25,000.00
[BDB] Created user: charlie (ID: 1003) with balance $50,000.00
[BDB] Server ready. URI: PYRO:banking.bdb@localhost:9090
```

**Keep this terminal open.**

#### Step 2: Start the BAS Server (Application Logic)

Open a **new** terminal:
```bash
python bas_server.py
```

You should see:
```
============================================================
Bank Application Server (BAS) - Phase 2
============================================================
[BAS] Connected to BDB server
[BAS] Server ready. URI: PYRO:banking.bas@localhost:9091
```

**Keep this terminal open.**

#### Step 3: Start the BC Client (User Interface)

Open a **third** terminal:
```bash
python bc_client.py
```

### Using the Startup Script (Windows)

```bash
start_system.bat
```

This will open three windows:
1. BDB Server window
2. BAS Server window
3. BC Client window

## Demo Accounts

| Username | Password      | Initial Balance |
|----------|---------------|-----------------|
| alice    | alice_pass    | $15,000.00      |
| bob      | bob_pass      | $25,000.00      |
| charlie  | charlie_pass  | $50,000.00      |

## Usage Guide

### 1. Login

Enter your username and password when prompted.

### 2. View Balance

Select option `1` - retrieves balance from SQLite database.

### 3. Submit Transfer

Select option `2` and provide:
- Recipient Account ID (e.g., 1002 for bob)
- Transfer Amount (e.g., 5000.00)
- Reference (optional)

The system will:
- Validate the transfer
- Calculate the fee
- Execute atomic transaction in database
- Update both account balances
- Log the operation to audit log

### 4. Check Transfer Status

Select option `3` - retrieves transfer details from database including:
- Transfer ID
- From/To accounts
- Amount and fee
- Status (PENDING/COMPLETED/FAILED)
- Timestamps

### 5. View Transfer History

Select option `4` - shows your recent transfers (sent and received) from database.

## Database Structure

### Tables

#### users
- `user_id` (INTEGER, PRIMARY KEY)
- `username` (TEXT, UNIQUE)
- `password_hash` (TEXT)
- `balance` (REAL)
- `created_at` (TIMESTAMP)
- `updated_at` (TIMESTAMP)

#### transfers
- `transfer_id` (INTEGER, PRIMARY KEY, AUTOINCREMENT)
- `from_account` (INTEGER, FOREIGN KEY)
- `to_account` (INTEGER, FOREIGN KEY)
- `amount` (REAL)
- `fee` (REAL)
- `status` (TEXT: PENDING/COMPLETED/FAILED)
- `reference` (TEXT, NULLABLE)
- `error_message` (TEXT, NULLABLE)
- `created_at` (TIMESTAMP)
- `completed_at` (TIMESTAMP, NULLABLE)

#### audit_log
- `log_id` (INTEGER, PRIMARY KEY, AUTOINCREMENT)
- `user_id` (INTEGER, FOREIGN KEY, NULLABLE)
- `action` (TEXT)
- `details` (TEXT, NULLABLE)
- `timestamp` (TIMESTAMP)

### Database Location

`bank_system.db` in the `phase2` directory.

### Export Database

To export database tables to CSV format:

```bash
python export_database.py
```

Files will be saved in `database_exports/` directory:
- `users.csv`
- `transfers.csv`
- `audit_log.csv`

## Transfer Fee Structure

| Transfer Amount | Fee Percentage | Maximum Fee |
|----------------|----------------|-------------|
| $0 - $2,000 | 0% | Free |
| $2,000.01 - $10,000 | 0.25% | $20.00 |
| $10,000.01 - $20,000 | 0.20% | $25.00 |
| $20,000.01 - $50,000 | 0.125% | $40.00 |
| $50,000.01 - $100,000 | 0.08% | $50.00 |
| $100,000.01+ | 0.05% | $100.00 |

## Testing

### Automated Test Suite

```bash
python test_phase2.py
```

Tests include:
1. ✓ Authentication with persistent storage
2. ✓ Balance query from database
3. ✓ Transfer with database persistence
4. ✓ Transfer status from database
5. ✓ Transfer history from database
6. ✓ Logout
7. ✓ Data persistence verification

### Manual Test Scenarios

#### Scenario 1: Persistent Transfer
1. Login as `charlie`
2. Transfer $5,000 to Bob (ID: 1002)
3. Logout
4. **Restart all servers**
5. Login again as `charlie`
6. Check balance - should reflect the transfer
7. Check transfer history - transfer should be listed

#### Scenario 2: Atomic Transaction
1. Login as `alice` ($15,000)
2. Try to transfer $20,000 (should fail)
3. Check balance - should remain $15,000 (no partial deduction)
4. Check database - no failed transfer record with partial state

#### Scenario 3: Audit Trail
1. Perform several operations (login, transfers, balance queries)
2. Export database: `python export_database.py`
3. Open `audit_log.csv` - all operations should be logged with timestamps

## Project Structure

```
phase2/
├── bdb_server.py              # Bank Database Server
├── bas_server.py              # Bank Application Server
├── bc_client.py               # Banking Client (CLI)
├── shared/
│   ├── __init__.py
│   ├── models.py              # Data models
│   ├── fee_calculator.py      # Fee calculation logic
│   └── utils.py               # Utility functions
├── database_schema.sql        # SQLite schema
├── bank_system.db             # SQLite database (created on first run)
├── export_database.py         # Database export utility
├── test_phase2.py             # Automated test suite
├── requirements.txt           # Python dependencies
├── start_system.bat           # Windows startup script
└── README.md                  # This file
```

## Key Improvements from Phase 1

### Phase 1 (Two-Tier)
- In-memory data storage
- Data lost on server restart
- No audit trail
- Simple request/response

### Phase 2 (Three-Tier)
- ✅ Persistent SQLite database
- ✅ Data survives server restarts
- ✅ Complete audit logging
- ✅ Atomic transactions with rollback
- ✅ Separate database tier (BDB server)
- ✅ Database export functionality

## Communication Protocol

### BC ↔ BAS
- **Framework**: Pyro5 (Python Remote Objects)
- **Port**: 9091
- **Style**: Synchronous RPC
- **Justification**: Banking operations need immediate responses for user feedback

### BAS ↔ BDB
- **Framework**: Pyro5
- **Port**: 9090
- **Style**: Synchronous RPC
- **Justification**: Database operations require transaction consistency and immediate error handling

## Consistency Guarantees

### Atomicity
- Transfers execute as atomic transactions
- Either both accounts update or neither does
- Rollback on any error

### Durability
- All completed transfers persisted to disk
- Audit log captures all operations
- Database survives crashes

### Error Handling
- Network failures detected and reported
- Database errors trigger rollback
- User receives meaningful error messages

## Troubleshooting

### "Failed to connect to BDB server"

**Problem**: BAS cannot connect to BDB.

**Solution**:
1. Make sure BDB server is running first
2. Check it's listening on `localhost:9090`
3. Check firewall settings

### "Cannot open database file"

**Problem**: Permission or path issues.

**Solution**:
1. Check write permissions in phase2 directory
2. Run from the phase2 directory
3. Delete `bank_system.db` and restart BDB server

### "Token invalid or expired"

**Problem**: Session token lost.

**Solution**:
1. Select option `5` (Logout) then login again
2. Restart the client if issue persists

## Technical Details

### Transaction Flow

1. **Client Request**: BC sends request to BAS (via Pyro5)
2. **Validation**: BAS validates business rules
3. **Database Operation**: BAS calls BDB methods (via Pyro5)
4. **Transaction**: BDB executes atomic transaction
5. **Response**: Result propagates back to client

### Security Considerations

- Passwords hashed using SHA-256 (demo only - use bcrypt in production)
- Session tokens (UUID) stored in-memory on BAS
- Database access restricted to BDB server only
- Input validation at multiple levels

## Future Enhancements

Potential improvements for production:
- Multi-threaded server handling
- Connection pooling for database
- Asynchronous notification system
- Web-based interface
- Real-time balance updates
- Transaction limits and fraud detection
- Enhanced security (TLS, JWT tokens)

## License

Educational use only - CSI3344 Distributed Systems Assignment 2.

## Author

Phase 2 Implementation - Three-Tier Distributed Banking System
